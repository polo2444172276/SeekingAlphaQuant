"""Screen current S&P 500 members with the 10 Buffett-style criteria in docs/buffett_criteria.md.

Steps
  1. fetch:  10 years of annual income / balance / cash-flow statements plus a profile
             (market cap, sector) per member from FMP. Statements already in
             `fundamentals` (source='fmp', FY rows) are reused; fetched ones are upserted.
  2. screen: compute the 10 criteria per company, write data/buffett_screen/results.csv
             and a summary to `analysis_results`.

Usage: python scripts/buffett_screen.py [--refetch] [--no-db-write]
"""
import argparse
import concurrent.futures as cf
import csv
import json
import os
import statistics as st
import sys
import threading
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

FMP = "https://financialmodelingprep.com/stable/"
OUT = Path(__file__).resolve().parents[1] / "data" / "buffett_screen"
CACHE = Path(os.environ.get("BUFFETT_CACHE", "/tmp/buffett_fmp_cache"))
YEARS = 10
STATEMENTS = {"income": "income-statement", "balance": "balance-sheet-statement",
              "cashflow": "cash-flow-statement"}
EXCLUDED_SECTORS = {"Financials", "Financial Services"}
MIN_INTERVAL = float(os.environ.get("FMP_MIN_INTERVAL", "0.06"))

_lock = threading.Lock()
_last = [0.0]
_session = requests.Session()
_session.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")


_pause_until = [0.0]
STATS = {"requests": 0, "limited": 0}


def fmp(endpoint, **params):
    """GET an FMP endpoint. Spacing is FMP_MIN_INTERVAL seconds (default 0.06 = ~1000/min).
    On FMP's per-minute limit, all threads pause together until the next minute starts."""
    for attempt in range(8):
        with _lock:
            now = time.time()
            wait = max(_last[0] + MIN_INTERVAL - now, _pause_until[0] - now)
            _last[0] = now + max(wait, 0)
        if wait > 0:
            time.sleep(wait)
        r = _session.get(FMP + endpoint, params=params, timeout=30)
        text = r.text
        STATS["requests"] += 1
        if "Limit Reach" in text or r.status_code == 429:
            STATS["limited"] += 1
            with _lock:
                _pause_until[0] = max(_pause_until[0], (int(time.time()) // 60 + 1) * 60 + 1)
            continue
        if r.status_code != 200 or text.startswith("Restricted") or text.startswith("Premium"):
            return None
        try:
            return r.json()
        except ValueError:
            return None
    return None


def fetch_symbol(symbol):
    path = CACHE / f"{symbol}.json"
    if path.exists():
        return json.loads(path.read_text())
    out = {}
    for key, ep in STATEMENTS.items():
        out[key] = fmp(ep, symbol=symbol, period="annual", limit=YEARS + 1) or []
    prof = fmp("profile", symbol=symbol) or []
    out["profile"] = prof[0] if prof else {}
    if all(out[k] for k in STATEMENTS):
        path.write_text(json.dumps(out))
    return out


def save_fundamentals(sec_id, raw):
    rows = []
    for key in STATEMENTS:
        for s in raw[key]:
            accepted = s.get("acceptedDate") or s.get("filingDate") or s["date"]
            rows.append({"security_id": sec_id, "statement": key, "period_end": s["date"],
                         "fiscal_period": f"FY{s.get('fiscalYear')}", "accepted_at": accepted,
                         "data": s, "source": "fmp"})
    return rows


# ---------- criteria ----------
def v(d, k):
    x = d.get(k)
    return float(x) if x is not None else 0.0


def evaluate(raw, ten_year_yield):
    inc = sorted(raw["income"], key=lambda s: s["date"], reverse=True)[:YEARS]
    bal = {s["date"]: s for s in raw["balance"]}
    cfs = {s["date"]: s for s in raw["cashflow"]}
    years = [s for s in inc if s["date"] in bal and s["date"] in cfs]
    res = {"years": len(years)}
    if len(years) < YEARS:
        res["status"] = "insufficient_history"
        return res

    op = [v(s, "operatingIncome") for s in years]                    # newest first
    rev = [v(s, "revenue") for s in years]
    gp = [v(s, "grossProfit") for s in years]
    sh = [v(s, "weightedAverageShsOutDil") for s in years]
    b = [bal[s["date"]] for s in years]
    c = [cfs[s["date"]] for s in years]
    fcf = [v(x, "freeCashFlow") for x in c]
    sbc = [v(x, "stockBasedCompensation") for x in c]
    owner = [f - s for f, s in zip(fcf, sbc)]
    acq = [v(x, "acquisitionsNet") for x in c]                        # negative = spent
    cash = [v(x, "cashAndShortTermInvestments") for x in b]
    debt = [v(x, "totalDebt") for x in b]
    tang_eq = [v(x, "totalStockholdersEquity") - v(x, "goodwillAndIntangibleAssets") for x in b]

    # 1 earnings stability
    med_op = st.median(op)
    res["c1_min_op_to_median"] = min(op) / med_op if med_op > 0 else None
    res["c1"] = all(o > 0 for o in op) and min(op) >= 0.5 * med_op

    # 2 operating margin
    margins = [o / r for o, r in zip(op, rev) if r > 0]
    res["c2_median_op_margin"] = st.median(margins) if margins else None
    res["c2"] = bool(margins) and st.median(margins) >= 0.10

    # 3 return on tangible invested capital (capital <= 0 with positive profit counts as very high)
    roics = []
    for o, te, d, ca in zip(op, tang_eq, debt, cash):
        cap = te + d - ca
        roics.append(o / cap if cap > 0 else (float("inf") if o > 0 else float("-inf")))
    res["c3_median_rotic"] = st.median(roics)
    res["c3"] = st.median(roics) >= 0.15

    # 4 cash conversion (FCF - SBC) / operating income, 10 years cumulative
    res["c4_cash_conversion"] = sum(owner) / sum(op) if sum(op) > 0 else None
    res["c4"] = sum(op) > 0 and sum(owner) / sum(op) >= 0.60

    # 5 leverage: net debt / latest operating income
    net_debt = debt[0] - cash[0]
    res["c5_net_debt_to_op"] = net_debt / op[0] if op[0] > 0 else None
    res["c5"] = net_debt <= 0 or (op[0] > 0 and net_debt / op[0] <= 2)

    # 6 per-share owner earnings growth: avg of latest 3 years vs avg of oldest 3 years
    new = st.mean(o / s for o, s in zip(owner[:3], sh[:3]) if s > 0)
    old = st.mean(o / s for o, s in zip(owner[-3:], sh[-3:]) if s > 0)
    res["c6_owner_eps_new"], res["c6_owner_eps_old"] = new, old
    res["c6_cagr"] = (new / old) ** (1 / (YEARS - 3)) - 1 if new > 0 and old > 0 else None
    res["c6"] = new > 0 and new > old

    # 7 share count not up over 5 years (diluted weighted average)
    res["c7_share_change_5y"] = sh[0] / sh[5] - 1 if sh[5] > 0 else None
    res["c7"] = sh[5] > 0 and sh[0] <= sh[5]

    # 8 acquisition dependence: 5-year (FCF - acquisitions) > 0
    res["c8_fcf_less_acq_5y"] = sum(fcf[:5]) + sum(acq[:5])
    res["c8"] = res["c8_fcf_less_acq_5y"] > 0

    # 9 pricing power: median gross margin >= 40%, range < 10 points
    gms = [g / r for g, r in zip(gp, rev) if r > 0]
    res["c9_median_gm"] = st.median(gms) if gms else None
    res["c9_gm_range"] = max(gms) - min(gms) if gms else None
    res["c9"] = bool(gms) and st.median(gms) >= 0.40 and max(gms) - min(gms) < 0.10

    # 10 valuation: normal owner earnings (5-year average) / EV >= 10Y yield + 2%
    mcap = v(raw.get("profile") or {}, "marketCap")
    ev = mcap + debt[0] - cash[0]
    normal = st.mean(owner[:5])
    res["market_cap"], res["ev"] = mcap, ev
    res["c10_owner_yield"] = normal / ev if ev > 0 else None
    res["c10"] = ev > 0 and normal / ev >= ten_year_yield + 0.02

    res["quality_passed"] = sum(bool(res[f"c{i}"]) for i in range(1, 10))

    # ---- partial-credit scores: 1 at the original threshold, 0 at the floor, linear between ----
    fcf5 = sum(fcf[:5])
    acq_ratio = (-sum(acq[:5])) / fcf5 if fcf5 > 0 else (0.0 if sum(acq[:5]) >= 0 else float("inf"))
    res["c8_acq_to_fcf_5y"] = acq_ratio
    sc = {
        1: ramp(res["c1_min_op_to_median"] if all(o > 0 for o in op) else 0, 0.0, 0.5),
        2: ramp(res["c2_median_op_margin"], 0.05, 0.10),
        3: ramp(res["c3_median_rotic"], 0.08, 0.15),
        4: ramp(res["c4_cash_conversion"], 0.30, 0.60),
        5: 1.0 if net_debt <= 0 else (0.0 if op[0] <= 0 else ramp(-net_debt / op[0], -4, -2)),
        6: ramp(res["c6_cagr"], -0.05, 0.0) if res["c6_cagr"] is not None else float(res["c6"]),
        7: ramp(-res["c7_share_change_5y"], -0.10, 0.0) if res["c7_share_change_5y"] is not None else 0.0,
        8: ramp(-acq_ratio, -2.0, -1.0),
        9: 0.5 * ramp(res["c9_median_gm"], 0.25, 0.40) + 0.5 * ramp(-(res["c9_gm_range"] or 1), -0.20, -0.10),
        10: ramp(res["c10_owner_yield"], 0.03, ten_year_yield + 0.02),
    }
    for i, x in sc.items():
        res[f"s{i}"] = round(x, 3)
    res["quality_score"] = round(sum(sc[i] for i in range(1, 10)), 2)
    res["value_score"] = round(sc[10], 2)
    res["total_score"] = round(res["quality_score"] + res["value_score"], 2)
    res["status"] = "ok"
    return res


def ramp(x, floor, full):
    """0 at or below floor, 1 at or above full, linear in between. None -> 0."""
    if x is None:
        return 0.0
    if x >= full:
        return 1.0
    if x <= floor:
        return 0.0
    return (x - floor) / (full - floor)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refetch", action="store_true")
    ap.add_argument("--no-db-write", action="store_true")
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    if args.refetch:
        for p in CACHE.glob("*.json"):
            p.unlink()

    members = db.select("index_membership", {"select": "security_id", "index_code": "eq.SP500",
                                             "end_date": "is.null"})
    ids = {m["security_id"] for m in members}
    secs = [s for s in db.select("securities", {"select": "id,symbol,name,sector", "market": "eq.US"})
            if s["id"] in ids]
    rates = fmp("treasury-rates") or []
    ten_year = rates[0]["year10"] / 100
    print(f"{len(secs)} members, 10Y yield {ten_year:.2%} as of {rates[0]['date']}")

    raws = {}
    with cf.ThreadPoolExecutor(16) as pool:
        futs = {pool.submit(fetch_symbol, s["symbol"]): s for s in secs}
        for i, f in enumerate(cf.as_completed(futs), 1):
            raws[futs[f]["symbol"]] = f.result()
            if i % 50 == 0:
                print(f"fetched {i}/{len(secs)}  {time.strftime('%H:%M:%S')}  {STATS}", flush=True)

    if not args.no_db_write:
        rows = [r for s in secs for r in save_fundamentals(s["id"], raws[s["symbol"]])]
        with db.change_note("Buffett 10-criteria screen: FMP annual income/balance/cashflow, "
                            "up to 11 fiscal years for current S&P 500 members"):
            db.upsert("fundamentals", rows,
                      on_conflict="security_id,statement,period_end,accepted_at", batch=500)
        print(f"upserted {len(rows)} fundamentals rows")

    results = []
    for s in secs:
        raw = raws[s["symbol"]]
        sector = s.get("sector") or (raw.get("profile") or {}).get("sector")
        row = {"symbol": s["symbol"], "name": s["name"], "sector": sector}
        if sector in EXCLUDED_SECTORS:
            row["status"] = "excluded_financial"
        elif not all(raw.get(k) for k in STATEMENTS):
            row["status"] = "no_data"
        else:
            row.update(evaluate(raw, ten_year))
        results.append(row)

    cols = ["symbol", "name", "sector", "status", "years", "total_score", "quality_score",
            "value_score", "quality_passed"] + [f"s{i}" for i in range(1, 11)] + \
        [f"c{i}" for i in range(1, 11)] + \
        ["c1_min_op_to_median", "c2_median_op_margin", "c3_median_rotic", "c4_cash_conversion",
         "c5_net_debt_to_op", "c6_owner_eps_old", "c6_owner_eps_new", "c6_cagr",
         "c7_share_change_5y", "c8_fcf_less_acq_5y", "c8_acq_to_fcf_5y", "c9_median_gm", "c9_gm_range",
         "c10_owner_yield", "market_cap", "ev"]
    results.sort(key=lambda r: (-(r.get("total_score") or -1), -(r.get("c10_owner_yield") or -9)))
    with open(OUT / "results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in results:
            w.writerow({k: (round(x, 4) if isinstance(x, float) and x not in (float("inf"), float("-inf")) else x)
                        for k, x in r.items()})

    ok = [r for r in results if r.get("status") == "ok"]
    summary = {
        "as_of": rates[0]["date"], "ten_year_yield": ten_year, "members": len(secs),
        "status_counts": {k: sum(r.get("status") == k for r in results)
                          for k in {r.get("status") for r in results}},
        "pass_counts": {f"c{i}": sum(bool(r[f"c{i}"]) for r in ok) for i in range(1, 11)},
        "quality_all_9": [r["symbol"] for r in ok if r["quality_passed"] == 9],
        "all_10": [r["symbol"] for r in ok if r["quality_passed"] == 9 and r["c10"]],
        "avg_partial_score": {f"s{i}": round(st.mean(r[f"s{i}"] for r in ok), 3) for i in range(1, 11)},
        "top30_total": [(r["symbol"], r["total_score"], r["quality_score"], r["value_score"])
                        for r in ok[:30]],
        "candidates_q7_v05": [r["symbol"] for r in ok
                              if r["quality_score"] >= 7 and r["value_score"] >= 0.5],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    if not args.no_db_write:
        with db.change_note("Buffett 10-criteria S&P 500 screen summary"):
            db.insert("analysis_results", [{"analysis": "buffett_screen",
                                            "params": {"doc": "docs/buffett_criteria.md",
                                                       "years": YEARS},
                                            "result": summary}])
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

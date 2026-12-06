"""Screen all US-listed common stocks with the 10 Buffett-style criteria in docs/buffett_criteria.md.

Data: EODHD (key injected by the session proxy; outside the cloud set EODHD_API_TOKEN).
  * universe: exchange-symbol-list/US, Type 'Common Stock' on NYSE / NASDAQ / NYSE MKT /
    NYSE ARCA / BATS (OTC and pink sheets excluded)
  * one fundamentals call per stock (10 API credits; ~6k stocks fit in the 100k daily quota)

Each criterion gets a 0/1 pass flag (original thresholds) and a 0-1 partial score
(1 at the threshold, 0 at a floor, linear in between). See docs/buffett_criteria.md.

Writes data/buffett_screen/results.csv and summary.json; with --db also
  * inserts missing names into `securities`,
  * upserts yearly statements into `fundamentals` (source 'eodhd'),
  * stores the summary in `analysis_results`.

Usage: python scripts/buffett_screen.py [--db] [--limit N] [--symbols AAPL,HPE]
"""
import argparse
import concurrent.futures as cf
import csv
import gzip
import json
import os
import statistics as st
import sys
import time
import urllib.parse
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

EODHD = "https://eodhd.com/api/"
TOKEN = os.environ.get("EODHD_API_TOKEN")
OUT = Path(__file__).resolve().parents[1] / "data" / "buffett_screen"
CACHE = Path(os.environ.get("BUFFETT_CACHE", "/tmp/buffett_eodhd_cache"))
YEARS = 10
EXCHANGES = {"NYSE", "NASDAQ", "NYSE MKT", "NYSE ARCA", "BATS", "AMEX"}
FINANCIAL = {"Financial Services", "Financials"}

_session = requests.Session()
_session.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")


def eodhd(path, **params):
    if TOKEN:
        params["api_token"] = TOKEN
    params.setdefault("fmt", "json")
    for attempt in range(6):
        try:
            r = _session.get(EODHD + path, params=params, timeout=60)
        except requests.RequestException:
            time.sleep(2 * (attempt + 1))
            continue
        if r.status_code == 429:
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            time.sleep(2 * (attempt + 1))
            continue
        try:
            return r.json()
        except ValueError:
            return None
    return None


def universe():
    syms = eodhd("exchange-symbol-list/US") or []
    return [s for s in syms if s.get("Type") == "Common Stock" and s.get("Exchange") in EXCHANGES]


def fetch(code):
    """Fundamentals for CODE.US, trimmed to what the screen needs, cached gzip-JSON."""
    path = CACHE / f"{code}.json.gz"
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    d = eodhd(f"fundamentals/{urllib.parse.quote(code)}.US")
    if not isinstance(d, dict) or "General" not in d:
        return None
    g = d.get("General") or {}
    fin = d.get("Financials") or {}
    keep = {
        "General": {k: g.get(k) for k in ("Code", "Name", "Exchange", "CurrencyCode", "CountryISO",
                                           "Sector", "GicSector", "Industry", "CIK", "CUSIP",
                                           "IsDelisted", "IPODate")},
        "MarketCapitalization": (d.get("Highlights") or {}).get("MarketCapitalization"),
        "yearly": {k: (fin.get(k) or {}).get("yearly") or {}
                   for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow")},
    }
    path.write_bytes(gzip.compress(json.dumps(keep).encode()))
    return keep


# ---------- criteria ----------
def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def z(x):
    v = f(x)
    return v if v is not None else 0.0


def ramp(x, floor, full):
    if x is None:
        return 0.0
    if x >= full:
        return 1.0
    if x <= floor:
        return 0.0
    return (x - floor) / (full - floor)


def evaluate(d, ten_year_yield):
    y = d["yearly"]
    inc, bal, cfs = y["Income_Statement"], y["Balance_Sheet"], y["Cash_Flow"]
    dates = sorted((k for k in inc if k in bal and k in cfs
                    and f(inc[k].get("totalRevenue")) and f(inc[k].get("operatingIncome")) is not None),
                   reverse=True)[:YEARS]
    res = {"years": len(dates), "latest_fy": dates[0] if dates else None}
    if len(dates) < YEARS:
        res["status"] = "insufficient_history"
        return res
    I = [inc[k] for k in dates]
    B = [bal[k] for k in dates]
    C = [cfs[k] for k in dates]
    res["currency"] = I[0].get("currency_symbol") or d["General"].get("CurrencyCode")

    op = [z(x.get("operatingIncome")) for x in I]
    rev = [z(x.get("totalRevenue")) for x in I]
    gp = [f(x.get("grossProfit")) for x in I]
    sh = [z(x.get("commonStockSharesOutstanding")) for x in B]
    fcf = [f(x.get("freeCashFlow")) if f(x.get("freeCashFlow")) is not None else
           z(x.get("totalCashFromOperatingActivities")) + z(x.get("capitalExpenditures")) for x in C]
    sbc = [z(x.get("stockBasedCompensation")) for x in C]
    owner = [a - b for a, b in zip(fcf, sbc)]
    cash = [f(x.get("cashAndShortTermInvestments")) if f(x.get("cashAndShortTermInvestments")) is not None
            else z(x.get("cash")) for x in B]
    debt = [f(x.get("shortLongTermDebtTotal")) if f(x.get("shortLongTermDebtTotal")) is not None
            else z(x.get("shortTermDebt")) + z(x.get("longTermDebt")) for x in B]
    intang = [z(x.get("goodWill")) + z(x.get("intangibleAssets")) for x in B]
    tang_eq = [z(x.get("totalStockholderEquity")) - i for x, i in zip(B, intang)]

    # 1 earnings stability
    med_op = st.median(op)
    res["c1_min_op_to_median"] = min(op) / med_op if med_op > 0 else None
    res["c1"] = med_op > 0 and all(o > 0 for o in op) and min(op) >= 0.5 * med_op
    # 2 operating margin
    margins = [o / r for o, r in zip(op, rev) if r > 0]
    res["c2_median_op_margin"] = st.median(margins)
    res["c2"] = res["c2_median_op_margin"] >= 0.10
    # 3 return on tangible invested capital
    roics = []
    for o, te, de, ca in zip(op, tang_eq, debt, cash):
        cap = te + de - ca
        roics.append(o / cap if cap > 0 else (float("inf") if o > 0 else float("-inf")))
    res["c3_median_rotic"] = st.median(roics)
    res["c3"] = res["c3_median_rotic"] >= 0.15
    # 4 cash conversion
    res["c4_cash_conversion"] = sum(owner) / sum(op) if sum(op) > 0 else None
    res["c4"] = res["c4_cash_conversion"] is not None and res["c4_cash_conversion"] >= 0.60
    # 5 leverage
    net_debt = debt[0] - cash[0]
    res["c5_net_debt_to_op"] = net_debt / op[0] if op[0] > 0 else None
    res["c5"] = net_debt <= 0 or (op[0] > 0 and net_debt / op[0] <= 2)
    # 6 per-share owner earnings: latest 3y avg vs oldest 3y avg
    pairs_new = [o / s for o, s in zip(owner[:3], sh[:3]) if s > 0]
    pairs_old = [o / s for o, s in zip(owner[-3:], sh[-3:]) if s > 0]
    new = st.mean(pairs_new) if pairs_new else None
    old = st.mean(pairs_old) if pairs_old else None
    res["c6_owner_ps_old"], res["c6_owner_ps_new"] = old, new
    res["c6_cagr"] = (new / old) ** (1 / (YEARS - 3)) - 1 if new and old and new > 0 and old > 0 else None
    res["c6"] = new is not None and old is not None and new > 0 and new > old
    # 7 share count over 5 years (period-end shares outstanding)
    res["c7_share_change_5y"] = sh[0] / sh[5] - 1 if sh[5] > 0 and sh[0] > 0 else None
    res["c7"] = res["c7_share_change_5y"] is not None and res["c7_share_change_5y"] <= 0
    # 8 acquisition dependence. EODHD has no acquisitions line: use the 5-year rise in
    #   goodwill + intangibles as acquisition spend, compared with 5-year FCF.
    acq5 = max(intang[0] - intang[5], 0.0)
    fcf5 = sum(fcf[:5])
    res["c8_acq_proxy_5y"], res["c8_fcf_5y"] = acq5, fcf5
    res["c8_acq_to_fcf_5y"] = acq5 / fcf5 if fcf5 > 0 else (0.0 if acq5 == 0 else float("inf"))
    res["c8"] = fcf5 - acq5 > 0
    # 9 pricing power
    gms = [g / r for g, r in zip(gp, rev) if g is not None and r > 0]
    res["c9_median_gm"] = st.median(gms) if len(gms) >= 5 else None
    res["c9_gm_range"] = max(gms) - min(gms) if len(gms) >= 5 else None
    res["c9"] = res["c9_median_gm"] is not None and res["c9_median_gm"] >= 0.40 and res["c9_gm_range"] < 0.10
    # 10 valuation (USD reporters only: market cap is in USD)
    mcap = z(d.get("MarketCapitalization"))
    ev = mcap + debt[0] - cash[0]
    res["market_cap"], res["ev"] = mcap, ev
    usd = res["currency"] in (None, "USD")
    res["c10_owner_yield"] = st.mean(owner[:5]) / ev if usd and ev > 0 else None
    res["c10"] = res["c10_owner_yield"] is not None and res["c10_owner_yield"] >= ten_year_yield + 0.02

    res["quality_passed"] = sum(bool(res[f"c{i}"]) for i in range(1, 10))

    sc = {
        1: ramp(res["c1_min_op_to_median"] if all(o > 0 for o in op) else 0, 0.0, 0.5),
        2: ramp(res["c2_median_op_margin"], 0.05, 0.10),
        3: ramp(res["c3_median_rotic"], 0.08, 0.15),
        4: ramp(res["c4_cash_conversion"], 0.30, 0.60),
        5: 1.0 if net_debt <= 0 else (0.0 if op[0] <= 0 else ramp(-net_debt / op[0], -4, -2)),
        6: ramp(res["c6_cagr"], -0.05, 0.0) if res["c6_cagr"] is not None else float(res["c6"]),
        7: ramp(-res["c7_share_change_5y"], -0.10, 0.0) if res["c7_share_change_5y"] is not None else 0.0,
        8: ramp(-res["c8_acq_to_fcf_5y"], -2.0, -1.0),
        9: 0.5 * ramp(res["c9_median_gm"], 0.25, 0.40) + 0.5 * ramp(-(res["c9_gm_range"] or 1), -0.20, -0.10),
        10: ramp(res["c10_owner_yield"], 0.03, ten_year_yield + 0.02),
    }
    for i, x in sc.items():
        res[f"s{i}"] = round(x, 3)
    res["quality_score"] = round(sum(sc[i] for i in range(1, 10)), 2)
    res["value_score"] = round(sc[10], 2) if usd else None
    res["total_score"] = round(res["quality_score"] + (res["value_score"] or 0), 2)
    res["status"] = "ok" if usd else "ok_non_usd"
    return res


def ten_year_yield():
    """Latest 10Y Treasury yield from EODHD (US10Y.GBOND)."""
    d = eodhd("eod/US10Y.GBOND", order="d", limit=1) or []
    if d:
        return float(d[0]["close"]) / 100, d[0]["date"]
    return None, None


def write_db(data):
    from seekingalpha_quant.data import supabase_db as db
    existing = {s["symbol"]: s["id"] for s in db.select("securities", {"select": "id,symbol",
                                                                       "market": "eq.US"})}
    new = []
    for code, d in data.items():
        sym = code.replace(".", "-")
        if sym not in existing and d:
            g = d["General"]
            new.append({"market": "US", "symbol": sym, "exchange": g.get("Exchange"),
                        "name": g.get("Name"), "sector": g.get("GicSector") or g.get("Sector"),
                        "currency": g.get("CurrencyCode")})
    with db.change_note("Buffett screen (all US listed common stocks): add securities missing from "
                        "the table, from EODHD exchange-symbol-list + fundamentals General"):
        if new:
            db.insert("securities", new)
    ids = {s["symbol"]: s["id"] for s in db.select("securities", {"select": "id,symbol", "market": "eq.US"})}
    rows = []
    stmt = {"Income_Statement": "income", "Balance_Sheet": "balance", "Cash_Flow": "cashflow"}
    for code, d in data.items():
        sid = ids.get(code.replace(".", "-"))
        if not d or not sid:
            continue
        for key, name in stmt.items():
            for date, s in d["yearly"][key].items():
                rows.append({"security_id": sid, "statement": name, "period_end": date,
                             "fiscal_period": f"FY{date[:4]}",
                             "accepted_at": s.get("filing_date") or date,
                             "data": s, "source": "eodhd"})
    with db.change_note("Buffett screen: EODHD yearly income/balance/cashflow for all US listed "
                        "common stocks (full history EODHD returns)"):
        db.upsert("fundamentals", rows, on_conflict="security_id,statement,period_end,accepted_at",
                  batch=500)
    print(f"securities added {len(new)}, fundamentals rows upserted {len(rows)}", flush=True)
    return db


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", action="store_true", help="write securities/fundamentals/summary to Supabase")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--symbols")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    uni = universe()
    if args.symbols:
        want = set(args.symbols.split(","))
        uni = [u for u in uni if u["Code"] in want]
    if args.limit:
        uni = uni[: args.limit]
    ty, ty_date = ten_year_yield()
    if ty is None:
        raise SystemExit("could not read the 10Y Treasury yield from EODHD")
    print(f"{len(uni)} US listed common stocks; 10Y yield {ty:.2%} ({ty_date})", flush=True)

    data = {}
    t0 = time.time()
    with cf.ThreadPoolExecutor(args.workers) as pool:
        futs = {pool.submit(fetch, u["Code"]): u["Code"] for u in uni}
        for i, fu in enumerate(cf.as_completed(futs), 1):
            data[futs[fu]] = fu.result()
            if i % 250 == 0:
                print(f"fetched {i}/{len(uni)} in {time.time() - t0:.0f}s", flush=True)

    results = []
    for u in uni:
        d = data.get(u["Code"])
        row = {"symbol": u["Code"], "name": u["Name"], "exchange": u["Exchange"]}
        if not d:
            row["status"] = "no_data"
        else:
            g = d["General"]
            row.update(sector=g.get("GicSector") or g.get("Sector"), industry=g.get("Industry"),
                       country=g.get("CountryISO"))
            if (g.get("GicSector") in FINANCIAL) or (g.get("Sector") in FINANCIAL):
                row["status"] = "excluded_financial"
            else:
                try:
                    row.update(evaluate(d, ty))
                except (ZeroDivisionError, st.StatisticsError, TypeError) as e:
                    row["status"] = f"error: {e}"
        results.append(row)

    results.sort(key=lambda r: -(r.get("total_score") if r.get("total_score") is not None else -1))
    cols = ["symbol", "name", "exchange", "sector", "industry", "country", "currency", "status",
            "years", "latest_fy", "total_score", "quality_score", "value_score", "quality_passed"] + \
        [f"s{i}" for i in range(1, 11)] + [f"c{i}" for i in range(1, 11)] + \
        ["c1_min_op_to_median", "c2_median_op_margin", "c3_median_rotic", "c4_cash_conversion",
         "c5_net_debt_to_op", "c6_owner_ps_old", "c6_owner_ps_new", "c6_cagr", "c7_share_change_5y",
         "c8_acq_proxy_5y", "c8_fcf_5y", "c8_acq_to_fcf_5y", "c9_median_gm", "c9_gm_range",
         "c10_owner_yield", "market_cap", "ev"]

    def fmt(x):
        if isinstance(x, float):
            return x if abs(x) == float("inf") else round(x, 4)
        return x

    with open(OUT / "results.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in results:
            wr.writerow({k: fmt(v) for k, v in r.items()})

    scored = [r for r in results if r.get("status") in ("ok", "ok_non_usd")]
    usd = [r for r in scored if r["status"] == "ok"]
    summary = {
        "as_of": time.strftime("%Y-%m-%d"), "universe": len(uni), "ten_year_yield": ty,
        "status_counts": {k: sum(str(r.get("status")) == k for r in results)
                          for k in sorted({str(r.get("status")) for r in results})},
        "pass_counts_scored": {f"c{i}": sum(bool(r[f"c{i}"]) for r in scored) for i in range(1, 10)},
        "c10_pass_usd": sum(bool(r["c10"]) for r in usd),
        "quality_all_9": [r["symbol"] for r in scored if r["quality_passed"] == 9],
        "quality_8": [r["symbol"] for r in scored if r["quality_passed"] == 8],
        "all_10": [r["symbol"] for r in usd if r["quality_passed"] == 9 and r["c10"]],
        "avg_partial_score": {f"s{i}": round(st.mean(r[f"s{i}"] for r in scored), 3) for i in range(1, 10)}
        if scored else {},
        "top30_total": [(r["symbol"], r["name"], r["total_score"], r["quality_score"], r["value_score"])
                        for r in usd[:30]],
        "candidates_q7_v05": [r["symbol"] for r in usd if r["quality_score"] >= 7 and r["value_score"] >= 0.5],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: summary[k] for k in ("status_counts", "pass_counts_scored", "c10_pass_usd")},
                     indent=2), flush=True)

    if args.db:
        db = write_db(data)
        with db.change_note("Buffett 10-criteria screen summary, all US listed common stocks (EODHD)"):
            db.insert("analysis_results", [{"analysis": "buffett_screen_us_all",
                                            "params": {"doc": "docs/buffett_criteria.md", "years": YEARS,
                                                       "source": "eodhd"},
                                            "result": summary}])


if __name__ == "__main__":
    main()

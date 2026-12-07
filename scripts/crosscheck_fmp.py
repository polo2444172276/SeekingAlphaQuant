"""Cross-check EODHD fundamentals against FMP for a list of stocks, and rescore them on FMP data.

Per stock and fiscal year (matched by period end within 10 days) compares revenue, operating
income, gross profit, net income, operating cash flow, capex, free cash flow, stock-based
compensation, total debt, cash & short-term investments, equity, goodwill + intangibles, total
assets. A field differs when |a-b| / max(|a|,|b|) > 5% (and the gap is over $1m).

Then converts FMP's statements to the EODHD layout and runs the same Buffett scoring
(seekingalpha_quant/scoring/buffett.py), so each stock gets total / quality / value scores from
both sources. Shares: FMP's diluted weighted average (EODHD uses period-end shares outstanding).
Analysts: EODHD AnalystRatings vs FMP analysts with an EPS estimate for a fiscal year ending
after today (FMP's older estimate rows are unreliable for small caps).

Usage: python scripts/crosscheck_fmp.py BACKFILL_DIR EODHD_CACHE [SYMBOLS_FILE]
       (default symbols: shortlist + total score >= 9 + both special-situation lists)
Writes data/crosscheck/fmp_vs_eodhd_fields.csv (every field-year compared),
       data/crosscheck/fmp_vs_eodhd_scores.csv (scores from both sources) and summary.json.
FMP responses are cached in BACKFILL_DIR/fmp/ (Starter plan: ~300 requests/min).
"""
import concurrent.futures as cf
import datetime as dt
import gzip
import json
import os
import statistics as st
import sys
import threading
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.scoring import buffett as bf  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "crosscheck"
FMP = "https://financialmodelingprep.com/stable/"
S = requests.Session()
S.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
_lock, _last = threading.Lock(), [0.0]

# (label, EODHD statement, EODHD field(s), FMP statement, FMP field)
FIELDS = [
    ("revenue", "Income_Statement", ["totalRevenue"], "income", "revenue"),
    ("gross_profit", "Income_Statement", ["grossProfit"], "income", "grossProfit"),
    ("operating_income", "Income_Statement", ["operatingIncome"], "income", "operatingIncome"),
    ("net_income", "Income_Statement", ["netIncome"], "income", "netIncome"),
    ("operating_cf", "Cash_Flow", ["totalCashFromOperatingActivities"], "cash", "operatingCashFlow"),
    ("capex", "Cash_Flow", ["capitalExpenditures"], "cash", "capitalExpenditure"),
    ("free_cf", "Cash_Flow", ["freeCashFlow"], "cash", "freeCashFlow"),
    ("sbc", "Cash_Flow", ["stockBasedCompensation"], "cash", "stockBasedCompensation"),
    ("total_debt", "Balance_Sheet", ["shortLongTermDebtTotal"], "balance", "totalDebt"),
    ("cash_st", "Balance_Sheet", ["cashAndShortTermInvestments"], "balance", "cashAndShortTermInvestments"),
    ("equity", "Balance_Sheet", ["totalStockholderEquity"], "balance", "totalStockholdersEquity"),
    ("goodwill_intang", "Balance_Sheet", ["goodWill", "intangibleAssets"], "balance", "goodwillAndIntangibleAssets"),
    ("total_assets", "Balance_Sheet", ["totalAssets"], "balance", "totalAssets"),
]


def fmp(path, cache_dir, **params):
    key = cache_dir / (path.replace("/", "_") + "_" + "_".join(f"{k}={v}" for k, v in sorted(params.items())) + ".json")
    if key.exists():
        return json.loads(key.read_text())
    for attempt in range(6):
        with _lock:   # ~4.5 requests/s, under the Starter limit
            wait = 0.22 - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            r = S.get(FMP + path, params=params, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 200:
            d = r.json()
            key.write_text(json.dumps(d))
            return d
        if r.status_code in (402, 403):
            key.write_text("null")
            return None
        time.sleep(2 ** attempt)
    return None


def fetch(sym, cache_dir):
    f = sym.replace(".", "-")   # FMP uses BRK-B style
    return {"income": fmp("income-statement", cache_dir, symbol=f, limit=15) or [],
            "balance": fmp("balance-sheet-statement", cache_dir, symbol=f, limit=15) or [],
            "cash": fmp("cash-flow-statement", cache_dir, symbol=f, limit=15) or [],
            "profile": (fmp("profile", cache_dir, symbol=f) or [None])[0],
            "estimates": fmp("analyst-estimates", cache_dir, symbol=f, period="annual", limit=10) or []}


def match_date(dates, d, days=10):
    d0 = dt.date.fromisoformat(d[:10])
    best = min(dates, key=lambda x: abs((dt.date.fromisoformat(x[:10]) - d0).days), default=None)
    return best if best and abs((dt.date.fromisoformat(best[:10]) - d0).days) <= days else None


SEC = requests.Session()
SEC.verify = S.verify
SEC.headers["User-Agent"] = "SeekingAlphaQuant research (data cross-check)"


def sec_shares(cik, cache_dir):
    """Shares outstanding from the latest 10-K/10-Q cover page (dei), summed over classes."""
    key = cache_dir / f"sec_dei_shares_{cik}.json"
    if key.exists():
        d = json.loads(key.read_text())
    else:
        time.sleep(0.12)
        r = SEC.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/"
                    "EntityCommonStockSharesOutstanding.json", timeout=60)
        d = r.json() if r.status_code == 200 else None
        key.write_text(json.dumps(d))
    if not d:
        return None, None
    xs = [x for x in d.get("units", {}).get("shares", []) if x.get("form") in ("10-K", "10-Q", "10-K/A", "10-Q/A")]
    if not xs:
        return None, None
    last = max(x["end"] for x in xs)
    if (dt.date.today() - dt.date.fromisoformat(last)).days > 200:
        return None, None   # stale: the company now reports shares per class only (with dimensions)
    at_last = [x for x in xs if x["end"] == last]
    newest = max(at_last, key=lambda x: x.get("filed", ""))["accn"]
    vals = {x["val"] for x in at_last if x["accn"] == newest}   # several classes in one filing
    return sum(vals), last


def to_eodhd_layout(f):
    """FMP statements -> the dict bf.score reads (General filled in by the caller)."""
    inc = {x["date"]: x for x in f["income"]}
    bal = {x["date"]: x for x in f["balance"]}
    cas = {x["date"]: x for x in f["cash"]}
    Y = {"Income_Statement": {}, "Balance_Sheet": {}, "Cash_Flow": {}}
    for d, i in inc.items():
        b, c = bal.get(d), cas.get(d)
        if not b or not c:
            continue
        Y["Income_Statement"][d] = {"totalRevenue": i.get("revenue"), "operatingIncome": i.get("operatingIncome"),
                                    "grossProfit": i.get("grossProfit"), "netIncome": i.get("netIncome"),
                                    "depreciationAndAmortization": c.get("depreciationAndAmortization"),
                                    "currency_symbol": i.get("reportedCurrency")}
        Y["Balance_Sheet"][d] = {"totalStockholderEquity": b.get("totalStockholdersEquity"),
                                 "totalAssets": b.get("totalAssets"),
                                 "commonStockSharesOutstanding": i.get("weightedAverageShsOutDil")
                                 or i.get("weightedAverageShsOut"),
                                 "goodWill": b.get("goodwill"), "intangibleAssets": b.get("intangibleAssets"),
                                 "cashAndShortTermInvestments": b.get("cashAndShortTermInvestments"),
                                 "shortLongTermDebtTotal": b.get("totalDebt")}
        Y["Cash_Flow"][d] = {"freeCashFlow": c.get("freeCashFlow"), "capitalExpenditures": c.get("capitalExpenditure"),
                             "stockBasedCompensation": c.get("stockBasedCompensation"),
                             "totalCashFromOperatingActivities": c.get("operatingCashFlow")}
    return Y


def main(backfill, cache_dir, symbols_file=None):
    backfill, cache_dir = Path(backfill), Path(cache_dir)
    fcache = backfill / "fmp"
    fcache.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sc = ROOT / "data" / "buffett_screen"
    if symbols_file:
        syms = [s.strip() for s in open(symbols_file) if s.strip()]
    else:
        a = pd.read_csv(sc / "shortlist_all.csv", low_memory=False)
        syms = set(pd.read_csv(sc / "shortlist.csv")["symbol"]) | set(a[a["total_score"] >= 9]["symbol"])
        syms |= set(pd.read_csv(sc / "special_trouble.csv")["symbol"])
        syms |= set(pd.read_csv(sc / "special_hidden_assets.csv")["symbol"])
        syms = sorted(str(s) for s in syms)
    res = pd.read_csv(sc / "results.csv", low_memory=False, keep_default_na=False, na_values=[""])
    res = res.set_index(res["symbol"].astype(str))
    ty = 0.0502   # 10Y yield used in the screen (2026-12-04)
    sec = json.loads(Path(os.environ.get("BUFFETT_SEC_ACQ", backfill.parent / "sec_acq.json")).read_text()) \
        if Path(os.environ.get("BUFFETT_SEC_ACQ", backfill.parent / "sec_acq.json")).exists() else {}
    print(f"{len(syms)} symbols", flush=True)

    with cf.ThreadPoolExecutor(4) as pool:
        data = dict(zip(syms, pool.map(lambda s: fetch(s, fcache), syms)))

    field_rows, score_rows = [], []
    today = dt.date.today().isoformat()
    for s in syms:
        f = data[s]
        ep = cache_dir / f"{s}.json.gz"
        e = json.loads(gzip.decompress(ep.read_bytes())) if ep.exists() else None
        fp = backfill / "fund" / f"{s}.US.json.gz"
        efund = json.loads(gzip.decompress(fp.read_bytes())) if fp.exists() else None
        row = {"symbol": s, "fmp_years": len(f["income"]), "eodhd_years": len(e["yearly"]["Income_Statement"]) if e else 0}
        if e and f["income"]:
            fmp_by = {k: {x["date"]: x for x in f[k]} for k in ("income", "balance", "cash")}
            n_cmp = n_diff = 0
            for d in sorted(e["yearly"]["Income_Statement"], reverse=True)[:10]:
                for label, est, efields, fst, ffield in FIELDS:
                    md = match_date(list(fmp_by[fst]), d)
                    if not md:
                        continue
                    ev = [bf.num(e["yearly"][est].get(d, {}).get(x)) for x in efields]
                    if all(v is None for v in ev):
                        continue
                    a = sum(v or 0 for v in ev)
                    b = bf.num(fmp_by[fst][md].get(ffield))
                    if b is None:
                        continue
                    if label == "capex":
                        a, b = abs(a), abs(b)
                    gap = abs(a - b)
                    rel = gap / max(abs(a), abs(b)) if max(abs(a), abs(b)) > 0 else 0.0
                    diff = rel > 0.05 and gap > 1e6
                    n_cmp += 1
                    n_diff += diff
                    field_rows.append({"symbol": s, "fiscal_end": d, "field": label, "eodhd": a, "fmp": b,
                                       "rel_diff": round(rel, 4), "differs": diff})
            row.update(fields_compared=n_cmp, fields_differ=n_diff,
                       share_differ=round(n_diff / n_cmp, 3) if n_cmp else None)
        # scores
        if s in res.index:
            r = res.loc[s]
            row.update(branch=r["branch"], eodhd_total=r["total_score"], eodhd_quality=r["quality_score"],
                       eodhd_value=r["value_score"])
        prof = f["profile"] or {}
        if f["income"] and e:
            view = {"General": e["General"], "MarketCapitalization": prof.get("marketCap"),
                    "yearly": to_eodhd_layout(f)}
            cik = str(e["General"].get("CIK") or "").zfill(10)
            try:
                r2 = bf.score(view, ty, sec.get(cik))
                row.update(fmp_branch=r2.get("branch"), fmp_status=r2.get("status"), fmp_total=r2.get("total_score"),
                           fmp_quality=r2.get("quality_score"), fmp_value=r2.get("value_score"))
            except (ZeroDivisionError, st.StatisticsError, TypeError, ValueError) as ex:
                row["fmp_status"] = f"error: {ex}"
        emcap = bf.num(((efund or {}).get("Highlights") or {}).get("MarketCapitalization")) or bf.num((e or {}).get("MarketCapitalization"))
        row.update(eodhd_mcap=emcap, fmp_mcap=prof.get("marketCap"),
                   mcap_rel_diff=round(abs(emcap - prof["marketCap"]) / max(emcap, prof["marketCap"]), 3)
                   if emcap and prof.get("marketCap") else None)
        cik = (e or {}).get("General", {}).get("CIK") or prof.get("cik")
        sh, sh_date = sec_shares(cik, fcache) if cik else (None, None)
        sec_mcap = sh * prof["price"] if sh and prof.get("price") else None
        row.update(sec_shares=sh, sec_shares_date=sh_date, sec_mcap=sec_mcap)
        # EODHD and FMP agree: keep EODHD (SEC cover counts can predate splits or cover one class).
        # They disagree: the one closer to SEC shares x price wins (EODHD got ADR ratios right,
        # FMP got Waters' share count right). No SEC count (20-F filers): EODHD.
        fm = prof.get("marketCap")
        if emcap and fm and abs(emcap - fm) <= 0.05 * max(emcap, fm):
            row["resolved_mcap"], row["mcap_source"] = emcap, "eodhd=fmp"
        elif emcap and fm and sec_mcap:
            row["resolved_mcap"], row["mcap_source"] = min(((emcap, "eodhd_by_sec"), (fm, "fmp_by_sec")),
                                                           key=lambda t: abs(t[0] - sec_mcap))
        else:
            row["resolved_mcap"], row["mcap_source"] = (emcap, "eodhd_only") if emcap else (fm, "fmp_only")
        ar = (efund or {}).get("AnalystRatings")
        row["eodhd_analysts"] = sum(int(ar.get(k) or 0) for k in ("StrongBuy", "Buy", "Hold", "Sell", "StrongSell")) \
            if isinstance(ar, dict) else None
        fut = [x for x in f["estimates"] if x.get("date", "") > today]
        row["fmp_analysts"] = max((int(x.get("numAnalystsEps") or 0) for x in fut), default=0)
        score_rows.append(row)

    fr = pd.DataFrame(field_rows)
    sr = pd.DataFrame(score_rows)
    sr["total_gap"] = (sr.get("fmp_total") - sr.get("eodhd_total")).round(2)
    fr.to_csv(OUT / "fmp_vs_eodhd_fields.csv", index=False)
    sr[["symbol", "eodhd_mcap", "fmp_mcap", "sec_mcap", "sec_shares", "sec_shares_date", "resolved_mcap",
        "mcap_source"]].to_csv(OUT / "mcap_resolved.csv", index=False)
    sr.sort_values("total_gap", key=lambda x: -x.abs()).to_csv(OUT / "fmp_vs_eodhd_scores.csv", index=False)
    both = sr.dropna(subset=["eodhd_total", "fmp_total"])
    summary = {
        "symbols": len(sr), "with_both_scores": len(both),
        "field_values_compared": int(len(fr)), "field_values_differ_5pct": int(fr["differs"].sum()) if len(fr) else 0,
        "differ_share_by_field": fr.groupby("field")["differs"].mean().round(3).to_dict() if len(fr) else {},
        "score_gap_abs_median": round(both["total_gap"].abs().median(), 2) if len(both) else None,
        "score_gap_over_1": int((both["total_gap"].abs() > 1).sum()),
        "score_gap_over_2": int((both["total_gap"].abs() > 2).sum()),
        "score_corr": round(both["eodhd_total"].corr(both["fmp_total"]), 3) if len(both) > 2 else None,
        "mcap_differ_10pct": int((sr["mcap_rel_diff"] > 0.10).sum()),
        "mcap_source_counts": sr["mcap_source"].value_counts().to_dict(),
        "analysts_both": int(sr[["eodhd_analysts", "fmp_analysts"]].notna().all(axis=1).sum()),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])

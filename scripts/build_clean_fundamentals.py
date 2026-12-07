"""Build the cleaned yearly fundamentals (EODHD checked against FMP, settled by SEC XBRL)
and the list of data-quality issues found on the way.

For every stock in the EODHD cache and every fiscal year, each field below gets one value:
  1. EODHD and FMP agree (within 5% or $1m)                    -> EODHD value, no issue
  2. a known vendor error applies (see RULES)                    -> the rule's value, issue logged
  3. they disagree                                               -> SEC XBRL (10-K, us-gaap) decides:
       the vendor value within 2% of SEC, else the SEC value     issue logged
  4. no FMP value                                                -> EODHD value (source "eodhd_only")
  5. disagree and no SEC value (foreign filers, unmapped fields) -> EODHD value, issue "unresolved"
Market caps come from data/crosscheck/mcap_resolved.csv (scripts/crosscheck_fmp.py).

Outputs (local, then with --upload to Storage bucket market-data + data_files rows):
  us/fundamentals/clean_yearly.parquet   symbol, cik, fiscal_end, filing_date, currency, the fields
                                         below, n_issues (fields of that row with an issue)
  us/fundamentals/data_issues.parquet    one row per issue (same columns as table data_quality_issues)
  with --db also inserts the issues into table data_quality_issues (db/migrations/2026-12-08_...).

Usage: python scripts/build_clean_fundamentals.py EODHD_CACHE FMP_DIR [--upload] [--db]
"""
import argparse
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.scoring.buffett import num  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "clean"

# field: (EODHD statement, EODHD key(s) summed, FMP statement, FMP key, SEC us-gaap tags tried in order)
FIELDS = {
    "revenue": ("Income_Statement", ["totalRevenue"], "income", "revenue",
                ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"]),
    "gross_profit": ("Income_Statement", ["grossProfit"], "income", "grossProfit", ["GrossProfit"]),
    "operating_income": ("Income_Statement", ["operatingIncome"], "income", "operatingIncome", ["OperatingIncomeLoss"]),
    "net_income": ("Income_Statement", ["netIncome"], "income", "netIncome", ["NetIncomeLoss"]),
    "dna": ("Cash_Flow", ["depreciation"], "cash", "depreciationAndAmortization",
            ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"]),
    "operating_cf": ("Cash_Flow", ["totalCashFromOperatingActivities"], "cash", "operatingCashFlow",
                     ["NetCashProvidedByUsedInOperatingActivities"]),
    "capex": ("Cash_Flow", ["capitalExpenditures"], "cash", "capitalExpenditure",
              ["PaymentsToAcquirePropertyPlantAndEquipment"]),
    "sbc": ("Cash_Flow", ["stockBasedCompensation"], "cash", "stockBasedCompensation", ["ShareBasedCompensation"]),
    "total_debt": ("Balance_Sheet", ["shortLongTermDebtTotal"], "balance", "totalDebt", []),
    "cash_st": ("Balance_Sheet", ["cashAndShortTermInvestments"], "balance", "cashAndShortTermInvestments", []),
    "equity": ("Balance_Sheet", ["totalStockholderEquity"], "balance", "totalStockholdersEquity", ["StockholdersEquity"]),
    "total_assets": ("Balance_Sheet", ["totalAssets"], "balance", "totalAssets", ["Assets"]),
    "goodwill": ("Balance_Sheet", ["goodWill"], "balance", "goodwill", ["Goodwill"]),
    "intangibles": ("Balance_Sheet", ["intangibleAssets"], "balance", "intangibleAssets",
                    ["IntangibleAssetsNetExcludingGoodwill"]),
    "shares": ("Balance_Sheet", ["commonStockSharesOutstanding"], None, None, []),
}
SIGNED_POSITIVE = {"capex"}   # vendors differ in sign convention; stored as a positive outflow

SEC = requests.Session()
SEC.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
SEC.headers["User-Agent"] = "SeekingAlphaQuant research (data cleaning)"


def sec_series(cik, tag, cache):
    """{fiscal year end: value} from 10-K annual facts of one us-gaap tag (cached)."""
    key = cache / f"sec_{int(cik):010d}_{tag}.json"
    if key.exists():
        d = json.loads(key.read_text())
    else:
        time.sleep(0.11)
        try:
            r = SEC.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/us-gaap/{tag}.json",
                        timeout=60)
            d = r.json() if r.status_code == 200 else None
        except (requests.RequestException, ValueError):
            return {}
        key.write_text(json.dumps(d))
    out = {}
    for unit, xs in ((d or {}).get("units") or {}).items():
        for x in xs:
            if x.get("form", "").startswith("10-K") and x.get("fp") == "FY":
                if "start" in x:   # flows: keep only ~one-year spans
                    days = (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days
                    if not 330 <= days <= 400:
                        continue
                out[x["end"]] = x["val"]   # later filings (restatements) overwrite earlier ones
    return out


CASH_INVEST_TAGS = ["ShortTermInvestments", "MarketableSecuritiesCurrent",
                    "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "HeldToMaturitySecuritiesCurrent"]


def sec_value(cik, field, fy, cache):
    """SEC 10-K value of a field for the fiscal year ending near fy, or None."""
    def one(tag):
        ser = sec_series(cik, tag, cache)
        m = near(ser, fy)
        return float(ser[m]) if m else None
    if field == "cash_st":   # cash + short-term investments / marketable securities
        cash = one("CashAndCashEquivalentsAtCarryingValue")
        if cash is None:
            return None
        inv = next((v for v in (one(t) for t in CASH_INVEST_TAGS) if v is not None), 0.0)
        return cash + inv
    for t in FIELDS[field][4]:
        v = one(t)
        if v is not None:
            return abs(v) if field in SIGNED_POSITIVE else v
    return None


def near(dates, d, days=10):
    d0 = dt.date.fromisoformat(d[:10])
    best = min(dates, key=lambda x: abs((dt.date.fromisoformat(x[:10]) - d0).days), default=None)
    return best if best and abs((dt.date.fromisoformat(best[:10]) - d0).days) <= days else None


def agree(a, b, rel=0.05, absol=1e6):
    return abs(a - b) <= max(rel * max(abs(a), abs(b)), absol)


def load_fmp(fmp_dir, sym):
    out = {}
    for kind, name in (("income", "income-statement"), ("balance", "balance-sheet-statement"),
                       ("cash", "cash-flow-statement")):
        p = Path(fmp_dir) / f"{name}_limit=15_symbol={sym.replace('.', '-')}.json"
        d = json.loads(p.read_text()) if p.exists() else None
        out[kind] = {x["date"]: x for x in d} if isinstance(d, list) else {}
    return out


def clean_symbol(sym, e, fmp, sec_cache, use_sec, sec_ciks=None):
    g = e["General"]
    e_cik = int(g["CIK"]) if str(g.get("CIK") or "").isdigit() else None
    cik = (sec_ciks or {}).get(sym) or e_cik   # SEC's ticker file wins: vendor CIKs go stale
    rows, issues = [], []
    if e_cik and cik != e_cik:
        issues.append({"symbol": sym, "cik": cik, "fiscal_end": None, "field": "cik",
                       "eodhd_value": e_cik, "fmp_value": None, "sec_value": cik, "chosen_value": cik,
                       "chosen_source": "sec_ticker_file", "issue": "eodhd_cik_wrong"})
    Y = e["yearly"]
    years = sorted(Y["Income_Statement"], reverse=True)
    for fy in years:
        inc, bal, cfl = (Y[k].get(fy, {}) for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow"))
        row = {"symbol": sym, "cik": cik, "fiscal_end": fy, "filing_date": inc.get("filing_date") or bal.get("filing_date"),
               "currency": inc.get("currency_symbol") or bal.get("currency_symbol")}
        stmt = {"Income_Statement": inc, "Balance_Sheet": bal, "Cash_Flow": cfl}
        fm = {k: (v[near(v, fy)] if near(v, fy) else None) for k, v in fmp.items()}
        fmp_cash_empty = fm["cash"] is not None and not (num(fm["cash"].get("operatingCashFlow"))
                                                          or num(fm["cash"].get("freeCashFlow")))
        for field, (est, ekeys, fst, fkey, tags) in FIELDS.items():
            ev = [num(stmt[est].get(k)) for k in ekeys]
            e_val = None if all(v is None for v in ev) else sum(v or 0 for v in ev)
            f_val = num(fm[fst].get(fkey)) if fst and fm.get(fst) else None
            if field == "cash_st" and e_val is None:
                e_val = num(bal.get("cash"))
            if field in SIGNED_POSITIVE:
                e_val = abs(e_val) if e_val is not None else None
                f_val = abs(f_val) if f_val is not None else None
            if fst == "cash" and fmp_cash_empty:
                f_val = None   # FMP's latest cash-flow year is sometimes all zeros: not a value
            gw = num(bal.get("goodWill")) or 0
            val, src, issue, s_val = e_val, ("eodhd=fmp" if f_val is not None else "eodhd_only"), None, None

            if e_val is None:
                val, src = f_val, ("fmp_only" if f_val is not None else None)   # a gap, not an error
            elif f_val is not None and not agree(e_val, f_val):
                # 1. SEC 10-K decides
                if use_sec and cik and row["currency"] in (None, "USD"):
                    s_val = sec_value(cik, field, fy, sec_cache)
                if s_val is not None:
                    if agree(e_val, s_val, 0.02, 1e5):
                        val, src, issue = e_val, "eodhd(sec)", "fmp_differs_from_sec"
                    elif agree(f_val, s_val, 0.02, 1e5):
                        val, src, issue = f_val, "fmp(sec)", "eodhd_differs_from_sec"
                    else:
                        val, src, issue = s_val, "sec", "both_vendors_differ_from_sec"
                # 2. no SEC value: known vendor errors
                elif field == "intangibles" and gw and agree(e_val, f_val + gw, 0.01):
                    val, src, issue = f_val, "fmp", "eodhd_intangibles_include_goodwill"
                elif field == "sbc" and e_val < 0:
                    val, src, issue = f_val, "fmp", "eodhd_sbc_negative"
                else:
                    val, src, issue = e_val, "eodhd", "unresolved_vendor_disagreement"
            elif f_val is None:   # EODHD only: apply the known-error rules
                if field == "intangibles" and gw > 0 and abs(e_val - gw) <= 0.005 * gw:
                    val, src, issue = 0.0, "rule", "eodhd_intangibles_equal_goodwill"
                elif field == "sbc" and e_val < 0:
                    val, src, issue = 0.0, "rule", "eodhd_sbc_negative"
            if issue:
                issues.append({"symbol": sym, "cik": cik, "fiscal_end": fy, "field": field,
                               "eodhd_value": e_val, "fmp_value": f_val, "sec_value": s_val,
                               "chosen_value": val, "chosen_source": src, "issue": issue})
            row[field] = val
        row["free_cf"] = (row["operating_cf"] - row["capex"]) if row.get("operating_cf") is not None \
            and row.get("capex") is not None else num(cfl.get("freeCashFlow"))
        rows.append(row)
    return rows, issues


def to_eodhd_layout(clean_rows, general, mcap):
    """Clean rows -> the dict seekingalpha_quant.scoring.buffett.score reads."""
    Y = {"Income_Statement": {}, "Balance_Sheet": {}, "Cash_Flow": {}}
    for r in clean_rows:
        d = r["fiscal_end"]
        Y["Income_Statement"][d] = {"totalRevenue": r["revenue"], "operatingIncome": r["operating_income"],
                                    "grossProfit": r["gross_profit"], "netIncome": r["net_income"],
                                    "depreciationAndAmortization": r["dna"], "currency_symbol": r["currency"],
                                    "filing_date": r["filing_date"]}
        Y["Balance_Sheet"][d] = {"totalStockholderEquity": r["equity"], "totalAssets": r["total_assets"],
                                 "commonStockSharesOutstanding": r["shares"], "goodWill": r["goodwill"],
                                 "intangibleAssets": r["intangibles"], "cashAndShortTermInvestments": r["cash_st"],
                                 "shortLongTermDebtTotal": r["total_debt"], "filing_date": r["filing_date"]}
        Y["Cash_Flow"][d] = {"freeCashFlow": r["free_cf"], "capitalExpenditures": r["capex"],
                             "stockBasedCompensation": r["sbc"],
                             "totalCashFromOperatingActivities": r["operating_cf"]}
    return {"General": general, "MarketCapitalization": mcap, "yearly": Y}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eodhd_cache")
    ap.add_argument("fmp_dir")
    ap.add_argument("--no-sec", action="store_true")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--db", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sec_cache = Path(a.fmp_dir).parent / "sec_concepts"
    sec_cache.mkdir(exist_ok=True)
    rows, issues = [], []
    from seekingalpha_quant.data.sec_ids import ticker_map
    sec_ciks = ticker_map(sec_cache.parent)
    files = sorted(Path(a.eodhd_cache).glob("*.json.gz"))
    for i, p in enumerate(files, 1):
        sym = p.name[:-8]
        e = json.loads(gzip.decompress(p.read_bytes()))
        r, iss = clean_symbol(sym, e, load_fmp(a.fmp_dir, sym), sec_cache, not a.no_sec, sec_ciks)
        rows += r
        issues += iss
        if i % 500 == 0:
            print(f"{i}/{len(files)} symbols, {len(issues)} issues", flush=True)
    clean = pd.DataFrame(rows)
    iss = pd.DataFrame(issues)
    iss["detected_on"] = dt.date.today().isoformat()
    iss["rule_doc"] = "scripts/build_clean_fundamentals.py; CLAUDE.md 'Cross-check data sources'"
    mc = ROOT / "data" / "crosscheck" / "mcap_resolved.csv"
    if mc.exists():
        m = pd.read_csv(mc)
        m = m[~m["mcap_source"].isin(["eodhd=fmp", "eodhd_only"])]
        iss = pd.concat([iss, pd.DataFrame({
            "symbol": m["symbol"], "cik": None, "fiscal_end": None, "field": "market_cap",
            "eodhd_value": m["eodhd_mcap"], "fmp_value": m["fmp_mcap"], "sec_value": m["sec_mcap"],
            "chosen_value": m["resolved_mcap"], "chosen_source": m["mcap_source"],
            "issue": "market_cap_vendors_disagree", "detected_on": dt.date.today().isoformat(),
            "rule_doc": "scripts/crosscheck_fmp.py (SEC shares x price decides)"})], ignore_index=True)
    n = iss[iss["fiscal_end"].notna()].groupby(["symbol", "fiscal_end"]).size().rename("n_issues")
    clean = clean.merge(n, left_on=["symbol", "fiscal_end"], right_index=True, how="left")
    clean["n_issues"] = clean["n_issues"].fillna(0).astype(int)
    clean.to_parquet(OUT / "clean_yearly.parquet", compression="zstd", index=False)
    iss.to_parquet(OUT / "data_issues.parquet", compression="zstd", index=False)
    print(json.dumps({"symbols": int(clean["symbol"].nunique()), "rows": len(clean), "issues": len(iss),
                      "by_issue": iss["issue"].value_counts().to_dict(),
                      "by_field": iss["field"].value_counts().to_dict()}, indent=1))

    if a.upload or a.db:
        from seekingalpha_quant.data import supabase_db as db
        with db.change_note("Cleaned yearly fundamentals: EODHD checked against FMP, settled by SEC XBRL; "
                            "issues logged (scripts/build_clean_fundamentals.py)"):
            if a.upload:
                for name, df in (("clean_yearly", clean), ("data_issues", iss)):
                    buf = io.BytesIO()
                    df.to_parquet(buf, compression="zstd", index=False)
                    data = buf.getvalue()
                    path = f"us/fundamentals/{name}.parquet"
                    db.upload(path, data)
                    db.upsert("data_files", [{"path": path, "market": "US", "kind": f"fundamentals_{name}",
                                              "year": None, "rows": len(df),
                                              "min_date": str(df["fiscal_end"].dropna().min()),
                                              "max_date": str(df["fiscal_end"].dropna().max()),
                                              "sha256": hashlib.sha256(data).hexdigest()}], on_conflict="path")
                    print("uploaded", path, f"{len(data)/1e6:.1f} MB", flush=True)
            if a.db:
                recs = json.loads(iss.to_json(orient="records"))
                db.insert("data_quality_issues", recs)
                print("inserted", len(recs), "issues", flush=True)


if __name__ == "__main__":
    main()

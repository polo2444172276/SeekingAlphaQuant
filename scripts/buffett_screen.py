"""Screen all US-listed common stocks with the 10 Buffett-style criteria in docs/buffett_criteria.md.

Data: EODHD (key injected by the session proxy; outside the cloud set EODHD_API_TOKEN).
  * universe: exchange-symbol-list/US, Type 'Common Stock' on NYSE / NASDAQ / NYSE MKT /
    NYSE ARCA / BATS (OTC and pink sheets excluded)
  * one fundamentals call per stock (10 API credits; ~6k stocks fit in the 100k daily quota)

Scoring is in seekingalpha_quant/scoring/buffett.py: each company is routed to a branch
(general / cyclical / bank / insurance; trusts, LPs and shells excluded) and each criterion
scores 0-1 (1 at the threshold, 0 at a floor, linear between). Quality 0-9, value 0-1.
Acquisition spend comes from SEC 10-K XBRL (scripts/sec_acquisitions.py, --sec) where filed.

Writes data/buffett_screen/results.csv and summary.json; with --db also
  * inserts missing names into `securities`,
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
from seekingalpha_quant.scoring import buffett as bf  # noqa: E402

EODHD = "https://eodhd.com/api/"
TOKEN = os.environ.get("EODHD_API_TOKEN")
OUT = Path(__file__).resolve().parents[1] / "data" / "buffett_screen"
CACHE = Path(os.environ.get("BUFFETT_CACHE", "/tmp/buffett_eodhd_cache"))
YEARS = 10
EXCHANGES = {"NYSE", "NASDAQ", "NYSE MKT", "NYSE ARCA", "BATS", "AMEX"}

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


# ---------- criteria: seekingalpha_quant/scoring/buffett.py ----------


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
    # Yearly statements are NOT uploaded raw: only the cross-checked us/fundamentals/clean_yearly.parquet
    # (scripts/build_clean_fundamentals.py --upload) is kept in Storage. See CLAUDE.md.
    print(f"securities added {len(new)}", flush=True)
    return db


def insurance_metrics(uni, data, cache):
    """{symbol: underwriting metrics} from SEC companyfacts for P&C-type insurers."""
    from seekingalpha_quant.data import sec_ids
    from seekingalpha_quant.data.sec_facts import companyfacts
    from seekingalpha_quant.scoring import insurance
    tmap = sec_ids.ticker_map(Path(cache).parent / "fdic" / "sec_ids")
    out = {}
    for u in uni:
        g = ((data.get(u["Code"]) or {}).get("General") or {})
        if g.get("Industry") not in insurance.PC_INDUSTRIES:
            continue
        cik = tmap.get(u["Code"]) or (int(g["CIK"]) if str(g.get("CIK") or "").isdigit() else None)
        m = insurance.metrics(companyfacts(cik, cache)) if cik else None
        if m:
            out[u["Code"]] = m
    print(f"insurance underwriting data for {len(out)} insurers", flush=True)
    return out


def fdic_metrics(uni, data, cache):
    """{symbol: FDIC metrics} for US banks and leveraged lenders that own an FDIC-insured bank."""
    from seekingalpha_quant.data import fdic, sec_ids
    cache = Path(cache)
    matcher = fdic.Matcher(fdic.institutions(cache))
    tmap = sec_ids.ticker_map(cache / "sec_ids")
    out, tried, unmatched = {}, 0, []
    for u in uni:
        d = data.get(u["Code"])
        ind = ((d or {}).get("General") or {}).get("Industry") or ""
        if not (ind in bf.BANK_INDUSTRIES or ind.startswith("Banks") or ind in bf.LEVERAGE_TEST_INDUSTRIES):
            continue
        sym = u["Code"]
        cik = tmap.get(sym) or (int(d["General"]["CIK"]) if str(d["General"].get("CIK") or "").isdigit() else None)
        info = sec_ids.filer_info(cik, cache / "sec_ids") if cik else None
        if info and not info["us"]:
            continue
        tried += 1
        hq = (info or {}).get("hq")
        key = fdic.OVERRIDES.get(sym) or matcher.match(
            [n for n in ((info or {}).get("name"), d["General"].get("Name")) if n],
            hq if hq and len(hq) == 2 else None)
        if not key:
            if ind.startswith("Banks"):
                unmatched.append(sym)
            continue
        m = fdic.metrics(fdic.history(key, cache))
        if m:
            out[sym] = {**m, "_key": f"{key[0]}:{key[1]}"}
    print(f"FDIC: {len(out)} of {tried} US financials own an insured bank; banks not matched: "
          f"{', '.join(unmatched) or 'none'}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", action="store_true", help="write securities/fundamentals/summary to Supabase")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--symbols")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--fmp-dir", help="FMP statement cache (scripts/crosscheck_fmp.py): patch goodwill, "
                    "intangibles and stock-based compensation from FMP where available")
    ap.add_argument("--mcap", help="data/crosscheck/mcap_resolved.csv: market caps checked against SEC")
    ap.add_argument("--clean", help="clean_yearly.parquet (scripts/build_clean_fundamentals.py): score the "
                    "cross-checked statements instead of raw EODHD")
    ap.add_argument("--fdic", help="cache dir for FDIC bank data: v3 financial rules (crisis, credit, "
                    "funding checks; stricter ROE/ROA; lenders without an insured bank are not banks)")
    ap.add_argument("--sec", default=os.environ.get("BUFFETT_SEC_ACQ"),
                    help="JSON from scripts/sec_acquisitions.py (cash paid for acquisitions, 10-K)")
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

    sec = json.loads(Path(args.sec).read_text()) if args.sec and Path(args.sec).exists() else {}
    print(f"SEC acquisition facts for {sum(bool(v.get('tag')) for v in sec.values())} CIKs", flush=True)
    mcap_fix = {}
    if args.mcap and Path(args.mcap).exists():
        import pandas as pd
        m = pd.read_csv(args.mcap).dropna(subset=["resolved_mcap"])
        mcap_fix = dict(zip(m["symbol"].astype(str), m["resolved_mcap"]))
    if args.fmp_dir:
        from seekingalpha_quant.data import fmp_merge
    clean = {}
    if args.clean:
        from seekingalpha_quant.data import clean_fundamentals
        clean = clean_fundamentals.load(args.clean)
        print(f"clean statements for {len(clean)} symbols", flush=True)
    fdic_m = fdic_metrics(uni, data, args.fdic) if args.fdic else None
    ins_m = insurance_metrics(uni, data, Path(args.fdic).parent / "sec_facts") if args.fdic else {}
    results = []
    for u in uni:
        d = data.get(u["Code"])
        row = {"symbol": u["Code"], "name": u["Name"], "exchange": u["Exchange"]}
        if not d:
            row["status"] = "no_data"
        else:
            g = d["General"]
            row.update(sector=g.get("GicSector") or g.get("Sector"), industry=g.get("Industry"),
                       country=g.get("CountryISO"), cik=g.get("CIK"), cusip=g.get("CUSIP"))
            cik = str(g.get("CIK") or "").zfill(10)
            if u["Code"] in clean:
                from seekingalpha_quant.data.clean_fundamentals import to_eodhd_layout
                d = {**d, "yearly": to_eodhd_layout(clean[u["Code"]], g, None)["yearly"]}
                row["fundamentals_source"] = "clean"
            elif args.fmp_dir:
                d = json.loads(json.dumps(d))   # don't touch the cached copy
                d, row["fmp_patched_years"] = fmp_merge.merge(d, args.fmp_dir, u["Code"])
            if u["Code"] in mcap_fix:
                row["mcap_eodhd"] = d.get("MarketCapitalization")
                d = {**d, "MarketCapitalization": mcap_fix[u["Code"]]}
            try:
                fd = None if fdic_m is None else fdic_m.get(u["Code"], {})
                if fd:
                    row["fdic_key"] = fd.pop("_key", None)
                row.update(bf.score(d, ty, sec.get(cik), fdic=fd, ins=ins_m.get(u["Code"])))
            except (ZeroDivisionError, st.StatisticsError, TypeError, ValueError) as e:
                row["status"] = f"error: {e}"
        results.append(row)

    results.sort(key=lambda r: -(r.get("total_score") if r.get("total_score") is not None else -1))
    cols = ["symbol", "name", "exchange", "sector", "industry", "country", "cik", "cusip", "currency",
            "branch", "status", "latest_fy", "total_score", "quality_score", "value_score",
            "quality_passed", "quality_count", "market_cap"]
    extra = sorted({k for r in results for k in r} - set(cols), key=lambda k: (not k.startswith("q_"), k))
    cols += extra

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
    usd = sorted((r for r in scored if r["status"] == "ok"), key=lambda r: -r["total_score"])
    by_branch = {}
    for b in ("general", "cyclical", "bank", "insurance"):
        rs = [r for r in usd if r["branch"] == b]
        qs = sorted({k for r in rs for k in r if k.startswith("q_")})
        by_branch[b] = {
            "scored_usd": len(rs),
            "all_quality_passed": [r["symbol"] for r in rs if r["quality_passed"] == r["quality_count"]],
            "avg_criterion": {k: round(st.mean(r[k] for r in rs if k in r), 3) for k in qs} if rs else {},
            "top20": [(r["symbol"], r["name"], r["total_score"], r["quality_score"], r["value_score"])
                      for r in rs[:20]],
            "candidates_q7_v05": [r["symbol"] for r in rs if r["quality_score"] >= 7 and r["value_score"] >= 0.5],
        }
    summary = {
        "as_of": time.strftime("%Y-%m-%d"), "universe": len(uni), "ten_year_yield": ty,
        "status_counts": {k: sum(str(r.get("status")) == k for r in results)
                          for k in sorted({str(r.get("status")) for r in results})},
        "branch_counts": {k: sum(r.get("branch") == k for r in scored)
                          for k in ("general", "cyclical", "bank", "insurance")},
        "c8_source_counts": {k: sum(r.get("acq_source") == k for r in scored) for k in ("sec", "goodwill_proxy")},
        "by_branch": by_branch,
        "top30_total": [(r["symbol"], r["name"], r["branch"], r["total_score"], r["quality_score"], r["value_score"])
                        for r in usd[:30]],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: summary[k] for k in ("status_counts", "branch_counts", "c8_source_counts")},
                     indent=2), flush=True)

    if args.db:
        db = write_db(data)
        with db.change_note("Buffett 10-criteria screen summary, all US listed common stocks (EODHD)"):
            db.insert("analysis_results", [{"analysis": "buffett_screen_us_all_v2",
                                            "params": {"doc": "docs/buffett_criteria.md", "years": YEARS,
                                                       "source": "eodhd"},
                                            "result": summary}])


if __name__ == "__main__":
    main()

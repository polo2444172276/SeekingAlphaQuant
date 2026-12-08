"""Backtest of the Buffett scoring pipeline on every US stock, point in time, 1995 on.

Question: does a high Buffett score (seekingalpha_quant/scoring/buffett.py), the shortlist rule
(scripts/buffett_shortlist.py) or the management scorecard (scripts/management_scores.py) pick
stocks that beat SPY? Until now the scores were only backtested on Berkshire's own holdings
(scripts/buffett_pit_scores.py).

Method
  Rebalance once a year on 30 April (year Y = 1995 ... latest; the analysis keeps years with at
  least 200 scored firms, 1999 on with the 2026-12 data: cash-flow statements start in 1989 and
  ten years are required). On that date T, for every US
  common stock in the EODHD fundamentals dump (listed and delisted):
  * statements: only fiscal years filed before T (EODHD `filing_date`; where it is missing or not
    after the period end, the fiscal year end + 90 days). Share counts for the market cap: the
    latest quarterly balance sheet filed before T (quarter end + 45 days if no filing date).
  * market cap = close on the last trading day <= T x that share count. EODHD restates share
    counts for later splits (Apple FY1985: 13.7bn shares), while `close` is the unadjusted
    price; so the close is put on the same basis (divided by every later split): splits are found
    from jumps of >= 20% in close / adjusted_close, and a split counts as "restated" unless the
    vendor's share count jumps by the split ratio around it (then the shares are as reported and
    the price is left alone for that split). Firms whose EODHD file has no share count at all
    (~460, mostly delisted 2009-2018, e.g. McAfee) use SEC XBRL shares outstanding (cover page,
    else basic weighted average; as reported, so later splits are applied; filed before T and
    for a period ending at most 400 days before T). EODHD volume is split-adjusted too, so dollar volume
    = split-adjusted close x volume.
  * 10-year Treasury yield: EODHD US10Y.GBOND monthly (local copy, --ten-year); a fixed 4.5% if
    the file is missing (printed and written to the summary).
  * scoring: bf.score(..., min_years=10) with the v2 financial rules (no FDIC / SEC underwriting
    data: those aren't point-in-time). Known vendor fixes are in the scorer: goodwill counted once
    when intangibles equal it, negative stock-based compensation treated as 0. SEC acquisition
    data are not used (criterion 8 uses the goodwill proxy).
  * management scorecard from the statements alone: incremental ROIC, value per retained dollar,
    buyback timing (= mgmt_skill) and the red-flag checks (buybacks offsetting SBC, dilution,
    debt-funded payouts, dividend not covered, cash hoard, investment cut). Impairments (SEC) and
    insider data (today's snapshot) are left out.
  * shortlist rule as in buffett_shortlist.py, point in time: quality >= 7, median daily dollar
    volume over 60 days between $0.1m and $10m (in 2025 dollars, deflated 2.5%/yr; the
    --no-attention variant only keeps the $0.1m floor), 1-year volatility <= 40%, one share class
    (no other symbol with the same CIK priced at T), banks excluded (they get their own list).
    The analyst-count filter can't be applied (no history of analyst counts).
  Survivorship: the EODHD dump only holds delisted firms that delisted from about 2009 on, so
  before 2010 the universe is survivors. Delisted firms whose EODHD file has no share count get
  SEC XBRL counts, which small filers only report from mid-2011; so read the `2012+` rows as the
  clean test.
  Universe: EODHD Type "Common Stock", US address (AddressData.Country / Address), statements in
  USD, scored (status ok, not a shell / trust / fund), priced at T and on the next trading day.
  "floor" universe: market cap >= $100m in 2025 dollars (deflated 2.5%/yr: $48m in 1995).
  Sanity filter against vendor share / price errors: raw close >= $1, market cap 1%-100x total
  assets and < $4.5tn. One symbol per CIK and year (the most traded). Industry / sector (and so
  the branch) are EODHD's current classification, not point in time.

Returns
  Entry at the first close after T (the score uses only what was public by T). Exit at the last
  close on or before T + h years (h = 1, 3, 5), EODHD dividend-adjusted closes, vs SPY total
  return over the same dates. A stock that stops trading inside the window is valued at its last
  close and the proceeds are put into SPY for the rest of the window (delisting returns are
  unknown: optimistic for bankruptcies, see delistings.csv). Excess = annualised stock return
  - annualised SPY return; means use excess returns clipped at the pooled 0.5% / 99.5% quantiles.
  3- and 5-year windows overlap (a new one starts every year), so their t-stats are overstated.

Usage
  python scripts/buffett_screen_backtest.py --fund-dir DIR --eod-dir DIR --spy SPY.json \
      [--ten-year us10y_monthly.json] [--work DIR] [--download] [--workers 4] [--reuse-panel]
  --fund-dir   local copy of Storage eodhd/fundamentals/exchange=US/*.parquet (symbol, fetched_at,
               json); --download fetches missing parts first (rerun after new parts arrive)
  --eod-dir    local copy of eodhd/eod/exchange=US/*.parquet (symbol, date, close,
               adjusted_close, volume)
  --spy        SPY daily prices as a JSON list of {date, adjusted_close}
  --work       where the panel (one row per stock and rebalance date, ~100 MB) is kept
  --reuse-panel  skip the scoring and rerun only the analysis on WORK/panel.parquet
Writes data/screen_backtest/*.csv and summary.md (data/screen_backtest/findings.md, the
hand-written reading of the results, is put at the top of summary.md when present: update it
after a rerun changes the numbers).
"""
import argparse
import bisect
import datetime as dt
import glob
import json
import math
import os
import re
import statistics as st
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from seekingalpha_quant.scoring import buffett as bf  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = ROOT / "data" / "screen_backtest"
FIRST_YEAR = 1995
HORIZONS = (1, 3, 5)
DEFLATE = 0.025          # yearly deflator for dollar thresholds given in 2025 dollars
FLOOR_2025 = 100e6
FIXED_TEN_YEAR = 0.045
STORAGE_PREFIX = "eodhd/fundamentals/exchange=US/"

PRICES = {}              # symbol -> (dates as int days, close, adjusted_close, volume); set before fork
SPY = None               # (dates as int days, adjusted_close)
TEN = None               # (dates as int days, yield as fraction) or None
SEC_SHARES = {}          # int CIK -> [(period end, filed, shares as reported)] from SEC XBRL
CFG = {}


# ---------------------------------------------------------------- loading
def download_parts(fund_dir):
    from concurrent.futures import ThreadPoolExecutor
    from seekingalpha_quant.data import supabase_db as db
    fund_dir.mkdir(parents=True, exist_ok=True)
    names, off = [], 0
    while True:
        r = db._req("POST", "/storage/v1/object/list/market-data",
                    json={"prefix": STORAGE_PREFIX, "limit": 1000, "offset": off}).json()
        names += [x["name"] for x in r if x["name"].endswith(".parquet")]
        if len(r) < 1000:
            break
        off += 1000
    todo = [n for n in names if not (fund_dir / n).exists()]

    def get(n):
        (fund_dir / n).write_bytes(db.download(STORAGE_PREFIX + n))
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(get, todo))
    print(f"fundamentals parts: {len(names)} in Storage, {len(todo)} downloaded", flush=True)


def day(d):
    return (d - dt.date(1970, 1, 1)).days


def load_prices(eod_dir, symbols):
    t = ds.dataset(sorted(glob.glob(str(Path(eod_dir) / "*.parquet")))).to_table(
        columns=["symbol", "date", "close", "adjusted_close", "volume"],
        filter=ds.field("symbol").isin(list(symbols)))
    df = t.to_pandas(strings_to_categorical=True)
    df["d"] = df["date"].values.astype("datetime64[D]").astype(np.int64)
    df = df.sort_values(["symbol", "d"]).drop_duplicates(["symbol", "d"], keep="last")
    df = df[(df["close"] > 0) & (df["adjusted_close"] > 0)]
    codes = df["symbol"].cat.codes.values
    cats = df["symbol"].cat.categories
    cut = np.flatnonzero(np.diff(codes)) + 1
    d, c, a, v = (df["d"].values, df["close"].values.astype(float),
                  df["adjusted_close"].values.astype(float), df["volume"].values.astype(float))
    out = {}
    for lo, hi in zip(np.r_[0, cut], np.r_[cut, len(df)]):
        out[cats[codes[lo]]] = (d[lo:hi], c[lo:hi], a[lo:hi], v[lo:hi])
    return out


def load_series(path, field):
    x = json.loads(Path(path).read_text())
    x = sorted((day(dt.date.fromisoformat(r["date"][:10])), float(r[field])) for r in x if r.get(field) is not None)
    return np.array([a for a, _ in x]), np.array([b for _, b in x])


def sec_share_points(cik, cache):
    """Shares outstanding as reported to the SEC (XBRL, 2009 on): the cover-page count
    (dei:EntityCommonStockSharesOutstanding), else basic weighted-average shares."""
    from seekingalpha_quant.data.sec_facts import _S
    p = Path(cache) / f"{int(cik)}.json"
    if not p.exists():
        out = []
        for ns, tag in (("dei", "EntityCommonStockSharesOutstanding"),
                        ("us-gaap", "WeightedAverageNumberOfSharesOutstandingBasic")):
            for i in range(4):
                r = _S.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/{ns}/{tag}.json",
                           timeout=60)
                time.sleep(0.12)                       # SEC asks for <= 10 requests a second
                if r.status_code in (200, 404):
                    break
                time.sleep(2 ** i)
            if r.status_code == 200:
                out = [(x["end"], x.get("filed") or x["end"], float(x["val"]))
                       for x in r.json().get("units", {}).get("shares", []) if x.get("val")]
                if out:
                    break
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(out))
    return sorted((d_(e), d_(f), v) for e, f, v in json.loads(p.read_text()) if v > 0)


def last_le(dates, t):
    return int(np.searchsorted(dates, t, side="right")) - 1


# ---------------------------------------------------------------- point in time
def d_(s):
    return dt.date.fromisoformat(s[:10])


def available(entry, date, lag):
    f = entry.get("filing_date")
    if f and d_(f) > d_(date):
        return d_(f)
    return d_(date) + dt.timedelta(days=lag)


def pit_view(fin, T):
    """Yearly statements filed before T (strictly)."""
    return {k: {date: e for date, e in ((fin.get(k) or {}).get("yearly") or {}).items()
                if available(e, date, 90) < T}
            for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow")}


def share_points(fin):
    """(period date, available date, shares) from quarterly and yearly balance sheets."""
    pts = []
    for per, lag in (("quarterly", 45), ("yearly", 90)):
        for date, e in ((fin.get("Balance_Sheet") or {}).get(per) or {}).items():
            sh = bf.num(e.get("commonStockSharesOutstanding"))
            if sh and sh > 0:
                pts.append((d_(date), available(e, date, lag), sh))
    return sorted(pts)


def detect_splits(close, adj):
    """[(index of first post-split day, ratio)], ratio > 1 for a forward split."""
    f = close / adj
    step = f[1:] / f[:-1]
    out = []
    for i in np.flatnonzero((step > 1.2) | (step < 1 / 1.2)) + 1:
        before = np.median(f[max(i - 5, 0):i])
        after = np.median(f[i:i + 5])
        r = before / after
        if r > 1.18 or r < 1 / 1.18:     # persistent, not a one-day glitch
            out.append((int(i), float(r)))
    return out


def classify_splits(splits, dates, pts):
    """Mark each split restated (vendor share counts already on today's basis) or as_reported."""
    res = []
    for i, r in splits:
        sd = dt.date(1970, 1, 1) + dt.timedelta(days=int(dates[i]))
        pre = [p for p in pts if sd - dt.timedelta(days=200) <= p[0] < sd]
        post = [p for p in pts if sd <= p[0] <= sd + dt.timedelta(days=200)]
        kind = "restated"
        if pre and post:
            jump = post[0][2] / pre[-1][2]
            if 0.75 * r <= jump <= 1.33 * r and not (0.8 <= jump <= 1.25):
                kind = "as_reported"
        res.append((i, r, kind))
    return res


def split_basis_close(close, splits, kinds=("restated",)):
    """Close on the basis of today's share count: divided by every later split of the given kinds
    (a 2:1 split halves the price; the vendor's restated share counts are doubled before it)."""
    fac = np.ones(len(close))
    for i, r, kind in splits:
        if kind in kinds:
            fac[:i] /= r
    return close * fac


def us_address(g):
    c = (g.get("AddressData") or {}).get("Country")
    if c:
        return c in ("United States", "USA", "US")
    a = g.get("Address") or ""
    return bool(re.search(r"United States|USA\b|, [A-Z]{2},? \d{5}", a))


def mgmt_rows(view):
    inc, bal, cfs = view["Income_Statement"], view["Balance_Sheet"], view["Cash_Flow"]
    z = bf.z
    rows = []
    for k in sorted((k for k in inc if k in bal and k in cfs), reverse=True)[:10]:
        i, b, c = inc[k], bal[k], cfs[k]
        debt = bf.num(b.get("shortLongTermDebtTotal"))
        rows.append({"fiscal_end": k, "equity": z(b.get("totalStockholderEquity")),
                     "total_debt": debt if debt is not None else z(b.get("shortTermDebt")) + z(b.get("longTermDebt")),
                     "cash_st": bf.first(b.get("cashAndShortTermInvestments"), b.get("cash")) or 0.0,
                     "operating_income": z(i.get("operatingIncome")), "net_income": z(i.get("netIncome")),
                     "shares": z(b.get("commonStockSharesOutstanding")), "sbc": z(c.get("stockBasedCompensation")),
                     "operating_cf": z(c.get("totalCashFromOperatingActivities")),
                     "capex": z(c.get("capitalExpenditures")), "total_assets": z(b.get("totalAssets")),
                     "revenue": z(i.get("totalRevenue"))})
    return rows


def ten_year(t):
    if TEN is None:
        return FIXED_TEN_YEAR
    i = max(last_le(TEN[0], t), 0)
    return TEN[1][i] / 100


def spy_at(t):
    i = last_le(SPY[0], t)
    return SPY[1][i] if i >= 0 else np.nan


def process(sym, fund):
    import management_scores as ms
    g = fund.get("General") or {}
    fin = fund.get("Financials") or {}
    P = PRICES.get(sym)
    if P is None or not fin:
        return []
    dates, close, adj, vol = P
    pts = share_points(fin)
    splits = classify_splits(detect_splits(close, adj), dates, pts)
    rclose = split_basis_close(close, splits)
    # EODHD volume is split-adjusted: dollar volume needs the price on the same basis
    sclose = split_basis_close(close, splits, ("restated", "as_reported"))
    pxdf = None
    meta = {"symbol": sym, "name": g.get("Name"), "exchange": g.get("Exchange"), "type": g.get("Type"),
            "us_address": us_address(g), "industry": g.get("Industry"), "sector": g.get("Sector"),
            "cik": g.get("CIK"), "is_delisted": bool(g.get("IsDelisted")), "delisted_date": g.get("DelistedDate"),
            "n_splits_restated": sum(k == "restated" for *_, k in splits),
            "n_splits_as_reported": sum(k == "as_reported" for *_, k in splits)}
    rows = []
    data_end = CFG["data_end"]
    for Y in range(FIRST_YEAR, CFG["last_year"] + 1):
        T = dt.date(Y, 4, 30)
        t = day(T)
        i = last_le(dates, t)
        if i < 0 or t - dates[i] > 10 or i + 1 >= len(dates) or dates[i + 1] - t > 10:
            continue
        view = pit_view(fin, T)
        if not view["Income_Statement"]:
            continue
        row = dict(meta, year=Y, close=float(close[i]))
        # shares: latest point available before T
        best = None
        for per, av, sh in pts:
            if av < T and (best is None or per > best[0]):
                best = (per, av, sh)
        mcap = None
        if best is None and SEC_SHARES.get(int(g.get("CIK") or 0)):
            sec = [x for x in SEC_SHARES[int(g["CIK"])] if x[1] < T and x[0] >= T - dt.timedelta(days=400)]
            if sec:
                end, _, sh = max(sec)
                k = 1.0
                for j, r, kind in splits:      # SEC counts are as reported: apply later splits
                    if day(end) < dates[j] <= t:
                        k *= r
                mcap = float(close[i] * sh * k)
                row["shares_date"], row["shares_source"] = str(end), "sec"
        if best:
            row["shares_source"] = "eodhd"
            k = 1.0
            for j, r, kind in splits:      # as-reported split between the share date and T
                if kind == "as_reported" and day(best[0]) < dates[j] <= t:
                    k *= r
            mcap = float(rclose[i] * best[2] * k)
            row["shares_date"] = str(best[0])
        ty = ten_year(t)
        try:
            res = bf.score({"General": g, "yearly": view, "MarketCapitalization": mcap or 0.0}, ty, None,
                           min_years=CFG["min_years"])
        except (ZeroDivisionError, st.StatisticsError, TypeError, ValueError, OverflowError) as e:
            res = {"status": f"error: {type(e).__name__}"}
        latest = max(view["Income_Statement"])
        lb = view["Balance_Sheet"].get(max(view["Balance_Sheet"])) if view["Balance_Sheet"] else {}
        row["total_assets"] = bf.num((lb or {}).get("totalAssets"))
        row["revenue"] = bf.num(view["Income_Statement"][latest].get("totalRevenue"))
        row.update(market_cap=mcap, ten_year_yield=ty, latest_fy_available=latest,
                   latest_fy_avail_date=str(available(view["Income_Statement"][latest], latest, 90)))
        for kk in ("branch", "status", "years_used", "latest_fy", "quality_score", "value_score", "total_score",
                   "quality_passed", "currency"):
            row[kk] = res.get(kk)
        for kk, v in res.items():
            if kk.startswith("q_"):
                row[kk] = v
        if res.get("status") != "ok":
            rows.append(row)
            continue
        # price metrics at T (shortlist filters)
        lo = max(i - 59, 0)
        row["adv_usd"] = float(np.median(sclose[lo:i + 1] * vol[lo:i + 1]))
        lo = max(i - 251, 0)
        a = adj[lo:i + 1]
        if len(a) >= 120:
            lr = np.diff(np.log(a))
            row["vol_1y"] = float(np.std(lr, ddof=1) * math.sqrt(252))
        # forward returns: entry first close after T
        e = i + 1
        row["entry_date"] = str(np.datetime64(int(dates[e]), "D"))
        s0 = spy_at(dates[e])
        for h in HORIZONS:
            tgt = day(dt.date(Y + h, 4, 30))
            if tgt > data_end:
                continue
            k = last_le(dates, tgt)
            delisted = dates[-1] < tgt - 10
            r = adj[k] / adj[e]
            if delisted:   # proceeds into SPY for the rest of the window
                r *= spy_at(tgt) / spy_at(dates[k])
                row[f"delist_{h}"] = True
                row[f"delist_date_{h}"] = str(np.datetime64(int(dates[k]), "D"))
                row[f"last_close_{h}"] = float(close[k])
                row[f"ret_to_delist_{h}"] = float(adj[k] / adj[e] - 1)
            else:
                row[f"delist_{h}"] = False
            rs = spy_at(tgt) / s0
            row[f"tsr_{h}"] = float(r ** (1 / h) - 1)
            row[f"spy_{h}"] = float(rs ** (1 / h) - 1)
            row[f"exc_{h}"] = row[f"tsr_{h}"] - row[f"spy_{h}"]
        # management scorecard from the statements
        mr = mgmt_rows(view)
        if len(mr) >= 6:
            if pxdf is None:
                idx = pd.to_datetime(dates.astype("datetime64[D]"))
                pxdf = pd.DataFrame({"close": rclose, "adjusted_close": rclose}, index=idx)
            cf = view["Cash_Flow"]
            try:
                m = {}
                m.update(ms.capital_metrics(sym, mr, cf, pxdf, None, {}))
                m.update(ms.allocation_metrics(mr, cf, view["Income_Statement"], res["branch"]))
                sc = ms.score(m)
                for kk in ("incr_roic", "value_per_retained", "buyback_timing", "share_cagr", "debt_funded"):
                    if kk in m and m[kk] is not None and np.isfinite(m[kk]):
                        row["m_" + kk] = float(m[kk])
                row.update(mgmt_skill=sc["mgmt_skill"], mgmt_score=sc["mgmt_score"],
                           n_red_flags=sc["n_red_flags"], red_flags=sc["red_flags"],
                           mgmt_components=sc["mgmt_components"])
            except (ZeroDivisionError, st.StatisticsError, TypeError, ValueError, KeyError, IndexError):
                pass
        rows.append(row)
    return rows


def scan_part(path):
    """CIKs of common stocks whose EODHD file has no share count at all."""
    t = pq.read_table(path, columns=["symbol", "json"])
    out = []
    for sym, js in zip(t.column("symbol").to_pylist(), t.column("json").to_pylist()):
        if sym not in CFG["keep"] or CFG["keep"][sym] != path or sym not in PRICES:
            continue
        try:
            fund = json.loads(js)
        except (TypeError, ValueError):
            continue
        g = fund.get("General") or {}
        fin = fund.get("Financials") or {}
        n_years = len(((fin.get("Income_Statement") or {}).get("yearly") or {}))
        if g.get("Type") == "Common Stock" and g.get("CIK") and n_years >= CFG["min_years"] \
                and not share_points(fin):
            out.append(int(g["CIK"]))
    return out


def run_part(path):
    t = pq.read_table(path, columns=["symbol", "fetched_at", "json"])
    rows = []
    for sym, js in zip(t.column("symbol").to_pylist(), t.column("json").to_pylist()):
        if sym not in CFG["keep"] or CFG["keep"][sym] != path:
            continue
        try:
            fund = json.loads(js)
        except (TypeError, ValueError):
            continue
        if (fund.get("General") or {}).get("Type") != "Common Stock":
            continue
        rows += process(sym, fund)
    return rows


def build_panel(a):
    global PRICES, SPY, TEN
    files = sorted(glob.glob(str(Path(a.fund_dir) / "*.parquet")))
    # newest fetch per symbol wins (a later run may refetch a symbol into a new part)
    keep, when = {}, {}
    for f in files:
        t = pq.read_table(f, columns=["symbol", "fetched_at"])
        for s, w in zip(t.column("symbol").to_pylist(), t.column("fetched_at").to_pylist()):
            if s not in when or (w or "") > when[s]:
                keep[s], when[s] = f, w or ""
    print(f"{len(files)} fundamentals parts, {len(keep)} symbols", flush=True)
    t0 = time.time()
    PRICES = load_prices(a.eod_dir, keep.keys())
    print(f"prices for {len(PRICES)} symbols in {time.time() - t0:.0f}s", flush=True)
    SPY = load_series(a.spy, "adjusted_close")
    if a.ten_year and Path(a.ten_year).exists():
        TEN = load_series(a.ten_year, "close")
    else:
        print(f"WARNING: no 10-year yield file; using a fixed {FIXED_TEN_YEAR:.1%}", flush=True)
    data_end = int(SPY[0][-1])
    last_year = (dt.date(1970, 1, 1) + dt.timedelta(days=data_end)).year
    last_year = last_year if dt.date(last_year, 5, 10) <= dt.date(1970, 1, 1) + dt.timedelta(days=data_end) \
        else last_year - 1
    CFG.update(keep=keep, data_end=data_end, last_year=last_year, min_years=a.min_years)
    if a.sec_cache:
        with Pool(a.workers) as pool:
            ciks = sorted({c for r in pool.imap_unordered(scan_part, files) for c in r})
        print(f"{len(ciks)} companies without EODHD share counts: SEC XBRL shares", flush=True)
        for c in ciks:
            SEC_SHARES[c] = sec_share_points(c, a.sec_cache)
        print(f"  {sum(bool(v) for v in SEC_SHARES.values())} with SEC share counts", flush=True)
    rows = []
    t0 = time.time()
    with Pool(a.workers) as pool:
        for n, r in enumerate(pool.imap_unordered(run_part, files), 1):
            rows += r
            if n % 10 == 0:
                print(f"  {n}/{len(files)} parts, {len(rows)} rows, {time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    df["ten_year_source"] = "US10Y.GBOND monthly" if TEN is not None else f"fixed {FIXED_TEN_YEAR}"
    return df


# ---------------------------------------------------------------- analysis
def floor(y):
    return FLOOR_2025 / (1 + DEFLATE) ** (2025 - y)


def tstat(x):
    x = pd.Series(x).dropna()
    return x.mean() / x.std() * math.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else np.nan


PERIODS = (("1999-2006", 1995, 2006), ("2007+", 2007, 2100), ("2012+", 2012, 2100), ("all", 1995, 2100))
MIN_FIRMS = 200          # rebalance years with fewer scored firms are left out of the analysis
GROUPS = {"all": None, "general+cyclical": ("general", "cyclical"), "bank+insurance": ("bank", "insurance")}


def sane(p):
    """Drop vendor share-count / price errors: raw close >= $1 (also the usual penny-stock cut),
    market cap below $4.5tn and between 1% and 100x total assets."""
    ma = p["market_cap"] / p["total_assets"]
    return (p["close"] >= 1) & (p["market_cap"] < 4.5e12) & ma.between(0.01, 100)


def universe(p, with_floor):
    u = p[(p["status"] == "ok") & p["us_address"] & (p["market_cap"] > 0) & sane(p)].copy()
    # one row per company and year: other share classes / listed warrants under the same CIK
    # (Chesapeake had four "common stock" symbols) keep only the most traded symbol
    u["n_classes"] = u.groupby(["year", "cik"])["symbol"].transform("size").where(u["cik"].notna(), 1)
    has = u["cik"].notna()
    u = pd.concat([u[has].sort_values("adv_usd", ascending=False).drop_duplicates(["year", "cik"]), u[~has]])
    if with_floor:
        u = u[u["market_cap"] >= u["year"].map(floor)]
    return u


def clip_returns(p):
    for h in HORIZONS:
        c = f"exc_{h}"
        if c in p:
            lo, hi = p[c].quantile([0.005, 0.995])
            p[c + "_c"] = p[c].clip(lo, hi)
    return p


def per_year_quintiles(u, score, h, how="mean"):
    c = f"exc_{h}_c"
    x = u[u[c].notna() & u[score].notna()].copy()
    x["q"] = x.groupby("year")[score].transform(
        lambda v: pd.qcut(v.rank(method="first"), 5, labels=False) + 1 if len(v) >= 25 else np.nan)
    return x[x["q"].notna()].groupby(["year", "q"])[c].agg(how).unstack()


def analyse(p, ten_source):
    OUT.mkdir(parents=True, exist_ok=True)
    p = clip_returns(p.copy())
    ok = p[(p["status"] == "ok") & p["us_address"] & (p["market_cap"] > 0)].drop_duplicates(["year", "cik"])
    n_fy = ok[sane(ok)].groupby("year").size()
    years = n_fy[n_fy >= MIN_FIRMS].index
    CFG["sanity_dropped"] = int((~sane(ok)).sum())
    CFG["sanity_total"] = len(ok)
    CFG["years_used"] = (int(years.min()), int(years.max()))
    CFG["years_dropped"] = {int(y): int(n) for y, n in n_fy[n_fy < MIN_FIRMS].items()}
    cov_all = p
    p = p[p["year"].isin(years)]
    U = {"no floor": universe(p, False), "floor $100m real": universe(p, True)}

    # coverage
    cov = []
    for y, g in cov_all.groupby("year"):
        u0, u1 = U["no floor"], U["floor $100m real"]
        cov.append({"year": y, "priced_with_statements": len(g),
                    "scored_ok": int((g["status"] == "ok").sum()),
                    "insufficient_history": int((g["status"] == "insufficient_history").sum()),
                    "excluded": int(g["status"].fillna("").str.startswith("excluded").sum()),
                    "universe": int((u0["year"] == y).sum()), "universe_floor": int((u1["year"] == y).sum()),
                    "floor_usd_m": round(floor(y) / 1e6, 1),
                    "with_1y_return": int(((u0["year"] == y) & u0["exc_1"].notna()).sum()),
                    "delisted_within_1y": int(((u0["year"] == y) & (u0["delist_1"] == True)).sum()),  # noqa: E712
                    "banks_insurers": int(((u0["year"] == y) & u0["branch"].isin(["bank", "insurance"])).sum()),
                    "median_quality": round(u0.loc[u0["year"] == y, "quality_score"].median(), 2)})
    cov = pd.DataFrame(cov)
    cov.to_csv(OUT / "coverage_by_year.csv", index=False)

    # quintiles (equal-weighted mean excess, mean across years) and IC
    qrows, icrows, qyear = [], [], []
    for uname, u in U.items():
        for gname, br in GROUPS.items():
            ug = u if br is None else u[u["branch"].isin(br)]
            for score in ("total_score", "quality_score", "value_score", "mgmt_score"):
                for h in HORIZONS:
                    c = f"exc_{h}_c"
                    yq = per_year_quintiles(ug, score, h)
                    ym = per_year_quintiles(ug, score, h, "median")
                    x = ug[ug[c].notna() & ug[score].notna()]
                    ic = x.groupby("year").apply(
                        lambda d: d[score].rank().corr(d[c].rank()) if len(d) >= 25 else np.nan).dropna()
                    if h == 1 and gname == "all" and score != "mgmt_score":
                        z = yq.copy()
                        z.columns = [f"Q{int(k)}" for k in z.columns]
                        qyear.append(z.assign(universe=uname, score=score).reset_index())
                    for lab, lo, hi in PERIODS:
                        sel = yq[(yq.index >= lo) & (yq.index <= hi)]
                        if h > 1:
                            sel = sel[sel.index <= cov["year"].max() - h]
                        if sel.empty or sel.shape[1] < 5:
                            continue
                        d = sel[5] - sel[1]
                        sm = ym.loc[sel.index]
                        dm = sm[5] - sm[1]
                        qrows.append({"universe": uname, "group": gname, "score": score, "horizon": h,
                                      "period": lab, "years": len(sel),
                                      **{f"Q{k}": sel[k].mean() for k in range(1, 6)},
                                      "Q5_minus_Q1": d.mean(), "t_Q5_Q1": tstat(d),
                                      "Q5_beats_Q1_share": (d > 0).mean(),
                                      **{f"Q{k}_median": sm[k].mean() for k in range(1, 6)},
                                      "Q5_minus_Q1_median": dm.mean(), "t_Q5_Q1_median": tstat(dm),
                                      "n_per_year": len(x[(x.year >= lo) & (x.year <= hi)]) / max(len(sel), 1)})
                        icp = ic[(ic.index >= lo) & (ic.index <= hi)]
                        icrows.append({"universe": uname, "group": gname, "score": score, "horizon": h,
                                       "period": lab, "years": len(icp), "ic": icp.mean(), "ic_t": tstat(icp),
                                       "ic_positive_share": (icp > 0).mean()})
    qt = pd.DataFrame(qrows)
    qt.to_csv(OUT / "quintiles.csv", index=False)
    ict = pd.DataFrame(icrows)
    ict.to_csv(OUT / "ic.csv", index=False)
    pd.concat(qyear).to_csv(OUT / "quintiles_by_year_1y.csv", index=False)

    # quality-score buckets (0-9) with delisting counts
    bins = [-0.01, 3, 5, 6, 7, 8, 9.01]
    labels = ["0-3", "3-5", "5-6", "6-7", "7-8", "8-9"]
    brows, drows = [], []
    for uname, u in U.items():
        for gname, br in (("general+cyclical", ("general", "cyclical")), ("bank+insurance", ("bank", "insurance")),
                          ("all", None)):
            ug = u if br is None else u[u["branch"].isin(br)]
            ug = ug.assign(bucket=pd.cut(ug["quality_score"], bins, labels=labels))
            for h in HORIZONS:
                c = f"exc_{h}_c"
                x = ug[ug[c].notna()]
                if h > 1:
                    x = x[x.year <= cov["year"].max() - h]
                for lab, lo, hi in PERIODS:
                    xp = x[(x.year >= lo) & (x.year <= hi)]
                    yb = xp.groupby(["year", "bucket"], observed=True)[c].mean().unstack()
                    for b in labels:
                        if b not in yb:
                            continue
                        xb = xp[xp.bucket == b]
                        brows.append({"universe": uname, "group": gname, "horizon": h, "period": lab, "bucket": b,
                                      "n": len(xb), "years": int(yb[b].notna().sum()),
                                      "mean_excess_avg_of_years": yb[b].mean(), "t": tstat(yb[b]),
                                      "median_excess_pooled": xb[c].median(),
                                      "beat_spy_share": (xb[c] > 0).mean(),
                                      "delisted_share": xb[f"delist_{h}"].astype(float).mean()})
                    if lab == "all":
                        for b in labels:
                            xb = xp[(xp.bucket == b) & (xp[f"delist_{h}"] == True)]  # noqa: E712
                            if not len(xb):
                                continue
                            rr = xb[f"ret_to_delist_{h}"]
                            drows.append({"universe": uname, "group": gname, "horizon": h, "bucket": b,
                                          "n_scored": int((xp.bucket == b).sum()), "n_delisted": len(xb),
                                          "delisted_share": len(xb) / max((xp.bucket == b).sum(), 1),
                                          "delisted_below_1usd": int((xb[f"last_close_{h}"] < 1).sum()),
                                          "delisted_after_fall_over_50pct": int((rr < -0.5).sum()),
                                          "delisted_with_gain": int((rr > 0).sum()),
                                          "median_ret_to_delist": rr.median()})
    bk = pd.DataFrame(brows)
    bk.to_csv(OUT / "quality_buckets.csv", index=False)
    dl = pd.DataFrame(drows)
    dl.to_csv(OUT / "delistings.csv", index=False)

    # shortlist rule
    srows, syear = [], []
    for uname, u in U.items():
        u = u.copy()
        dfl = (1 + DEFLATE) ** (2025 - u["year"])
        u["single_class"] = u["n_classes"] == 1
        base = (u["quality_score"] >= 7) & (u["vol_1y"] <= 0.40) & u["single_class"] & (u["branch"] != "bank")
        for variant, adv_ok in (("attention (adv $0.1-10m)", u["adv_usd"].between(1e5 / dfl, 10e6 / dfl)),
                                ("no-attention (adv >= $0.1m)", u["adv_usd"] >= 1e5 / dfl),
                                ("quality >= 7 only", pd.Series(True, index=u.index))):
            pick = (base & adv_ok) if variant != "quality >= 7 only" else (u["quality_score"] >= 7)
            for h in HORIZONS:
                c = f"exc_{h}_c"
                x = u[u[c].notna()]
                if h > 1:
                    x = x[x.year <= cov["year"].max() - h]
                pk = pick.reindex(x.index)
                per = []
                for y, g in x.groupby("year"):
                    s, rest = g[pk.loc[g.index]], g[~pk.loc[g.index]]
                    if not len(s):
                        per.append({"year": y, "n": 0})
                        continue
                    w = s["market_cap"] / s["market_cap"].sum()
                    per.append({"year": y, "n": len(s), "ew_excess": s[c].mean(), "vw_excess": (w * s[c]).sum(),
                                "median_excess": s[c].median(),
                                "universe_median_excess": g[c].median(), "universe_ew_excess": g[c].mean(),
                                "rest_ew_excess": rest[c].mean(),
                                "delisted": int((s[f"delist_{h}"] == True).sum()),  # noqa: E712
                                "symbols": " ".join(s.sort_values("total_score", ascending=False)["symbol"]
                                                    .str.replace(".US", "", regex=False).head(15))})
                per = pd.DataFrame(per)
                if h == 1:
                    syear.append(per.assign(universe=uname, variant=variant))
                for lab, lo, hi in PERIODS:
                    q = per[(per.year >= lo) & (per.year <= hi) & (per.n > 0)]
                    if q.empty:
                        continue
                    srows.append({"universe": uname, "variant": variant, "horizon": h, "period": lab,
                                  "years": len(q), "avg_n": q.n.mean(), "ew_excess": q.ew_excess.mean(),
                                  "t_ew": tstat(q.ew_excess), "vw_excess": q.vw_excess.mean(),
                                  "median_excess": q.median_excess.mean(),
                                  "hit_median_vs_universe_median":
                                      (q.median_excess > q.universe_median_excess).mean(),
                                  "universe_ew_excess": q.universe_ew_excess.mean(),
                                  "universe_median_excess": q.universe_median_excess.mean(),
                                  "ew_minus_rest": (q.ew_excess - q.rest_ew_excess).mean(),
                                  "t_minus_rest": tstat(q.ew_excess - q.rest_ew_excess),
                                  "hit_vs_spy": (q.ew_excess > 0).mean(),
                                  "hit_vs_universe_median": (q.ew_excess > q.universe_median_excess).mean(),
                                  "hit_vs_rest": (q.ew_excess > q.rest_ew_excess).mean(),
                                  "delisted_per_year": q.delisted.mean()})
    sl = pd.DataFrame(srows)
    sl.to_csv(OUT / "shortlist.csv", index=False)
    sy = pd.concat(syear)
    sy.to_csv(OUT / "shortlist_by_year_1y.csv", index=False)

    # management on top of the Buffett score: Fama-MacBeth on yearly ranks, and splits in quality >= 7
    mrows = []
    for uname, u in U.items():
        ug = u[u["branch"].isin(["general", "cyclical"])]
        for h in HORIZONS:
            c = f"exc_{h}_c"
            x = ug[ug[c].notna() & ug["mgmt_score"].notna() & ug["total_score"].notna()]
            if h > 1:
                x = x[x.year <= cov["year"].max() - h]
            coefs = []
            for y, g in x.groupby("year"):
                if len(g) < 50:
                    continue
                X = np.column_stack([np.ones(len(g)), g["total_score"].rank(pct=True) - 0.5,
                                     g["mgmt_score"].rank(pct=True) - 0.5])
                b = np.linalg.lstsq(X, g[c].rank(pct=True).values - 0.5, rcond=None)[0]
                hi7 = g[g.quality_score >= 7]
                med = hi7["mgmt_score"].median()
                coefs.append({"year": y, "b_total": b[1], "b_mgmt": b[2],
                              "q7_top_mgmt": hi7.loc[hi7.mgmt_score > med, c].mean(),
                              "q7_bottom_mgmt": hi7.loc[hi7.mgmt_score <= med, c].mean(),
                              "q7_no_red_flags": hi7.loc[hi7.n_red_flags == 0, c].mean(),
                              "q7_red_flags": hi7.loc[hi7.n_red_flags > 0, c].mean()})
            cf = pd.DataFrame(coefs)
            for lab, lo, hi in PERIODS:
                q = cf[(cf.year >= lo) & (cf.year <= hi)]
                if q.empty:
                    continue
                dd = q.q7_top_mgmt - q.q7_bottom_mgmt
                rf = q.q7_no_red_flags - q.q7_red_flags
                mrows.append({"universe": uname, "horizon": h, "period": lab, "years": len(q),
                              "fm_b_total": q.b_total.mean(), "fm_t_total": tstat(q.b_total),
                              "fm_b_mgmt": q.b_mgmt.mean(), "fm_t_mgmt": tstat(q.b_mgmt),
                              "q7_top_minus_bottom_mgmt": dd.mean(), "t_top_bottom": tstat(dd),
                              "q7_no_flags_minus_flags": rf.mean(), "t_flags": tstat(rf),
                              "n_with_mgmt_per_year": len(x[(x.year >= lo) & (x.year <= hi)]) / len(q)})
    mg = pd.DataFrame(mrows)
    mg.to_csv(OUT / "management.csv", index=False)

    # spot checks
    names = ["KO.US", "AAPL.US", "WMT.US", "MSFT.US", "AIG.US", "FNMA.US", "BBBY_old.US", "HTZ_old.US", "FTR.US",
             "FRC.US", "JCP.US", "LEH.US", "ENRNQ.US"]
    sc = p[p.symbol.isin(names) & p.year.isin([2000, 2005, 2007, 2008, 2010, 2015, 2017, 2019, 2020, 2022])]
    sc = sc[["symbol", "name", "year", "status", "branch", "latest_fy", "latest_fy_avail_date", "years_used",
             "quality_score", "value_score", "total_score", "market_cap", "close", "shares_date",
             "mgmt_score", "exc_1", "tsr_1", "spy_1", "delist_1", "exc_5"]]
    sc.sort_values(["symbol", "year"]).to_csv(OUT / "spot_checks.csv", index=False)

    write_summary(cov, qt, ict, bk, dl, sl, sy, mg, sc, p, U, ten_source)


def fmt(df, cols=None, pct=(), nd=3):
    d = df[cols] if cols else df.copy()
    d = d.copy()
    for c in d.columns:
        if c in pct:
            d[c] = (d[c] * 100).map(lambda v: f"{v:.1f}%" if v == v else "")
        elif d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: f"{v:.{nd}f}" if v == v else "")
    return d.to_markdown(index=False)


def write_summary(cov, qt, ict, bk, dl, sl, sy, mg, sc, p, U, ten_source):
    L = []
    w = L.append
    u0 = U["no floor"]
    findings = OUT / "findings.md"     # hand-written reading of the results, kept across reruns
    if findings.exists():
        w(findings.read_text().rstrip() + "\n")
    else:
        w("# Buffett screen backtest: every US stock, point in time\n")
    w("# Tables (generated)\n")
    y0, y1 = CFG["years_used"]
    w(f"Built by `scripts/buffett_screen_backtest.py` on {dt.date.today()}. Rebalance every 30 April "
      f"{y0}-{y1} (years with fewer than {MIN_FIRMS} scored firms left out: {CFG['years_dropped']}); "
      "statements filed before that date only; returns from the first close after it, EODHD "
      "dividend-adjusted closes, minus SPY total return. Excess returns are annualised and clipped at the "
      "pooled 0.5%/99.5% quantiles; tables average the equal-weighted yearly figures across years "
      "(t = mean / sd x sqrt(years)). `*_median` columns average the yearly medians instead of means.\n")
    w(f"10-year Treasury yield: {ten_source}. Sanity filter (raw close >= $1, market cap 1%-100x total "
      f"assets, < $4.5tn) dropped {CFG['sanity_dropped']:,} of {CFG['sanity_total']:,} scored stock-years.\n")
    w("**Data are raw EODHD fundamentals** (not the SEC-cross-checked clean file, which covers only listed "
      "firms). Known vendor fixes applied inside the scorer: intangibles equal to goodwill counted once, "
      "negative stock-based compensation set to 0.\n")
    w("**Survivorship:** the EODHD dump holds delisted firms only if they delisted from about 2009 on "
      "(none inside a 1-year window before 2010). Before 2010 the universe is firms that survived to at "
      "least 2009: losers are missing, which flatters low-quality and small stocks the most. Firms without "
      "EODHD share counts (mostly delisted 2009-2018) use SEC XBRL counts, which small filers only report "
      "from mid-2011 (in 2010-11 about 300 scored firms a year still lack a market cap and drop out). "
      "`2012+` is the period where failures are in the data.\n")
    w("## Coverage\n")
    w(f"Panel rows (stock x year, priced, with any statements): {len(p):,}. Scored universe (status ok, US "
      f"address, USD statements, sane market cap): {len(u0):,} stock-years, {u0.symbol.nunique():,} stocks.\n")
    w(fmt(cov.iloc[::3], ["year", "priced_with_statements", "scored_ok", "insufficient_history", "universe",
                          "universe_floor", "floor_usd_m", "with_1y_return", "delisted_within_1y",
                          "banks_insurers", "median_quality"]) + "\n")
    w("(every third year shown; all years in coverage_by_year.csv)\n")

    def qtab(uni, group, h, scores=("total_score", "quality_score", "value_score")):
        d = qt[(qt.universe == uni) & (qt.group == group) & (qt.horizon == h) & qt.score.isin(scores)]
        return fmt(d, ["score", "period", "years", "Q1", "Q2", "Q3", "Q4", "Q5", "Q5_minus_Q1", "t_Q5_Q1",
                       "Q1_median", "Q5_median", "Q5_minus_Q1_median", "t_Q5_Q1_median", "n_per_year"],
                   pct=("Q1", "Q2", "Q3", "Q4", "Q5", "Q5_minus_Q1", "Q1_median", "Q5_median",
                        "Q5_minus_Q1_median"), nd=2)

    w("## 1. Do the scores predict excess returns?\n")
    w("### Quintiles, 1-year excess vs SPY, all scored firms (equal-weighted)\n")
    for uni in U:
        w(f"**Universe: {uni}**\n")
        w(qtab(uni, "all", 1) + "\n")
    w("### Rank IC vs 1-year excess (Spearman per year; t across years)\n")
    d = ict[(ict.horizon == 1) & ((ict.universe == "floor $100m real") | (ict.group == "all"))]
    w(fmt(d, ["universe", "group", "score", "period", "years", "ic", "ic_t", "ic_positive_share"],
          pct=("ic_positive_share",)) + "\n")
    w("### Rank IC at 3 and 5 years (overlapping windows: t-stats overstated)\n")
    d = ict[(ict.horizon > 1) & (ict.group == "all") & (ict.universe == "floor $100m real")]
    w(fmt(d, ["universe", "score", "horizon", "period", "years", "ic", "ic_t"]) + "\n")
    w("### Quality-score buckets (0-9), general + cyclical, floor universe\n")
    for h in HORIZONS:
        d = bk[(bk.universe == "floor $100m real") & (bk.group == "general+cyclical") & (bk.horizon == h)
               & bk.period.isin(["1999-2006", "2012+"])]
        w(f"**{h}-year excess (annualised)**\n")
        w(fmt(d, ["period", "bucket", "n", "years", "mean_excess_avg_of_years", "t", "median_excess_pooled",
                  "beat_spy_share", "delisted_share"],
              pct=("mean_excess_avg_of_years", "median_excess_pooled", "beat_spy_share", "delisted_share")) + "\n")
    w("### Banks and insurers separately (floor universe, 1-year)\n")
    w(qtab("floor $100m real", "bank+insurance", 1) + "\n")
    d = bk[(bk.universe == "floor $100m real") & (bk.group == "bank+insurance") & (bk.horizon == 1)
           & (bk.period == "all")]
    w(fmt(d, ["bucket", "n", "years", "mean_excess_avg_of_years", "t", "median_excess_pooled", "beat_spy_share",
              "delisted_share"], pct=("mean_excess_avg_of_years", "median_excess_pooled", "beat_spy_share",
                                      "delisted_share")) + "\n")
    w("### General + cyclical only (floor universe, 1-year)\n")
    w(qtab("floor $100m real", "general+cyclical", 1) + "\n")

    w("## 2. The shortlist rule\n")
    w("Quality >= 7, 1y volatility <= 40%, one share class, no banks; attention variant also needs median "
      "dollar volume $0.1-10m (2025 dollars), no-attention only >= $0.1m. The analyst filter is not "
      "applied (no history). `rest` = scored universe minus the shortlist; `hit` = share of years the "
      "shortlist's equal-weighted excess beat the benchmark.\n")
    d = sl[sl.horizon == 1]
    w(fmt(d, ["universe", "variant", "period", "years", "avg_n", "ew_excess", "t_ew", "vw_excess",
              "median_excess", "universe_ew_excess", "universe_median_excess", "ew_minus_rest", "t_minus_rest",
              "hit_vs_spy", "hit_vs_universe_median", "hit_median_vs_universe_median", "hit_vs_rest",
              "delisted_per_year"],
          pct=("ew_excess", "vw_excess", "median_excess", "universe_ew_excess", "universe_median_excess",
               "ew_minus_rest", "hit_vs_spy", "hit_vs_universe_median", "hit_median_vs_universe_median",
               "hit_vs_rest"), nd=2) + "\n")
    w("**3- and 5-year (annualised, overlapping windows)**\n")
    d = sl[(sl.horizon > 1) & (sl.period == "all")]
    w(fmt(d, ["universe", "variant", "horizon", "years", "avg_n", "ew_excess", "vw_excess",
              "universe_median_excess", "ew_minus_rest", "hit_vs_spy", "hit_vs_rest"],
          pct=("ew_excess", "vw_excess", "universe_median_excess", "ew_minus_rest", "hit_vs_spy",
               "hit_vs_rest"), nd=2) + "\n")
    w("**By year, 1-year excess, floor universe**\n")
    d = sy[(sy.universe == "floor $100m real") & (sy.variant != "quality >= 7 only")]
    piv = d.pivot_table(index="year", columns="variant", values=["n", "ew_excess"], aggfunc="first")
    piv.columns = [f"{a_} {b_.split(' (')[0]}" for a_, b_ in piv.columns]
    med = sy[(sy.universe == "floor $100m real") & (sy.variant == "quality >= 7 only")].set_index("year")
    piv["universe_median"] = med["universe_median_excess"]
    piv["quality>=7 all"] = med["ew_excess"]
    piv = piv.reset_index()
    w(fmt(piv, pct=[c for c in piv.columns if "excess" in c or c in ("universe_median", "quality>=7 all")])
      + "\n")

    w("## 3. Management criteria on top\n")
    w("Point-in-time management scorecard from statements only (incremental ROIC, value per retained "
      "dollar, buyback timing, minus 0.1 per red flag). General + cyclical. `fm_b_*`: Fama-MacBeth slope "
      "of the yearly excess-return rank on the total-score rank and the management-score rank together "
      "(rank units, centred); `q7_*`: inside quality >= 7, the top vs bottom half by management score, "
      "and firms without vs with red flags (equal-weighted excess).\n")
    w(fmt(mg, ["universe", "horizon", "period", "years", "fm_b_total", "fm_t_total", "fm_b_mgmt", "fm_t_mgmt",
               "q7_top_minus_bottom_mgmt", "t_top_bottom", "q7_no_flags_minus_flags", "t_flags",
               "n_with_mgmt_per_year"], pct=("q7_top_minus_bottom_mgmt", "q7_no_flags_minus_flags")) + "\n")
    d = qt[(qt.score == "mgmt_score") & (qt.horizon == 1) & (qt.group == "general+cyclical")]
    w("Management score quintiles alone (general + cyclical, 1-year):\n")
    w(fmt(d, ["universe", "period", "years", "Q1", "Q2", "Q3", "Q4", "Q5", "Q5_minus_Q1", "t_Q5_Q1"],
          pct=("Q1", "Q2", "Q3", "Q4", "Q5", "Q5_minus_Q1")) + "\n")

    w("## Delistings inside the window (no-floor universe, all firms)\n")
    w("A delisted stock is valued at its last close, proceeds into SPY. `below_1usd` and `fall_over_50pct` "
      "are likely distress exits whose true return is worse; `with_gain` are mostly takeovers.\n")
    d = dl[(dl.universe == "no floor") & (dl.group == "all")]
    w(fmt(d, ["horizon", "bucket", "n_scored", "n_delisted", "delisted_share", "delisted_below_1usd",
              "delisted_after_fall_over_50pct", "delisted_with_gain", "median_ret_to_delist"],
          pct=("delisted_share", "median_ret_to_delist")) + "\n")
    w("## Spot checks\n")
    w(fmt(sc[sc.year.isin([2000, 2008, 2015, 2017, 2019, 2020, 2022])],
          ["symbol", "year", "status", "branch", "latest_fy", "latest_fy_avail_date", "quality_score",
           "value_score", "market_cap", "exc_1", "delist_1"], nd=2) + "\n")
    (OUT / "summary.md").write_text("\n".join(L))
    print(f"wrote {OUT / 'summary.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fund-dir", required=True)
    ap.add_argument("--eod-dir", required=True)
    ap.add_argument("--spy", required=True)
    ap.add_argument("--ten-year")
    ap.add_argument("--work", default=os.environ.get("TMPDIR", "/tmp") + "/buffett_screen_backtest")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--min-years", type=int, default=10)
    ap.add_argument("--reuse-panel", action="store_true")
    ap.add_argument("--sec-cache", help="cache dir for SEC XBRL share counts (companies whose EODHD file has "
                                        "none, mostly firms delisted 2009-2018); default WORK/sec_shares")
    ap.add_argument("--no-sec", action="store_true", help="don't fetch SEC share counts")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    panel = work / "panel.parquet"
    a.sec_cache = None if a.no_sec else (a.sec_cache or str(work / "sec_shares"))
    if a.download:
        download_parts(Path(a.fund_dir))
    if a.reuse_panel and panel.exists():
        p = pd.read_parquet(panel)
    else:
        p = build_panel(a)
        p.to_parquet(panel, index=False)
        print(f"panel: {len(p)} rows -> {panel}", flush=True)
    analyse(p, p["ten_year_source"].iloc[0] if len(p) else "")


if __name__ == "__main__":
    main()

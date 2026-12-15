"""Replicating Seeking Alpha's Quant Rating and applying it to every US stock (micro to large caps).

Question (user): SA's Quant Rating (the engine behind Alpha Picks) is published for ~5,600 stocks,
but Alpha Picks only buys >= $500m names. Does a replica of the rating work better in small and
micro caps, where prices are less efficient? And how faithful can a replica built from vendor data
be (data/alpha_picks_verify/report_zh.md found Alpha Picks' excess is mostly beta + momentum + 5
names)?

What SA says about the rating (public sources, checked 2026-12-09; the FAQ pages themselves block
automated fetches, so the wording comes from search snippets of these pages):
  * Quant Ratings FAQ, https://seekingalpha.com/article/4263303-quant-ratings-factor-grades-faq and
    https://help.seekingalpha.com/premium/quant-ratings-and-factor-grades-faq : "over 100 metrics
    for each stock are scored against the other stocks in its sector" and rolled up into five
    Factor Grades (Value, Growth, Profitability, Momentum, EPS Revisions), each A+ to F; the
    overall rating (Strong Buy / Buy / Hold / Sell / Strong Sell, score 1.0-5.0) "is not simply an
    average" of the grades: SA uses different factor weights and "additional characteristics,
    including company size and risk"; inputs are financial statements, share-price performance and
    analysts' revenue and EPS expectations; ~5,600 covered stocks, updated daily, US listings and
    ADRs.
  * Valuation tab (e.g. https://seekingalpha.com/symbol/AKAM/valuation/metrics): every metric is
    compared with the sector median and graded (P/E Non-GAAP (FWD) B 17.15 vs 21.52); FWD P/E is
    price / FY1 consensus non-GAAP EPS. The metric lists below follow SA's grade tabs as the user
    summarised them (Valuation: P/E GAAP/non-GAAP TTM and FWD, PEG, EV/Sales, EV/EBITDA, P/B, P/CF;
    Growth: revenue, EBITDA, EPS, cash-flow growth YoY and FWD; Profitability: margins, ROE, ROA,
    ROTC, cash from operations; Momentum: 3/6/9/12-month price performance vs the sector;
    Revisions: up/down revisions and estimate changes). The exact weights and the percentile cut-offs
    of the rating are not published.
  * Alpha Picks rules, https://help.seekingalpha.com/what-criteria-does-alpha-picks-use-to-select-its-top-performers :
    3-month average market cap > $500m, share price > $10, a Strong Buy quant rating held for at
    least 75 consecutive days, not recommended in the past year, two picks a month. Third-party
    reviews (https://stockanalysis.com/article/alpha-picks-review) add: US common stocks only, no
    ADRs and no REITs.

Design (pre-registered: written before any backtest result was computed; every variant below is
reported, and the count enters the multiple-testing note)

Data (all local; no Supabase writes)
  * prices: EODHD daily close / adjusted close / volume, listed and delisted (S/eodus); SPY
    (S/letter/eod/SPY.json); IWM fetched once from EODHD (1 credit) as the small-cap benchmark.
  * fundamentals: EODHD JSON (S/fundus): quarterly and yearly statements with filing_date,
    General (Sector, Industry, CIK, delisting date), outstandingShares, Earnings.History
    (reportDate, epsActual, epsEstimate) and Earnings.Trend (current snapshot only).
  * FMP (Starter plan, cached in S/saq/fmp): stable/grades (dated analyst rating actions, 2012 on)
    and stable/earnings (quarterly EPS and revenue estimate vs actual, announcement date).
  * Fama-French 5 factors + momentum, daily (S/ffdaily), compounded to months.

Point in time
  * A quarterly statement counts from its filing_date (else quarter end + 45 days), a yearly one
    from its filing_date (else fiscal year end + 90 days), strictly before the rating date.
  * Prices: close of the rating date (the last trading day of the month). Portfolios trade at the
    close of the next trading day (the first price a reader could act on), and every monthly
    return runs from that close to the close of the first trading day after the next month-end.
  * Market cap = close on the share basis of the latest share count filed before the rating date
    (buffett_screen_backtest.py's split handling: vendor share counts restated for later splits
    vs as reported), else the SEC XBRL share count cache.
  * Sector labels are today's EODHD labels (Sector, else GicSector), mapped to 11 sectors: a
    look-ahead for firms that changed sector, small in practice. Sectors with < 20 rated stocks on
    a date are ranked against the whole universe.
  * FMP grades and earnings count from their announcement date; only rows dated inside the
    symbol's EODHD price history are used (tickers get recycled).

Cleaning (counts per rule in cleaning.csv)
  * EODHD Type "Common Stock", US address, USD statements; not a fund / ETF / closed-end fund /
    royalty, unit or liquidating trust (screen_variants_backtest.py's R1b name rules);
  * raw close >= $1, market cap between 1% and 100x total assets and < $5tn;
  * ticker reuse: months more than 10 days after the EODHD delisting date are dropped;
  * R6 (as in screen_variants_backtest.py, applied monthly): market cap inconsistent with the
    price history and the volume (share count / adjusted price more than 3x the symbol's median
    while turnover is under a third of its median, or the reverse);
  * one symbol per CIK and month: the most traded;
  * holding-period returns end at the last valid close before a gap of > 30 days (R3), a +80%
    one-day glitch that reverses within 5 days (R4) or a one-day move of >= +400% / -80% that
    does not reverse (R5); after an end or a delisting the money earns SPY until the next
    rebalance (optimistic for bankruptcies: see the delisting haircut sensitivity).

Rating (monthly month-ends 2005-01 to the last month-end; the live ranking uses the last price date)
  Rating universe: every cleaned stock with market cap >= $50m (no liquidity filter; SA rates
  illiquid names too). Each metric is turned into a percentile rank within the sector on the date
  (direction: higher = better; NaN stays NaN). A grade is the mean of its available metric ranks
  (at least 2 metrics, else the grade is NaN and set to the neutral 0.5 in the score), re-ranked
  within the sector (0-1). Quant score = equal-weight mean of the five grade percentiles (SA's
  weights are not published; equal weights are the neutral choice). Rating: Strong Buy = top 5%
  of the quant score across the rating universe, Buy next 15%, Hold the middle 60%, Sell next 15%,
  Strong Sell bottom 5%. Letter grades (display only): A+ >= 0.95 ... F < 0.10 percentile.

  Valuation (cheapness; yields so that losses rank as expensive): earnings yield GAAP TTM (inverse
    P/E), EBITDA / EV, EBIT / EV, sales / EV, book / price, operating cash flow / price, PEG
    (P/E / EPS growth, only when both are positive; others rank last).
  Growth: YoY growth of TTM revenue, EBITDA, operating income, diluted EPS, operating cash flow;
    latest-quarter revenue YoY; 3-year revenue CAGR (yearly statements).
  Profitability: gross, EBIT, EBITDA, net and operating-cash-flow margins (TTM); ROE, ROA, return
    on total capital (EBIT / (equity + debt)); asset turnover; cash from operations in dollars
    (SA lists it; it favours size).
  Momentum: total return over 3, 6, 9 and 12 months to the rating date (no skip month), ranked
    within the sector.
  EPS Revisions: point-in-time revisions history is not available from EODHD (Earnings.Trend is a
    snapshot) and FMP's analyst-estimates history is locked on our plan, so the backtest uses
    proxies: (1) SUE = (epsActual - epsEstimate) / price for the latest quarter reported in the
    last 120 days (EODHD Earnings.History, FMP earnings as fallback); (2) number of beats in the
    last 4 quarters; (3) the earnings-announcement return (3 trading days around the latest
    report, minus SPY), the market's read of the news that drives revisions; (4) FMP revenue
    surprise of the latest quarter; (5) FMP net rating changes (upgrades - downgrades) over the
    last 30 and (6) 90 days; (7) the change in the share of buy-type ratings over 90 days
    (latest rating per broker, issued in the last 365 days). Missing = no coverage; a stock
    without any revisions input gets the neutral 0.5 grade. The consensus estimate for the
    same quarter at two dates (the real revisions signal) cannot be rebuilt historically.
  Not replicated: forward (FY1/FY2) valuation and growth metrics (no estimate history); SA's
  size / risk adjustments and factor weights (unknown); dividend metrics.
  Live ranking only: Earnings.Trend revisions (up / down revisions over 30 days, epsTrend change
  over 30 and 90 days for the current and next fiscal year) are shown and also used in an
  alternative live revisions grade (live_ranking.csv columns *_live).

Size buckets (market cap at the rating date): micro $50m-$300m, small $300m-$2bn, mid $2bn-$10bn,
  large > $10bn; also "ap" (Alpha Picks universe: >= $500m 3-month average market cap and close
  >= $10, no REITs) and "all" (>= $50m). Liquidity: 60-day median daily traded value >= $200k for
  micro and >= $1m for every other bucket (in "all": by each stock's own bucket). liquidity.csv
  reports what each filter removes.

Strategies, per bucket (monthly rebalance, equal weight)
  (i)   SB: every stock rated Strong Buy (global rating) in the bucket; if none, the bucket EW.
  (ii)  top20: the 20 highest quant scores in the bucket.
  (iii) AP imitation: each month 2 new picks, the highest quant scores among stocks rated Strong
        Buy at this and the previous 2 month-ends (~75 days), not held and not picked in the last
        12 months; a position is sold after 12 months or at the first month-end its rating is
        below Hold (Sell / Strong Sell). The portfolio is equal weight across open positions
        (rebalanced monthly), money waits in SPY before the first pick. Variant (iii-b): no
        12-month limit (closer to what SA does: winners are held for years).
  (iv)  SS: stocks rated Strong Sell (spread benchmark).
  Costs, one way, by the stock's own bucket: 0.15% large, 0.25% mid, 0.50% small, 1.00% micro,
  charged on the traded weight (turnover after price drift). Micro impact sensitivity: square-root
  impact sigma_daily x sqrt(trade $ / ADV $) added at AUM $1m / $10m / $50m, and the AUM at which
  the median monthly trade stays at <= 5% of ADV. Delisting sensitivity: when a stock stops trading
  more than 50% below its 12-month high, a -30% delisting return.

Benchmarks: SPY; bucket EW and cap-weighted (same liquidity filter); IWM for small / micro; the
  Strong Sell bucket.

Statistics: CAGR gross and net, excess vs SPY and vs the bucket EW, vol, max drawdown, beta vs SPY,
  monthly hit rate vs SPY, one-way turnover a year; FF5 + momentum monthly regression with
  Newey-West (3 lags) t-stats; leave-the-top-5-contributors-out (contributors by summed
  w x (r - r_SPY), removed from the pool in every month, rerun); by calendar year; periods
  MAIN 2012-01 to latest (the clean sample), 2005-2011 (survivor-biased: delisted firms before ~2009
  are missing), 2012-2018, 2019-latest, 2022-07-latest (the Alpha Picks era).

Validation vs real SA (2022-07 on): the replica's rating and score percentile at the last
  month-end before each real Alpha Pick (share rated Strong Buy / Buy / Hold ...); monthly return
  correlation between the replica's "ap" portfolios and the real Alpha Picks calendar-time EW
  portfolio (rebuilt from ap_pos.csv: picked and closed dates); return comparison.

Ablation (on SB, top20 and AP imitation in micro, small, mid, large, ap): quant score without one
  grade at a time (4 equal grades), each grade alone, and momentum alone.

Amendments, recorded honestly. A development run with ~25% of the FMP data fetched was completed
  (its strategy tables were seen) to debug the pipeline. Fixes made after it, none of them a change
  of the rating, the strategies or the statistics: (1) R6 compared market cap / raw close, which
  flags every stock split as an error (it dropped NVDA, AAPL, TSLA months): it now uses the
  adjusted close, as screen_variants_backtest.py does; (2) FMP earnings rows whose estimate equals
  the actual exactly (FMP's old junk rows) count as missing; (3) the impact sensitivity ignored a
  missing volatility (now 3%/day); (4) the "top 5 share of excess" is blank when the total excess
  is negative. Before any run: delisted firms without an address in EODHD's General block count as
  US (they are mostly US firms delisted before EODHD stored addresses; excluding them would bring
  back survivorship bias).

Usage
  python scripts/sa_quant_replica.py meta        # symbol table from the fundamentals parts
  python scripts/sa_quant_replica.py fmp         # fetch FMP grades + earnings (cached, <= 280/min)
  python scripts/sa_quant_replica.py panel       # monthly point-in-time panel (S/saq/panel.parquet)
  python scripts/sa_quant_replica.py backtest    # ratings, portfolios, statistics, validation
  python scripts/sa_quant_replica.py live        # live ranking
  python scripts/sa_quant_replica.py summary     # rewrite summary_zh.md from the CSVs
  options: --scratch S (default: $SA_SCRATCH), --workers 4
Writes data/sa_quant_replica/*.csv, live_ranking.csv, summary_zh.md.
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys
import threading
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import buffett_screen_backtest as sb  # noqa: E402
from picks_postmortem import SECTOR_MAP  # noqa: E402
from screen_variants_backtest import AM_RE, FUND_RE, TRUST_RE  # noqa: E402
from seekingalpha_quant.data.eodhd_parts import newest_fund, read_eod  # noqa: E402

warnings.filterwarnings("ignore")
OUT = ROOT / "data" / "sa_quant_replica"
SCR = Path(os.environ.get("SA_SCRATCH", "scratch"))   # data folder (S); or pass --scratch
FIRST_ME = dt.date(2004, 1, 31)          # 2004 months only feed 12-month lookbacks of 2005
RATE_START = "2005-01"
MIN_MCAP = 50e6
BUCKETS = {"micro": (50e6, 300e6), "small": (300e6, 2e9), "mid": (2e9, 10e9), "large": (10e9, np.inf)}
LIQ = {"micro": 200e3, "small": 1e6, "mid": 1e6, "large": 1e6}
COST = {"micro": 0.010, "small": 0.005, "mid": 0.0025, "large": 0.0015}
SECTORS11 = ["Technology", "Healthcare", "Financial Services", "Consumer Cyclical", "Industrials",
             "Communication Services", "Consumer Defensive", "Energy", "Basic Materials", "Real Estate",
             "Utilities"]
GIC_MAP = {"Information Technology": "Technology", "Health Care": "Healthcare", "Financials": "Financial Services",
           "Consumer Discretionary": "Consumer Cyclical", "Consumer Staples": "Consumer Defensive",
           "Materials": "Basic Materials", "Communication Services": "Communication Services",
           "Industrials": "Industrials", "Energy": "Energy", "Real Estate": "Real Estate", "Utilities": "Utilities"}
SEED = 20261209


def day(d):
    if isinstance(d, str):
        d = dt.date.fromisoformat(d[:10])
    return (d - dt.date(1970, 1, 1)).days


def dstr(x):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).isoformat()


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return np.nan
    return v if math.isfinite(v) else np.nan


def month_ends(last_day):
    out, y, m = [], FIRST_ME.year, FIRST_ME.month
    while True:
        d = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        if day(d) > last_day:
            return np.array(out)
        out.append(day(d))
        y, m = y + (m == 12), m % 12 + 1


def sector_of(g):
    s = g.get("Sector") or ""
    s = SECTOR_MAP.get(s, s)
    if s not in SECTORS11:
        s = GIC_MAP.get(g.get("GicSector") or "", "Unknown")
    return s


def is_fund(name, ind):
    name, ind = name or "", ind or ""
    if FUND_RE.search(name):
        return True
    if TRUST_RE.search(name) and not ind.startswith("REIT") and "Bank" not in ind:
        return True
    return ind in ("Asset Management", "") and bool(AM_RE.search(name))


def fund_parts(scr):
    return sorted(glob.glob(str(scr / "fundus" / "*.parquet")))


def newest_parts(scr):
    """{symbol: part path} of the newest fundamentals per symbol (the daily update adds refetched
    symbols in new parts); cached in CFG for the worker processes."""
    if "newest" not in CFG:
        CFG["newest"] = newest_fund(fund_parts(scr))
    return CFG["newest"]


def iter_part(path):
    t = pq.read_table(path, columns=["symbol", "json"]).to_pandas()
    newest = CFG.get("newest")
    for s, js in zip(t["symbol"], t["json"]):
        if newest is not None and newest.get(s) != path:      # an older copy of a refetched symbol
            continue
        try:
            yield s, json.loads(js)
        except (TypeError, ValueError):
            continue


# ---------------------------------------------------------------- stage: meta
def meta_part(path):
    rows = []
    for sym, f in iter_part(path):
        g = f.get("General") or {}
        osh = [(r.get("dateFormatted"), fnum(r.get("shares")))
               for r in ((f.get("outstandingShares") or {}).get("quarterly") or {}).values()]
        rows.append({"symbol": sym, "type": g.get("Type"), "name": g.get("Name"), "exchange": g.get("Exchange"),
                     "currency": g.get("CurrencyCode"), "cik": g.get("CIK"), "cusip": g.get("CUSIP"),
                     "sector": sector_of(g), "industry": g.get("Industry"), "gic_industry": g.get("GicIndustry"),
                     "us_address": sb.us_address(g) or not (g.get("Address") or (g.get("AddressData") or {}).get("Country")),
                     "is_delisted": bool(g.get("IsDelisted")),
                     "delisted_date": g.get("DelistedDate"), "ipo": g.get("IPODate"),
                     "shares_pts": json.dumps([x for x in osh if x[0] and x[1] and x[1] > 0])})
    return rows


def stage_meta(a):
    newest_parts(a.scratch)
    with Pool(a.workers) as p:
        rows = [r for part in p.imap_unordered(meta_part, fund_parts(a.scratch)) for r in part]
    m = pd.DataFrame(rows).drop_duplicates("symbol")
    # rough max market cap since 2011 (raw close x vendor share count, month-ends): only used to
    # decide which symbols to fetch from FMP (threshold $40m, below the $50m floor)
    t = read_eod(a.scratch / "eodus", ["close"], min_date=dt.date(2011, 1, 1))
    t["symbol"] = t["symbol"].astype(str)
    t["ym"] = t["date"].astype(str).str[:7]
    last = t.sort_values("date").groupby(["symbol", "ym"]).tail(1)
    px = {s: g.set_index("ym")["close"] for s, g in last.groupby("symbol")}
    mx = []
    for s, pts in zip(m["symbol"], m["shares_pts"]):
        c, best = px.get(s), np.nan
        if c is not None:
            for d, sh in json.loads(pts):
                v = c.get(d[:7])
                if v is not None:
                    best = np.nanmax([best, v * sh])
        mx.append(best)
    m["max_mcap_2011"] = mx
    span = t.groupby("symbol")["date"].agg(["min", "max"])
    m["px_first"] = m["symbol"].map(span["min"]).astype(str)
    m["px_last"] = m["symbol"].map(span["max"]).astype(str)
    (a.scratch / "saq").mkdir(parents=True, exist_ok=True)
    m.drop(columns=["shares_pts"]).to_parquet(a.scratch / "saq" / "meta.parquet", index=False)
    cs = m[(m["type"] == "Common Stock") & m["us_address"]]
    print(f"meta: {len(m)} symbols, {len(cs)} US common, {(cs['max_mcap_2011'] >= 40e6).sum()} with max mcap >= $40m")


# ---------------------------------------------------------------- stage: FMP grades + earnings
class Throttle:
    def __init__(self, per_min):
        self.gap, self.lock, self.next = 60.0 / per_min, threading.Lock(), time.time()

    def wait(self):
        with self.lock:
            now = time.time()
            t = max(now, self.next)
            self.next = t + self.gap
        time.sleep(max(0.0, t - now))


def fmp_get(sess, thr, url, path):
    if path.exists():
        return "cached"
    for i in range(5):
        thr.wait()
        try:
            r = sess.get(url, timeout=60)
        except Exception:  # noqa: BLE001
            time.sleep(2 ** i)
            continue
        if r.status_code == 200:
            path.write_text(r.text)
            return "ok"
        if r.status_code == 429:
            print(f"  429 {url.split('?')[1][:20]}", flush=True)
            time.sleep(10 * (i + 1))
            continue
        if r.status_code in (400, 402, 403, 404):
            path.write_text("[]")
            return f"http{r.status_code}"
        time.sleep(2 ** i)
    return "fail"


def fmp_symbol(sym):
    return sym[:-3] if sym.endswith(".US") else sym


def stage_fmp(a):
    import requests
    m = pd.read_parquet(a.scratch / "saq" / "meta.parquet")
    m = m[(m["type"] == "Common Stock") & m["us_address"] & ~(m["max_mcap_2011"] < 40e6)
          & (m["px_last"] >= "2012-01-01")]          # NaN (no vendor share count) is fetched too
    m = m.sort_values("max_mcap_2011", ascending=False, na_position="last")
    syms = [fmp_symbol(s) for s in m["symbol"]]
    syms = [s for s in syms if re.fullmatch(r"[A-Z][A-Z0-9\-]{0,6}", s)]
    d = a.scratch / "saq" / "fmp"
    for k in ("grades", "earnings"):
        (d / k).mkdir(parents=True, exist_ok=True)
    sess = requests.Session()
    thr = Throttle(a.fmp_rate)
    jobs = []
    for s in syms:
        jobs.append((f"https://financialmodelingprep.com/stable/grades?symbol={s}&limit=5000", d / "grades" / f"{s}.json"))
        jobs.append((f"https://financialmodelingprep.com/stable/earnings?symbol={s}&limit=1000", d / "earnings" / f"{s}.json"))
    t0, stat = time.time(), {}
    with ThreadPoolExecutor(8) as ex:
        for i, st_ in enumerate(ex.map(lambda j: fmp_get(sess, thr, *j), jobs)):
            stat[st_] = stat.get(st_, 0) + 1
            if i % 500 == 0:
                print(f"  fmp {i}/{len(jobs)} {stat} {time.time() - t0:.0f}s", flush=True)
    print(f"fmp done: {len(syms)} symbols, {stat}")


# ---------------------------------------------------------------- stage: panel
PRICES, SPY, CFG = {}, None, {}
AVAIL = sb.available     # when a statement counts as public; scripts/market_models.py swaps it for non-US data
BUY_WORDS = ("buy", "outperform", "overweight", "positive", "accumulate", "add", "top pick")
SELL_WORDS = ("sell", "underperform", "underweight", "reduce", "negative", "below average", "cautious")
IS_F = {"rev": ("totalRevenue",), "gp": ("grossProfit",), "op": ("operatingIncome", "ebit"),
        "ni": ("netIncome", "netIncomeApplicableToCommonShares"), "ebitda_v": ("ebitda",),
        "da_is": ("reconciledDepreciation", "depreciationAndAmortization")}
CF_F = {"cfo": ("totalCashFromOperatingActivities",), "capex": ("capitalExpenditures",), "da_cf": ("depreciation",)}
BS_F = {"assets": ("totalAssets",), "equity": ("totalStockholderEquity",),
        "debt": ("shortLongTermDebtTotal",), "std": ("shortTermDebt",), "ltd": ("longTermDebt",),
        "cash": ("cashAndShortTermInvestments", "cash", "cashAndEquivalents"),
        "sh": ("commonStockSharesOutstanding",)}
FLOWS = ("rev", "gp", "op", "ni", "ebitda", "cfo", "capex")


def grade_class(g):
    g = (g or "").lower()
    if any(w in g for w in SELL_WORDS) and "outperform" not in g:
        return -1
    if any(w in g for w in BUY_WORDS):
        return 1
    return 0


def pick(e, keys):
    for k in keys:
        v = fnum(e.get(k))
        if np.isfinite(v):
            return v
    return np.nan


def statement_table(fin, per, lag):
    """One row per period: flows, balance items and the date the period became public."""
    inc = ((fin.get("Income_Statement") or {}).get(per) or {})
    cfs = ((fin.get("Cash_Flow") or {}).get(per) or {})
    bal = ((fin.get("Balance_Sheet") or {}).get(per) or {})
    rows = []
    for d in sorted(set(inc) | set(bal)):
        if d < "1995":
            continue
        e, c, b = inc.get(d) or {}, cfs.get(d) or {}, bal.get(d) or {}
        cur = e.get("currency_symbol") or b.get("currency_symbol") or c.get("currency_symbol")
        av = [AVAIL(x, d, lag) for x in (e, b, c) if x]
        r = {"pend": day(d), "avail": day(max(av)), "cur": cur}
        for k, ks in IS_F.items():
            r[k] = pick(e, ks)
        for k, ks in CF_F.items():
            r[k] = pick(c, ks)
        for k, ks in BS_F.items():
            r[k] = pick(b, ks)
        da = r["da_cf"] if np.isfinite(r["da_cf"]) else r["da_is"]
        r["ebitda"] = r["op"] + da if np.isfinite(r["op"]) and np.isfinite(da) else r["ebitda_v"]
        if not np.isfinite(r["debt"]):
            r["debt"] = np.nansum([r["std"], r["ltd"]]) if np.isfinite(r["std"]) or np.isfinite(r["ltd"]) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def growth(x0, x1):
    with np.errstate(all="ignore"):
        g = (x0 - x1) / np.abs(x1)
    return np.where(np.isfinite(g) & (x1 != 0), np.clip(g, -10, 10), np.nan)


def fundamental_states(fin):
    """States (one per filing): TTM flows, flows a year earlier, balance sheet, 3y revenue CAGR."""
    q = statement_table(fin, "quarterly", CFG.get("lag_q", 45))
    y = statement_table(fin, "yearly", CFG.get("lag_y", 90))
    st = []
    if len(q) >= 4:
        q = q.sort_values("pend").reset_index(drop=True)
        P = q["pend"].values
        for k in range(3, len(q)):
            if not 240 <= P[k] - P[k - 3] <= 300:
                continue
            w = q.iloc[k - 3:k + 1]
            r = {"pend": P[k], "avail": int(w["avail"].max()), "src": "q", "cur": q["cur"].iloc[k]}
            for f in FLOWS:
                v = w[f].values
                r[f] = v.sum() if np.isfinite(v).all() else np.nan
            for f in BS_F:
                r[f] = q[f].iloc[k]
            r["debt"] = q["debt"].iloc[k]
            r["rev_q"] = q["rev"].iloc[k]
            k4 = k - 4
            r["rev_q1"] = q["rev"].iloc[k4] if k4 >= 0 and 340 <= P[k] - P[k4] <= 390 else np.nan
            if k >= 7 and 340 <= P[k] - P[k4] <= 390 and 240 <= P[k4] - P[k - 7] <= 300:
                w1 = q.iloc[k - 7:k - 3]
                for f in FLOWS:
                    v = w1[f].values
                    r[f + "1"] = v.sum() if np.isfinite(v).all() else np.nan
                r["sh1"] = q["sh"].iloc[k4]
            st.append(r)
    if len(y):
        y = y.sort_values("pend").reset_index(drop=True)
        P = y["pend"].values
        for k in range(len(y)):
            r = {"pend": P[k], "avail": int(y["avail"].iloc[k]), "src": "y", "cur": y["cur"].iloc[k]}
            for f in FLOWS:
                r[f] = y[f].iloc[k]
            for f in BS_F:
                r[f] = y[f].iloc[k]
            r["debt"] = y["debt"].iloc[k]
            if k >= 1 and 340 <= P[k] - P[k - 1] <= 390:
                for f in FLOWS:
                    r[f + "1"] = y[f].iloc[k - 1]
                r["sh1"] = y["sh"].iloc[k - 1]
            st.append(r)
    if not st:
        return None
    s = pd.DataFrame(st)
    for c in [f + "1" for f in FLOWS] + ["sh1", "rev_q", "rev_q1"]:
        if c not in s:
            s[c] = np.nan
    # 3-year revenue CAGR from yearly statements available at the same time
    s["rev3"] = np.nan
    if len(y) >= 4:
        for j in s.index:
            yy = y[(y["avail"] <= s.at[j, "avail"]) & (y["pend"] <= s.at[j, "pend"])]
            if len(yy) >= 4:
                r0, r3 = yy["rev"].iloc[-1], yy["rev"].iloc[-4]
                if 3 * 365 - 60 <= yy["pend"].iloc[-1] - yy["pend"].iloc[-4] <= 3 * 365 + 60 and r0 > 0 and r3 > 0:
                    s.at[j, "rev3"] = (r0 / r3) ** (1 / 3) - 1
    # prefer the quarterly TTM when a yearly statement covers the same period end
    s["pri"] = (s["src"] == "q").astype(int)
    return s.sort_values(["avail", "pend", "pri"]).reset_index(drop=True)


def state_index(s, T):
    """Index of the state in force at each T: among states public before T, the latest period."""
    av = s["avail"].values
    key = s["pend"].values * 2 + s["pri"].values
    best = np.zeros(len(s), int)
    for j in range(1, len(s)):
        best[j] = j if key[j] >= key[best[j - 1]] else best[j - 1]
    k = np.searchsorted(av, T, side="left") - 1
    return np.where(k >= 0, best[np.maximum(k, 0)], -1)


def bad_days(dates, adj, delist):
    """Indexes b where the move dates[b-1] -> dates[b] is not a valid return (R3 gap, R4 glitch,
    R5 level break, or a ticker reused after the EODHD delisting date)."""
    lr = np.diff(np.log(adj))
    bad = set()
    for b in np.flatnonzero(np.diff(dates) > 30) + 1:
        bad.add(int(b))
    LN18, LN5 = math.log(1.8), math.log(5)
    for j in np.flatnonzero(np.abs(lr) >= LN18):
        b = j + 1
        pre = adj[j]
        back = adj[b:b + 6]
        if len(back) > 1 and np.any(np.abs(np.log(back[1:] / pre)) <= math.log(1.2)):
            bad.add(int(b))                                  # R4: reverses within 5 days
        elif lr[j] >= LN5 or lr[j] <= -math.log(1 / 0.2):
            bad.add(int(b))                                  # R5: level break
    if delist is not None:
        k = np.flatnonzero(dates > delist + 10)
        if len(k) and k[0] > 0:
            bad.add(int(k[0]))
    return np.array(sorted(bad), int)


def earnings_rows(f, fmp_e, d0, d1):
    """[(report day, eps actual, eps estimate, rev actual, rev estimate)] inside the price history."""
    out = {}
    for r in ((f.get("Earnings") or {}).get("History") or {}).values():
        rd = r.get("reportDate")
        a, e = fnum(r.get("epsActual")), fnum(r.get("epsEstimate"))
        if rd and np.isfinite(a):
            out[day(rd)] = [a, e, np.nan, np.nan]
    for r in fmp_e:
        rd = r.get("date")
        if not rd:
            continue
        t = day(rd)
        a, e = fnum(r.get("epsActual")), fnum(r.get("epsEstimated"))
        ra, re_ = fnum(r.get("revenueActual")), fnum(r.get("revenueEstimated"))
        if np.isfinite(ra) and ra == re_:
            re_ = np.nan                  # FMP's old rows copy the actual into the estimate (junk)
        if np.isfinite(a) and a == e:
            e = np.nan
        if not (np.isfinite(a) or np.isfinite(ra)):
            continue
        near = [k for k in out if abs(k - t) <= 5]
        if near:
            o = out[near[0]]
            if not np.isfinite(o[1]):
                o[1] = e
            o[2], o[3] = ra, re_
        elif np.isfinite(a):
            out[t] = [a, e, ra, re_]
    rows = sorted((k, *v) for k, v in out.items() if d0 <= k <= d1)
    return np.array(rows, float).reshape(-1, 5)


def grade_rows(fmp_g, d0, d1):
    rows = []
    for r in fmp_g:
        if not r.get("date"):
            continue
        t = day(r["date"])
        if d0 <= t <= d1:
            act = (r.get("action") or "").lower()
            rows.append((t, r.get("gradingCompany") or "", 1 if act == "upgrade" else -1 if act == "downgrade" else 0,
                         grade_class(r.get("newGrade"))))
    rows.sort()
    return rows


def load_fmp(kind, sym):
    p = CFG["scratch"] / "saq" / "fmp" / kind / f"{fmp_symbol(sym)}.json"
    if not p.exists():
        return [], False
    try:
        x = json.loads(p.read_text())
    except ValueError:
        return [], True
    return (x if isinstance(x, list) else []), True


def process(sym, f):
    g = f.get("General") or {}
    fin = f.get("Financials") or {}
    P = PRICES.get(sym)
    if P is None or not fin:
        return None
    dates, close, adj, vol = P
    if len(dates) < 130:
        return None
    S = fundamental_states(fin)
    if S is None:
        return None
    ME = CFG["me"]
    ME = ME[(ME >= max(dates[0], CFG["first_row"])) & (ME <= dates[-1] + 31)]
    i = np.searchsorted(dates, ME, side="right") - 1
    ok = (i >= 0) & (ME - dates[np.maximum(i, 0)] <= 10)
    ME, i = ME[ok], i[ok]
    k = state_index(S, ME)
    ME, i, k = ME[k >= 0], i[k >= 0], k[k >= 0]
    n = len(ME)
    if not n:
        return None
    st = S.iloc[k].reset_index(drop=True)
    # ---- market cap (buffett_screen_backtest.py / buffett_timing_backtest.py logic)
    pts = sb.share_points(fin)
    splits = sb.classify_splits(sb.detect_splits(close, adj), dates, pts)
    rclose = sb.split_basis_close(close, splits)
    sclose = sb.split_basis_close(close, splits, ("restated", "as_reported"))
    mcap = np.full(n, np.nan)
    if pts:
        per = np.array([day(p[0]) for p in pts])
        av = np.array([day(p[1]) for p in pts])
        sv = np.array([p[2] for p in pts])
        shares, sdate = np.full(n, np.nan), np.full(n, -1)
        for m in range(n):
            msk = av < ME[m]
            if msk.any():
                j = np.flatnonzero(msk)[np.argmax(per[msk])]
                if ME[m] - per[j] <= 550:
                    shares[m], sdate[m] = sv[j], per[j]
        mult = np.ones(n)
        for j, r, kind in splits:
            if kind == "as_reported":
                mult *= np.where((sdate < dates[j]) & (dates[j] <= dates[i]), r, 1.0)
        mcap = rclose[i] * shares * mult
    else:
        cik = g.get("CIK")
        cp = CFG["scratch"] / "screen_bt" / "sec_shares" / f"{int(cik)}.json" if cik and str(cik).isdigit() else None
        if cp is not None and cp.exists():
            sec = sb.sec_share_points(int(cik), cp.parent)
            for m in range(n):
                T = dt.date(1970, 1, 1) + dt.timedelta(days=int(ME[m]))
                c = [x for x in sec if x[1] < T and x[0] >= T - dt.timedelta(days=400)]
                if c:
                    end, _, sh = max(c)
                    kk = 1.0
                    for j, r, kind in splits:
                        if day(end) < dates[j] <= dates[i[m]]:
                            kk *= r
                    mcap[m] = close[i[m]] * sh * kk
    # currency (scripts/market_models.py sets CFG["fx"] for non-US markets): k_st = statement-currency
    # units per unit of the listing currency, k_usd = USD per unit of the listing currency (GBX = GBP / 100);
    # both are 1 in the US flow, so the US panel is unchanged
    k_st = k_usd = np.ones(n)
    if CFG.get("fx") is not None:
        k_st, k_usd = CFG["fx"](g, st["cur"].values, ME)
    mcap_st = mcap * k_st
    o = pd.DataFrame({"me": ME.astype(np.int32)})
    o["symbol"] = sym
    o["close"] = close[i] * k_usd
    o["adj"] = adj[i]
    o["mcap"] = mcap * k_usd
    o["pend"] = st["pend"].values
    o["fsrc"] = st["src"].values
    o["cur"] = st["cur"].values
    # ---- valuation, growth, profitability
    F = {c: st[c].values.astype(float) for c in st.columns if c not in ("src", "cur")}
    ev = mcap_st + np.nan_to_num(F["debt"]) - np.nan_to_num(F["cash"])
    ev = np.where(np.isfinite(ev), np.maximum(ev, 0.1 * mcap_st), np.nan)
    with np.errstate(all="ignore"):
        o["v_ey"] = F["ni"] / mcap_st
        o["v_ebitda_ev"] = F["ebitda"] / ev
        o["v_ebit_ev"] = F["op"] / ev
        o["v_sales_ev"] = F["rev"] / ev
        o["v_bp"] = F["equity"] / mcap_st
        o["v_cfp"] = F["cfo"] / mcap_st
        eps0, eps1 = F["ni"] / F["sh"], F["ni1"] / F["sh1"]
        geps = growth(eps0, eps1)
        o["v_inv_peg"] = np.where(np.isfinite(geps) & np.isfinite(o["v_ey"]),
                                  np.where((o["v_ey"] > 0) & (geps > 0), o["v_ey"] * geps * 100, -1.0), np.nan)
        o["g_rev"] = growth(F["rev"], F["rev1"])
        o["g_ebitda"] = growth(F["ebitda"], F["ebitda1"])
        o["g_ebit"] = growth(F["op"], F["op1"])
        o["g_eps"] = geps
        o["g_cfo"] = growth(F["cfo"], F["cfo1"])
        o["g_rev_q"] = growth(F["rev_q"], F["rev_q1"])
        o["g_rev3y"] = F["rev3"]
        rev = np.where(F["rev"] > 0, F["rev"], np.nan)
        o["p_gm"] = F["gp"] / rev
        o["p_ebit_m"] = F["op"] / rev
        o["p_ebitda_m"] = F["ebitda"] / rev
        o["p_net_m"] = F["ni"] / rev
        o["p_cfo_m"] = F["cfo"] / rev
        eq = np.where(F["equity"] > 0, F["equity"], np.nan)
        o["p_roe"] = F["ni"] / eq
        assets = np.where(F["assets"] > 0, F["assets"], np.nan)
        o["p_roa"] = F["ni"] / assets
        cap = F["equity"] + np.nan_to_num(F["debt"])
        o["p_rotc"] = F["op"] / np.where(cap > 0, cap, np.nan)
        o["p_at"] = F["rev"] / assets
        o["p_cfo"] = F["cfo"] / k_st * k_usd
    o["assets"] = F["assets"] / k_st * k_usd
    o["rev_ttm"] = F["rev"] / k_st * k_usd
    # ---- momentum and liquidity
    for mo, lab in ((3, "m_r3"), (6, "m_r6"), (9, "m_r9"), (12, "m_r12")):
        tgt = dates[i] - int(round(mo * 30.44))
        j = np.searchsorted(dates, tgt, side="right") - 1
        okj = (j >= 0) & (tgt - dates[np.maximum(j, 0)] <= 10)
        o[lab] = np.where(okj, adj[i] / adj[np.maximum(j, 0)] - 1, np.nan)
    dv = sclose * vol
    o["adv"] = np.array([float(np.median(dv[max(x - 59, 0):x + 1])) for x in i]) * k_usd
    lr = np.diff(np.log(adj), prepend=np.log(adj[0]))
    o["sig"] = [float(np.std(lr[max(x - 59, 1):x + 1])) for x in i]
    hi = pd.Series(adj).rolling(252, min_periods=20).max().values
    # ---- forward return: next-day close after ME to next-day close after the next ME
    E = CFG["entry"]                      # global entry day for each month-end (SPY calendar)
    mpos = np.searchsorted(CFG["me"], ME)
    e0, e1 = E[mpos], E[np.minimum(mpos + 1, len(E) - 1)]
    has1 = mpos + 1 < len(E)
    delist = day(g["DelistedDate"]) if g.get("DelistedDate") and g.get("IsDelisted") else None
    bad = bad_days(dates, adj, delist)
    ia = np.searchsorted(dates, e0, side="right") - 1
    ib = np.searchsorted(dates, e1, side="right") - 1
    gs = np.full(n, np.nan)
    end_day = np.full(n, -1)
    distress = np.zeros(n, bool)
    for m in range(n):
        if not has1[m] or ia[m] < 0 or e0[m] - dates[ia[m]] > 5:
            continue
        a0, b0 = ia[m], ib[m]
        bb = bad[(bad > a0) & (bad <= b0)]
        if len(bb):
            b0 = bb[0] - 1
        ended = len(bb) > 0 or e1[m] - dates[b0] > 5
        gs[m] = adj[b0] / adj[a0]
        if ended:
            end_day[m] = dates[b0]
            distress[m] = adj[b0] < 0.5 * hi[b0]
    o["g_stock"] = gs                    # gross stock return to the exit or to the end of the series
    o["end_day"] = end_day               # > 0: series ended inside the month (rest earns SPY)
    o["distress_end"] = distress
    o["after_delist"] = (ME > delist + 10) if delist is not None else False
    # ---- revisions proxies
    fe, have_e = load_fmp("earnings", sym)
    er = earnings_rows(f, fe, int(dates[0]), int(dates[-1]))
    for c in ("r_sue", "r_beats", "r_ear", "r_revsurp"):
        o[c] = np.nan
    if len(er):
        rd = er[:, 0]
        kk = np.searchsorted(rd, ME, side="left") - 1          # reports strictly before ME
        spy_d, spy_a = SPY
        for m in range(n):
            j = kk[m]
            if j < 0 or ME[m] - rd[j] > 120:
                continue
            a_, e_, ra, re_ = er[j, 1:]
            if np.isfinite(e_) and close[i[m]] > 0:
                o.at[m, "r_sue"] = (a_ - e_) / (close[i[m]] * k_st[m])
            last4 = er[max(j - 3, 0):j + 1]
            last4 = last4[(ME[m] - last4[:, 0] <= 400) & np.isfinite(last4[:, 2])]
            if len(last4) >= 2:
                o.at[m, "r_beats"] = float(np.mean(last4[:, 1] > last4[:, 2]))
            if np.isfinite(ra) and np.isfinite(re_) and re_ != 0:
                o.at[m, "r_revsurp"] = (ra - re_) / abs(re_)
            p0 = np.searchsorted(dates, rd[j], side="left") - 1
            p1 = min(p0 + 2, i[m])
            if p0 >= 0 and p1 > p0 and dates[p1] - dates[p0] <= 7:
                s0 = np.searchsorted(spy_d, dates[p0], side="right") - 1
                s1 = np.searchsorted(spy_d, dates[p1], side="right") - 1
                o.at[m, "r_ear"] = adj[p1] / adj[p0] - spy_a[s1] / spy_a[s0]
    fg, have_g = load_fmp("grades", sym)
    gr = grade_rows(fg, int(dates[0]), int(dates[-1]))
    o["fmp_fetched"] = have_g
    for c in ("r_net30", "r_net90", "r_dbuy90", "n_brokers"):
        o[c] = np.nan
    if have_g:
        gd = np.array([x[0] for x in gr]) if gr else np.array([], int)
        ga = np.array([x[2] for x in gr]) if gr else np.array([], int)

        def buy_share(T):
            lo, hi_ = np.searchsorted(gd, T - 365, side="left"), np.searchsorted(gd, T, side="left")
            last = {}
            for x in gr[lo:hi_]:
                last[x[1]] = x[3]
            return (np.mean([v == 1 for v in last.values()]) if last else np.nan), len(last)

        for m in range(n):
            T = ME[m]
            nb_ = buy_share(T)
            if nb_[1] == 0:
                continue                               # no coverage in the last year
            o.at[m, "n_brokers"] = nb_[1]
            for w, c in ((30, "r_net30"), (90, "r_net90")):
                lo, hi_ = np.searchsorted(gd, T - w, side="left"), np.searchsorted(gd, T, side="left")
                o.at[m, c] = float(ga[lo:hi_].sum())
            b0_ = buy_share(T - 90)[0]
            o.at[m, "r_dbuy90"] = nb_[0] - b0_ if np.isfinite(b0_) else np.nan
    o["cik"] = g.get("CIK")
    return o


def panel_part(path):
    out = []
    for sym, f in iter_part(path):
        g = f.get("General") or {}
        if sym not in CFG["keep"]:
            continue
        try:
            o = process(sym, f)
        except Exception as ex:  # noqa: BLE001
            print(f"  {sym}: {type(ex).__name__} {ex}", flush=True)
            o = None
        if o is not None and len(o):
            out.append(o)
    if not out:
        return None
    x = pd.concat(out, ignore_index=True)
    for c in x.columns:
        if x[c].dtype == np.float64 and c not in ("mcap", "adv", "p_cfo", "assets", "rev_ttm", "g_stock", "adj", "close"):
            x[c] = x[c].astype(np.float32)
    return x


def load_spy(path):
    x = json.loads(Path(path).read_text())
    x = sorted((day(r["date"]), float(r["adjusted_close"])) for r in x if r.get("adjusted_close"))
    return np.array([a for a, _ in x]), np.array([b for _, b in x])


def stage_panel(a):
    global SPY
    t0 = time.time()
    m = pd.read_parquet(a.scratch / "saq" / "meta.parquet")
    keep = m[(m["type"] == "Common Stock") & m["us_address"] & ~(m["max_mcap_2011"] < 20e6)]
    CFG["keep"] = set(keep["symbol"])
    SPY = load_spy(a.scratch / "letter" / "eod" / "SPY.json")
    PRICES.update(sb.load_prices(a.scratch / "eodus", CFG["keep"]))
    me = month_ends(int(SPY[0][-1]))
    if me[-1] < SPY[0][-1]:
        me = np.r_[me, SPY[0][-1]]          # live rating date (the last price day), no forward return
    CFG["me"] = me
    j = np.searchsorted(SPY[0], me, side="right")            # first SPY day after each month-end
    CFG["entry"] = np.where(j < len(SPY[0]), SPY[0][np.minimum(j, len(SPY[0]) - 1)], 10 ** 7)
    CFG["first_row"] = day("2004-09-30")
    CFG["scratch"] = a.scratch
    print(f"{len(CFG['keep'])} symbols, prices for {len(PRICES)}, {time.time() - t0:.0f}s", flush=True)
    parts = sorted(set(newest_parts(a.scratch).values()))
    res = []
    with Pool(a.workers) as p:
        for n_, x in enumerate(p.imap_unordered(panel_part, parts), 1):
            if x is not None:
                res.append(x)
            if n_ % 10 == 0:
                print(f"  {n_}/{len(parts)} parts, {sum(len(r) for r in res)} rows, {time.time() - t0:.0f}s", flush=True)
    P = pd.concat(res, ignore_index=True)
    P.to_parquet(a.scratch / "saq" / "panel.parquet", index=False)
    print(f"panel: {len(P)} rows, {P['symbol'].nunique()} symbols -> {a.scratch / 'saq' / 'panel.parquet'}")


# ---------------------------------------------------------------- stage: backtest
GRADES = {
    "valuation": ["v_ey", "v_ebitda_ev", "v_ebit_ev", "v_sales_ev", "v_bp", "v_cfp", "v_inv_peg"],
    "growth": ["g_rev", "g_ebitda", "g_ebit", "g_eps", "g_cfo", "g_rev_q", "g_rev3y"],
    "profitability": ["p_gm", "p_ebit_m", "p_ebitda_m", "p_net_m", "p_cfo_m", "p_roe", "p_roa", "p_rotc", "p_at",
                      "p_cfo"],
    "momentum": ["m_r3", "m_r6", "m_r9", "m_r12"],
    "revisions": ["r_sue", "r_beats", "r_ear", "r_revsurp", "r_net30", "r_net90", "r_dbuy90"],
}
GN = list(GRADES)
RATINGS = ["Strong Sell", "Sell", "Hold", "Buy", "Strong Buy"]
UNIVS = ["micro", "small", "mid", "large", "ap", "all"]
PERIODS = [("MAIN 2012-latest", "2012-01", "2099"), ("2005-2011 survivor-biased", "2005-01", "2011-12"),
           ("2012-2018", "2012-01", "2018-12"), ("2019-latest", "2019-01", "2099"),
           ("2022-07-latest (AP era)", "2022-06", "2099")]
LETTERS = [(0.95, "A+"), (0.90, "A"), (0.85, "A-"), (0.75, "B+"), (0.65, "B"), (0.55, "B-"), (0.45, "C+"),
           (0.35, "C"), (0.25, "C-"), (0.18, "D+"), (0.12, "D"), (0.10, "D-"), (0.0, "F")]


def letter(x):
    if not np.isfinite(x):
        return ""
    for t, l_ in LETTERS:
        if x >= t:
            return l_
    return "F"


def bucket_of(mcap):
    out = np.full(len(mcap), "", object)
    for b, (lo, hi) in BUCKETS.items():
        out[(mcap >= lo) & (mcap < hi)] = b
    return out


def sector_rank(df, cols, key="sector_r"):
    """Percentile rank (0-1] of each column within (me, sector); small sectors use the whole month."""
    out = {}
    gs = df.groupby(["me", key], sort=False)
    for c in cols:
        out[c] = gs[c].rank(pct=True).astype(np.float32)
    return pd.DataFrame(out, index=df.index)


def clean_panel(P, meta, a, usd_only=True, min_close=1.0):
    """Cleaning rules (counts in cleaning.csv) and the rating universe. For non-US markets
    (scripts/market_models.py): usd_only=False keeps statements in any currency (converted there) and
    min_close sets the price floor in USD (pence-quoted UK large caps trade below $1)."""
    P = P.merge(meta[["symbol", "name", "industry", "sector", "is_delisted"]], on="symbol", how="left")
    P["ym"] = pd.to_datetime(P["me"], unit="D").dt.strftime("%Y-%m")
    P = P[P["ym"] >= "2004-09"]
    cl = []

    def drop(lab, m):
        nonlocal P
        x = P[m]
        big = x["mcap"] >= MIN_MCAP
        cl.append({"rule": lab, "rows": int(m.sum()), "rows_ge_50m": int(big.sum()), "symbols": x["symbol"].nunique(),
                   "examples": " ".join(x[big].sort_values("mcap", ascending=False).drop_duplicates("symbol")
                                        ["symbol"].str.replace(".US", "", regex=False).head(10))})
        P = P[~m]

    cl.append({"rule": "panel rows (US common stocks with statements and prices, 2004-09 on)", "rows": len(P),
               "rows_ge_50m": int((P["mcap"] >= MIN_MCAP).sum()), "symbols": P["symbol"].nunique()})
    drop("fund / ETF / closed-end fund / trust by name or industry",
         np.array([is_fund(n, i) for n, i in zip(P["name"], P["industry"])]))
    if usd_only:
        drop("statements not in USD", P["cur"].fillna("USD") != "USD")
    drop("ticker reused after the EODHD delisting date", P["after_delist"].astype(bool))
    drop("no market cap (no share count)", ~np.isfinite(P["mcap"]) | (P["mcap"] <= 0))
    drop("raw close < $1" if min_close == 1.0 else f"close < ${min_close:g}", P["close"] < min_close)
    drop("market cap not within 1%-100x total assets or > $10tn",
         (P["assets"] > 0) & ((P["mcap"] < 0.01 * P["assets"]) | (P["mcap"] > 100 * P["assets"])) | (P["mcap"] > 1e13))
    # R6 monthly
    s_ = P["mcap"] / P["adj"]                 # proportional to the share count (split-proof)
    turn = P["adv"] / P["mcap"]
    g = pd.DataFrame({"symbol": P["symbol"], "s": s_, "t": turn})
    ms = g.groupby("symbol")["s"].transform("median")
    mt = g.groupby("symbol")["t"].transform("median")
    ny = g.groupby("symbol")["s"].transform("size")
    r6 = (ny >= 24) & (((s_ > 3 * ms) & (turn < mt / 3)) | ((s_ < ms / 3) & (turn > 3 * mt)))
    drop("R6 market cap inconsistent with price history and volume", r6)
    # one symbol per CIK and month (most traded)
    P = P.sort_values("adv", ascending=False)
    dup = P["cik"].notna() & P.duplicated(["me", "cik"])
    drop("second share class (same CIK and month, less traded)", dup)
    P = P.sort_values(["me", "symbol"]).reset_index(drop=True)
    return P, cl


def build_ratings(P):
    """Metric ranks, grades, quant score, rating, on the rating universe (cleaned, >= $50m)."""
    R = P[P["mcap"] >= MIN_MCAP].copy().reset_index(drop=True)
    n_sec = R.groupby(["me", "sector"])["symbol"].transform("size")
    R["sector_r"] = np.where((n_sec >= 20) & (R["sector"] != "Unknown"), R["sector"], "_all")
    cols = [c for g in GN for c in GRADES[g]]
    rk = sector_rank(R, cols)
    for gname in GN:
        cs = GRADES[gname]
        n_ok = rk[cs].notna().sum(axis=1)
        raw = rk[cs].mean(axis=1).where(n_ok >= 2)
        R["raw_" + gname] = raw.astype(np.float32)
    gr = sector_rank(R, ["raw_" + g for g in GN])
    for gname in GN:
        R["G_" + gname] = gr["raw_" + gname].fillna(0.5).astype(np.float32)
        R["has_" + gname] = gr["raw_" + gname].notna()
    return R


def rate(R, grades, col="score"):
    sc = R[["G_" + g for g in grades]].mean(axis=1)
    pct = sc.groupby(R["me"]).rank(pct=True)
    rating = np.select([pct >= 0.95, pct >= 0.80, pct >= 0.20, pct >= 0.05], [4, 3, 2, 1], 0)
    return sc.values, pct.values, rating


class Engine:
    """Monthly portfolios: weights at each rating month, returns to the next month's entry."""

    def __init__(self, R, spy_m, months):
        self.months = months
        self.spy = spy_m
        self.d = {}
        # optional extra one-way costs on buys / sells (stamp duty, transaction taxes): columns c_buy,
        # c_sell (scripts/market_models.py); absent in the US flow
        self.extra = {}
        for m, g in R.groupby("me"):
            self.d[m] = {s: (r, rh, c, a, sg) for s, r, rh, c, a, sg in
                         zip(g["symbol"], g["ret"], g["ret_h"], g["c_rate"], g["adv"], g["sig"])}
            if "c_buy" in g:
                self.extra[m] = {s: (b, sl) for s, b, sl in zip(g["symbol"], g["c_buy"], g["c_sell"]) if b or sl}

    def run(self, W, cost=True, hair=False, impact_aum=None):
        prev, prev_c = {}, {}
        rows, contrib = [], {}
        for m in self.months:
            w = W.get(m) or {}
            d = self.d.get(m, {})
            sp = self.spy[m]
            keys = set(w) | set(prev)
            c, to, caps = 0.0, 0.0, []
            for s in keys:
                t = abs(w.get(s, 0.0) - prev.get(s, 0.0))
                if t == 0:
                    continue
                x = d.get(s)
                rate_ = x[2] if x is not None else prev_c.get(s, 0.01)
                to += t
                if cost:
                    c += t * rate_
                    ex = self.extra.get(m, {}).get(s)
                    if ex is not None:
                        c += t * (ex[0] if w.get(s, 0.0) > prev.get(s, 0.0) else ex[1])
                    if impact_aum and x is not None:
                        sg = x[4] if np.isfinite(x[4]) and x[4] > 0 else 0.03
                        c += t * sg * math.sqrt(t * impact_aum / max(x[3], 1e3))
                if x is not None and s in w and np.isfinite(x[3]):
                    caps.append(0.05 * x[3] / t)
            if not w:
                rows.append({"me": m, "gross": sp, "cost": c, "turnover": to / 2, "n": 0})
                prev, prev_c = {}, {}
                continue
            gross, rets = 0.0, {}
            for s, wt in w.items():
                x = d.get(s)
                r = x[1 if hair else 0] if x is not None else np.nan
                if not np.isfinite(r):
                    r = sp
                rets[s] = r
                gross += wt * r
                contrib[s] = contrib.get(s, 0.0) + wt * (r - sp)
            rows.append({"me": m, "gross": gross, "cost": c, "turnover": to / 2, "n": len(w),
                         "cap5": float(np.median(caps)) if caps else np.nan})
            prev = {s: wt * (1 + rets[s]) / (1 + gross) for s, wt in w.items()}
            prev_c = {s: (d[s][2] if s in d else 0.01) for s in w}
        out = pd.DataFrame(rows)
        out["net"] = (1 + out["gross"]) * (1 - out["cost"]) - 1
        return out, contrib


def ew(idx):
    idx = list(idx)
    return {s: 1.0 / len(idx) for s in idx} if idx else None


def holdings_simple(R, univ, kind, rating_col="rating", score_col="score", exclude=()):
    W = {}
    for m, g in R[R[univ]].groupby("me"):
        if exclude:
            g = g[~g["symbol"].isin(exclude)]
        if kind == "SB":
            sel = g.loc[g[rating_col] == 4, "symbol"]
            W[m] = ew(sel.values) if len(sel) else ew(g["symbol"].values)
        elif kind == "SS":
            W[m] = ew(g.loc[g[rating_col] == 0, "symbol"].values)
        elif kind == "top20":
            W[m] = ew(g.nlargest(20, score_col)["symbol"].values)
        elif kind == "EW":
            W[m] = ew(g["symbol"].values)
        elif kind == "CW":
            W[m] = dict(zip(g["symbol"], g["mcap"] / g["mcap"].sum()))
    return W


def holdings_ap(R, univ, months, rating_col="rating", score_col="score", max_hold=12, exclude=()):
    """Alpha Picks imitation: 2 picks a month from stocks Strong Buy for 3 month-ends, not held / not
    picked in 12 months; sell after max_hold months or when the rating falls below Hold."""
    rat = {m: dict(zip(g["symbol"], g[rating_col])) for m, g in R.groupby("me")}
    U = R[R[univ]]
    cand = {m: g.sort_values(score_col, ascending=False) for m, g in U.groupby("me")}
    W, held, last_pick, picks = {}, {}, {}, []
    allm = sorted(rat)
    pos = {m: k for k, m in enumerate(allm)}
    for m in months:
        if m not in pos:  # no rated stocks this month (thin early history in small markets)
            W[m] = None
            continue
        k = pos[m]
        rm = rat[m]
        for s in list(held):
            age = k - held[s]
            if (max_hold and age >= max_hold) or s not in rm or rm[s] <= 1:
                del held[s]
        prev = [rat[allm[k - j]] for j in (1, 2) if k - j >= 0]
        c = cand.get(m)
        n_new = 0
        if c is not None and len(prev) == 2:
            for s, rt in zip(c["symbol"], c[rating_col]):
                if n_new == 2:
                    break
                if rt != 4 or s in held or s in exclude or any(p.get(s) != 4 for p in prev):
                    continue
                if s in last_pick and k - last_pick[s] < 12:
                    continue
                held[s] = k
                last_pick[s] = k
                picks.append({"me": m, "symbol": s})
                n_new += 1
        W[m] = ew(list(held)) if held else None
    return W, picks


def compound_factors(a, E):
    """FF5 + MOM daily -> windows (E[k], E[k+1]] in percent -> decimal."""
    ff = pd.read_csv(a.scratch / "ffdaily" / "F-F_Research_Data_5_Factors_2x3_daily.csv", skiprows=3)
    ff = ff[ff.iloc[:, 0].astype(str).str.strip().str.fullmatch(r"\d{8}")]
    ff.columns = ["date"] + [c.strip() for c in ff.columns[1:]]
    mo = pd.read_csv(a.scratch / "ffdaily" / "F-F_Momentum_Factor_daily.csv", skiprows=13)
    mo = mo[mo.iloc[:, 0].astype(str).str.strip().str.fullmatch(r"\d{8}")]
    mo.columns = ["date", "MOM"]
    f = ff.merge(mo, on="date")
    f["d"] = [day(f"{x[:4]}-{x[4:6]}-{x[6:]}") for x in f["date"].astype(str).str.strip()]
    for c in ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF", "MOM"]:
        f[c] = f[c].astype(float) / 100
    last = f["d"].max()
    out = {}
    for m, (e0, e1) in E.items():
        if e1 > last:
            continue
        x = f[(f["d"] > e0) & (f["d"] <= e1)]
        if len(x):
            out[m] = {c: float(np.prod(1 + x[c]) - 1) for c in ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF", "MOM"]}
    return pd.DataFrame(out).T


def nw_ols(y, X, lags=3):
    X = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    n = len(y)
    XtXi = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    t = b / np.sqrt(np.diag(V))
    r2 = 1 - e.var() / y.var()
    return b, t, r2


def stats(r, spy, bench=None, turnover=None):
    r = np.asarray(r, float)
    n = len(r)
    if n < 6:
        return {}
    yrs = n / 12
    cagr = np.prod(1 + r) ** (1 / yrs) - 1
    sc = np.prod(1 + spy) ** (1 / yrs) - 1
    wealth = np.cumprod(1 + r)
    mdd = float(np.min(wealth / np.maximum.accumulate(np.r_[1, wealth])[1:] - 1))
    beta = float(np.cov(r, spy)[0, 1] / np.var(spy, ddof=1))
    o = {"months": n, "cagr": cagr, "spy_cagr": sc, "exc_spy": cagr - sc, "vol": float(np.std(r, ddof=1) * np.sqrt(12)),
         "mdd": mdd, "beta": beta, "hit_vs_spy": float(np.mean(r > spy))}
    if bench is not None:
        bc = np.prod(1 + np.asarray(bench)) ** (1 / yrs) - 1
        o["bucket_ew_cagr"] = bc
        o["exc_bucket"] = cagr - bc
    if turnover is not None:
        o["turnover_yr"] = float(np.mean(turnover) * 12)
    return o


def ff_reg(r, F):
    """r: Series by me; F: factor frame by me."""
    j = F.index.intersection(r.index)
    if len(j) < 24:
        return {}
    y = r.loc[j].values - F.loc[j, "RF"].values
    X = F.loc[j, ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "MOM"]].values
    b, t, r2 = nw_ols(y, X)
    return {"ff_alpha_yr": (1 + b[0]) ** 12 - 1, "ff_alpha_t": t[0], "b_mkt": b[1], "b_smb": b[2], "b_hml": b[3],
            "b_rmw": b[4], "b_cma": b[5], "b_mom": b[6], "t_mom": t[6], "ff_r2": r2, "ff_months": len(j)}


def series_at(S, d):
    k = np.searchsorted(S[0], np.asarray(d), side="right") - 1
    return np.where(k >= 0, S[1][np.maximum(k, 0)], np.nan)


def prepare(a):
    """Cleaned panel with returns, ratings, buckets and universes."""
    P = pd.read_parquet(a.scratch / "saq" / "panel.parquet")
    meta = pd.read_parquet(a.scratch / "saq" / "meta.parquet")
    spy = load_spy(a.scratch / "letter" / "eod" / "SPY.json")
    me_all = np.array(sorted(P["me"].unique()))
    true_me = me_all[[(dt.date(1970, 1, 1) + dt.timedelta(days=int(x) + 1)).day == 1 for x in me_all]]
    entry = {}
    for m in true_me:
        j = np.searchsorted(spy[0], m, side="right")
        entry[m] = spy[0][j] if j < len(spy[0]) else None
    E = {m: (entry[m], entry[n]) for m, n in zip(true_me[:-1], true_me[1:]) if entry[n] is not None}
    P, cl = clean_panel(P, meta, a)
    # returns: stock until its exit / series end, SPY after that
    e1 = P["me"].map({m: v[1] for m, v in E.items()})
    ended = P["end_day"] > 0
    spy_rest = np.where(ended, series_at(spy, e1.fillna(0)) / series_at(spy, P["end_day"].clip(lower=0)), 1.0)
    P["ret"] = np.where(e1.notna(), P["g_stock"] * spy_rest - 1, np.nan)
    P["ret_h"] = np.where(e1.notna(), P["g_stock"] * np.where(P["distress_end"], 0.7, 1.0) * spy_rest - 1, np.nan)
    P = P.sort_values(["symbol", "me"])
    P["mcap3"] = P.groupby("symbol")["mcap"].transform(lambda x: x.rolling(3, min_periods=3).mean())
    R = build_ratings(P)
    R["score"], R["pct"], R["rating"] = rate(R, GN)
    R["bucket"] = bucket_of(R["mcap"].values)
    R["c_rate"] = R["bucket"].map(COST).astype(float)
    R["liquid"] = R["adv"] >= R["bucket"].map(LIQ).astype(float)
    for b in BUCKETS:
        R[b] = (R["bucket"] == b) & R["liquid"]
    R["reit"] = R["industry"].fillna("").str.contains("REIT")
    R["ap"] = (R["mcap3"] >= 500e6) & (R["close"] >= 10) & R["liquid"] & ~R["reit"]
    R["all"] = R["liquid"]
    R["ym"] = pd.to_datetime(R["me"], unit="D").dt.strftime("%Y-%m")
    spy_m = {m: series_at(spy, v[1]) / series_at(spy, v[0]) - 1 for m, v in E.items()}
    iwm = load_spy(a.scratch / "saq" / "iwm" / "IWM.json")
    iwm_m = {m: series_at(iwm, v[1]) / series_at(iwm, v[0]) - 1 for m, v in E.items()}
    return P, R, cl, E, spy_m, iwm_m, spy, true_me


def period_months(months, lo, hi):
    ym = {m: (dt.date(1970, 1, 1) + dt.timedelta(days=int(m))).strftime("%Y-%m") for m in months}
    return [m for m in months if lo <= ym[m] <= hi]


def ym_of(m):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(m))).strftime("%Y-%m")


def stage_backtest(a):
    t0 = time.time()
    globals()["SPYG"] = load_spy(a.scratch / "letter" / "eod" / "SPY.json")
    OUT.mkdir(parents=True, exist_ok=True)
    P, R, cl, E, spy_m, iwm_m, spy, true_me = prepare(a)
    months = [m for m in sorted(E) if ym_of(m) >= RATE_START]
    print(f"prepared: {len(R)} rated rows, {len(months)} months, {time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(cl).to_csv(OUT / "cleaning.csv", index=False)
    F = compound_factors(a, E)
    eng = Engine(R, spy_m, months)
    SP = pd.Series(spy_m)
    IW = pd.Series(iwm_m)

    # ---- liquidity filter and coverage
    R12 = R[R["ym"] >= "2012-01"]
    liq = []
    for b in BUCKETS:
        x = R12[R12["bucket"] == b]
        liq.append({"bucket": b, "rated_stock_months": len(x), "removed_by_liquidity": int((~x["liquid"]).sum()),
                    "share_removed": float((~x["liquid"]).mean()), "avg_names_per_month_after": x["liquid"].sum() / x["me"].nunique(),
                    "median_adv_after": float(x.loc[x["liquid"], "adv"].median())})
    x = R12[R12["mcap3"] >= 500e6]
    liq.append({"bucket": "ap (>= $500m 3m avg)", "rated_stock_months": len(x),
                "removed_by_liquidity": int((~x["liquid"]).sum()),
                "removed_by_price_lt_10": int((x["close"] < 10).sum()), "removed_reit": int(x["reit"].sum()),
                "avg_names_per_month_after": x["ap"].sum() / x["me"].nunique()})
    pd.DataFrame(liq).to_csv(OUT / "liquidity.csv", index=False)
    cov = []
    for b in list(BUCKETS) + ["all"]:
        x = R12[R12[b]] if b != "all" else R12[R12["all"]]
        row = {"bucket": b, "stock_months": len(x)}
        for c in ["r_sue", "r_beats", "r_ear", "r_revsurp", "r_net90", "r_dbuy90"]:
            row["has_" + c] = float(x[c].notna().mean())
        row["fmp_fetched"] = float(x["fmp_fetched"].mean())
        row["median_brokers_if_covered"] = float(x["n_brokers"].median())
        row["revisions_grade_available"] = float(x["has_revisions"].mean())
        for g_ in GN:
            row["grade_avail_" + g_] = float(x["has_" + g_].mean())
        cov.append(row)
    pd.DataFrame(cov).to_csv(OUT / "coverage.csv", index=False)
    rc = R12.groupby(["bucket", "rating"]).size().unstack(fill_value=0)
    rc.columns = [RATINGS[c] for c in rc.columns]
    rc.to_csv(OUT / "rating_counts_by_bucket.csv")

    # ---- strategies
    def strat_runs(R_, rating_col="rating", score_col="score", exclude=(), univs=UNIVS, kinds=None):
        res = {}
        for u in univs:
            for k in (kinds or ["EW", "CW", "SB", "top20", "AP", "APb", "SS"]):
                if k in ("AP", "APb"):
                    W, picks = holdings_ap(R_, u, months, rating_col, score_col, 12 if k == "AP" else None, exclude)
                else:
                    W = holdings_simple(R_, u, k, rating_col, score_col, exclude)
                    picks = None
                res[(u, k)] = (W, picks)
        return res

    H = strat_runs(R)
    runs = {}
    for (u, k), (W, _) in H.items():
        out, contrib = eng.run(W)
        runs[(u, k, "base")] = (out.set_index("me"), contrib)
    for k in ["SB", "top20", "AP"]:
        W = H[("micro", k)][0]
        runs[("micro", k, "delist_haircut")] = (eng.run(W, hair=True)[0].set_index("me"), None)
        for aum in (1e6, 10e6, 50e6):
            runs[("micro", k, f"impact_aum_{aum / 1e6:.0f}m")] = (eng.run(W, impact_aum=aum)[0].set_index("me"), None)
    print(f"strategies run: {len(runs)}, {time.time() - t0:.0f}s", flush=True)

    # ---- statistics
    def evaluate(out, u, mlist):
        o = out.loc[[m for m in mlist if m in out.index]]
        if len(o) < 12:
            return {}
        ew_ = runs[(u, "EW", "base")][0].loc[o.index, "net"]
        s_net = stats(o["net"].values, SP.loc[o.index].values, ew_.values, o["turnover"].values)
        s_gr = stats(o["gross"].values, SP.loc[o.index].values)
        res = {"cagr_gross": s_gr["cagr"], **{k: v for k, v in s_net.items()}}
        res["cagr_net"] = res.pop("cagr")
        res["avg_names"] = float(o["n"].mean())
        res["aum_at_5pct_adv_median_trade"] = float(np.nanmedian(o["cap5"])) if "cap5" in o else np.nan
        res.update(ff_reg(o["net"], F))
        if u in ("micro", "small"):
            iw = stats(IW.loc[o.index].values, SP.loc[o.index].values)
            res["iwm_cagr"] = iw["cagr"]
        return res

    rows = []
    for (u, k, var), (out, _) in runs.items():
        for pn, lo, hi in PERIODS:
            st_ = evaluate(out, u, period_months(months, lo, hi))
            if st_:
                rows.append({"universe": u, "strategy": k, "variant": var, "period": pn, **st_})
    RES = pd.DataFrame(rows)
    RES.to_csv(OUT / "results.csv", index=False)
    # by calendar year (return year = the year of the holding month)
    yr = []
    for (u, k, var), (out, _) in runs.items():
        if var != "base":
            continue
        o = out.copy()
        o["year"] = [int(ym_of(E[m][1])[:4]) for m in o.index]
        for y, g in o.groupby("year"):
            yr.append({"universe": u, "strategy": k, "year": y, "net": float(np.prod(1 + g["net"]) - 1),
                       "spy": float(np.prod(1 + SP.loc[g.index]) - 1), "months": len(g)})
    YR = pd.DataFrame(yr)
    YR.to_csv(OUT / "by_year.csv", index=False)

    # ---- leave the top 5 contributors out (MAIN period)
    m12 = period_months(months, "2012-01", "2099")
    loo = []
    for u in UNIVS:
        for k in ["SB", "top20", "AP"]:
            out, _ = runs[(u, k, "base")]
            W = H[(u, k)][0]
            _, contrib = eng.run({m: W[m] for m in m12 if m in W})
            top = [s for s, _ in sorted(contrib.items(), key=lambda x: -x[1])[:5]]
            if k == "AP":
                W2, _ = holdings_ap(R, u, months, exclude=set(top))
            else:
                W2 = holdings_simple(R, u, k, exclude=set(top))
            o2 = eng.run(W2)[0].set_index("me")
            base = evaluate(out, u, m12)
            new = evaluate(o2, u, m12)
            loo.append({"universe": u, "strategy": k, "top5": " ".join(x.replace(".US", "") for x in top),
                        "top5_share_of_excess": (sum(contrib[s] for s in top) / sum(contrib.values())
                                                 if sum(contrib.values()) > 0 else np.nan),
                        "total_excess_contrib": sum(contrib.values()),
                        "cagr_net": base.get("cagr_net"), "exc_spy": base.get("exc_spy"), "ff_alpha": base.get("ff_alpha_yr"),
                        "cagr_net_ex_top5": new.get("cagr_net"), "exc_spy_ex_top5": new.get("exc_spy"),
                        "exc_bucket_ex_top5": new.get("exc_bucket"), "ff_alpha_ex_top5": new.get("ff_alpha_yr"),
                        "ff_alpha_t_ex_top5": new.get("ff_alpha_t")})
    pd.DataFrame(loo).to_csv(OUT / "leave_top5_out.csv", index=False)
    print(f"stats + LOO done, {time.time() - t0:.0f}s", flush=True)

    # ---- ablation
    abl = []
    variants = [("all five", GN)] + [(f"without {g}", [x for x in GN if x != g]) for g in GN] + \
               [(f"{g} only", [g]) for g in GN]
    for vname, gs in variants:
        R["score_v"], _, R["rating_v"] = rate(R, gs)
        for u in ["micro", "small", "mid", "large", "ap"]:
            for k in ["SB", "top20", "AP"]:
                if k == "AP":
                    W, _ = holdings_ap(R, u, months, "rating_v", "score_v")
                else:
                    W = holdings_simple(R, u, k, "rating_v", "score_v")
                out = eng.run(W)[0].set_index("me")
                for pn, lo, hi in (PERIODS[0], PERIODS[4]):
                    st_ = evaluate(out, u, period_months(months, lo, hi))
                    abl.append({"variant": vname, "universe": u, "strategy": k, "period": pn,
                                **{c: st_.get(c) for c in ["cagr_net", "exc_spy", "exc_bucket", "ff_alpha_yr",
                                                           "ff_alpha_t", "b_mom", "turnover_yr"]}})
    ABL = pd.DataFrame(abl)
    ABL.to_csv(OUT / "ablation.csv", index=False)
    print(f"ablation done, {time.time() - t0:.0f}s", flush=True)

    # ---- Strong Buy vs Strong Sell monthly spread by bucket and the rating-sorted returns
    sp_rows = []
    for u in UNIVS:
        x = R[R[u] & R["me"].isin(m12)]
        g = x.groupby(["me", "rating"])["ret"].mean().unstack()
        for rt in range(5):
            if rt in g:
                v = g[rt].dropna()
                sp_rows.append({"universe": u, "rating": RATINGS[rt], "months": len(v),
                                "avg_monthly_ret": float(v.mean()), "ann_geo": float(np.prod(1 + v) ** (12 / len(v)) - 1)})
    pd.DataFrame(sp_rows).to_csv(OUT / "rating_sorted_returns.csv", index=False)

    # ---- validation against the real Alpha Picks
    val = validate(a, R, E, spy_m, runs, months)
    # picks of the imitation in the ap universe
    pk = pd.DataFrame(H[("ap", "AP")][1])
    pk["date"] = pk["me"].map(lambda m: dstr(m))
    pk[["date", "symbol"]].to_csv(OUT / "ap_imitation_picks.csv", index=False)
    write_summary(RES, YR, pd.DataFrame(loo), ABL, val, cl, liq, cov, len(variants))
    print(f"backtest done, {time.time() - t0:.0f}s")


def validate(a, R, E, spy_m, runs, months):
    pos = pd.read_csv(a.scratch / "ap_pos.csv")
    pos = pos.sort_values("snapshot_date").drop_duplicates(["symbol", "picked_date", "closed_date"], keep="last")
    picks = pos.drop_duplicates(["symbol", "picked_date"])[["symbol", "picked_date"]].copy()
    meta = pd.read_parquet(a.scratch / "saq" / "meta.parquet")
    me_sorted = np.array(sorted(R["me"].unique()))
    rows = []
    idx = R.set_index(["me", "symbol"])
    for s, pdte in zip(picks["symbol"], picks["picked_date"]):
        es = s.replace(".", "-") + ".US"
        k = np.searchsorted(me_sorted, day(pdte), side="left") - 1
        m = me_sorted[k]
        mm = meta[meta["symbol"] == es]
        r = {"symbol": s, "picked_date": pdte, "rating_date": dstr(m),
             "in_meta": len(mm) > 0, "us_address": bool(mm["us_address"].iloc[0]) if len(mm) else None}
        if (m, es) in idx.index:
            x = idx.loc[(m, es)]
            r.update(rated=True, rating=RATINGS[int(x["rating"])], score_pct=float(x["pct"]), bucket=x["bucket"],
                     **{g: letter(float(x["G_" + g])) for g in GN})
        else:
            r.update(rated=False)
        rows.append(r)
    V = pd.DataFrame(rows)
    V.to_csv(OUT / "validation_alpha_picks.csv", index=False)
    # real Alpha Picks calendar-time EW monthly returns (open positions at each entry day)
    syms = set(pos["symbol"].str.replace(".", "-", regex=False) + ".US")
    PR = sb.load_prices(a.scratch / "eodus", syms)
    pos["closed_d"] = [day(x) if isinstance(x, str) and x else 10 ** 7 for x in pos["closed_date"]]
    pos["picked_d"] = [day(x) for x in pos["picked_date"]]
    real = {}
    for m in months:
        e0, e1 = E[m]
        if dstr(e0) < "2022-07-01":
            continue
        op = pos[(pos["picked_d"] <= e0) & (pos["closed_d"] > e0)].drop_duplicates(["symbol", "picked_date"])
        rs = []
        for s, cd in zip(op["symbol"], op["closed_d"]):
            p = PR.get(s.replace(".", "-") + ".US")
            if p is None:
                continue
            d_, _, adj, _ = p
            x0 = series_at((d_, adj), e0)
            end = min(e1, cd)
            x1 = series_at((d_, adj), end)
            rr = x1 / x0 * (series_at(SPYG, e1) / series_at(SPYG, end) if end < e1 else 1) - 1
            if np.isfinite(rr):
                rs.append(rr)
        if rs:
            real[m] = float(np.mean(rs))
    real = pd.Series(real)
    out = []
    for k in ["SB", "top20", "AP", "APb", "EW", "CW"]:
        for u in ["ap", "large", "mid", "all"]:
            o = runs[(u, k, "base")][0]["net"]
            j = real.index.intersection(o.index)
            if len(j) < 12:
                continue
            yrs = len(j) / 12
            spj = pd.Series(spy_m).loc[j]
            out.append({"universe": u, "strategy": k, "months": len(j), "corr_with_real_AP": float(np.corrcoef(real.loc[j], o.loc[j])[0, 1]),
                        "corr_excess_vs_spy": float(np.corrcoef(real.loc[j] - spj, o.loc[j] - spj)[0, 1]),
                        "replica_cagr_net": float(np.prod(1 + o.loc[j]) ** (1 / yrs) - 1),
                        "real_AP_cagr_gross": float(np.prod(1 + real.loc[j]) ** (1 / yrs) - 1),
                        "spy_cagr": float(np.prod(1 + pd.Series(spy_m).loc[j]) ** (1 / yrs) - 1)})
    C = pd.DataFrame(out)
    C.to_csv(OUT / "validation_returns.csv", index=False)
    # base rates (share rated Strong Buy / >= Buy among all rated and among the AP universe, 2022-06 on)
    x = R[R["ym"] >= "2022-06"]
    base = {"sb_share_all_rated": float((x["rating"] == 4).mean()), "buy_or_better_all_rated": float((x["rating"] >= 3).mean()),
            "sb_share_ap_universe": float((x.loc[x["ap"], "rating"] == 4).mean()),
            "buy_or_better_ap_universe": float((x.loc[x["ap"], "rating"] >= 3).mean())}
    # overlap of the imitation's picks (ap universe) with the real picks: same symbol within 3 months
    W_, picks_ = holdings_ap(R, "ap", months)
    im = pd.DataFrame(picks_)
    im["d"] = im["me"]
    hit = 0
    for s_, pdte in zip(V["symbol"], V["picked_date"]):
        es = s_.replace(".", "-") + ".US"
        dd = im.loc[im["symbol"] == es, "d"]
        if len(dd) and np.any(np.abs(dd.values - day(pdte)) <= 92):
            hit += 1
    base["real_picks_also_picked_by_imitation_within_3m"] = hit
    base["real_picks"] = len(V)
    base["imitation_picks_2022_07_on"] = int((im["d"] >= day("2022-06-30")).sum())
    pd.DataFrame([base]).to_csv(OUT / "validation_base_rates.csv", index=False)
    return V, C, base


# ---------------------------------------------------------------- stage: live
def trend_part(args):
    path, want = args
    rows = []
    for sym, f in iter_part(path):
        if sym not in want:
            continue
        tr = (f.get("Earnings") or {}).get("Trend") or {}
        r = {"symbol": sym}
        for v in tr.values():
            per = v.get("period")
            if per not in ("0y", "+1y"):
                continue
            p = "fy1" if per == "0y" else "fy2"
            cur, d30, d90 = fnum(v.get("epsTrendCurrent")), fnum(v.get("epsTrend30daysAgo")), fnum(v.get("epsTrend90daysAgo"))
            r[p + "_eps_est"] = cur
            r[p + "_n_analysts"] = fnum(v.get("earningsEstimateNumberOfAnalysts"))
            r[p + "_up30"] = fnum(v.get("epsRevisionsUpLast30days"))
            r[p + "_down30"] = fnum(v.get("epsRevisionsDownLast30days"))
            r[p + "_chg30"] = (cur - d30) / abs(d30) if np.isfinite(d30) and d30 != 0 else np.nan
            r[p + "_chg90"] = (cur - d90) / abs(d90) if np.isfinite(d90) and d90 != 0 else np.nan
        rows.append(r)
    return rows


def stage_live(a):
    OUT.mkdir(parents=True, exist_ok=True)
    globals()["SPYG"] = load_spy(a.scratch / "letter" / "eod" / "SPY.json")
    P, R, cl, E, spy_m, iwm_m, spy, true_me = prepare(a)
    last = R["me"].max()
    L = R[R["me"] == last].copy()
    # Strong Buy at the two previous month-ends (the ~75-day rule)
    prev = sorted(R["me"].unique())[-3:-1]
    sb_prev = [set(R.loc[(R["me"] == m) & (R["rating"] == 4), "symbol"]) for m in prev]
    want = set(L["symbol"])
    newest_parts(a.scratch)
    with Pool(a.workers) as p:
        T = pd.DataFrame([r for part in p.imap_unordered(trend_part, [(x, want) for x in fund_parts(a.scratch)]) for r in part])
    L = L.merge(T, on="symbol", how="left")
    for p_ in ("fy1", "fy2"):
        up, dn = L.get(p_ + "_up30"), L.get(p_ + "_down30")
        L[p_ + "_net30"] = (up.fillna(0) - dn.fillna(0)) / (up.fillna(0) + dn.fillna(0) + 1)
        L.loc[up.isna() & dn.isna(), p_ + "_net30"] = np.nan
    live_cols = ["fy1_net30", "fy2_net30", "fy1_chg30", "fy1_chg90", "fy2_chg30", "fy2_chg90"]
    rk = sector_rank(L, live_cols)
    n_ok = rk.notna().sum(axis=1)
    raw = rk.mean(axis=1).where(n_ok >= 2)
    L["raw_rev_live"] = raw
    L["G_revisions_live"] = L.groupby("sector_r")["raw_rev_live"].rank(pct=True).fillna(0.5)
    L["score_live"] = L[["G_valuation", "G_growth", "G_profitability", "G_momentum", "G_revisions_live"]].mean(axis=1)
    pct = L["score_live"].rank(pct=True)
    L["rating_live"] = [RATINGS[x] for x in np.select([pct >= 0.95, pct >= 0.80, pct >= 0.20, pct >= 0.05], [4, 3, 2, 1], 0)]
    L["rating"] = [RATINGS[int(x)] for x in L["rating"]]
    L["ap_eligible"] = L["ap"] & (L["rating"] == "Strong Buy") & L["symbol"].isin(sb_prev[0]) & L["symbol"].isin(sb_prev[1])
    for g in GN:
        L[g[:4] + "_grade"] = [letter(x) for x in L["G_" + g]]
    L["fwd_pe_fy1"] = np.where(L["fy1_eps_est"] > 0, L["close"] / L["fy1_eps_est"], np.nan)
    L["rating_date"] = dstr(last)
    L["check_fund"] = L["industry"].fillna("") == "Asset Management"     # closed-end funds can slip through
    cols = (["rating_date", "symbol", "name", "sector", "industry", "check_fund", "bucket", "mcap", "close", "adv", "liquid", "ap",
             "ap_eligible", "score", "pct", "rating", "score_live", "rating_live"]
            + [g[:4] + "_grade" for g in GN] + ["G_" + g for g in GN] + ["G_revisions_live", "fwd_pe_fy1"]
            + [c for c in T.columns if c != "symbol"] + ["fy1_net30", "fy2_net30"])
    L = L.sort_values("score", ascending=False)
    L[cols].to_csv(OUT / "live_ranking.csv", index=False, float_format="%.6g")
    top = []
    for b in BUCKETS:
        x = L[(L["bucket"] == b) & L["liquid"]].head(30).copy()
        x["rank_in_bucket"] = range(1, len(x) + 1)
        top.append(x)
    pd.concat(top)[["bucket", "rank_in_bucket"] + cols[1:]].to_csv(OUT / "live_top30_by_bucket.csv", index=False,
                                                                  float_format="%.6g")
    print(f"live: {len(L)} stocks rated at {dstr(last)}, {int((L['rating'] == 'Strong Buy').sum())} Strong Buy, "
          f"{int(L['ap_eligible'].sum())} AP-eligible")


NOTES_ZH = """
**一句话:** 按 SA 公开描述复制的五因子 Quant 评级,2012 年至今在任何市值组里扣成本后都没有跑赢 SPY;相对同市值组等权有 0 到 +4%/年的超额,但 FF5+动量 alpha 都不显著(主策略 |t| < 1.2)。评级真正有用的是 **空头一侧**:Strong Sell 组每年比同组等权低 10-15%(alpha t -1.8 到 -3.5)。小盘、微盘并没有「更有效」:微盘账面超额最大(+3.4% 到 +4.1%/年),但扣冲击成本后在 100 万美元规模就基本消失,1000 万美元规模变成大幅亏损。2022-07 之后(Alpha Picks 时代)所有组合都很好,这和真实 Alpha Picks 的好成绩一样,更像是这几年动量/成长风格的顺风,而不是这个评级体系长期有效。

1. **复制的忠实度:中等。** 87 次可以对照的真实推荐(另 22 次是注册地在美国以外的公司或数据缺失),本复制在推荐前一个月末给 Strong Buy 的占 40%,Buy 或以上 80%,评分分位数中位数 0.94(AP 股票池里 Strong Buy 的基础比例只有 6.6%,所以是 6 倍富集);没有一次被评为 Sell。但具体选股重合很少:本复制的 AP 仿制在同期选了 106 次,和真实推荐同一只股票且相差不到 3 个月的只有 9 次。月度收益相关性 0.7-0.8,但同组等权基准也有 0.76;减去 SPY 后的超额相关性只有 0.3-0.5,和等权/市值加权基准差不多。结论:方向一致(都偏好高动量、高成长、盈利上修的股票),但无法复制 SA 的具体选股——SA 有前瞻 EPS/收入预期、真实的分析师预期修正历史、未公开的权重和规模/风险调整,我们都没有。
2. **主表(2012 至今,扣成本):** 微盘 Strong Buy 9.1%(同组等权 5.7%,SPY 14.2%,IWM 10.1%),前 20 名 9.7%,AP 仿制 9.8%;小盘 8.4% / 9.4% / 10.1%(同组 9.6%);中盘 9.7% / 10.7% / 11.2%(同组 9.7%);大盘 12.9% / 13.0% / 15.8%(同组等权 11.4%,市值加权 14.1%)。唯一跑赢 SPY 的是大盘 AP 仿制(+1.6%/年,alpha +2.4%,t 1.18)。最好的 t 值是微盘「AP 仿制不限期」(+7.3% vs 同组,alpha +3.2%,t 2.26),但在约 190 个变体里,这个 t 值完全可能是运气(Bonferroni 需要约 3.6)。
3. **小盘、微盘是否更好:没有可靠证据。** 毛收益上微盘信号最强:Strong Buy 毛年化 20.2%、前 20 名 19.9%(同组等权毛 10.1%,SPY 14.2%),但每年换手约 5 次、单边 1% 成本,吃掉约 10 个百分点,净值只剩 9.1% / 9.7%。微盘相对同组的超额(+3% 到 +4%)确实高于中盘(0 到 +1.5%),但 (a) 微盘整体严重落后 SPY(等权 5.7% vs 14.2%),选股超额补不回来;(b) alpha t 只有 0.2-0.6;(c) 加上平方根冲击成本:100 万美元规模时 Strong Buy 组合年化 -0.3%、前 20 名 2.0%、AP 仿制 7.3%;1000 万美元时分别 -18%、-13%、2%;中位交易不超过日均成交额 5% 对应的规模只有 220 万、590 万、990 万美元;(d) 去掉贡献最大的 5 只后,微盘超额降到 0 到 +1.2%。小盘(3 亿到 20 亿)在 2012-2018 年明显跑输同组(-4.5% 到 -6.3%/年),只在 2019 年后变好。
4. **消融:** 没有哪一个分项单独稳定有效。微盘里去掉动量或估值分会把超额从 +3.4% 降到约 -2% / 0%,说明微盘的那点超额来自「便宜 + 动量」;大盘里单用动量分最好(Strong Buy +5.6% vs 同组)。我们的「EPS 修正」代理(SUE、超预期次数、财报日反应、FMP 评级上调/下调、买入评级占比变化)单独用时在所有组里都是负超额(t -1.6 到 -3.8),去掉它反而让中大盘的结果变好——这说明点时的修正代理不是 SA 真实修正因子的好替代(真实修正历史拿不到,这是最大的偏差)。在 2022-07 之后,单用动量的 AP 仿制就能做到 +17%(AP 池)/ +20%(大盘)/年 vs 同组:这几年的成绩主要是动量。
5. **集中度:** 和真实 Alpha Picks 一样,超额高度依赖少数股票(大盘:MU、WDC、NVDA、SMCI、VST;小盘:ACMR、DAVE、PSIX、UVE)。去掉前 5 名后,几乎所有组合相对 SPY 都是负的。
6. **2022-07 之后(AP 时代):** AP 股票池的前 20 名和 AP 仿制年化 27.6% / 27.4%(扣成本),真实 Alpha Picks 同期 31.8%(未扣成本),SPY 17.7%;alpha +14.6%(t 2.26)和 +17.7%(t 3.24)。但同样的规则在 2012-2018 年相对同组每年 -3.6% 和 -6.5%。所以真实 Alpha Picks 的好成绩和我们复制的好成绩发生在同一个对动量/成长特别有利的窗口;拉长到 2012 年以来,这类五因子评级的多头一侧没有显著超额。

**结论(诚实版):** SA 的 Quant 评级在方向上可以复制(真实推荐大多落在我们的 Strong Buy/Buy 里),但复制版的多头组合长期没有扣成本后的稳定超额,小盘和微盘也不例外;微盘账面超额被成本和容量吃掉,而且依赖少数几只股票。评级最可靠的用途是排除 Strong Sell(各组每年 -10% 到 -15% 的相对收益)。如果要用,建议用在中大盘、作为「不要买什么」的过滤器,而不是押注微盘的 Strong Buy。

主要偏差(详见脚本文档字符串):没有前瞻 FY1/FY2 估值和成长指标、没有真实的预期修正历史(用代理)、因子权重未公开(用等权)、行业标签用当前值、只覆盖美国注册公司(约 3,300 只 >= 5000 万美元,SA 约 5,600 只含 ADR 和外国公司)、2009 年前退市公司缺失(2005-2011 只作参考)。实时排名在 `live_ranking.csv`(含 Earnings.Trend 的 30 天上调/下调次数、30/90 天 EPS 预期变化,以及用它替换修正分后的 `score_live`),各市值组前 30 名在 `live_top30_by_bucket.csv`;`check_fund` = 资产管理行业,可能是漏网的封闭式基金(如 ECF),使用前请人工确认。
"""


def pc(x, nd=1, sign=False):
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def f2(x, nd=2):
    return "-" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


UNIV_ZH = {"micro": "微盘 $50m-$300m", "small": "小盘 $300m-$2bn", "mid": "中盘 $2bn-$10bn", "large": "大盘 >$10bn",
           "ap": "AP 股票池 (>= $500m, >= $10)", "all": "全部 >= $50m"}
STRAT_ZH = {"SB": "Strong Buy 等权", "top20": "前 20 名", "AP": "AP 仿制 (12 个月)", "APb": "AP 仿制 (不限期)",
            "SS": "Strong Sell", "EW": "同组等权", "CW": "同组市值加权"}


def write_summary(RES, YR, LOO, ABL, val, cl, liq, cov, n_variants):
    V, C, base = val
    L = []
    L.append("# 复制 Seeking Alpha Quant 评级,并用到全部美股(微盘到大盘)")
    L.append("")
    L.append("脚本:`scripts/sa_quant_replica.py`(方法、与 SA 的偏差、预先固定的设计都写在文档字符串里)。"
             "数据:EODHD 日线价格(含退市股)与财报(按 filing_date 点时),FMP 分析师评级变动与季度盈利预期,"
             "Fama-French 日度因子。月末评级,次一交易日收盘成交;收益均为含股息总收益。")
    L.append("")
    L.append("## 结论")
    L.append("")
    L.append(NOTES_ZH.strip())
    L.append("")
    L.append("## 1. 主表:2012 年至今(干净样本),扣成本后")
    L.append("")
    L.append("成本(单边):大盘 0.15%、中盘 0.25%、小盘 0.5%、微盘 1.0%。超额 = 年化收益之差。"
             "FF5+UMD alpha 为月度回归、Newey-West 3 阶 t 值。")
    L.append("")
    x = RES[(RES["period"] == "MAIN 2012-latest") & (RES["variant"] == "base")]
    rows = []
    for u in UNIVS:
        for k in ["SB", "top20", "AP", "APb", "SS", "EW", "CW"]:
            r = x[(x["universe"] == u) & (x["strategy"] == k)]
            if not len(r):
                continue
            r = r.iloc[0]
            rows.append({"股票池": UNIV_ZH[u], "策略": STRAT_ZH[k], "持股数": f2(r["avg_names"], 0),
                         "年化(毛)": pc(r["cagr_gross"]), "年化(净)": pc(r["cagr_net"]),
                         "超额 vs SPY": pc(r["exc_spy"], sign=True), "超额 vs 同组等权": pc(r["exc_bucket"], sign=True),
                         "FF5+UMD alpha": pc(r.get("ff_alpha_yr"), sign=True), "t": f2(r.get("ff_alpha_t")),
                         "UMD": f2(r.get("b_mom")), "贝塔": f2(r["beta"]), "波动": pc(r["vol"], 0),
                         "最大回撤": pc(r["mdd"], 0), "换手/年": f2(r.get("turnover_yr"), 1),
                         "胜率 vs SPY": pc(r["hit_vs_spy"], 0)})
    L.append(md(pd.DataFrame(rows)))
    sp = x[x["universe"] == "micro"]["spy_cagr"]
    L.append("")
    L.append(f"同期 SPY 年化 {pc(sp.iloc[0]) if len(sp) else '-'};IWM(罗素 2000)年化 "
             f"{pc(x[x['universe'] == 'small']['iwm_cagr'].iloc[0]) if len(x[x['universe'] == 'small']) else '-'}。")
    L.append("")
    L.append("## 2. 分时期(扣成本后超额 vs 同组等权 / FF5+UMD alpha)")
    L.append("")
    rows = []
    for u in UNIVS:
        for k in ["SB", "top20", "AP"]:
            row = {"股票池": UNIV_ZH[u], "策略": STRAT_ZH[k]}
            for pn, _, _ in PERIODS:
                r = RES[(RES["universe"] == u) & (RES["strategy"] == k) & (RES["variant"] == "base") & (RES["period"] == pn)]
                row[pn] = (f"{pc(r.iloc[0]['exc_bucket'], sign=True)} / {pc(r.iloc[0].get('ff_alpha_yr'), sign=True)}"
                           if len(r) else "-")
            rows.append(row)
    L.append(md(pd.DataFrame(rows)))
    L.append("")
    L.append("2005-2011 有幸存者偏差(EODHD 约 2009 年前退市的公司缺失),只作参考。")
    L.append("")
    L.append("## 3. 微盘:冲击成本与退市敏感性(2012 至今)")
    L.append("")
    x = RES[(RES["period"] == "MAIN 2012-latest") & (RES["universe"] == "micro") & RES["strategy"].isin(["SB", "top20", "AP"])]
    rows = [{"策略": STRAT_ZH[r["strategy"]], "情形": r["variant"], "年化(净)": pc(r["cagr_net"]),
             "超额 vs SPY": pc(r["exc_spy"], sign=True), "超额 vs 同组": pc(r["exc_bucket"], sign=True),
             "alpha": pc(r.get("ff_alpha_yr"), sign=True),
             "中位交易 = 5% ADV 时的规模": f"${r.get('aum_at_5pct_adv_median_trade', np.nan) / 1e6:.1f}m"}
            for _, r in x.sort_values(["strategy", "variant"]).iterrows()]
    L.append(md(pd.DataFrame(rows)))
    L.append("")
    L.append("冲击成本:每笔交易另加 日波动 x sqrt(交易额 / 日均成交额)。退市敏感性:停止交易时价格低于 12 个月高点一半的,"
             "最后价格再打 7 折。")
    L.append("")
    L.append("## 4. 去掉贡献最大的 5 只股票(2012 至今)")
    L.append("")
    rows = [{"股票池": UNIV_ZH[r["universe"]], "策略": STRAT_ZH[r["strategy"]], "前 5": r["top5"],
             "占超额": (">300%" if r["top5_share_of_excess"] > 3 else pc(r["top5_share_of_excess"], 0)), "超额 vs SPY": pc(r["exc_spy"], sign=True),
             "去掉后超额 vs SPY": pc(r["exc_spy_ex_top5"], sign=True), "去掉后 vs 同组": pc(r["exc_bucket_ex_top5"], sign=True),
             "去掉后 alpha": pc(r["ff_alpha_ex_top5"], sign=True), "t": f2(r["ff_alpha_t_ex_top5"])}
            for _, r in LOO.iterrows()]
    L.append(md(pd.DataFrame(rows)))
    L.append("")
    L.append("## 5. 消融:哪个分项在起作用(2012 至今,扣成本后超额 vs 同组等权)")
    L.append("")
    a_ = ABL[ABL["period"] == "MAIN 2012-latest"].copy()
    a_["cell"] = [f"{pc(e, sign=True)} ({f2(t, 1)})" for e, t in zip(a_["exc_bucket"], a_["ff_alpha_t"])]
    for k in ["SB", "top20", "AP"]:
        piv = a_[a_["strategy"] == k].pivot(index="variant", columns="universe", values="cell")
        piv = piv[[u for u in ["micro", "small", "mid", "large", "ap"] if u in piv.columns]]
        piv = piv.reindex([v for v in a_["variant"].unique() if v in piv.index]).reset_index()
        L.append(f"**{STRAT_ZH[k]}**(格内:超额 vs 同组等权,括号内为 FF5+UMD alpha 的 t 值)")
        L.append("")
        L.append(md(piv))
        L.append("")
    L.append("## 6. 与真实 Alpha Picks 对照(2022-07 起)")
    L.append("")
    rated = V[V["rated"] == True]  # noqa: E712
    L.append(f"真实推荐 {len(V)} 次;其中 {len(rated)} 次在本复制的评级池内(其余为注册地在美国以外的公司"
             f"(如 CLS、FN、CRDO、B)或数据缺失)。在推荐日之前最后一个月末,本复制的评级分布:")
    L.append("")
    vc = rated["rating"].value_counts()
    L.append(md(pd.DataFrame([{"评级": r_, "次数": int(vc.get(r_, 0)), "占比": pc(vc.get(r_, 0) / max(len(rated), 1), 0)}
                              for r_ in RATINGS[::-1]])))
    L.append("")
    L.append(f"评分分位数中位数 {f2(rated['score_pct'].median())}。对照基准:2022-06 起所有被评级的股票里 Strong Buy 占 "
             f"{pc(base['sb_share_all_rated'], 0)}、Buy 或以上占 {pc(base['buy_or_better_all_rated'], 0)};在 AP 股票池里分别为 "
             f"{pc(base['sb_share_ap_universe'], 0)} 和 {pc(base['buy_or_better_ap_universe'], 0)}。"
             f"本复制的 AP 仿制策略(AP 股票池,每月 2 只)在 2022-07 后共选 {base['imitation_picks_2022_07_on']} 次,"
             f"与真实推荐同一只股票且时间相差不超过 3 个月的有 {base['real_picks_also_picked_by_imitation_within_3m']} 次"
             f"(真实推荐共 {base['real_picks']} 次)。")
    L.append("")
    L.append("月度收益相关性(真实 AP 为按 SA 买卖日期重建的日历时间等权组合,未扣成本):")
    L.append("")
    rows = [{"股票池": UNIV_ZH[r["universe"]], "策略": STRAT_ZH[r["strategy"]], "月数": r["months"],
             "与真实 AP 的相关系数": f2(r["corr_with_real_AP"]), "超额(减 SPY)的相关系数": f2(r["corr_excess_vs_spy"]), "复制年化(净)": pc(r["replica_cagr_net"]),
             "真实 AP 年化": pc(r["real_AP_cagr_gross"]), "SPY": pc(r["spy_cagr"])}
            for _, r in C.iterrows() if r["universe"] in ("ap", "large", "mid")]
    L.append(md(pd.DataFrame(rows)))
    L.append("")
    L.append("## 7. 分年(扣成本后,AP 股票池与微盘、小盘)")
    L.append("")
    y = YR[YR["universe"].isin(["ap", "small", "micro"]) & YR["strategy"].isin(["SB", "top20", "AP", "EW"])].copy()
    y["col"] = y["universe"] + " " + y["strategy"]
    piv = y.pivot(index="year", columns="col", values="net")
    spy_y = y.groupby("year")["spy"].first()
    piv = piv.apply(lambda c: [pc(v, 0) for v in c])
    piv["SPY"] = [pc(v, 0) for v in spy_y.loc[piv.index]]
    L.append(md(piv.reset_index()))
    L.append("")
    L.append("## 8. 数据清洗、流动性过滤与覆盖率")
    L.append("")
    L.append(md(pd.DataFrame(cl).fillna("")))
    L.append("")
    L.append(md(pd.DataFrame(liq).round(3).fillna("")))
    L.append("")
    cv = pd.DataFrame(cov)[["bucket", "stock_months", "has_r_sue", "has_r_ear", "has_r_revsurp", "has_r_net90",
                            "median_brokers_if_covered", "revisions_grade_available"]]
    L.append("修正(Revisions)代理指标的覆盖率(2012 至今,流动性过滤后的股票-月):")
    L.append("")
    L.append(md(cv.round(3)))
    L.append("")
    L.append("## 9. 多重检验")
    L.append("")
    n_main = 6 * 5
    n_abl = n_variants * 5 * 3
    L.append(f"主表 {n_main} 个策略变体(6 个股票池 x SB / 前 20 / AP 12 个月 / AP 不限期 / Strong Sell),消融 "
             f"{n_abl} 个(其中 15 个与主表重复),另有微盘敏感性 12 个:共约 {n_main + n_abl - 15 + 12} 个。"
             "如果每个都没有真实 alpha,按 5% 显著性大约会有 10 个看起来 |t| > 2;Bonferroni 校正后需要 |t| > 3.6 左右。"
             "所以单个 t 在 2-3 之间的 alpha 不应当作证据。")
    L.append("")
    (OUT / "summary_zh.md").write_text("\n".join(L) + "\n")


def stage_summary(a):
    """Rewrite summary_zh.md from the CSVs of the last backtest run (after editing NOTES_ZH)."""
    rd = lambda n: pd.read_csv(OUT / n)  # noqa: E731
    base = rd("validation_base_rates.csv").iloc[0].to_dict()
    n_var = 1 + 2 * len(GN)
    write_summary(rd("results.csv"), rd("by_year.csv"), rd("leave_top5_out.csv"), rd("ablation.csv"),
                  (rd("validation_alpha_picks.csv"), rd("validation_returns.csv"), base),
                  rd("cleaning.csv").to_dict("records"), rd("liquidity.csv").to_dict("records"),
                  rd("coverage.csv").to_dict("records"), n_var)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["meta", "fmp", "panel", "backtest", "live", "summary"])
    ap.add_argument("--scratch", type=Path, default=SCR)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--fmp-rate", type=int, default=270)
    a = ap.parse_args()
    globals()["stage_" + a.stage](a)


if __name__ == "__main__":
    main()

"""Year-by-year post-mortem of the Buffett screen: what we picked, what went wrong, what we missed.

Question (user): "Look at the stocks we picked each year and see what was actually wrong with
them. Has Buffett's alpha stopped working, or are we doing something wrong?"

Inputs (all local, no API calls)
  --panel      point-in-time panel of scripts/buffett_screen_backtest.py (one row per US stock and
               30 April 1999-2026: scores, criteria, market cap, filters)
  --fund-dir   EODHD fundamentals parts (Storage eodhd/fundamentals/exchange=US/*.parquet)
  --eod-dir    EODHD daily prices (Storage eodhd/eod/exchange=US/*.parquet)
  --spy        SPY daily prices (JSON list of {date, adjusted_close})
  --shiller    Shiller ie_data.xls (S&P 500 price and trailing earnings: market EPS growth, P/E)
  --issues     us/fundamentals/data_issues.parquet (vendor errors found by the cleaner)
  data/buffett_pit/first_buys.csv  Berkshire's first 13F buys with point-in-time scores

What "our picks" are
  The shortlist rule of the backtest (floor universe: market cap >= $100m in 2025 dollars;
  quality >= 7, 1-year volatility <= 40%, median daily dollar volume $0.1-10m in 2025 dollars,
  one share class, no banks). In years where it holds fewer than 15 names (2009: 1, 2020: 11,
  the volatility filter empties it after crashes) the picks are the top 30 by total score among
  quality >= 7 instead (marked `fallback_top30`).

Returns
  Entry at the first close after 30 April of year Y, exit at the last close on or before 30 April
  Y+h with h = 5 for entries up to 2021 and h = 2026 - Y after that (2022: 4, 2023: 3, 2024: 2,
  2025: 1). EODHD dividend-adjusted closes vs SPY total return; a stock that stops trading is
  valued at its last close, proceeds into SPY (as in the backtest; optimistic for bankruptcies).
  Annualised excess = stock CAGR - SPY CAGR. Entries before 2012 are survivor-biased (the dump
  holds delisted firms only from about 2009 on): shown for contrast only.

Part 1: return decomposition and loser causes
  TR (annualised) = dividend yield + per-share earnings growth + change in P/E + residual.
  Price return P1/P0 = (M1/M0) / share factor, with M the point-in-time market caps of the panel
  at Y and Y+h and the share factor implied by them; earnings E = net income of the latest fiscal
  year filed before the date (operating income, i.e. P/EBIT, when net income is <= 0 at either
  end); per-share growth = (E1/E0) / share factor; P/E change = (M1/E1) / (M0/E0); dividend yield
  = TR / price return (split-adjusted closes). Residual = TR - the three parts (compounding
  cross-terms). Delisted names: earnings growth to the last fiscal year filed, no P/E change.
  A loser is a pick with annualised excess < -3%. Its main cause, first rule that applies:
    (e) data error in our inputs: a vendor value the cleaner found wrong vs SEC (> 20%) in the
        statements used at entry (net income, operating income, revenue, operating cash flow,
        capex, debt, cash, equity), or entry net income > 2x its 3-year median and > operating
        income (a one-off gain), or statement share count growth off by > 1.5x from the growth
        implied by the market caps (share-count error)
    (b) cyclical peak: cyclical branch / industry / energy & materials sector, and earnings fell
        (or the firm failed)
    (a) secular decline: revenue shrank > 1%/yr over the hold and grew < 3%/yr in the 5 years
        before entry
    (c) value trap: earnings per share fell > 2%/yr (or the firm failed) and value score >= 0.5
    (d) no earnings problem: per-share earnings grew (> -2%/yr): the multiple did the damage
    (f) small or illiquid: entry market cap < $1bn (2025 dollars) or daily volume < $1m
    (g) other: earnings fell though the stock was neither cheap, cyclical nor small
  The rules are mechanical; names checked by hand / web search are listed in the report.

Part 2: what we missed
  Per year the 30 best US performers over the same horizon among stocks with a market cap >=
  $5bn (nominal) at entry, plus the mega-cap compounders MSFT AAPL GOOGL AMZN META NVDA COST V MA
  UNH HD AVGO LLY. Gates that kept each off the list (all of them, in order): history < 10 years,
  excluded / non-USD / non-US, bank, quality < 7 (with the criteria below 0.5), volatility > 40%,
  daily volume > $10m (the attention filter), more than one share class. The value score does not
  gate the shortlist; it is shown with its parts (owner-earnings yield on EV, past per-share
  growth, whether the +5% growth cap binds) because it ranks the list and is what a "cheap"
  screen would use.
  Share of the large-cap market's return our value formula can't reach: each April the 500
  largest US stocks in the panel, cap-weighted one-year return contributions 2012-2025 by bucket:
  not scorable (< 10 years of statements etc.), value score 0, 0-0.5, >= 0.5.

Variants (fixed before looking at their results; at most three; general branch, quality >= 7,
floor universe, no attention filter so they are comparable; top 50 by the variant's value, EW
and VW, 1-year and hold-horizon excess, 2012+ and 1999-2011 separately):
  V0  our value formula (5-year average owner earnings / EV + half the past per-share growth,
      capped at +-5%), as the baseline for the same pool
  V1  more growth credit: full past per-share owner-earnings growth, capped at -5%/+10%
  V2  current earnings power: latest-year owner earnings instead of the 5-year average (growing
      firms' average lags), growth term as in V0
  Q   quality-only, no value: every quality >= 7 stock in the pool, EW and VW
  These use the past only (point in time); the risk of fitting is in choosing them after seeing
  the 2012+ era, so all are reported for 1999-2011 as well and none is adopted on this evidence.

Part 3: Berkshire's own new US positions 2011-2025 (data/buffett_pit/first_buys.csv): the
  screen's point-in-time scores at the 13F quarter, our gates at the following 30 April, returns
  from the quarter end, same decomposition and cause rules.

Part 4: attribution of the shortlist's shortfall vs SPY (hold horizon, 2012-2021 entries; and
  1-year, 2012-2025), each step the difference between successive benchmarks built from the
  floor universe for every pick:
    universe cap-weighted - SPY            coverage (our universe vs the index)
    universe equal-weighted - cap-weighted equal weighting
    size-matched (same size quintile) - EW  size tilt
    size x sector matched - size matched   sector tilt
    size x sector x value-tercile matched - size x sector    value era (cheap vs dear)
    picks - fully matched                  stock selection = our scoring + luck
  with the selection term split into the data-error losers' contribution and the rest, and its
  noise band (pick-level dispersion / sqrt(n), and the t across years).

Usage
  python scripts/picks_postmortem.py --panel S/screen_bt/panel.parquet --fund-dir S/fundus \
      --eod-dir S/eodus --spy S/letter/eod/SPY.json --shiller S/longhist/shiller/ie_data.xls \
      --issues S/pm/data_issues.parquet --work S/pm
Writes data/picks_postmortem/*.csv and report_zh.md (Chinese; the hand-written reading is kept
in REPORT_NOTES below and the tables are generated).
"""
import argparse
import datetime as dt
import glob
import json
import math
import statistics as st
import sys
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
import buffett_screen_backtest as bt  # noqa: E402

warnings.filterwarnings("ignore")
OUT = ROOT / "data" / "picks_postmortem"
DATA_END_YEAR = 2026
MEGA = ["MSFT", "AAPL", "GOOGL", "AMZN", "META", "NVDA", "COST", "V", "MA", "UNH", "HD", "AVGO", "LLY"]
CYC_SECTORS = {"Energy", "Basic Materials"}
LOSER = -0.03
SECTOR_MAP = {"Information Technology": "Technology", "Financial": "Financial Services",
              "Financials": "Financial Services", "Health Care": "Healthcare", "Materials": "Basic Materials",
              "Consumer Discretionary": "Consumer Cyclical", "Consumer Staples": "Consumer Defensive",
              "Consumer Non-Cyclicals": "Consumer Defensive", "Industrial Goods": "Industrials",
              "Equity Real Estate Investment Trusts (REITs)": "Real Estate", "Banks": "Financial Services",
              "Insurance": "Financial Services", "Consumer Finance": "Financial Services",
              "Metals & Mining": "Basic Materials", "Machinery": "Industrials"}
ISSUE_FIELDS = {"net_income", "operating_income", "revenue", "operating_cf", "capex", "total_debt", "cash_st"}
CAUSES = {"a": "secular decline", "b": "cyclical peak", "c": "value trap", "d": "multiple only",
          "e": "data error", "f": "small / illiquid", "g_slow": "other: slow growth (earnings grew, slower than S&P)",
          "g": "other: earnings fell, not cheap / cyclical / small"}
CAUSES_ZH = {"a": "(a) 长期衰退/被颠覆", "b": "(b) 周期顶部", "c": "(c) 价值陷阱(便宜,之后盈利下滑)",
             "d": "(d) 盈利没问题,估值没跟上市场", "e": "(e) 数据错误", "f": "(f) 小盘/流动性差,个股因素",
             "g_slow": "(g1) 其他:盈利在增长,但慢于标普500", "g": "(g2) 其他:盈利下滑(不便宜、非周期、非小盘)"}

PRICES = {}
SPY = None
NEED = {}          # symbol -> list of (year, market cap, ten-year yield) to rescore


def hold_h(y):
    return 5 if y <= DATA_END_YEAR - 5 else DATA_END_YEAR - y


def real_usd(x, y):
    """Nominal dollars of year y in 2025 dollars (2.5%/yr, as the backtest's floor)."""
    return x * (1 + bt.DEFLATE) ** (2025 - y)


# ---------------------------------------------------------------- prices and returns
def load_prices(eod_dir, symbols):
    t = ds.dataset(sorted(glob.glob(str(Path(eod_dir) / "*.parquet")))).to_table(
        columns=["symbol", "date", "close", "adjusted_close"], filter=ds.field("symbol").isin(list(symbols)))
    df = t.to_pandas()
    df["d"] = df["date"].values.astype("datetime64[D]").astype(np.int64)
    df = df.sort_values(["symbol", "d"]).drop_duplicates(["symbol", "d"], keep="last")
    df = df[(df["close"] > 0) & (df["adjusted_close"] > 0)]
    out = {}
    for sym, g in df.groupby("symbol", sort=False):
        d, c, a = g["d"].values, g["close"].values.astype(float), g["adjusted_close"].values.astype(float)
        sp = [(i, r, "restated") for i, r in bt.detect_splits(c, a)]
        out[sym] = (d, bt.split_basis_close(c, sp), a, c)
    return out


def spy_at(t):
    i = bt.last_le(SPY[0], t)
    return SPY[1][i]


def fwd_return(sym, T, h):
    """Entry first close after date T, exit last close <= T + h years (h may be fractional when
    the data end first). Returns dict or None."""
    P = PRICES.get(sym)
    if P is None:
        return None
    d, sc, adj, raw = P
    t = bt.day(T)
    i = bt.last_le(d, t)
    if i < 0 or i + 1 >= len(d) or t - d[i] > 10 or d[i + 1] - t > 10:
        return None
    e = i + 1
    tgt = bt.day(dt.date(T.year + h, T.month, T.day)) if T.month != 2 or T.day != 29 else bt.day(T) + 365 * h
    tgt = min(tgt, int(SPY[0][-1]))
    years = (tgt - d[e]) / 365.25
    if years < 0.5:
        return None
    k = bt.last_le(d, tgt)
    delisted = d[-1] < tgt - 10
    tr = adj[k] / adj[e]
    pr = sc[k] / sc[e]
    lr = np.diff(np.log(adj[e:k + 1])) if k > e else np.array([0.0])
    out = {"entry_date": str(np.datetime64(int(d[e]), "D")), "years": years, "delisted": bool(delisted),
           "price_break": bool(len(lr) and (lr.min() < math.log(0.3) or lr.max() > math.log(3))),
           "entry_close": float(raw[e]),
           "split_in_window": bool(abs((raw[k] / sc[k]) / (raw[e] / sc[e]) - 1) > 0.01)}
    if delisted:
        out.update(delist_date=str(np.datetime64(int(d[k]), "D")), last_close=float(raw[k]),
                   ret_to_delist=float(tr - 1), tr_to_delist_years=(d[k] - d[e]) / 365.25)
        tr *= spy_at(tgt) / spy_at(d[k])
        pr = np.nan
    rs = spy_at(tgt) / spy_at(d[e])
    out.update(tsr=tr ** (1 / years) - 1, spy=rs ** (1 / years) - 1, pr_total=pr, tr_total=tr)
    out["exc"] = out["tsr"] - out["spy"]
    return out


# ---------------------------------------------------------------- fundamentals (one pass, cached)
FUND_COLS = ["symbol", "fiscal_end", "avail", "rev", "op", "ni", "pretax", "fcf", "sbc", "owner", "shares", "debt",
             "cash", "equity", "assets", "div_paid"]
DETAIL_KEYS = ["owner_yield", "owner_ps_cagr", "expected_return", "ev", "median_op_margin", "normal_owner_yield",
               "margin_vs_cycle_avg", "C6_normal_valuation", "C7_cycle_position", "share_change_5y", "acq_to_fcf_5y",
               "net_debt_to_op", "cash_conversion", "median_rotic", "min_op_to_median", "median_gm", "gm_rel_range",
               "median_asset_turnover", "avg_op_margin", "loss_years", "earnings_yield_3y", "p_tbv"]


def fund_part(path):
    z = bf.z
    t = pq.read_table(path, columns=["symbol", "fetched_at", "json"])
    rows, det = [], []
    for sym, fa, js in zip(t.column("symbol").to_pylist(), t.column("fetched_at").to_pylist(),
                           t.column("json").to_pylist()):
        if sym not in NEED or NEED[sym]["part"] != path:
            continue
        try:
            fund = json.loads(js)
        except (TypeError, ValueError):
            continue
        g = fund.get("General") or {}
        fin = fund.get("Financials") or {}
        inc = (fin.get("Income_Statement") or {}).get("yearly") or {}
        bal = (fin.get("Balance_Sheet") or {}).get("yearly") or {}
        cfs = (fin.get("Cash_Flow") or {}).get("yearly") or {}
        for k, i in inc.items():
            b, c = bal.get(k) or {}, cfs.get(k) or {}
            fcf = bf.num(c.get("freeCashFlow"))
            if fcf is None:
                fcf = z(c.get("totalCashFromOperatingActivities")) - abs(z(c.get("capitalExpenditures")))
            sbc = max(z(c.get("stockBasedCompensation")), 0.0)
            debt = bf.num(b.get("shortLongTermDebtTotal"))
            rows.append({"symbol": sym, "fiscal_end": k, "avail": str(bt.available(i, k, 90)),
                         "rev": bf.num(i.get("totalRevenue")), "op": bf.num(i.get("operatingIncome")),
                         "ni": bf.num(i.get("netIncome")), "pretax": bf.num(i.get("incomeBeforeTax")),
                         "fcf": fcf, "sbc": sbc, "owner": fcf - sbc,
                         "shares": bf.num(b.get("commonStockSharesOutstanding")),
                         "debt": debt if debt is not None else z(b.get("shortTermDebt")) + z(b.get("longTermDebt")),
                         "cash": bf.first(b.get("cashAndShortTermInvestments"), b.get("cash")),
                         "equity": bf.num(b.get("totalStockholderEquity")), "assets": bf.num(b.get("totalAssets")),
                         "div_paid": abs(z(c.get("dividendsPaid")))})
        for y, mcap, ty in NEED[sym]["years"]:
            T = dt.date(y, 4, 30)
            try:
                res = bf.score({"General": g, "yearly": bt.pit_view(fin, T), "MarketCapitalization": mcap or 0.0},
                               ty, None, min_years=10)
            except Exception:  # noqa: BLE001  (vendor junk: keep going)
                continue
            r = {"symbol": sym, "year": y, "r_status": res.get("status"), "r_quality": res.get("quality_score"),
                 "r_value": res.get("value_score")}
            for kk in DETAIL_KEYS:
                v = res.get(kk)
                r[kk] = float(v) if isinstance(v, (int, float)) and v is not None and math.isfinite(v) else None
            det.append(r)
    return rows, det


def build_fund(a, panel, symbols_all, rescore_rows):
    work = Path(a.work)
    f1, f2 = work / "fund_yearly.parquet", work / "rescore.parquet"
    if f1.exists() and f2.exists() and not a.refresh:
        return pd.read_parquet(f1), pd.read_parquet(f2)
    files = sorted(glob.glob(str(Path(a.fund_dir) / "*.parquet")))
    keep, when = {}, {}
    for f in files:
        t = pq.read_table(f, columns=["symbol", "fetched_at"])
        for s, w in zip(t.column("symbol").to_pylist(), t.column("fetched_at").to_pylist()):
            if s in symbols_all and (s not in when or (w or "") > when[s]):
                keep[s], when[s] = f, w or ""
    for s, f in keep.items():
        NEED[s] = {"part": f, "years": []}
    for r in rescore_rows.itertuples():
        if r.symbol in NEED:
            NEED[r.symbol]["years"].append((int(r.year), float(r.market_cap), float(r.ten_year_yield)))
    rows, det = [], []
    with Pool(a.workers) as pool:
        for r, d in pool.imap_unordered(fund_part, sorted(set(keep.values()))):
            rows += r
            det += d
    fy = pd.DataFrame(rows, columns=FUND_COLS)
    rs = pd.DataFrame(det)
    fy.to_parquet(f1, index=False)
    rs.to_parquet(f2, index=False)
    print(f"fundamentals: {fy.symbol.nunique()} symbols, {len(fy)} fiscal years; rescored {len(rs)} rows", flush=True)
    return fy, rs


# ---------------------------------------------------------------- helpers
def ann(x, years):
    if x is None or not np.isfinite(x) or x <= 0 or years <= 0:
        return np.nan
    return x ** (1 / years) - 1


def tstat(x):
    x = pd.Series(x).dropna()
    return x.mean() / x.std() * math.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else np.nan


class Fund:
    """Fiscal-year statements per symbol, looked up point in time."""

    def __init__(self, fy):
        fy = fy.dropna(subset=["fiscal_end"]).sort_values(["symbol", "fiscal_end"])
        self.by = {s: g.reset_index(drop=True) for s, g in fy.groupby("symbol")}

    def at(self, sym, T):
        g = self.by.get(sym)
        if g is None:
            return None, None
        ok = g[g["avail"] < str(T)]
        if ok.empty:
            return None, None
        return ok.iloc[-1], ok

    def near(self, hist, fe, years_back):
        target = pd.Timestamp(fe) - pd.DateOffset(years=years_back)
        d = (pd.to_datetime(hist["fiscal_end"]) - target).abs()
        if d.min() > pd.Timedelta(days=100):
            return None
        return hist.loc[d.idxmin()]


FLATTER_UP = {"net_income", "operating_income", "revenue", "operating_cf", "cash_st"}
FLATTER_DOWN = {"total_debt", "capex"}
FUND_RE = r"\bfund\b|municipal|convertible growth|& IF$"


def issue_flags(issues, cik, fe0):
    """Vendor values the cleaner found wrong vs SEC (> 25%, in the direction that flatters the
    score) in the 3 fiscal years used last."""
    if cik is None or issues is None:
        return ""
    x = issues.get(cik)
    if x is None:
        return ""
    lo = str(pd.Timestamp(fe0) - pd.DateOffset(years=3))[:10]
    x = x[(x["fiscal_end"] <= fe0) & (x["fiscal_end"] > lo)]
    out = []
    for r in x.itertuples():
        if r.sec_value and np.isfinite(r.sec_value) and r.sec_value != 0 and np.isfinite(r.eodhd_value):
            rel = (r.eodhd_value - r.sec_value) / abs(r.sec_value)
            # only errors that flatter the score: profits, cash flow, revenue or cash overstated,
            # debt or capex understated
            if (r.field in FLATTER_UP and rel > 0.25) or (r.field in FLATTER_DOWN and rel < -0.25):
                out.append(f"{r.field}@{r.fiscal_end[:4]}:{rel:+.0%}")
    return ";".join(sorted(set(out)))


def decompose(F, sym, y, h, ret, m0, m1, issues=None, cik=None):
    """Return decomposition and fundamentals over the hold (see the module docstring)."""
    T0 = dt.date(y, 4, 30)
    T1 = dt.date(y + h, 4, 30)
    f0, hist0 = F.at(sym, T0)
    out = {}
    if f0 is None:
        return out
    f1, _ = F.at(sym, T1)
    fe0 = f0["fiscal_end"]
    out["fy_entry"] = fe0
    out["fy_exit"] = f1["fiscal_end"] if f1 is not None else None
    rev0, op0, ni0 = f0["rev"], f0["op"], f0["ni"]
    out["rev_entry"], out["ni_entry"], out["op_entry"] = rev0, ni0, op0
    out["pe_entry"] = m0 / ni0 if ni0 and ni0 > 0 and m0 else np.nan
    out["p_ebit_entry"] = m0 / op0 if op0 and op0 > 0 and m0 else np.nan
    out["op_margin_entry"] = op0 / rev0 if rev0 and rev0 > 0 and op0 is not None else np.nan
    # cycle: entry margin vs 10-year average margin
    h10 = hist0.tail(10)
    mm = (h10["op"] / h10["rev"]).where(h10["rev"] > 0).dropna()
    out["margin_vs_10y_avg"] = out["op_margin_entry"] / mm.mean() if len(mm) >= 5 and mm.mean() > 0 else np.nan
    pre = F.near(hist0, fe0, 5)
    out["rev_g_pre5"] = ann(rev0 / pre["rev"], 5) if pre is not None and pre["rev"] and rev0 and pre["rev"] > 0 else np.nan
    prior = hist0["ni"].iloc[-4:-1].dropna()
    med = prior.median() if len(prior) == 3 else np.nan
    out["one_off_entry"] = bool(ni0 and med and med > 0 and ni0 > 2 * med and op0 is not None and ni0 > op0)
    out["issues"] = issue_flags(issues, cik, fe0)
    if f1 is None or f1["fiscal_end"] == fe0:
        return out
    span = (pd.Timestamp(f1["fiscal_end"]) - pd.Timestamp(fe0)).days / 365.25
    rev1, op1, ni1 = f1["rev"], f1["op"], f1["ni"]
    out["rev_g"] = ann(rev1 / rev0, span) if rev0 and rev1 and rev0 > 0 and rev1 > 0 else (
        -1.0 if rev0 and rev0 > 0 and rev1 is not None and rev1 <= 0 else np.nan)
    out["op_margin_exit"] = op1 / rev1 if rev1 and rev1 > 0 and op1 is not None else np.nan
    out["margin_change"] = out["op_margin_exit"] - out["op_margin_entry"]
    sh0, sh1 = f0["shares"], f1["shares"]
    stmt_sf = sh1 / sh0 if sh0 and sh1 and sh0 > 0 and sh1 > 0 else np.nan
    years = ret["years"]
    pr = ret.get("pr_total")
    have_m = m1 is not None and m0 and np.isfinite(pr) if pr is not None else False
    sf = (m1 / m0) / pr if have_m else stmt_sf
    out["share_factor"] = sf
    out["share_growth"] = ann(sf, years if have_m else span)
    if have_m and np.isfinite(stmt_sf) and stmt_sf > 0:
        ratio = sf / stmt_sf
        out["share_mismatch"] = bool(ratio > 1.5 or ratio < 1 / 1.5) and not ret.get("split_in_window", False)
        if out["share_mismatch"]:      # a panel market cap is off (vendor share count): no decomposition
            have_m, sf = False, stmt_sf
            out["share_factor"], out["share_growth"] = sf, ann(sf, span)
    # per-share earnings growth for the cause rules (net income, else operating income; operating
    # income when the entry net income holds a one-off gain)
    order = (("op", op0, op1), ("ni", ni0, ni1)) if out["one_off_entry"] else (("ni", ni0, ni1), ("op", op0, op1))
    for lab, e0, e1 in order:
        if e0 is not None and e0 > 0 and e1 is not None:
            out["earn_basis"] = lab
            out["eps_g"] = ann((e1 / e0) / sf, years if have_m else span) if e1 > 0 and np.isfinite(sf) else -1.0
            break
    if ni0 and ni1 and ni0 > 0 and ni1 > 0 and np.isfinite(sf):
        out["ni_ps_g"] = ann((ni1 / ni0) / sf, years if have_m else span)
    if not have_m:
        return out
    out["pe_exit"] = m1 / ni1 if ni1 and ni1 > 0 else np.nan
    for lab, e0, e1 in ((("P/EBIT", op0, op1), ("P/E", ni0, ni1)) if out["one_off_entry"]
                        else (("P/E", ni0, ni1), ("P/EBIT", op0, op1))):
        if e0 and e1 and e0 > 0 and e1 > 0:
            out["multiple_basis"] = lab
            out["d_eps"] = ann((e1 / e0) / sf, years)
            out["d_multiple"] = ann((m1 / e1) / (m0 / e0), years)
            break
    out["d_div"] = ann(ret["tr_total"] / pr, years)
    if "d_eps" in out:
        out["d_resid"] = ret["tsr"] - out["d_div"] - out["d_eps"] - out["d_multiple"]
    return out


def data_flags(r):
    f = []
    if r.get("issues"):
        f.append("vendor value wrong vs SEC: " + r["issues"])
    if r.get("price_break"):
        f.append("price series break (ticker reused / bad prices)")
    if pd.Series([r.get("name") or ""]).str.contains(FUND_RE, case=False, regex=True).iloc[0]:
        f.append("closed-end fund scored as a company")
    if r.get("one_off_entry") and r.get("branch") in ("bank", "insurance"):
        f.append("one-off gain in the net income the score uses")
    return "; ".join(f)


def classify(r):
    """Main cause of a loser (excess < -3%/yr); first rule that applies (module docstring)."""
    if not (r.get("exc") < LOSER):
        return ""
    eg = r.get("eps_g")
    failed = bool(r.get("delisted")) and (r.get("last_close", 9) < 1 or r.get("ret_to_delist", 0) < -0.5)
    fell = failed or (eg is not None and np.isfinite(eg) and eg < -0.02)
    if r.get("data_flags"):
        return "e"
    cyc_ind = r.get("industry") in bf.CYCLICAL_INDUSTRIES or r.get("sector") in CYC_SECTORS
    if cyc_ind and fell:
        return "b"
    rg, rp = r.get("rev_g"), r.get("rev_g_pre5")
    if rg is not None and np.isfinite(rg) and rg < -0.01 and (rp is None or not np.isfinite(rp) or rp < 0.03):
        return "a"
    if r.get("branch") == "cyclical" and fell:
        return "b"
    if fell and (r.get("value_score") or 0) >= 0.5:
        return "c"
    if eg is not None and np.isfinite(eg) and not failed and not fell:
        # earnings held up: did the multiple or slower growth cost more, relative to the S&P 500?
        gap_m = (r.get("d_multiple") or np.nan) - (r.get("sp_pe_change") or np.nan)
        gap_g = (r.get("d_eps") or np.nan) + (r.get("d_div") or 0) - (r.get("sp_eps_g") or np.nan) - \
            (r.get("sp_div_yield") or 0)
        if np.isfinite(gap_m) and np.isfinite(gap_g) and gap_g < gap_m:
            return "g_slow"
        return "d"
    if real_usd(r.get("market_cap") or 0, r["year"]) < 1e9 or real_usd(r.get("adv_usd") or 0, r["year"]) < 1e6:
        return "f"
    return "g"


def shiller(path):
    x = pd.read_excel(path, sheet_name="Data", header=None, skiprows=8)
    x = x.iloc[:, :5]
    x.columns = ["date", "P", "D", "E", "CPI"]
    x = x[pd.to_numeric(x["date"], errors="coerce").notna()].copy()
    x["date"] = x["date"].astype(float)
    x["y"] = x["date"].astype(int)
    x["m"] = ((x["date"] - x["y"]) * 100).round().astype(int)
    return x.set_index(["y", "m"])[["P", "D", "E"]].apply(pd.to_numeric, errors="coerce")


def market_change(sh, y, h):
    try:
        a, b = sh.loc[(y, 4)], sh.loc[(y + h, 4)]
    except KeyError:
        return {}
    if not (np.isfinite(a.E) and np.isfinite(b.E)):
        return {}
    return {"sp_eps_g": ann(b.E / a.E, h), "sp_pe_change": ann((b.P / b.E) / (a.P / a.E), h),
            "sp_pe_entry": a.P / a.E, "sp_div_yield": a.D / a.P}


# ---------------------------------------------------------------- build
def large_universe(p):
    """All priced US common stocks with a sane market cap (scored or not), one symbol per CIK."""
    L = p[p["us_address"] & (p["market_cap"] > 0) & bt.sane(p)].copy()
    L["n_classes"] = L.groupby(["year", "cik"])["symbol"].transform("size").where(L["cik"].notna(), 1)
    L["pref"] = L["symbol"].str.replace(".US", "", regex=False).isin(MEGA).astype(int)
    L = L.sort_values(["pref", "adv_usd"], ascending=False, na_position="last")
    has = L["cik"].notna()
    return pd.concat([L[has].drop_duplicates(["year", "cik"]), L[~has]]).drop(columns="pref")


def add_returns(df, cols=("hold", "1y")):
    rows = []
    for r in df[["symbol", "year"]].itertuples(index=False):
        T = dt.date(int(r.year), 4, 30)
        o = {}
        for c in cols:
            h = hold_h(int(r.year)) if c == "hold" else 1
            x = fwd_return(r.symbol, T, h)
            if x:
                if c == "hold":
                    o.update(x)
                    o["h"] = h
                else:
                    o.update({"tsr_1y": x["tsr"], "spy_1y": x["spy"], "exc_1y": x["exc"]})
        rows.append(o)
    return pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def pick_lists(U):
    u = U.copy()
    dfl = (1 + bt.DEFLATE) ** (2025 - u["year"])
    base = (u["quality_score"] >= 7) & (u["vol_1y"] <= 0.40) & (u["n_classes"] == 1) & (u["branch"] != "bank")
    u["shortlist"] = base & u["adv_usd"].between(1e5 / dfl, 10e6 / dfl)
    u["shortlist_noattn"] = base & (u["adv_usd"] >= 1e5 / dfl)
    picks = []
    for y, g in u.groupby("year"):
        s = g[g["shortlist"]]
        if len(s) < 15:
            s = g[g["quality_score"] >= 7].nlargest(30, "total_score").assign(pick_rule="fallback_top30")
        else:
            s = s.assign(pick_rule="shortlist")
        picks.append(s)
    return u, pd.concat(picks)


def main():
    global PRICES, SPY
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--panel", required=True)
    ap.add_argument("--fund-dir", required=True)
    ap.add_argument("--eod-dir", required=True)
    ap.add_argument("--spy", required=True)
    ap.add_argument("--shiller", required=True)
    ap.add_argument("--issues")
    ap.add_argument("--work", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--refresh", action="store_true", help="rebuild the cached fundamentals extract")
    a = ap.parse_args()
    Path(a.work).mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    p = pd.read_parquet(a.panel)
    p["cik_i"] = pd.to_numeric(p["cik"], errors="coerce")
    p["sector"] = p["sector"].replace(SECTOR_MAP).replace("", np.nan)
    mcap = {(s, y): m for s, y, m in zip(p["symbol"], p["year"], p["market_cap"]) if m and m > 0}
    pa = p[(p["year"] >= 1999) & (p["year"] <= DATA_END_YEAR - 1)]
    U = bt.universe(pa, True)
    L = large_universe(pa)
    big = L[L["market_cap"] >= 1e9]
    bfb = pd.read_csv(ROOT / "data" / "buffett_pit" / "first_buys.csv")
    bfb = bfb[(bfb["period"] >= "2011-01-01") & bfb["symbol"].notna() & ~bfb["symbol"].isin(["VOO.US", "SPY.US"])]
    bfb["year"] = [d.year if (d.month, d.day) <= (4, 30) else d.year + 1 for d in pd.to_datetime(bfb["period"])]

    syms = set(U["symbol"]) | set(big["symbol"]) | set(bfb["symbol"])
    PRICES = load_prices(a.eod_dir, syms)
    SPY = bt.load_series(a.spy, "adjusted_close")
    print(f"prices for {len(PRICES)} symbols", flush=True)

    rescore = pd.concat([U[U["quality_score"] >= 7][["symbol", "year", "market_cap", "ten_year_yield"]],
                         big[(big["market_cap"] >= 5e9) & (big["status"] == "ok")][["symbol", "year", "market_cap",
                                                                                     "ten_year_yield"]],
                         pa[pa["symbol"].isin(bfb["symbol"]) & (pa["status"] == "ok")][
                             ["symbol", "year", "market_cap", "ten_year_yield"]]]).drop_duplicates(["symbol", "year"])
    fy, rs = build_fund(a, p, set(rescore["symbol"]) | set(bfb["symbol"]), rescore)
    F = Fund(fy)
    chk = rs.merge(p[["symbol", "year", "quality_score", "value_score"]], on=["symbol", "year"])
    print(f"rescore check: quality equal in {np.isclose(chk.r_quality, chk.quality_score, atol=0.02).mean():.1%}, "
          f"value equal in {np.isclose(chk.r_value, chk.value_score, atol=0.02).mean():.1%} of {len(chk)}", flush=True)
    issues = None
    if a.issues and Path(a.issues).exists():
        iss = pd.read_parquet(a.issues)
        iss = iss[iss["issue"].isin(["eodhd_differs_from_sec", "both_vendors_differ_from_sec"])
                  & iss["field"].isin(ISSUE_FIELDS)]
        issues = {int(c): g for c, g in iss.groupby("cik") if c == c}
    sh = shiller(a.shiller)

    U = add_returns(U)
    U, picks = pick_lists(U)
    L5 = add_returns(L[L["market_cap"] >= 5e9])
    top500 = add_returns(L[L.groupby("year")["market_cap"].rank(ascending=False) <= 500], cols=("1y",))

    # pooled clip of annualised excess (as the backtest: 0.5% / 99.5%)
    clip = {c: U[c].quantile([0.005, 0.995]).values for c in ("exc", "exc_1y")}
    for df in (U, picks):
        for c, (lo, hi) in clip.items():
            df[c + "_c"] = df[c].clip(lo, hi)

    R = {}
    R["picks"], R["years"] = part1(picks, U, top500, F, mcap, issues, sh)
    R["misses"], R["contrib"] = part2(L5, U, picks, rs, F, top500)
    R["variants"] = part_variants(U, rs, F, R["misses"], top500)
    R["brk"] = part3(bfb, pa, F, mcap, issues, sh)
    R["attr"], R["attr_sum"] = attribution(R["picks"], U)
    pd.to_pickle(R, Path(a.work) / "results.pkl")
    write_report(R)



# ---------------------------------------------------------------- part 1
def fate(r):
    if not r.get("delisted"):
        return "listed"
    if (r.get("last_close") or 9) < 1 or (r.get("ret_to_delist") or 0) < -0.5:
        return "failed (delisted after >50% fall or below $1)"
    return "delisted (acquired / merged / went private)"


def run_decomp(df, F, mcap, issues, sh):
    rows = []
    for r in df.to_dict("records"):
        y, h = int(r["year"]), int(r.get("h") or hold_h(int(r["year"])))
        r.update(market_change(sh, y, h))
        if r.get("tsr") is None or not np.isfinite(r.get("tsr", np.nan)):
            rows.append(r)
            continue
        m1 = None if r.get("delisted") else mcap.get((r["symbol"], y + h))
        cik = int(r["cik_i"]) if r.get("cik_i") == r.get("cik_i") and r.get("cik_i") is not None else None
        r.update(decompose(F, r["symbol"], y, h, r, r["market_cap"], m1, issues, cik))
        r["fate"] = fate(r)
        r["data_flags"] = data_flags(r)
        r["cause"] = classify(r)
        rows.append(r)
    return pd.DataFrame(rows)


PICK_COLS = ["year", "symbol", "name", "sector", "industry", "branch", "pick_rule", "market_cap_m", "quality_score",
             "value_score", "total_score", "pe_entry", "p_ebit_entry", "h", "tsr", "spy", "exc", "fate", "delist_date",
             "ret_to_delist", "d_div", "d_eps", "d_multiple", "d_resid", "multiple_basis", "rev_g", "eps_g", "ni_ps_g",
             "rev_g_pre5", "op_margin_entry", "op_margin_exit", "margin_change", "margin_vs_10y_avg", "share_growth",
             "issues", "one_off_entry", "share_mismatch", "price_break", "data_flags", "cause"]


def sector_weights(top500, y):
    t = top500[top500["year"] == y]
    return (t.groupby(t["sector"].fillna("Unknown"))["market_cap"].sum() / t["market_cap"].sum())


def part1(picks, U, top500, F, mcap, issues, sh):
    d = run_decomp(picks, F, mcap, issues, sh)
    d["market_cap_m"] = d["market_cap"] / 1e6
    d["cause_name"] = d["cause"].map(CAUSES).fillna("")
    d.sort_values(["year", "exc"])[PICK_COLS + ["cause_name"]].to_csv(OUT / "picks_decomposition.csv", index=False, float_format="%.5g")
    ys = []
    for y, g in d.groupby("year"):
        los = g[g["cause"] != ""]
        sw = sector_weights(top500, y)
        pw = g["sector"].fillna("Unknown").value_counts(normalize=True)
        diff = pw.sub(sw, fill_value=0).sort_values()
        u = U[U["year"] == y]
        row = {"year": y, "n": len(g), "rule": g["pick_rule"].iloc[0], "h": int(hold_h(y)),
               "survivor_biased": y < 2012,
               "ew_excess": g["exc_c"].mean(), "median_excess": g["exc"].median(),
               "universe_ew_excess": u["exc_c"].mean(), "beat_spy_share": (g["exc"] > 0).mean(),
               "losers": len(los), "loser_share": len(los) / max(g["exc"].notna().sum(), 1),
               **{f"cause_{k}": (los["cause"] == k).sum() for k in CAUSES},
               "data_flagged_picks": (g["data_flags"] != "").sum(),
               "failed": (g["fate"].str.startswith("failed")).sum(),
               "acquired": (g["fate"].str.startswith("delisted (")).sum(),
               "median_mcap_m": g["market_cap"].median() / 1e6,
               "median_mcap_m_2025usd": real_usd(g["market_cap"].median(), y) / 1e6,
               "median_pe_entry": g["pe_entry"].median(),
               "picks_median_eps_g": g["eps_g"].median(),
               "picks_mean_eps_g_trim": g["eps_g"].clip(-0.5, 0.5).mean(),
               "picks_median_rev_g": g["rev_g"].median(),
               "picks_median_d_multiple": g["d_multiple"].median(),
               "picks_median_d_div": g["d_div"].median(),
               "picks_median_d_eps": g["d_eps"].median(),
               "overweight": ", ".join(f"{k} {v:+.0%}" for k, v in diff[::-1].head(3).items() if v > 0),
               "underweight": ", ".join(f"{k} {v:+.0%}" for k, v in diff.head(3).items() if v < 0),
               **market_change(sh, y, int(hold_h(y)))}
        ys.append(row)
    ys = pd.DataFrame(ys)
    ys.to_csv(OUT / "picks_by_year.csv", index=False)
    return d, ys


# ---------------------------------------------------------------- part 2
QNAMES = {"q_1_stability": "1 stable profits", "q_2_op_margin": "2 op margin", "q_3_rotic": "3 ROTIC",
          "q_4_cash_conversion": "4 cash conversion (FCF-SBC / EBIT)", "q_5_leverage": "5 leverage",
          "q_6_per_share_growth": "6 per-share growth", "q_7_share_count": "7 share count",
          "q_8_acquisitions": "8 acquisitions", "q_9_pricing_or_turnover": "9 pricing / turnover",
          "q_C1_cycle_profitability": "C1 cycle profitability", "q_C2_cycle_roic": "C2 cycle ROIC",
          "q_C3_low_cost": "C3 low cost", "q_C4_survive_trough": "C4 survive trough",
          "q_C5_capital_discipline": "C5 capital discipline", "q_B1_earnings_stability": "B1 earnings stability",
          "q_B2_roe": "B2 ROE", "q_B3_roa": "B3 ROA", "q_B4_capital": "B4 capital",
          "q_B5_book_value_growth": "B5 book value growth", "q_B6_share_count": "B6 share count"}


def gates(r, pickset):
    y = int(r["year"])
    dfl = (1 + bt.DEFLATE) ** (2025 - y)
    g = []
    stt = r.get("status") or ""
    if stt == "insufficient_history":
        g.append("history<10y")
    elif stt.startswith("excluded"):
        g.append("excluded (" + stt + ")")
    elif stt == "ok_non_usd":
        g.append("non-USD statements")
    elif stt != "ok":
        g.append("not scored (" + stt + ")")
    if stt != "ok":
        return g
    if r.get("branch") == "bank":
        g.append("bank (own list)")
    if (r.get("quality_score") or 0) < 7:
        g.append("quality<7")
    if (r.get("vol_1y") or 0) > 0.40:
        g.append("volatility>40%")
    if (r.get("adv_usd") or 0) > 10e6 / dfl:
        g.append("attention: volume>$10m")
    if (r.get("n_classes") or 1) > 1:
        g.append("two share classes")
    if not g and (r["symbol"], y) not in pickset:
        g.append("passed all gates (not top-30 fallback)")
    return g


def weak_criteria(r):
    xs = sorted((r[c], QNAMES[c]) for c in QNAMES if c in r and r[c] == r[c] and r[c] is not None and r[c] < 0.75)
    return "; ".join(f"{n} {v:.2f}" for v, n in xs)


def value_note(r):
    if r.get("branch") != "general" or r.get("owner_yield") is None or r.get("owner_yield") != r.get("owner_yield"):
        return ""
    cg = r.get("owner_ps_cagr")
    cg = cg if cg == cg and cg is not None else 0.0
    gt = min(max(0.5 * cg, -0.05), 0.05)
    s = f"OE/EV {r['owner_yield']:.1%} + growth {gt:+.1%}"
    if 0.5 * cg > 0.05:
        s += f" (capped; half past growth {0.5 * cg:.1%})"
    return s + f" = {r['owner_yield'] + gt:.1%} vs 10y {r['ten_year_yield']:.1%} -> {r.get('value_score', 0):.2f}"


def part2(L5, U, picks, rs, F, top500):
    pickset = set(zip(picks["symbol"], picks["year"]))
    sel = []
    for y, g in L5[L5["tsr"].notna()].groupby("year"):
        top = g.nlargest(30, "tsr").assign(top30=True)
        mega = g[g["symbol"].str.replace(".US", "", regex=False).isin(MEGA) & ~g["symbol"].isin(top["symbol"])]
        sel.append(pd.concat([top, mega.assign(top30=False)]))
    m = pd.concat(sel).merge(rs, on=["symbol", "year"], how="left")
    m["rank_in_year"] = m.groupby("year")["tsr"].rank(ascending=False)
    m["in_picks"] = [(s, y) in pickset for s, y in zip(m["symbol"], m["year"])]
    m["gates"] = [" | ".join(gates(r, pickset)) for r in m.to_dict("records")]
    m["first_gate"] = m["gates"].str.split(" | ", regex=False).str[0]
    m["weak_criteria"] = [weak_criteria(r) for r in m.to_dict("records")]
    m["value_note"] = [value_note(r) for r in m.to_dict("records")]
    pe = []
    for r in m.itertuples():
        f0, _ = F.at(r.symbol, dt.date(int(r.year), 4, 30))
        pe.append(r.market_cap / f0["ni"] if f0 is not None and f0["ni"] and f0["ni"] > 0 else np.nan)
    m["pe_entry"] = pe
    cg = m["owner_ps_cagr"].fillna(0)
    m["growth_cap_binds"] = (0.5 * cg > 0.05) & (m["branch"] == "general")
    m["value_v1"] = [bf.ramp(oy + min(max(c, -0.05), 0.10), ty, 0.10) if oy == oy and oy is not None else np.nan
                     for oy, c, ty in zip(m["owner_yield"], cg, m["ten_year_yield"])]
    m["market_cap_bn"] = m["market_cap"] / 1e9
    cols = ["year", "rank_in_year", "top30", "symbol", "name", "sector", "market_cap_bn", "h", "tsr", "spy", "exc",
            "in_picks", "status", "branch", "quality_score", "value_score", "value_v1", "pe_entry", "gates",
            "first_gate", "weak_criteria", "value_note", "growth_cap_binds", "owner_yield", "owner_ps_cagr",
            "expected_return", "ten_year_yield", "vol_1y", "adv_usd"] + [c for c in QNAMES if c in m.columns]
    m.sort_values(["year", "rank_in_year"])[cols].to_csv(OUT / "misses.csv", index=False, float_format="%.5g")

    # how much of the large-cap market's return our value formula can't reach
    t = top500[top500["tsr_1y"].notna() & (top500["year"] >= 2012)].copy()
    t["bucket"] = np.select([t["status"] != "ok", t["value_score"].fillna(0) <= 0, t["value_score"] < 0.5],
                            ["not scorable (<10y history etc.)", "value 0", "value 0-0.5"], "value >= 0.5")
    ever = t[t["status"] == "ok"].groupby("symbol")["value_score"].max()
    t["never_cheap"] = t["symbol"].map(ever).fillna(0) < 0.5
    out = []
    for y, g in t.groupby("year"):
        w = g["market_cap"] / g["market_cap"].sum()
        tot = (w * g["tsr_1y"]).sum()
        for b, gg in g.groupby("bucket"):
            ww = w[gg.index]
            out.append({"year": y, "bucket": b, "weight": ww.sum(), "cw_return": (ww * gg["tsr_1y"]).sum() / ww.sum(),
                        "contribution": (ww * gg["tsr_1y"]).sum(), "total": tot, "n": len(gg)})
        for flag, gg in g.groupby("never_cheap"):
            ww = w[gg.index]
            out.append({"year": y, "bucket": "never value>=0.5 in 2012-25" if flag else "value>=0.5 at least once",
                        "weight": ww.sum(), "cw_return": (ww * gg["tsr_1y"]).sum() / ww.sum(),
                        "contribution": (ww * gg["tsr_1y"]).sum(), "total": tot, "n": len(gg)})
    c = pd.DataFrame(out)
    c.to_csv(OUT / "top500_contribution_by_year.csv", index=False)
    cs = c.groupby("bucket").agg(avg_weight=("weight", "mean"), avg_cw_return=("cw_return", "mean"),
                                 avg_contribution=("contribution", "mean")).reset_index()
    cs["share_of_return"] = cs["avg_contribution"] / c.drop_duplicates("year")["total"].mean()
    cs.to_csv(OUT / "top500_contribution_summary.csv", index=False)
    return m, cs


# ---------------------------------------------------------------- variants (fixed in advance)
def part_variants(U, rs, F, misses, top500):
    pool = U[(U["branch"] == "general") & (U["quality_score"] >= 7) & (U["vol_1y"] <= 0.40)
             & (U["n_classes"] == 1)].merge(rs, on=["symbol", "year"], how="left")
    lat = []
    for r in pool.itertuples():
        f0, _ = F.at(r.symbol, dt.date(int(r.year), 4, 30))
        lat.append(f0["owner"] if f0 is not None else np.nan)
    pool["owner_latest"] = lat
    cg = pool["owner_ps_cagr"].fillna(0)
    pool["er_V0"] = pool["owner_yield"] + (0.5 * cg).clip(-0.05, 0.05)
    pool["er_V1"] = pool["owner_yield"] + cg.clip(-0.05, 0.10)
    pool["er_V2"] = pool["owner_latest"] / pool["ev"].where(pool["ev"] > 0) + (0.5 * cg).clip(-0.05, 0.05)
    winners = set(zip(misses.loc[misses["top30"], "symbol"], misses.loc[misses["top30"], "year"]))
    sels = {}
    for v in ("V0", "V1", "V2"):
        sels[v] = pd.concat([g.nlargest(50, "er_" + v) for _, g in pool[pool["er_" + v].notna()].groupby("year")])
    sels["Q (all quality>=7, no value)"] = pool
    sels["our shortlist"] = U[U["shortlist"]]
    sels["shortlist without attention filter"] = U[U["shortlist_noattn"]]
    # post-hoc diagnostic (not one of the pre-set variants): the same rule among the 500 largest
    t5 = top500[(top500["status"] == "ok") & (top500["quality_score"] >= 7) & (top500["value_score"] >= 0.5)
                & (top500["branch"] != "bank")].copy()
    t5["exc_1y_c"], t5["exc_c"] = t5["exc_1y"], np.nan
    sels["diagnostic: 500 largest, quality>=7 & value>=0.5 (post hoc)"] = t5
    rows, by_year = [], []
    for name, s in sels.items():
        for y, g in s.groupby("year"):
            w = g["market_cap"] / g["market_cap"].sum()
            by_year.append({"variant": name, "year": y, "n": len(g),
                            "ew_1y": g["exc_1y_c"].mean(), "vw_1y": (w * g["exc_1y_c"]).sum(),
                            "ew_hold": g["exc_c"].mean(), "vw_hold": (w * g["exc_c"]).sum(min_count=1),
                            "median_mcap_m": g["market_cap"].median() / 1e6,
                            "winners_caught": sum((s_, y) in winners for s_ in g["symbol"])})
    by = pd.DataFrame(by_year)
    for name, g in by.groupby("variant", sort=False):
        for lab, lo, hi, col in (("1999-2011 (survivor-biased)", 1999, 2011, "1y"), ("2012-2025", 2012, 2025, "1y"),
                                 ("1999-2011 (survivor-biased)", 1999, 2011, "hold"),
                                 ("2012-2021", 2012, 2021, "hold")):
            q = g[(g["year"] >= lo) & (g["year"] <= hi)]
            if q["ew_" + col].notna().sum() == 0:
                continue
            rows.append({"variant": name, "period": lab, "horizon": "1 year" if col == "1y" else "5 years",
                         "years": len(q), "avg_n": q["n"].mean(), "ew_excess": q["ew_" + col].mean(),
                         "t_ew": tstat(q["ew_" + col]), "vw_excess": q["vw_" + col].mean(),
                         "t_vw": tstat(q["vw_" + col]), "median_mcap_m": q["median_mcap_m"].median(),
                         "winners_caught_per_year": q["winners_caught"].mean()})
    v = pd.DataFrame(rows)
    v.to_csv(OUT / "variants.csv", index=False)
    by.to_csv(OUT / "variants_by_year.csv", index=False)
    return v


# ---------------------------------------------------------------- part 3
def part3(bfb, pa, F, mcap, issues, sh):
    rows = []
    pan = pa.set_index(["symbol", "year"])
    for r in bfb.to_dict("records"):
        T = pd.Timestamp(r["period"]).date()
        x = fwd_return(r["symbol"], T, 5) or {}
        o = {"period": r["period"], "symbol": r["symbol"], "issuer": r["issuer"], "weight_pct": r["weight_pct"],
             "pit_status": r["status"], "pit_branch": r["branch"], "pit_quality": r["quality_score"],
             "pit_value": r["value_score"], "pit_total": r["total_score"], "years": x.get("years"),
             "tsr": x.get("tsr"), "spy": x.get("spy"), "exc": x.get("exc"), "delisted": x.get("delisted"),
             "screen_high": (r["quality_score"] or 0) >= 7 and (r["value_score"] or 0) >= 0.5}
        y = int(r["year"])
        if (r["symbol"], y) in pan.index:
            pr = pan.loc[(r["symbol"], y)]
            pr = pr.iloc[0] if isinstance(pr, pd.DataFrame) else pr
            h = hold_h(y)
            rr = dict(pr)
            rr.update(symbol=r["symbol"], year=y, h=h)
            xx = fwd_return(r["symbol"], dt.date(y, 4, 30), h)
            if xx:
                rr.update(xx)
                cik = int(pr["cik_i"]) if pr["cik_i"] == pr["cik_i"] else None
                m1 = None if xx["delisted"] else mcap.get((r["symbol"], y + h))
                rr.update(market_change(sh, y, h))
                rr.update(decompose(F, r["symbol"], y, h, rr, pr["market_cap"], m1, issues, cik))
                rr["data_flags"] = data_flags(rr)
                rr["exc"] = o["exc"] if o["exc"] is not None else xx["exc"]
                o.update({"panel_year": y, "panel_quality": pr["quality_score"], "panel_value": pr["value_score"],
                          "pe_entry": rr.get("pe_entry"), "eps_g": rr.get("eps_g"), "rev_g": rr.get("rev_g"),
                          "d_div": rr.get("d_div"), "d_eps": rr.get("d_eps"), "d_multiple": rr.get("d_multiple"),
                          "margin_vs_10y_avg": rr.get("margin_vs_10y_avg"), "issues": rr.get("issues"),
                          "cause": classify(rr) if o["exc"] is not None else "",
                          "sector": pr["sector"], "industry": pr["industry"]})
        rows.append(o)
    b = pd.DataFrame(rows).sort_values("period")
    b["cause_name"] = b["cause"].map(CAUSES).fillna("")
    b.to_csv(OUT / "berkshire_buys.csv", index=False)
    return b


# ---------------------------------------------------------------- part 4: attribution
def attribution(d, U):
    """Buy-and-hold wealth: every step compares equal- (or cap-) weighted average wealth multiples
    over the window, annualised at the end, so the steps add up to the picks' annualised excess."""
    rows = []
    for hz, lo, hi in (("5 years (hold)", 2012, 2021), ("1 year", 2012, 2025),
                       ("5 years (hold)", 1999, 2011), ("1 year", 1999, 2011)):
        for y in range(lo, hi + 1):
            uu, gg = U[U["year"] == y].copy(), d[d["year"] == y].copy()
            for df in (uu, gg):
                if hz == "1 year":
                    df["W"], df["Y"], df["S"] = 1 + df["tsr_1y"], 1.0, df["spy_1y"]
                else:
                    df["W"], df["Y"], df["S"] = df["tr_total"], df["years"], df["spy"]
            u, g = uu[uu["W"].notna()], gg[gg["W"].notna()]
            if len(u) < 100 or g.empty:
                continue
            yrs, spy = u["Y"].median(), u["S"].median()

            def A(w):
                return w ** (1 / yrs) - 1 - spy
            u["sq"] = pd.qcut(u["market_cap"].rank(method="first"), 5, labels=False)
            u["sec"] = u["sector"].fillna("Unknown")
            u["vt"] = pd.qcut(u["value_score"].rank(method="first"), 3, labels=False)
            k1 = u.groupby("sq")["W"].mean()
            k2 = u.groupby(["sq", "sec"])["W"].agg(["mean", "size"])
            k3 = u.groupby(["sq", "sec", "vt"])["W"].agg(["mean", "size"])
            g = g.merge(u[["symbol", "sq", "sec", "vt"]], on="symbol", how="left")
            b1, b2, b3 = [], [], []
            for r in g.itertuples():
                x1 = k1.get(r.sq, np.nan)
                c2 = k2.loc[(r.sq, r.sec)] if (r.sq, r.sec) in k2.index else None
                x2 = c2["mean"] if c2 is not None and c2["size"] >= 5 else x1
                c3 = k3.loc[(r.sq, r.sec, r.vt)] if (r.sq, r.sec, r.vt) in k3.index else None
                x3 = c3["mean"] if c3 is not None and c3["size"] >= 5 else x2
                b1.append(x1)
                b2.append(x2)
                b3.append(x3)
            g["b1"], g["b2"], g["b3"] = b1, b2, b3
            w = u["market_cap"] / u["market_cap"].sum()
            cw, ew = A((w * u["W"]).sum()), A(u["W"].mean())
            B1, B2, B3, P = A(g["b1"].mean()), A(g["b2"].mean()), A(g["b3"].mean()), A(g["W"].mean())
            n = len(g)
            slope = (1 / yrs) * g["b3"].mean() ** (1 / yrs - 1)     # d(annualised) / d(mean wealth)
            g["sel"] = (g["W"] - g["b3"]) * slope
            r = {"horizon": hz, "year": y, "n": n, "picks_excess": P,
                 "picks_mean_of_annualised_excess": g["exc" if hz != "1 year" else "exc_1y"].mean(),
                 "1_coverage (universe CW - SPY)": cw, "1_equal_weight (EW - CW)": ew - cw,
                 "1_size_tilt (size-matched - EW)": B1 - ew,
                 "2_sector_tilt": B2 - B1,
                 "3_value_era (value tercile)": B3 - B2,
                 "4+5_selection (picks - matched)": P - B3,
                 "selection_noise_se": g["sel"].std() / math.sqrt(n) if n > 1 else np.nan,
                 "value_spread_universe (top-bottom tercile)":
                     A(u.loc[u["vt"] == 2, "W"].mean()) - A(u.loc[u["vt"] == 0, "W"].mean()),
                 "small_minus_large_universe (Q1-Q5 size)":
                     A(u.loc[u["sq"] == 0, "W"].mean()) - A(u.loc[u["sq"] == 4, "W"].mean()),
                 "picks_median_size_quintile": g["sq"].median()}
            for k in list(CAUSES) + [""]:
                r[f"sel_from_{k or 'non_losers'}"] = g.loc[g["cause"].fillna("") == k, "sel"].sum() / n
            rows.append(r)
    a = pd.DataFrame(rows)
    a.to_csv(OUT / "attribution_by_year.csv", index=False)
    num = [c for c in a.columns if c not in ("horizon", "year")]
    s = []
    for (lab, per), g in a.assign(per=np.where(a["year"] >= 2012, "2012+", "1999-2011 (survivor-biased)")).groupby(
            ["horizon", "per"]):
        row = {"horizon": lab, "period": per, "years": len(g)}
        for c in num:
            row[c] = g[c].mean()
        row["t_selection"] = tstat(g["4+5_selection (picks - matched)"])
        row["t_picks_excess"] = tstat(g["picks_excess"])
        s.append(row)
    s = pd.DataFrame(s)
    s.to_csv(OUT / "attribution_summary.csv", index=False)
    return a, s


def pct(x, nd=1, sign=True):
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(v, float) and not np.isfinite(v)) else str(v) for v in r) + " |")
    return "\n".join(out) + "\n"


GATE_ZH = {"history<10y": "历史<10年", "quality<7": "质量<7", "volatility>40%": "波动>40%",
           "attention: volume>$10m": "关注度过滤(日成交>$1000万)", "two share classes": "多类股",
           "bank (own list)": "银行(单独名单)", "non-USD statements": "非美元报表"}


def zh_gates(g):
    for k, v in GATE_ZH.items():
        g = g.replace(k, v)
    return g


def write_report(R):
    d, ys, m, v, b, a, asum, cs = (R["picks"], R["years"], R["misses"], R["variants"], R["brk"], R["attr"],
                                   R["attr_sum"], R["contrib"])
    L = [REPORT_NOTES.strip() + "\n"]
    # cause table by period
    L.append("## 表1 亏损股(年化超额 < -3%)按原因分类\n")
    rows = []
    for lab, lo, hi in (("2005-2011(幸存者偏差)", 2005, 2011), ("2012-2021(5年)", 2012, 2021),
                        ("2022-2025(1-4年)", 2022, 2025)):
        x = d[(d["year"] >= lo) & (d["year"] <= hi)]
        los = x[x["cause"] != ""]
        r = {"时期": lab, "入选股次": len(x), "亏损股次": len(los), "亏损占比": pct(len(los) / len(x), 0, False)}
        for k in CAUSES:
            r[CAUSES_ZH[k]] = pct((los["cause"] == k).mean(), 0, False)
        rows.append(r)
    L.append(md(pd.DataFrame(rows)))
    L.append("\n## 表2 逐年概况(入选组合 vs 标普500)\n")
    L.append("等权超额为各股年化超额的平均(与回测口径一致);EPS增速、估值变化为中位数;标普500数据来自 Shiller。\n")
    t = ys[ys["year"] >= 2005].copy()
    t2 = pd.DataFrame({"年份": t["year"], "持有年数": t["h"], "只数": t["n"],
                       "规则": t["rule"].map({"shortlist": "短名单", "fallback_top30": "质量≥7前30"}),
                       "等权超额/年": t["ew_excess"].map(pct), "中位超额": t["median_excess"].map(pct),
                       "宇宙等权超额": t["universe_ew_excess"].map(pct),
                       "亏损占比": t["loser_share"].map(lambda x: pct(x, 0, False)),
                       "中位市值$m": t["median_mcap_m"].round(0).astype(int),
                       "入选P/E": t["median_pe_entry"].round(1), "标普P/E": t["sp_pe_entry"].round(1),
                       "入选EPS增速": t["picks_median_eps_g"].map(pct), "标普EPS增速": t["sp_eps_g"].map(pct),
                       "入选P/E变化/年": t["picks_median_d_multiple"].map(pct),
                       "标普P/E变化/年": t["sp_pe_change"].map(pct)})
    L.append(md(t2))
    L.append("\n行业偏离(入选等权 vs 最大500家市值加权;行业为 EODHD 当前分类):\n")
    for r in t.itertuples():
        L.append(f"- {r.year}: 超配 {r.overweight};低配 {r.underweight}")
    L.append("")
    # per-year sections
    L.append("\n## 逐年复盘\n")
    for y in range(2005, 2026):
        g = d[d["year"] == y]
        yr = ys[ys["year"] == y].iloc[0]
        tag = "(幸存者偏差,仅作对照)" if y < 2012 else ("" if y <= 2021 else f"(只有 {int(yr.h)} 年结果)")
        L.append(f"### {y} {tag}\n")
        cc = ", ".join(f"{CAUSES_ZH[k].split(' ')[0]}{int(yr['cause_' + k])}" for k in CAUSES if yr["cause_" + k])
        L.append(f"{len(g)} 只({'短名单' if yr.rule == 'shortlist' else '短名单不足15只,改用质量≥7中总分前30'}),"
                 f"等权年化超额 {pct(yr.ew_excess)},亏损 {int(yr.losers)} 只({cc or '无'});"
                 f"入选中位EPS增速 {pct(yr.picks_median_eps_g)} vs 标普 {pct(yr.sp_eps_g)}。\n")
        lo = g[g["cause"] != ""].nsmallest(5, "exc")
        if len(lo):
            L.append("主要亏损股:\n")
            for r in lo.itertuples():
                pe = f"P/E {r.pe_entry:.0f}" if np.isfinite(r.pe_entry) else "P/E -"
                extra = f";{r.data_flags}" if r.data_flags else ""
                L.append(f"- {r.symbol.replace('.US', '')} {r.name}({r.industry or r.sector},市值 ${r.market_cap / 1e6:,.0f}m,"
                         f"{pe},价值分 {r.value_score:.2f}):年化超额 {pct(r.exc)};每股盈利 {pct(r.eps_g)}/年,"
                         f"收入 {pct(r.rev_g)}/年,估值 {pct(r.d_multiple)}/年 → {CAUSES_ZH[r.cause]}{extra}")
        mm = m[(m["year"] == y) & m["top30"]].head(5)
        if len(mm):
            L.append("\n错过的大赢家(入场市值≥$50亿中涨幅前5):\n")
            for r in mm.itertuples():
                q = f"质量 {r.quality_score:.1f},价值 {r.value_score:.2f}" if r.quality_score == r.quality_score else "未评分"
                L.append(f"- {r.symbol.replace('.US', '')} {r.name}:年化 {pct(r.tsr)};{q};卡在:{zh_gates(r.gates)}"
                         + (f";弱项:{r.weak_criteria}" if isinstance(r.weak_criteria, str) and r.weak_criteria
                            and 'quality<7' in r.gates else ""))
        L.append("")
    # misses summary
    L.append("\n## 表3 错过的赢家:被哪道关卡挡住(每年市值≥$50亿中涨幅前30)\n")
    rows = []
    for lab, lo, hi in (("2012-2021", 2012, 2021), ("2022-2025", 2022, 2025)):
        x = m[m["top30"] & (m["year"] >= lo) & (m["year"] <= hi)]
        r = {"时期": lab, "只次": len(x)}
        for k, z in GATE_ZH.items():
            if k in ("two share classes", "non-USD statements"):
                continue
            r["首道关卡:" + z] = pct((x["first_gate"] == k).mean(), 0, False)
        r["只被关注度过滤挡住"] = pct((x["gates"] == "attention: volume>$10m").mean(), 0, False)
        r["质量≥7"] = pct(((x["status"] == "ok") & (x["quality_score"] >= 7)).mean(), 0, False)
        r["价值分≥0.5"] = pct((x["value_score"] >= 0.5).mean(), 0, False)
        r["价值分=0"] = pct((x["value_score"] == 0).mean(), 0, False)
        r["5%增长上限起作用"] = pct(x["growth_cap_binds"].mean(), 0, False)
        rows.append(r)
    L.append(md(pd.DataFrame(rows)))
    mg = m[m["symbol"].str.replace(".US", "", regex=False).isin(MEGA) & (m["year"] >= 2012) & (m["year"] <= 2025)]
    mt = mg.groupby("symbol").agg(年数=("year", "size"), 质量中位=("quality_score", "median"),
                                  价值分中位=("value_score", "median"), 年化超额中位=("exc", "median"),
                                  最常见首道关卡=("first_gate", lambda s: s.value_counts().index[0]),
                                  入选次数=("in_picks", "sum")).reset_index()
    mt["年化超额中位"] = mt["年化超额中位"].map(pct)
    mt["最常见首道关卡"] = mt["最常见首道关卡"].map(zh_gates)
    mt["质量中位"] = mt["质量中位"].round(2)
    mt["价值分中位"] = mt["价值分中位"].round(2)
    L.append("\n巨型复利股 2012-2025(每年入场):\n")
    L.append(md(mt))
    L.append("\n## 表4 最大500家的收益来自哪里(市值加权,1年,2012-2025 平均)\n")
    c = cs.copy()
    c = pd.DataFrame({"组别": c["bucket"], "平均权重": c["avg_weight"].map(lambda x: pct(x, 0, False)),
                      "组内市值加权收益/年": c["avg_cw_return"].map(pct),
                      "对指数收益的贡献/年": c["avg_contribution"].map(pct),
                      "占指数收益": c["share_of_return"].map(lambda x: pct(x, 0, False))})
    L.append(md(c))
    L.append("\n## 表5 预先设定的估值变体(一般分支,质量≥7,不加关注度过滤,各取前50)\n")
    L.append("口径同回测:各股年化超额的平均(EW)或市值加权(VW);5年窗口重叠,t值偏高约√5倍。\n")
    vv = v.copy()
    vv = pd.DataFrame({"变体": vv["variant"], "时期": vv["period"], "期限": vv["horizon"], "年数": vv["years"],
                       "平均只数": vv["avg_n"].round(0), "EW超额": vv["ew_excess"].map(pct), "t(EW)": vv["t_ew"].round(2),
                       "VW超额": vv["vw_excess"].map(pct), "t(VW)": vv["t_vw"].round(2),
                       "中位市值$m": vv["median_mcap_m"].round(0),
                       "每年抓到的前30赢家": vv["winners_caught_per_year"].round(1)})
    L.append(md(vv))
    L.append("\n## 表6 伯克希尔 2011-2025 新建仓(美国股票,13F 季末起算,最长5年)\n")
    bb = b[(b["period"] <= "2025-06-30") & b["exc"].notna()].copy()
    bt_ = pd.DataFrame({"季末": bb["period"], "代码": bb["symbol"].str.replace(".US", "", regex=False),
                        "公司": bb["issuer"], "权重%": bb["weight_pct"].round(2), "分支": bb["pit_branch"],
                        "质量": bb["pit_quality"].round(2), "价值分": bb["pit_value"].round(2),
                        "我们打高分": bb["screen_high"].map({True: "是", False: ""}), "年数": bb["years"].round(1),
                        "年化超额": bb["exc"].map(pct), "入场P/E": bb["pe_entry"].round(1),
                        "每股盈利/年": bb["eps_g"].map(pct), "估值变化/年": bb["d_multiple"].map(pct),
                        "原因": bb["cause"].map(lambda k: CAUSES_ZH.get(k, "") if k else "")})
    L.append(md(bt_))
    L.append("\n## 表7 归因:入选组合相对 SPY 的差距(买入持有,年化)\n")
    L.append("每一步是相邻两个基准的差;基准由 floor 宇宙中与每只入选股同规模五分位/同行业/同价值三分位的股票等权构成;"
             "各项相加等于入选组合超额。选股项再按亏损原因拆分;噪声 = 个股选股残差标准差/√n。\n")
    aa = asum.copy()
    keep = ["horizon", "period", "years", "n", "picks_excess", "picks_mean_of_annualised_excess",
            "1_coverage (universe CW - SPY)", "1_equal_weight (EW - CW)", "1_size_tilt (size-matched - EW)",
            "2_sector_tilt", "3_value_era (value tercile)", "4+5_selection (picks - matched)", "selection_noise_se",
            "t_selection"] + [c for c in aa.columns if c.startswith("sel_from_")] + [
            "small_minus_large_universe (Q1-Q5 size)", "value_spread_universe (top-bottom tercile)"]
    names = {"years": "年数", "n": "平均只数", "picks_excess": "入选组合超额(买入持有)",
             "picks_mean_of_annualised_excess": "对照:各股年化超额的平均(回测口径)",
             "1_coverage (universe CW - SPY)": "1a 覆盖:宇宙市值加权 - SPY",
             "1_equal_weight (EW - CW)": "1b 等权 vs 市值加权", "1_size_tilt (size-matched - EW)": "1c 规模倾斜",
             "2_sector_tilt": "2 行业倾斜", "3_value_era (value tercile)": "3 价值风格(便宜 vs 贵)",
             "4+5_selection (picks - matched)": "4+5 选股(评分缺陷 + 运气)", "selection_noise_se": "  选股噪声(1个标准误)",
             "t_selection": "  选股 t 值(跨年)", "sel_from_non_losers": "  其中:非亏损股贡献",
             "small_minus_large_universe (Q1-Q5 size)": "参考:宇宙最小五分位 - 最大五分位",
             "value_spread_universe (top-bottom tercile)": "参考:宇宙最便宜三分位 - 最贵三分位"}
    for k in CAUSES:
        names[f"sel_from_{k}"] = "  其中:" + CAUSES_ZH[k]
    aa = asum.set_index(["horizon", "period"])[[c for c in keep if c not in ("horizon", "period")]].T
    aa.columns = [f"{h} / {p}" for h, p in aa.columns]
    aa.index = [names.get(i, i) for i in aa.index]
    aa = aa.apply(lambda col: [f"{x:.0f}" if i in ("年数", "平均只数") else (f"{x:.2f}" if "t 值" in i else pct(x))
                               for i, x in zip(aa.index, col)])
    L.append(md(aa.reset_index().rename(columns={"index": "项目"})))
    L.append("\n文件:picks_decomposition.csv(每只入选股的拆解与原因)、misses.csv(错过的赢家与关卡)、"
             "berkshire_buys.csv、variants*.csv、attribution*.csv、top500_contribution*.csv、picks_by_year.csv。"
             "脚本:scripts/picks_postmortem.py。\n")
    (OUT / "report_zh.md").write_text("\n".join(L), encoding="utf-8")


REPORT_NOTES = """
# 选股逐年复盘:巴菲特式 alpha 失效了,还是我们做错了?

脚本 `scripts/picks_postmortem.py`(2026-12-09 运行;方法与口径见脚本 docstring)。数据:回测
`scripts/buffett_screen_backtest.py` 的逐年时点面板(每年 4 月 30 日,所有美国股票含退市),EODHD 价格与财报,
Shiller 标普500 盈利/市盈率,`data_issues.parquet`(清洗程序发现的供应商错误),伯克希尔 13F 首次建仓
(`data/buffett_pit/first_buys.csv`)。没有调用任何付费 API(EODHD 额度 0)。

**"我们的选股"** = 回测里的短名单规则(质量 ≥ 7、1 年波动 ≤ 40%、日成交额 $10 万-$1000 万、单一股类、非银行);
短名单不足 15 只的年份(2009 年 1 只、2020 年 11 只,都是崩盘后波动过滤把名单清空)改用质量 ≥ 7 中总分前 30。
2012-2021 年入场看 5 年结果;2022-2025 只有 1-4 年;2005-2011 有幸存者偏差(2009 年前退市的公司不在数据里),只作对照。

## 结论(先说答案)

**两者都有,但我们的大部分落后是自己设计出来的,不是"巴菲特失灵"。** 按证据从强到弱:

1. **落后 SPY 的幅度本身被回测口径放大了。** 回测报告的"短名单 5 年落后 SPY 约 4.5%/年"是各股年化超额的平均。
   个股年化收益的平均天然低于组合收益(波动拖累)。把每年的入选股当成等权买入持有组合来算,2012-2021
   年入场的 5 年年化超额只有 **-0.9%/年**(t -0.75,不显著;同口径各股平均是 -3.9%)。1 年再平衡口径
   2012-2025 为 -1.5%/年(回测的 -3.7% 里约 2 个百分点来自 2020 年那份只有 11 只、跌 26% 的名单)。
2. **归因(表7):差距主要来自"等权 + 小盘",不是选股。** 5 年买入持有,2012+:覆盖 +0.1%,等权 vs 市值加权
   -1.1%,规模倾斜 -0.4%,行业倾斜 +0.4%,价值风格 -0.5%,**选股 +0.6%**(噪声 ±1.6%,t 0.8)。1 年口径:
   等权 +1.1%,规模 -1.2%,行业 -0.7%,价值 -0.1%,选股 -0.7%(噪声 ±3.7%/年,t -0.3)。也就是说,
   和同规模、同行业、同便宜程度的股票比,我们选出来的股票不差;输给 SPY 是因为我们刻意只在小盘股里挑
   (中位市值约 $8 亿),而这 14 年是巨型股的时代。逐年表也显示:入选组合在 2012-2021 每一年都跑赢了
   同宇宙的等权平均(表2"宇宙等权超额"一列)。
3. **错过的大赢家主要是被"关注度过滤"(日成交额 ≤ $1000 万)挡掉的,而不是被估值公式挡掉。**
   2012-2021 每年市值 ≥ $50 亿涨幅前 30 的 300 只次里:47% 质量 ≥ 7,43% 价值分 ≥ 0.5;**37% 唯一被挡的
   原因就是成交额太大**;首道关卡是质量 < 7 的占 42%(多为周期股/亏损成长股:TSLA、AMD、MU 等,
   最常不及格的是股本增长、盈利稳定、低成本、现金转化率),历史不足 10 年 10%,波动 > 40% 8%。
   5% 增长上限只在 22% 的赢家上起作用。巨型复利股里,AAPL、MSFT、GOOGL、MA、V、UNH、HD、COST
   的中位质量分 7.7-9.0、中位价值分 0.54-0.84(LLY 例外,价值分 0),最常见的拦截原因都是成交额过大,
   14 年里一次也没入选。META 前 6 年历史不足,NVDA 被波动过滤挡住,AMZN/AVGO 质量分不到 7。
4. **估值公式并没有把标普的收益拒之门外(表4)。** 每年最大 500 家里,价值分 ≥ 0.5 的股票平均占 53% 权重,
   贡献了 58% 的指数收益(组内市值加权 16.3%/年,价值分 0 的只有 10.3%);价值分在 2012-2025 从未
   达到 0.5 的股票只贡献约 4.5%,不可评分(历史 < 10 年等)的约 3.8%。在大盘股里"便宜"这一条 2012 年后
   并没有失效。
5. **预先设定的三个估值变体都没有改进(表5)。** 同一池子(质量 ≥ 7、一般分支、不加关注度过滤)取前 50:
   原公式 V0、多给增长 V1(全额历史增长,上限 10%)、用最新一年自由现金流 V2,2012-2025 一年 EW 超额
   -4.0%/-4.4%/-4.0%,VW -1.2%/-0.9%/-1.5%;只看质量不看估值(Q)EW -2.6%、VW -1.8%。
   5 年口径下 V0 的 VW 是 +5.1%/年(t 3.9,但窗口重叠、由少数大股票驱动,V1 +4.3%、V2 +1.0% 也没有更好)。
   **所以"增长上限太紧"不是主要问题,放松它不会让结果变好。** 事后诊断(不是预设变体,有拟合风险):
   最大 500 家里质量 ≥ 7 且价值分 ≥ 0.5,市值加权 1 年超额 +1.3%/年(t 1.7),等权 -0.9%。
6. **亏损股是怎么亏的(表1,2012-2021 入场,428 只次亏损,占 53%)**:估值没跟上市场 33%(盈利在增长,
   但市场给巨型股的估值涨得更多)、价值陷阱 18%、长期衰退 13%、盈利增长慢于标普 13%、周期顶部 11%、
   小盘个股 5%、数据错误 3%、其他 4%。入选股中位每股盈利增速 4.6%/年,标普 8.4%/年;估值变化两者
   几乎一样(+2.7% vs +2.6%/年)。**我们的问题是选到的公司增长慢,而不是买贵了或被杀估值。**
   2022-2025 更明显:入选股中位每股盈利 -2.7%/年,标普每年 +6% 到 +14%(AI 相关巨型股盈利暴增)。
7. **数据错误不是主因。** 被标记的数据问题(供应商数值与 SEC 不符且朝美化评分的方向、封闭式基金被当成公司评分
   (LEO、ECF、NXDT)、价格序列断裂)每年 0-3 只,对选股项的拖累约 0.1-0.2%/年。Knoll(KNL,2018)
   显示 -61%/年,实际是 2021 年 7 月被 Herman Miller 以 $11 现金 + 0.32 股收购,之后 EODHD 的 KNL 价格属于
   别的证券(网上核实)。这种退市后代码重用会把收益算错,需要修。
8. **巴菲特自己 2011-2025 的新建仓也一样难(表6)。** 2011-2021 年的 75 笔美国新建仓,从季末起算的年化
   超额平均 -7.2%/年(按权重 -11.9%),只有 31% 跑赢 SPY:IBM(长期衰退)、航空股(周期顶部,2020 疫情)、
   卡夫亨氏(盈利下滑)、Teva、Liberty 系、石油公司。我们的打分当时给高分(质量 ≥ 7 且价值 ≥ 0.5)的
   20 笔平均 -2.9%/年,其余 55 笔 -8.7%/年;AAPL 2016(质量 7.9、价值 1.0,P/E 9.7)是最大的赢家,
   5 年超额 +20.7%/年,其中估值重估 +31.9%/年。这与长期数据一致:伯克希尔六因子 alpha 2012 年后约 -0.5%/年,
   "质量 + 便宜"2012-2026 是 1963 年以来最差的一段(data/long_history/summary.md)。

**回答用户的问题:** 巴菲特式的"好公司 + 合理价格"在 2012 年后确实处于逆风期——伯克希尔自己的新买入和学术上的
质量+价值组合都落后;但这个逆风只解释了我们落后的一小部分(价值风格项约 -0.1% 到 -0.5%/年)。
我们落后 SPY 的主要原因是**设计选择**:关注度过滤把我们锁在小盘股里、等权、波动过滤在崩盘后清空名单;
在同类股票里比,我们的选股是中性略正的。最有价值的大盘复利股(AAPL、MSFT、GOOGL、MA、V、UNH)
我们的打分其实是认可的,只是规则不让买。

## 改进建议(每条都是要检验的假设,不是拟合出来的结论)

- **H1 去掉成交额上限,把大盘股放回来。** 假设:质量 ≥ 7 且价值分 ≥ 0.5 的大盘股能跟上或小幅跑赢 SPY。检验:
  以 1999-2011 为样本外(注意幸存者偏差)、2012+ 为主样本,固定规则不再调参;看上面那个事后诊断能否在
  1999-2011 和逐年稳定性上站住(目前 1999-2011 VW +1.8%/年,t 0.7)。
- **H2 用买入持有/年度再平衡组合收益报告结果**,不再用各股年化收益平均(后者系统性放大落后幅度约 3 个百分点/年)。
- **H3 波动过滤改为排序或仓位上限,而不是硬门槛。** 假设:崩盘后(2009、2020)不清空名单能拿到反弹。
  只能检验 2 个事件,证据会很弱,先把它当风险控制问题而非 alpha 来源。
- **H4 价值陷阱/长期衰退的预警**:亏损股里 (a)+(c) 占 31-42%。假设:入场前 5 年每股收入下滑、或最新利润率
  显著高于 10 年均值(周期股)的公司应降权。检验时阈值事先写死(例如每股收入 5 年增速 < 0),
  在 1999-2011 和 2012+ 分别报告。
- **H5 数据卫生**:排除名称为基金的证券(封闭式基金被当公司评分),检测退市后代码重用的价格断裂,
  对 `data_quality_issues` 里朝美化方向的错误用 SEC 值替换。预期影响小(约 0.1-0.2%/年),但没有成本。
- **不建议**:放宽 5% 增长上限或改用最新一年现金流(V1、V2 都没有改进);单纯"只看质量"也没有改进。
  2012 年后的样本只有约 14 个独立年份、2-3 个独立的 5 年窗口,任何在这段时间里调出来的参数都要怀疑。

## 网上核实过的个案

- Knoll(KNL):2021-07-19 被 Herman Miller 以每股 $11 现金 + 0.32 股收购(SEC 8-K / Herman Miller 新闻稿)。
  我们的价格数据在收购后接上了别的证券,-61%/年是数据错误。
- Harte Hanks(HHS,2014/2015 入选):2015 年收入 $4.44 亿(2014 年 $4.99 亿),客户削减直邮量,
  2015 年商誉减值 $2.1 亿,2016 年收入再降 9%(10-K)。分类为 (a) 长期衰退 正确。
- Helen of Troy(HELE,2020 入选,-46%/年):2025 年关税冲击、多次下调指引、CEO 更换(新闻)。
  机械分类为 (c) 价值陷阱;更准确地说是"便宜的消费品公司盈利下滑",与分类一致。
- 其余名字的原因是按规则从数字判定的,没有逐一核实;规则是机械的,个别会分错(例如周期性和长期衰退的边界)。
"""


if __name__ == "__main__":
    main()

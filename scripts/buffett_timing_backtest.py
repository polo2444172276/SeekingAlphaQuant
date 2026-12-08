"""Event-driven backtest: buy quality firms when they are cheap / in trouble, then hold for years.

Question: Buffett and Munger don't rebalance once a year; they buy great businesses when the price
is low and hold. Given the same pool of point-in-time quality firms (our Buffett quality score,
seekingalpha_quant/scoring/buffett.py), does *when* you buy add value over buying the same firms
at random dates, over the mechanical 30-April rebalance (scripts/buffett_screen_backtest.py), and
over SPY?

Method
  Panel (stage 1, one row per US common stock and calendar month-end t, 1990 on):
  * statements: the yearly statements filed before t (EODHD filing_date, else fiscal year end + 90
    days; same rule as buffett_screen_backtest.py). Quality = bf.score(..., min_years=10) with the
    v2 financial rules; it only uses statements, so it is computed once per filing and carried to
    later months. Valuation inputs come from the latest fiscal year (net income, EBIT = operating
    income, FCF, owner earnings = FCF - SBC averaged over up to 5 years, net debt).
  * market cap: close on the last trading day <= t (at most 10 days old) on the split-restated share
    basis x the latest share count filed before t (buffett_screen_backtest.py's split rule; firms
    without EODHD share counts use the cached SEC XBRL counts in --sec-cache).
  * valuations: earnings yield ey = NI / mcap (P/E inverted so losses rank as expensive), EBIT/EV,
    owner-earnings yield (owner earnings / EV), FCF yield; our value score recomputed with the
    month's market cap and 10-year yield (general and cyclical branches).
  * own-history ranks: for ey, EBIT/EV and owner yield, the share of the firm's own previous 120
    month-ends (t-120 ... t-1; at least 60 needed) with a lower yield. 0.8 = cheaper than 80% of
    its own past decade ("bottom 20% of its P/E range"). Only past months are used.
  * prices (EODHD adjusted close): drawdown from the trailing 252-day and 756-day high, 12-month
    return, 12-1 month momentum, ratio to the 200-day average, 14-day RSI, distance to the 52-week
    low, 60-day median dollar volume (one symbol per CIK and month: the most traded).
  * forward returns, entry at the close of the first trading day after t: hold 3, 5, 10 years, to
    the end of the data ("today"), or until the firm's ey rank falls to <= 0.2 (P/E back in its own
    top 20%, positive earnings, checked at later month-ends, exit the next day; capped at 10
    years). Staged entry: three equal tranches at t, t+3 and t+6 months (money waits in SPY), same
    exit as the lump sum. Dividend-adjusted closes; a stock that stops trading is valued at its
    last close and the proceeds go into SPY (the existing convention: optimistic, since
    bankruptcies usually end below the last print). Excess = annualised stock return - annualised
    SPY total return over the same dates.
  * daily drops: every day with an adjusted-close fall of >= 10%, entry 1, 5 or 21 trading days
    later, linked to the panel row of the previous month-end (so eligibility uses only data from
    before the drop).

  Universe (each month, as in buffett_screen_backtest.py): Type Common Stock, US address, USD
  statements, scored (status ok, 10 years of statements), market cap >= $100m in 2025 dollars
  (deflated 2.5%/yr), sanity filter (raw close >= $1, mcap 1%-100x total assets, < $4.5tn), one
  symbol per CIK. Pool = universe with quality >= 7 (also >= 8), general and cyclical branches.
  Banks and insurers are excluded: their v2 quality score shows no return signal in the screen
  backtest and their valuation metrics (EBIT/EV, owner earnings) don't apply.

  Triggers (parameter grid fixed before any result was looked at; all variants are reported):
    a  own-history cheapness: ey / EBIT-EV / owner-yield rank >= 0.5 (below own median, ey only),
       >= 0.67, 0.8, 0.9 (bottom 33 / 20 / 10% of own valuation range)
    b  drawdown >= 20/30/40/50% from the 52-week high, and >= 30% from the 3-year high, while
       fundamentals hold up: latest-year revenue down <= 10%, latest-year ROIC >= 10% (quality >= 7
       holds by construction); b_dd52_30_nofund drops the fundamentals test
    c  market panic: SPY >= 10/20/30% below its running high at t; buy the 20 pool firms with the
       highest quality + value score that month
    d  absolute value: value score >= 0.8; earnings yield >= 2x the 10-year Treasury yield
    e  yield spread: EBIT/EV, FCF yield in the top decile of the whole universe that month
    f  fundamentals beat price: 12-month return <= -20% while EPS (or FCF per share) rose in the
       latest fiscal year (and is positive)
    g  bad-news dip: a single-day fall >= 10%; entry 1 day, 1 week or 1 month after it
    h  insider buying: skipped. The local insider cache (scratchpad insider_tx) only covers
       2023-2026 for ~640 current firms, too thin and survivor-only.
    i  buyback + cheap: share count falling >= 2%/yr over 3 fiscal years and ey rank >= 0.5
    j  technical: >= 10/20% below the 200-day average; RSI(14) < 30; within 10% of the 52-week low;
       vs momentum: above the 200-day average with positive 12-1 momentum; 12-1 momentum > 20%
    k  market valuation: the pool firm while the Shiller CAPE (previous month; extended past
       Shiller's last month with SPY's price) is below its trailing 20-year median, or while the
       CAPE earnings yield minus the 10-year yield is above its trailing 20-year median. Also as a
       portfolio switch (pool vs SPY / cash) in portfolio_timing.csv.
    l  staged buying: every trigger is also evaluated with the 3-tranche entry (columns *_staged)
    m  combined rank each month in the pool: value score + 52-week drawdown + ey own-history rank
       (percentile ranks summed), top 10 / top 25
    combos: a_ey_p20 & b_dd52_30; panic 20% & ey rank >= 0.8; b_dd52_30 & value >= 0.8;
       any of a_ey_p20 / b_dd52_30 / c_panic_20 / d_value_08
  Events: each firm's first trigger, then a cool-down of 3 years (N = 3, the shortest holding
  period) before it can trigger again. Entry months 1999-01 to the last month-end.

  Controls: (i) firm-matched random dates: every event's firm bought at a month drawn at random
  from the months it was in the same pool in the same sample period (200 draws); the difference
  trigger - random is meant to isolate timing from firm selection. It has two biases: market era
  (random months fall in better or worse years for the whole market of small / mid caps) and
  conditioning on the future (a firm that becomes cheap or falls 30% at some point in the period
  had worse returns from the months before that fall, which the random draws include). So it is
  also reported net of era (`timing_adj`: every return minus the pool's mean for its own month),
  and data/timing_backtest/random_control_before_after.csv splits the random months into before and
  after the event. (ii) the whole pool bought in the same month as the event (no future
  information; the cleanest test of "does the trigger beat buying the quality pool now"), every 30
  April (the mechanical rebalance) and every month; (iii) SPY (excess = 0).

  Samples: 2012-2018 entries are the main sample, 2019+ the holdout (5-year returns only exist for
  entries to late 2021, 3-year to late 2023). 1999-2011 entries suffer survivorship bias: the
  EODHD dump only holds firms delisted from about 2009 on, so losers that died before are missing.
  t-stats cluster by entry year (events overlap and bunch in crashes).

  Portfolio: a monthly-rebalanced equal-weight portfolio of all positions currently held (5-year
  hold; month-end to month-end returns, a delisted position earns SPY; no positions = SPY), from
  2012-01 with entries from 2012 on.

Usage
  python scripts/buffett_timing_backtest.py --fund-dir DIR --eod-dir DIR --spy SPY.json \
      --ten-year us10y_monthly.json --shiller ie_data.xls [--sec-cache DIR] [--work DIR] \
      [--workers 4] [--reuse-panel]
  inputs as buffett_screen_backtest.py (fundamentals parts, daily prices, SPY, 10-year yield);
  --shiller is Shiller's ie_data.xls (CAPE); --sec-cache the SEC share-count cache that
  buffett_screen_backtest.py builds (WORK/sec_shares). Stage 1 writes WORK/timing_panel.parquet
  (~1M rows) and WORK/timing_drops.parquet; --reuse-panel reruns only the analysis.
Writes data/timing_backtest/*.csv and summary.md (the hand-written reading of the results, FINDINGS
below, goes at the top of summary.md: update it after a rerun changes the numbers).
"""
import argparse
import datetime as dt
import glob
import json
import math
import statistics as st
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from seekingalpha_quant.scoring import buffett as bf  # noqa: E402
import buffett_screen_backtest as sb  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = ROOT / "data" / "timing_backtest"
FIRST_ME = dt.date(1990, 1, 31)
FIRST_ENTRY = "1999-01"
HORIZONS = (3, 5, 10)
COOLDOWN_M = 36
N_RANDOM = 200
SEED = 20261208
PRICES, SPY, TEN, SEC_SHARES, CFG = {}, None, None, {}, {}


# ---------------------------------------------------------------- stage 1: panel
def month_ends(last_day):
    out, y, m = [], FIRST_ME.year, FIRST_ME.month
    while True:
        d = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
        if sb.day(d) > last_day:
            return np.array(out)
        out.append(sb.day(d))
        y, m = y + (m == 12), m % 12 + 1


def spy_at(t):
    t = np.asarray(t)
    i = np.searchsorted(SPY[0], t, side="right") - 1
    return np.where(i >= 0, SPY[1][np.maximum(i, 0)], np.nan)


def ten_at(t):
    i = np.maximum(np.searchsorted(TEN[0], np.asarray(t), side="right") - 1, 0)
    return TEN[1][i] / 100


def states(g, fin):
    """One record per filing: the fundamentals a reader had once that fiscal year was out."""
    inc = ((fin.get("Income_Statement") or {}).get("yearly") or {})
    av = sorted({sb.available(e, d, 90) for d, e in inc.items() if d >= "1980"})
    out = []
    for A in av:
        view = sb.pit_view(fin, A + dt.timedelta(days=1))
        d = {"General": g, "yearly": view, "MarketCapitalization": 1.0}
        try:
            s = bf.series(d, 1)
        except (TypeError, ValueError, ZeroDivisionError):
            s = None
        if s is None:
            continue
        r = {"avail": sb.day(A), "n_years": len(s["dates"]), "latest_fy": s["dates"][0], "currency": s["currency"],
             "status": None, "branch": None, "quality": np.nan, "cagr": np.nan, "c7": np.nan}
        if len(s["dates"]) >= 10:
            try:
                res = bf.score(d, 0.04, None, min_years=10)
            except (ZeroDivisionError, st.StatisticsError, TypeError, ValueError, OverflowError):
                res = {"status": "error"}
            r.update(status=res.get("status"), branch=res.get("branch"),
                     quality=res.get("quality_score", np.nan),
                     cagr=res.get("owner_ps_cagr") if res.get("owner_ps_cagr") is not None else np.nan,
                     c7=res.get("C7_cycle_position", np.nan))
        n = len(s["dates"])
        cap = s["eq"][0] - s["intang"][0] + s["debt"][0] - s["cash"][0]
        if cap <= 0:
            cap = s["eq"][0] + s["debt"][0] - s["cash"][0]
        sh = s["sh"]
        r.update(ni0=s["ni"][0], ni1=s["ni"][1] if n > 1 else np.nan, op0=s["op"][0],
                 rev0=s["rev"][0], rev1=s["rev"][1] if n > 1 else np.nan,
                 fcf0=s["fcf"][0], fcf1=s["fcf"][1] if n > 1 else np.nan,
                 owner5=float(np.mean(s["owner"][:5])), owner_all=float(np.mean(s["owner"])),
                 net_debt=s["debt"][0] - s["cash"][0], assets=s["assets"][0],
                 roic0=s["op"][0] / cap if cap > 0 else np.nan,
                 sh0=sh[0] if sh[0] > 0 else np.nan, sh1=sh[1] if n > 1 and sh[1] > 0 else np.nan,
                 sh3=sh[3] if n > 3 and sh[3] > 0 else np.nan)
        out.append(r)
    return out


def own_rank(x, valid_min=60, window=120):
    """Share of the previous `window` values (non-NaN, >= valid_min of them) below x[m]."""
    out = np.full(len(x), np.nan)
    for m in range(len(x)):
        if not np.isfinite(x[m]):
            continue
        past = x[max(m - window, 0):m]
        past = past[np.isfinite(past)]
        if len(past) >= valid_min:
            out[m] = (past < x[m]).mean()
    return out


def rsi(adj, n=14):
    d = np.diff(adj, prepend=adj[0])
    up = pd.Series(np.maximum(d, 0)).rolling(n).mean().values
    dn = pd.Series(np.maximum(-d, 0)).rolling(n).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100 - 100 / (1 + up / dn)


def fwd(dates, adj, e, tgt):
    """Gross stock and SPY returns from entry index e to target day tgt (delisted -> SPY)."""
    k = np.searchsorted(dates, tgt, side="right") - 1
    g = adj[k] / adj[e]
    dl = dates[-1] < tgt - 10
    g = np.where(dl, g * spy_at(tgt) / spy_at(dates[k]), g)
    return g, spy_at(tgt) / spy_at(dates[e]), dl


def process(sym, fund):
    g = fund.get("General") or {}
    fin = fund.get("Financials") or {}
    P = PRICES.get(sym)
    if P is None or not fin or g.get("Type") != "Common Stock":
        return None
    dates, close, adj, vol = P
    if len(dates) < 260:
        return None
    S = states(g, fin)
    if not S or not any(np.isfinite(s["quality"]) for s in S):
        return None
    sdf = pd.DataFrame(S)
    pts = sb.share_points(fin)
    splits = sb.classify_splits(sb.detect_splits(close, adj), dates, pts)
    rclose = sb.split_basis_close(close, splits)
    sclose = sb.split_basis_close(close, splits, ("restated", "as_reported"))
    ME = CFG["me"]
    ME = ME[(ME >= dates[0]) & (ME <= dates[-1] + 31)]
    i = np.searchsorted(dates, ME, side="right") - 1
    ok = (i >= 0) & (ME - dates[np.maximum(i, 0)] <= 10)
    ME, i = ME[ok], i[ok]
    if not len(ME):
        return None
    n = len(ME)
    # state in force: filed strictly before t
    k = np.searchsorted(sdf["avail"].values, ME, side="left") - 1
    has = k >= 0
    ME, i, k = ME[has], i[has], k[has]
    n = len(ME)
    if not n:
        return None
    st_ = sdf.iloc[k].reset_index(drop=True)
    # shares: latest point (by period) available before t
    shares = np.full(n, np.nan)
    sdate = np.full(n, -1)
    if pts:
        per = np.array([sb.day(p[0]) for p in pts])
        av = np.array([sb.day(p[1]) for p in pts])
        sv = np.array([p[2] for p in pts])
        for m in range(n):
            msk = av < ME[m]
            if msk.any():
                j = np.flatnonzero(msk)[np.argmax(per[msk])]
                shares[m], sdate[m] = sv[j], per[j]
        mult = np.ones(n)
        for j, r, kind in splits:
            if kind == "as_reported":
                mult *= np.where((sdate < dates[j]) & (dates[j] <= dates[i]), r, 1.0)
        mcap = rclose[i] * shares * mult
    else:
        sec = SEC_SHARES.get(int(g.get("CIK") or 0)) or []
        mcap = np.full(n, np.nan)
        for m in range(n):
            T = dt.date(1970, 1, 1) + dt.timedelta(days=int(ME[m]))
            c = [x for x in sec if x[1] < T and x[0] >= T - dt.timedelta(days=400)]
            if c:
                end, _, sh = max(c)
                kk = 1.0
                for j, r, kind in splits:
                    if sb.day(end) < dates[j] <= dates[i[m]]:
                        kk *= r
                mcap[m] = close[i[m]] * sh * kk
    ty = ten_at(ME)
    o = pd.DataFrame({"me": ME, "i": i})
    for c in ("n_years", "status", "branch", "quality", "currency", "latest_fy", "avail", "ni0", "op0", "rev0",
              "rev1", "fcf0", "roic0", "assets", "net_debt"):
        o[c] = st_[c].values
    o["mcap"] = mcap
    o["close"] = close[i]
    o["ty"] = ty
    ev = mcap + st_["net_debt"].values
    o["ey"] = st_["ni0"].values / mcap
    o["ebit_ev"] = np.where(ev > 0, st_["op0"].values / ev, np.nan)
    o["oy"] = np.where(ev > 0, st_["owner5"].values / ev, np.nan)
    o["fcf_y"] = st_["fcf0"].values / mcap
    gr = np.clip(0.5 * np.nan_to_num(st_["cagr"].values.astype(float)), -0.05, 0.05)
    ramp_up = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)  # noqa: E731
    vg = np.where(np.isfinite(o["oy"]), ramp_up(o["oy"] + gr, ty, 0.10), 0.0)
    noy = np.where(ev > 0, st_["owner_all"].values / ev, np.nan)
    vc = 0.7 * np.where(np.isfinite(noy), ramp_up(noy, 0.03, ty + 0.02), 0.0) + \
        0.3 * np.nan_to_num(st_["c7"].values.astype(float))
    o["value"] = np.where(o["branch"] == "general", vg, np.where(o["branch"] == "cyclical", vc, np.nan))
    o["eps_up"] = (st_["ni0"].values / st_["sh0"].values > st_["ni1"].values / st_["sh1"].values) & (st_["ni0"].values > 0)
    o["fcfps_up"] = (st_["fcf0"].values / st_["sh0"].values > st_["fcf1"].values / st_["sh1"].values) & (st_["fcf0"].values > 0)
    o["sh_chg3"] = (st_["sh0"].values / st_["sh3"].values) ** (1 / 3) - 1
    for c in ("ey", "ebit_ev", "oy"):
        o[c + "_rank"] = own_rank(o[c].values.astype(float))
    # prices
    a = pd.Series(adj)
    hi252 = a.rolling(252, min_periods=200).max().values
    hi756 = a.rolling(756, min_periods=600).max().values
    lo252 = a.rolling(252, min_periods=200).min().values
    ma200 = a.rolling(200).mean().values
    rs = rsi(adj)
    o["dd52"] = adj[i] / hi252[i] - 1
    o["dd3y"] = adj[i] / hi756[i] - 1
    o["near_lo52"] = adj[i] / lo252[i] - 1
    o["ma200"] = adj[i] / ma200[i] - 1
    o["rsi"] = rs[i]
    o["r12"] = np.where(i >= 252, adj[i] / adj[np.maximum(i - 252, 0)] - 1, np.nan)
    o["mom12_1"] = np.where(i >= 252, adj[np.maximum(i - 21, 0)] / adj[np.maximum(i - 252, 0)] - 1, np.nan)
    o["adv"] = [float(np.median(sclose[max(x - 59, 0):x + 1] * vol[max(x - 59, 0):x + 1])) for x in i]
    # forward returns from the next trading day
    data_end = CFG["data_end"]
    e = i + 1
    has_e = (e < len(dates))
    e = np.minimum(e, len(dates) - 1)
    has_e &= (dates[e] - ME <= 10)
    o["entry"] = np.where(has_e, dates[e], -1)
    mnum = np.array([(dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).year * 12 +
                     (dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).month for x in ME])
    for h in HORIZONS:
        tgt = ME + int(round(365.25 * h))
        okh = has_e & (tgt <= data_end)
        gs, gm, dl = fwd(dates, adj, e, tgt)
        o[f"x{h}"] = np.where(okh, gs ** (1 / h) - gm ** (1 / h), np.nan)
        o[f"dl{h}"] = np.where(okh, dl, False)
        # staged: tranches at t, t+3m, t+6m (cash waits in SPY), same exit
        tr = []
        for lag in (0, 3, 6):
            mi = np.arange(n) + lag
            idx = np.minimum(mi, n - 1)
            # tranche entry date: entry of the row `lag` months later if that row exists and is priced
            ent = np.where((mi < n) & (mnum[idx] - mnum == lag), o["entry"].values[idx], -1)
            ent = np.where((mi < n) & (ent > 0) & (ent < tgt), ent, -1)
            ee = np.searchsorted(dates, np.maximum(ent, 0), side="left")
            ee = np.minimum(ee, len(dates) - 1)
            gs_k, _, _ = fwd(dates, adj, ee, tgt)
            wait = spy_at(np.where(ent > 0, ent, tgt)) / spy_at(dates[e])
            tr.append(np.where(ent > 0, wait * gs_k, gm))     # a tranche never bought stays in SPY
        gst = np.mean(tr, axis=0)
        if h in (3, 5):
            o[f"x{h}_staged"] = np.where(okh, gst ** (1 / h) - gm ** (1 / h), np.nan)
    # to today
    yrs = (data_end - dates[e]) / 365.25
    gs, gm, _ = fwd(dates, adj, e, np.full(n, data_end))
    o["xtoday"] = np.where(has_e & (yrs >= 0.5), gs ** (1 / yrs) - gm ** (1 / yrs), np.nan)
    o["yrs_today"] = yrs
    # valuation exit: first later month-end (<= 120 months) with ey rank <= 0.2 and positive earnings
    exp_ = ((o["ey_rank"] <= 0.2) & (o["ey"] > 0)).values
    nxt = np.full(n, -1)
    last = -1
    for m in range(n - 1, -1, -1):
        nxt[m] = last
        if exp_[m]:
            last = m
    tgt10 = ME + 3653
    ex_day = np.where((nxt >= 0) & (ME[np.maximum(nxt, 0)] <= tgt10), ME[np.maximum(nxt, 0)], -1)
    ex_e = np.minimum(np.searchsorted(dates, ex_day, side="right"), len(dates) - 1)   # next trading day
    exit_day = np.where(ex_day > 0, dates[ex_e], np.minimum(tgt10, data_end))
    gs, gm, _ = fwd(dates, adj, e, exit_day)
    yrs = (exit_day - dates[e]) / 365.25
    o["xval"] = np.where(has_e & (yrs >= 0.25), gs ** (1 / yrs) - gm ** (1 / yrs), np.nan)
    o["yrs_val"] = yrs
    o["val_exit_hit"] = ex_day > 0
    o["val_open"] = (ex_day <= 0) & (tgt10 > data_end)     # neither exit nor 10 years yet: held to today
    # 1-month forward (month-end to month-end) for the portfolio
    nxt_me = np.array([CFG["me"][min(np.searchsorted(CFG["me"], x) + 1, len(CFG["me"]) - 1)] for x in ME])
    gs, gm, _ = fwd(dates, adj, i, nxt_me)
    o["r1m"] = np.where((nxt_me <= data_end) & (nxt_me > ME), gs - 1, np.nan)
    o["symbol"] = sym
    o["cik"] = g.get("CIK")
    o["name"] = g.get("Name")
    o["us_address"] = sb.us_address(g)
    o["industry"] = g.get("Industry")
    # keep months from the first quality score on (earlier months only fed the own-history ranks)
    first_q = np.flatnonzero(np.isfinite(o["quality"].values.astype(float)))
    o = o.iloc[first_q[0]:] if len(first_q) else o.iloc[0:0]
    # daily drops >= 10% (entries 1, 5, 21 trading days later)
    r1 = adj[1:] / adj[:-1] - 1
    dj = np.flatnonzero(r1 <= -0.10) + 1
    dj = dj[dates[dj] >= sb.day(dt.date(1999, 1, 1))]
    drops = []
    if len(dj):
        prev_me = CFG["me"][np.searchsorted(CFG["me"], dates[dj], side="left") - 1]
        for lag in (1, 5, 21):
            ee = dj + lag
            okl = ee < len(dates)
            ee = np.minimum(ee, len(dates) - 1)
            row = {"symbol": sym, "drop_day": dates[dj], "drop": r1[dj - 1], "me": prev_me, "lag": lag,
                   "entry": np.where(okl, dates[ee], -1)}
            for h in (3, 5):
                tgt = dates[ee] + int(round(365.25 * h))
                gs, gm, _ = fwd(dates, adj, ee, tgt)
                row[f"x{h}"] = np.where(okl & (tgt <= data_end), gs ** (1 / h) - gm ** (1 / h), np.nan)
            drops.append(pd.DataFrame(row))
    return o.drop(columns=["i"]), (pd.concat(drops) if drops else None)


def run_part(path):
    t = pq.read_table(path, columns=["symbol", "json"])
    rows, drops = [], []
    for sym, js in zip(t.column("symbol").to_pylist(), t.column("json").to_pylist()):
        if sym not in CFG["keep"] or CFG["keep"][sym] != path or sym not in PRICES:
            continue
        try:
            fund = json.loads(js)
        except (TypeError, ValueError):
            continue
        try:
            r = process(sym, fund)
        except Exception as ex:   # one bad vendor file must not stop the run
            print(f"  {sym}: {type(ex).__name__}: {ex}", flush=True)
            continue
        if r is not None:
            rows.append(r[0])
            if r[1] is not None:
                drops.append(r[1])
    return (pd.concat(rows) if rows else None), (pd.concat(drops) if drops else None)


def build_panel(a):
    global PRICES, SPY, TEN
    files = sorted(glob.glob(str(Path(a.fund_dir) / "*.parquet")))
    keep, when = {}, {}
    for f in files:
        t = pq.read_table(f, columns=["symbol", "fetched_at"])
        for s, w in zip(t.column("symbol").to_pylist(), t.column("fetched_at").to_pylist()):
            if s not in when or (w or "") > when[s]:
                keep[s], when[s] = f, w or ""
    if a.only:
        keep = {s: f for s, f in keep.items() if s in set(a.only.split(","))}
        files = sorted(set(keep.values()))
    t0 = time.time()
    PRICES = sb.load_prices(a.eod_dir, keep.keys())
    print(f"{len(keep)} symbols, prices for {len(PRICES)} in {time.time() - t0:.0f}s", flush=True)
    SPY = sb.load_series(a.spy, "adjusted_close")
    TEN = sb.load_series(a.ten_year, "close")
    data_end = int(SPY[0][-1])
    if a.sec_cache:
        for p in Path(a.sec_cache).glob("*.json"):
            SEC_SHARES[int(p.stem)] = sorted((sb.d_(e), sb.d_(f), v) for e, f, v in json.loads(p.read_text()) if v > 0)
    CFG.update(keep=keep, data_end=data_end, me=month_ends(data_end))
    rows, drops = [], []
    t0 = time.time()
    with Pool(a.workers) as pool:
        for n, (r, d) in enumerate(pool.imap_unordered(run_part, files), 1):
            if r is not None:
                rows.append(r)
            if d is not None:
                drops.append(d)
            if n % 10 == 0:
                print(f"  {n}/{len(files)} parts, {sum(len(x) for x in rows)} rows, {time.time() - t0:.0f}s",
                      flush=True)
    return pd.concat(rows, ignore_index=True), pd.concat(drops, ignore_index=True)



# ---------------------------------------------------------------- stage 2: analysis
FINDINGS = '''Script: `scripts/buffett_timing_backtest.py` (method in its docstring). This reading of the
2026-12-08 run is kept in the script (`FINDINGS`): update it when a rerun changes the numbers.

Question: Buffett buys great businesses when they are cheap or in trouble and holds them. Take the
same point-in-time quality pool as `data/screen_backtest/` (quality >= 7, general + cyclical
branches, banks and insurers excluded, US, >= $100m real market cap, one symbol per CIK). Buy each
firm only when a "buy low" trigger fires, then hold 3 / 5 / 10 years. Does that beat (i) the same
firms bought at other dates, (ii) the pool bought mechanically, (iii) SPY? There are 43 trigger
variants (the grid was fixed in the code before the first run; all are reported), 2 quality
cut-offs and 7 exit rules. The numbers below are for quality >= 7 and a 5-year hold, as annualised
excess return vs SPY total return, unless stated otherwise.

## Verdict

- **No trigger beats SPY in the clean period.** In the main sample (entries 2012-2018) all 43
  variants have a negative mean excess. The best are `k_cape_cheap` -2.4%, `j_momentum` -2.6% and
  `d_ey_2x_ty` -3.2%; the worst are `b_dd52_50` -11.5% and `e_ebitev_top10` -9.4%. Hit rates are
  20-45%. In the holdout (2019+, 5-year windows from 2019-2021) every variant is between -4.2% and
  -8.8%. The quality pool itself trails SPY by 3.1%/yr (2012-2018) and 7.4% (2019+), so the bar is
  the cap-weighted mega-cap run, as in the screen backtest.
- **Timing does not beat buying the same pool on the same date.** The cleanest control is the whole
  pool bought in the same month: it uses no future information. Against it, 39 of 40 variants fall
  short in the main sample; the exception is `j_momentum` at +0.2%. Cheap-vs-own-history triggers
  are -0.6% to -2.5%, 52-week drawdowns -1.2% to -7.8%, top-decile EBIT/EV -6.3% (t -5.5) and the
  combined-score top 10 -4.9% (t -3.8). In the holdout the variants scatter around zero (-2.3% to
  +1.9%, none with |t| > 1.5). The pool bought every 30 April (-2.8%) does as well as or better than
  any trigger in 2012-2018.
- **Against the same firms at random dates, triggers look better, but the gain is an artefact of
  the control.** Bought at the trigger date, firms beat the same firms at random dates of the same
  period by +1 to +4%/yr (`a_ey_p20` +1.5%, `b_dd52_30` +1.1%, `m_combo_top10` +4.1%), with t of 2-4
  once each return is netted against its month's pool. The problem is that this control includes
  the months *before* the firm became cheap. A firm that will fall 30%, or become cheap, later in the
  period must have done badly from those earlier months. `random_control_before_after.csv` splits
  the random months into before and after the event (net of the month's pool, entries 2012+):

  | trigger | before | at the trigger | after |
  |---|---|---|---|
  | `a_ey_p20` | -3.3% | -0.8% | -1.3% |
  | `b_dd52_30` | -4.5% | -1.8% | -2.3% |
  | `m_combo_top10` | -8.7% | -3.5% | -3.8% |

  **The trigger month beats the later months by only -1.5 to +0.8%/yr** for every value and
  drawdown trigger (most +0.1 to +0.5%), about what momentum gets (+0.5%). The apparent timing gain only says "don't buy
  before the fall", which nobody could have known at the time.
- **The firms that get cheap are the weaker firms.** The event minus same-month pool gap is negative
  mostly because of *which* firms trigger, not when. In 2012-2018, firms that hit their own
  bottom-20% P/E, fell 30% or reached the top EBIT/EV decile then trailed the pool by 1-6%/yr over the
  next 5 years. Within a quality pool, cheapness is a weak sign of trouble ahead, not of a bargain.
  The worst cases are classic value traps (`worst_cases_q7_5y.csv`): Iconix 2015 (-89%/yr vs SPY),
  iRobot 2021 (-91%), Bed Bath & Beyond 2018-2021, Waddell & Reed, Knoll, Harte Hanks and Fossil. All
  had a high quality score and a value score of 1.0 on the statements; then the business eroded.
- **Market panics (c) don't help in the clean period.** SPY never fell 20% from 2012 through 2019, so
  the 20% trigger fires only in 2001-02, 2008-09, 2020 and 2022 (142 events in all). The 20 picks of
  2020 lost 7.5%/yr vs SPY over 5 years (-2% vs the pool). Over 1999+ the panic triggers beat the
  same-month pool by just +0.6% to +1.1% (t < 1.5, 4-5 episodes), and those gains come from 2002 and
  2009, which have survivorship bias.
- **Market-valuation timing (k):** as an event trigger it is about 0 vs the pool. As a portfolio
  switch, "pool when CAPE < its 20-year median, else SPY" made 14.4%/yr in 2012-2026, against 14.2%
  for SPY and 13.3% for the always-invested pool, with SPY's drawdown. That is mostly "hold SPY when
  the market is expensive". The cash version made 4.8%/yr: sitting out expensive markets was very
  costly. Since 1999 the CAPE switch (9.8%) lost to the plain pool (12.7%).
- **Staged buying (l)** moves results by 0.2-0.5%/yr; it spreads the entry and doesn't change any
  conclusion.
- **Momentum (j) is the only family that matches the pool.** `j_momentum` (above the 200-day average,
  positive 12-1 momentum) is +0.2% vs the same-month pool and `j_strong_momentum` -0.2%. Buying
  quality on weakness did worse than buying it on strength in 2012-2018: 20% below the 200-day
  average -4.9%, near the 52-week low -0.8%, RSI < 30 -0.7%. In the holdout the gaps are small.
- **The best results, read generously:** `i_buyback_cheap` (falling share count and P/E below its own
  median) and `d_ey_2x_ty` / `d_value_08`. They are roughly level with the pool in 2012-2018 (-0.3%
  to -0.5%) and between -1.0% and +1.3% in the holdout. Over 1999+, `i_buyback_cheap` is +0.9% (t 1.8),
  `d_ey_2x_ty` +0.3% and `d_value_08` 0.0%. Their 5-year-hold portfolios are the best after the CAPE
  events (13.7-13.9% vs 13.3% for the pool and 14.2% for SPY). None is significant, and with ~90
  trigger x pool combinations and several horizons, a few results like these are expected by chance.
- **Exit rule:** selling when P/E is back in the firm's own top 20% helps the portfolio a little
  (`a_ey_p20` 12.7% -> 13.7%, `d_value_08` 13.7% -> 14.2%), but it helps the controls just as much
  (April-30 pool 13.6% -> 14.0%). Holding until today and 10-year holds give the same ranking as
  5 years.
- **Quality >= 8** gives the same picture: event minus same-month pool is -10.2% to +0.5% in the main
  sample and -2.0% to +2.3% in the holdout.

**Bottom line.** In this data, buying quality firms when they are cheap doesn't beat buying the same
quality pool at any time, and nothing beats SPY after 2011. Buffett's record of buying at troughs (AXP
1964, KO 1988, WFC 1990) rests on judging that the business is intact. That is qualitative work the
statements can't show: Iconix and Bed Bath & Beyond looked identical to KO on our scores. A
mechanical price or valuation trigger doesn't capture it.

## Multiple-testing caution

The run computed 43 trigger variants x 2 quality cut-offs x 7 return definitions x 5 periods
(`results_all.csv`). The grid (20/30/40/50% drawdown, 10/20/33% own-history percentiles, 10/20/30%
panic, ...) was fixed in the code before the first results were seen. Nothing was dropped or retuned
afterwards. The only changes were bug fixes that didn't touch the grid: the drop-event portfolio
start month, missing-CIK duplicates such as IRBT/IRBTQ, and suppressing t-stats with fewer than 5
clusters. With this many tests, a few results with |t| > 2 will appear by chance. Treat a variant as
real only if it beats the same-month pool in both the main sample *and* the holdout. None does.

## Limitations

1. **Survivorship before 2012:** EODHD holds only firms delisted from about 2009 on, so 1999-2011
   entries are survivors. Every trigger looks good there (+3 to +5%/yr vs SPY), and so does the plain
   pool. Use the 2012+ rows.
2. **The holdout is short:** 5-year windows exist only for 2019-2021 entries. That is 3 entry years,
   dominated by the 2020 crash and the 2022 bear market. Holdout t-stats cluster by entry month and
   are optimistic.
3. **Delistings** are valued at the last close with proceeds into SPY. That is optimistic for
   bankruptcies, which concentrate in the drawdown triggers (8-13% of events delist within 5 years).
4. **Raw vendor fundamentals** (EODHD; possibly restated; not cross-checked with SEC). Only annual
   statements are used, so valuations rest on the latest fiscal year, which can be up to ~15 months
   old. Industry and branch labels are today's.
5. **Overlap and clustering:** events bunch in sell-offs (2008, 2020, 2022, 2025). t-stats cluster by
   entry year, but with only 7 years in the main sample they are rough.
6. **The random-date control is biased toward the trigger** (it conditions on the future; see above).
   The same-month pool is the reliable control. The portfolio table's `random_dates_cagr` has the same
   bias.
7. **Not tested:** insider buying (h); the local cache covers only 2023-2026 for ~640 current firms.
   Shiller's CAPE ends in 2023-09; after that it is extended with SPY's price, holding earnings fixed.
   That reads too high in 2024-2026, but CAPE is far above its median either way.
8. **The portfolio simulation** uses month-end prices (entry at the trigger month-end close, not the
   next day) and equal weights across hundreds of names. It includes no trading costs.
9. **Market caps:** the split rule still gets some firms wrong. GE (1:8 reverse split plus spin-offs)
   comes out ~40% low.
'''

PERIODS = (("main 2012-2018", "2012-01", "2018-12"), ("holdout 2019+", "2019-01", "2100-12"),
           ("clean 2012+", "2012-01", "2100-12"), ("early 1999-2011 (survivorship)", "1999-01", "2011-12"),
           ("all 1999+", "1999-01", "2100-12"))
RET = ("x3", "x5", "x10", "xval", "xtoday", "x3_staged", "x5_staged")
KEY = ("a_ey_p20", "a_ebitev_p20", "b_dd52_30", "c_panic_20", "d_value_08", "e_ebitev_top10",
       "f_down20_eps_up", "g_drop10_1w", "i_buyback_cheap", "j_below_ma200_20", "j_momentum",
       "k_cape_cheap", "m_combo_top10", "any_abcd")


def floor_usd(year):
    return 100e6 / 1.025 ** (2025 - year)


def t_cluster(x, g):
    x = np.asarray(x, float)
    if len(x) < 3:
        return np.nan
    r = pd.Series(x - x.mean()).groupby(np.asarray(g)).sum()
    G = len(r)
    if G < 5:          # too few clusters for a usable standard error
        return np.nan
    se = math.sqrt((r ** 2).sum() * G / (G - 1)) / len(x)
    return x.mean() / se if se > 0 else np.nan


def load_cape(path, spy_close, ME):
    """Shiller CAPE by month-end, the previous month's value (known by t); after Shiller's last
    month: last CAPE x SPY price change (earnings held fixed)."""
    x = pd.read_excel(path, sheet_name="Data", header=7)
    x = x[pd.to_numeric(x["Date"], errors="coerce").notna()].copy()
    x["Date"] = x["Date"].astype(float)
    x["ym"] = x["Date"].map(lambda v: f"{int(v)}-{int(round((v % 1) * 100)):02d}")
    x["CAPE"] = pd.to_numeric(x["CAPE"], errors="coerce")
    c = x.dropna(subset=["CAPE"]).set_index("ym")["CAPE"]
    me = pd.Series(ME, index=[str(np.datetime64(int(d), "D"))[:7] for d in ME])
    sp = pd.Series(spy_close[1][np.searchsorted(spy_close[0], ME, side="right") - 1], index=me.index)
    cape = c.reindex(me.index)
    last = c.index.max()
    after = me.index > last
    if after.any() and last in sp.index:
        cape[after] = c[last] * sp[after] / sp[last]
    allc = pd.concat([c[c.index < me.index.min()], cape])
    allc = allc[~allc.index.duplicated()].sort_index()
    prev = allc.shift(1)                                   # decide at t with last month's CAPE
    med = prev.rolling(240, min_periods=120).median()       # trailing 20 years, past only
    return pd.DataFrame({"cape": prev, "cape_med20": med}).reindex(me.index)


def prepare(p, a):
    p = p.copy()
    p["ym"] = pd.to_datetime(p["me"], unit="D").dt.strftime("%Y-%m")
    p["year"] = p["ym"].str[:4].astype(int)
    p["mi"] = (p["year"] * 12 + p["ym"].str[5:].astype(int)).astype(int)
    # some delisted copies have no CIK (IRBTQ = IRBT): borrow it from a symbol with the same name
    name_cik = p.dropna(subset=["cik"]).drop_duplicates("name").set_index("name")["cik"]
    p["cik"] = p["cik"].fillna(p["name"].map(name_cik))
    p["firm"] = p["cik"].fillna(p["symbol"]).astype(str)
    assert (p["avail"] < p["me"]).all(), "statement filed after t"
    assert ((p["entry"] < 0) | (p["entry"] > p["me"])).all(), "entry not after t"
    sane = (p["close"] >= 1) & (p["mcap"] < 4.5e12) & (p["mcap"] / p["assets"]).between(0.01, 100)
    u = p[(p["status"] == "ok") & p["us_address"] & p["currency"].fillna("USD").eq("USD") & sane
          & (p["mcap"] >= p["year"].map(floor_usd)) & (p["ym"] >= FIRST_ENTRY)]
    u = u.sort_values("adv", ascending=False).drop_duplicates(["ym", "firm"])
    u = u.sort_values(["firm", "mi"]).reset_index(drop=True)
    # cross-sectional ranks inside the universe, same month only
    u["ebitev_xs"] = u.groupby("ym")["ebit_ev"].rank(pct=True)
    u["fcfy_xs"] = u.groupby("ym")["fcf_y"].rank(pct=True)
    # market state at t
    spy_d, spy_a = SPY
    run_max = np.maximum.accumulate(spy_a)
    j = np.searchsorted(spy_d, u["me"].values, side="right") - 1
    u["spy_dd"] = spy_a[j] / run_max[j] - 1
    cape = load_cape(a.shiller, sb.load_series(a.spy, "close"), CFG["me"])
    u["cape"] = u["ym"].map(cape["cape"])
    u["cape_cheap"] = u["cape"] < u["ym"].map(cape["cape_med20"])
    erp = 1 / cape["cape"] - pd.Series(ten_at(CFG["me"]), index=cape.index)
    erp_med = erp.rolling(240, min_periods=120).median().shift(1)
    u["erp_high"] = u["ym"].map(erp > erp_med)
    return p, u, cape


def triggers(x):
    """Boolean candidate masks on pool rows x (grid fixed in advance; see the docstring)."""
    T = {}
    T["a_ey_below_median"] = x.ey_rank >= 0.5
    for m, c in (("ey", "ey_rank"), ("ebitev", "ebit_ev_rank"), ("oy", "oy_rank")):
        for lab, q in (("p33", 0.667), ("p20", 0.8), ("p10", 0.9)):
            T[f"a_{m}_{lab}"] = x[c] >= q
    hold = (x.rev0 >= 0.9 * x.rev1) & (x.roic0 >= 0.10)
    for d in (20, 30, 40, 50):
        T[f"b_dd52_{d}"] = (x.dd52 <= -d / 100) & hold
    T["b_dd3y_30"] = (x.dd3y <= -0.30) & hold
    T["b_dd52_30_nofund"] = x.dd52 <= -0.30
    qv = x.quality + x.value.fillna(0)
    rk = qv.groupby(x.ym).rank(ascending=False, method="first")
    for d in (10, 20, 30):
        T[f"c_panic_{d}"] = (x.spy_dd <= -d / 100) & (rk <= 20)
    T["d_value_08"] = x.value >= 0.8
    T["d_ey_2x_ty"] = x.ey >= 2 * x.ty
    T["e_ebitev_top10"] = x.ebitev_xs >= 0.9
    T["e_fcfy_top10"] = x.fcfy_xs >= 0.9
    T["f_down20_eps_up"] = (x.r12 <= -0.20) & x.eps_up
    T["f_down20_fcfps_up"] = (x.r12 <= -0.20) & x.fcfps_up
    T["i_buyback_cheap"] = (x.sh_chg3 <= -0.02) & (x.ey_rank >= 0.5)
    T["j_below_ma200_10"] = x.ma200 <= -0.10
    T["j_below_ma200_20"] = x.ma200 <= -0.20
    T["j_rsi_below_30"] = x.rsi < 30
    T["j_near_52w_low"] = x.near_lo52 <= 0.10
    T["j_momentum"] = (x.ma200 > 0) & (x.mom12_1 > 0)
    T["j_strong_momentum"] = (x.ma200 > 0) & (x.mom12_1 > 0.20)
    T["k_cape_cheap"] = x.cape_cheap.astype(bool)
    T["k_erp_high"] = x.erp_high.fillna(False).astype(bool)
    combo = (x.groupby("ym").value.rank(pct=True)
             + x.groupby("ym").dd52.rank(pct=True, ascending=False)
             + x.groupby("ym").ey_rank.rank(pct=True))
    crk = combo.groupby(x.ym).rank(ascending=False, method="first")
    T["m_combo_top10"] = crk <= 10
    T["m_combo_top25"] = crk <= 25
    T["ab_ey20_dd30"] = T["a_ey_p20"] & T["b_dd52_30"]
    T["ac_panic20_ey20"] = (x.spy_dd <= -0.20) & T["a_ey_p20"]
    T["bd_dd30_value08"] = T["b_dd52_30"] & T["d_value_08"]
    T["any_abcd"] = T["a_ey_p20"] | T["b_dd52_30"] | T["c_panic_20"] | T["d_value_08"]
    return {k: v.fillna(False).astype(bool) for k, v in T.items()}


def cooldown(df, key="mi"):
    """Each firm's first trigger, then nothing for COOLDOWN_M months."""
    df = df.sort_values(["firm", key])
    keep = np.zeros(len(df), bool)
    lastf, lastm = None, -10 ** 9
    for j, (f, m) in enumerate(zip(df["firm"].values, df[key].values)):
        if f != lastf:
            lastf, lastm = f, -10 ** 9
        if m - lastm >= COOLDOWN_M:
            keep[j], lastm = True, m
    return df[keep]


def in_period(ym, lo, hi):
    return (ym >= lo) & (ym <= hi)


def evaluate(name, pool_name, ev, pool, rng):
    """Stats of event set ev against firm-matched random dates from the same pool and period."""
    out = []
    for plab, lo, hi in PERIODS:
        e = ev[in_period(ev["ym"], lo, hi)]
        cand_p = pool[in_period(pool["ym"], lo, hi)]
        for c in RET:
            if c not in e:
                continue
            x = e[e[c].notna()]
            row = {"trigger": name, "pool": pool_name, "period": plab, "ret": c, "n": len(x),
                   "years": x["year"].nunique()}
            if len(x) < 5:
                out.append(row)
                continue
            v = x[c].values
            row.update(mean=v.mean(), median=np.median(v), hit=(v > 0).mean(),
                       p05=np.quantile(v, 0.05), p25=np.quantile(v, 0.25), p75=np.quantile(v, 0.75),
                       p95=np.quantile(v, 0.95), t_year=t_cluster(v, x["year"]), t_month=t_cluster(v, x["ym"]))
            if "dl5" in x and c in ("x5", "x5_staged"):
                row["delisted_share"] = x["dl5"].astype(float).mean()
            cp = cand_p[cand_p[c].notna()]
            grp = cp.groupby("firm").indices
            vals = cp[c].values
            draws = np.empty((len(x), N_RANDOM))
            for k, f in enumerate(x["firm"].values):
                ix = grp.get(f)
                draws[k] = vals[rng.choice(ix, N_RANDOM)] if ix is not None else np.nan
            ok = np.isfinite(draws[:, 0])
            rm = np.nanmean(draws, axis=0)
            d = v[ok] - draws[ok].mean(axis=1)
            row.update(random_mean=rm.mean(), random_p05=np.quantile(rm, 0.05), random_p95=np.quantile(rm, 0.95),
                       minus_random=d.mean(), t_minus_random=t_cluster(d, x["year"].values[ok]),
                       t_minus_random_month=t_cluster(d, x["ym"].values[ok]),
                       p_random=(rm >= v.mean()).mean())
            # same-month control: the whole pool bought the same month (no future information)
            pmean = cp.groupby("ym")[c].mean()
            pm = x["ym"].map(pmean).values
            okm = np.isfinite(pm)
            dm = v[okm] - pm[okm]
            row.update(minus_pool_month=dm.mean(), t_minus_pool_month=t_cluster(dm, x["year"].values[okm]),
                       t_minus_pool_month_m=t_cluster(dm, x["ym"].values[okm]))
            # timing net of market era: event and random dates both measured against the pool of their month
            res_c = vals - cp["ym"].map(pmean).values
            da = np.empty((len(x), N_RANDOM))
            for k, f in enumerate(x["firm"].values):
                ix = grp.get(f)
                da[k] = res_c[rng.choice(ix, N_RANDOM)] if ix is not None else np.nan
            oka = ok & okm
            dd = (v - pm)[oka] - da[oka].mean(axis=1)
            row.update(minus_random_adj=dd.mean(), t_minus_random_adj=t_cluster(dd, x["year"].values[oka]),
                       t_minus_random_adj_m=t_cluster(dd, x["ym"].values[oka]))
            out.append(row)
    return out


def control_stats(name, pool_name, rows):
    out = []
    for plab, lo, hi in PERIODS:
        e = rows[in_period(rows["ym"], lo, hi)]
        for c in RET:
            if c not in e:
                continue
            x = e[e[c].notna()]
            if len(x) < 5:
                continue
            v = x[c].values
            out.append({"trigger": name, "pool": pool_name, "period": plab, "ret": c, "n": len(x),
                        "years": x["year"].nunique(), "mean": v.mean(), "median": np.median(v),
                        "hit": (v > 0).mean(), "p05": np.quantile(v, 0.05), "p25": np.quantile(v, 0.25),
                        "p75": np.quantile(v, 0.75), "p95": np.quantile(v, 0.95),
                        "t_year": t_cluster(v, x["year"])})
    return out


def portfolio(pos, r1m, spy_m, start_mi, end_mi):
    """Equal-weight, monthly rebalanced portfolio of positions (firm symbol, first month, months held)."""
    months = np.arange(start_mi, end_mi + 1)
    if len(pos):
        rep = pos.loc[pos.index.repeat(pos["hold"])].copy()
        rep["m"] = rep["mi"].values + rep.groupby(level=0).cumcount().values
        rep = rep[(rep["m"] >= start_mi) & (rep["m"] <= end_mi)]
        rep["r"] = r1m.reindex(pd.MultiIndex.from_arrays([rep["symbol"], rep["m"]])).values
        rep["r"] = rep["r"].fillna(rep["m"].map(spy_m))           # after delisting: SPY
        pr = rep.groupby("m")["r"].mean()
        npos = rep.groupby("m").size()
    else:
        pr, npos = pd.Series(dtype=float), pd.Series(dtype=float)
    r = pd.Series(months, index=months).map(pr).fillna(pd.Series(months, index=months).map(spy_m))
    s = pd.Series(months, index=months).map(spy_m)
    return r, s, npos.reindex(months).fillna(0)


def perf(r):
    r = r.dropna()
    w = (1 + r).cumprod()
    return {"cagr": w.iloc[-1] ** (12 / len(r)) - 1, "vol": r.std() * math.sqrt(12),
            "max_dd": (w / w.cummax() - 1).min()}


def analyse(p, drops, a):
    global SPY, TEN
    OUT.mkdir(parents=True, exist_ok=True)
    SPY = sb.load_series(a.spy, "adjusted_close")
    TEN = sb.load_series(a.ten_year, "close")
    CFG.update(data_end=int(SPY[0][-1]), me=month_ends(int(SPY[0][-1])))
    rng = np.random.default_rng(SEED)
    p, u, cape = prepare(p, a)
    pools = {"q7": u[(u["quality"] >= 7) & u["branch"].isin(["general", "cyclical"])],
             "q8": u[(u["quality"] >= 8) & u["branch"].isin(["general", "cyclical"])]}
    # drop events joined to the previous month-end's pool row
    drops = drops[drops["entry"] > 0].merge(
        p[["symbol", "me", "ym", "year", "mi", "firm"]], on=["symbol", "me"], how="inner")
    res, events_all, ev_year = [], {}, []
    for pname, pool in pools.items():
        pool = pool.reset_index(drop=True)
        T = triggers(pool)
        for name, m in T.items():
            ev = cooldown(pool[m])
            events_all[(pname, name)] = ev
            res += evaluate(name, pname, ev, pool, rng)
        pk = pool[["symbol", "me", "quality", "value", "dd52", "name"]]
        for lag, lab in ((1, "1d"), (5, "1w"), (21, "1m")):
            d = drops[drops["lag"] == lag].merge(pk, on=["symbol", "me"])
            d = d.drop(columns=["ym", "year"])
            ent = pd.to_datetime(d["entry"], unit="D")
            d["ym"], d["year"] = ent.dt.strftime("%Y-%m"), ent.dt.year
            d = cooldown(d)
            d["mi"] = (d["year"] * 12 + d["ym"].str[5:].astype(int)).astype(int)   # portfolio: from the entry month-end
            name = f"g_drop10_{lab}"
            events_all[(pname, name)] = d
            res += evaluate(name, pname, d, pool, rng)
        res += control_stats("CONTROL april30_all_pool", pname, pool[pool["ym"].str[5:] == "04"])
        res += control_stats("CONTROL every_month_all_pool", pname, pool)
        for (pn, name), ev in events_all.items():
            if pn == pname:
                ev_year.append(ev.groupby("year").size().rename(name))
        if pname == "q7":
            ey7 = pd.concat(ev_year, axis=1).fillna(0).astype(int)
    R = pd.DataFrame(res)
    R.round(5).to_csv(OUT / "results_all.csv", index=False)
    ey7.T.to_csv(OUT / "events_by_year_q7.csv")
    CFG["R"], CFG["ey7"] = R, ey7
    # firm-matched random months split into before / after the event (conditioning check)
    ba = []
    pool = pools["q7"].copy()
    pool["x5r"] = pool["x5"] - pool.groupby("ym")["x5"].transform("mean")    # net of the month's pool
    for name in KEY:
        for plab, lo, hi in PERIODS:
            ev = events_all[("q7", name)]
            ev = ev[in_period(ev["ym"], lo, hi) & ev["x5"].notna()]
            if len(ev) < 5:
                continue
            cp = pool[in_period(pool["ym"], lo, hi) & pool["x5"].notna()]
            evr = ev.merge(pool[["firm", "mi", "x5r"]], on=["firm", "mi"], how="left")
            m = cp[["firm", "mi", "x5", "x5r"]].merge(evr[["firm", "mi"]].rename(columns={"mi": "emi"}), on="firm")
            m = m[m["mi"] != m["emi"]]
            row = {"trigger": name, "period": plab, "events": len(ev)}
            for col, lab in (("x5", ""), ("x5r", "_net_of_pool_month")):
                g = m.assign(side=np.where(m["mi"] < m["emi"], "before", "after")) \
                    .groupby(["firm", "emi", "side"])[col].mean().unstack()
                g["event"] = evr.set_index(["firm", "mi"])[col].reindex(g.index).values
                row.update({f"event{lab}": g["event"].mean(),
                            f"random_before{lab}": g.get("before", pd.Series(dtype=float)).mean(),
                            f"random_after{lab}": g.get("after", pd.Series(dtype=float)).mean(),
                            f"event_minus_after{lab}": (g["event"] - g.get("after", np.nan)).mean()})
            ba.append(row)
    pd.DataFrame(ba).to_csv(OUT / "random_control_before_after.csv", index=False)
    # worst cases (value traps) of key triggers, clean period, 5-year hold
    worst = []
    for name in KEY:
        ev = events_all[("q7", name)]
        ev = ev[(ev["ym"] >= "2012-01") & ev["x5"].notna()].nsmallest(8, "x5")
        for r in ev.to_dict("records"):
            worst.append({"trigger": name, "symbol": r["symbol"], "company": r["name"], "entry_month": r["ym"],
                          "quality": r["quality"], "value": r["value"], "dd52": r["dd52"], "x5": r["x5"],
                          "delisted_5y": r.get("dl5")})
    pd.DataFrame(worst).to_csv(OUT / "worst_cases_q7_5y.csv", index=False)
    # portfolio simulation (5-year hold, entries 2012 on)
    r1m = p.set_index(["symbol", "mi"])["r1m"]
    r1m = r1m[~r1m.index.duplicated()]
    spy_me = spy_at(CFG["me"])
    me_mi = np.array([(np.datetime64(int(d), "D").astype(object).year * 12 + np.datetime64(int(d), "D").astype(object).month)
                      for d in CFG["me"]])
    spy_m = pd.Series(np.r_[spy_me[1:] / spy_me[:-1] - 1, np.nan], index=me_mi)
    end_mi = int(p.loc[p["r1m"].notna(), "mi"].max())
    prow = []
    for start in ("2012-01", "1999-01"):
        smi = int(start[:4]) * 12 + 1
        pool = pools["q7"]
        pp = pool[pool["ym"] >= start].reset_index(drop=True)
        pp["hold_val"] = np.maximum(np.round(pp["yrs_val"] * 12), 1).astype(int)
        cand = pp.groupby("firm").indices
        for name, exit_rule in [(k, "5y") for k in KEY + ("g_drop10_1d",)] + \
                [(k, "val") for k in ("a_ey_p20", "b_dd52_30", "d_value_08", "m_combo_top10", "any_abcd")]:
            ev = events_all[("q7", name)]
            ev = ev[ev["ym"] >= start].reset_index(drop=True)
            ev["hold"] = 60 if exit_rule == "5y" else np.maximum(np.round(ev["yrs_val"] * 12), 1).astype(int)
            r, s, npos = portfolio(ev[["symbol", "mi", "hold"]], r1m, spy_m, smi, end_mi)
            ran = []
            for k in range(10):           # same firms at random months (firm-matched)
                ix = [rng.choice(cand[f]) for f in ev["firm"]]
                rp = pp.loc[ix, ["symbol", "mi"]].reset_index(drop=True)
                rp["hold"] = 60 if exit_rule == "5y" else pp.loc[ix, "hold_val"].values
                ran.append(perf(portfolio(rp, r1m, spy_m, smi, end_mi)[0])["cagr"])
            prow.append({"start": start, "portfolio": name + (" (exit: own P/E top 20%)" if exit_rule == "val" else ""),
                         **perf(r), "spy_cagr": perf(s)["cagr"],
                         "spy_max_dd": perf(s)["max_dd"], "random_dates_cagr": float(np.mean(ran)),
                         "avg_positions": npos.mean(), "months_all_spy": int((npos == 0).sum()),
                         "events": len(ev)})
        ap = pp[pp["ym"].str[5:] == "04"].reset_index(drop=True)
        for lab, hold in (("5y hold", 60), ("exit: own P/E top 20%", ap["hold_val"].values)):
            r, s, npos = portfolio(ap[["symbol", "mi"]].assign(hold=hold), r1m, spy_m, smi, end_mi)
            prow.append({"start": start, "portfolio": f"CONTROL april30 pool, {lab}", **perf(r),
                         "spy_cagr": perf(s)["cagr"], "spy_max_dd": perf(s)["max_dd"], "avg_positions": npos.mean(),
                         "events": len(ap)})
        # whole pool, monthly rebalanced, and CAPE / ERP switches (pool vs SPY or cash)
        pm = pool[pool["ym"] >= start].groupby("mi")["r1m"].mean()
        months = np.arange(smi, end_mi + 1)
        pm = pm.reindex(months)
        sp = pd.Series(months, index=months).map(spy_m)
        sig_c = pd.Series(pool.groupby("mi")["cape_cheap"].first()).reindex(months).fillna(False).astype(bool)
        sig_e = pd.Series(pool.groupby("mi")["erp_high"].first()).reindex(months).fillna(False).astype(bool)
        for lab, r in (("pool EW monthly", pm), ("pool if CAPE < 20y median else SPY", pm.where(sig_c, sp)),
                       ("pool if CAPE < 20y median else cash(0%)", pm.where(sig_c, 0.0)),
                       ("pool if ERP > 20y median else SPY", pm.where(sig_e, sp)),
                       ("pool if ERP > 20y median else cash(0%)", pm.where(sig_e, 0.0))):
            prow.append({"start": start, "portfolio": "CONTROL/k " + lab, **perf(r), "spy_cagr": perf(sp)["cagr"],
                         "spy_max_dd": perf(sp)["max_dd"], "share_months_in_pool": float(sig_c.mean()) if "CAPE" in lab
                         else float(sig_e.mean()) if "ERP" in lab else 1.0})
    PF = pd.DataFrame(prow)
    PF.to_csv(OUT / "portfolio.csv", index=False)
    # sanity: known cases
    san = []
    for name in ("a_ey_p20", "b_dd52_30", "b_dd52_20", "c_panic_20", "d_value_08", "f_down20_eps_up", "m_combo_top10",
                 "any_abcd"):
        ev = events_all[("q7", name)]
        for sym in ("AAPL.US",):
            for r in ev[ev["symbol"] == sym].itertuples():
                san.append({"check": "AAPL", "trigger": name, "symbol": sym, "month": r.ym, "x5": r.x5})
        for win in (("2008-10", "2009-03"), ("2020-02", "2020-04")):
            x = ev[in_period(ev["ym"], *win)]
            san.append({"check": f"events {win[0]}..{win[1]}", "trigger": name, "n": len(x),
                        "symbols": " ".join(x.sort_values("quality", ascending=False)["symbol"].str[:-3].head(12)),
                        "x5_mean": x["x5"].mean()})
    pd.DataFrame(san).to_csv(OUT / "sanity_checks.csv", index=False)
    write_summary(R, ey7, PF, pd.DataFrame(san), u, pools, cape)



def fmt(df, pct=(), num=(), dec=2):
    df = df.copy()
    for c in df.columns:
        if c in pct:
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v * 100:+.1f}%")
        elif c in num:
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.{dec}f}")
    return df.to_markdown(index=False)


def comparison(R, pool, ret):
    x = R[(R["pool"] == pool) & (R["ret"] == ret)]
    rows = []
    for name in dict.fromkeys(x["trigger"]):
        g = x[x["trigger"] == name].set_index("period")
        m = g.loc["main 2012-2018"] if "main 2012-2018" in g.index else {}
        h = g.loc["holdout 2019+"] if "holdout 2019+" in g.index else {}
        a = g.loc["all 1999+"] if "all 1999+" in g.index else {}
        rows.append({"trigger": name, "n_all": a.get("n"), "n_main": m.get("n"), "main_mean": m.get("mean"),
                     "main_median": m.get("median"), "main_hit": m.get("hit"), "t_vs_spy": m.get("t_year"),
                     "main_vs_random": m.get("minus_random"), "t_vs_random": m.get("t_minus_random"),
                     "main_vs_pool_month": m.get("minus_pool_month"), "t_vs_pool_month": m.get("t_minus_pool_month"),
                     "main_timing_adj": m.get("minus_random_adj"), "t_timing_adj": m.get("t_minus_random_adj"),
                     "n_hold": h.get("n"), "hold_mean": h.get("mean"), "hold_vs_random": h.get("minus_random"),
                     "t_hold_vs_random_mo": h.get("t_minus_random_month"),
                     "hold_vs_pool_month": h.get("minus_pool_month"), "t_hold_vs_pool_mo": h.get("t_minus_pool_month_m"),
                     "hold_timing_adj": h.get("minus_random_adj"), "t_hold_timing_adj_mo": h.get("t_minus_random_adj_m"),
                     "all_vs_random": a.get("minus_random"), "all_vs_pool_month": a.get("minus_pool_month"),
                     "all_timing_adj": a.get("minus_random_adj")})
    return pd.DataFrame(rows)


def write_summary(R, ey7, PF, SAN, u, pools, cape):
    L = ["# Buy-low timing backtest: quality firms bought cheap / in trouble, held for years", ""]
    L += [FINDINGS, ""]
    L += ["# Tables (generated)", "",
          f"Built by `scripts/buffett_timing_backtest.py` on {dt.date.today()}. Method in the script's docstring. "
          "Excess = annualised stock total return minus annualised SPY total return over the same dates "
          "(entry: first close after the trigger month-end). `vs_random` = event mean minus the mean of the same "
          f"firms bought at random months of the same sample period while in the same pool ({N_RANDOM} draws per event); "
          "`vs_pool_month` = event minus the whole pool bought in the same month (no future information in the control). "
          "`timing_adj` = the firm-matched random-date comparison with every return first measured against the pool "
          "of its own month (removes the market-era effect; the conditioning on the firm triggering in the period "
          "remains, see findings). "
          "t-stats cluster by entry year (`_mo`: by entry month, used for the holdout, which has only 3 entry years "
          "with 5-year returns; clusters < 5 give no t). "
          f"Cool-down {COOLDOWN_M // 12} years. Main sample = entries 2012-2018, holdout = 2019+ "
          "(5-year windows end by 2026-11, so the holdout's 5-year rows are entries 2019-2021).", ""]
    cov = u[u["ym"].str[5:] == "04"].groupby("year").size().rename("universe")
    for k, pl in pools.items():
        cov = pd.concat([cov, pl[pl["ym"].str[5:] == "04"].groupby("year").size().rename(f"pool_{k}")], axis=1)
    L += ["## Universe and pool size (each April)", "", cov.reset_index().rename(columns={"index": "year"})
          .to_markdown(index=False), ""]
    P = ("main_mean", "main_median", "main_vs_random", "main_vs_pool_month", "main_timing_adj", "hold_mean",
         "hold_vs_random", "hold_vs_pool_month", "hold_timing_adj", "all_vs_random", "all_vs_pool_month", "all_timing_adj")
    N = ("main_hit", "t_vs_random", "t_vs_spy", "t_vs_pool_month", "t_timing_adj", "t_hold_vs_random_mo",
         "t_hold_vs_pool_mo", "t_hold_timing_adj_mo")
    for pool, ret, title in (("q7", "x5", "Quality >= 7, hold 5 years"), ("q7", "x3", "Quality >= 7, hold 3 years"),
                             ("q8", "x5", "Quality >= 8, hold 5 years")):
        L += [f"## {title}: every trigger vs SPY and vs random dates", "",
              fmt(comparison(R, pool, ret), P, N), ""]
    hz = R[(R["pool"] == "q7") & R["trigger"].isin(KEY + tuple(t for t in R["trigger"].unique() if t.startswith("CONTROL")))]
    for plab in ("clean 2012+", "all 1999+"):
        z = hz[hz["period"] == plab].pivot_table(index="trigger", columns="ret", values="mean")
        zr = hz[hz["period"] == plab].pivot_table(index="trigger", columns="ret", values="minus_pool_month")
        zr.columns = [c + "_vs_pool" for c in zr.columns]
        z = pd.concat([z, zr], axis=1).reset_index()
        cols = ["trigger"] + [c for c in ("x3", "x5", "x10", "xval", "xtoday", "x3_staged", "x5_staged",
                                          "x5_vs_pool", "x10_vs_pool", "xval_vs_pool", "x5_staged_vs_pool")
                              if c in z]
        L += [f"## By holding period, quality >= 7, entries {plab}: mean annualised excess vs SPY", "",
              "xval = hold until P/E is back in the firm's own top 20% (cap 10 years; open positions to today); "
              "its means are inflated for every row, controls included, because quick round trips (+20% in 4 months) "
              "annualise to large numbers: compare xval only with the controls and use the portfolio table. "
              "xtoday = hold to the end of the data; *_staged = 3 tranches 3 months apart.", "",
              fmt(z[cols], [c for c in cols if c != "trigger"]), ""]
    ctl = R[R["trigger"].str.startswith("CONTROL") & R["ret"].isin(["x3", "x5"])]
    L += ["## Controls (no timing): whole pool every 30 April / every month", "",
          fmt(ctl[["trigger", "pool", "period", "ret", "n", "mean", "median", "hit", "t_year"]],
              ("mean", "median"), ("hit", "t_year")), ""]
    eras = R[(R["pool"] == "q7") & (R["ret"] == "x5") & R["trigger"].isin(KEY)]
    L += ["## By entry era, quality >= 7, 5-year hold", "",
          fmt(eras.pivot_table(index="trigger", columns="period", values="mean").reset_index(),
              [p_[0] for p_ in PERIODS]), "",
          "vs firm-matched random dates:", "",
          fmt(eras.pivot_table(index="trigger", columns="period", values="minus_random").reset_index(),
              [p_[0] for p_ in PERIODS]), "",
          "vs the whole pool bought the same month:", "",
          fmt(eras.pivot_table(index="trigger", columns="period", values="minus_pool_month").reset_index(),
              [p_[0] for p_ in PERIODS]), ""]
    dist = R[(R["pool"] == "q7") & (R["ret"] == "x5") & (R["period"] == "clean 2012+") & R["trigger"].isin(KEY)]
    L += ["## Distribution, quality >= 7, 5-year hold, entries 2012+", "",
          fmt(dist[["trigger", "n", "p05", "p25", "median", "p75", "p95", "hit", "delisted_share"]],
              ("p05", "p25", "median", "p75", "p95", "delisted_share"), ("hit",)), "",
          "Worst cases per trigger: worst_cases_q7_5y.csv.", ""]
    k = [c for c in KEY if c in ey7.columns]
    L += ["## Events per entry year, quality >= 7 (all triggers in events_by_year_q7.csv)", "",
          ey7[k].reset_index().to_markdown(index=False), ""]
    L += ["## Portfolio simulation (equal weight, monthly rebalanced; no positions = SPY)", "",
          "Each event is held 5 years (or, where marked, until the firm's P/E is back in its own top 20%, at most "
          "10 years). Month-end to month-end returns (entry at the trigger month-end close, not the next day); a "
          "delisted position earns SPY until its planned exit. `random_dates_cagr`: the same firms entered at random "
          "months of their pool membership (10 draws). `CONTROL/k` rows: the whole pool, equal weight, rebalanced "
          "monthly, optionally switched to SPY or cash when the CAPE / ERP signal is off.", "",
          fmt(PF, ("cagr", "vol", "max_dd", "spy_cagr", "spy_max_dd", "random_dates_cagr"),
              ("avg_positions", "share_months_in_pool")), ""]
    L += ["## Sanity checks", "",
          "No lookahead (asserted on every panel row): the statements used at month-end t were filed before t; "
          "the share count was filed before t; entry is the first close after t; own-history ranks use months "
          "t-120 ... t-1 only; cross-sectional deciles use month t only; CAPE is the previous month's; a drop "
          "event uses the pool row of the month-end before the drop. Quality and market cap at each 30 April "
          "match the screen backtest's panel (checked on AAPL, KO, MCHP, BBBY: identical quality, market cap "
          "within 0.01%).", "",
          "Known cases: AAPL triggers the 52-week-drawdown rule in 2016-01 (20%) and the price-down / EPS-up and "
          "combined-score rules in 2016-04; Coca-Cola, 3M, Nike, Microsoft, IBM and PepsiCo trigger in "
          "2008-10..2009-03.", "",
          SAN.to_markdown(index=False), ""]
    (OUT / "summary.md").write_text("\n".join(L))
    print("wrote", OUT / "summary.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fund-dir")
    ap.add_argument("--eod-dir")
    ap.add_argument("--spy", required=True)
    ap.add_argument("--ten-year", required=True)
    ap.add_argument("--shiller", required=True)
    ap.add_argument("--sec-cache")
    ap.add_argument("--work", default="timing_work")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--reuse-panel", action="store_true")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--only", help="comma-separated symbols (test runs; no analysis)")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    if not a.reuse_panel:
        p, d = build_panel(a)
        if a.only:
            p.to_parquet(work / "timing_panel_test.parquet", index=False)
            print(p.tail(3).T)
            return
        p.to_parquet(work / "timing_panel.parquet", index=False)
        d.to_parquet(work / "timing_drops.parquet", index=False)
        print(f"panel: {len(p)} rows, drops: {len(d)} -> {work}", flush=True)
    if a.build_only:
        return
    analyse(pd.read_parquet(work / "timing_panel.parquet"), pd.read_parquet(work / "timing_drops.parquet"), a)


if __name__ == "__main__":
    main()

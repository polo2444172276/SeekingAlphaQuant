"""Long Strong Buy / short Strong Sell with the SA Quant replica: a backtest under real trading constraints.

Question (user, 2026-12-13): the replica's Strong Sell bucket lags its size group by 10-15%/yr
(data/sa_quant_replica/summary_zh.md). Can that be harvested with a long-short book that could
actually be traded (borrow, locates, bans, capacity, margin), and is it better than long Strong Buy
plus a short index hedge?

Ratings: unchanged. US = scripts/sa_quant_replica.py (prepare(): cleaned panel, global monthly
rating, returns); other markets = scripts/market_models.py (the same steps as run_market() up to
prepare(), from the cached Storage parts in SCRATCH/markets/<EX>; nothing is fetched except cached
EODHD series). On load the script re-runs the replica's own "all / Strong Buy" engine and compares
the 2012+ net CAGR with the published file (meta.json "validation"), so the ratings are the same.
Nothing here changes those scripts or their outputs; nothing is written to Supabase.

Timing (as the replica): rating at the close of the last trading day of the month with data then
available; trades at the close of the next trading day (VWAP not available: close is the proxy);
holding to the close of the first trading day after the next month-end.

Universes (USD, 60-day median daily traded value "ADV" from the panel; 20-day ADV is not stored,
the 60-day median is the more conservative proxy)
  L300 / S300: market cap >= $300m and ADV >= $1m;  L1bn / S1bn: >= $1bn and ADV >= $5m;
  all: the replica's "all" (>= $50m, liquid), used only for the paper reference; size buckets of the
  replica (micro, small, mid, large, with its liquidity rule).
  Long leg = the Strong Buy names in the long universe (the replica's fallback: universe EW when
  there are none). Short leg = the Strong Sell names in the short universe that pass the locate rule.
Locate / shortability rule (short side only; assumption, no locate data)
  price >= $5 (US) / >= $0.50 USD equivalent (elsewhere); 12-month return > -80% (a stock that has
  collapsed is usually hard to borrow); China: no 融券 before 2010-04 and only the largest names of
  the exchange (rank by market cap <= 150 to 2012, 400 to 2019-07, 800 after: a size proxy for the
  融资融券 list, which grew from 90 names in 2010 to ~1,600 in 2019 and ~2,200 later across both
  exchanges; the real list was not available); Korea 2021-05-03..2023-11-05: KOSPI 200 proxy (the 200
  largest rated KOSPI names), when shorting was allowed only in KOSPI 200 / KOSDAQ 150 names.
Short-sale bans (no new or larger shorts while in force; existing ones may be held or covered)
  US 2008-09-19..10-08 financials (SEC emergency order); UK 2008-09-19..2009-01-16 financials (FSA);
  Canada 2008-09-19..10-08 financials (OSC); Australia 2008-09-22..11-19 all stocks and financials to
  2009-05-25 (ASIC); France 2011-08-12..2012-02-11 financials, 2020-03-18..05-18 all shares (AMF);
  Korea 2008-10-01..2009-05-31 all, financials to 2013-11-13, 2011-08-10..11-09 all, 2020-03-16..
  2021-05-02 all, 2023-11-06..2025-03-30 all (FSC). Germany's 2010 ban was on naked shorts only (not
  modelled). Hong Kong allows shorts only in "designated securities" (larger, liquid names: the
  $300m / $1bn floors stand in). China: see summary (转融券 suspended 2024-07; T+1 cover).
Portfolio construction (realistic default; each switch has a sensitivity row)
  * AUM fixed in nominal USD ($10m default; $1m and $100m sensitivities), NAV reset to AUM monthly.
  * Equal weight within a leg, max 5% of NAV per name (fewer than 20 names: the rest stays in cash
    on the long side / unshorted on the short side); optional sector cap 25% of the leg.
  * Capacity: each name's trade per rebalance <= 5% of ADV (10% sensitivity), both directions (an
    illiquid name cannot be left at once either); unfilled long weight goes to the other target names
    up to their caps, the rest stays in cash. Names not traded on the entry day (suspended, no price)
    are not traded; China: no buying (and no covering) at limit-up, no selling (and no new shorts) at
    limit-down on the entry day (+-10% main boards, +-20% ChiNext from 2020-08-24 and STAR, +-5% ST).
  * Costs per trade (both legs): the replica's one-way costs by size (0.15% large, 0.25% mid, 0.50%
    small, 1.00% micro) plus the market's taxes (scripts/market_models.py frictions: stamp duty on
    buys = on short covers too, sell-side taxes on short sales) plus square-root impact
    sigma_daily x sqrt(trade $ / ADV $). Index hedge: 0.05% one way, no impact.
  * Borrow fee (annual, on the short value): >= $10bn 0.3% (general collateral), $2-10bn 2%,
    $300m-2bn 5%, < $300m 10%; hard-to-borrow proxy (no short-interest data): flags 12-month return
    < -50%, annualised 60-day volatility > 100%, market cap < $100m: one flag 15%, two or more 30%;
    China 融券 at least 8.6% (assumption; quoted 融券 rates are ~8-11%). Sensitivity 0x / 1x / 2x.
    Index ETF borrow 0.3%.
  * Short rebate: general-collateral names (fee tier 0.3%) and the index ETF earn the local short rate
    minus 0.5% on the proceeds (negative when rates were negative); others 0; China 0 (融券 proceeds
    are frozen). Sensitivity: rebate 0 everywhere. Uninvested long cash earns the local short rate.
  * Dividends on shorts are paid: all returns are total returns (EODHD adjusted close).
  * Short returns are rebuilt from daily prices: one-day glitches that reverse within 5 days are
    removed; the replica's "+400% in a day = data error" rule is NOT applied to shorts (a real squeeze
    or takeover counts); a stock that stops trading or falls > 80% in one day without reversing is
    conservatively closed at the last price before and any gain from it is dropped (no credit for a
    delisting; sensitivity "delist_credit" credits it). Stop variants: cover a short at the close of
    the first day it is up 50% / 100% from entry (daily data, no look-ahead; gap risk beyond that
    close ignored).
  * Margin / capital (basis "net"): $1 of equity holds $1 long fully paid and up to $1 short (Reg T:
    150% on shorts = proceeds + 50%, met by the loan value of the fully paid long book; portfolio
    margin is looser). Basis "gross": capital = long + short value (1x gross leverage), the extra
    capital earns the local short rate.
Hedges (all sized on the long book actually held, which is < 100% of NAV when the 5% name cap or
  capacity binds): DN dollar neutral (short value = long value); BN36 / BN12: short = beta_long / beta_short (trailing
  36 / 12 months of the legs' realised monthly returns vs the local index, at least 12 months, else
  1; clipped 0.3-1.5); IDX: long SB, short the local index ETF
  = long value; IDXB: short index = beta_long x long value
  (36m). Long-only comparisons: LONG (Strong Buy), EXSS (the universe equal weight without Strong
  Sell), EW (universe equal weight).
Statistics: net CAGR (basis net and gross), vol, Sharpe ((r - local short rate) / vol), max
  drawdown, worst month, beta vs the local index, Fama-French alpha (US 5 factors + momentum;
  other markets Ken French regional 5 + momentum, Europe / North America / Asia Pacific ex Japan;
  China none; long-short books regress their local excess return, long-only books their USD return
  as scripts/market_models.py), Newey-West t (3 lags); periods 2005-2011 (survivor-biased: delisted
  firms are thin before ~2009 in the US and ~2017 abroad), 2012-latest (main), 2018-latest.
  Multiple testing: Bonferroni over every (market, variant) 2012+ test, and the deflated Sharpe
  ratio (Bailey & Lopez de Prado 2014) per market.

Usage
  python scripts/long_short_backtest.py [--markets US,LSE,...] [--scratch DIR] [--workers 4] [--rebuild]
Writes data/long_short/{summary_zh.md, results.csv, yearly.csv, drawdowns.csv, crash_windows.csv,
squeeze.csv, live_holdings.csv, meta.json}. Caches the prepared panels in SCRATCH/longshort/<EX>/.
"""
import argparse
import datetime as dt
import json
import math
import os
import pickle
import sys
import time
import warnings
from argparse import Namespace
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from statistics import NormalDist

_N = NormalDist()


class norm:  # noqa: N801  (scipy is not installed)
    ppf = staticmethod(_N.inv_cdf)
    cdf = staticmethod(_N.cdf)


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import buffett_screen_backtest as sb  # noqa: E402
import market_models as mm  # noqa: E402
import sa_quant_replica as saq  # noqa: E402

warnings.filterwarnings("ignore")
OUT = ROOT / "data" / "long_short"
MARKETS = ["US", "LSE", "TO", "XETRA", "PA", "HK", "AU", "KO", "SHG", "SHE"]
RATES = {"US": ["US3M.GBOND"], "LSE": ["UK3M.GBOND", "UK1Y.GBOND"], "TO": ["CA3M.GBOND"], "XETRA": ["DE3M.GBOND"],
         "PA": ["FR3M.GBOND"], "HK": ["HK3M.GBOND"], "AU": ["AU1Y.GBOND"], "KO": ["KR1Y.GBOND"],
         "SHG": ["CN1Y.GBOND"], "SHE": ["CN1Y.GBOND"]}
PERIODS = [("2012-latest", "2012-01", "2099"), ("2018-latest", "2018-01", "2099"),
           ("2005-2011 survivor-biased", "2005-01", "2011-12")]
CRASH = [("2009-03..05 junk rally", ["2009-03", "2009-04", "2009-05"]),
         ("2016-02..04 rebound", ["2016-02", "2016-03", "2016-04"]),
         ("2020-11 vaccine rally", ["2020-11"]), ("2021-01 meme squeeze", ["2021-01"])]
COST_IDX = 0.0005
BORROW_IDX = 0.003
REBATE_SPREAD = 0.005
D = lambda s: saq.day(s)  # noqa: E731
BANS = {  # (start, end, scope) scope: "all" or "fin"
    "US": [("2008-09-19", "2008-10-08", "fin")],
    "LSE": [("2008-09-19", "2009-01-16", "fin")],
    "TO": [("2008-09-19", "2008-10-08", "fin")],
    "AU": [("2008-09-22", "2008-11-19", "all"), ("2008-09-22", "2009-05-25", "fin")],
    "PA": [("2011-08-12", "2012-02-11", "fin"), ("2020-03-18", "2020-05-18", "all")],
    "KO": [("2008-10-01", "2009-05-31", "all"), ("2008-10-01", "2013-11-13", "fin"), ("2011-08-10", "2011-11-09", "all"),
           ("2020-03-16", "2021-05-02", "all"), ("2023-11-06", "2025-03-30", "all")],
}


# ---------------------------------------------------------------- loading (replica ratings, unchanged)
def ym(m):
    return saq.ym_of(m)


def hold_ym(m):
    """Calendar month of the holding period that starts after rating month-end m."""
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(m) + 1)).strftime("%Y-%m")


PCOLS = ["me", "symbol", "ret", "mcap", "adv", "sig", "close", "end_day", "sector", "name", "c_buy", "c_sell"]
RCOLS = ["me", "symbol", "rating", "score", "mcap", "adv", "close", "sig", "m_r12", "sector", "name", "industry",
         "liquid", "all", "micro", "small", "mid", "large"]


def build_us(S):
    ns = Namespace(scratch=Path(S))
    P, R, cl, E, spy_m, iwm_m, spy, true_me = saq.prepare(ns)
    F = saq.compound_factors(ns, E)
    months = [m for m in sorted(E) if ym(m) >= saq.RATE_START]
    eng = saq.Engine(R, spy_m, months)
    out, _ = eng.run(saq.holdings_simple(R, "all", "SB"))
    out = out.set_index("me").loc[saq.period_months(months, "2012-01", "2099")]
    mine = float(np.prod(1 + out["net"]) ** (12 / len(out)) - 1)
    pub = pd.read_csv(ROOT / "data" / "sa_quant_replica" / "results.csv")
    pub = pub[(pub["universe"] == "all") & (pub["strategy"] == "SB") & (pub["variant"] == "base")
              & (pub["period"].str.startswith("MAIN"))]["cagr_net"].iloc[0]
    P = P.copy()
    P["c_buy"], P["c_sell"] = 0.0, 0.0
    return dict(P=P[PCOLS], R=R[RCOLS], E=E, bm=spy_m, F=F, cur="USD", bench="SPY", months=months,
                live_me=int(R["me"].max()), validation={"all_SB_2012_net_cagr_rerun": mine,
                                                       "all_SB_2012_net_cagr_published": float(pub)},
                eod_dir=str(Path(S) / "eodus"))


def build_market(ex, S, workers):
    cfg = mm.mcfg(ex)
    mm.CTX.update(cfg)
    parts_dir = Path(S) / "markets" / ex
    ns = Namespace(exchange=ex, workers=workers, scratch=str(S))
    meta = mm.stage_meta(ns, parts_dir)
    univ = meta[meta["rule"] == ""]
    api = mm.Eodhd(Path(S) / "markets" / "_eodhd")
    bench, bsym = None, None
    for b in cfg["bench"]:
        x = api.eod(b, max_age_days=3650)
        if x and len(x) > 500:
            bench, bsym = mm.series(x), b
            break
    if cfg["bench_pre"] and bench[0][0] > saq.day("2004-09-30"):
        x = api.eod(cfg["bench_pre"], max_age_days=3650)
        if x:
            pd_, pv = mm.series(x, "close")
            k = pd_ < bench[0][0]
            if k.any():
                scale = bench[1][0] / float(saq.series_at((pd_, pv), bench[0][0]))
                bench = (np.r_[pd_[k], bench[0]], np.r_[pv[k] * scale, bench[1]])
    ten = None
    if cfg["bond"]:
        x = api.eod(cfg["bond"], max_age_days=3650)
        if x:
            ten = mm.series(x, "close")
    mm.CTX["ten"] = ten
    load_fx(univ, cfg, api)
    keep = dict(zip(univ["symbol"], univ["part"]))
    saq.PRICES.clear()
    saq.PRICES.update(sb.load_prices(parts_dir / "eod", set(keep)))
    keep = {s: p for s, p in keep.items() if s in saq.PRICES}
    saq.SPY = bench
    last_px = min(int(max(v[0][-1] for v in saq.PRICES.values())), int(bench[0][-1]))
    me = saq.month_ends(last_px)
    if me[-1] < last_px:
        me = np.r_[me, last_px]
    j = np.searchsorted(bench[0], me, side="right")
    saq.CFG.update(me=me, entry=np.where(j < len(bench[0]), bench[0][np.minimum(j, len(bench[0]) - 1)], 10 ** 7),
                   first_row=saq.day("2004-09-30"), scratch=Path(S) / "markets" / "_nofmp", fx=mm.fx_fn,
                   lag_q=cfg["lag_q"], lag_y=cfg["lag_y"])
    saq.AVAIL = mm.avail_conservative
    mon = {m: i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                           "September", "October", "November", "December"])}
    fye = univ["fye"].map(mon).dropna()
    dom = int(fye.mode().iloc[0]) if len(fye) else 12
    rb_month = (dom + 4 - 1) % 12 + 1
    mm.CTX["rebal_month"] = rb_month
    mm.CTX["rebal_days"] = [int(x) for x in me if (dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).month == rb_month
                            and (dt.date(1970, 1, 1) + dt.timedelta(days=int(x) + 1)).day == 1]
    mm.CTX["live_day"] = int(me[-1])
    mm.CTX["keep"] = keep
    files = sorted(str(f) for f in (parts_dir / "fund").glob("*.parquet") if f.name in set(keep.values()))
    res = []
    with Pool(workers) as p:
        for x, _ in p.imap_unordered(mm.panel_part, files):
            if x is not None:
                res.append(x)
    P0 = pd.concat(res, ignore_index=True).sort_values(["symbol", "me"], kind="mergesort").reset_index(drop=True)
    P0["n_classes"] = P0.groupby(["me", "cik"])["symbol"].transform("nunique")
    P, R, cl, E, bm = mm.prepare(P0, meta, bench, ex)
    months = [m for m in sorted(E) if ym(m) >= saq.RATE_START]
    F, _ = mm.load_factors(cfg["ff"], Path(S) / "markets" / "_ff", E)
    eng = saq.Engine(P, bm, months)
    out, _ = eng.run(saq.holdings_simple(R, "all", "SB"))
    out = out.set_index("me").loc[mm.period_months(months, "2012-01", "2099")]
    mine = float(np.prod(1 + out["net"]) ** (12 / len(out)) - 1)
    pub = pd.read_csv(ROOT / "data" / "markets" / ex / "backtest.csv")
    pub = pub[(pub["model"] == "boom") & (pub["universe"] == "all") & (pub["strategy"] == "SB")
              & (pub["variant"] == "base") & pub["period"].str.startswith("MAIN")]["cagr_net"]
    return dict(P=P[PCOLS], R=R[RCOLS], E=E, bm=bm, F=F, cur=cfg["cur"], bench=bsym, months=months,
                live_me=int(R["me"].max()),
                validation={"all_SB_2012_net_cagr_rerun": mine,
                            "all_SB_2012_net_cagr_published": float(pub.iloc[0]) if len(pub) else None},
                eod_dir=str(parts_dir / "eod"), fx_curs=sorted(mm.FX))


def load_fx(univ, cfg, api):
    curs = set(univ["currency"]) | {c for s in univ["stmt_curs"] for c in s.split(",") if c} | {cfg["cur"]}
    curs = {mm.SUB_UNITS.get(c, (c, 1))[0] for c in curs if c} - {"USD"}
    curs = {("EUR" if c in mm.LEGACY else c) for c in curs}
    for c in sorted(curs):
        x = api.eod(f"{c}USD.FOREX", max_age_days=3650)
        if x:
            mm.FX[c] = mm.series(x, "close")


def load(ex, S, workers, rebuild):
    d = Path(S) / "longshort" / ex
    if not rebuild and (d / "data.pkl").exists():
        with open(d / "data.pkl", "rb") as f:
            X = pickle.load(f)
    else:
        t0 = time.time()
        X = build_us(S) if ex == "US" else build_market(ex, S, workers)
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "data.pkl", "wb") as f:
            pickle.dump(X, f)
        print(f"{ex}: prepared in {time.time() - t0:.0f}s, validation {X['validation']}", flush=True)
    api = mm.Eodhd(Path(S) / "markets" / "_eodhd")
    mm.FX.clear()
    if ex != "US":
        for c in X.get("fx_curs", []):
            x = api.eod(f"{c}USD.FOREX", max_age_days=3650)
            if x:
                mm.FX[c] = mm.series(x, "close")
    # local short rate per month (annual yield at the entry day x days / 365)
    ser = []
    for s in RATES[ex]:
        x = api.eod(s, max_age_days=3650)
        if x:
            ser.append(mm.series(x, "close"))
    rf = {}
    for m, (e0, e1) in X["E"].items():
        v = np.nan
        for s_ in ser:
            if s_[0][0] <= e0:
                v = float(saq.series_at(s_, e0))
                break
        if not np.isfinite(v):
            v = float(ser[0][1][0])            # before the series starts: its first value (noted)
        rf[m] = v / 100 * (e1 - e0) / 365
    X["rf"] = rf
    X["rate_series"] = RATES[ex]
    X["rate_first"] = [saq.dstr(s_[0][0]) for s_ in ser]
    return X


# ---------------------------------------------------------------- daily data: entry-day tradability, short paths
def cn_limit(sym, name, day):
    code = sym.split(".")[0]
    if "ST" in str(name).upper().replace("STAR", "").split(" ")[0][:3]:
        return 0.05
    if code.startswith("688"):
        return 0.20
    if code.startswith("30") and day >= D("2020-08-24"):
        return 0.20
    return 0.10


def clean_path(dates, adj):
    """Remove one-day glitches (|move| >= 80% reversing within 5 days to within 20% of the level before)."""
    adj = adj.copy()
    lr = np.diff(np.log(adj))
    for j in np.flatnonzero(np.abs(lr) >= math.log(1.8)):
        b = j + 1
        back = adj[b:b + 6]
        if len(back) > 1 and np.any(np.abs(np.log(back[1:] / adj[j])) <= math.log(1.2)):
            adj[b] = adj[j]
    return adj


def daily_tables(X, ex):
    """TR[(m, sym)] = (traded on the entry day, entry-day move, limit) and SP[(m, sym)] = short-path stats."""
    P, R, E = X["P"], X["R"], X["E"]
    ss = R[R["rating"] == 0][["me", "symbol"]]
    mlist = sorted(E)
    pos = {m: i for i, m in enumerate(mlist)}
    short_keys = set()
    for m, s in zip(ss["me"], ss["symbol"]):
        if m in pos:
            for k in range(0, 4):                     # lingering positions (capacity) up to 3 months later
                if pos[m] + k < len(mlist):
                    short_keys.add((mlist[pos[m] + k], s))
    syms = set(P["symbol"])
    px = sb.load_prices(Path(X["eod_dir"]), syms)
    TR, SP = {}, {}
    names = dict(zip(P["symbol"], P["name"]))
    by_sym = P.groupby("symbol")["me"].apply(list).to_dict()
    for s, ms in by_sym.items():
        x = px.get(s)
        if x is None:
            continue
        dates, close, adj, vol = x
        ms = [m for m in ms if m in E]
        if not ms:
            continue
        e0 = np.array([E[m][0] for m in ms])
        i = np.searchsorted(dates, e0)
        ok = (i < len(dates)) & (i > 0)
        ii = np.minimum(i, len(dates) - 1)
        traded = ok & (dates[ii] == e0) & (vol[ii] > 0)
        mv = np.where(ok, adj[ii] / adj[np.maximum(ii - 1, 0)] - 1, np.nan)
        for m, t_, v_ in zip(ms, traded, mv):
            lim = cn_limit(s, names.get(s, ""), E[m][0]) if ex in ("SHG", "SHE") else None
            TR[(m, s)] = (bool(t_), float(v_), lim)
    adjc = {}
    for (m, s) in short_keys:
        x = px.get(s)
        if x is None or m not in E:
            continue
        if s not in adjc:
            adjc[s] = clean_path(x[0], x[2])
        dates, adj = x[0], adjc[s]
        e0, e1 = E[m]
        i0 = np.searchsorted(dates, e0, side="right") - 1
        if i0 < 0 or e0 - dates[i0] > 5:
            continue
        i1 = np.searchsorted(dates, e1, side="right") - 1
        seg = np.arange(i0, i1 + 1)
        cut = False
        if len(seg) > 1:
            gaps = np.flatnonzero(np.diff(dates[seg]) > 30)
            lr = np.diff(np.log(adj[seg]))
            crash = np.flatnonzero(lr <= math.log(0.2))
            stops = np.r_[gaps, crash]
            if len(stops):
                seg = seg[:int(stops.min()) + 1]
                cut = True
        path = adj[seg] / adj[i0]
        ended = cut or (e1 - dates[seg[-1]] > 5)
        r_end = float(path[-1] - 1)
        out = {"r_credit": r_end, "r_cons": max(r_end, 0.0) if ended else r_end, "ended": ended,
               "runup": float(path.max() - 1)}
        for k in (0.5, 1.0):
            hit = np.flatnonzero(path - 1 >= k)
            if len(hit):
                out[f"r_stop{int(k * 100)}"] = float(path[hit[0]] - 1)
                out[f"hit{int(k * 100)}"] = True
            else:
                out[f"r_stop{int(k * 100)}"] = out["r_cons"]
                out[f"hit{int(k * 100)}"] = False
        SP[(m, s)] = out
    return TR, SP


# ---------------------------------------------------------------- selection, fees, bans
def universes(R, ex):
    R = R.copy()
    R["L300"] = (R["mcap"] >= 300e6) & (R["adv"] >= 1e6)
    R["L1bn"] = (R["mcap"] >= 1e9) & (R["adv"] >= 5e6)
    minpx = 5.0 if ex == "US" else 0.5
    loc = (R["close"] >= minpx) & ~(R["m_r12"] <= -0.8)
    d = pd.to_datetime(R["me"], unit="D")
    rk = R.groupby("me")["mcap"].rank(ascending=False)
    if ex in ("SHG", "SHE"):
        nmax = np.select([d < "2010-04-01", d < "2013-01-01", d < "2019-08-01"], [0, 150, 400], 800)
        loc &= rk <= nmax
    if ex == "KO":
        loc &= ~((d >= "2021-05-03") & (d <= "2023-11-05")) | (rk <= 200)
    R["locate"] = loc
    R["S300"] = R["L300"] & loc
    R["S1bn"] = R["L1bn"] & loc
    for b in ("micro", "small", "mid", "large"):
        R["S_" + b] = R[b] & loc
    R["S_all"] = R["all"]
    R["fin"] = R["sector"].fillna("").str.contains("Financ")
    return R


def borrow_fee(mcap, r12, sig, ex):
    base = 0.003 if mcap >= 10e9 else 0.02 if mcap >= 2e9 else 0.05 if mcap >= 300e6 else 0.10
    flags = int(np.isfinite(r12) and r12 < -0.5) + int(np.isfinite(sig) and sig * math.sqrt(252) > 1.0) + int(mcap < 100e6)
    fee = base if flags == 0 else max(base, 0.15) if flags == 1 else 0.30
    if ex in ("SHG", "SHE"):
        fee = max(fee, 0.086)
    return fee


def banned(ex, day, fin):
    for a, b, scope in BANS.get(ex, []):
        if D(a) <= day <= D(b) and (scope == "all" or fin):
            return True
    return False


# ---------------------------------------------------------------- simulator
def fill(prev, target, cap, maxw, up_block, dn_block, total):
    """Weights moving from prev toward target, each trade <= cap[s], each weight <= maxw; shortfall of
    target names goes to other target names with room; returns weights (fractions of NAV)."""
    names = set(prev) | set(target)
    lo, hi, w = {}, {}, {}
    for s in names:
        p = prev.get(s, 0.0)
        c = cap.get(s, np.inf)
        lo[s] = p if s in dn_block else max(0.0, p - c)
        h = p if s in up_block else min(maxw, p + c)
        hi[s] = max(h, lo[s])
        w[s] = min(max(target.get(s, 0.0), lo[s]), hi[s])
    for _ in range(6):
        gap = total - sum(w.values())
        if gap <= 1e-9:
            break
        room = [s for s in target if hi[s] - w[s] > 1e-12]
        if not room:
            break
        add = gap / len(room)
        for s in room:
            w[s] += min(add, hi[s] - w[s])
    exc = sum(w.values()) - total
    if exc > 1e-9:
        red = {s: w[s] - lo[s] for s in names if w[s] - lo[s] > 1e-12 and s in target}
        tot = sum(red.values())
        if tot > 0:
            f = min(1.0, exc / tot)
            for s in red:
                w[s] -= red[s] * f
    return {s: v for s, v in w.items() if v > 1e-10}


def beta(y, x):
    y, x = np.asarray(y), np.asarray(x)
    ok = np.isfinite(y) & np.isfinite(x)
    if ok.sum() < 12:
        return np.nan
    return float(np.cov(y[ok], x[ok])[0, 1] / np.var(x[ok], ddof=1))


class Market:
    def __init__(self, ex, X, TR, SP):
        self.ex, self.X, self.TR, self.SP = ex, X, TR, SP
        self.E, self.bm, self.rf = X["E"], X["bm"], X["rf"]
        # months whose return window is empty are dropped: before the benchmark ETF starts the inherited
        # calendar of market_models.py has entry = exit (SHG / SHE: 2005-01..2012-03, CSI 300 ETF from 2012-05)
        self.months = [m for m in X["months"] if X["E"][m][1] > X["E"][m][0]]
        R = universes(X["R"], ex)
        self.R = R
        P = X["P"]
        bk = saq.bucket_of(P["mcap"].values)
        crate = pd.Series(bk).map(saq.COST).fillna(saq.COST["micro"]).values
        self.d = {}
        for m, g in P.assign(c_rate=crate).groupby("me"):
            self.d[m] = {s: (r, c, cb, cs, a, sg, mc) for s, r, c, cb, cs, a, sg, mc in
                         zip(g["symbol"], g["ret"], g["c_rate"], g["c_buy"], g["c_sell"], g["adv"], g["sig"], g["mcap"])}
        self.rg = {m: g for m, g in R.groupby("me")}
        self.info = {(m, s): (mc, r12, sg, fin, sec) for m, s, mc, r12, sg, fin, sec in
                     zip(R["me"], R["symbol"], R["mcap"], R["m_r12"], R["sig"], R["fin"], R["sector"])}

    def select(self, univ, kind, m):
        g = self.rg.get(m)
        if g is None:
            return []
        g = g[g[univ]]
        if kind == "SB":
            s = g.loc[g["rating"] == 4, "symbol"]
            return list(s) if len(s) else list(g["symbol"])
        if kind == "SS":
            return list(g.loc[g["rating"] == 0, "symbol"])
        if kind == "EXSS":
            return list(g.loc[g["rating"] != 0, "symbol"])
        if kind == "EW":
            return list(g["symbol"])
        raise ValueError(kind)

    def targets(self, names, total, maxw, sector_cap, m):
        if not names or total <= 0:
            return {}
        w0 = total / len(names)
        t = {s: min(w0, maxw) for s in names}
        if sector_cap:
            sec = {s: (self.info.get((m, s), (0, 0, 0, 0, "?"))[4] or "?") for s in names}
            tot = sum(t.values())
            for k in set(sec.values()):
                ks = [s for s in names if sec[s] == k]
                ws = sum(t[s] for s in ks)
                if ws > sector_cap * tot:
                    f = sector_cap * tot / ws
                    for s in ks:
                        t[s] *= f
        return t

    def run(self, v):
        """v: variant dict. Returns monthly DataFrame and short-position records."""
        ex, E, bm, rf = self.ex, self.E, self.bm, self.rf
        aum = v.get("aum", 10e6)
        part = v.get("part", 0.05)
        maxw = v.get("maxw", 0.05) or np.inf
        hedge = v["hedge"]
        mult = v.get("borrow", 1.0)
        rebate_on = v.get("rebate", True)
        stop = v.get("stop")
        rkey = "r_credit" if v.get("delist_credit") else "r_cons"
        if stop:
            rkey = f"r_stop{int(stop * 100)}"
        paper = v.get("paper", False)
        prevL, prevS, prevI = {}, {}, 0.0
        hist_L, hist_S, hist_b = [], [], []
        rows, srec = [], []
        for m in self.months:
            d = self.d.get(m, {})
            e0 = E[m][0]
            b_m, rf_m = bm[m], rf[m]
            # ---- hedge ratio
            h = 1.0
            if hedge in ("BN36", "BN12", "IDXB"):
                win = 36 if hedge != "BN12" else 12
                bl = beta(hist_L[-win:], hist_b[-win:])
                bs = beta(hist_S[-win:], hist_b[-win:])
                if hedge == "IDXB":
                    h = float(np.clip(bl, 0.3, 1.5)) if np.isfinite(bl) else 1.0
                elif np.isfinite(bl) and np.isfinite(bs) and bs > 0:
                    h = float(np.clip(bl / bs, 0.3, 1.5))
            # ---- targets
            Ln = self.select(v["long_u"], v["long_kind"], m) if v.get("long_u") else []
            tL = self.targets(Ln, 1.0, maxw, v.get("sector_cap"), m)
            # ---- capacity, tradability
            def caps(names, side):
                cap, upb, dnb = {}, set(), set()
                for s in names:
                    x = d.get(s)
                    if x is None:              # left the panel: forced exit at once
                        upb.add(s)
                        continue
                    if not paper:
                        if np.isfinite(x[4]) and x[4] > 0:
                            cap[s] = part * x[4] / aum
                        else:
                            cap[s] = 0.0
                        tr = self.TR.get((m, s))
                        if tr is not None:
                            if not tr[0]:
                                upb.add(s)
                                dnb.add(s)
                            elif tr[2] is not None and np.isfinite(tr[1]):
                                lim = tr[2] - 0.005
                                if tr[1] >= lim:          # limit-up: cannot buy (long up / short cover)
                                    (upb if side == "L" else dnb).add(s)
                                if tr[1] <= -lim:         # limit-down: cannot sell (long down / new short)
                                    (dnb if side == "L" else upb).add(s)
                    if side == "S" and banned(ex, e0, self.info.get((m, s), (0, 0, 0, False))[3]):
                        upb.add(s)
                return cap, upb, dnb
            if paper:
                wL = {s: w for s, w in tL.items()}
            else:
                cL, uL, dL = caps(set(prevL) | set(tL), "L")
                for s in set(prevL) - set(d):          # gone from the panel: exit
                    dL.discard(s)
                    cL[s] = np.inf
                wL = fill(prevL, tL, cL, maxw, uL, dL, sum(tL.values()))
            # hedges are sized on the long book actually held (it can be < 100% of NAV: 5% name cap, capacity);
            # a short-only book (no long universe) shorts h x NAV
            gL0 = sum(wL.values()) if v.get("long_u") else 1.0
            tS = {}
            if hedge in ("DN", "BN36", "BN12"):
                Sn = self.select(v["short_u"], "SS", m)
                Sn = [s for s in Sn if s in d]
                tS = self.targets(Sn, h * gL0, maxw, v.get("sector_cap"), m)
            idx_t = h * gL0 if hedge in ("IDX", "IDXB") else 0.0
            if paper:
                wS = {s: w for s, w in tS.items()}
            else:
                cS, uS, dS = caps(set(prevS) | set(tS), "S")
                for s in set(prevS) - set(d):
                    dS.discard(s)
                    cS[s] = np.inf
                wS = fill(prevS, tS, cS, maxw, uS, dS, sum(tS.values()))
            # ---- costs
            def tcost(prev, w, side):
                c, to = 0.0, 0.0
                for s in set(prev) | set(w):
                    t = abs(w.get(s, 0.0) - prev.get(s, 0.0))
                    if t <= 0:
                        continue
                    to += t
                    x = d.get(s)
                    if x is None:
                        c += t * 0.01
                        continue
                    up = w.get(s, 0.0) > prev.get(s, 0.0)
                    buy = up if side == "L" else not up
                    c += t * (x[1] + (x[2] if buy else x[3]))
                    if not paper and aum:
                        sg = x[5] if np.isfinite(x[5]) and x[5] > 0 else 0.03
                        c += t * sg * math.sqrt(t * aum / max(x[4], 1e3))
                return c, to
            costL, toL = tcost(prevL, wL, "L")
            costS, toS = tcost(prevS, wS, "S")
            costI = abs(idx_t - prevI) * COST_IDX
            # ---- returns
            L = 0.0
            rL = {}
            for s, w in wL.items():
                x = d.get(s)
                r = x[0] if x is not None and np.isfinite(x[0]) else b_m
                rL[s] = r
                L += w * r
            S, borrow, reb_base, stop_cost = 0.0, 0.0, 0.0, 0.0
            rS, closed = {}, set()
            mx, n100 = -np.inf, 0
            for s, w in wS.items():
                sp = self.SP.get((m, s))
                x = d.get(s)
                if sp is not None and not paper:
                    r = sp[rkey]
                    if stop and sp[f"hit{int(stop * 100)}"]:
                        closed.add(s)
                        stop_cost += w * (1 + r) * ((x[1] + x[2]) if x is not None else 0.01)
                    elif sp["ended"]:
                        closed.add(s)
                    run = sp["runup"]
                    rr = sp["r_credit"]
                else:
                    r = x[0] if x is not None and np.isfinite(x[0]) else (0.0 if not paper else b_m)
                    run = rr = r
                rS[s] = r
                S += w * r
                inf = self.info.get((m, s))
                mc, r12, sg = (inf[0], inf[1], inf[2]) if inf else ((x[6] if x is not None else 50e6), np.nan, np.nan)
                fee = borrow_fee(mc, r12, sg, ex) if not paper else 0.0
                borrow += w * fee * mult / 12
                if fee <= 0.003 and ex not in ("SHG", "SHE"):
                    reb_base += w
                mx = max(mx, rr)
                n100 += int(rr > 1.0)
                srec.append((m, s, w, rr, run, fee))
            borrow += idx_t * BORROW_IDX * mult / 12
            reb_base += idx_t
            rebate = reb_base * (rf_m - REBATE_SPREAD / 12) if (rebate_on and not paper) else 0.0
            I = idx_t * b_m
            cash = 1.0 - sum(wL.values())
            interest = cash * rf_m if not paper else 0.0
            cost = costL + costS + costI + stop_cost
            net = L - S - I + rebate + interest - borrow - cost
            hS = sum(wS.values()) + idx_t
            net_g = (net + hS * rf_m) / (1 + hS) if not paper else net / (1 + hS)
            gL = sum(wL.values())
            gS = sum(wS.values())
            ew_names = self.select(v["long_u"], "EW", m) if v.get("long_u") else []
            ew_r = np.nanmean([d[s][0] for s in ew_names if s in d]) if ew_names else np.nan
            rows.append({"me": m, "net": net, "net_gross_cap": net_g, "long_ret": L / gL if gL else np.nan,
                         "short_ret": S / gS if gS else np.nan, "ew_ret": ew_r, "bench": b_m, "rf": rf_m,
                         "long_exp": gL, "short_exp": gS, "idx_exp": idx_t, "h": h,
                         "n_long": len(wL), "n_short": len(wS), "n_long_target": len(tL), "n_short_target": len(tS),
                         "cost_long": costL, "cost_short": costS + costI + stop_cost, "borrow": borrow,
                         "rebate": rebate, "interest": interest, "turn_long": toL / 2, "turn_short": toS / 2,
                         "max_short_name": mx if np.isfinite(mx) else np.nan, "n_short_gt100": n100})
            if gL:
                hist_L.append(L / gL)
            else:
                hist_L.append(np.nan)
            hist_S.append(S / gS if gS else np.nan)
            hist_b.append(b_m)
            den = 1 + net
            prevL = {s: w * (1 + rL[s]) / den for s, w in wL.items()}
            prevS = {s: w * (1 + rS[s]) / den for s, w in wS.items() if s not in closed}
            prevI = idx_t * (1 + b_m) / den
        return pd.DataFrame(rows).set_index("me"), srec


# ---------------------------------------------------------------- variants
def variants(ex):
    V = []
    base = dict(aum=10e6, part=0.05, maxw=0.05, borrow=1.0, rebate=True)

    def add(name, **k):
        V.append({"name": name, **base, **k})
    for tag, lu, su in (("H", "L300", "S1bn"), ("U300", "L300", "S300"), ("U1bn", "L1bn", "S1bn")):
        add(f"{tag}_DN", long_u=lu, long_kind="SB", short_u=su, hedge="DN", group="core")
        add(f"{tag}_BN36", long_u=lu, long_kind="SB", short_u=su, hedge="BN36", group="core")
        add(f"{tag}_IDX", long_u=lu, long_kind="SB", hedge="IDX", group="core")
        add(f"{tag}_IDXB", long_u=lu, long_kind="SB", hedge="IDXB", group="core")
        if tag != "H":
            add(f"{tag}_LONG", long_u=lu, long_kind="SB", hedge="NONE", group="core")
            add(f"{tag}_EXSS", long_u=lu, long_kind="EXSS", hedge="NONE", group="core")
            add(f"{tag}_EW", long_u=lu, long_kind="EW", hedge="NONE", group="core")
    add("H_BN12", long_u="L300", long_kind="SB", short_u="S1bn", hedge="BN12", group="core")
    add("H_SHORTONLY", long_u=None, long_kind="SB", short_u="S1bn", hedge="DN", group="core")
    for hb in ("DN", "BN36"):
        h = dict(long_u="L300", long_kind="SB", short_u="S1bn", hedge=hb, group="sens")
        add(f"H_{hb}_borrow0x", **{**h, "borrow": 0.0})
        add(f"H_{hb}_borrow2x", **{**h, "borrow": 2.0})
        add(f"H_{hb}_rebate0", **{**h, "rebate": False})
        add(f"H_{hb}_aum1m", **{**h, "aum": 1e6})
        add(f"H_{hb}_aum100m", **{**h, "aum": 100e6})
        add(f"H_{hb}_part10", **{**h, "part": 0.10})
        add(f"H_{hb}_sector25", **{**h, "sector_cap": 0.25})
        add(f"H_{hb}_stop50", **{**h, "stop": 0.5})
        add(f"H_{hb}_stop100", **{**h, "stop": 1.0})
        add(f"H_{hb}_delist_credit", **{**h, "delist_credit": True})
        add(f"H_{hb}_nocap", **{**h, "maxw": None})
    add("H_IDXB_nocap", long_u="L300", long_kind="SB", hedge="IDXB", group="sens", maxw=None)
    add("U300_LONG_aum1m", long_u="L300", long_kind="SB", hedge="NONE", group="sens", aum=1e6)
    add("U300_LONG_aum100m", long_u="L300", long_kind="SB", hedge="NONE", group="sens", aum=100e6)
    add("U300_LONG_nocap", long_u="L300", long_kind="SB", hedge="NONE", group="sens", maxw=None)
    add("U300_DN_stop100", long_u="L300", long_kind="SB", short_u="S300", hedge="DN", group="sens", stop=1.0)
    for b in ("micro", "small", "mid", "large"):
        add(f"B_{b}_DN", long_u=b, long_kind="SB", short_u="S_" + b, hedge="DN", group="bucket")
    add("PAPER_all_DN", long_u="all", long_kind="SB", short_u="S_all", hedge="DN", group="paper", paper=True,
        maxw=None)
    add("PAPER_all_LONG", long_u="all", long_kind="SB", hedge="NONE", group="paper", paper=True, maxw=None)
    return V


# ---------------------------------------------------------------- statistics
def to_usd(r, E, cur):
    if cur == "USD":
        return r
    return mm.to_usd(r, E, cur)


def stats(o, F, E, cur, is_ls):
    n = len(o)
    if n < 12:
        return {}
    r = o["net"].values
    ex_ = r - o["rf"].values
    yrs = n / 12
    w = np.cumprod(1 + r)
    peak = np.maximum.accumulate(np.r_[1, w])[1:]
    mdd = float(np.min(w / peak - 1))
    vol = float(np.std(r, ddof=1) * math.sqrt(12))
    se = np.std(ex_, ddof=1) / math.sqrt(n)
    res = {"months": n, "cagr_net": float(w[-1] ** (1 / yrs) - 1),
           "cagr_gross_capital": float(np.prod(1 + o["net_gross_cap"].values) ** (1 / yrs) - 1),
           "vol": vol, "sharpe": float(np.mean(ex_) * 12 / vol) if vol > 0 else np.nan,
           "t_mean_excess": float(np.mean(ex_) / se) if se > 0 else np.nan,
           "mdd": mdd, "worst_month": float(r.min()), "best_month": float(r.max()),
           "beta_mkt": beta(r, o["bench"].values),
           "bench_cagr": float(np.prod(1 + o["bench"].values) ** (1 / yrs) - 1),
           "skew": float(pd.Series(ex_).skew()), "kurt": float(pd.Series(ex_).kurt() + 3),
           "sr_m": float(np.mean(ex_) / np.std(ex_, ddof=1))}
    for c in ("long_exp", "short_exp", "idx_exp", "h", "n_long", "n_short", "n_long_target", "n_short_target"):
        res["avg_" + c] = float(o[c].mean())
    res["months_short_active"] = float((o["short_exp"] > 0).mean())
    for c in ("cost_long", "cost_short", "borrow", "rebate", "interest", "turn_long", "turn_short"):
        res["ann_" + c] = float(o[c].mean() * 12)
    res["ann_long_leg"] = float(np.nanmean(o["long_ret"]) * 12)
    res["ann_short_leg"] = float(np.nanmean(o["short_ret"]) * 12)
    res["ann_ew"] = float(np.nanmean(o["ew_ret"]) * 12)
    res["ann_long_vs_ew"] = float(np.nanmean(o["long_ret"] - o["ew_ret"]) * 12)
    res["ann_ew_vs_short"] = float(np.nanmean(o["ew_ret"] - o["short_ret"]) * 12)
    res["ann_bench"] = float(o["bench"].mean() * 12)
    if F is not None:
        if is_ls:
            y = pd.Series(ex_, index=o.index)
        else:
            y = to_usd(o["net"], E, cur) - F["RF"].reindex(o.index)
        j = F.index.intersection(y.dropna().index)
        if len(j) >= 24:
            b, t, r2 = saq.nw_ols(y.loc[j].values, F.loc[j, ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "MOM"]].values)
            res.update({"ff_alpha_yr": float((1 + b[0]) ** 12 - 1), "ff_alpha_t": float(t[0]), "ff_b_mkt": float(b[1]),
                        "ff_b_smb": float(b[2]), "ff_b_hml": float(b[3]), "ff_b_mom": float(b[6]), "ff_t_mom": float(t[6]),
                        "ff_r2": float(r2), "ff_months": len(j)})
    return res


def drawdowns(o, k=3):
    w = pd.Series(np.cumprod(1 + o["net"].values), index=o.index)
    out = []
    peak_v, peak_i, cur = 1.0, None, None
    vals = list(w.items())
    episodes = []
    start = None
    trough_v, trough_i = 1.0, None
    for m, v in vals:
        if v >= peak_v:
            if start is not None:
                episodes.append((start, trough_i, m, trough_v / peak_v - 1))
                start = None
            peak_v, peak_i = v, m
            trough_v, trough_i = v, m
        else:
            if start is None:
                start = peak_i
                trough_v, trough_i = v, m
            if v < trough_v:
                trough_v, trough_i = v, m
    if start is not None:
        episodes.append((start, trough_i, None, trough_v / peak_v - 1))
    episodes.sort(key=lambda e: e[3])
    for s, t, r, dd in episodes[:k]:
        out.append({"peak": hold_ym(s) if s is not None else "start", "trough": hold_ym(t),
                    "recovered": hold_ym(r) if r is not None else "not yet", "depth": dd})
    return out


def dsr(sr, srs, n, skew, kurt):
    """Deflated Sharpe ratio: P(true SR > SR0), SR0 = expected max of len(srs) trials."""
    N = len(srs)
    if N < 2 or n < 12:
        return np.nan
    v = np.var(srs, ddof=1)
    g = 0.5772156649
    sr0 = math.sqrt(v) * ((1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * math.e)))
    den = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-9))
    return float(norm.cdf((sr - sr0) * math.sqrt(n - 1) / den))


# ---------------------------------------------------------------- live holdings
def live(mk, v, h_last, X):
    m = X["live_me"]
    g = mk.rg.get(m)
    if g is None:
        return []
    rows = []
    gi = g.set_index("symbol")
    aum = v["aum"]
    gl = 1.0
    for side, names in (("long", mk.select(v["long_u"], "SB", m)), ("short", mk.select(v["short_u"], "SS", m))):
        total = 1.0 if side == "long" else h_last * gl          # the short is sized on the long book held
        t = mk.targets(names, total, v["maxw"], None, m)
        cap = {s: v["part"] * gi.loc[s, "adv"] / aum for s in t}
        upb = set()
        if side == "short" and banned(mk.ex, m + 1, False):
            upb = set(t)
        w = fill({}, t, cap, v["maxw"], upb, set(), sum(t.values()))
        if side == "long":
            gl = sum(w.values())
        for s in names:
            x = gi.loc[s]
            rows.append({"market": mk.ex, "rating_date": saq.dstr(m), "side": side, "symbol": s, "name": x["name"],
                         "sector": x["sector"], "mcap_usd_m": x["mcap"] / 1e6, "adv_usd_m": x["adv"] / 1e6,
                         "close_usd": x["close"], "score": x["score"], "ret_12m": x["m_r12"],
                         "target_weight": t.get(s, 0.0), "weight_at_10m": w.get(s, 0.0),
                         "borrow_fee_assumed": borrow_fee(x["mcap"], x["m_r12"], x["sig"], mk.ex) if side == "short" else np.nan,
                         "hedge_ratio": h_last if side == "short" else np.nan})
    return rows


# ---------------------------------------------------------------- main
def run_market(ex, S, workers, rebuild):
    t0 = time.time()
    X = load(ex, S, workers, rebuild)
    TR, SP = daily_tables(X, ex)
    mk = Market(ex, X, TR, SP)
    print(f"{ex}: data ready {time.time() - t0:.0f}s ({len(TR)} entry checks, {len(SP)} short paths)", flush=True)
    F = X["F"]
    res, yr, ddr, crash, sq, lv = [], [], [], [], [], []
    outs = {}
    for v in variants(ex):
        o, srec = mk.run(v)
        outs[v["name"]] = o
        is_ls = v["hedge"] != "NONE"
        for pn, lo, hi in PERIODS:
            ms = [m for m in o.index if lo <= ym(m) <= hi]
            s_ = stats(o.loc[ms], F, X["E"], X["cur"], is_ls)
            if s_:
                res.append({"market": ex, "variant": v["name"], "group": v["group"], "hedge": v["hedge"],
                            "long_u": v.get("long_u"), "short_u": v.get("short_u"), "period": pn, **s_})
        o2 = o.assign(year=[hold_ym(m)[:4] for m in o.index])
        for y, g in o2.groupby("year"):
            yr.append({"market": ex, "variant": v["name"], "year": y, "months": len(g),
                       "net": float(np.prod(1 + g["net"]) - 1), "long_leg": float(np.prod(1 + g["long_ret"].fillna(0)) - 1),
                       "short_leg": float(np.prod(1 + g["short_ret"].fillna(0)) - 1),
                       "bench": float(np.prod(1 + g["bench"]) - 1), "avg_short_exp": float(g["short_exp"].mean())})
        o12 = o.loc[[m for m in o.index if ym(m) >= "2012-01"]]
        for k, e in enumerate(drawdowns(o12)):
            ddr.append({"market": ex, "variant": v["name"], "period": "2012-latest", "rank": k + 1, **e})
        for k, e in enumerate(drawdowns(o)):
            ddr.append({"market": ex, "variant": v["name"], "period": "2005-latest", "rank": k + 1, **e})
        hm = {hold_ym(m): m for m in o.index}
        for wn, mons in CRASH:
            ms = [hm[x] for x in mons if x in hm]
            if not ms:
                continue
            g = o.loc[ms]
            crash.append({"market": ex, "variant": v["name"], "window": wn, "months": len(ms),
                          "net": float(np.prod(1 + g["net"]) - 1),
                          "long_leg": float(np.prod(1 + g["long_ret"].fillna(0)) - 1),
                          "short_leg_stocks": float(np.prod(1 + g["short_ret"].fillna(0)) - 1),
                          "bench": float(np.prod(1 + g["bench"]) - 1), "avg_short_exp": float(g["short_exp"].mean())})
        if v["name"] in ("H_DN", "H_BN36", "U300_DN", "B_micro_DN", "B_small_DN", "PAPER_all_DN", "H_SHORTONLY"):
            sr = pd.DataFrame(srec, columns=["me", "symbol", "w", "r", "runup", "fee"])
            sr = sr[sr["me"].map(ym) >= "2012-01"]
            if len(sr):
                per_m = sr.groupby("me")
                top = sr.sort_values("r", ascending=False).head(5)
                sq.append({"market": ex, "variant": v["name"], "short_positions_2012": len(sr),
                           "max_month_gain_any_short": float(sr["r"].max()),
                           "max_intramonth_runup": float(sr["runup"].max()),
                           "share_positions_gt50": float((sr["r"] > 0.5).mean()),
                           "share_positions_gt100": float((sr["r"] > 1.0).mean()),
                           "share_months_any_gt100": float(per_m["r"].max().gt(1.0).mean()),
                           "share_months_any_runup_gt100": float(per_m["runup"].max().gt(1.0).mean()),
                           "worst_single_name_nav_hit": float((sr["w"] * sr["r"]).max()),
                           "avg_borrow_fee": float(np.average(sr["fee"], weights=sr["w"])),
                           "top5": "; ".join(f"{s} {hold_ym(m)} {r:+.0%}" for s, m, r in
                                             zip(top["symbol"], top["me"], top["r"]))})
        if v["name"] in ("H_BN36", "H_DN"):
            lv += [dict(r, variant=v["name"]) for r in live(mk, v, float(o["h"].iloc[-1]) if v["hedge"] == "BN36" else 1.0, X)
                   if v["name"] == "H_BN36" or r["side"] == "short"]
    info = {"validation": X["validation"], "benchmark": X["bench"], "currency": X["cur"],
            "rate_series": X["rate_series"], "rate_first": X["rate_first"], "live_rating_date": saq.dstr(X["live_me"]),
            "last_return_month": hold_ym(max(o.index)), "factors": bool(F is not None),
            "short_paths_ended": int(sum(1 for x in SP.values() if x["ended"])), "short_paths": len(SP)}
    print(f"{ex}: done {time.time() - t0:.0f}s", flush=True)
    return res, yr, ddr, crash, sq, lv, info, outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--markets", default=",".join(MARKETS))
    ap.add_argument("--scratch", default=os.environ.get("SA_SCRATCH", "scratch"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.summary_only:
        write_summary(OUT)
        return
    allr = {k: [] for k in ("res", "yr", "dd", "crash", "sq", "lv")}
    infos = {}
    for ex in a.markets.split(","):
        r = run_market(ex, a.scratch, a.workers, a.rebuild)
        for k, x in zip(("res", "yr", "dd", "crash", "sq", "lv"), r[:6]):
            allr[k] += x
        infos[ex] = r[6]
        with open(Path(a.scratch) / "longshort" / ex / "monthly.pkl", "wb") as f:
            pickle.dump(r[7], f)
    RES = pd.DataFrame(allr["res"])
    # multiple testing over every (market, variant) 2012+ test
    m12 = RES["period"] == "2012-latest"
    n_tests = int(m12.sum())
    t_bonf = float(norm.ppf(1 - 0.05 / (2 * n_tests)))
    RES["bonferroni_t"] = t_bonf
    RES["dsr"] = np.nan
    for (ex, pn), g in RES.groupby(["market", "period"]):
        srs = g["sr_m"].dropna().values
        for i, x in g.iterrows():
            RES.loc[i, "dsr"] = dsr(x["sr_m"], srs, x["months"], x["skew"], x["kurt"])
    RES.to_csv(OUT / "results.csv", index=False, float_format="%.6g")
    pd.DataFrame(allr["yr"]).to_csv(OUT / "yearly.csv", index=False, float_format="%.6g")
    pd.DataFrame(allr["dd"]).to_csv(OUT / "drawdowns.csv", index=False, float_format="%.6g")
    pd.DataFrame(allr["crash"]).to_csv(OUT / "crash_windows.csv", index=False, float_format="%.6g")
    pd.DataFrame(allr["sq"]).to_csv(OUT / "squeeze.csv", index=False, float_format="%.6g")
    pd.DataFrame(allr["lv"]).to_csv(OUT / "live_holdings.csv", index=False, float_format="%.6g")
    import subprocess
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    meta = {"run_date": dt.date.today().isoformat(), "git_sha": sha, "script": "scripts/long_short_backtest.py",
            "markets": infos, "variants_per_market": len(variants("US")), "tests_2012": n_tests,
            "bonferroni_t_5pct_two_sided": t_bonf,
            "headline": "H_BN36: long Strong Buy (>= $300m, ADV >= $1m), short Strong Sell (>= $1bn, ADV >= $5m, "
                        "locate rule), beta-neutral (36m), $10m AUM, 5% ADV per trade, 5% max per name, full costs",
            "variants": [{k: (v if not isinstance(v, float) or np.isfinite(v) else None) for k, v in x.items()}
                         for x in variants("US")]}
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False, default=str))
    write_summary(OUT)


def pc(x, nd=1, sign=False):
    if x is None or not np.isfinite(x):
        return ""
    return f"{x * 100:{'+' if sign else ''}.{nd}f}%"


def f2(x, nd=2):
    return "" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


VAR_ZH = {"DN": "美元中性 100/100", "BN36": "贝塔中性 (36 个月)", "BN12": "贝塔中性 (12 个月)",
          "IDX": "多 SB + 空指数 ETF 100%", "IDXB": "多 SB + 空指数 (按多头贝塔)", "LONG": "只做多 SB",
          "EXSS": "只做多 全池去掉 SS", "EW": "只做多 全池等权", "SHORTONLY": "只做空 SS (现金抵押)"}
MK_ZH = {"US": "美国", "LSE": "伦敦", "TO": "多伦多", "XETRA": "德国", "PA": "巴黎", "HK": "香港", "AU": "澳洲",
         "KO": "韩国 KOSPI", "SHG": "上海", "SHE": "深圳"}


def write_summary(out):
    R = pd.read_csv(out / "results.csv")
    C = pd.read_csv(out / "crash_windows.csv")
    Q = pd.read_csv(out / "squeeze.csv")
    LV = pd.read_csv(out / "live_holdings.csv")
    M = json.loads((out / "meta.json").read_text())
    mk = [m for m in MARKETS if m in set(R["market"])]
    r12 = R[R["period"] == "2012-latest"].set_index(["market", "variant"])
    tb = M["bonferroni_t_5pct_two_sided"]

    def row(ex, v, extra=()):
        if (ex, v) not in r12.index:
            return None
        x = r12.loc[(ex, v)]
        return [MK_ZH[ex], pc(x["cagr_net"]), pc(x["cagr_gross_capital"]), pc(x["vol"]), pc(x["mdd"]), pc(x["worst_month"]),
                f2(x["sharpe"]), f2(x["beta_mkt"]), pc(x.get("ff_alpha_yr"), sign=True), f2(x.get("ff_alpha_t")),
                f2(x["dsr"]), f"{x['avg_n_long']:.0f} / {x['avg_n_short']:.0f}", pc(x["avg_long_exp"], 0), pc(x["avg_short_exp"] + x["avg_idx_exp"], 0),
                *extra]
    H = ["市场", "年化(净,按权益)", "年化(按总敞口资本)", "波动", "最大回撤", "最差月", "夏普", "市场贝塔", "FF alpha", "alpha t",
         "DSR", "多/空 只数", "多头敞口", "空头敞口"]
    L = [TEXT_HEAD.strip(), ""]
    L.append("## 1. 最现实的版本 (H_BN36):多 ≥$3 亿 Strong Buy、空 ≥$10 亿可融券 Strong Sell,贝塔中性,1000 万美元,全成本 — 2012 至今\n")
    L.append(md(H, [r for r in (row(e, "H_BN36") for e in mk) if r]))
    L.append("\n同样设置的美元中性版本 (H_DN):\n")
    L.append(md(H, [r for r in (row(e, "H_DN") for e in mk) if r]))
    L.append("\n实际可行的替代:多 Strong Buy + 空指数 ETF(按多头贝塔对冲,H_IDXB)以及只做多 (U300_LONG):\n")
    L.append(md(H, [r for r in (row(e, "H_IDXB") for e in mk) if r]))
    L.append("")
    L.append(md(H, [r for r in (row(e, "U300_LONG") for e in mk) if r]))
    L.append(f"\n`DSR` = 去通胀夏普比率(同一市场、同一期间所有变体当作试验次数);Bonferroni:全部 {M['tests_2012']} 个 2012+ 检验,"
             f"5% 双侧需要 |t| > {tb:.2f}。`年化(按总敞口资本)` = 资本等于多头 + 空头市值(不加杠杆),多出的资本赚本地短期利率。\n")
    # live
    L.append("## 2. 最新可交易持仓 (H_BN36,按 1000 万美元容量)\n")
    if len(LV):
        lv = LV[LV["variant"] == "H_BN36"]
        rows = []
        for ex in mk:
            g = lv[lv["market"] == ex]
            if not len(g):
                continue
            lo, sh = g[g["side"] == "long"], g[g["side"] == "short"]
            rows.append([MK_ZH[ex], g["rating_date"].iloc[0], len(lo), pc(lo["weight_at_10m"].sum(), 0), len(sh),
                         pc(sh["weight_at_10m"].sum(), 0), f2(sh["hedge_ratio"].iloc[0] if len(sh) else np.nan),
                         " ".join(sh.sort_values("weight_at_10m", ascending=False)["symbol"].head(8))])
        L.append(md(["市场", "评级日", "多头只数", "多头仓位", "空头只数", "空头仓位", "对冲比例", "空头示例"], rows))
        us = lv[(lv["market"] == "US")]
        if len(us):
            L.append("\n美国明细(完整列表见 `live_holdings.csv`,含市值、成交额、假设融券费):\n")
            for side in ("long", "short"):
                g = us[us["side"] == side].sort_values("score", ascending=side == "short")
                L.append(f"* {'多头' if side == 'long' else '空头'} ({len(g)}): " +
                         ", ".join(f"{s.replace('.US', '')} {w * 100:.1f}%" for s, w in zip(g["symbol"], g["weight_at_10m"])))
    L.append("")
    # core table per market
    L.append("## 3. 各市场全部主要变体 (2012 至今,净值,1000 万美元)\n")
    for ex in mk:
        rows = []
        for v in ["H_DN", "H_BN36", "H_BN12", "H_IDX", "H_IDXB", "U300_DN", "U300_BN36", "U1bn_DN", "U1bn_BN36",
                  "U300_LONG", "U300_EXSS", "U300_EW", "U1bn_LONG", "H_SHORTONLY", "PAPER_all_DN", "PAPER_all_LONG"]:
            if (ex, v) in r12.index:
                x = r12.loc[(ex, v)]
                rows.append([v, pc(x["cagr_net"]), pc(x["vol"]), pc(x["mdd"]), f2(x["sharpe"]), f2(x["beta_mkt"]),
                             pc(x.get("ff_alpha_yr"), sign=True), f2(x.get("ff_alpha_t")), f2(x["t_mean_excess"]),
                             f"{x['avg_n_long']:.0f}/{x['avg_n_short']:.0f}", pc(x["months_short_active"], 0)])
        L.append(f"### {MK_ZH[ex]} ({ex})\n")
        L.append(md(["变体", "年化", "波动", "最大回撤", "夏普", "贝塔", "FF alpha", "alpha t", "均值 t", "多/空只数",
                     "有空头的月份"], rows))
        L.append("")
    # decomposition
    L.append("## 4. 多空价差来自哪条腿 (H_DN 与 PAPER_all_DN,2012 至今,算术年化)\n")
    rows = []
    for ex in mk:
        for v in ("H_DN", "PAPER_all_DN"):
            if (ex, v) in r12.index:
                x = r12.loc[(ex, v)]
                rows.append([MK_ZH[ex], v, pc(x["ann_long_vs_ew"], sign=True), pc(x["ann_ew_vs_short"], sign=True),
                             pc(x["ann_cost_long"]), pc(x["ann_cost_short"]), pc(x["ann_borrow"]), pc(x["ann_rebate"]),
                             pc(x["cagr_net"])])
    L.append(md(["市场", "变体", "多头 vs 多头池等权", "多头池等权 vs 空头", "多头成本", "空头交易成本", "融券费", "利息返还",
                 "净年化"], rows))
    L.append("\n(第二、三列相加就是毛价差;空头列为正 = 做空赚钱。注意空头一侧用算术月均:Strong Sell 组的几何年化落后主要是高波动带来的"
             "「波动拖累」,做空者每月再平衡拿不到这部分。)\n")
    # sensitivity
    L.append("## 5. 敏感性 (H_DN / H_BN36,2012 至今净年化)\n")
    sens = ["", "_borrow0x", "_borrow2x", "_rebate0", "_aum1m", "_aum100m", "_part10", "_sector25", "_stop50", "_stop100",
            "_delist_credit", "_nocap"]
    lab = ["基准", "融券费 0x", "融券费 2x", "无利息返还", "AUM 100 万", "AUM 1 亿", "单笔 ≤10% ADV", "行业上限 25%",
           "空头 +50% 止损", "空头 +100% 止损", "退市空头计收益", "不设单票 5% 上限"]
    for hb in ("DN", "BN36"):
        rows = []
        for ex in mk:
            rr = [MK_ZH[ex]]
            for sfx in sens:
                v = f"H_{hb}{sfx}"
                rr.append(pc(r12.loc[(ex, v), "cagr_net"]) if (ex, v) in r12.index else "")
            rows.append(rr)
        L.append(f"### H_{hb}\n")
        L.append(md(["市场"] + lab, rows))
        L.append("")
    rows = []
    for ex in mk:
        rows.append([MK_ZH[ex]] + [pc(r12.loc[(ex, v), "cagr_net"]) if (ex, v) in r12.index else "" for v in
                                   ("U300_LONG_aum1m", "U300_LONG", "U300_LONG_aum100m", "U300_LONG_nocap",
                                    "H_IDXB", "H_IDXB_nocap")] +
                    [f"{r12.loc[(ex, 'U300_LONG_aum100m'), 'avg_n_long']:.0f}" if (ex, "U300_LONG_aum100m") in r12.index else ""])
    L.append("只做多 Strong Buy (≥$3 亿) 的容量:\n")
    L.append(md(["市场", "AUM 100 万", "AUM 1000 万", "AUM 1 亿", "不设 5% 上限 (1000 万)", "多SB空指数 H_IDXB",
                 "H_IDXB 不设上限", "1 亿时平均持股数"], rows))
    L.append("")
    # buckets
    L.append("## 6. 按市值组的美元中性多空 (组内做多 SB、做空可融券 SS,1000 万美元,2012 至今)\n")
    rows = []
    for ex in mk:
        rr = [MK_ZH[ex]]
        for b in ("micro", "small", "mid", "large"):
            v = f"B_{b}_DN"
            if (ex, v) in r12.index:
                x = r12.loc[(ex, v)]
                rr.append(f"{pc(x['cagr_net'])} (空头 {pc(x['ann_ew_vs_short'], sign=True)}, {x['avg_n_short']:.0f} 只)")
            else:
                rr.append("")
        rows.append(rr)
    L.append(md(["市场", "微盘 $50m-$300m", "小盘 $300m-$2bn", "中盘 $2bn-$10bn", "大盘 >$10bn"], rows))
    L.append("\n括号内:组内等权减空头组合的算术年化(做空毛收益,未扣成本)与平均空头只数。\n")
    # crash
    L.append("## 7. 动量崩溃 / 逼空窗口 (各腿累计收益;空头腿为被做空股票本身的涨跌,正数 = 空头亏钱)\n")
    rows = []
    for ex in mk:
        for v in ("H_BN36", "H_DN", "PAPER_all_DN"):
            g = C[(C["market"] == ex) & (C["variant"] == v)]
            for _, x in g.iterrows():
                rows.append([MK_ZH[ex], v, x["window"], pc(x["long_leg"]), pc(x["short_leg_stocks"]), pc(x["bench"]),
                             pc(x["net"]), pc(x["avg_short_exp"], 0)])
    L.append(md(["市场", "变体", "窗口", "多头腿", "空头股票", "指数", "组合净值", "空头敞口"], rows))
    L.append("")
    # squeeze
    L.append("## 8. 空头单票爆雷 / 逼空 (2012 至今)\n")
    rows = []
    for _, x in Q.iterrows():
        rows.append([MK_ZH.get(x["market"], x["market"]), x["variant"], int(x["short_positions_2012"]),
                     pc(x["max_month_gain_any_short"], 0), pc(x["max_intramonth_runup"], 0), pc(x["share_positions_gt100"], 2),
                     pc(x["share_months_any_gt100"], 1), pc(x["worst_single_name_nav_hit"]), pc(x["avg_borrow_fee"]), x["top5"]])
    L.append(md(["市场", "变体", "空头持仓数", "单票最大月涨幅", "单票最大月内涨幅", "持仓月涨 >100% 占比",
                 "有票涨 >100% 的月份占比", "单票最大净值损失", "平均融券费", "最大的 5 次"], rows))
    L.append("")
    # periods
    L.append("## 9. 其他期间 (H_BN36 / H_IDXB / U300_LONG 净年化 · 夏普)\n")
    rows = []
    for ex in mk:
        rr = [MK_ZH[ex]]
        for pn in ("2018-latest", "2005-2011 survivor-biased"):
            for v in ("H_BN36", "H_IDXB", "U300_LONG"):
                x = R[(R["market"] == ex) & (R["variant"] == v) & (R["period"] == pn)]
                rr.append(f"{pc(x['cagr_net'].iloc[0])} · {f2(x['sharpe'].iloc[0])}" if len(x) else "")
        rows.append(rr)
    L.append(md(["市场", "2018+ BN36", "2018+ IDXB", "2018+ 只做多", "2005-11 BN36", "2005-11 IDXB", "2005-11 只做多"], rows))
    L.append("\n2005-2011 有幸存者偏差(美国 2009 年前、海外 2017 年前退市公司缺失,对空头一侧尤其不利:破产的空头标的缺失),只作参考。\n")
    L.append(TEXT_TAIL.strip())
    L.append("")
    L.append("## 附:验证与数据\n")
    rows = []
    for ex in mk:
        x = M["markets"][ex]
        v = x["validation"]
        rows.append([ex, f"{pc(v['all_SB_2012_net_cagr_rerun'], 2)} / {pc(v['all_SB_2012_net_cagr_published'], 2)}",
                     x["benchmark"], ", ".join(x["rate_series"]) + " (from " + ", ".join(x["rate_first"]) + ")",
                     x["live_rating_date"], x["last_return_month"], f"{x['short_paths_ended']}/{x['short_paths']}"])
    L.append(md(["市场", "复算 all/SB 2012+ 净年化 / 已发布", "指数", "短期利率序列", "最新评级日", "最后收益月",
                 "提前结束的空头路径"], rows))
    (out / "summary_zh.md").write_text("\n".join(L) + "\n")


TEXT_HEAD = """
# SA Quant 复制版:做多 Strong Buy / 做空 Strong Sell 的可交易回测

脚本 `scripts/long_short_backtest.py`(2026-12-13)。评级完全沿用 `sa_quant_replica.py`(美国)和 `market_models.py`(海外),
加载时重算的 all/Strong Buy 2012+ 净年化与已发布结果逐位一致(附表)。所有数字是**复制版**评级,不是 SA 的真实评级。
结果文件:`results.csv`(每个市场 × 变体 × 期间)、`yearly.csv`、`drawdowns.csv`、`crash_windows.csv`、`squeeze.csv`、
`live_holdings.csv`、`meta.json`(全部假设和变体定义)。

## 结论

**一句话:做多 Strong Buy / 做空 Strong Sell 在真实约束下不可行;多 Strong Buy + 空指数也没有赚到钱(A 股例外但无法验证)。**

1. **最现实的版本(H_BN36:多 ≥$3 亿流动性好的 Strong Buy,空 ≥$10 亿、日成交 ≥$500 万、可融券的 Strong Sell,36 个月贝塔中性,
   1000 万美元,全部成本)2012 年至今:** 美国 **-7.1%/年**(波动 13.5%,最大回撤 -72%,夏普 -0.61,FF5+动量 alpha -10.7%,
   t -4.0);美元中性(H_DN)-14.0%/年(回撤 -92%)。海外:伦敦 +1.4%、多伦多 +3.2%、德国 -0.5%、巴黎 -0.4%、香港 +3.8%、
   澳洲 +2.5%、韩国 -2.5%、上海 +5.6%、深圳 +4.6%;有因子的市场 alpha 全部为负(t -0.6 到 -2.4)。
2. **海外根本建不出一个多空组合。** ≥$10 亿且可融券的 Strong Sell 平均只有 2-5 只(A 股约 10 只),单票上限 5% 下空头敞口只有
   7%-20%,≥$3 亿的 Strong Buy 也只有 8-35 只(巴黎、德国多头仓位只有 29%、36%,其余是现金)。所以海外的「多空」实际是一个带
   少量空头的多头组合(市场贝塔 0.1-0.7)。放开 5% 上限(集中在 2-5 只空头上)结果更差(德国 -13.9%、巴黎 -4.4%、韩国 -6.8%)。
3. **价差从哪里来、为什么赚不到。** 复制版报告里「Strong Sell 每年落后同组 10-15%」是**几何年化**之差;Strong Sell 组合波动很高
   (美国全池 33%),几何年化被「波动拖累」压低,做空者每月再平衡只能赚到**算术**收益差。美国全池:SS 几何 3.9% vs 等权 11.1%
   (差 7.2 个百分点),算术 9.3% vs 12.7%(差 3.5)。而且落后集中在微盘、小盘和难借的股票:≥$10 亿可融券的 SS 只比多头池等权
   低 0.8%/年(算术),≥$3 亿低 3.6%。美国 H_DN 的毛价差约 3%/年(多头 +2.2%、空头 +0.8%),成本约 17%/年:多头交易 4.3%、
   空头交易 7.4%(SS 名单每年换手约 5 倍,都是高波动股票,冲击成本大)、融券费 5.3%(按设定的费率表,其中很多 ≥$10 亿的 SS
   因为一年跌超 50% 或波动超 100% 被判为难借)。**即使融券费为 0、不受容量和可融券限制(PAPER_all_DN),美国也是 -5.7%/年。**
4. **融券费敏感性(2012+,H_BN36 0x / 1x / 2x):** 美国 -3.6% / -7.1% / -10.6%;美元中性 -9.2% / -14.0% / -18.5%;上海
   9.7% / 5.6% / 1.6%,深圳 8.8% / 4.6% / 0.7%;其他海外市场空头敞口小,差别在 1 个百分点以内。没有利息返还几乎没有影响
   (一般担保品档位的空头很少)。
5. **动量崩溃 / 逼空窗口(美国 H_BN36,累计):** 2009 年 3-5 月被做空股票 +73%、多头 +34%,组合 -4.7%(当时 ≥$10 亿的 SS 少,
   空头敞口只有 52%);2016 年 2-4 月 -19.6%;2020 年 11 月疫苗行情 -13.3%(SS 股票 +32%,多头 +10%);2021 年 1 月 meme 逼空
   +1.7%(多头 +10.4% 抵消了 SS +11.8%)。纸面全池美元中性在这四个窗口分别是 -37%、-22%、-22%、-14%。海外 2009 年和 2020-11
   的 SS 股票也普遍上涨约 20%-110%(多伦多 2009 年 +111%)。
6. **单票爆雷:** 美国 ≥$10 亿空头 2012 年以来 4,900 个持仓月里最大单月涨幅 +200%(IMMU 2020-04),涨超 100% 的持仓 0.17%,
   3.4% 的月份至少有一只;单票最多吃掉 10% 净值(5% 仓位 × +200%)。≥$3 亿空头 10.7% 的月份有一只涨超 100%,微盘空头 13%
   (最大 +1522%,疑似数据错误,见假设 10)。+50% / +100% 止损对结果影响很小(美国 H_DN -13.5% / -13.4% vs -14.0%;
   H_BN36 -7.3% / -6.9% vs -7.1%):亏损不是来自少数逼空,而是来自持续的小额亏损加成本。
7. **多 Strong Buy + 空指数(H_IDXB,按多头贝塔对冲)是更可行的做法,但同样没有超额:** 美国 -5.0%/年(波动 9.3%,alpha -4.0%,
   t -3.1),伦敦 +0.8%、多伦多 -1.3%、德国 -1.7%、巴黎 -1.0%、香港 -0.4%、澳洲 -0.3%、韩国 -6.0%;只有 A 股为正:上海 +8.4%
   (夏普 0.53,最大回撤 -14%)、深圳 +7.8%。问题出在多头本身:复制版 ≥$3 亿 Strong Buy 扣成本后美国 9.4%/年,跑输标普 500
   (约 14%)和同池等权(10.3%)。A 股的正结果没有因子回归(小盘/反转风格可能解释大部分),指数对冲按 ETF 计,没有计入
   中证 500/1000 期货的贴水,只能算参考。
8. **容量:** 只做多 Strong Buy(≥$3 亿)在 100 万 / 1000 万 / 1 亿美元规模下,美国 10.3% / 9.4% / 8.2%;海外 1 亿美元时持股
   数只有 10-50 只(A 股 90-120 只)。多空组合 100 万美元时美国 H_BN36 -4.9%,1 亿美元 -7.1%。
9. **多重检验:** 530 个 2012+ 检验,Bonferroni 5% 需要 |t| > 3.90。没有任何正收益变体通过;通过的只有美国的负结果
   (美元中性、微盘/小盘多空、2x 融券费,alpha t -4 到 -5.8)。多空组合里均值 t 最高的是上海 H_IDXB 2.0(DSR 0.57)。
10. **期间:** 2018 年以来 H_BN36:美国 -7.7%、多伦多 +5.1%、其余 -5.6% 到 +2.2%;2005-2011(有幸存者偏差)美国 -6.1%。
    A 股的沪深 300 ETF 2012-05 才有,2012-04 之前没有样本。

**建议:** 不要把复制版的 Strong Sell 当作做空信号来交易:能借到、能做大的那部分(≥$10 亿)几乎没有价差,有价差的部分(微盘、
暴跌股)借不到、成本高、逼空风险大。复制版评级的空头信息最多用作多头组合的排除规则,但在 ≥$3 亿流动性池里,去掉 SS 的等权
和全池等权几乎一样(美国 10.4% vs 10.3%)。如果一定要对冲,用指数(期货/ETF)而不是个股做空;但先要有一个扣成本后能跑赢
指数的多头,复制版的 Strong Buy 在美国和多数海外市场还不是。

**最新持仓(第 2 节)只是按规则生成的「如果今天执行」的名单,不是推荐;回测结果不支持交易它。**
"""

TEXT_TAIL = """
## 10. 监管、召回和中国

* **做空禁令(回测里:禁令期间不能新开或加大空头,已有空头可以持有或回补)。** 美国 2008-09-19 至 10-08 金融股(SEC 紧急令);
  英国 2008-09-19 至 2009-01-16 金融股(FSA);加拿大 2008-09-19 至 10-08 金融股;澳洲 2008-09-22 至 11-19 全部股票、金融股到
  2009-05-25(ASIC);法国 2011-08-12 至 2012-02-11 金融股、2020-03-18 至 05-18 全部股票(AMF);韩国 2008-10 至 2009-05 全部、
  金融股到 2013-11、2011-08-10 至 11-09、2020-03-16 至 2021-05-02、**2023-11-06 至 2025-03-30**(全部禁止),2021-05 至 2023-11
  只允许做空 KOSPI 200 / KOSDAQ 150 成分股(用市值前 200 名代替)。德国 2010 年禁止的是裸卖空,不影响有借券的做空,未建模。
  西班牙、意大利、比利时等 2011 和 2020 年也有禁令,但不在本次市场范围内。香港只能做空「可卖空证券」名单(较大、较活跃的股票),
  用 ≥$3 亿 / ≥$10 亿的门槛代替,并有报价规则(不得低于最佳卖价沽空),未建模。
* **召回风险(只定性说明)。** 出借人可以随时召回股票(股东大会、分红登记日、或者股票被逼空时),做空者只能在最差的时候被迫回补;难借
  股票的融券费可以在几天内从个位数跳到 50%-100% 以上(2021 年 1 月的 GME)。回测按月固定费率,低估了这种尾部成本;空头止损变体
  (+50% / +100% 回补)可以部分代表这种被迫回补。
* **中国 A 股。** 融券从 2010-03-31 开始,标的名单从约 90 只扩大到 2019 年以后约 1,600 只、近年约 2,200 只(两个交易所合计),
  但实际可借数量很少,中小盘基本借不到;2015 年股灾后改为 T+1 还券、2023-10 提高融券保证金比例、**2024-07 起暂停转融券**,
  个股做空实际上很难规模化。回测用交易所内市值排名(2012 年前前 150 名、2019-07 前前 400 名、之后前 800 名)代替标的名单,
  融券费至少 8.6%/年,保证金无利息返还,结果只能算「理论上限」。真正可行的对冲是股指期货(IF/IC/IM)或 ETF,期货长期贴水
  (中证 500 / 1000 期货在 2015-2016 年和 2022 年以后的一些时期年化贴水接近或超过 10%)是额外成本,本回测的指数对冲按 ETF 计算,没有计入贴水。

## 11. 全部假设(逐条标明)

1. 评级是本仓库的复制版(`sa_quant_replica.py` 的五因子等权评分,前 5% = Strong Buy、后 5% = Strong Sell),不是 SA 的真实评级;
   加载时重算了 all/Strong Buy 的 2012+ 净年化,与已发布结果逐位一致(见附表)。
2. 交易时点:月末收盘评级,下一个交易日**收盘价**成交(没有日内数据,收盘价代替 VWAP)。
3. 流动性用面板里的 60 日成交额**中位数**(美元),没有存 20 日均值;中位数比均值更保守。
4. AUM 固定为名义美元(100 万 / 1000 万 / 1 亿),每月重置,不随业绩增长;容量:每只股票每次调仓的交易额 ≤ 5% 日均成交额(敏感性
   10%),买卖双向都受限(流动性差的股票也不能一次卖完);多头未成交部分先分给其他目标股票(单票上限内),剩下放现金。
5. 单票上限 5% 净值:不足 20 只时多头有现金、空头敞口不足目标;行业上限 25% 是单独的变体。
6. 成本:复制版按市值组的单边成本(大盘 0.15%、中盘 0.25%、小盘 0.50%、微盘 1.00%)+ 各市场税费(英国印花税 0.5% 也计入空头
   回补的买入——用 CFD/互换做空可以避开)+ 平方根冲击 σ日 × √(交易额/ADV)。指数 ETF 对冲单边 0.05%、融券 0.3%/年。
7. 融券费没有真实数据:按市值分档(≥$100 亿 0.3%、$20-100 亿 2%、$3-20 亿 5%、<$3 亿 10%),再用「难借」代理(12 个月跌 >50%、
   年化波动 >100%、市值 <$1 亿,中一条 15%,两条以上 30%);A 股至少 8.6%。这套费率对美国中盘偏贵(现实中大多数 $20 亿以上的
   美股是一般担保品,约 0.3%-0.5%),所以 0x 敏感性是重要的下限参考。
8. 利息返还:一般担保品(0.3% 档)和指数 ETF 的卖空所得按本地短期利率 −0.5% 返还(负利率时为负),其他 0,A 股 0;闲置现金按本地
   短期利率计息。短期利率用 EODHD 国债收益率(3 个月,澳洲、韩国、中国用 1 年;英国 2010 年前用 1 年;序列开始前用第一个值)。
9. 可融券规则:美国股价 ≥ $5、其他市场 ≥ $0.5;12 个月跌幅超过 80% 的不做空;A 股和韩国见上。
10. 空头收益用日线重算:5 天内回到原位的单日异常跳动当作数据错误剔除;单日 +400% 以上的上涨**照算**(复制版把它当作数据错误,
    但对空头来说真实的逼空和收购必须计入——微盘里因此混进少数疑似未调整的反向拆股,例如 GIX_old1 +1522%,结果偏保守);
    停牌超过 30 天、单日跌超 80% 不反弹、或退市的空头按最后价格之前平仓且**不计收益**(敏感性「退市空头计收益」)。
11. 止损按日线收盘价触发,在当天收盘回补;跳空超过止损线的部分按当天收盘计,隔夜跳空风险没有额外惩罚。
12. 保证金:每 1 美元权益持有 1 美元全额多头和至多 1 美元空头(Reg T 空头 150% = 卖空所得 + 50%,由全额多头的贷款价值满足);
    没有模拟追加保证金和被强平;「按总敞口资本」的年化是不加杠杆的口径。
13. 分红:全部用分红调整后的总收益,空头支付分红;没有考虑预扣税的差别。
14. 贝塔对冲比例用两条腿过去 36(或 12)个月实际月收益对本地指数的贝塔之比,限制在 0.3-1.5,不足 12 个月时用 1。
15. A 股涨跌停:主板 ±10%、创业板 2020-08-24 起 ±20%、科创板 ±20%、名称带 ST 的 ±5%;入场日收在涨停不能买入(也不能回补空头),
    收在跌停不能卖出(也不能新开空头);入场日没有成交的股票(停牌)不交易。
16. 因子回归:美国 FF5 + 动量;海外 Ken French 地区因子(美元);多空组合用本地超额收益回归(自融资组合的汇率影响是二阶的),
    只做多组合按美元收益回归(与 `market_models.py` 一致);中国没有因子。
17. 幸存者偏差:美国 2009 年前、海外约 2017 年前退市公司覆盖薄,2005-2011 结果只作参考;对空头一侧不利的方向是「破产的空头标的
    缺失」,所以早期空头腿反而被低估。
18. 没有考虑:借券数量上限(locate 可能拿不到量)、召回、空头的报价规则(美国 Rule 201、香港报价规则)、融券费在逼空时的跳升、
    做空收入的税务处理、管理费。
"""


if __name__ == "__main__":
    main()

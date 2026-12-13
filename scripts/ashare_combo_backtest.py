"""A-share "次新、小盘、绩优、高成长、风口行业" combination backtest, with and without post-crash timing.

The user's strategy (A-shares): recent IPOs, small cap, quality (P/E < 30), high growth (net profit
+30%/yr over the NEXT 3 years) and a hot sector (today AI / robotics), bought mainly after big market
drops. This script tests whether the combination pays, whether the post-crash timing matters, and
which condition carries the return.

PRE-REGISTERED DEFINITIONS (written before any result was looked at; every variant is reported)
-------------------------------------------------------------------------------------------------
Universe: EODHD Shanghai (SHG) + Shenzhen (SHE) common A-shares, incl. delisted lines: codes 600-605,
  688/689 (SHG) and 000-003, 300/301 (SHE); B-shares (900xxx, 200xxx), funds, REITs dropped. Universe
  rules, the conservative statement lag (period end + 30 days interim / + 120 days annual, or the
  filing date if later), the share-count / market-cap repairs and the cleaning are those of
  scripts/market_models.py (imported). Stocks whose CURRENT EODHD name starts with ST / *ST are
  excluded everywhere (EODHD has no history of ST status); in addition a stock is treated as ST at a
  signal date if its price moves look like the 5% ST limit regime (main board, last 60 trading days:
  at least two closes at high/low with a 4.85%-5.15% move and no move larger than 5.15%).

EXCHANGE DATA (added 2026-12-13, after the pre-registered run; --meta exchange, the default when present): the
  SZSE / SSE listing dates, ST / *ST / PT / 退市整理 periods, share-reform "S" periods and delisting dates in
  data/ashare_meta/ (scripts/ashare_exchange_meta.py) replace the inferences above: 次新 uses the exchange listing
  date; ST status is excluded point in time (no more current-name exclusion); main-board ST / *ST and "S" days use
  the 5% limit (ST from 2026-07-06: 10%); EODHD rows after the exchange delisting date are dropped and delisted
  stocks are never "alive". Symbols the exchange lists do not match keep the old inference. --meta inferred
  reproduces the original run; --compare <its results.csv> adds its numbers as *_inferred columns.

Signal dates: calendar month ends (2007-12 ... latest); trades at the close of the next trading day.

  N  次新 (recent IPO): first EODHD trading day (stands in for the IPO date) 3-36 months before the
     signal date (3 months also covers the rule "skip the first ~20 trading days", the post-IPO
     limit-up run). Variants N12 (3-12 months), N24 (3-24 months). Main: N36.
  S  小盘 (small cap): bottom 30% of total market cap among all A-shares in the cleaned panel that
     month (S30, main). Variant S10bn: total market cap < CNY 10bn x (total universe market cap that
     month / total universe market cap at the latest month), i.e. CNY 10bn in today's market size.
  Q  绩优 (quality): trailing P/E (market cap / TTM net profit attributable to the parent) in (0, 30]
     (Qpe, main). Variants Qroe: Qpe and TTM ROE > 0 (positive equity); Q2y: Qpe and net profit > 0
     in each of the last 2 available fiscal years.
  G  高成长 (high growth): the user's definition is forward-looking; no historical A-share consensus
     forecasts are available, so:
     (a) tradable proxy G3y (main): trailing net-profit CAGR >= 30% from the latest available annual
         report vs 3 years earlier (both years profitable); if the company has no annual report 3
         years back (recent IPO), the 2-year CAGR >= 30% instead. Variant Gttm: TTM net profit
         YoY >= 30% (both TTM windows from 4 consecutive available quarters, both profitable).
     (b) oracle upper bound Goracle: realised forward 3-year net-profit CAGR >= 30% (base = the last
         fiscal year ending on or before the signal date, target = 3 fiscal years later, both
         profitable). USES FUTURE DATA. Shows only what perfect growth forecasting would be worth.
         Never a tradable result. Available only while the FY+3 report exists (signals to ~2022).
     (c) base rate: how often (a) at a signal date is followed by (b), i.e. persistence of 30% growth.
  H  风口行业 (hot sector):
     (i)  Hdata (main, point in time): the stock's EODHD industry (current classification; >= 5
          members that month) is in the top 20% of industries by equal-weight trailing 6-month
          return, OR in the top 20% by trailing industry profit growth (sum of members' TTM net
          profit vs a year earlier). Variant H12: same with 12-month return.
     (ii) Hcal: a hand-made calendar of widely recognised A-share themes, mapped to EODHD industries
          and company-description keywords (current descriptions). HINDSIGHT-BIASED: we only know
          now which themes were hot. Hcal6: the same calendar with every theme switched on 6 months
          late (only themes already recognised). Calendar (start - end: themes):
            2007-01 - 2008-10  resources (non-ferrous, coal, steel)
            2008-11 - 2010-06  infrastructure stimulus, resources
            2010-07 - 2012-12  strategic emerging industries: new energy, medical, consumer
            2013-01 - 2015-12  internet / media / gaming / software ("互联网+")
            2016-01 - 2018-12  consumer white horses (baijiu, appliances, food), supply-side resources
            2019-01 - 2021-12  semiconductors, new energy (EV battery, lithium, solar), medical, baijiu
            2022-01 - 2022-12  new energy, resources / coal, defence
            2023-01 - latest   AI / computing power, robotics, semiconductors
  Timing ("after a big drop"): drawdown of an index from its trailing 2-year (504 trading-day) high,
     at the signal date. Indices: CSI 300 (000300 price index from 2009, SSE Composite before, the
     CSI 300 ETF 510300 with dividends from 2012-05-28; chained) and the equal-weight all-A index built
     here (daily, traded stocks, listing days 1-5 excluded). Variants: dd >= 20%, dd >= 30% (state at
     the signal date); w20 / w30: within 6 months after the drawdown first crossed 20% / 30% (an
     episode starts when the drawdown crosses the threshold after having been above -10%). In a
     timing variant the strategy is invested in month m if the signal was on in any of the last 6 or
     12 months (minimum hold 6 / 12 months; monthly rebalance inside the window), else in cash or in
     the CSI 300 (both reported). Compared with always-on.
  Portfolio: monthly; equal weight of all qualifying stocks, at most 30 (ranked by the growth metric
     of the strategy, descending, then P/E ascending); when nothing qualifies: cash (main) or the
     CSI 300. Next-day close execution with A-share frictions:
       * limit-up / limit-down inferred from prices: |adj close / prev adj close - 1| at the board
         limit (within rounding) and close == high (up) / close == low (down). Board limits: 10% main
         board, 20% STAR (688/689), 20% ChiNext (300/301) from 2020-08-24, 5% inferred ST regime;
         none before 1996-12-16. No buying at a limit-up close, no selling at a limit-down close:
         the order is carried to the next day it is possible (buys expire at the next rebalance).
       * suspensions (no row or zero volume): no trading; the position keeps its last price.
       * delisted stocks keep their final price path; the position is liquidated at the last close.
       * costs: 0.3% one way + A-share stamp duty on sells (0.1%, 0.05% from 2023-08-28; from
         scripts/market_models.frictions); every key result also at 2x costs.
Ablation (main definitions): each condition alone, all five, all five minus one, with and without
  timing; definition variants swapped into the all-five combo and into N+S+Q+G.
Benchmarks: CSI 300 (ETF from 2012-05-28), the equal-weight small-cap universe (S30, no cap, no cost)
  and the equal-weight all-A universe (no cost).
Periods: 2008-01 - latest, 2012-01 - latest, 2018-01 - latest.
Robustness: leave out the top 5 contributing stocks; calendar years; crash episodes (what was bought
  at the first signal of each episode and its 6 / 12 / 24-month buy-and-hold return).
Factor control: local monthly factors from the panel (equal weight, 30/70 splits): MKT (EW all-A),
  SMB (size), HML (E/P), MOM (12-1 momentum); Newey-West (3 lags) regression of net monthly returns.
Multiple testing: number of strategy variants, Bonferroni |t| threshold on the factor alpha, and the
  deflated Sharpe ratio (Bailey & Lopez de Prado) of monthly returns in excess of the EW small-cap
  universe, given the number and dispersion of all variants tried.

Usage
  python scripts/ashare_combo_backtest.py [--scratch DIR] [--workers 4] [--rebuild] [--meta auto|exchange|inferred]
      [--out DIR] [--compare RESULTS_CSV]
Reads the cached EODHD parts in SCRATCH/markets/{SHG,SHE}/{eod,fund} (same files as Storage
eodhd/{eod,fundamentals}/exchange=SHG|SHE/), the benchmark / index series cached by market_models'
Eodhd class (a few credits at most), writes nothing to Supabase. Intermediate panel cached in
SCRATCH/ashare_combo/. Outputs in data/ashare_combo/: summary_zh.md, results.csv, ablation.csv,
episodes.csv, live_list.csv (plus yearly.csv, persistence.csv).
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys
import time
import warnings
from multiprocessing import Pool
from pathlib import Path
from statistics import NormalDist

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import buffett_screen_backtest as sb  # noqa: E402
import market_models as mm  # noqa: E402
import sa_quant_replica as saq  # noqa: E402

warnings.filterwarnings("ignore")
OUT = ROOT / "data" / "ashare_combo"
EXCHANGES = ("SHG", "SHE")
A_CODE = re.compile(r"^(60[0-5]\d{3}|68[89]\d{3})\.SHG$|^(00[0-3]\d{3}|30[01]\d{3})\.SHE$")
COST = 0.003
MAX_N = 30
START = "2007-12"           # first signal month (first trade 2008-01)
PERIODS = [("2008-latest", "2008-01"), ("2012-latest", "2012-01"), ("2018-latest", "2018-01")]
DD_WINDOW = 504

THEMES = {
    "resources": (["Coking Coal", "Thermal Coal", "Copper", "Aluminum", "Gold", "Other Industrial Metals & Mining",
                   "Steel", "Other Precious Metals & Mining", "Silver", "Coal", "Metals & Mining"],
                  r"rare earth|non-?ferrous|coal mining"),
    "infra": (["Engineering & Construction", "Building Materials", "Farm & Heavy Construction Machinery", "Railroads",
               "Infrastructure Operations", "Construction Materials"], r"infrastructure construction|cement"),
    "new_energy": (["Solar", "Utilities - Renewable"],
                   r"lithium|photovoltaic|solar|new energy vehicle|power batter|wind (?:power|turbine)|battery"),
    "medical": (["Biotechnology", "Drug Manufacturers - Specialty & Generic", "Drug Manufacturers - General",
                 "Medical Devices", "Medical Instruments & Supplies", "Diagnostics & Research",
                 "Health Information Services", "Medical Care Facilities"], r"pharmaceutical|medical device"),
    "consumer": (["Beverages - Wineries & Distilleries", "Beverages - Brewers", "Beverages - Non-Alcoholic",
                  "Furnishings, Fixtures & Appliances", "Packaged Foods", "Household & Personal Products",
                  "Confectioners"], r"baijiu|liquor|household appliance"),
    "internet_media": (["Internet Content & Information", "Electronic Gaming & Multimedia", "Entertainment",
                        "Advertising Agencies", "Broadcasting", "Publishing", "Software - Application",
                        "Software - Infrastructure", "Information Technology Services", "Internet Retail"],
                       r"online game|mobile game|internet platform|film and television"),
    "semis": (["Semiconductors", "Semiconductor Equipment & Materials"], r"semiconductor|integrated circuit|chip"),
    "defence": (["Aerospace & Defense"], r"military"),
    "ai_compute": (["Computer Hardware", "Communication Equipment"],
                   r"artificial intelligence|\bAI\b|computing power|server|optical (?:module|transceiver)|data cent"),
    "robotics": ([], r"robot|servo|speed reducer|harmonic reducer|motion control|machine vision"),
}
CALENDAR = [("2007-01", "2008-10", ["resources"]), ("2008-11", "2010-06", ["infra", "resources"]),
            ("2010-07", "2012-12", ["new_energy", "medical", "consumer"]), ("2013-01", "2015-12", ["internet_media"]),
            ("2016-01", "2018-12", ["consumer", "resources"]),
            ("2019-01", "2021-12", ["semis", "new_energy", "medical", "consumer"]),
            ("2022-01", "2022-12", ["new_energy", "resources", "defence"]),
            ("2023-01", "2099-12", ["ai_compute", "robotics", "semis"])]
TODAY_THEMES = ["ai_compute", "robotics"]
COND_ZH = {"N": "次新", "S": "小盘", "Q": "绩优", "G": "高成长", "H": "风口"}


def ym(d):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(d))).strftime("%Y-%m")


def add_months(s, k):
    y, m = int(s[:4]), int(s[5:7]) + k
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


# ------------------------------------------------------------------ stage 1: monthly panel via market_models
def chained_bench(api):
    """CSI 300 level: SSE Composite (price) before 2009-01, CSI 300 index (price) to 2012-05-25, CSI 300
    ETF 510300 (dividend-adjusted) after; chained at the joins."""
    sse = mm.series(api.eod("000001.SHG"), "close")
    csi = mm.series(api.eod("000300.SHG"), "close")
    etf = mm.series(api.eod("510300.SHG"))
    parts = [sse, csi, etf]
    d, v = parts[-1][0].copy(), parts[-1][1].copy()
    for s in parts[-2::-1]:
        k = s[0] < d[0]
        j = np.searchsorted(s[0], d[0], side="right") - 1
        f = v[0] / s[1][j]
        d, v = np.r_[s[0][k], d], np.r_[s[1][k] * f, v]
    return d, v


def exchange_panel(a, ex, bench):
    cfg = mm.mcfg(ex)
    mm.CTX.clear()
    mm.CTX.update(cfg)
    scr = Path(a.scratch)
    parts_dir = scr / "markets" / ex
    a.exchange = ex
    meta = mm.stage_meta(a, parts_dir)
    univ = meta[(meta["rule"] == "") & meta["symbol"].str.match(A_CODE)]
    api = mm.Eodhd(scr / "markets" / "_eodhd")
    curs = {c for s in univ["stmt_curs"] for c in s.split(",") if c} | {"CNY"}
    for c in sorted({mm.SUB_UNITS.get(c, (c, 1))[0] for c in curs} - {"USD"}):
        x = api.eod(f"{c}USD.FOREX", max_age_days=30)
        if x:
            mm.FX[c] = mm.series(x, "close")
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
                   first_row=saq.day("2004-09-30"), scratch=scr / "markets" / "_nofmp", fx=mm.fx_fn,
                   lag_q=cfg["lag_q"], lag_y=cfg["lag_y"])
    saq.AVAIL = mm.avail_conservative
    mm.CTX.update(rebal_days=[], live_day=-1, keep=keep)       # no Buffett rows
    files = sorted(f for f in glob.glob(str(parts_dir / "fund" / "*.parquet")) if Path(f).name in set(keep.values()))
    res = []
    with Pool(a.workers) as p:
        for x, _ in p.imap_unordered(mm.panel_part, files):
            if x is not None:
                res.append(x)
    P0 = pd.concat(res, ignore_index=True)
    print(f"{ex}: meta {len(meta)}, A-share universe {len(univ)}, panel {len(P0)} rows", flush=True)
    return meta, P0


# ------------------------------------------------------------------ stage 1b: growth / themes per symbol
GCTX = {}


def _desc_themes(industry, desc):
    out = []
    for k, (inds, rx) in THEMES.items():
        if industry in inds or (rx and re.search(rx, desc or "", re.I)):
            out.append(k)
    return ",".join(out)


def growth_part(path):
    ME = GCTX["me"]
    rows, info = [], []
    for sym, _, f in mm.iter_fund(path):
        if sym not in GCTX["keep"]:
            continue
        g = f.get("General") or {}
        fin = f.get("Financials") or {}
        inc_y = ((fin.get("Income_Statement") or {}).get("yearly") or {})
        inc_q = ((fin.get("Income_Statement") or {}).get("quarterly") or {})
        info.append({"symbol": sym, "name": g.get("Name") or "", "industry": (g.get("Industry") or "").strip(),
                     "ipo_date": g.get("IPODate"), "themes": _desc_themes((g.get("Industry") or "").strip(),
                                                                          g.get("Description")),
                     "hl_mcap_cny": saq.fnum((f.get("Highlights") or {}).get("MarketCapitalization")),
                     "shares_out": saq.fnum((f.get("SharesStats") or {}).get("SharesOutstanding"))})
        Y = []
        for d, e in inc_y.items():
            v = saq.fnum(e.get("netIncome"))
            if np.isfinite(v) and d >= "1995":
                Y.append((saq.day(d), saq.day(mm.avail_conservative(e, d, 120)), v))
        Q = []
        for d, e in inc_q.items():
            v = saq.fnum(e.get("netIncome"))
            if np.isfinite(v) and d >= "1995":
                Q.append((saq.day(d), saq.day(mm.avail_conservative(e, d, 30)), v))
        Y.sort()
        Q.sort()
        yp = np.array([x[0] for x in Y]) if Y else np.zeros(0, int)
        ya = np.array([x[1] for x in Y]) if Y else np.zeros(0, int)
        yv = np.array([x[2] for x in Y]) if Y else np.zeros(0)
        qp = np.array([x[0] for x in Q]) if Q else np.zeros(0, int)
        qa = np.array([x[1] for x in Q]) if Q else np.zeros(0, int)
        qv = np.array([x[2] for x in Q]) if Q else np.zeros(0)

        def yfind(p):           # annual value with period end within 60 days of p
            if not len(yp):
                return np.nan
            k = np.argmin(np.abs(yp - p))
            return yv[k] if abs(yp[k] - p) <= 60 else np.nan

        def ttm(k):             # TTM from 4 consecutive quarters ending at index k
            if k < 3 or not (240 <= qp[k] - qp[k - 3] <= 300):
                return np.nan
            return float(qv[k - 3:k + 1].sum())

        for T in ME:
            r = {"symbol": sym, "me": int(T)}
            # annual, available
            av = np.flatnonzero(ya < T)
            g3 = g2 = ni0 = ni1 = np.nan
            have3 = have2 = False
            if len(av):
                k = av[np.argmax(yp[av])]
                p0, ni0 = yp[k], yv[k]
                ni1, ni2, ni3 = yfind(p0 - 365), yfind(p0 - 730), yfind(p0 - 1096)
                have3, have2 = np.isfinite(ni3), np.isfinite(ni2)
                if have3:
                    g3 = (ni0 / ni3) ** (1 / 3) - 1 if ni0 > 0 and ni3 > 0 else -1.0
                if have2:
                    g2 = (ni0 / ni2) ** 0.5 - 1 if ni0 > 0 and ni2 > 0 else -1.0
            r["g3"], r["g2"] = g3, g2
            r["g_tr"] = g3 if have3 else g2
            r["prof2"] = bool(np.isfinite(ni0) and np.isfinite(ni1) and ni0 > 0 and ni1 > 0)
            # quarterly TTM, available
            t0 = t1 = np.nan
            aq = np.flatnonzero(qa < T)
            if len(aq):
                k = aq[np.argmax(qp[aq])]
                t0 = ttm(k)
                if k >= 7 and 340 <= qp[k] - qp[k - 4] <= 390:
                    t1 = ttm(k - 4)
            r["ttm0"], r["ttm1"] = t0, t1
            r["g_ttm"] = (t0 / t1 - 1 if t0 > 0 and t1 > 0 else -1.0) if np.isfinite(t0) and np.isfinite(t1) else np.nan
            # oracle: base = last FY ending <= T (public or not), target = FY + 3
            fwd = np.nan
            b = np.flatnonzero(yp <= T)
            if len(b):
                kb = b[-1]
                nf = yfind(yp[kb] + 1096)
                if np.isfinite(nf):
                    fwd = (nf / yv[kb]) ** (1 / 3) - 1 if nf > 0 and yv[kb] > 0 else -1.0
            r["g_fwd"] = fwd
            rows.append(r)
    return rows, info


# ------------------------------------------------------------------ stage 1c: daily matrices
# ------------------------------------------------------------------ exchange metadata (scripts/ashare_exchange_meta.py)
META_DIR = ROOT / "data" / "ashare_meta"
ST10_FROM = "2026-07-06"    # main-board risk-warning stocks: price limit 5% -> 10% from this day (seen in the prices:
                            # 5% limit closes of exchange-listed ST stocks vanish, 10% ones appear; ashare_exchange_meta)


def load_exchange_meta(symbols):
    """Listing / delisting dates and ST periods from the exchanges, keyed by EODHD symbol. None if absent."""
    if not (META_DIR / "st_periods.csv").exists() or not (META_DIR / "listings.csv").exists():
        return None
    L = pd.read_csv(META_DIR / "listings.csv", dtype=str).fillna("")
    L = L[L["board"] != "B"].copy()
    L["symbol"] = L["code"] + np.where(L["exchange"] == "SSE", ".SHG", ".SHE")
    # one row per symbol: the latest listing (a code delisted and relisted keeps the newer one)
    L = L.sort_values(["symbol", "list_date"]).drop_duplicates("symbol", keep="last").set_index("symbol")
    ST = pd.read_csv(META_DIR / "st_periods.csv", dtype=str).fillna("")
    ST["symbol"] = ST["code"] + np.where(ST["exchange"] == "SSE", ".SHG", ".SHE")
    syms = set(symbols)
    matched = sorted(syms & set(L.index))
    SR = pd.DataFrame(columns=["symbol", "start_date", "end_date"])
    if (META_DIR / "share_reform_periods.csv").exists():
        SR = pd.read_csv(META_DIR / "share_reform_periods.csv", dtype=str).fillna("")
        SR["symbol"] = SR["code"] + np.where(SR["exchange"] == "SSE", ".SHG", ".SHE")
        SR = SR[SR["symbol"].isin(syms)]
    return {"L": L, "ST": ST[ST["symbol"].isin(syms)], "SR": SR, "matched": set(matched),
            "list_day": {s: saq.day(L.at[s, "list_date"]) for s in matched if L.at[s, "list_date"]},
            "delist_day": {s: saq.day(L.at[s, "delist_date"]) for s in matched if L.at[s, "delist_date"]}}


def _interval_mask(sym, d, IV):
    """Rows (sorted by symbol, day) inside any [start, end] interval of IV (symbol, start, end as day ints)."""
    m = np.zeros(len(sym), bool)
    if not len(IV):
        return m
    us, lo = np.unique(sym, return_index=True)
    hi = np.r_[lo[1:], len(sym)]
    pos = {s_: (a_, b_) for s_, a_, b_ in zip(us, lo, hi)}
    for s_, a, b in zip(IV["symbol"].values, IV["a"].values, IV["b"].values):
        if s_ not in pos:
            continue
        lo_, hi_ = pos[s_]
        i0 = lo_ + np.searchsorted(d[lo_:hi_], a, side="left")
        i1 = lo_ + np.searchsorted(d[lo_:hi_], b, side="right")
        m[i0:i1] = True
    return m


def daily_matrices(scr, symbols, first_trade, xmeta=None):
    files = [str(scr / "markets" / ex / "eod" / "*.parquet") for ex in EXCHANGES]
    con = duckdb.connect()
    con.execute(f"PRAGMA threads={os.cpu_count()}")
    con.register("syms", pd.DataFrame({"symbol": list(symbols)}))
    df = con.execute(f"""select symbol, date, high, low, close, adjusted_close adj, volume
        from read_parquet({files}) where date >= DATE '2003-06-01' and close > 0 and adjusted_close > 0
        and symbol in (select symbol from syms)""").df()
    df = df.sort_values(["symbol", "date"]).drop_duplicates(["symbol", "date"], keep="last").reset_index(drop=True)
    df["d"] = df["date"].values.astype("datetime64[D]").astype(np.int64)
    n_after_delist = 0
    if xmeta is not None:           # rows after the exchange's delisting date are vendor leftovers
        dl = df["symbol"].map(xmeta["delist_day"]).values
        bad = np.isfinite(dl) & (df["d"].values > np.nan_to_num(dl, nan=9e9))
        n_after_delist = int(bad.sum())
        df = df[~bad].reset_index(drop=True)
    # vendor glitches: a > 80% one-day move that reverses within 5 days (R4 of sa_quant_replica) is
    # flattened; a > 5x / < 0.2x move without a suspension gap (> 30 days) is a split error -> 0 return
    sym = df["symbol"].values
    adj = df["adj"].values.copy()
    d = df["d"].values
    cut = np.flatnonzero(sym[1:] != sym[:-1]) + 1
    n_fix = 0
    for lo, hi in zip(np.r_[0, cut], np.r_[cut, len(df)]):
        a_, dd = adj[lo:hi], d[lo:hi]
        if len(a_) < 3:
            continue
        lr = np.diff(np.log(a_))
        for j in np.flatnonzero(np.abs(lr) >= math.log(1.8)):
            b = j + 1
            back = a_[b:b + 6]
            rev = np.flatnonzero(np.abs(np.log(back[1:] / a_[j])) <= math.log(1.2)) if len(back) > 1 else []
            if len(rev):
                r_ = b + 1 + rev[0]
                a_[b:r_] = a_[j]
                n_fix += 1
            elif (lr[j] >= math.log(5) or lr[j] <= -math.log(5)) and dd[b] - dd[j] <= 30 and b > 5:
                a_[b:] = a_[b:] * (a_[j] / a_[b])
                n_fix += 1
        adj[lo:hi] = a_
    df["adj"] = adj
    df["prev_adj"] = df.groupby("symbol")["adj"].shift(1)
    df["prev_close"] = df.groupby("symbol")["close"].shift(1)
    df["ret"] = df["adj"] / df["prev_adj"] - 1
    df["nrow"] = df.groupby("symbol").cumcount()
    # calendar: days on which >= 50 stocks trade
    cnt = df.groupby("d").size()
    D = np.array(sorted(cnt[cnt >= 50].index), np.int64)
    df = df[df["d"].isin(D)]
    S = np.array(sorted(symbols))
    si = {s: i for i, s in enumerate(S)}
    di = np.searchsorted(D, df["d"].values)
    sj = df["symbol"].map(si).values
    nd, ns = len(D), len(S)
    code = pd.Series(S).str[:3].values
    # board limit per (day, symbol)
    lim = np.full(len(df), 0.10)
    c3 = df["symbol"].str[:3].values
    lim[np.isin(c3, ["688", "689"])] = 0.20
    lim[np.isin(c3, ["300", "301"]) & (df["d"].values >= saq.day("2020-08-24"))] = 0.20
    absr = df["ret"].abs()
    main = ~np.isin(c3, ["688", "689", "300", "301"])
    at_hi = df["close"].values >= df["high"].values - 1e-6
    at_lo = df["close"].values <= df["low"].values + 1e-6
    tol = 0.0051 / df["prev_close"].fillna(10).clip(lower=0.5).values + 0.0005
    hit5 = main & (absr.values >= 0.0485) & (absr.values <= 0.0515) & (at_hi | at_lo)
    df["_h5"] = hit5.astype(float)
    df["_ar"] = absr.fillna(0).values
    g = df.groupby("symbol")
    mx = g["_ar"].transform(lambda x: x.rolling(60, min_periods=20).max()).values
    h5 = g["_h5"].transform(lambda x: x.rolling(60, min_periods=20).sum()).values
    st_reg = main & (mx <= 0.0515) & (h5 >= 2)
    st_lim = st_reg
    if xmeta is not None:
        # exchange ST / *ST periods: 5% limit on the main board until ST10_FROM; exclusion uses every risk-warning
        # type (ST, *ST, PT, 退市整理). Symbols the exchange lists do not match keep the price inference.
        IV = xmeta["ST"].assign(a=lambda x: x["start_date"].map(saq.day),
                                b=lambda x: x["end_date"].map(lambda v: saq.day(v) if v else 10 ** 6))
        sym_v, d_v = df["symbol"].values, df["d"].values
        in_st = _interval_mask(sym_v, d_v, IV[IV["st_type"].isin(["ST", "*ST"])])
        in_any = _interval_mask(sym_v, d_v, IV)
        # "S" names (share reform not finished, from 2006-10-09): 5% limit too, but not ST, so not excluded
        SRI = xmeta["SR"].assign(a=lambda x: x["start_date"].map(saq.day),
                                 b=lambda x: x["end_date"].map(lambda v: saq.day(v) if v else 10 ** 6))
        in_s = _interval_mask(sym_v, d_v, SRI)
        known = df["symbol"].isin(xmeta["matched"]).values
        st_lim = np.where(known, main & (in_st | in_s) & (d_v < saq.day(ST10_FROM)), st_reg)
        st_excl = np.where(known, in_any, st_reg)
    lim = np.where(st_lim, 0.05, lim)
    ret = df["ret"].values
    old = df["d"].values < saq.day("1996-12-16")
    early = df["nrow"].values < 5                       # IPO days: no / different limits
    lu = (ret >= lim - tol) & at_hi & ~old & ~early
    ld = (ret <= -lim + tol) & at_lo & ~old & ~early
    trad = df["volume"].values > 0
    R = np.full((nd, ns), np.nan, np.float32)
    first = np.full(ns, nd, np.int64)
    last = np.full(ns, -1, np.int64)
    np.minimum.at(first, sj, di)
    np.maximum.at(last, sj, di)
    for s in range(ns):
        if last[s] >= 0:
            R[first[s]:last[s] + 1, s] = 0.0
    R[di, sj] = np.nan_to_num(ret, nan=0.0).astype(np.float32)
    TR = np.zeros((nd, ns), bool)
    TR[di, sj] = trad
    LU = np.zeros((nd, ns), bool)
    LU[di, sj] = lu
    LD = np.zeros((nd, ns), bool)
    LD[di, sj] = ld
    STM = np.zeros((nd, ns), bool)
    STM[di, sj] = st_reg
    STX = STM.copy()
    if xmeta is not None:
        STX[:] = False
        STX[di, sj] = st_excl
    EARLY = np.zeros((nd, ns), bool)
    EARLY[di, sj] = early
    # still listed if the series reaches the last 10 calendar days of data
    alive = D[np.maximum(last, 0)] >= D[-1] - 10
    if xmeta is not None:
        alive &= ~pd.Series(S).isin(list(xmeta["delist_day"])).values
    stats = {"glitch_fixes": int(n_fix), "limit_up_days": int(lu.sum()), "limit_down_days": int(ld.sum()),
             "st_regime_days": int(st_reg.sum()), "rows": int(len(df)), "zero_volume_rows": int((~trad).sum())}
    if xmeta is not None:
        stats.update({"st_limit_days_used": int(st_lim.sum()), "st_excluded_days": int(st_excl.sum()),
                      "rows_after_exchange_delisting_dropped": n_after_delist,
                      "symbols_matched_to_exchange": int(pd.Series(S).isin(list(xmeta["matched"])).sum())})
    del df
    return dict(D=D, S=S, R=R, TR=TR, LU=LU, LD=LD, ST=STM, STX=STX, EARLY=EARLY, first=first, last=last,
                alive=alive, code=code, stats=stats)


# ------------------------------------------------------------------ engine
class Engine:
    """Daily simulation: next-day-close execution, limit / suspension rules, delisting, costs."""

    def __init__(self, M, cash_ret, stamp):
        self.M = M
        self.cash_ret = cash_ret
        self.stamp = stamp

    def run(self, targets, cost=COST, cash="cash", exclude=None, start=None, limits=True):
        """targets: {day index t1: array of symbol indexes (may be empty)}. Returns NAV series etc.
        limits=False ignores limit-up / limit-down (to measure what the A-share rules cost)."""
        M = self.M
        R, TR, LU, LD, last, alive = M["R"], M["TR"], M["LU"], M["LD"], M["last"], M["alive"]
        if not limits:
            LU = LD = np.zeros_like(LU)
        nd, ns = R.shape
        days = sorted(targets)
        t0 = days[0] if start is None else start
        v = np.zeros(ns)
        ps = np.zeros(ns, bool)
        pb = np.zeros(ns)
        cashv = 1.0
        nav = np.full(nd, np.nan)
        contrib = np.zeros(ns)
        traded = 0.0
        held_n = {}
        dead = ~alive
        cr = self.cash_ret if cash == "bench" else np.zeros(nd)
        tset = set(days)
        prev_nav = 1.0
        for d in range(t0, nd):
            # mark to market
            if v.any():
                h = np.flatnonzero(v > 0)
                gone = h[dead[h] & (last[h] < d)]
                if len(gone):
                    x = v[gone].sum()
                    cashv += x * (1 - cost - self.stamp[d])
                    traded += x / max(prev_nav, 1e-12)
                    v[gone] = 0
                    ps[gone] = False
                    pb[gone] = 0
                    h = np.flatnonzero(v > 0)
                r = R[d, h].astype(float)
                r = np.where(np.isfinite(r), r, 0.0)
                pnl = v[h] * r
                contrib[h] += pnl
                v[h] += pnl
            cashv *= 1 + cr[d]
            navd = cashv + v.sum()
            if d in tset:
                T = np.asarray(targets[d], int)
                if exclude is not None and len(T):
                    T = T[~np.isin(T, exclude)]
                tm = np.zeros(ns, bool)
                tm[T] = True
                pb[:] = 0
                held = v > 0
                ps = (ps | (held & ~tm)) & ~tm
                if len(T):
                    tv = navd / len(T)
                    cont = held & tm
                    delta = np.where(cont, tv - v, 0.0)
                    trim = cont & (delta < 0) & TR[d] & ~LD[d]
                    x = -delta[trim]
                    v[trim] -= x
                    cashv += x.sum() * (1 - cost - self.stamp[d])
                    traded += x.sum() / navd
                    add = cont & (delta > 0)
                    pb[add] = delta[add]
                    new = tm & ~held
                    pb[new] = tv
            # pending sells
            ex_ = ps & TR[d] & ~LD[d]
            if ex_.any():
                x = v[ex_].sum()
                cashv += x * (1 - cost - self.stamp[d])
                traded += x / max(navd, 1e-12)
                v[ex_] = 0
                ps[ex_] = False
            # pending buys
            eb = (pb > 0) & TR[d] & ~LU[d]
            if eb.any() and cashv > 1e-12:
                want = pb[eb].sum()
                sc = min(1.0, cashv / want)
                amt = pb[eb] * sc
                v[eb] += amt * (1 - cost)
                cashv -= amt.sum()
                traded += amt.sum() / max(navd, 1e-12)
                pb[eb] -= amt
                pb[pb < 1e-6 * navd] = 0
            nav[d] = prev_nav = cashv + v.sum()
            if d in tset:
                held_n[d] = int((v > 0).sum())
        return {"nav": nav, "contrib": contrib, "traded": traded, "held_n": held_n, "t0": t0}


# ------------------------------------------------------------------ helpers
def drawdown(level, window=DD_WINDOW):
    s = pd.Series(level)
    hi = s.rolling(window, min_periods=1).max()
    return (s / hi - 1).values


def episodes(dd_m, months, thr, reset=-0.10):
    """First months where the drawdown crosses -thr after having been above `reset`."""
    out, armed = [], True
    for m, x in zip(months, dd_m):
        if armed and x <= -thr:
            out.append(m)
            armed = False
        elif not armed and x > reset:
            armed = True
    return out


def perf(nav, D, t_lo, cash_ret_bm, months_idx, ret_m, bm_m, smallew_m):
    """Metrics of a daily NAV from day index t_lo to the end."""
    x = nav[t_lo:]
    ok = np.isfinite(x)
    x = x[ok]
    if len(x) < 250:
        return {}
    yrs = (D[t_lo:][ok][-1] - D[t_lo]) / 365.25
    cagr = (x[-1] / x[0]) ** (1 / yrs) - 1
    mdd = float(np.min(x / np.maximum.accumulate(x) - 1))
    return {"cagr": cagr, "mdd": mdd, "years": yrs}


def dsr(sr, n_obs, skew, kurt, sr_var, n_trials):
    """Deflated Sharpe ratio (Bailey & Lopez de Prado 2014), per-period SR."""
    nd_ = NormalDist()
    g = 0.5772156649
    if n_trials < 2 or sr_var <= 0:
        sr0 = 0.0
    else:
        sr0 = math.sqrt(sr_var) * ((1 - g) * nd_.inv_cdf(1 - 1 / n_trials) + g * nd_.inv_cdf(1 - 1 / (n_trials * math.e)))
    den = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-9))
    return nd_.cdf((sr - sr0) * math.sqrt(n_obs - 1) / den), sr0


def pc(x, nd=1, sign=False):
    if x is None or not np.isfinite(x):
        return ""
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def f2(x, nd=2):
    return "" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


# ------------------------------------------------------------------ main
def build(a):
    scr = Path(a.scratch)
    cache = scr / "ashare_combo"
    cache.mkdir(parents=True, exist_ok=True)
    api = mm.Eodhd(scr / "markets" / "_eodhd")
    bench = chained_bench(api)
    if (cache / "panel.parquet").exists() and not a.rebuild:
        P = pd.read_parquet(cache / "panel.parquet")
        info = pd.read_parquet(cache / "info.parquet")
        cl = pd.read_csv(cache / "cleaning.csv")
        meta = pd.read_parquet(cache / "meta.parquet")
    else:
        metas, P0s = [], []
        for ex in EXCHANGES:
            meta_, P0_ = exchange_panel(a, ex, bench)
            metas.append(meta_)
            P0s.append(P0_)
        meta = pd.concat(metas, ignore_index=True)
        P0 = pd.concat(P0s, ignore_index=True)
        P0["n_classes"] = 1
        mm.CTX.clear()
        mm.CTX.update(mm.mcfg("SHG"))
        P, R_, cl, E, bm = mm.prepare(P0, meta, bench, "SHG")
        del R_
        cl = pd.DataFrame(cl)
        keep_cols = ["symbol", "me", "close", "adj", "mcap", "v_ey", "p_roe", "adv", "m_r6", "m_r12", "ret", "ym",
                     "industry", "sector", "name", "cur"]
        P = P[keep_cols].copy()
        # growth fields
        univ = meta[(meta["rule"] == "") & meta["symbol"].str.match(A_CODE)]
        GCTX["keep"] = set(univ["symbol"])
        GCTX["me"] = saq.CFG["me"][saq.CFG["me"] >= saq.day("2004-09-30")]
        files = sorted(glob.glob(str(scr / "markets" / "SHG" / "fund" / "*.parquet")) +
                       glob.glob(str(scr / "markets" / "SHE" / "fund" / "*.parquet")))
        rows, info = [], []
        with Pool(a.workers) as p:
            for r_, i_ in p.imap_unordered(growth_part, files):
                rows += r_
                info += i_
        Gf = pd.DataFrame(rows)
        info = pd.DataFrame(info).drop_duplicates("symbol", keep="last")
        P = P.merge(Gf, on=["symbol", "me"], how="left")
        # USD -> CNY market cap (P is in USD)
        P["mcap_cny"] = P["mcap"] / mm.usd_per("CNY", P["me"].values)
        P.to_parquet(cache / "panel.parquet")
        Gf.to_parquet(cache / "growth_all.parquet")
        info.to_parquet(cache / "info.parquet")
        cl.to_csv(cache / "cleaning.csv", index=False)
        meta.drop(columns=[c for c in meta.columns if meta[c].dtype == object and c not in
                           ("symbol", "name", "industry", "rule", "isin", "currency", "market", "fye", "sector",
                            "part", "type", "stmt_curs", "primary", "lei", "fetched_at", "stmt_cur_latest",
                            "addr_country")]).to_parquet(cache / "meta.parquet")
    return P, info, cl, meta, bench


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", default=os.environ.get("SA_SCRATCH", "scratch"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--meta", choices=["auto", "exchange", "inferred"], default="auto",
                    help="exchange: list dates, ST periods and delisting dates from data/ashare_meta/ (default when "
                         "present); inferred: the original EODHD first day + price-inferred ST regime")
    ap.add_argument("--out", default=str(ROOT / "data" / "ashare_combo"))
    ap.add_argument("--compare", default=None,
                    help="results.csv of an --meta inferred run; its numbers become *_inferred columns")
    a = ap.parse_args()
    OUT = Path(a.out)
    t_start = time.time()
    P, info, cl, meta, bench = build(a)
    print(f"panel {len(P)} rows, {P['symbol'].nunique()} symbols, {time.time() - t_start:.0f}s", flush=True)
    scr = Path(a.scratch)
    univ_syms = sorted(set(meta.loc[(meta["rule"] == "") & meta["symbol"].str.match(A_CODE), "symbol"]))
    xmeta = None if a.meta == "inferred" else load_exchange_meta(univ_syms)
    if a.meta == "exchange" and xmeta is None:
        raise SystemExit(f"no exchange metadata in {META_DIR}; run scripts/ashare_exchange_meta.py first")
    a.meta_used = "exchange" if xmeta is not None else "inferred"
    mpath = scr / "ashare_combo" / ("daily_exch.npz" if xmeta is not None else "daily.npz")
    stale = xmeta is not None and mpath.exists() and mpath.stat().st_mtime < (META_DIR / "st_periods.csv").stat().st_mtime
    if mpath.exists() and not a.rebuild and not stale:
        z = np.load(mpath, allow_pickle=True)
        M = {k: z[k] for k in z.files}
        M["stats"] = M["stats"].item()
        M.setdefault("STX", M["ST"])
    else:
        M = daily_matrices(scr, univ_syms, None, xmeta)
        np.savez(mpath, **M)
    M["xmeta"] = xmeta
    D, S = M["D"], M["S"]
    nd, ns = M["R"].shape
    si = {s: i for i, s in enumerate(S)}
    print(f"daily matrices {nd} days x {ns} symbols; {M['stats']}, {time.time() - t_start:.0f}s", flush=True)
    run_all(a, P, info, cl, meta, bench, M, si, t_start)


def run_all(a, P, info, cl, meta, bench, M, si, t_start):
    D, S = M["D"], M["S"]
    nd, ns = M["R"].shape
    # ---------------- indices
    bl = sb_level(bench, D)
    bench_ret = np.r_[0.0, bl[1:] / bl[:-1] - 1]
    stamp_rows = mm.frictions(pd.DataFrame({"me": D, "symbol": "x", "mcap": 1.0}), "SHG",
                              pd.DataFrame({"symbol": ["x"], "isin": [""], "market": [""]}))[1]
    R = M["R"]
    ok = M["TR"] & ~M["EARLY"] & np.isfinite(R)
    ew_ret = np.where(ok, R, 0).sum(1) / np.maximum(ok.sum(1), 1)
    ew_ret[ok.sum(1) < 30] = 0.0
    ew_level = np.cumprod(1 + ew_ret)
    dd_csi, dd_ew = drawdown(bl), drawdown(ew_level)
    eng = Engine(M, bench_ret, stamp_rows)
    # ---------------- signal frame
    P = P[P["symbol"].isin(list(si))].copy()
    P["ym"] = pd.to_datetime(P["me"], unit="D").dt.strftime("%Y-%m")
    info = info.set_index("symbol")
    P["industry"] = P["symbol"].map(info["industry"]).fillna(P["industry"]).fillna("")
    P["themes"] = P["symbol"].map(info["themes"]).fillna("")
    P["cur_name"] = P["symbol"].map(info["name"]).fillna(P["name"])
    P["sidx"] = P["symbol"].map(si).astype(int)
    # first EODHD trading day over the whole history (series before 2003-06 also count)
    fd_all = first_trading_days(Path(a.scratch))
    xm = M.get("xmeta")
    P["first_day_eod"] = P["symbol"].map(fd_all).astype(int)
    P["first_day"] = P["first_day_eod"]
    if xm is not None:      # exact A-share listing date from the exchange where matched
        P["first_day"] = P["symbol"].map(xm["list_day"]).fillna(P["first_day_eod"]).astype(int)
    P["age_m"] = (P["me"] - P["first_day"]) / 30.44
    P["age_m_eod"] = (P["me"] - P["first_day_eod"]) / 30.44
    # day index of the signal date (last trading day <= me) and of the trade (next day)
    P["di"] = np.searchsorted(D, P["me"].values, side="right") - 1
    P["t1"] = np.searchsorted(D, P["me"].values, side="right")
    P["st_now"] = P["cur_name"].str.upper().str.replace(" ", "").str.match(r"^\*?ST")
    P["st_inf"] = M["ST"][P["di"].clip(0, nd - 1).values, P["sidx"].values]
    P["excluded_inferred"] = P["st_now"] | P["st_inf"]
    if xm is not None:      # point-in-time exchange risk-warning status (price inference for unmatched symbols)
        P["st_x"] = M["STX"][P["di"].clip(0, nd - 1).values, P["sidx"].values]
        P["excluded"] = P["st_x"]
    else:
        P["excluded"] = P["excluded_inferred"]
    P["pe"] = np.where(P["v_ey"] > 0, 1 / P["v_ey"], np.nan)
    # size
    P["mcap_pct"] = P.groupby("me")["mcap_cny"].rank(pct=True)
    tot = P.groupby("me")["mcap_cny"].transform("sum")
    tot_last = P.loc[P["me"] == P["me"].max(), "mcap_cny"].sum()
    P["S30"] = P["mcap_pct"] <= 0.30
    P["S10bn"] = P["mcap_cny"] < 10e9 * tot / tot_last
    # recent IPO
    for k in (12, 24, 36):
        P[f"N{k}"] = (P["age_m"] >= 3) & (P["age_m"] <= k)
    P["N36_eod"] = (P["age_m_eod"] >= 3) & (P["age_m_eod"] <= 36)
    sm = P[P["ym"] >= "2008-01"]
    xstats = {"meta_source": a.meta_used,
              "stock_months_2008on": int(len(sm)),
              "excluded_inferred": int(sm["excluded_inferred"].sum()),
              "excluded_used": int(sm["excluded"].sum()),
              "excluded_both": int((sm["excluded"] & sm["excluded_inferred"]).sum()),
              "N36_eod": int(sm["N36_eod"].sum()), "N36_used": int(sm["N36"].sum()),
              "N36_changed": int((sm["N36"] != sm["N36_eod"]).sum()),
              "list_date_matched_share": float(P["symbol"].isin(list(xm["list_day"])).mean()) if xm is not None else 0.0}
    if xm is not None:
        dl_ = xm["L"][xm["L"]["delist_date"] != ""]
        inu = dl_.index.isin(list(S))
        xstats.update({"exch_delisted": int(len(dl_)), "exch_delisted_in_universe": int(inu.sum()),
                       "exch_delisted_missing_by_year": dl_[~inu]["delist_date"].str[:4].value_counts().sort_index().to_dict()})
    # quality
    P["Qpe"] = (P["pe"] > 0) & (P["pe"] <= 30)
    P["Qroe"] = P["Qpe"] & (P["p_roe"] > 0)
    P["Q2y"] = P["Qpe"] & P["prof2"].fillna(False).astype(bool)
    # growth
    P["G3y"] = P["g_tr"] >= 0.30
    P["Gttm"] = P["g_ttm"] >= 0.30
    P["Goracle"] = P["g_fwd"] >= 0.30
    # hot industry (data-driven)
    ind = P[P["industry"] != ""]
    cnt = ind.groupby(["me", "industry"])["symbol"].transform("size")
    ind = ind[cnt >= 5]
    agg = ind.groupby(["me", "industry"]).agg(r6=("m_r6", "mean"), r12=("m_r12", "mean"),
                                              n6=("m_r6", "count"))
    tt = ind[np.isfinite(ind["ttm0"]) & np.isfinite(ind["ttm1"])].groupby(["me", "industry"]).agg(
        t0=("ttm0", "sum"), t1=("ttm1", "sum"))
    agg = agg.join(tt)
    agg["pg"] = np.where(agg["t1"] > 0, agg["t0"] / agg["t1"] - 1, np.nan)
    for c in ("r6", "r12", "pg"):
        agg[c + "_top"] = agg.groupby(level=0)[c].rank(pct=True, ascending=True) > 0.80
    agg = agg.reset_index()
    P = P.merge(agg[["me", "industry", "r6_top", "r12_top", "pg_top", "r6", "pg"]], on=["me", "industry"], how="left")
    for c in ("r6_top", "r12_top", "pg_top"):
        P[c] = P[c].fillna(False).astype(bool)
    P["Hdata"] = P["r6_top"] | P["pg_top"]
    P["H12"] = P["r12_top"] | P["pg_top"]

    def cal_mask(delay):
        out = np.zeros(len(P), bool)
        th = P["themes"].values
        ymv = P["ym"].values
        for lo, hi, ts in CALENDAR:
            lo2 = add_months(lo, delay)
            inm = (ymv >= lo2) & (ymv <= hi)
            rx = "|".join(ts)
            hit = pd.Series(th).str.contains(rx).values
            out |= inm & hit
        return out

    P["Hcal"] = cal_mask(0)
    P["Hcal6"] = cal_mask(6)
    P["Htoday"] = pd.Series(P["themes"].values).str.contains("|".join(TODAY_THEMES)).values
    # sort for ranking
    P["rank_g"] = P["g_tr"].fillna(-9)
    # ---------------- months
    me_all = np.array(sorted(P["me"].unique()))
    true_me = [m for m in me_all if (dt.date(1970, 1, 1) + dt.timedelta(days=int(m) + 1)).day == 1]
    months = [m for m in true_me if ym(m) >= START]
    t1_of = {m: int(np.searchsorted(D, m, side="right")) for m in months}
    months = [m for m in months if t1_of[m] < nd]
    mi = {m: i for i, m in enumerate(months)}
    di_of = {m: int(np.searchsorted(D, m, side="right") - 1) for m in months}
    ddc_m = np.array([dd_csi[di_of[m]] for m in months])
    dde_m = np.array([dd_ew[di_of[m]] for m in months])
    Pm = P[P["me"].isin(months)].copy()
    Pm = Pm[~Pm["excluded"]]
    print(f"signals ready: {len(Pm)} stock-months, {len(months)} months, {time.time() - t_start:.0f}s", flush=True)

    # ---------------- strategies
    def targets(conds, rank="g_tr", exclude_syms=None, cap=MAX_N):
        m = np.ones(len(Pm), bool)
        for c in conds:
            m &= Pm[c].values.astype(bool)
        x = Pm[m]
        if exclude_syms is not None:
            x = x[~x["symbol"].isin(exclude_syms)]
        x = x.assign(_g=x[rank].fillna(-9), _pe=x["pe"].fillna(1e9)).sort_values(
            ["me", "_g", "_pe"], ascending=[True, False, True])
        if cap:
            x = x[x.groupby("me").cumcount() < cap]
        g = x.groupby("me")["sidx"].apply(np.array).to_dict()
        return {t1_of[m]: g.get(m, np.zeros(0, int)) for m in months}

    def timed(T, sig_on, hold):
        on = np.zeros(len(months), bool)
        for i in range(len(months)):
            if sig_on[max(0, i - hold + 1):i + 1].any():
                on[i] = True
        return {t1_of[m]: (T[t1_of[m]] if on[i] else np.zeros(0, int)) for i, m in enumerate(months)}, on

    def sig(kind, idx, thr):
        ddm = ddc_m if idx == "csi" else dde_m
        if kind == "dd":
            return ddm <= -thr
        eps = episodes(ddm, months, thr)
        on = np.zeros(len(months), bool)
        for e in eps:
            i = mi[e]
            on[i:i + 6] = True
        return on

    t_mon = np.array([t1_of[m] for m in months])
    month_ret_bm = monthly(np.cumprod(1 + bench_ret), t_mon)

    # factors (monthly, forward windows = the same next-day-close windows)
    Pf = P[P["me"].isin(months) & np.isfinite(P["ret"])].copy()
    Pf["r1"] = Pf.groupby("symbol")["adj"].pct_change()
    Pf["mom"] = (1 + Pf["m_r12"]) / (1 + Pf["r1"]) - 1
    fac = {}
    for m, x in Pf.groupby("me"):
        r = x["ret"].clip(-0.95, 5)
        f = {"MKT": r.mean()}
        for nm, col, hi_good in (("SMB", "mcap_cny", False), ("HML", "v_ey", True), ("MOM", "mom", True)):
            q = x[col].rank(pct=True)
            lo_, hi_ = r[q <= 0.3].mean(), r[q >= 0.7].mean()
            f[nm] = (hi_ - lo_) if hi_good else (lo_ - hi_)
        fac[m] = f
    F = pd.DataFrame(fac).T.reindex(months)

    results, navs, contribs = [], {}, {}

    def evaluate(key, out, on_months=None, T=None):
        nav = out["nav"]
        mret = monthly(nav, t_mon)
        rows = []
        for pn, lo in PERIODS:
            i0 = next(i for i, m in enumerate(months) if ym(m) >= add_months(lo, -1))
            sl = slice(i0, len(months) - 1)
            r = mret[sl]
            r = r[np.isfinite(r)]
            if len(r) < 24:
                continue
            bmr = month_ret_bm[sl][:len(r)]
            sew = navs["EW_small"]["m"][sl][:len(r)] if "EW_small" in navs else np.full(len(r), np.nan)
            n_ = len(r)
            yrs = n_ / 12
            cagr = np.prod(1 + r) ** (1 / yrs) - 1
            bc = np.prod(1 + bmr) ** (1 / yrs) - 1
            sc = np.prod(1 + sew) ** (1 / yrs) - 1
            w = np.cumprod(1 + r)
            dnav = nav[t_mon[i0]:]
            dnav = dnav[np.isfinite(dnav)]
            mdd = float(np.min(dnav / np.maximum.accumulate(dnav) - 1))
            ms = months[i0:i0 + n_]
            names = [out["held_n"].get(t1_of[m], 0) for m in ms]
            inv = [len(T[t1_of[m]]) > 0 for m in ms] if T is not None else [True] * n_
            avg_n = float(np.mean([x for x, iv in zip(names, inv) if iv])) if any(inv) else 0.0
            res = {"key": key, "period": pn, "months": n_, "cagr_net": cagr, "bench_cagr": bc, "exc_csi300": cagr - bc,
                   "smallew_cagr": sc, "exc_smallew": cagr - sc, "vol": float(np.std(r, ddof=1) * np.sqrt(12)),
                   "sharpe": float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(12)) if np.std(r) > 0 else np.nan,
                   "mdd": mdd, "avg_names": avg_n, "pct_invested": float(np.mean(inv)),
                   "hit_vs_csi300": float(np.mean(r > bmr)), "hit_vs_smallew": float(np.mean(r > sew)),
                   "turnover_yr": out["traded"] / 2 / max((len(months) - 1) / 12, 1e-9) if pn == PERIODS[0][0] else np.nan}
            Fm = F.iloc[i0:i0 + n_]
            okf = Fm.notna().all(1).values
            if okf.sum() >= 36:
                b, t, r2 = saq.nw_ols(r[okf], Fm.values[okf])
                res.update({"alpha_yr": (1 + b[0]) ** 12 - 1, "alpha_t": t[0], "b_mkt": b[1], "b_smb": b[2],
                            "b_hml": b[3], "b_mom": b[4], "t_smb": t[2], "t_hml": t[3], "r2": r2})
            if pn == "2012-latest":
                res["exc_note"] = "CSI 300 index until 2012-05-25, ETF 510300 after"
            rows.append(res)
        return rows, mret

    def run(key, T, cost=COST, cash="cash", record=True, meta_=None, on=None, limits=True):
        out = eng.run(T, cost=cost, cash=cash, start=t_mon[0], limits=limits)
        rows, mret = evaluate(key, out, T=T)
        navs[key] = {"nav": out["nav"], "m": mret}
        contribs[key] = out["contrib"]
        for r in rows:
            r.update(meta_ or {})
            r["cost_mult"] = cost / COST
            r["fill"] = cash
        if record:
            results.extend(rows)
        return out, rows

    # benchmarks
    smallT = {}
    for m in months:
        x = Pm[(Pm["me"] == m) & Pm["S30"]]
        smallT[t1_of[m]] = x["sidx"].values
    allT2 = {t1_of[m]: Pm.loc[Pm["me"] == m, "sidx"].values for m in months}
    run("EW_small", smallT, cost=0.0, meta_={"group": "benchmark", "label": "小盘等权(底部 30%,无成本)"})
    run("EW_all", allT2, cost=0.0, meta_={"group": "benchmark", "label": "全 A 等权(无成本)"})
    print(f"benchmarks done, {time.time() - t_start:.0f}s", flush=True)
    MAIN = {"N": "N36", "S": "S30", "Q": "Qpe", "G": "G3y", "H": "Hdata"}
    specs = []
    for c in "NSQGH":
        specs.append(("alone", c, [MAIN[c]]))
    specs.append(("all5", "NSQGH", [MAIN[c] for c in "NSQGH"]))
    for c in "NSQGH":
        specs.append(("minus1", "NSQGH-" + c, [MAIN[x] for x in "NSQGH" if x != c]))
    swaps = {"N": ["N12", "N24"], "S": ["S10bn"], "Q": ["Qroe", "Q2y"], "G": ["Gttm", "Goracle"],
             "H": ["H12", "Hcal", "Hcal6"]}
    for base in ("NSQGH", "NSQG"):
        for c, vs in swaps.items():
            if c not in base:
                continue
            for v in vs:
                conds = [v if x == c else MAIN[x] for x in base]
                specs.append(("variant", f"{base}[{c}={v}]", conds))
    specs.append(("alone", "G[Goracle]", ["Goracle"]))
    specs.append(("variant", "SQG[G=Goracle]", ["S30", "Qpe", "Goracle"]))
    specs.append(("variant", "NSQG[H=Htoday]", ["N36", "S30", "Qpe", "G3y", "Htoday"]))
    TT = {}
    for grp, key, conds in specs:
        rank = "g_fwd" if "Goracle" in conds else ("g_ttm" if "Gttm" in conds else "g_tr")
        T = targets(conds, rank=rank)
        TT[key] = (T, conds, rank)
        oracle = "Goracle" in conds
        hind = any(c in ("Hcal", "Htoday") for c in conds)
        run(key, T, meta_={"group": grp, "conds": "+".join(conds), "oracle": oracle, "hindsight": hind})
    for c in "NSQGH":                     # every qualifying stock, equal weight, no 30-name cap / ranking
        run(c + "|all_ew", targets([MAIN[c]], cap=None), meta_={"group": "alone_uncapped", "conds": MAIN[c]})
    run("Goracle|all_ew", targets(["Goracle"], cap=None), meta_={"group": "alone_uncapped", "conds": "Goracle",
                                                                 "oracle": True})
    for key in ("EW_small", "NSQGH-H", "NSQGH"):
        T = smallT if key == "EW_small" else TT[key][0]
        run(key + "|no_limits", T, cost=0.0 if key == "EW_small" else COST, limits=False,
            meta_={"group": "no_limits"})
    # the belief "all conditions can be met at once mostly after big drops": qualifiers vs drawdown
    belief = []
    for key in ("NSQGH", "NSQGH-H", "NSQGH-G", "NSQGH-Q"):
        n_q = np.array([len(TT[key][0][t1_of[m]]) for m in months])
        n_unc = np.array([len(targets(TT[key][1], cap=None)[t1_of[m]]) for m in months]) if key == "NSQGH-H" else n_q
        for idx, ddm in (("csi", ddc_m), ("ew", dde_m)):
            for thr in (0.20, 0.30):
                on = ddm <= -thr
                belief.append({"strategy": key, "index": idx, "threshold": thr, "months_dd": int(on.sum()),
                               "avg_n_in_dd": float(n_unc[on].mean()) if on.any() else np.nan,
                               "avg_n_otherwise": float(n_unc[~on].mean()),
                               "pct_months_nonempty_in_dd": float((n_unc[on] > 0).mean()) if on.any() else np.nan,
                               "pct_months_nonempty_otherwise": float((n_unc[~on] > 0).mean()),
                               "corr_n_dd": float(np.corrcoef(n_unc, -ddm)[0, 1])})
    BEL = pd.DataFrame(belief)
    print(f"ablation done ({len(specs)} strategies), {time.time() - t_start:.0f}s", flush=True)
    # 2x cost and bench fill on key strategies
    # NSQG[G=Gttm] added after the first results (best tradable variant): post-hoc robustness, labelled so
    for key in ("NSQGH", "NSQGH-H", "S", "NSQGH-N", "NSQGH-G", "NSQG[G=Gttm]"):
        T, conds, rank = TT[key]
        run(key, T, cost=2 * COST, meta_={"group": "cost2x", "conds": "+".join(conds)})
        run(key, T, cash="bench", meta_={"group": "fill_bench", "conds": "+".join(conds)})
    # timing
    timing_rows = []
    allT_sig = {"EW_all": allT2, "EW_small": smallT}
    for base in ("NSQGH", "NSQGH-H", "S", "EW_small"):
        T = TT[base][0] if base in TT else allT_sig[base]
        for idx in ("csi", "ew"):
            for kind in ("dd", "w"):
                for thr in (0.20, 0.30):
                    on = sig(kind, idx, thr)
                    for hold in (6, 12):
                        Tt, inv = timed(T, on, hold)
                        for cash in ("cash", "bench"):
                            key = f"{base}|{kind}{int(thr * 100)}_{idx}|hold{hold}"
                            run(key, Tt, cash=cash, cost=0.0 if base == "EW_small" else COST,
                                meta_={"group": "timing", "base": base, "timing": f"{kind}{int(thr * 100)}_{idx}",
                                       "hold": hold, "months_on": int(inv.sum())})
    print(f"timing done, {time.time() - t_start:.0f}s", flush=True)
    # leave out top 5 contributors
    for key in ("NSQGH", "NSQGH-H", "NSQGH-N", "S", "NSQGH-Q", "NSQG[G=Gttm]"):
        T, conds, rank = TT[key]
        top = np.argsort(-contribs[key])[:5]
        T2 = targets(conds, rank=rank, exclude_syms=set(S[top]))
        run(key + "|ex_top5", T2, meta_={"group": "ex_top5", "conds": "+".join(conds), "top5": " ".join(S[top])})
    RES = pd.DataFrame(results)
    # ---------------- multiple testing
    strat = RES[(RES["period"] == "2008-latest") & (RES["group"].isin(["alone", "all5", "minus1", "variant", "timing"]))
                & (RES["fill"] == "cash")]
    n_var = len(strat)
    ex_m = {}
    for k in strat["key"]:
        r = navs[k]["m"] - navs["EW_small"]["m"]
        ex_m[k] = r[np.isfinite(r)]
    srs = {k: np.mean(v) / np.std(v, ddof=1) for k, v in ex_m.items() if len(v) > 24 and np.std(v) > 0}
    sr_var = float(np.var(list(srs.values()), ddof=1))
    dsr_rows = {}
    for k, v in ex_m.items():
        if k not in srs:
            continue
        s_ = pd.Series(v)
        p_, sr0 = dsr(srs[k], len(v), float(s_.skew()), float(s_.kurt() + 3), sr_var, len(srs))
        dsr_rows[k] = (p_, sr0)
    RES["dsr"] = RES["key"].map(lambda k: dsr_rows.get(k, (np.nan, np.nan))[0])
    RES.loc[RES["period"] != "2008-latest", "dsr"] = np.nan
    RES["sr_excess_m"] = RES["key"].map(srs)
    bonf = mm._bonf_t(n_var)
    # ---------------- persistence (base rate)
    pp = P[(P["ym"] >= "2008-01") & ~P["excluded"]]
    pers = []
    for lab, mask in (("全部", np.ones(len(pp), bool)), ("小盘 S30", pp["S30"].values),
                      ("次新 N36", pp["N36"].values), ("小盘+次新+绩优", (pp["S30"] & pp["N36"] & pp["Qpe"]).values)):
        x = pp[mask]
        x = x[np.isfinite(x["g_fwd"])]
        for gname in ("G3y", "Gttm"):
            hit = x[x[gname]]
            pers.append({"group": lab, "signal": gname, "n_signal": len(hit), "n_base": len(x),
                         "p_fwd30_given_signal": hit["Goracle"].mean() if len(hit) else np.nan,
                         "p_fwd30_unconditional": x["Goracle"].mean(),
                         "median_fwd_cagr_given_signal": hit["g_fwd"].median() if len(hit) else np.nan,
                         "p_fwd_loss_given_signal": (hit["g_fwd"] <= -1 + 1e-9).mean() if len(hit) else np.nan})
    PERS = pd.DataFrame(pers)
    # ---------------- episodes
    ep_rows = []
    for idx, ddm in (("csi", ddc_m), ("ew", dde_m)):
        for thr in (0.20, 0.30):
            for e in episodes(ddm, months, thr):
                i = mi[e]
                trough = float(np.min(ddm[i:i + 12]))
                for key in ("NSQGH", "NSQGH-H", "NSQG[H=Htoday]", "S"):
                    T = TT[key][0][t1_of[e]]
                    row = {"index": idx, "threshold": thr, "signal_month": ym(e), "dd_at_signal": float(ddm[i]),
                           "trough_dd_next_12m": trough, "strategy": key, "n_bought": len(T),
                           "bought": " ".join(S[T][:30])}
                    for h, nm in ((126, "6m"), (252, "12m"), (504, "24m")):
                        t0 = t1_of[e]
                        t1 = min(t0 + h, nd - 1)
                        row[f"ret_{nm}"] = bh_return(M, T, t0, t1) if len(T) else np.nan
                        row[f"csi300_{nm}"] = bl[t1] / bl[t0] - 1
                        row[f"smallew_{nm}"] = navs["EW_small"]["nav"][t1] / navs["EW_small"]["nav"][t0] - 1
                        if t0 + h >= nd:
                            row[f"ret_{nm}"] = np.nan if t0 + h > nd + 5 else row[f"ret_{nm}"]
                    ep_rows.append(row)
    EP = pd.DataFrame(ep_rows)
    # ---------------- calendar years
    yr_rows = []
    for key in ("NSQGH", "NSQGH-H", "NSQGH-N", "S", "G", "NSQG[G=Gttm]", "EW_small", "EW_all"):
        nav = navs[key]["nav"]
        for y in range(2008, int(ym(D[-1])[:4]) + 1):
            k0 = np.searchsorted(D, saq.day(f"{y}-01-01")) - 1
            k1 = np.searchsorted(D, saq.day(f"{y + 1}-01-01")) - 1
            k0 = max(k0, t_mon[0])
            if k1 <= k0 or not np.isfinite(nav[k0]):
                continue
            yr_rows.append({"key": key, "year": y, "ret": nav[k1] / nav[k0] - 1, "csi300": bl[k1] / bl[k0] - 1})
    YR = pd.DataFrame(yr_rows)
    # ---------------- live list
    LIVE, live_state = live_list(P, info, M, D, dd_csi, dd_ew, Path(a.scratch), si)
    live_state["xstats"] = xstats
    # ---------------- coverage
    cov = coverage(M, D, S, info, P)
    RES = add_comparison(RES, a.compare)
    write_outputs(RES, PERS, EP, YR, LIVE, live_state, cov, cl, M, n_var, bonf, sr_var, len(srs), months, D, t_start,
                  BEL)


def sb_level(bench, D):
    return saq.series_at(bench, D).astype(float)


def monthly(level, t_mon):
    x = level[t_mon]
    return np.r_[x[1:] / x[:-1] - 1, np.nan]


def bh_return(M, T, t0, t1):
    """Equal-weight buy-and-hold from the close of t0 (or the first buyable day) to t1."""
    R = M["R"]
    out = []
    for s in T:
        d0 = t0
        while d0 < t1 and (not M["TR"][d0, s] or M["LU"][d0, s]):
            d0 += 1
        if d0 >= t1:
            continue
        r = R[d0 + 1:t1 + 1, s].astype(float)
        r = np.where(np.isfinite(r), r, 0.0)       # after delisting: cash at the last close
        out.append(np.prod(1 + r) - 1)
    return float(np.mean(out)) if out else np.nan


_FD = {}


def first_trading_days(scr):
    if not _FD:
        files = [str(scr / "markets" / ex / "eod" / "*.parquet") for ex in EXCHANGES]
        df = duckdb.connect().execute(f"select symbol, min(date) d0 from read_parquet({files}) group by 1").df()
        _FD.update(dict(zip(df["symbol"], df["d0"].values.astype("datetime64[D]").astype(np.int64))))
    return _FD


def live_list(P, info, M, D, dd_csi, dd_ew, scr, si):
    last = P["me"].max()
    x = P[P["me"] == last].copy()
    # IPOs too young for the panel (market_models needs 130 trading days): add from EODHD Highlights
    fd = dict(first_trading_days(scr))
    if M.get("xmeta") is not None:
        fd.update({s: d for s, d in M["xmeta"]["list_day"].items() if s in fd})
    have = set(x["symbol"])
    G = pd.read_parquet(scr / "ashare_combo" / "growth_all.parquet")
    G = G[G["me"] == G["me"].max()].set_index("symbol")
    extra = []
    for s, d0 in fd.items():
        if s in have or s not in si or s not in G.index:
            continue
        age = (last - d0) / 30.44
        if not 3 <= age <= 36:
            continue
        i = info.loc[s] if s in info.index else None
        if i is None or not np.isfinite(i["hl_mcap_cny"]):
            continue
        g = G.loc[s]
        pe = i["hl_mcap_cny"] / g["ttm0"] if np.isfinite(g["ttm0"]) and g["ttm0"] > 0 else np.nan
        extra.append({"symbol": s, "me": last, "mcap_cny": i["hl_mcap_cny"], "pe": pe, "age_m": age,
                      "g_tr": g["g_tr"], "g_ttm": g["g_ttm"], "industry": i["industry"], "themes": i["themes"],
                      "cur_name": i["name"], "source": "EODHD Highlights (younger than the panel)",
                      "excluded": bool(M["STX"][-1, si[s]]) if M.get("xmeta") is not None else False})
    if extra:
        x = pd.concat([x.assign(source="panel"), pd.DataFrame(extra)], ignore_index=True)
    x["mcap_pct"] = x["mcap_cny"].rank(pct=True)
    x["S30"] = x["mcap_pct"] <= 0.30
    x["N36"] = (x["age_m"] >= 3) & (x["age_m"] <= 36)
    x["Qpe"] = (x["pe"] > 0) & (x["pe"] <= 30)
    x["G3y"] = x["g_tr"] >= 0.30
    x["Gttm"] = x["g_ttm"] >= 0.30
    x["Htoday"] = x["themes"].fillna("").str.contains("|".join(TODAY_THEMES))
    for c in ("Hdata", "excluded"):
        x[c] = x[c].fillna(False).astype(bool) if c in x else False
    x = x[~x["excluded"]]
    f1 = x["N36"]
    f2_ = f1 & x["S30"]
    f3 = f2_ & x["Qpe"]
    funnel = {"N36": int(f1.sum()), "N36+S30": int(f2_.sum()), "N36+S30+Qpe": int(f3.sum()),
              "N36+S30+Qpe+G3y": int((f3 & x["G3y"]).sum()), "N36+S30+Qpe+Gttm": int((f3 & x["Gttm"]).sum()),
              "S30+Qpe+Gttm": int((x["S30"] & x["Qpe"] & x["Gttm"]).sum())}
    core = x[x["N36"] & x["S30"] & x["Qpe"] & (x["G3y"] | x["Gttm"])].copy()
    core["all5_data"] = core["G3y"] & core["Hdata"]
    core["all5_theme"] = core["G3y"] & core["Htoday"]
    core = core.sort_values(["G3y", "g_tr", "pe"], ascending=[False, False, True])
    cols = ["symbol", "cur_name", "industry", "themes", "age_m", "mcap_cny", "mcap_pct", "pe", "g_tr", "g_ttm",
            "G3y", "Gttm", "Hdata", "Htoday", "all5_data", "all5_theme", "source"]
    core = core[cols].rename(columns={"cur_name": "name"})
    state = {"date": saq.dstr(D[-1]), "dd_csi300": float(dd_csi[-1]), "dd_ew_all": float(dd_ew[-1]),
             "n_universe": int(len(x)), "funnel": funnel}
    return core, state


def coverage(M, D, S, info, P):
    last = M["last"]
    alive = M["alive"]
    dead_years = pd.Series([ym(D[last[s]])[:4] for s in range(len(S)) if not alive[s] and last[s] >= 0]).value_counts().sort_index()
    n_by_year = {}
    for y in range(2005, int(ym(D[-1])[:4]) + 1):
        k = np.searchsorted(D, saq.day(f"{y}-06-30"))
        k = min(k, len(D) - 1)
        n_by_year[y] = int(np.isfinite(M["R"][k]).sum())
    fd = first_trading_days(None)
    ipo = info["ipo_date"].dropna()
    diffs = []
    for s, v in ipo.items():
        if s in fd and str(v) >= "2005":
            try:
                diffs.append(abs(int(fd[s]) - saq.day(v)))
            except ValueError:
                pass
    diffs = np.array(diffs)
    return {"delisted_by_year": dead_years.to_dict(), "listed_mid_year": n_by_year,
            "ipo_date_n": int(len(diffs)), "ipo_date_within_7d": float(np.mean(diffs <= 7)) if len(diffs) else np.nan,
            "ipo_date_within_31d": float(np.mean(diffs <= 31)) if len(diffs) else np.nan,
            "st_name_now": int(info["name"].str.upper().str.replace(" ", "").str.match(r"^\*?ST").sum())}


CMP_COLS = ["cagr_net", "exc_csi300", "exc_smallew", "sharpe", "mdd", "avg_names", "alpha_yr", "alpha_t"]


def add_comparison(RES, path):
    """Attach the numbers of the original run (EODHD first day as listing date, price-inferred ST) as *_inferred."""
    if not path or not Path(path).exists():
        return RES
    C = pd.read_csv(path)
    k = ["key", "period", "group", "fill", "cost_mult"]
    for df in (RES, C):
        df["cost_mult"] = df["cost_mult"].round(3)
        df["group"] = df["group"].fillna("")
    C = C[k + CMP_COLS].drop_duplicates(k).rename(columns={c: c + "_inferred" for c in CMP_COLS})
    return RES.merge(C, on=k, how="left")


def write_outputs(RES, PERS, EP, YR, LIVE, live_state, cov, cl, M, n_var, bonf, sr_var, n_sr, months, D, t_start,
                  BEL):
    OUT.mkdir(parents=True, exist_ok=True)
    RES.to_csv(OUT / "results.csv", index=False, float_format="%.6g")
    abl = RES[RES["group"].isin(["alone", "all5", "minus1", "variant", "benchmark"]) & (RES["fill"] == "cash")
              & (RES["cost_mult"] == 1)]
    abl.to_csv(OUT / "ablation.csv", index=False, float_format="%.6g")
    EP.to_csv(OUT / "episodes.csv", index=False, float_format="%.6g")
    LIVE.to_csv(OUT / "live_list.csv", index=False, float_format="%.6g")
    YR.to_csv(OUT / "yearly.csv", index=False, float_format="%.6g")
    PERS.to_csv(OUT / "persistence.csv", index=False, float_format="%.6g")
    BEL.to_csv(OUT / "belief_qualifiers_vs_drawdown.csv", index=False, float_format="%.6g")
    meta = {"run_date": dt.date.today().isoformat(), "git_sha": mm.git_sha(), "price_last": saq.dstr(D[-1]),
            "first_signal": ym(months[0]), "last_signal": ym(months[-1]), "n_variants_2008": n_var,
            "bonferroni_t": bonf, "sr_var_excess": sr_var, "n_sr": n_sr, "daily_stats": M["stats"],
            "coverage": cov, "live_state": live_state, "runtime_s": round(time.time() - t_start)}
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False, default=str) + "\n")
    write_summary(RES, PERS, EP, YR, LIVE, meta, BEL)
    print(f"done in {time.time() - t_start:.0f}s -> {OUT}", flush=True)


KEY_ZH = {"N": "次新 N36 单独", "S": "小盘 S30 单独", "Q": "绩优 Qpe 单独", "G": "高成长 G3y 单独", "H": "风口 Hdata 单独",
          "NSQGH": "五条全满足", "NSQGH-N": "五条去掉次新", "NSQGH-S": "五条去掉小盘", "NSQGH-Q": "五条去掉绩优",
          "NSQGH-G": "五条去掉高成长", "NSQGH-H": "五条去掉风口(=次新+小盘+绩优+高成长)",
          "G[Goracle]": "高成长【先知版】单独", "SQG[G=Goracle]": "小盘+绩优+高成长【先知版】",
          "NSQG[G=Gttm]": "次新+小盘+绩优+TTM 同比≥30%(事后挑出,见第 9 节)",
          "NSQG[H=Htoday]": "次新+小盘+绩优+高成长+今日题材(AI/机器人,全期,后见之明)",
          "EW_small": "小盘等权(底部 30%,无成本)", "EW_all": "全 A 等权(无成本)"}
VAR_ZH = {"N12": "次新≤12个月", "N24": "次新≤24个月", "S10bn": "小盘=总市值<100亿(按市场规模平减)",
          "Qroe": "绩优+ROE>0", "Q2y": "绩优+连续2年盈利", "Gttm": "高成长=TTM同比≥30%",
          "Goracle": "高成长=【先知】未来3年CAGR≥30%", "H12": "风口=12个月行业动量", "Hcal": "风口=题材日历(后见之明)",
          "Hcal6": "风口=题材日历延迟6个月"}
TIMING_ZH = {"dd20": "回撤≥20%", "dd30": "回撤≥30%", "w20": "首次跌破20%后6个月内", "w30": "首次跌破30%后6个月内"}
# written after reading the results of the pre-registered run (2026-12-12); numbers updated to the rerun with the
# exchange listing dates / ST periods / delisting dates (2026-12-13, section 交易所数据修正后的变化)
VERDICT_ZH = """
**一句话:五个条件同时满足的组合本身不赚钱(扣成本后跑输简单的小盘等权 12-17 个百分点/年);「大跌后才买」没有稳定改善结果;
赚钱的几乎全是「小盘」这一条。** 细节:

1. **五条全满足(可交易版)**:2008 年至今年化 6.6%,2012 年至今 5.0%,2018 年至今 0.9%;同期沪深 300 为 -0.3% / 5.3% / 1.1%,
   小盘等权(不扣成本)为 18.7% / 22.2% / 13.4%。平均只买到 6 只,30% 的月份一只都没有。去掉贡献最大的 5 只后只剩 2.3%;
   因子 alpha +2.3%/年,t 只有 0.4。结论:**这个组合没有证据能赚钱。**
2. **哪个条件在起作用**(第 2 节两张表):
   - 小盘:唯一真正有用的条件。只用小盘(全部等权)年化 17.7%,和小盘等权基准一样;A 股小盘溢价本身很大(2024 年初的小盘暴跌也在里面)。
   - 次新:单独用是负的(全部次新等权 5.1%/年,比小盘等权低 13.7 个百分点/年,因子 alpha -4.9%,t -2.7)。在五条里去掉次新,年化从 6.6% 升到 11.3%。
   - 过去的高增长:单独用是负的(alpha -1.9%,t -2.5)。原因见第 6 节:过去 3 年净利润 CAGR ≥30% 的公司,未来 3 年继续 ≥30% 的只有 16%,
     比全体的 18% 还低;TTM 同比 ≥30% 稍好(22%)。**A 股 30% 的高增长几乎不持续**,所以用过去的增长代替「未来 3 年高增长」基本无效。
   - 市盈率 < 30:单独略好于全 A 等权(10.2% vs 6.7%),但这主要是价值因子(E/P),扣掉因子后 alpha ≈ 0。
   - 风口(行业动量 / 行业利润增速,点时版):单独是负的;在五条里**去掉风口反而从 6.6% 升到 17.5%**。题材日历版(后见之明)只有 13.4%,
     延迟 6 个月(只用已经公认的题材)只剩 4.4%:**追已经公认的风口不赚钱**。
   - 真正值钱的是**准确预测未来 3 年的增长**:如果能完美预测(先知版,不可交易),小盘 + PE<30 + 未来高增长年化 41%,比小盘等权高 22 个百分点/年。
     问题是,从历史数据看,这种预测做不到(第 6 节)。没有分析师一致预期数据,无法检验「用一致预期」能否接近这个上限。
3. **大跌后再买**:
   - 你说「五个条件同时满足的时候通常在大跌之后」有一半对:回撤 ≥20% 的月份,满足四个条件(不含风口)的股票平均 22 只,其他月份约 10 只;
     但两种月份里「至少有一只」的比例差不多(约 91%)。而 2008 年初、2015 年 7 月这两次最大的下跌刚开始时,一只都没有(估值还太高)。
   - 收益上,择时没有稳定的帮助:不择时的「次新+小盘+绩优+高成长」年化 17.5%,16 个择时版本(两个指数 × 两种门槛 × 两种规则 × 持有 6 / 12 个月)
     在 0.0% 到 17.1% 之间,没有一个更高。小盘等权也一样(不择时 18.7%,择时版最高 17.8%)。五条全满足里有几个择时版本好一些
     (例如全 A 等权回撤 ≥20%、持有 12 个月:11.2% vs 6.6%),但同类的其他版本更差(最差 -3.1%),95 个变体里这种差异在随机范围内(DSR ≈ 0)。
     最接近「暴跌后半年内买入」的规则(首次跌破 20% / 30% 后 6 个月内)全部比不择时差:A 股暴跌后常常还有第二段下跌(2008、2015-16、2018)。
   - 不择时一直持有的小盘组合,最大回撤也有 -65% 到 -70%,择时没有明显降低回撤。
4. **唯一看起来不错的变体**:把「过去 3 年增长」换成「TTM 净利润同比 ≥30%」,次新 + 小盘 + PE<30 + TTM 同比 ≥30%:年化 35.4%(2018 年至今 22.9%),
   2 倍成本 31.7%,去掉前 5 名 28.2%,因子 alpha +16%/年,t 2.3。但这是 95 个变体里挑出来的最好一个,
   Bonferroni 需要 t > 3.5,DSR 只有约 3%;2021 年一年贡献了 +188%。只能当作值得以后实盘外跟踪的假设,不是已经证明的规律。
5. **现在**:截至 2026-12-10,沪深 300 距 2 年高点 -19.6%,全 A 等权 -23.9%(10 月已跌破 -20%),按你的标准算「大跌之后」。
   但今天同时满足次新 + 小盘 + PE<30 + 高成长的只有 2 只,都不属于 AI / 机器人题材(见第 10 节)。
"""


def xmeta_section(RES, meta):
    """Before / after table: exchange listing dates + ST periods + delisting dates vs the original inference."""
    if "cagr_net_inferred" not in RES.columns:
        return []
    xs = meta["live_state"].get("xstats", {})
    ds = meta["daily_stats"]
    L = ["## 交易所数据修正后的变化", ""]
    L.append(f"""这一版用深交所 / 上交所官网的数据(`data/ashare_meta/`,由 `scripts/ashare_exchange_meta.py` 生成)替换了三处推断:
- **次新**:用交易所的准确上市日期代替 EODHD 第一个交易日(回测股票里 {pc(xs.get('list_date_matched_share'), 1)} 匹配到上市日期)。
  2008 年起的股票-月里,次新 N36 标记变化的有 {xs.get('N36_changed', 0):,} 个(原 {xs.get('N36_eod', 0):,} → 现 {xs.get('N36_used', 0):,})。
- **ST**:按交易所的历史 ST / *ST / 退市整理区间逐月剔除(点时,不再用「现在的名字」剔除全部历史);ST / *ST 期间主板按 5% 涨跌停
  (2026-07-06 起 10%,从价格数据看出来的),2006-10 起未完成股改的「S」股同样按 5%(但不剔除)。匹配不到交易所数据的股票仍用价格推断。2008 年起被剔除的股票-月:原 {xs.get('excluded_inferred', 0):,},
  现 {xs.get('excluded_used', 0):,}(两者重合 {xs.get('excluded_both', 0):,})。按 5% 处理的股票-日:原推断 {ds.get('st_regime_days', 0):,},
  现 {ds.get('st_limit_days_used', 0):,}。
- **退市**:交易所退市日期之后的 EODHD 行删除({ds.get('rows_after_exchange_delisting_dropped', 0)} 行),交易所列为已退市的股票按已退市处理。
  交易所终止上市列表里的 {xs.get('exch_delisted', 0)} 只 A 股,回测股票池里有 {xs.get('exch_delisted_in_universe', 0)} 只;
  缺的(EODHD 有价格但没有财报,进不了股票池)按退市年份:{xs.get('exch_delisted_missing_by_year', {})}。
""")
    R0 = RES[(RES["fill"] == "cash")]

    def g(k, per, grp=None, cost=1.0):
        x = R0[(R0["key"] == k) & (R0["period"] == per) & (R0["cost_mult"].round(2) == cost)]
        if grp:
            x = x[x["group"] == grp]
        return x.iloc[0] if len(x) else None
    rows = []
    for k, grp, cost, lab in (("NSQGH", "all5", 1.0, None), ("NSQGH-H", "minus1", 1.0, None), ("N", "alone", 1.0, None),
                              ("S", "alone", 1.0, None), ("G", "alone", 1.0, None), ("EW_small", "benchmark", 0.0, None),
                              ("NSQG[G=Gttm]", "variant", 1.0, None),
                              ("NSQG[G=Gttm]", "cost2x", 2.0, "次新+小盘+绩优+TTM 同比≥30%,2 倍成本"),
                              ("NSQG[G=Gttm]|ex_top5", "ex_top5", 1.0, None)):
        for per in [p[0] for p in PERIODS]:
            r = g(k, per, grp, cost)
            if r is None:
                continue
            rows.append([(lab or key_zh(k)) if per == PERIODS[0][0] else "", per,
                         f"{pc(r['cagr_net_inferred'])} → {pc(r['cagr_net'])}",
                         f"{pc(r['exc_smallew_inferred'], sign=True)} → {pc(r['exc_smallew'], sign=True)}"
                         if np.isfinite(r["exc_smallew"]) else "",
                         f"{f2(r['alpha_t_inferred'], 1)} → {f2(r['alpha_t'], 1)}",
                         f"{r['avg_names_inferred']:.0f} → {r['avg_names']:.0f}" if np.isfinite(r["avg_names_inferred"]) else ""])
    L.append(md_table(["策略", "区间", "年化(原 → 现)", "超额 vs 小盘等权", "alpha t", "平均持股"], rows))
    L.append("")
    L.append(XMETA_VERDICT_ZH.strip())
    L.append("")
    return L


# written after reading the rerun with exchange data (numbers from that run, 2026-12-13)
XMETA_VERDICT_ZH = """
**结论:换成交易所数据后,结论一个都没变,数字只差零点几个百分点。**
- 五条全满足 2008 年至今 6.3% → 6.6%,2012 年至今和 2018 年至今不变(5.0%、0.9%);仍然跑输小盘等权 12-17 个百分点/年。
- 事后挑出的「次新 + 小盘 + PE<30 + TTM 同比 ≥30%」:2008 年至今 35.3% → 35.4%,2018 年至今 22.9% → 22.9%,
  2 倍成本 31.7% 不变,去掉前 5 名 28.1% → 28.2%,alpha t 2.3 不变;DSR 4% → 3%(变体离散度略变)。仍然是没通过多重检验的假设。
- 变化最大的是「小盘 S30 单独(前 30 只)」:14.2% → 15.2%(2018 年至今 9.4% → 11.6%)。差别来自剔除规则:原来用「现在名字带 ST」
  剔除了后来才变成 ST 的股票的全部历史(前视偏差),同时漏掉了很多历史 ST;现在按当时的状态剔除(没有再逐项拆分哪一项贡献多少)。
- 为什么变化这么小:EODHD 第一个交易日和交易所上市日 97% 是同一天,次新标记只变了 0.2%;组合本来就要求 PE 0-30 和
  净利润增长,当时是 ST 的公司多半亏损,本来就很少能入选。ST 的 5% 涨跌停现在覆盖了全部 ST 日(原推断只认出 53%),
  但入选股票很少碰到。
- 新发现:主板 ST 股票的涨跌幅从 2026-07-06 起是 10%(价格数据里 5% 涨跌停消失、10% 出现),回测已按此处理。
"""


def key_zh(k):
    if k in KEY_ZH:
        return KEY_ZH[k]
    m = re.match(r"^(\w+)\[(\w)=(\w+)\]$", k)
    if m:
        base = {"NSQGH": "五条", "NSQG": "四条(无风口)"}.get(m.group(1), m.group(1))
        return f"{base},{VAR_ZH.get(m.group(3), m.group(3))}"
    if "|ex_top5" in k:
        return key_zh(k.split("|")[0]) + ",去掉贡献最大 5 只"
    return k


def write_summary(RES, PERS, EP, YR, LIVE, meta, BEL):
    L = []
    R0 = RES[(RES["fill"] == "cash") & (RES["cost_mult"] < 2)]

    def row(k, per, group=None):
        x = R0[(R0["key"] == k) & (R0["period"] == per)]
        if group is not None:
            x = x[x["group"] == group]
        return x.iloc[0] if len(x) else None

    def line(lab, r):
        return [lab, pc(r["cagr_net"]), pc(r["exc_csi300"], sign=True), pc(r["exc_smallew"], sign=True), pc(r["vol"], 0),
                pc(r["mdd"], 0), f"{r['avg_names']:.0f}", pc(r["pct_invested"], 0), f2(r.get("turnover_yr"), 1),
                pc(r.get("alpha_yr"), 1, True), f2(r.get("alpha_t"), 1)]
    head = ["策略", "年化(净)", "超额 vs 沪深300", "超额 vs 小盘等权", "波动", "最大回撤", "平均持股", "持仓月份", "换手/年",
            "因子 alpha", "t"]
    cov = meta["coverage"]
    ls = meta["live_state"]
    L.append("# A 股「次新、小盘、绩优、高成长、风口」组合回测")
    L.append("")
    L.append(f"自动生成:`scripts/ashare_combo_backtest.py`,运行日期 {meta['run_date']},代码版本 `{meta['git_sha']}`。"
             f"数据:EODHD 上交所 + 深交所 A 股日线(含退市股)和财报,价格截至 {meta['price_last']}。信号月 "
             f"{meta['first_signal']} 至 {meta['last_signal']},月末出信号、下一交易日收盘成交。所有定义在看结果前写进了脚本"
             "文档字符串(预先登记),下面每个变体都列出来了。")
    L.append("")
    L.append("## 结论")
    L.append("")
    L.append(VERDICT_ZH.strip() or "(待填写)")
    L.append("")
    L += xmeta_section(RES, meta)
    L.append("## 1. 怎么定义的(预先登记)")
    L.append("")
    exch = meta["live_state"].get("xstats", {}).get("meta_source") == "exchange"
    L.append(("- **次新**:交易所上市日期(匹配不到时用 EODHD 首个交易日)" if exch else "- **次新**:首个交易日(代替上市日)") + """距信号日 3-36 个月(3 个月已经跳过上市后约 20 个交易日的连续涨停);变体 3-12、3-24 个月。
- **小盘**:当月全 A 总市值最低的 30%;变体:总市值 < 100 亿元(按全市场总市值平减到今天的规模)。
- **绩优**:TTM 归母净利润计算的市盈率 0-30;变体:再加 ROE>0;再加最近两个财年都盈利。
- **高成长**:你的定义是「未来 3 年」净利润年均增速 >30%,但没有历史一致预期数据,所以分三种:
  (a) 可交易代理:过去 3 年净利润年化增速 ≥30%(上市不满 3 年的用过去 2 年);变体:TTM 净利润同比 ≥30%;
  (b) 【先知版】上限:实际实现的未来 3 年净利润年化增速 ≥30%。这用了未来数据,只说明「如果能完美预测增长」值多少钱,**不能交易**;
  (c) 基础概率:(a) 有多大概率变成 (b)。
- **风口**:(i) 数据版(点时):所属 EODHD 行业过去 6 个月等权涨幅排前 20%,或行业合计 TTM 利润增速排前 20%;变体 12 个月涨幅。
  (ii) 题材日历(人工整理,**有后见之明偏差**):2007-08 资源;2008-11 至 2010-06 基建 + 资源;2010-07 至 2012 新能源 / 医药 / 消费;
  2013-2015 互联网 / 传媒 / 游戏 / 软件;2016-2018 消费白马 + 供给侧资源;2019-2021 半导体 / 新能源 / 医药 / 白酒;2022 新能源 / 资源 / 军工;
  2023 起 AI 算力 / 机器人 / 半导体。题材按 EODHD 行业和公司简介关键词归类。延迟 6 个月版只用「已经公认」的题材。
- **抄底择时**:指数距离过去 2 年最高点的回撤。指数两种:沪深 300(2009 年前用上证综指,2012-05-28 起用 510300 ETF 含分红)和本文自建的全 A 等权指数。
  变体:回撤 ≥20%、≥30%(信号日状态);首次跌破 20% / 30% 后 6 个月内。择时版在信号出现后至少持有 6 或 12 个月(期间每月按名单调仓),其余时间持现金或沪深 300。
- **组合**:每月等权买入全部符合条件的股票,最多 30 只(先按增长率从高到低,再按市盈率从低到高);没有股票符合时持现金(另报告持沪深 300)。
- **A 股交易现实**:涨停收盘买不进、跌停收盘卖不出(按价格推断:涨跌幅到板且收盘 = 最高 / 最低;主板 10%、科创板 20%、创业板 2020-08-24 起 20%、""" + ("交易所 ST / *ST 区间和 2006-10 起未股改「S」区间内主板 5%(ST 2026-07-06 起 10%)" if exch else "推断的 ST 5%") + """),顺延到下一个能成交的日子;停牌不能交易;退市股保留到最后一个价格并按最后收盘价清算;成本单边 0.3% + 卖出印花税(0.1%,2023-08-28 起 0.05%),关键结果另报 2 倍成本。
""" + ("- **ST**:按交易所历史 ST / *ST / PT / 退市整理区间(深市简称变更历史;沪市由公告重建,见 `data/ashare_meta/README_zh.md`)在信号日点时剔除;"
       "匹配不到交易所数据的股票仍按价格推断。" if exch else
       "- **ST**:EODHD 只有当前名称。名称以 ST / *ST 开头的股票全程剔除;另外按价格推断 5% 涨跌停制度(主板、过去 60 个交易日至少两次 4.85%-5.15% 收在最高 / 最低价且没有超过 5.15% 的涨跌)的股票在当月剔除。"))
    L.append("")
    L.append("## 2. 主要结果(扣成本,空仓时持现金)")
    L.append("")
    L.append("超额 = 年化收益之差。沪深 300 = 指数 / ETF(见定义)。小盘等权 = 当月底部 30% 市值全部等权、每月调仓、不扣成本。"
             "因子 alpha 来自本地四因子回归(市场、规模、价值 E/P、12-1 动量,Newey-West t)。")
    for per in [p[0] for p in PERIODS]:
        L.append("")
        L.append(f"**{per}**")
        L.append("")
        rows = []
        for k in ("EW_small", "EW_all", "N", "S", "Q", "G", "H", "NSQGH", "NSQGH-N", "NSQGH-S", "NSQGH-Q", "NSQGH-G",
                  "NSQGH-H"):
            r = row(k, per)
            if r is not None:
                rows.append(line(key_zh(k), r))
        r = row("SQG[G=Goracle]", per)
        if r is not None:
            rows.append(line(key_zh("SQG[G=Goracle]"), r))
        L.append(md_table(head, rows))
    L.append("")
    L.append(f"沪深 300 同期年化:2008 起 {pc(row('S', '2008-latest')['bench_cagr'])},2012 起 "
             f"{pc(row('S', '2012-latest')['bench_cagr'])},2018 起 {pc(row('S', '2018-latest')['bench_cagr'])}。")
    L.append("")
    L.append("")
    L.append("**单个条件:全部符合条件的股票等权(不限 30 只、不排序)**,2008 年至今 / 2018 年至今。上面「单独」那几行是按增长率排序取前 30 只,"
             "会买到增长最极端的股票;这里看条件本身。")
    L.append("")
    rows = []
    for c in ("N", "S", "Q", "G", "H", "Goracle"):
        a8 = R0[(R0["key"] == c + "|all_ew") & (R0["period"] == "2008-latest")]
        a18 = R0[(R0["key"] == c + "|all_ew") & (R0["period"] == "2018-latest")]
        if not len(a8):
            continue
        a8, a18 = a8.iloc[0], a18.iloc[0]
        lab = {"N": "次新 N36", "S": "小盘 S30", "Q": "绩优 PE 0-30", "G": "高成长 G3y", "H": "风口 Hdata",
               "Goracle": "高成长【先知版】"}[c]
        rows.append([lab, f"{a8['avg_names']:.0f}", pc(a8["cagr_net"]), pc(a8["exc_csi300"], sign=True),
                     pc(a8["exc_smallew"], sign=True), pc(a8.get("alpha_yr"), 1, True), f2(a8.get("alpha_t"), 1),
                     pc(a18["cagr_net"]), pc(a18["exc_smallew"], sign=True)])
    ew_all = R0[(R0["key"] == "EW_all") & (R0["period"] == "2008-latest")].iloc[0]
    L.append(md_table(["条件", "平均只数", "年化 2008-", "超额 vs 沪深300", "超额 vs 小盘等权", "因子 alpha", "t", "年化 2018-",
                       "超额 vs 小盘等权 2018-"], rows))
    L.append("")
    L.append(f"(全 A 等权同期 {pc(ew_all['cagr_net'])}。)")
    L.append("")
    L.append("## 3. 拆解:定义变体(2008 年至今)")
    L.append("")
    rows = []
    var = R0[(R0["group"] == "variant") & (R0["period"] == "2008-latest")]
    for _, r in var.iterrows():
        lab = key_zh(r["key"]) + (" 【先知,不可交易】" if r.get("oracle") is True else "") + \
            (" 【后见之明】" if r.get("hindsight") is True else "")
        rows.append(line(lab, r))
    r = row("G[Goracle]", "2008-latest")
    if r is not None:
        rows.append(line(key_zh("G[Goracle]") + " 【先知,不可交易】", r))
    L.append(md_table(head, rows))
    L.append("")
    L.append("## 4. 抄底择时有没有用")
    L.append("")
    L.append("每行是一个择时规则(指数、门槛、最短持有期);「始终持有」是不择时的同一策略。择时版空仓时持现金 / 持沪深 300 两种都列。")
    T = RES[(RES["group"] == "timing") & (RES["period"] == "2008-latest")]
    for base in ("NSQGH", "NSQGH-H", "S", "EW_small"):
        L.append("")
        L.append(f"**{key_zh(base)}**(2008 年至今)")
        L.append("")
        a_ = R0[(R0["key"] == base) & (R0["period"] == "2008-latest") & (R0["group"] != "timing")].iloc[0]
        rows = [["始终持有", "", "", pc(a_["cagr_net"]), "", pc(a_["mdd"], 0), f2(a_["sharpe"]), "", "", "100%"]]
        for tm in sorted(T[T["base"] == base]["timing"].unique()):
            for hold in (6, 12):
                c = T[(T["base"] == base) & (T["timing"] == tm) & (T["hold"] == hold) & (T["fill"] == "cash")]
                b = T[(T["base"] == base) & (T["timing"] == tm) & (T["hold"] == hold) & (T["fill"] == "bench")]
                if not len(c):
                    continue
                c, b = c.iloc[0], b.iloc[0]
                kind, idx = tm.split("_")
                rows.append([TIMING_ZH.get(kind, kind), "沪深300" if idx == "csi" else "全A等权", f"{hold} 个月",
                             pc(c["cagr_net"]), pc(b["cagr_net"]), pc(c["mdd"], 0), f2(c["sharpe"]), f2(b["sharpe"]),
                             f"{int(c['months_on'])}", pc(c["pct_invested"], 0)])
        L.append(md_table(["择时规则", "指数", "最短持有", "年化(空仓持现金)", "年化(空仓持沪深300)", "最大回撤(现金)",
                           "夏普(现金)", "夏普(沪深300)", "信号覆盖月数", "实际持股月份"], rows))
    L.append("")
    L.append("")
    L.append("**「大跌之后五个条件才容易同时满足」这个说法对不对?** 每月满足条件的股票只数,按信号日指数回撤是否超过门槛分开平均"
             "(四条 = 不限 30 只的全部数量):")
    L.append("")
    rows = []
    for _, r in BEL.iterrows():
        rows.append([key_zh(r["strategy"]), "沪深300" if r["index"] == "csi" else "全A等权", f"≥{int(r['threshold'] * 100)}%",
                     str(r["months_dd"]), f"{r['avg_n_in_dd']:.1f}", f"{r['avg_n_otherwise']:.1f}",
                     pc(r["pct_months_nonempty_in_dd"], 0), pc(r["pct_months_nonempty_otherwise"], 0), f2(r["corr_n_dd"])])
    L.append(md_table(["组合", "指数", "回撤门槛", "回撤月数", "回撤月平均只数", "其他月平均只数", "回撤月有股票的比例",
                       "其他月有股票的比例", "只数与回撤深度相关系数"], rows))
    L.append("")
    nl = RES[(RES["group"] == "no_limits") & (RES["period"] == "2008-latest")]
    if len(nl):
        cells = []
        for k in ("EW_small", "NSQGH-H", "NSQGH"):
            a_ = R0[(R0["key"] == k) & (R0["period"] == "2008-latest") & R0["group"].isin(["benchmark", "all5", "minus1"])]
            b_ = nl[nl["key"] == k + "|no_limits"]
            if len(a_) and len(b_):
                cells.append(f"{key_zh(k)} {pc(a_.iloc[0]['cagr_net'])}(不考虑涨跌停时 {pc(b_.iloc[0]['cagr_net'])})")
        L.append("**涨跌停规则的影响**(2008 年至今年化):" + ";".join(cells) + "。")
        L.append("")
    L.append("## 5. 每次大跌之后买到了什么")
    L.append("")
    L.append("回撤首次跌破门槛的月份(之前回撤曾回到 -10% 以内才算新一轮)。买入 = 当月信号的名单(最多 30 只),"
             "下一交易日起买入持有(涨停买不进的顺延),退市股按最后价格。")
    for thr in (0.20, 0.30):
        for idx in ("csi", "ew"):
            x = EP[(EP["index"] == idx) & (EP["threshold"] == thr)]
            if not len(x):
                continue
            L.append("")
            L.append(f"**{'沪深300' if idx == 'csi' else '全A等权'} 回撤 ≥{int(thr * 100)}%**")
            L.append("")
            rows = []
            for e in x["signal_month"].unique():
                y = x[x["signal_month"] == e]
                y0 = y.iloc[0]
                cells = [e, pc(y0["dd_at_signal"], 0), pc(y0["trough_dd_next_12m"], 0)]
                for k in ("NSQGH", "NSQGH-H", "S"):
                    z = y[y["strategy"] == k]
                    z = z.iloc[0] if len(z) else None
                    cells += [str(int(z["n_bought"])) if z is not None else "",
                              f"{pc(z['ret_12m'], 0)} / {pc(z['ret_24m'], 0)}" if z is not None and z["n_bought"] else ""]
                cells += [f"{pc(y0['csi300_12m'], 0)} / {pc(y0['csi300_24m'], 0)}",
                          f"{pc(y0['smallew_12m'], 0)} / {pc(y0['smallew_24m'], 0)}"]
                rows.append(cells)
            L.append(md_table(["信号月", "当时回撤", "之后 12 个月最深", "五条:只数", "五条:12m / 24m", "无风口四条:只数",
                               "四条:12m / 24m", "小盘前30:只数", "小盘前30:12m / 24m", "沪深300 12m / 24m",
                               "小盘等权 12m / 24m"], rows))
    L.append("")
    L.append("完整名单和 6 个月收益见 `episodes.csv`。")
    L.append("")
    L.append("## 6. 「过去高增长」能预测「未来 3 年高增长」吗")
    L.append("")
    rows = []
    for _, r in PERS.iterrows():
        rows.append([r["group"], "过去3年CAGR≥30%" if r["signal"] == "G3y" else "TTM 同比≥30%", f"{int(r['n_signal']):,}",
                     pc(r["p_fwd30_given_signal"], 0), pc(r["p_fwd30_unconditional"], 0),
                     pc(r["median_fwd_cagr_given_signal"], 0), pc(r["p_fwd_loss_given_signal"], 0)])
    L.append(md_table(["股票池", "信号", "股票-月数", "未来3年CAGR≥30% 的比例", "全体基础比例", "未来3年CAGR 中位数",
                       "未来第3年亏损比例"], rows))
    L.append("")
    L.append("## 7. 稳健性")
    L.append("")
    rows = []
    for k in ("NSQGH", "NSQGH-H", "NSQGH-N", "NSQGH-G", "S", "NSQG[G=Gttm]"):
        base = row(k, "2008-latest")
        if base is None:
            continue
        c2 = RES[(RES["key"] == k) & (RES["group"] == "cost2x") & (RES["period"] == "2008-latest")]
        fb = RES[(RES["key"] == k) & (RES["group"] == "fill_bench") & (RES["period"] == "2008-latest")]
        xt = RES[(RES["key"] == k + "|ex_top5") & (RES["period"] == "2008-latest")]
        rows.append([key_zh(k), pc(base["cagr_net"]), pc(c2.iloc[0]["cagr_net"]) if len(c2) else "",
                     pc(fb.iloc[0]["cagr_net"]) if len(fb) else "", pc(xt.iloc[0]["cagr_net"]) if len(xt) else "",
                     xt.iloc[0]["top5"] if len(xt) else ""])
    L.append(md_table(["策略(2008 至今)", "基准情形", "2 倍成本", "空仓持沪深300", "去掉贡献最大 5 只", "这 5 只"], rows))
    L.append("")
    L.append("**分年收益**")
    L.append("")
    yrs = sorted(YR["year"].unique())
    keys = ["NSQGH", "NSQGH-H", "NSQG[G=Gttm]", "S", "EW_small"]
    rows = []
    for y in yrs:
        z = YR[YR["year"] == y]
        cells = [str(y)]
        for k in keys:
            q = z[z["key"] == k]
            cells.append(pc(q.iloc[0]["ret"], 0) if len(q) else "")
        cells.append(pc(z.iloc[0]["csi300"], 0))
        rows.append(cells)
    L.append(md_table(["年份"] + [key_zh(k) for k in keys] + ["沪深300"], rows))
    L.append("")
    L.append("## 8. 因子控制:是不是只是「小盘 + 便宜」")
    L.append("")
    L.append("本地因子(等权,30/70 分组,本文股票池自建):市场 = 全 A 等权;SMB = 小市值 - 大市值;HML = 高 E/P - 低 E/P;"
             "MOM = 12-1 月动量高 - 低。没有扣无风险利率。月度回归,Newey-West 3 阶。")
    L.append("")
    rows = []
    for k in ("S", "Q", "G", "N", "H", "NSQGH", "NSQGH-H", "NSQGH-N", "NSQGH-G", "EW_small"):
        r = row(k, "2008-latest")
        if r is None or not np.isfinite(r.get("alpha_yr", np.nan)):
            continue
        rows.append([key_zh(k), pc(r["alpha_yr"], 1, True), f2(r["alpha_t"], 1), f2(r["b_mkt"]), f2(r["b_smb"]),
                     f2(r["t_smb"], 1), f2(r["b_hml"]), f2(r["t_hml"], 1), f2(r["b_mom"]), f2(r["r2"])])
    L.append(md_table(["策略(2008 至今)", "alpha/年", "t", "市场", "SMB", "t", "HML(E/P)", "t", "MOM", "R²"], rows))
    L.append("")
    L.append("## 9. 多重检验")
    L.append("")
    nv = meta["n_variants_2008"]
    top = R0[(R0["period"] == "2008-latest") & R0["group"].isin(["alone", "all5", "minus1", "variant", "timing"])]
    top = top[top["oracle"] != True].sort_values("alpha_t", ascending=False).head(8)  # noqa: E712
    L.append(f"2008 年至今这一期一共试了 {nv} 个策略变体(单条件、五条、去一条、定义变体、择时,不含 2 倍成本、持沪深 300 和去掉前 5 名的重复)。"
             f"Bonferroni 校正后单个 alpha 需要 |t| > {meta['bonferroni_t']:.1f} 才算显著。"
             "「DSR」= 去偏夏普比率(Bailey & López de Prado):以相对小盘等权的月度超额收益计算,"
             f"考虑了 {meta['n_sr']} 个变体夏普比率的离散度;DSR > 95% 才说明不是挑出来的运气。")
    L.append("")
    rows = [[key_zh(r["key"]) if r["group"] != "timing" else f"{key_zh(r['base'])} / {r['timing']} / 持有{int(r['hold'])}",
             pc(r["cagr_net"]), pc(r["exc_smallew"], sign=True), pc(r["alpha_yr"], 1, True), f2(r["alpha_t"], 1),
             pc(r["dsr"], 0)] for _, r in top.iterrows()]
    L.append("t 值最高的 8 个(不含先知版):")
    L.append("")
    L.append(md_table(["策略", "年化", "超额 vs 小盘等权", "alpha", "t", "DSR"], rows))
    L.append("")
    L.append("## 10. 今天的名单和市场状态")
    L.append("")
    L.append(f"截至 {ls['date']}:沪深 300 距过去 2 年高点 {pc(ls['dd_csi300'], 1)},全 A 等权指数距过去 2 年高点 "
             f"{pc(ls['dd_ew_all'], 1)}。两者都没有到 -20% 的「大跌」门槛。" if ls["dd_csi300"] > -0.2 and ls["dd_ew_all"] > -0.2
             else f"截至 {ls['date']}:沪深 300 回撤 {pc(ls['dd_csi300'], 1)},全 A 等权回撤 {pc(ls['dd_ew_all'], 1)}。")
    L.append("")
    n_all = len(LIVE)
    n5d = int(LIVE["all5_data"].sum())
    n5t = int(LIVE["all5_theme"].sum())
    fu = ls["funnel"]
    L.append(f"今天的漏斗:次新 {fu['N36']} 只 → 加小盘 {fu['N36+S30']} → 加 PE 0-30 {fu['N36+S30+Qpe']} → 加过去 3 年 CAGR≥30% "
             f"{fu['N36+S30+Qpe+G3y']}(或 TTM 同比≥30%:{fu['N36+S30+Qpe+Gttm']})。不要求次新时,小盘 + PE 0-30 + TTM 同比≥30% 有 "
             f"{fu['S30+Qpe+Gttm']} 只。")
    L.append("")
    L.append(f"满足「次新(3-36 个月)+ 小盘(底部 30%)+ 市盈率 0-30 + 高成长(过去 3 年或 TTM ≥30%)」的有 {n_all} 只;"
             f"其中过去 3 年 CAGR ≥30% 且属于数据版风口行业的 {n5d} 只,属于 AI / 机器人题材(按公司简介关键词)的 {n5t} 只。"
             "完整名单 `live_list.csv`。这是筛选结果,不是买入建议,请先看第 2-4 节的回测结论和第 11 节的数据问题。")
    L.append("")
    show = LIVE.head(30)
    rows = [[r["symbol"], r["name"][:28], r["industry"], (r["themes"] or "")[:30], f"{r['age_m']:.0f}",
             f"{r['mcap_cny'] / 1e8:.0f}", f2(r["pe"], 1), pc(r["g_tr"], 0), pc(r["g_ttm"], 0),
             "是" if r["Hdata"] else "", "是" if r["Htoday"] else ""] for _, r in show.iterrows()]
    L.append(md_table(["代码", "名称", "EODHD 行业", "题材标签", "上市月数", "市值(亿元)", "PE", "3年CAGR", "TTM同比",
                       "数据版风口", "AI/机器人"], rows))
    L.append("")
    L.append("## 11. 数据局限")
    L.append("")
    ST_GAP = ("- **ST 历史**:深市用深交所简称变更历史(精确);沪市没有官方简称历史接口,ST 区间由公告重建,边界可能差几天,"
              "2020 年中以后只靠实施 / 撤销公告(细节和核对见 `data/ashare_meta/README_zh.md`)。创业板 2020-08 以前没有 ST 制度。"
              if exch else
              f"- **ST 历史**:EODHD 只有现在的名称(现在名称带 ST 的只有 {cov['st_name_now']} 只,远少于实际),历史 ST / *ST 状态未知;\n"
              "  只能按价格推断 5% 涨跌停制度。需要 Tushare `namechange` / `stock_st`、东方财富或 Wind 的 ST 历史。")
    LIST_GAP = ("- **上市日期**:用交易所的 A 股上市日期;匹配不到的少数股票仍用 EODHD 第一个交易日。" if exch else
                f"- **上市日期**:用 EODHD 第一个交易日代替。EODHD 有 IPODate 且 2005 年后上市的 {cov['ipo_date_n']} 家里,"
                f"第一个交易日与 IPODate 相差 7 天以内的占\n  {pc(cov['ipo_date_within_7d'], 0)},31 天以内 "
                f"{pc(cov['ipo_date_within_31d'], 0)}。准确的上市日可用 Tushare `stock_basic.list_date` / 交易所数据。")
    xs_ = meta["live_state"].get("xstats", {})
    DELIST_NOTE = (f"交易所终止上市列表有 {xs_.get('exch_delisted', 0)} 只 A 股,股票池里只有 {xs_.get('exch_delisted_in_universe', 0)} 只:"
                   "2019 年前退市的 EODHD 有价格但没有财报,进不了股票池。" if exch else "实际 A 股退市数量远多于这里,")
    dl = cov["delisted_by_year"]
    dls = ",".join(f"{y}: {n}" for y, n in sorted(dl.items()))
    lm = cov["listed_mid_year"]
    L.append(f"""- **没有一致预期**:你的「高成长」是对未来 3 年的预期,A 股历史一致预期(朝阳永续、Wind、Choice、Tushare Pro 的 report_rc)这里没有。
  可交易的只能用过去的增长代理,先知版只是上限。
{ST_GAP}
- **概念板块**:没有点时的概念板块成分(东方财富 / 同花顺概念板块、Wind 概念指数)。EODHD 行业是当前分类、而且很粗(如「Specialty Industrial
  Machinery」434 家),题材靠公司现在的英文简介关键词,有后见之明。
{LIST_GAP}
- **退市股**:回测股票池里的退市股集中在 2019 年以后(价格序列提前结束的股票按年:{dls})。{DELIST_NOTE}
  2019 年前的结果会偏好(尤其小盘)。各年中有价格的股票数:{', '.join(f'{y}: {n}' for y, n in lm.items() if y % 3 == 2)}。
- **财报公布日**:EODHD 的 A 股 filing_date 基本等于期末日,这里一律按期末 + 30 天(季报 / 中报)和 + 120 天(年报)才算公开,
  可能比实际晚(年报最晚 4 月 30 日、一季报 4 月 30 日、中报 8 月 31 日、三季报 10 月 31 日),也就是说偏保守。
- **涨跌停是推断的**:没有交易所的涨跌停价,按复权收益和收盘 = 最高 / 最低判断;{"ST 区间来自交易所数据(沪市为重建)" if exch else "推断的 ST 也可能错"}。新股上市前 5 天不判断。
  跌停打开 / 封单量、盘中能否成交都没有模拟。
- **市值**:EODHD 股本有错,按 `market_models.py` 的规则修补;单一数据源,没有与交易所或 Wind 核对。
- **基准**:2012-05-28 前沪深 300 用价格指数(不含分红),2009 年前用上证综指代替。
- **成本**:单边 0.3% + 印花税是近似;2008-09-19 前买方也要交印花税,这里没算;小盘股冲击成本没有建模。""")
    (OUT / "summary_zh.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()

"""Pre-registered test: what happens to the Buffett screen when its restrictive filters are removed?

Question (user): the post-mortem (data/picks_postmortem/report_zh.md) found that our scores rate the
best large compounders highly (AAPL, MSFT, GOOGL, MA, V, UNH, HD, COST: median quality 7.7-9.0,
value 0.54-0.84) but the shortlist never picked them, because of the daily dollar-volume cap
(<= $10m), the volatility cut (<= 40%) and equal weighting (a small-cap tilt). A post-hoc test
(500 largest, quality >= 7, value >= 0.5, cap-weighted) gave +1.3%/yr vs SPY (t 1.7) at 1 year.
What happens if the restrictive conditions are removed? This script tests it with a design fixed
in this docstring BEFORE any result was looked at. Every cell is reported (results_all.csv);
nothing was added after seeing results except where labelled "post hoc".

Inputs (all local, no API calls)
  --panel    point-in-time panel of scripts/buffett_screen_backtest.py (one row per US common stock
             and 30 April: quality 0-9, value, criteria, market cap, 60-day median dollar volume,
             1-year volatility, branch, sector, EODHD delisting date)
  --eod-dir  EODHD daily prices (Storage eodhd/eod/exchange=US/*.parquet: symbol, date,
             adjusted_close, volume)
  --spy      SPY daily prices (JSON list of {date, adjusted_close}); SPY total return is the
             benchmark and the calendar

Data cleaning (applied to every variant and to the universe benchmarks; counts in cleaning.csv)
  R1a  scorer flags: status excluded_fund, excluded_trust_mlp, excluded_shell (closed-end funds,
       trusts / MLPs, SPACs / shells). General.Type is in the panel as `type`; the backtest kept
       only "Common Stock", so Type cannot catch closed-end funds that EODHD labels common stock.
  R1b  name / industry: names with fund / ETF / ETN / municipal / closed-end / SPDR / iShares /
       ProShares anywhere; royalty / unit / grantor / liquidating / capital / bond / securities /
       income trust outside REIT industries and banks; industry "Asset Management" (or empty) with
       trust / income / fund / portfolio / opportunit(y|ies) in the name (closed-end funds such as
       LEO, ECF, NXDT were scored as companies). REITs are operating companies and stay in.
  R2a  EODHD delisting date more than 10 days before the 30 April rebalance while the symbol is
       still priced: the ticker was reused (prices of another security); the row is dropped.
  Inside every holding window (entry to exit), a price series ends at its last valid close when:
  R2b  prices continue more than 10 days after a known EODHD delisting date inside the window
       (ticker reused after an acquisition): end at the delisting date;
  R3   a gap of more than 30 calendar days between two closes (halt / reuse): end before the gap;
  R4   a one-day jump of at least +80% (or a one-day fall of at least -80%) that reverses within
       5 trading days to within 20% of the pre-move close (a glitch): end before the move;
  R5   a one-day move of at least +400% or -80% (|log return| >= ln 5) that does not reverse
       (level break, e.g. Knoll after its 2021 acquisition: $25 -> $0.67): end before the move.
       This also treats a genuine one-day collapse as ending at the pre-collapse price
       (optimistic); the hits are listed in cleaning_events.csv.
  The first event in the window wins. After the end, the value follows SPY (as for delistings).
  R6   market cap inconsistent with the price history and the trading volume (vendor raw-close /
       share-count errors after reverse splits or spin-offs, e.g. Tidewater 2013 at $84bn,
       Montage Resources 2015-18 at ~$100bn, Gulfport 2021 at $111bn): per symbol, s = market cap
       / adjusted close at 30 April (proportional to the share count) and turnover = 60-day median
       dollar volume / market cap; a row is dropped when s is more than 3x the symbol's median s
       and turnover is below a third of its median turnover (or both the other way round).
       Symbols with fewer than 3 panel years are not tested.
  Amendment, recorded honestly: R6 and the R4 threshold were changed after the first run's
  cleaning output (cleaning_events.csv showed $100bn market caps for small firms, and the first
  R4 version, |log move| >= ln 1.8 both ways, flagged real crashes with rebounds such as AIG 2008
  instead of the +80% jumps the design asked for), and before any variant result was read.
  Only the cleaning counts and the universe benchmarks (U3 cap-weighted vs SPY) had been seen.

Universes (each 30 April, one symbol per CIK: the most traded; US address; sane market cap as in the
backtest: raw close >= $1, market cap 1%-100x total assets and < $4.5tn; after cleaning)
  U1  all US common stocks with market cap >= $100m in 2025 dollars (deflated 2.5%/yr), scored
      or not (as the backtest's floor universe; only scored firms can be selected, so S0 in U1
      is the backtest's shortlist)
  U2  the 1000 largest by point-in-time market cap
  U3  the 500 largest
Branches: main case general + cyclical ("gc"); also all branches incl. banks and insurers ("all").
  (In "gc" S0 also drops insurers, which the backtest's shortlist kept; in "all" S0 keeps banks.)

Selection rules (among scored firms of the branch set in the universe)
  S0  current shortlist: quality >= 7, 1-year volatility <= 40%, median daily dollar volume
      $0.1m-$10m (2025 dollars), one share class (no other symbol with the same CIK priced)
  S1  S0 without the volume cap (volume >= $0.1m kept)
  S2  S0 without the volume cap and without the volatility cut
  S3  quality >= q and value >= v only, q in {6, 7, 8}, v in {0.3, 0.5, 0.7} (3x3 heatmap)
  S4  top N by total score (quality + value), N in {20, 50, 100}
  S5  quality >= 7 only (no value condition)
  A year with no name selected holds SPY.
Weighting: ew (equal), cw (market cap at 30 April), cw5 (cap weight, 5% max per name, excess
  redistributed pro rata over the uncapped names, iterated; equal weight if fewer than 20 names),
  sqrt (proportional to the square root of market cap).

Portfolio returns (proper, compounded daily)
  Rebalance each 30 April; entry at the first close after it (SPY's calendar; a stock's entry
  price is its own first close after 30 April). Buy and hold between rebalances: the daily
  portfolio value is sum_i w_i x V_i(t) with V_i the stock's dividend-adjusted value relative to
  entry; a stock that stops trading (or whose series ends under R2b-R5) keeps its last valid value
  and then follows SPY until the next rebalance. Daily returns are chained across years.
  Hold 1: rebalance every year. Hold 3: three overlapping sleeves formed in 1999, 2000, 2001 and
  every three years after, each held 3 years buy-and-hold; the strategy's daily return is the
  mean of the active sleeves' daily returns.
Costs: gross, and net of 0.2% per unit of traded weight (one-way, buys and sells each cost 0.2%):
  cost at a rebalance = 0.2% x sum |new weight - drifted old weight| (proceeds parked in SPY
  count as a holding that is sold); the first purchase costs 0.2%. Turnover reported = one-way
  (sum |dw| / 2) per rebalance, mean over rebalances after the first (hold 3: per sleeve
  rebalance divided by 3, i.e. per year of the combined portfolio).
Benchmarks: SPY total return; the equal-weighted and cap-weighted return of the same universe
  (all its names, any branch, scored or not; annual rebalance, same return rules; always gross,
  also when compared with a net variant).

Periods (by rebalance year; the daily series is cut at the entry dates)
  MAIN  2012-04 to the latest price (2026 is a partial year)
  1999-2011, labelled survivor-biased: the EODHD dump holds firms delisted from about 2009 on only,
        which flatters cheap, low-quality and small stocks
  2012-2018 and 2019-latest (halves of MAIN)

Statistics per variant x period x cost
  CAGR, SPY CAGR, excess CAGR (difference), excess CAGR vs the universe EW and CW benchmarks;
  tracking error and information ratio from monthly active returns vs SPY (x sqrt 12, x 12);
  t-stat of the annual (April-to-April) excess returns over SPY (partial years under 300 days
  are left out of the annual statistics); hit rate (share of years beating SPY); max drawdown
  (daily); beta (monthly, vs SPY); names per year (mean, min); turnover; average sector weights
  minus the cap-weighted sector weights of the 500 largest (SPY proxy; sectors are EODHD's
  current labels).
Multiple testing: 3 universes x 2 branch sets x 16 rules x 4 weightings x 2 holds = 768 variants
  (benchmarks not counted). For MAIN, gross and net: two-sided p of the annual-excess t
  (Student t, df = years - 1), Bonferroni over 768, Benjamini-Hochberg q over 768, and the
  Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014) of the monthly active return vs SPY with
  N = 768 trials and the cross-variant variance of the active Sharpe ratios.

Diagnostics (hold 1, branch gc)
  Natural variants fixed in advance: S3 q7 v0.5 in U3 and U2, cw and cw5. Plus the three best
  other variants by MAIN net information ratio (hold 1, gc), labelled "best by result (post hoc)".
  For each: holdings by year (top 10 names with weights), per-stock contributions to the excess
  over SPY (sum over years of w x (stock return - SPY return), MAIN, gross; the sum of the yearly
  arithmetic excesses), the share from the top 5 contributors, and a leave-one-out rerun without
  the single largest contributor (that symbol removed from the pool in every year). The rerun
  without the top 5 is an extra diagnostic.

Usage
  python scripts/screen_variants_backtest.py --panel S/screen_bt/panel.parquet --eod-dir S/eodus \
      --spy S/letter/eod/SPY.json
Writes data/screen_variants/: results_all.csv, heatmaps.csv, holdings_by_year.csv,
contributors.csv, leave_one_out.csv, annual_excess.csv, sector_weights.csv, cleaning.csv,
cleaning_events.csv, cleaning_r6_rows.csv, summary_zh.md (the hand-written reading is NOTES_ZH below; tables generated).
"""
import argparse
import datetime as dt
import glob
import math
import re
import statistics
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import buffett_screen_backtest as bt  # noqa: E402
from picks_postmortem import SECTOR_MAP  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = ROOT / "data" / "screen_variants"
FIRST_YEAR = 1999
COST = 0.002
UNIVERSES = {"U1": None, "U2": 1000, "U3": 500}
BRANCHES = {"gc": ("general", "cyclical"), "all": ("general", "cyclical", "bank", "insurance")}
S3_GRID = [(q, v) for q in (6, 7, 8) for v in (0.3, 0.5, 0.7)]
RULES = (["S0", "S1", "S2"] + [f"S3_q{q}_v{v}" for q, v in S3_GRID]
         + ["S4_top20", "S4_top50", "S4_top100", "S5"])
WEIGHTS = ("ew", "cw", "cw5", "sqrt")
HOLDS = (1, 3)
PERIODS = (("MAIN 2012-latest", 2012, None), ("1999-2011 survivor-biased", 1999, 2012),
           ("2012-2018", 2012, 2019), ("2019-latest", 2019, None))
N_VARIANTS = len(UNIVERSES) * len(BRANCHES) * len(RULES) * len(WEIGHTS) * len(HOLDS)
NATURAL = [("U3", "gc", "S3_q7_v0.5", "cw", 1), ("U3", "gc", "S3_q7_v0.5", "cw5", 1),
           ("U2", "gc", "S3_q7_v0.5", "cw", 1), ("U2", "gc", "S3_q7_v0.5", "cw5", 1)]
LN18, LN12, LN5 = math.log(1.8), math.log(1.2), math.log(5)
SPYKEY = "__SPY__"

FUND_RE = re.compile(r"\bfunds?\b|\betfs?\b|\betns?\b|\bmunicipals?\b|\bclosed[- ]end\b|\bclosed fund\b|"
                     r"\bspdr\b|\bishares\b|\bproshares\b", re.I)
TRUST_RE = re.compile(r"\b(?:royalty|unit|grantor|liquidating|capital|bond|securities|income) trust\b", re.I)
AM_RE = re.compile(r"trust|income|fund|portfolio|opportunit", re.I)

PR = {}          # symbol -> (dates int days, adjusted_close, volume)
SD = SV = None   # SPY calendar (int days) and adjusted close


# ---------------------------------------------------------------- helpers
def day(s):
    return (dt.date.fromisoformat(str(s)[:10]) - dt.date(1970, 1, 1)).days


def dstr(d):
    return str(np.datetime64(int(d), "D"))


def last_le(a, t):
    return int(np.searchsorted(a, t, side="right")) - 1


def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c
        c = c if abs(c) > 1e-30 else 1e-30
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c
        c = c if abs(c) > 1e-30 else 1e-30
        de = d * c
        h *= de
        if abs(de - 1) < 1e-12:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * betacf(a, b, x) / a
    return 1 - math.exp(lb) * betacf(b, a, 1 - x) / b


def t_pvalue(t, df):
    """Two-sided p of a Student t statistic."""
    if not np.isfinite(t) or df < 1:
        return np.nan
    return betainc(df / 2, 0.5, df / (df + t * t))


def bh_q(p):
    p = np.asarray(p, float)
    q = np.full(len(p), np.nan)
    ok = np.isfinite(p)
    pv = p[ok]
    n = len(pv)
    o = np.argsort(pv)
    r = pv[o] * n / np.arange(1, n + 1)
    r = np.minimum.accumulate(r[::-1])[::-1]
    out = np.empty(n)
    out[o] = np.minimum(r, 1)
    q[ok] = out
    return q


# ---------------------------------------------------------------- data
def load_prices(eod_dir, symbols):
    t = ds.dataset(sorted(glob.glob(str(Path(eod_dir) / "*.parquet")))).to_table(
        columns=["symbol", "date", "adjusted_close", "volume"], filter=ds.field("symbol").isin(list(symbols)))
    df = t.to_pandas(strings_to_categorical=True)
    df["d"] = df["date"].values.astype("datetime64[D]").astype(np.int64)
    df = df.sort_values(["symbol", "d"]).drop_duplicates(["symbol", "d"], keep="last")
    df = df[df["adjusted_close"] > 0]
    codes, cats = df["symbol"].cat.codes.values, df["symbol"].cat.categories
    cut = np.flatnonzero(np.diff(codes)) + 1
    d, a, v = df["d"].values, df["adjusted_close"].values.astype(float), df["volume"].values.astype(float)
    out = {}
    for lo, hi in zip(np.r_[0, cut], np.r_[cut, len(df)]):
        out[cats[codes[lo]]] = (d[lo:hi], a[lo:hi], v[lo:hi])
    return out


def r1b(r):
    name = r["name"] or ""
    ind = r["industry"] or ""
    if FUND_RE.search(name):
        return True
    if TRUST_RE.search(name) and not ind.startswith("REIT") and r["branch"] != "bank":
        return True
    return ind in ("Asset Management", "") and bool(AM_RE.search(name))


def build_base(p):
    """Cleaned universe rows (U1 or U2 or U3 membership flags), with cleaning counts."""
    p = p[(p["year"] >= FIRST_YEAR)].copy()
    p["sector"] = p["sector"].replace(SECTOR_MAP).replace("", np.nan).fillna("Unknown")
    p["T"] = [day(f"{y}-04-30") for y in p["year"]]
    b = p[p["us_address"] & (p["market_cap"] > 0) & bt.sane(p) & p["symbol"].isin(PR.keys())].copy()
    cl = []
    m1a = b["status"].isin(["excluded_fund", "excluded_trust_mlp", "excluded_shell"])
    m1b = ~m1a & b.apply(r1b, axis=1)
    b["delist_day"] = [day(x) if isinstance(x, str) and x else np.nan for x in b["delisted_date"]]
    m2a = ~m1a & ~m1b & (b["delist_day"] < b["T"] - 10)
    for lab, m in (("R1a scorer flag fund/trust/MLP/shell", m1a), ("R1b name/industry fund or trust", m1b),
                   ("R2a delisted before rebalance but priced (ticker reuse)", m2a)):
        x = b[m]
        big = x["market_cap"] >= x["year"].map(bt.floor)
        cl.append({"rule": lab, "stock_years": int(m.sum()), "names": x["symbol"].nunique(),
                   "stock_years_ge_floor": int(big.sum()), "names_ge_floor": x[big]["symbol"].nunique(),
                   "examples": " ".join(x[big].sort_values("market_cap", ascending=False)
                                        .drop_duplicates("symbol")["symbol"].str.replace(".US", "", regex=False)
                                        .head(12))})
    b = b[~(m1a | m1b | m2a)].copy()
    # entry price must exist (first close after 30 April within 10 days)
    adv, ok = [], []
    for s, T in zip(b["symbol"], b["T"]):
        d, a, v = PR[s]
        i = last_le(d, T)
        ok.append(i >= 0 and i + 1 < len(d) and T - d[i] <= 10 and d[i + 1] - T <= 10)
        lo = max(i - 59, 0)
        adv.append(float(np.median(a[lo:i + 1] * v[lo:i + 1])) if i >= 0 else 0.0)
    b["adv_calc"] = adv
    b = b[np.array(ok)].copy()
    # R6: market cap inconsistent with price history and volume
    px = []
    for s, T in zip(b["symbol"], b["T"]):
        d, a, _ = PR[s]
        px.append(a[last_le(d, T)])
    b["_s"] = b["market_cap"] / np.array(px)
    b["_turn"] = b["adv_calc"] / b["market_cap"]
    grp = b.groupby("symbol")
    ms, mt, ny = grp["_s"].transform("median"), grp["_turn"].transform("median"), grp["_s"].transform("size")
    m6 = (ny >= 3) & (((b["_s"] > 3 * ms) & (b["_turn"] < mt / 3)) | ((b["_s"] < ms / 3) & (b["_turn"] > 3 * mt)))
    x = b[m6]
    big = x["market_cap"] >= x["year"].map(bt.floor)
    x2 = x.copy()
    x2["rk"] = b.groupby("year")["market_cap"].rank(ascending=False)[m6]
    cl.append({"rule": "R6 market cap inconsistent with price history and volume", "stock_years": int(m6.sum()),
               "names": x["symbol"].nunique(), "stock_years_ge_floor": int(big.sum()),
               "names_ge_floor": x[big]["symbol"].nunique(),
               "examples": " ".join(x.sort_values("market_cap", ascending=False).drop_duplicates("symbol")
                                    ["symbol"].str.replace(".US", "", regex=False).head(12)),
               "note": f"{int((x2['rk'] <= 500).sum())} of them ranked in the top 500 by (wrong) market cap"})
    x.assign(rank_by_wrong_mcap=x2["rk"])[["year", "symbol", "name", "status", "market_cap", "_s", "_turn",
                                            "rank_by_wrong_mcap"]].to_csv(OUT / "cleaning_r6_rows.csv", index=False)
    b = b[~m6]
    b["n_classes"] = b.groupby(["year", "cik"])["symbol"].transform("size").where(b["cik"].notna(), 1)
    has = b["cik"].notna()
    b = pd.concat([b[has].sort_values("adv_calc", ascending=False).drop_duplicates(["year", "cik"]), b[~has]])
    b["mrank"] = b.groupby("year")["market_cap"].rank(ascending=False, method="first")
    b["U1"] = b["market_cap"] >= b["year"].map(bt.floor)
    b["U2"] = b["mrank"] <= 1000
    b["U3"] = b["mrank"] <= 500
    b = b[b["U1"] | b["U2"]].sort_values(["year", "market_cap"], ascending=[True, False]).reset_index(drop=True)
    return b, cl


def entry_index(Y):
    return int(np.searchsorted(SD, day(f"{Y}-04-30"), side="right"))


def stock_path(sym, T, cal, delist_day):
    """Value relative to entry on the calendar cal (SPY dates), cleaning rule hit, last valid day."""
    d, a, _ = PR[sym]
    e = last_le(d, T) + 1
    k = last_le(d, cal[-1])
    end, rule = k, None
    if k > e:
        dd = np.diff(d[e:k + 1])
        lr = np.diff(np.log(a[e:k + 1]))
        cands = []
        g = np.flatnonzero(dd > 30)
        if g.size:
            cands.append((e + int(g[0]), "R3_gap"))
        for j in np.flatnonzero((lr >= LN18) | (lr <= -LN5)):
            jj = e + 1 + int(j)
            post = a[jj + 1:min(jj + 6, len(a))]
            if post.size and np.any(np.abs(np.log(post / a[jj - 1])) < LN12):
                cands.append((jj - 1, "R4_spike_reversal"))
                break
            if abs(lr[j]) >= LN5:
                cands.append((jj - 1, "R5_level_break"))
                break
        if np.isfinite(delist_day) and d[e] <= delist_day and d[k] > delist_day + 10:
            cands.append((max(last_le(d, delist_day), e), "R2b_after_delisting"))
        if cands:
            end, rule = min(cands)
    pos = np.clip(np.searchsorted(d, cal, side="right") - 1, e, end)
    v = a[pos] / a[e]
    after = cal > d[end]
    if after.any():
        i0 = last_le(SD, d[end])
        s0 = SV[i0]
        ci = np.searchsorted(SD, cal[after])
        v[after] = a[end] / a[e] * SV[ci] / s0
    return v, rule, int(d[end]), (int(d[jj]) if rule in ("R4_spike_reversal", "R5_level_break") else None,
                                  float(a[end]), float(a[min(end + 1, len(a) - 1)]))


def build_paths(b):
    """Per rebalance year: calendar, path matrix over 3 years (rows = universe rows of that year)."""
    years = sorted(b["year"].unique())
    nE = len(SD)
    P, events = {}, []
    for Y in years:
        e0 = entry_index(Y)
        if e0 >= nE:
            continue
        e1 = min(entry_index(Y + 1), nE - 1)
        e3 = min(entry_index(Y + 3), nE - 1)
        cal = SD[e0:e3 + 1]
        g = b[b["year"] == Y]
        M = np.empty((len(g), len(cal)), dtype=np.float64)
        alive1, alive3, rules1 = [], [], []
        for n, (s, T, dl) in enumerate(zip(g["symbol"], g["T"], g["delist_day"])):
            v, rule, last, ev = stock_path(s, T, cal, dl)
            M[n] = v
            alive1.append(last >= SD[e1] - 10 and (rule is None or last >= SD[e1]))
            alive3.append(last >= SD[e3] - 10 and rule is None)
            r1 = rule if (rule and last < SD[e1]) else None
            rules1.append(r1)
            if rule:
                events.append({"year": Y, "symbol": s, "name": g["name"].iloc[n], "rule": rule,
                               "in_first_year": bool(last < SD[e1]), "last_valid": dstr(last),
                               "event_day": dstr(ev[0]) if ev[0] else "", "last_valid_adj": ev[1],
                               "next_adj": ev[2], "market_cap": g["market_cap"].iloc[n],
                               "U1": bool(g["U1"].iloc[n]), "U2": bool(g["U2"].iloc[n]), "U3": bool(g["U3"].iloc[n])})
        P[Y] = {"e0": e0, "e1": e1, "e3": e3, "cal": cal, "M": M, "alive1": np.array(alive1),
                "alive3": np.array(alive3), "idx": g.index.values, "rule1": rules1}
    return P, pd.DataFrame(events)


# ---------------------------------------------------------------- selection and weights
def select(g, uni, branch, rule, exclude=()):
    """g: universe rows of one year (already restricted to universe uni). Returns the selected rows."""
    x = g[(g["status"] == "ok") & g["branch"].isin(BRANCHES[branch])]
    if exclude:
        x = x[~x["symbol"].isin(exclude)]
    dfl = (1 + bt.DEFLATE) ** (2025 - x["year"])
    q, v = x["quality_score"], x["value_score"]
    if rule in ("S0", "S1", "S2"):
        m = (q >= 7) & (x["n_classes"] == 1) & (x["adv_usd"] >= 1e5 / dfl)
        if rule in ("S0", "S1"):
            m &= x["vol_1y"] <= 0.40
        if rule == "S0":
            m &= x["adv_usd"] <= 10e6 / dfl
        return x[m]
    if rule.startswith("S3"):
        qq, vv = re.match(r"S3_q(\d)_v([\d.]+)", rule).groups()
        return x[(q >= float(qq)) & (v >= float(vv))]
    if rule.startswith("S4"):
        n = int(rule[len("S4_top"):])
        return x.assign(_ts=q + v).sort_values(["_ts", "market_cap"], ascending=False).head(n)
    if rule == "S5":
        return x[q >= 7]
    raise ValueError(rule)


def weights(s, how):
    n = len(s)
    if n == 0:
        return np.array([])
    mc = s["market_cap"].values.astype(float)
    if how == "ew":
        return np.full(n, 1 / n)
    if how == "cw":
        return mc / mc.sum()
    if how == "sqrt":
        r = np.sqrt(mc)
        return r / r.sum()
    if how == "cw5":
        if n * 0.05 < 1:
            return np.full(n, 1 / n)
        w = mc / mc.sum()
        capped = np.zeros(n, bool)
        for _ in range(100):
            over = (w > 0.05 + 1e-12) & ~capped
            if not over.any():
                break
            capped |= over
            w[capped] = 0.05
            free = ~capped
            w[free] = mc[free] / mc[free].sum() * (1 - 0.05 * capped.sum())
        return w
    raise ValueError(how)


# ---------------------------------------------------------------- simulation
class Sim:
    """Daily return series of a variant on the global calendar SD[g0:], gross and net."""

    def __init__(self, b, P, g0):
        self.b, self.P, self.g0 = b, P, g0
        self.years = sorted(P)
        self.n = len(SD) - g0
        self.rows = {Y: b.loc[P[Y]["idx"]] for Y in self.years}
        self.pos = {Y: pd.Series(np.arange(len(P[Y]["idx"])), index=P[Y]["idx"]) for Y in self.years}

    def chain(self, form_years, h, wfun):
        """form_years: formation years of one sleeve; wfun(Y) -> (row index labels, weights)."""
        gross = np.full(self.n, np.nan)
        net = np.full(self.n, np.nan)
        prev = None
        info = []
        for Y in form_years:
            if Y not in self.P:
                continue
            p = self.P[Y]
            end = p["e1"] if h == 1 else p["e3"]
            if end <= p["e0"]:
                continue
            L = end - p["e0"]
            lab, w = wfun(Y)
            if len(lab):
                rr = self.pos[Y].loc[lab].values
                seg = p["M"][rr, :L + 1]
                V = w @ seg
                keys = list(self.b.loc[lab, "symbol"])
            else:
                rr = np.array([], int)
                V = SV[p["e0"]:end + 1] / SV[p["e0"]]
                keys, w = [SPYKEY], np.array([1.0])
            new = dict(zip(keys, w))
            if prev is None:
                tw = 1.0
            else:
                ks = set(new) | set(prev)
                tw = sum(abs(new.get(k, 0) - prev.get(k, 0)) for k in ks)
            r = V[1:] / V[:-1] - 1
            a, z = p["e0"] - self.g0 + 1, end - self.g0 + 1
            gross[a:z] = r
            rn = r.copy()
            rn[0] = (1 + rn[0]) * (1 - COST * tw) - 1
            net[a:z] = rn
            # drifted weights at the end of the holding period
            alive = (p["alive1"] if h == 1 else p["alive3"])[rr] if len(rr) else None
            prev = {}
            if len(rr):
                endv = w * seg[:, -1] / V[-1]
                for k, x, al in zip(keys, endv, alive):
                    kk = k if al else SPYKEY
                    prev[kk] = prev.get(kk, 0) + x
            else:
                prev = {SPYKEY: 1.0}
            info.append({"year": Y, "n": len(rr), "turnover": tw / 2, "first": len(info) == 0,
                         "lab": lab, "w": w})
        return gross, net, info

    def run(self, h, wfun):
        if h == 1:
            g, n, info = self.chain(self.years, 1, wfun)
            return g, n, info
        G, N, I = [], [], []
        for s in range(3):
            g, n, info = self.chain([Y for Y in self.years if (Y - FIRST_YEAR) % 3 == s], 3, wfun)
            G.append(g)
            N.append(n)
            I += info
        return np.nanmean(G, axis=0), np.nanmean(N, axis=0), sorted(I, key=lambda x: x["year"])


# ---------------------------------------------------------------- statistics
def monthly(r, dates):
    m = pd.Series(1 + np.nan_to_num(r), index=pd.to_datetime(dates.astype("datetime64[D]")))
    return m.groupby(m.index.to_period("M")).prod() - 1


def period_stats(r, spy, bew, bcw, info, start_y, end_y, g0, sec, spy_sec):
    a = entry_index(start_y) - g0
    z = (entry_index(end_y) - g0 + 1) if end_y else len(r)
    z = min(z, len(r))
    rr, ss = r[a + 1:z], spy[a + 1:z]
    dates = SD[g0 + a + 1:g0 + z]
    if len(rr) < 20 or np.isnan(rr).all():
        return None
    days = (SD[g0 + z - 1] - SD[g0 + a]) / 365.25
    rr = np.nan_to_num(rr)

    def cagr(x):
        return float(np.prod(1 + np.nan_to_num(x)) ** (1 / days) - 1)
    out = {"start": dstr(SD[g0 + a]), "end": dstr(SD[g0 + z - 1]), "cagr": cagr(rr), "spy_cagr": cagr(ss)}
    out["excess_cagr"] = out["cagr"] - out["spy_cagr"]
    out["univ_ew_cagr"], out["univ_cw_cagr"] = cagr(bew[a + 1:z]), cagr(bcw[a + 1:z])
    out["excess_vs_univ_ew"] = out["cagr"] - out["univ_ew_cagr"]
    out["excess_vs_univ_cw"] = out["cagr"] - out["univ_cw_cagr"]
    mp, ms = monthly(rr, dates), monthly(ss, dates)
    act = mp - ms
    out["te"] = float(act.std() * math.sqrt(12))
    out["ir"] = float(act.mean() * 12 / out["te"]) if out["te"] > 0 else np.nan
    out["beta"] = float(np.cov(mp, ms)[0, 1] / ms.var()) if ms.var() > 0 else np.nan
    v = np.cumprod(1 + rr)
    out["max_dd"] = float((v / np.maximum.accumulate(v) - 1).min())
    vs = np.cumprod(1 + ss)
    out["spy_max_dd"] = float((vs / np.maximum.accumulate(vs) - 1).min())
    # annual April-to-April excess
    ann = []
    for Y in range(start_y, (end_y or 2100)):
        ya = entry_index(Y) - g0
        yz = min(entry_index(Y + 1) - g0 + 1, len(r))
        if ya >= len(r) - 1 or yz <= ya + 1:
            break
        full = (SD[g0 + yz - 1] - SD[g0 + ya]) >= 300
        rp = float(np.prod(1 + np.nan_to_num(r[ya + 1:yz])) - 1)
        rs = float(np.prod(1 + spy[ya + 1:yz]) - 1)
        ann.append({"year": Y, "ret": rp, "spy": rs, "excess": rp - rs, "full": full})
    A = pd.DataFrame(ann)
    F = A[A["full"]] if len(A) else A
    out["years"] = len(F)
    if len(F) > 2:
        x = F["excess"]
        out["mean_annual_excess"] = float(x.mean())
        out["t_annual"] = float(x.mean() / x.std() * math.sqrt(len(x))) if x.std() > 1e-9 else np.nan
        out["hit_rate"] = float((x > 0).mean())
        out["p_t"] = t_pvalue(out["t_annual"], len(x) - 1)
    inf = [i for i in info if start_y <= i["year"] < (end_y or 2100)]
    if inf:
        out["avg_n"] = float(np.mean([i["n"] for i in inf]))
        out["min_n"] = int(min(i["n"] for i in inf))
        tv = [i["turnover"] for i in inf if not i["first"]]
        out["turnover"] = float(np.mean(tv)) if tv else np.nan
        sw = pd.DataFrame([sec[i["year"]] for i in inf if i["year"] in sec]).fillna(0).mean()
        sp = pd.DataFrame([spy_sec[i["year"]] for i in inf if i["year"] in spy_sec]).fillna(0).mean()
        dif = sw.reindex(sw.index.union(sp.index), fill_value=0) - sp.reindex(sw.index.union(sp.index), fill_value=0)
        dif = dif.sort_values()
        out["sector_tilt"] = "; ".join(f"{k} {v:+.0%}" for k, v in list(dif.tail(2)[::-1].items())
                                       + list(dif.head(2).items()) if abs(v) >= 0.005)
    # monthly active series for the DSR
    out["_act"] = act.values
    return out, A


def dsr(rows):
    """Deflated Sharpe ratio of the monthly active return, over the given variant rows."""
    srs = np.array([r["_sr"] for r in rows])
    v = np.nanvar(srs, ddof=1)
    N = len(rows)
    g = 0.5772156649
    nd = statistics.NormalDist()
    sr0 = math.sqrt(v) * ((1 - g) * nd.inv_cdf(1 - 1 / N) + g * nd.inv_cdf(1 - 1 / (N * math.e)))
    for r in rows:
        x = r["_actv"]
        T = len(x)
        sr = r["_sr"]
        if T < 12 or not np.isfinite(sr):
            r["dsr"] = np.nan
            continue
        sk = float(pd.Series(x).skew())
        ku = float(pd.Series(x).kurt()) + 3
        den = 1 - sk * sr + (ku - 1) / 4 * sr * sr
        r["dsr"] = norm_cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(max(den, 1e-9)))
        r["sr0_monthly"] = sr0


# ---------------------------------------------------------------- main
def main():
    global PR, SD, SV
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--panel", required=True)
    ap.add_argument("--eod-dir", required=True)
    ap.add_argument("--spy", required=True)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    p = pd.read_parquet(a.panel)
    SD, SV = bt.load_series(a.spy, "adjusted_close")
    SD = SD.astype(np.int64)
    cand = p[(p["year"] >= FIRST_YEAR) & p["us_address"] & (p["market_cap"] > 0)]
    PR = load_prices(a.eod_dir, set(cand["symbol"]))
    print(f"prices for {len(PR)} symbols, {time.time() - t0:.0f}s", flush=True)
    b, cl = build_base(p)
    print(f"universe rows {len(b)}; per year U1 {b[b.U1].groupby('year').size().median():.0f}", flush=True)
    P, ev = build_paths(b)
    print(f"paths built, {time.time() - t0:.0f}s", flush=True)
    for rule in ("R2b_after_delisting", "R3_gap", "R4_spike_reversal", "R5_level_break"):
        x = ev[(ev["rule"] == rule)] if len(ev) else ev
        x1 = x[x["in_first_year"]] if len(x) else x
        cl.append({"rule": rule + " (series ends at last valid price)", "stock_years": len(x1),
                   "names": x1["symbol"].nunique() if len(x1) else 0,
                   "stock_years_ge_floor": int(x1["U1"].sum()) if len(x1) else 0,
                   "names_ge_floor": x1[x1["U1"]]["symbol"].nunique() if len(x1) else 0,
                   "examples": " ".join(x1.sort_values("market_cap", ascending=False).drop_duplicates("symbol")
                                        ["symbol"].str.replace(".US", "", regex=False).head(12)) if len(x1) else "",
                   "note": f"within 1-year windows; {len(x)} hits within 3-year windows"})
    pd.DataFrame(cl).to_csv(OUT / "cleaning.csv", index=False)
    ev.to_csv(OUT / "cleaning_events.csv", index=False)

    g0 = entry_index(FIRST_YEAR)
    sim = Sim(b, P, g0)
    spy = np.r_[0.0, SV[g0 + 1:] / SV[g0:-1] - 1]

    # sector weights: universe-year rows by sector
    def secw(lab, w):
        s = b.loc[lab, "sector"].values
        return pd.Series(w, index=s).groupby(level=0).sum().to_dict()
    spy_sec = {}
    for Y in sim.years:
        g = sim.rows[Y]
        g3 = g[g["U3"]]
        spy_sec[Y] = secw(g3.index, weights(g3, "cw"))

    # universe benchmarks
    bench = {}
    for u in UNIVERSES:
        for how in ("ew", "cw"):
            def wf(Y, u=u, how=how):
                g = sim.rows[Y]
                g = g[g[u]]
                return g.index, weights(g, how)
            gr, ne, info = sim.run(1, wf)
            bench[(u, how)] = (np.nan_to_num(gr), np.nan_to_num(ne), info)
    print(f"benchmarks done, {time.time() - t0:.0f}s", flush=True)

    # selections cache
    sel = {}
    for u in UNIVERSES:
        for br in BRANCHES:
            for rule in RULES:
                for Y in sim.years:
                    g = sim.rows[Y]
                    sel[(u, br, rule, Y)] = select(g[g[u]], u, br, rule)

    results, annual, store = [], [], {}

    def evaluate(key, wfun, label=None):
        u, br, rule, how, h = key
        gr, ne, info = sim.run(h, wfun)
        sec = {i["year"]: secw(i["lab"], i["w"]) if len(i["lab"]) else {"SPY": 1.0} for i in info}
        bew, bcw = bench[(u, "ew")][0], bench[(u, "cw")][0]
        out = []
        for cost, r in (("gross", gr), ("net", ne)):
            for pl, sy, ey in PERIODS:
                res = period_stats(r, spy, bew, bcw, info, sy, ey, g0, sec, spy_sec)
                if res is None:
                    continue
                st_, A = res
                act = st_.pop("_act")
                row = {"universe": u, "branch": br, "rule": rule, "weighting": how, "hold": h, "period": pl,
                       "cost": cost, **st_}
                if label:
                    row["label"] = label
                row["_actv"] = act
                row["_sr"] = float(np.mean(act) / np.std(act, ddof=1)) if len(act) > 2 and np.std(act) > 0 else np.nan
                out.append(row)
                if pl.startswith("MAIN") or pl.startswith("1999"):
                    annual.append(A.assign(universe=u, branch=br, rule=rule, weighting=how, hold=h, cost=cost,
                                           period=pl, label=label or ""))
        return out, info, gr

    n = 0
    for u in UNIVERSES:
        for br in BRANCHES:
            for rule in RULES:
                for how in WEIGHTS:
                    for h in HOLDS:
                        def wf(Y, u=u, br=br, rule=rule, how=how):
                            s = sel[(u, br, rule, Y)]
                            return s.index, weights(s, how)
                        out, info, gr = evaluate((u, br, rule, how, h), wf)
                        results += out
                        store[(u, br, rule, how, h)] = info
                        n += 1
        print(f"  {u} done ({n} variants), {time.time() - t0:.0f}s", flush=True)
    assert n == N_VARIANTS

    # benchmark rows (not counted as variants)
    for (u, how), (gr, ne, info) in bench.items():
        for cost, r in (("gross", gr), ("net", ne)):
            for pl, sy, ey in PERIODS:
                res = period_stats(r, spy, bench[(u, "ew")][0], bench[(u, "cw")][0], info, sy, ey, g0, {}, spy_sec)
                if res:
                    st_, A = res
                    st_.pop("_act")
                    results.append({"universe": u, "branch": "any", "rule": f"BENCH_universe_{how}", "weighting": how,
                                    "hold": 1, "period": pl, "cost": cost, **st_})

    R = pd.DataFrame(results)
    # multiple testing on MAIN (gross and net separately, over the 768 variants)
    for cost in ("gross", "net"):
        m = (R["period"] == PERIODS[0][0]) & (R["cost"] == cost) & ~R["rule"].str.startswith("BENCH")
        R.loc[m, "p_bonferroni"] = np.minimum(R.loc[m, "p_t"] * N_VARIANTS, 1)
        R.loc[m, "q_bh"] = bh_q(R.loc[m, "p_t"].values)
        rows = R[m].to_dict("records")
        dsr(rows)
        R.loc[m, "dsr"] = [r["dsr"] for r in rows]
        R.loc[m, "sr0_monthly"] = [r.get("sr0_monthly", np.nan) for r in rows]
    R["active_sr_monthly"] = R["_sr"]
    R = R.drop(columns=["_actv", "_sr"], errors="ignore")
    R["n_variants_tested"] = N_VARIANTS
    R.to_csv(OUT / "results_all.csv", index=False, float_format="%.5g")
    pd.concat(annual).to_csv(OUT / "annual_excess.csv", index=False, float_format="%.5g")

    # heatmaps (S3 grid)
    hm = []
    S3 = R[R["rule"].str.startswith("S3")].copy()
    S3["q"] = S3["rule"].str.extract(r"q(\d)").astype(int)
    S3["v"] = S3["rule"].str.extract(r"v([\d.]+)").astype(float)
    for keys, g in S3.groupby(["period", "cost", "hold", "branch", "universe", "weighting"]):
        for metric in ("excess_cagr", "t_annual", "ir", "excess_vs_univ_cw", "avg_n"):
            w = g.pivot(index="q", columns="v", values=metric)
            for q, rr in w.iterrows():
                hm.append(dict(zip(["period", "cost", "hold", "branch", "universe", "weighting"], keys),
                               metric=metric, q=q, **{f"v>={v}": rr[v] for v in w.columns}))
    pd.DataFrame(hm).to_csv(OUT / "heatmaps.csv", index=False, float_format="%.4g")

    # sector weights, MAIN, every variant (formation-year average)
    srows = []
    for key, info in store.items():
        inf = [i for i in info if i["year"] >= 2012]
        sw = pd.DataFrame([secw(i["lab"], i["w"]) if len(i["lab"]) else {"SPY": 1.0} for i in inf]).fillna(0).mean()
        sp = pd.DataFrame([spy_sec[i["year"]] for i in inf]).fillna(0).mean()
        for s in sw.index.union(sp.index):
            srows.append(dict(zip(["universe", "branch", "rule", "weighting", "hold"], key), sector=s,
                              weight=sw.get(s, 0), spy_proxy_weight=sp.get(s, 0), diff=sw.get(s, 0) - sp.get(s, 0)))
    pd.DataFrame(srows).to_csv(OUT / "sector_weights.csv", index=False, float_format="%.4g")

    # diagnostics
    M = R[(R["period"] == PERIODS[0][0]) & (R["cost"] == "net") & (R["hold"] == 1) & (R["branch"] == "gc")
          & ~R["rule"].str.startswith("BENCH")].copy()
    M["key"] = list(zip(M.universe, M.branch, M.rule, M.weighting, M.hold))
    best = [k for k in M.sort_values("ir", ascending=False)["key"] if k not in NATURAL][:3]
    diag = [(k, "natural (pre-registered)") for k in NATURAL] + [(k, "best by result (post hoc)") for k in best]
    hold_rows, con_rows, loo_rows = [], [], []
    for key, why in diag:
        info = store[key]
        name = "/".join(map(str, key))
        for i in info:
            if not len(i["lab"]):
                hold_rows.append({"variant": name, "why": why, "year": i["year"], "rank": 1, "symbol": "SPY",
                                  "weight": 1.0, "n_names": 0})
                continue
            x = b.loc[i["lab"]].assign(w=i["w"]).sort_values("w", ascending=False).head(10)
            for r_, (s, nm, w, q, v, mc) in enumerate(zip(x.symbol, x.name, x.w, x.quality_score, x.value_score,
                                                           x.market_cap), 1):
                hold_rows.append({"variant": name, "why": why, "year": i["year"], "rank": r_, "symbol": s, "name": nm,
                                  "weight": w, "quality": q, "value": v, "market_cap_bn": mc / 1e9, "n_names": i["n"]})
        # contributions, MAIN, gross, 1-year
        con = {}
        tot = 0.0
        for i in info:
            Y = i["year"]
            if Y < 2012:
                continue
            pth = P[Y]
            rs = SV[pth["e1"]] / SV[pth["e0"]] - 1
            if not len(i["lab"]):
                continue
            rr = sim.pos[Y].loc[i["lab"]].values
            ri = pth["M"][rr, pth["e1"] - pth["e0"]] - 1
            c = i["w"] * (ri - rs)
            for s, cc, w in zip(b.loc[i["lab"], "symbol"], c, i["w"]):
                d_ = con.setdefault(s, [0.0, 0, 0.0])
                d_[0] += cc
                d_[1] += 1
                d_[2] += w
            tot += c.sum()
        cs = sorted(con.items(), key=lambda kv: -kv[1][0])
        top5 = sum(v[0] for _, v in cs[:5])
        for rk, (s, (c, ny, ws)) in enumerate(cs[:25], 1):
            con_rows.append({"variant": name, "why": why, "rank": rk, "symbol": s,
                             "name": b.loc[b.symbol == s, "name"].iloc[0], "contribution_sum": c,
                             "years_held": ny, "avg_weight_when_held": ws / ny, "total_excess_sum": tot,
                             "share_of_total": c / tot if tot else np.nan, "top5_sum": top5,
                             "top5_share": top5 / tot if tot else np.nan})
        u, br, rule, how, h = key
        for lab, ex in (("leave-one-out (largest contributor)", {cs[0][0]}),
                        ("leave-five-out (extra diagnostic)", {s for s, _ in cs[:5]})):
            def wf(Y, ex=ex):
                g = sim.rows[Y]
                s = select(g[g[u]], u, br, rule, exclude=ex)
                return s.index, weights(s, how)
            out, _, _ = evaluate(key, wf, label=lab)
            for o in out:
                if o["period"] in (PERIODS[0][0], "2012-2018", "2019-latest"):
                    loo_rows.append({"variant": name, "why": why, "test": lab,
                                     "removed": " ".join(sorted(x.replace(".US", "") for x in ex)),
                                     "period": o["period"], "cost": o["cost"], "excess_cagr": o["excess_cagr"],
                                     "t_annual": o.get("t_annual"), "ir": o["ir"], "hit_rate": o.get("hit_rate"),
                                     "full_excess_cagr": R[(R.universe == u) & (R.branch == br) & (R.rule == rule)
                                                           & (R.weighting == how) & (R.hold == h)
                                                           & (R.period == o["period"]) & (R.cost == o["cost"])
                                                           ]["excess_cagr"].iloc[0]})
    pd.DataFrame(hold_rows).to_csv(OUT / "holdings_by_year.csv", index=False, float_format="%.4g")
    pd.DataFrame(con_rows).to_csv(OUT / "contributors.csv", index=False, float_format="%.4g")
    pd.DataFrame(loo_rows).to_csv(OUT / "leave_one_out.csv", index=False, float_format="%.4g")
    print(f"done, {time.time() - t0:.0f}s", flush=True)
    write_summary(R, pd.DataFrame(cl), pd.DataFrame(con_rows), pd.DataFrame(loo_rows), pd.DataFrame(hold_rows), diag)


# ---------------------------------------------------------------- report
def pc(x, nd=1, sign=True):
    if x is None or not np.isfinite(x):
        return ""
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def f2(x, nd=2):
    return "" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and v != v) else str(v) for v in r) + " |")
    return "\n".join(lines)


NOTES_ZH = """
## 结论(先说答案)

用户的问题:去掉成交额上限、波动过滤和等权这些限制条件会怎样?设计在看结果之前写死在脚本文档里,
768 个变体全部报告。主时段 = 2012-04 至 2026-12-07(2026 为不满一年的部分年度);以下数字为净值
(单边 0.2% 交易成本),一般 + 周期分支,1 年再平衡,除非另有说明。

1. **去掉限制条件后,结果从明显落后变成"大约等于 SPY",但没有可靠的超额。**
   现行短名单 S0(U1,等权)-3.4%/年(t -1.4,约 67 只);去掉成交额上限(S1)-2.5%;
   再去掉波动过滤(S2)等权 -1.0%、市值加权 +1.3%(t 0.5)、5% 上限 +0.8%(t 0.1)。
   所以两个过滤条件确实有害(合计约 2-4 个百分点/年),但去掉它们只是让组合回到市场附近。
2. **唯一看起来像超额的是"完全市值加权",而那实际上是押注少数巨型股。** 质量 ≥ 7 且价值 ≥ 0.5(S3 q7 v0.5):
   U3 市值加权 +2.4%/年(年度超额均值 +1.3%,t 1.5,IR 0.42,14 年中 10 年跑赢),U2 +2.4%(t 1.5);
   同一名单 5% 上限 -0.3%(t -1.0)、等权 -0.3%、平方根市值 +0.2%。只看质量 ≥ 7(S5)U3 市值加权 +2.0%
   (t 1.7,IR 0.59,TE 2.9%),5% 上限 +1.4%(t 0.9),等权 -0.4%。
   集中度:S3 q7 v0.5 U3 市值加权 2012-2025 各年算术超额合计 +36 个百分点,其中 AAPL +26、GOOGL +26,
   前 5 名(AAPL、GOOGL、MSFT、META、V)合计 174%;AAPL 权重从 2014 年的 7% 升到 2026 年的 37%。
   **剔除 AAPL 后超额降到 +0.9%/年(t -0.1);剔除前 5 名后 -3.0%/年(t -2.2)。** 5% 上限版本剔除 GOOGL 后 -1.1%。
   S5 市值加权的最大贡献者是 NVDA(+13 个百分点),剔除后 +0.9%(t 0.1),剔除前 5 名后 -1.7%(t -2.1)。
   也就是说:"放宽条件后的超额"基本就是"重仓了 AAPL/GOOGL/NVDA"。
3. **稳健性热图(S3 的 3×3 网格)**:市值加权下 v ≥ 0.3/0.5 的 6 格在三个宇宙里都是 +1.4% 到 +2.9%(t 0.7-1.7),
   **v ≥ 0.7 的 3 格全部为负(-0.9% 到 -1.4%)**:要求更便宜就把 AAPL/GOOGL/MSFT 挤出去了。5% 上限和等权的
   热图几乎全部在 0 附近或为负。没有任何一格 t > 2。
4. **价值条件没有增加东西。** 只看质量(S5)和"质量 + 价值 ≥ 0.5"(S3 q7 v0.5)相比,IR 更高(0.59 vs 0.42)、
   TE 更低(2.9% vs 5.2%);价值 ≥ 0.7 更差。按总分取前 N(S4)也没有改进(前 20 名各宇宙都为负)。
5. **时间稳定性差。** 2012-2018 几乎所有放宽版本都小幅跑赢(S3 q7 v0.5 各种加权 +1.7% 到 +2.0%,t 1.8-2.6);
   2019-最新 只有市值加权为正(+2.9%,但年度均值只有 +0.6%,t 0.5;主要来自 2026 年部分年度的 +17%,
   即 AAPL 37% 权重的那一年),5% 上限 -2.1%(t -2.1)、等权 -2.4%。1999-2011(有幸存者偏差)所有变体都为正,
   等权最强(约 +9%),这正是幸存者偏差会放大的方向,不能当证据。
6. **3 年持有版本更弱**:S3 q7 v0.5 U3 市值加权 +1.4%(t 0.3),S5 市值加权 +1.5%(t 1.8)。
7. **成本不是问题**:放宽后的组合年换手 12-30%(单边),0.2% 成本只吃掉约 0.05-0.15%/年。
8. **多重检验**:768 个变体中,主时段净值有 248 个超额为正,只有 3 个 t > 2;Bonferroni 校正后 0 个显著,
   BH q < 0.10 的 0 个,Deflated Sharpe 最高 0.41(需要 > 0.95)。最好的(按 IR)是"质量 ≥ 7、含银行保险、
   市值加权"(+1.6%,t 1.9,p 0.07)。在这么多变体里出现一个 t ≈ 2 完全符合纯噪声的预期。
9. 含银行和保险(branch = all)结论相同:S3 q7 v0.5 市值加权 +2.0-2.1%(t 1.6-1.8),S5 市值加权 +1.6%(t 1.9)。
10. 基准自检:U3(最大 500 家)市值加权 vs SPY +0.3%/年、跟踪误差 1.2%,说明宇宙和收益计算没问题;
    U3 等权 -1.5%/年、U1 等权 -2.1%/年(2012 年后小盘落后)。

**诚实的判断:** 去掉成交额上限和波动过滤是对的(现行规则每年白白损失 2-4 个百分点),但放宽后的规则并没有产生
可靠的超额。市值加权的 +2%/年来自少数巨型股(AAPL、GOOGL,S5 里还有 NVDA),一旦限制单只 5% 或剔除最大贡献者
就消失,2019 年后不稳定,也通不过多重检验。最合理的用法是把"最大 500/1000 家里质量 ≥ 7、市值加权"当作一个
**跟踪误差约 3% 的 SPY 替代品**(期望超额约 0 到 +1%/年,不显著),而不是 alpha 来源;如果要用,应明确接受
单只股票 20-40% 的集中度,或者接受加上限后超额消失。事后诊断(复盘报告里的 +1.3%/年,t 1.7)在正确的组合收益
口径下复现了(年度超额均值 +1.3%,t 1.5),但它就是这个集中押注。

## 方法要点(详见脚本文档字符串)

- 每年 4 月 30 日后第一个收盘价建仓,买入持有到下一次再平衡,按日计算组合净值(不是各股年化收益的平均);
  退市或数据断裂的股票按最后有效价格计,之后跟随 SPY。3 年持有版本为三个错开的子组合平均。
- 宇宙:U1 = 市值 ≥ 1 亿美元(2025 美元)的全部美国普通股(含未评分的,只能选评分过的);U2/U3 = 每年按
  时点市值最大的 1000/500 家。每个 CIK 只保留成交最活跃的代码。
- 数据清洗(cleaning.csv):评分程序标记的基金/信托/MLP/空壳 875 个名字;按名称识别的封闭式基金 5-6 个
  (LEO、NXDT、CXE、CMU、FSCO);**市值与价格历史和成交额都不一致的 778 个股票年**(471 个名字,
  其中 80 个按错误市值排进了前 500:Tidewater 2013 年 $840 亿、Montage 2015-18 约 $1000 亿、Gulfport 2021
  $1110 亿;反方向如 Pfizer 2015-18 只有 $440 亿);持有期内价格断裂:跳空 >30 天 62、尖峰回落 87、
  一日 5 倍断层 159(多为反向拆股/分拆没有复权,如 Knoll 2021)、退市后仍有价格 3 个股票年。
  修正记录:R6 和 R4 阈值是第一次运行看到清洗输出后、读任何变体结果之前加的(详见文档字符串)。
- 局限:行业/分支是 EODHD 当前分类;Meta 的旧代码 FB_old 在 2022 年改名处被当作"退市",之后按 SPY 计;
  2026 年只有 7 个月;2012 年后只有 14 个完整年度,任何 t 都只有约 13 个自由度。
"""


def write_summary(R, cl, con, loo, hold, diag):
    L = ["# 放宽筛选条件的预注册回测(scripts/screen_variants_backtest.py)\n",
         f"生成日期 {dt.date.today()}。设计全部写在脚本文档字符串里,运行前固定;共测试 **{N_VARIANTS} 个变体**"
         "(3 个宇宙 × 2 个行业分支 × 16 条选股规则 × 4 种加权 × 2 种持有期),每个变体 × 4 个时段 × 毛/净,"
         "全部结果在 results_all.csv。超额 = 组合年化收益 − SPY 全收益年化(同一日期区间),组合收益按日复利计算。\n",
         NOTES_ZH, "\n## 数据清洗\n", md(cl.fillna("")), "\n"]
    main = PERIODS[0][0]

    def tab(filt, cols_extra=()):
        x = R[filt].copy()
        rows = []
        for r in x.itertuples():
            rows.append({"宇宙": r.universe, "分支": r.branch, "规则": r.rule, "加权": r.weighting, "持有": r.hold,
                         "成本": r.cost, "年化": pc(r.cagr, sign=False), "超额vsSPY": pc(r.excess_cagr),
                         "vs宇宙CW": pc(r.excess_vs_univ_cw), "TE": pc(r.te, sign=False), "IR": f2(r.ir),
                         "t": f2(r.t_annual), "胜率": pc(r.hit_rate, 0, False) if r.hit_rate == r.hit_rate else "",
                         "最大回撤": pc(r.max_dd, 0), "beta": f2(r.beta), "平均股数": f2(r.avg_n, 0),
                         "换手": pc(r.turnover, 0, False) if r.turnover == r.turnover else ""})
        return md(pd.DataFrame(rows))

    keyrules = ["S0", "S1", "S2", "S3_q7_v0.5", "S4_top50", "S5"]
    for pl in (main, "1999-2011 survivor-biased"):
        L.append(f"\n## 主要变体 vs SPY,{pl},一般+周期分支,1 年再平衡\n")
        f = ((R.period == pl) & (R.branch == "gc") & (R.hold == 1) & R.rule.isin(keyrules)
             & R.weighting.isin(["ew", "cw", "cw5"]))
        L.append(tab(f))
        L.append("\n基准(同一宇宙全部股票,任何分支):\n")
        L.append(tab((R.period == pl) & R.rule.str.startswith("BENCH")))
    L.append("\n## 分段:2012-2018 与 2019-最新(净值,1 年,gc,S3 q7 v0.5 与 S5)\n")
    L.append(tab(R.period.isin(["2012-2018", "2019-latest"]) & (R.cost == "net") & (R.branch == "gc") & (R.hold == 1)
                 & R.rule.isin(["S0", "S2", "S3_q7_v0.5", "S5"]) & R.weighting.isin(["cw", "cw5", "ew"])))
    L.append("\n## 3 年持有版本(MAIN,gc)\n")
    L.append(tab((R.period == main) & (R.branch == "gc") & (R.hold == 3) & R.rule.isin(keyrules)
                 & R.weighting.isin(["cw", "cw5", "ew"]) & (R.cost == "net")))
    L.append("\n## 稳健性热图:S3 质量 ≥ q 且价值 ≥ v,MAIN,净值,1 年,gc,年化超额 vs SPY(括号内 t)\n")
    S3 = R[R.rule.str.startswith("S3") & (R.period == main) & (R.cost == "net") & (R.hold == 1) & (R.branch == "gc")]
    for u in UNIVERSES:
        for how in WEIGHTS:
            g = S3[(S3.universe == u) & (S3.weighting == how)]
            rows = []
            for q in (6, 7, 8):
                rr = {"q": f"q≥{q}"}
                for v in (0.3, 0.5, 0.7):
                    x = g[g.rule == f"S3_q{q}_v{v}"].iloc[0]
                    rr[f"v≥{v}"] = f"{pc(x.excess_cagr)} ({f2(x.t_annual, 1)})"
                rows.append(rr)
            L.append(f"\n**{u} / {how}**\n\n" + md(pd.DataFrame(rows)))
    L.append("\n## 多重检验(MAIN,净值,768 个变体)\n")
    m = R[(R.period == main) & (R.cost == "net") & ~R.rule.str.startswith("BENCH")]
    L.append(f"- 年化超额 > 0 的变体:{(m.excess_cagr > 0).sum()} / {len(m)};t > 2:{(m.t_annual > 2).sum()};"
             f"Bonferroni p < 0.05:{(m.p_bonferroni < 0.05).sum()};BH q < 0.10:{(m.q_bh < 0.10).sum()};"
             f"DSR > 0.95:{(m.dsr > 0.95).sum()}。\n")
    top = m.sort_values("ir", ascending=False).head(10)
    L.append(md(pd.DataFrame({"变体": ["/".join(map(str, k)) for k in zip(top.universe, top.branch, top.rule,
                                                                          top.weighting, top.hold)],
                             "超额": [pc(x) for x in top.excess_cagr], "IR": [f2(x) for x in top.ir],
                             "t": [f2(x) for x in top.t_annual], "p": [f2(x, 3) for x in top.p_t],
                             "Bonferroni p": [f2(x, 3) for x in top.p_bonferroni],
                             "BH q": [f2(x, 3) for x in top.q_bh], "DSR": [f2(x, 3) for x in top.dsr]})))
    L.append("\n## 集中度与剔除检验(MAIN,1 年,gc)\n")
    if len(con):
        s = con.drop_duplicates("variant")
        L.append(md(pd.DataFrame({"变体": s.variant, "来源": s.why, "超额合计(各年算术和)": [pc(x) for x in s.total_excess_sum],
                                 "前5贡献合计": [pc(x) for x in s.top5_sum],
                                 "前5占比": [pc(x, 0, False) for x in s.top5_share],
                                 "最大贡献者": [" ".join(con[con.variant == v].head(5).symbol.str.replace(".US", "",
                                                                                                    regex=False))
                                           for v in s.variant]})))
    if len(loo):
        x = loo[loo.period == main]
        L.append("\n" + md(pd.DataFrame({"变体": x.variant, "检验": x.test, "剔除": x.removed, "成本": x.cost,
                                         "原超额": [pc(v) for v in x.full_excess_cagr],
                                         "剔除后超额": [pc(v) for v in x.excess_cagr],
                                         "剔除后 t": [f2(v) for v in x.t_annual]})))
    L.append("\n## 持仓示例(S3 q7 v0.5,U3,市值加权上限 5%,每年前 5 名)\n")
    h = hold[(hold.variant == "U3/gc/S3_q7_v0.5/cw5/1") & (hold["rank"] <= 5) & (hold.year >= 2012)]
    rows = []
    for y, g in h.groupby("year"):
        rows.append({"年": y, "股数": int(g.n_names.iloc[0]),
                     "前5(权重)": ", ".join(f"{str(s).replace('.US', '')} {w:.0%}" for s, w in zip(g.symbol, g.weight))})
    L.append(md(pd.DataFrame(rows)))
    L.append("\n## 文件\n\nresults_all.csv(全部变体 × 时段 × 成本)、heatmaps.csv、holdings_by_year.csv、contributors.csv、"
             "leave_one_out.csv、annual_excess.csv、sector_weights.csv、cleaning.csv、cleaning_events.csv。\n")
    (OUT / "summary_zh.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

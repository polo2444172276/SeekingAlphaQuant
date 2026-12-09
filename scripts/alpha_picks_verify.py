"""Does Seeking Alpha's Alpha Picks have real excess return, and how does it compare with
Buffett-style stock selection?

Part 1 - verification of the excess return (Alpha Picks mainly; Annual / H2 Top 10 separately)
------------------------------------------------------------------------------------------
Inputs
  * picks: Supabase `picks` (Alpha Picks 2022-07-01 onward, Annual Top 10, H2 Top 10);
    SA's own positions table: Supabase `alpha_picks_positions` (current + closed rows,
    snapshot 2026-11-16). A copy of both is written to the output folder.
  * prices: EODHD daily adjusted closes (dividends + splits) for every US symbol, listed and
    delisted (`--eod-dir`, Parquet: symbol, date, close, adjusted_close, volume); QQQ, RSP and
    three OTC ADRs that the Parquet set lacks come from EODHD /eod JSON cached in `--etf-dir`.
  * factors: Ken French daily FF5 + momentum (`--ff-daily`), monthly FF5 + momentum
    (`--ff-monthly`), AQR QMJ / BAB monthly, US column (`--aqr`).

Trading rules (what a reader could do)
  * Entry: Alpha Picks carry a date but no time; SA publishes during the session of the pick date,
    so the first price every reader could trade at with certainty is the CLOSE of the pick date
    (next session if the date is not a trading day). This matches scripts/steve_cress_*.py
    (checked: holding_stats uses the close of the publication session, or the next session for
    after-16:00 publications; annual_returns uses the close on/after publication and all list
    publications were before 16:00 ET, so both are correct). Sensitivity: previous close (what an
    instant trader before the announcement would need), +1 and +5 sessions.
  * Exits: SA's sell dates from the closed rows, at the close of that date. SA sells some positions
    in several steps (e.g. POWL 2023-05-15 has three closed rows). The sizes of the partial sells are
    not published: every pick is split into equal tranches, one per closed row plus one if the pick
    is still open (assumption; "hold the whole pick to the last sell" is shown as a check).
  * Open positions are marked at the last close in the data (2026-12-04).
  * Delisting / acquisition: the position is cashed at its last traded adjusted close and, in
    view (a), the money goes into SPY; in view (c) it leaves the portfolio. (No pick was delisted
    while held: ARCH, TA and LTHM were all sold by SA before they stopped trading.)

Portfolio views
  (a) Equal dollars per pick: $1 goes into each pick at entry (new money), each tranche is sold at
      SA's sell date and the proceeds go into SPY. The benchmark puts the same $1 into SPY (QQQ,
      RSP) on the same dates. Reported: terminal wealth ratio (PME), money-weighted IRR of both,
      and the time-weighted daily return series (CAGR, vol, max drawdown, beta, Sharpe).
  (b) Per pick: total return from entry to each sell (tranche-weighted) minus SPY over the same
      window; holding-period and annualised excess; distribution (mean vs median, hit rate).
      Fixed-horizon excess (63 / 126 / 252 sessions after entry, ignoring SA's sells) for decay and
      cohort comparisons.
  (c) Calendar-time portfolio: every open pick equal-weighted, reset to equal weights at each month
      start and whenever a pick enters or leaves. Daily returns are regressed on factors.

Factor regressions of (c) (excess over the 1-month T-bill), Newey-West t-stats:
  daily (lags 5): CAPM; FF3 + UMD; FF5 + UMD.  monthly (lags 3): the same plus FF5 + UMD + QMJ + BAB.

Concentration: tickers ranked by their contribution to view (a)'s terminal excess wealth
  (value of the pick's tranches incl. the SPY sleeve minus the same dollars in SPY); leave the top
  k = 1, 3, 5, 10 tickers out (all picks of that ticker) and recompute (a), (c) and the FF5+UMD alpha.

Placebo: for every pick a random replacement with the same entry and exit days, drawn from panel
  stocks >= $500m on that date, either any such stock ("size-only") or one in the same 12-1 month
  momentum decile as the pick ("momentum-matched"); 500 portfolios each, view (c). Price series with a
  one-day move beyond x4 / x0.25 (mostly vendor errors) are kept out of the placebo pools.

Also: announcement reaction (data/steve_cress/event_study.csv, prior close -> day-1 open / close),
cohorts by pick year, calendar-year returns and the 2022 drawdown, decay (2022-23 vs 2024-25 vs
2026 picks), completeness vs SA's positions table, and our return vs SA's stated return per row.

Part 2 - Buffett comparison
---------------------------
  * Point-in-time Buffett scores per pick: the latest annual panel (`--panel`, scored each 30 April
    by seekingalpha_quant/scoring/buffett.py) whose entry date is on or before the pick date:
    quality 0-9, value 0-1, branch, criteria with a score < 0.5 ("failed"). Return-factor composite
    (scripts/return_factors_composite.py panel, `--rf-panel`): latest fiscal year whose statements
    were public (fiscal end + 120 days) on the pick date.
  * Characteristics at the decision date for Alpha Picks, Annual/H2 Top 10, Buffett's first 13F
    buys (data/buffett_pit/first_buys.csv, at the quarter end; all years and 2012+) and the market
    (panel stocks with market cap >= $300m on each 30 April 2022-2026): market cap, sector, P/E,
    EV/EBIT, revenue growth (1y, 3y CAGR), EPS growth (1y), realised next-FY revenue growth,
    operating and gross margin, ROIC, 12-1 month momentum, 1-year volatility. Fundamentals:
    clean_yearly (Supabase Storage, cross-checked EODHD/FMP/SEC) by filing date; fallback the
    post-mortem fund_yearly cache. Market cap: panel market cap rolled forward with the adjusted
    price. Valuation ratios only for USD reporters. Holding period and turnover: Alpha Picks from
    the positions table, Buffett from data/buffett_pit/holding_episodes.csv.

Pre-registered combination tests (fixed before looking at the results; the Alpha Picks history
is only 4.4 years, so every split below has low power and a real risk of overfitting):
  T1  Buffett quality as a filter on Alpha Picks: picks with quality >= 7 (the screen's threshold,
      S5 in screen_variants) vs quality < 7 vs not scorable (insufficient history / no data).
      Compared on per-pick annualised excess, 252-session excess and calendar-time portfolios.
      Secondary only: quality >= 7 and value >= 0.5 (S3).
  T2  SA-style momentum on the Buffett pool: each 30 April 2012-2025, panel stocks with
      quality >= 7, branch general or cyclical, market cap >= $1bn; top third by 12-1 month momentum
      vs the whole pool, equal weight, 1-year total return minus SPY (panel tsr_1 / spy_1; a stock
      delisted inside the year counts at its delisting return). Control: the same momentum tilt in
      all stocks >= $1bn. EPS revisions are not available point in time, so only momentum is tested.

Usage
  python scripts/alpha_picks_verify.py --scratch S
  (S holds eodus/, ap_etf/, ffdaily/, longhist/, screen_bt/panel.parquet, return_factors_panel.parquet,
   pm/fund_yearly.parquet, apv/clean_yearly.parquet; missing ETF JSON is fetched from EODHD, whose
   key the proxy injects - no api_token in the URL.)
Writes data/alpha_picks_verify/*.csv, summary.json and report_zh.md.
"""
import argparse
import io
import json
import math
import os
import sys
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "alpha_picks_verify"
DEFAULT_SCRATCH = os.environ.get("AP_SCRATCH", "/tmp/claude-0/s/969588396201/scratchpad")

# ----------------------------------------------------------------------------- inputs


def load_picks(refresh, out):
    pf, qf = out / "input_picks.csv", out / "input_positions.csv"
    if refresh or not pf.exists():
        from seekingalpha_quant.data import supabase_db as db
        p = pd.DataFrame(db.select("picks", {"order": "id"}))
        q = pd.DataFrame(db.select("alpha_picks_positions", {"order": "id"}))
        p.drop(columns=["security_id"], errors="ignore").to_csv(pf, index=False)
        q.to_csv(qf, index=False)
    return pd.read_csv(pf), pd.read_csv(qf)


def fetch_eodhd(sym, path):
    import requests
    r = requests.get(f"https://eodhd.com/api/eod/{sym}.US", params={"from": "1996-01-01", "fmt": "json"},
                     timeout=60)
    r.raise_for_status()
    path.write_text(r.text)


class Prices:
    """Adjusted / raw closes per symbol (no .US suffix)."""

    def __init__(self, eod_dir, etf_dir):
        self.ds = ds.dataset(str(eod_dir), format="parquet")
        self.etf_dir = Path(etf_dir)
        self.s = {}
        self.start = {}     # earliest date requested per symbol (reload if an earlier one is asked for)

    def load(self, symbols, start="1996-01-01"):
        st = pd.Timestamp(start)
        need = [s for s in set(symbols) if s not in self.s or self.start.get(s, st) > st]
        for s in need:
            self.s.pop(s, None)
            self.start[s] = st
        if not need:
            return
        t = self.ds.to_table(columns=["symbol", "date", "close", "adjusted_close"],
                             filter=ds.field("symbol").isin([s + ".US" for s in need])
                             & (ds.field("date") >= pa.scalar(date.fromisoformat(start))))
        df = t.to_pandas()
        df["date"] = pd.to_datetime(df["date"])
        df = df[df["adjusted_close"] > 0].drop_duplicates(["symbol", "date"], keep="last")
        for sym, g in df.groupby("symbol"):
            g = g.sort_values("date").set_index("date")
            self.s[sym[:-3]] = g[["close", "adjusted_close"]].rename(columns={"adjusted_close": "adj"})
        for s in need:
            if s in self.s:
                continue
            f = self.etf_dir / f"{s}.json"
            if not f.exists():
                try:
                    fetch_eodhd(s, f)
                except Exception as e:  # noqa: BLE001
                    print("  ! no prices for", s, e, file=sys.stderr)
                    continue
            g = pd.DataFrame(json.loads(f.read_text()))
            if g.empty:
                continue
            g["date"] = pd.to_datetime(g["date"])
            g = g[g["adjusted_close"] > 0].set_index("date").sort_index()
            self.s[s] = g[["close", "adjusted_close"]].rename(columns={"adjusted_close": "adj"})

    def adj(self, s):
        return self.s[s]["adj"] if s in self.s else None


# ----------------------------------------------------------------------------- stats helpers


def ols_nw(y, X, lags):
    y = np.asarray(y, float)
    X = np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1)
        G = Xe[l:].T @ Xe[:-l]
        S += w * (G + G.T)
    XtXi = np.linalg.inv(X.T @ X)
    V = XtXi @ S @ XtXi
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return b, b / se, r2


def pval(t):
    return math.erfc(abs(t) / math.sqrt(2))


def tstat(x):
    x = np.asarray([v for v in x if pd.notna(v)], float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def welch_t(a, b):
    a = np.asarray([v for v in a if pd.notna(v)], float)
    b = np.asarray([v for v in b if pd.notna(v)], float)
    if len(a) < 3 or len(b) < 3:
        return float("nan")
    return (a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def spearman(a, b):
    m = pd.notna(a) & pd.notna(b)
    if m.sum() < 5:
        return float("nan")
    return float(pd.Series(np.asarray(a)[m]).rank().corr(pd.Series(np.asarray(b)[m]).rank()))


def series_stats(r, rb=None, rf=None):
    """r: daily simple returns (pd.Series, DatetimeIndex)."""
    r = r.dropna()
    nav = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25 + 1 / 252
    out = {"start": str(r.index[0].date()), "end": str(r.index[-1].date()),
           "total": nav.iloc[-1] - 1, "cagr": nav.iloc[-1] ** (1 / yrs) - 1,
           "vol": r.std() * math.sqrt(252), "max_dd": float((nav / nav.cummax() - 1).min())}
    if rf is not None:
        ex = r - rf.reindex(r.index).fillna(rf.iloc[-1] if len(rf) else 0)
        out["sharpe"] = ex.mean() / r.std() * math.sqrt(252)
    if rb is not None:
        b = rb.reindex(r.index)
        m = b.notna()
        out["beta"] = float(np.cov(r[m], b[m])[0, 1] / b[m].var())
        out["corr"] = float(np.corrcoef(r[m], b[m])[0, 1])
        te = (r[m] - b[m]).std() * math.sqrt(252)
        out["tracking_error"] = te
    return out


def irr(flows):
    """flows: list of (Timestamp, amount). Annual money-weighted rate by bisection."""
    t0 = min(d for d, _ in flows)
    ts = np.array([(d - t0).days / 365.25 for d, _ in flows])
    am = np.array([a for _, a in flows])

    def npv(r):
        return float((am / (1 + r) ** ts).sum())
    lo, hi = -0.99, 10.0
    if npv(lo) * npv(hi) > 0:
        return float("nan")
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


# ----------------------------------------------------------------------------- pick book


def build_alpha_book(picks, pos):
    """One row per Alpha Pick with its sell dates and open flag."""
    ap = picks[picks["source"] == "Alpha Picks"].copy()
    rows = []
    for _, p in ap.iterrows():
        k = (p["published_date"], p["symbol"])
        r = pos[(pos["picked_date"] == k[0]) & (pos["symbol"] == k[1])]
        sells = sorted(r.loc[r["closed_date"].notna(), "closed_date"].tolist())
        is_open = bool((r["closed_date"].isna()).any()) or r.empty
        rows.append({"symbol": k[1], "picked": k[0], "sells": sells, "is_open": is_open,
                     "in_positions_table": not r.empty,
                     "sector_sa": (r["sector"].dropna().iloc[0] if r["sector"].notna().any() else None)})
    return pd.DataFrame(rows).sort_values(["picked", "symbol"]).reset_index(drop=True)


def cal_index(cal, d, after=False):
    """Index of the first calendar session on/after d (strictly after if after=True)."""
    d = pd.Timestamp(d)
    return int(cal.searchsorted(d, side="right" if after else "left"))


def make_tranches(book, cal, P, end_i, lag=0, prev_close=False, whole_to_last=False):
    """Tranche table: pick id, symbol, entry idx, exit idx, weight, flags."""
    out = []
    for i, b in book.iterrows():
        ei = cal_index(cal, b["picked"])
        if prev_close:
            ei -= 1
        ei += lag
        if ei > end_i:
            continue
        s = P.adj(b["symbol"])
        if s is None:
            continue
        last_px = s.index[-1]
        exits = [cal_index(cal, x) for x in b["sells"]]
        if whole_to_last:
            exits = [max(exits)] if (exits and not b["is_open"]) else []
        legs = [min(x, end_i) for x in exits] + ([end_i] if (b["is_open"] or not exits) else [])
        w = 1 / len(legs)
        for xi in legs:
            xi = max(xi, ei)
            li = int(cal.searchsorted(last_px, side="right")) - 1   # last session with a price
            delisted = li < xi - 3
            out.append({"pick": i, "symbol": b["symbol"], "picked": b["picked"], "ei": ei,
                        "xi": min(xi, li) if delisted else xi, "w": w, "open": xi == end_i and b["is_open"],
                        "delisted": delisted})
    return pd.DataFrame(out)


def px_on_cal(P, sym, cal):
    s = P.adj(sym)
    return s.reindex(cal, method="ffill").values


def view_a(tr, cal, P, spy, bench, end_i, exclude=()):
    """Equal dollars per pick, sells into SPY. Returns dict + daily wealth arrays."""
    tr = tr[~tr["symbol"].isin(exclude)]
    n = end_i + 1
    W = np.zeros(n)
    inflow = np.zeros(n)
    contrib = {}
    picks_entry = tr.groupby("pick")["ei"].first()
    for _, t in tr.iterrows():
        p = px_on_cal(P, t["symbol"], cal)[:n]
        ei, xi, w = t["ei"], t["xi"], t["w"]
        v = np.zeros(n)
        v[ei:xi + 1] = w * p[ei:xi + 1] / p[ei]
        g = w * p[xi] / p[ei]
        v[xi + 1:] = g * spy[xi + 1:n] / spy[xi]
        W += v
        c = v[-1] - w * spy[n - 1] / spy[ei]
        contrib[t["symbol"]] = contrib.get(t["symbol"], 0) + c
    for ei in picks_entry.values:
        inflow[ei] += 1
    res = {}
    first = int(picks_entry.min())
    for name, b in bench.items():
        B = np.zeros(n)
        for ei in picks_entry.values:
            B[ei:] += b[ei:n] / b[ei]
        flows_b = [(cal[e], -1.0) for e in picks_entry.values] + [(cal[n - 1], B[-1])]
        res[name] = {"terminal": B[-1], "irr": irr(flows_b)}
    flows = [(cal[e], -1.0) for e in picks_entry.values] + [(cal[n - 1], W[-1])]
    twr = pd.Series((W[first + 1:] - inflow[first + 1:]) / W[first:-1] - 1, index=cal[first + 1:n])
    return {"n_picks": len(picks_entry), "invested": len(picks_entry), "terminal": W[-1], "irr": irr(flows),
            "bench": res, "twr": twr, "contrib": contrib, "W": W, "inflow": inflow}


def view_c(tr, cal, P, end_i, exclude=(), daily_rebal=False):
    """Calendar-time equal-weight portfolio of open picks (one position per pick, final exit)."""
    tr = tr[~tr["symbol"].isin(exclude)]
    pos = tr.groupby("pick").agg(symbol=("symbol", "first"), ei=("ei", "first"), xi=("xi", "max")).reset_index()
    n = end_i + 1
    R = np.full((n, len(pos)), np.nan)
    for j, p in pos.iterrows():
        a = px_on_cal(P, p["symbol"], cal)[:n]
        r = np.full(n, np.nan)
        r[1:] = a[1:] / a[:-1] - 1
        m = np.zeros(n, bool)
        m[p["ei"] + 1:p["xi"] + 1] = True
        R[m, j] = r[m]
    w = np.zeros(len(pos))
    prev_open = None
    out = np.full(n, np.nan)
    months = cal.month.values
    for t in range(1, n):
        op = ~np.isnan(R[t])
        if not op.any():
            prev_open = None
            continue
        if daily_rebal or prev_open is None or not np.array_equal(op, prev_open) or months[t] != months[t - 1]:
            w = np.where(op, 1.0 / op.sum(), 0.0)
        rt = np.where(op, R[t], 0.0)
        rp = float((w * rt).sum())
        out[t] = rp
        w = w * (1 + rt) / (1 + rp)
        prev_open = op
    s = pd.Series(out, index=cal[:n]).dropna()
    nopen = pd.Series((~np.isnan(R)).sum(1), index=cal[:n])
    return s, nopen


def calendar_cagr(R, ei, xi):
    """Fast view (c) for placebo runs. R: daily return matrix (days x stocks), positions given by
    column-aligned arrays ei/xi (return days ei+1..xi). Returns CAGR of the EW portfolio."""
    n = R.shape[0]
    mask = np.zeros_like(R, dtype=bool)
    for j in range(R.shape[1]):
        mask[ei[j] + 1:xi[j] + 1, j] = True
    mask &= ~np.isnan(R)
    Rm = np.where(mask, R, 0.0)
    months = None
    w = np.zeros(R.shape[1])
    prev = None
    nav, t0 = 1.0, None
    for t in range(1, n):
        op = mask[t]
        if not op.any():
            prev = None
            continue
        if t0 is None:
            t0 = t
        if prev is None or not np.array_equal(op, prev) or _MONTH[t] != _MONTH[t - 1]:
            w = op / op.sum()
        rp = float(w @ Rm[t])
        nav *= 1 + rp
        w = w * (1 + Rm[t]) / (1 + rp)
        prev = op
    yrs = (n - t0) / 252
    return nav ** (1 / yrs) - 1


_MONTH = None


def placebo(book, tr, cal, P, panel, end_i, nsim=500, seed=7):
    """Momentum-matched and size-only random replacements for every pick (same entry/exit days).

    Universe on each pick date: panel stocks (latest 30 April row on/before the date, status ok or
    ok_non_usd) with market cap >= $500m. 'size-only': any universe stock. 'momentum-matched': a
    universe stock in the same 12-1 momentum decile (within that date's universe) as the pick.
    Returns (table of simulated CAGRs, actual CAGR on the same machinery, pick momentum deciles)."""
    global _MONTH
    _MONTH = cal.month.values
    rng = np.random.default_rng(seed)
    pn = panel[panel["status"].isin(["ok", "ok_non_usd"]) & (panel["market_cap"] >= 5e8) & (panel["year"] >= 2021)].copy()
    pn["sym"] = pn["symbol"].str[:-3]
    pn["ed"] = pd.to_datetime(pn["entry_date"]).fillna(pd.to_datetime(pn["year"].astype(str) + "-05-01"))
    P.load(sorted(set(pn["sym"])), start="2020-01-01")
    syms = sorted(s for s in set(pn["sym"]) | set(tr["symbol"]) if P.adj(s) is not None)
    col = {s: i for i, s in enumerate(syms)}
    M = np.full((len(cal), len(syms)), np.nan)
    for s, i in col.items():
        a = P.adj(s)
        v = a.reindex(cal, method="ffill")
        v[cal > a.index[-1]] = np.nan      # no prices after the last trade (delisting)
        v[cal < a.index[0]] = np.nan
        M[:, i] = v.values
    R = np.full_like(M, np.nan)
    R[1:] = M[1:] / M[:-1] - 1
    # stocks with a one-day move beyond x4 / x0.25 are mostly unadjusted splits or bad ticks in the
    # vendor file: keep them out of the placebo pools (the actual picks are kept as they are)
    with np.errstate(invalid="ignore"):
        bad = np.nanmax(np.abs(np.log1p(R)), axis=0) > math.log(4)
    bad_cols = {i for i in np.where(bad)[0]}
    pos = tr.groupby("pick").agg(symbol=("symbol", "first"), ei=("ei", "first"), xi=("xi", "max")).reset_index()
    years = sorted(pn["year"].unique())
    pools, dec_of_pick = [], []
    for _, p in pos.iterrows():
        d = cal[p["ei"]]
        yr = max([y for y in years if pn.loc[pn["year"] == y, "ed"].min() <= d] or [years[0]])
        u = pn[(pn["year"] == yr)]["sym"]
        u = np.array([col[x] for x in u if x in col and col[x] not in bad_cols])
        e = p["ei"]
        mom = M[e - 21, u] / M[e - 252, u] - 1 if e >= 252 else np.full(len(u), np.nan)
        ok = ~np.isnan(mom) & ~np.isnan(M[e, u])
        u, mom = u[ok], mom[ok]
        pj = col[p["symbol"]]
        pm = M[e - 21, pj] / M[e - 252, pj] - 1 if e >= 252 else np.nan
        dec = int(min(9, (mom < pm).mean() * 10)) if not np.isnan(pm) else None
        ranks = np.floor((pd.Series(mom).rank(pct=True).values - 1e-9) * 10).astype(int)
        same = u[ranks == dec] if dec is not None else u
        pools.append((u, same))
        dec_of_pick.append(dec)
    ei, xi = pos["ei"].values, pos["xi"].values
    actual = calendar_cagr(R[:, [col[s] for s in pos["symbol"]]], ei, xi)
    out = []
    for k in range(nsim):
        for kind in ("size-only", "momentum-matched"):
            cols = [rng.choice(pl[0] if kind == "size-only" else (pl[1] if len(pl[1]) else pl[0])) for pl in pools]
            out.append({"sim": k, "kind": kind, "cagr": calendar_cagr(R[:, cols], ei, xi)})
    return pd.DataFrame(out), actual, dec_of_pick, len(bad_cols)


# ----------------------------------------------------------------------------- factors


def read_ff_daily(d):
    def rd(f, skip_word):
        txt = Path(d, f).read_text(errors="ignore").splitlines()
        start = next(i for i, l in enumerate(txt) if l.startswith(",") and skip_word in l)
        rows = []
        for l in txt[start + 1:]:
            parts = [x.strip() for x in l.split(",")]
            if not parts[0].isdigit() or len(parts[0]) != 8:
                break
            rows.append(parts)
        cols = [c.strip() for c in txt[start].split(",")]
        df = pd.DataFrame(rows, columns=["date"] + cols[1:])
        df["date"] = pd.to_datetime(df["date"])
        return df.set_index("date").astype(float) / 100
    f5 = rd("F-F_Research_Data_5_Factors_2x3_daily.csv", "Mkt-RF")
    mom = rd("F-F_Momentum_Factor_daily.csv", "Mom")
    f = f5.join(mom, how="inner")
    f.columns = [c.replace("Mom", "UMD") for c in f.columns]
    return f


def read_ff_monthly(ffzip_dir):
    def rd(zname, word):
        z = zipfile.ZipFile(Path(ffzip_dir, zname))
        txt = z.read(z.namelist()[0]).decode("latin-1").splitlines()
        start = next(i for i, l in enumerate(txt) if l.startswith(",") and word in l)
        rows = []
        for l in txt[start + 1:]:
            parts = [x.strip() for x in l.split(",")]
            if not parts[0].isdigit() or len(parts[0]) != 6:
                break
            rows.append(parts)
        df = pd.DataFrame(rows, columns=["ym"] + [c.strip() for c in txt[start].split(",")[1:]])
        df["ym"] = pd.PeriodIndex(df["ym"], freq="M")
        return df.set_index("ym").astype(float) / 100
    f5 = rd("F-F_Research_Data_5_Factors_2x3_CSV.zip", "Mkt-RF")
    mom = rd("F-F_Momentum_Factor_CSV.zip", "Mom")
    f = f5.join(mom, how="inner")
    f.columns = [c.replace("Mom", "UMD") for c in f.columns]
    return f


def read_aqr(aqr_dir):
    out = {}
    for name, f, sh in [("QMJ", "Quality-Minus-Junk-Factors-Monthly.xlsx", "QMJ Factors"),
                        ("BAB", "Betting-Against-Beta-Equity-Factors-Monthly.xlsx", "BAB Factors")]:
        x = pd.read_excel(Path(aqr_dir, f), sheet_name=sh, header=18)[["DATE", "USA"]].dropna()
        x["ym"] = pd.PeriodIndex(pd.to_datetime(x["DATE"]), freq="M")
        out[name] = x.set_index("ym")["USA"].astype(float)
    return pd.DataFrame(out)


SPECS = {"CAPM": ["Mkt-RF"], "FF3+UMD": ["Mkt-RF", "SMB", "HML", "UMD"],
         "FF5+UMD": ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "UMD"],
         "FF5+UMD+lagMkt": ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "UMD", "Mkt-RF(t-1)"],
         "FF5+UMD+QMJ+BAB": ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "UMD", "QMJ", "BAB"]}


def regress(r, fd, fm, label):
    rows = []
    d = pd.concat([r.rename("p"), fd], axis=1, join="inner").dropna()
    y = d["p"] - d["RF"]
    d["Mkt-RF(t-1)"] = fd["Mkt-RF"].shift(1).reindex(d.index)
    for spec in ("CAPM", "FF3+UMD", "FF5+UMD", "FF5+UMD+lagMkt"):
        b, t, r2 = ols_nw(y, d[SPECS[spec]], 5)
        row = {"portfolio": label, "freq": "daily", "model": spec, "n": len(y),
               "start": str(d.index[0].date()), "end": str(d.index[-1].date()),
               "alpha_ann": b[0] * 252, "alpha_t": t[0], "alpha_p": pval(t[0]), "r2": r2}
        for k, c in enumerate(SPECS[spec]):
            row[f"b_{c}"] = b[k + 1]
            row[f"t_{c}"] = t[k + 1]
        rows.append(row)
    m = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    first_full = r.index[0].to_period("M") + (0 if r.index[0].day <= 3 else 1)
    m = m[m.index >= first_full]
    dm = pd.concat([m.rename("p"), fm], axis=1, join="inner").dropna()
    y = dm["p"] - dm["RF"]
    for spec in ("CAPM", "FF3+UMD", "FF5+UMD", "FF5+UMD+QMJ+BAB"):
        b, t, r2 = ols_nw(y, dm[SPECS[spec]], 3)
        row = {"portfolio": label, "freq": "monthly", "model": spec, "n": len(y),
               "start": str(dm.index[0]), "end": str(dm.index[-1]),
               "alpha_ann": b[0] * 12, "alpha_t": t[0], "alpha_p": pval(t[0]), "r2": r2}
        for k, c in enumerate(SPECS[spec]):
            row[f"b_{c}"] = b[k + 1]
            row[f"t_{c}"] = t[k + 1]
        rows.append(row)
    return rows


# ----------------------------------------------------------------------------- characteristics


class Fundamentals:
    def __init__(self, clean_path, fy_path):
        c = pd.read_parquet(clean_path)
        c = c.rename(columns={"revenue": "rev", "operating_income": "op", "net_income": "ni",
                              "total_debt": "debt", "cash_st": "cash", "filing_date": "avail",
                              "gross_profit": "gp"})
        c["src"] = "clean"
        f = pd.read_parquet(fy_path)
        f["symbol"] = f["symbol"].str.replace(".US", "", regex=False)
        f["currency"] = "USD"
        f["gp"] = np.nan
        f["src"] = "fund_yearly"
        cols = ["symbol", "fiscal_end", "avail", "currency", "rev", "gp", "op", "ni", "debt", "cash",
                "equity", "shares", "src"]
        f = f[~f["symbol"].isin(set(c["symbol"]))]
        a = pd.concat([c[cols], f[cols]])
        a["fiscal_end"] = pd.to_datetime(a["fiscal_end"])
        a["avail"] = pd.to_datetime(a["avail"])
        a = a.sort_values(["symbol", "fiscal_end"]).drop_duplicates(["symbol", "fiscal_end"], keep="last")
        self.g = {s: g.reset_index(drop=True) for s, g in a.groupby("symbol")}

    def at(self, sym, d):
        g = self.g.get(sym)
        if g is None:
            return None, None
        k = g[g["avail"] <= d]
        if k.empty:
            return None, g
        return k.index[-1], g


def year_back(g, i, years):
    fe = g.loc[i, "fiscal_end"]
    tgt = fe - pd.DateOffset(years=years)
    c = g[(g["fiscal_end"] - tgt).abs() <= pd.Timedelta(days=45)]
    return None if c.empty else c.index[-1]


def price_feats(s, d):
    """12-1 momentum, 1y vol, 1m return from an adjusted series s at date d (asof)."""
    if s is None:
        return {}
    s = s[s.index <= d]
    if len(s) < 260:
        return {"vol_1y": float(np.log(s / s.shift(1)).dropna().std() * math.sqrt(252)) if len(s) > 60 else np.nan}
    a = s.values
    return {"mom_12_1": a[-22] / a[-253] - 1, "ret_1m": a[-1] / a[-22] - 1,
            "vol_1y": float(np.diff(np.log(a[-253:])).std() * math.sqrt(252))}


def characteristics(sym, d, F, P, panel_idx):
    d = pd.Timestamp(d)
    out = {"symbol": sym, "date": d}
    s = P.adj(sym)
    out.update(price_feats(s, d))
    pr = panel_row(panel_idx, sym, d)
    mcap = np.nan
    if pr is not None:
        out.update({"sector": pr["sector"], "industry": pr["industry"]})
        if pd.notna(pr["market_cap"]) and s is not None and pd.notna(pr["entry_date"]):
            a0 = s[s.index <= pd.Timestamp(pr["entry_date"])]
            a1 = s[s.index <= d]
            if len(a0) and len(a1):
                mcap = pr["market_cap"] * a1.iloc[-1] / a0.iloc[-1]
    i, g = F.at(sym, d)
    if i is not None:
        r = g.loc[i]
        out["fiscal_end"] = r["fiscal_end"]
        usd = r["currency"] == "USD"
        if pd.isna(mcap) and usd and pd.notna(r["shares"]) and s is not None:
            raw = P.s[sym]["close"]
            fe = r["fiscal_end"]
            c0, a0, a1 = raw[raw.index <= fe], s[s.index <= fe], s[s.index <= d]
            if len(c0) and len(a1):
                mcap = r["shares"] * c0.iloc[-1] * a1.iloc[-1] / a0.iloc[-1]
        rev, op, ni = r["rev"], r["op"], r["ni"]
        out["op_margin"] = op / rev if rev and rev > 0 else np.nan
        out["gross_margin"] = r["gp"] / rev if rev and rev > 0 and pd.notna(r["gp"]) else np.nan
        ic = (r["debt"] if pd.notna(r["debt"]) else 0) + r["equity"] - (r["cash"] if pd.notna(r["cash"]) else 0)
        out["roic"] = op * 0.79 / ic if pd.notna(ic) and ic > 0 and pd.notna(op) else np.nan
        out["loss_maker"] = bool(pd.notna(ni) and ni <= 0)
        if usd and pd.notna(mcap):
            out["pe"] = mcap / ni if pd.notna(ni) and ni > 0 else np.nan
            ev = mcap + (r["debt"] if pd.notna(r["debt"]) else 0) - (r["cash"] if pd.notna(r["cash"]) else 0)
            out["ev_ebit"] = ev / op if pd.notna(op) and op > 0 else np.nan
        j = year_back(g, i, 1)
        if j is not None:
            r1 = g.loc[j]
            out["rev_g1"] = rev / r1["rev"] - 1 if r1["rev"] and r1["rev"] > 0 else np.nan
            if pd.notna(ni) and pd.notna(r1["ni"]) and ni > 0 and r1["ni"] > 0 and r["shares"] and r1["shares"]:
                out["eps_g1"] = (ni / r["shares"]) / (r1["ni"] / r1["shares"]) - 1
        j3 = year_back(g, i, 3)
        if j3 is not None and g.loc[j3, "rev"] and g.loc[j3, "rev"] > 0 and rev and rev > 0:
            out["rev_g3"] = (rev / g.loc[j3, "rev"]) ** (1 / 3) - 1
        nx = g[(g["fiscal_end"] > r["fiscal_end"] + pd.Timedelta(days=300))
               & (g["fiscal_end"] < r["fiscal_end"] + pd.Timedelta(days=430))]
        if not nx.empty and rev and rev > 0:
            out["rev_g_next_realised"] = nx.iloc[0]["rev"] / rev - 1
    out["market_cap"] = mcap
    return out


def build_panel_idx(panel):
    p = panel[["symbol", "year", "entry_date", "sector", "industry", "market_cap", "branch", "status",
               "quality_score", "value_score", "total_score", "quality_passed"]
              + [c for c in panel.columns if c.startswith("q_")]].copy()
    p["sym"] = p["symbol"].str[:-3]
    p["ed"] = pd.to_datetime(p["entry_date"]).fillna(pd.to_datetime(p["year"].astype(str) + "-05-01"))
    return {s: g.sort_values("ed") for s, g in p.groupby("sym")}


def panel_row(idx, sym, d):
    g = idx.get(sym)
    if g is None:
        return None
    k = g[g["ed"] <= pd.Timestamp(d)]
    return None if k.empty else k.iloc[-1]


QLABEL = {"q_1_stability": "earnings stability", "q_2_op_margin": "operating margin",
          "q_3_rotic": "return on tangible capital", "q_4_cash_conversion": "cash conversion",
          "q_5_leverage": "leverage", "q_6_per_share_growth": "per-share growth",
          "q_7_share_count": "share count", "q_8_acquisitions": "acquisitions",
          "q_9_pricing_or_turnover": "pricing power / turnover",
          "q_C1_cycle_profitability": "through-cycle profitability", "q_C2_cycle_roic": "through-cycle ROIC",
          "q_C3_low_cost": "low-cost producer", "q_C4_survive_trough": "survives trough",
          "q_C5_capital_discipline": "capital discipline", "q_B1_earnings_stability": "earnings stability",
          "q_B2_roe": "ROE", "q_B3_roa": "ROA", "q_B4_capital": "capital", "q_B5_book_value_growth": "book value growth",
          "q_B6_share_count": "share count"}


# ----------------------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", default=DEFAULT_SCRATCH)
    ap.add_argument("--refresh", action="store_true", help="re-read picks/positions from Supabase")
    ap.add_argument("--nsim", type=int, default=500, help="placebo portfolios per kind")
    a = ap.parse_args()
    S = Path(a.scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    picks, pos = load_picks(a.refresh, OUT)
    P = Prices(S / "eodus", S / "ap_etf")
    summ = {}

    # ---------------------------------------------------------------- completeness
    book = build_alpha_book(picks, pos)
    ap_dates = pd.to_datetime(book["picked"])
    slots = pd.Series(1, index=ap_dates).groupby(level=0).size()
    by_month = slots.groupby(slots.index.to_period("M")).size()
    months = pd.period_range("2022-07", "2026-12", freq="M")
    gaps = [str(m) for m in months if by_month.get(m, 0) < 2 and m < pd.Period("2026-12", "M")]
    pos_keys = set(zip(pos["picked_date"], pos["symbol"]))
    pk = set(zip(book["picked"], book["symbol"]))
    summ["completeness"] = {
        "alpha_picks": len(book), "pick_dates": int(len(slots)), "picks_on_launch_day": int(slots.iloc[0]),
        "months_with_fewer_than_2_pick_dates": gaps, "in_picks_not_in_positions": sorted(map(list, pk - pos_keys)),
        "in_positions_not_in_picks": sorted(map(list, pos_keys - pk)),
        "positions_rows": len(pos), "closed_rows": int(pos["closed_date"].notna().sum()),
        "current_rows": int(pos["closed_date"].isna().sum()),
        "picks_with_partial_sells": int((book["sells"].apply(len) + book["is_open"].astype(int) > 1).sum()),
        "snapshot": str(pos["snapshot_date"].max())}

    # ---------------------------------------------------------------- prices
    syms = sorted(set(picks["symbol"]))
    P.load(syms + ["SPY"], start="2020-01-01")
    P.load(["QQQ", "RSP"], start="2020-01-01")
    spy_s = P.adj("SPY")
    cal = spy_s[spy_s.index >= "2020-06-01"].index
    END = cal[-1]
    end_i = len(cal) - 1
    spy = spy_s.reindex(cal).values
    bench = {"SPY": spy, "QQQ": P.adj("QQQ").reindex(cal, method="ffill").values,
             "RSP": P.adj("RSP").reindex(cal, method="ffill").values}
    missing = [s for s in syms if P.adj(s) is None]
    summ["missing_prices"] = missing
    ffd = read_ff_daily(S / "ffdaily")
    rf_d = ffd["RF"]
    ffm = read_ff_monthly(S / "longhist" / "ff").join(read_aqr(S / "longhist" / "aqr"), how="left")
    bret = {k: pd.Series(v, index=cal).pct_change() for k, v in bench.items()}

    # ---------------------------------------------------------------- tranches, per pick (b)
    tr = make_tranches(book, cal, P, end_i)
    tr["entry"] = cal[tr["ei"].values]
    tr["exit"] = cal[tr["xi"].values]
    adjc = {s: px_on_cal(P, s, cal) for s in tr["symbol"].unique()}
    tr["ret"] = [adjc[t.symbol][t.xi] / adjc[t.symbol][t.ei] - 1 for t in tr.itertuples()]
    for k, b in bench.items():
        tr[f"ret_{k}"] = [b[t.xi] / b[t.ei] - 1 for t in tr.itertuples()]
    tr["years"] = (tr["exit"] - tr["entry"]).dt.days / 365.25
    tr.to_csv(OUT / "tranches.csv", index=False)

    rows = []
    for i, g in tr.groupby("pick"):
        b = book.loc[i]
        w = g["w"].values
        rr = float((w * g["ret"]).sum())
        rs = float((w * g["ret_SPY"]).sum())
        yrs = float((w * g["years"]).sum())
        a_ = adjc[b["symbol"]]
        ei = int(g["ei"].iloc[0])
        fixed = {}
        for h in (63, 126, 252):
            if ei + h <= end_i:
                fixed[f"exc_{h}d"] = a_[ei + h] / a_[ei] - spy[ei + h] / spy[ei]
                fixed[f"ret_{h}d"] = a_[ei + h] / a_[ei] - 1
        ann = ((1 + rr) ** (1 / yrs) - (1 + rs) ** (1 / yrs)) if yrs >= 0.25 else np.nan
        rows.append({"symbol": b["symbol"], "picked": b["picked"], "cohort": b["picked"][:4],
                     "entry": g["entry"].iloc[0].date(), "last_exit": g["exit"].max().date(),
                     "n_tranches": len(g), "open": bool(b["is_open"]), "delisted": bool(g["delisted"].any()),
                     "years_held": yrs, "ret": rr, "ret_spy": rs, "excess": rr - rs,
                     "ret_qqq": float((w * g["ret_QQQ"]).sum()), "ret_rsp": float((w * g["ret_RSP"]).sum()),
                     "excess_ann": ann, "sector_sa": b["sector_sa"], **fixed})
    pp = pd.DataFrame(rows)

    def dist(x):
        x = x.dropna()
        return {"n": len(x), "mean": x.mean(), "median": x.median(), "hit_rate": (x > 0).mean(),
                "p10": x.quantile(.1), "p90": x.quantile(.9), "t_mean": tstat(x), "max": x.max(), "min": x.min()}
    d_rows = []
    for lab, m in [("all", pp.index == pp.index), ("closed", ~pp["open"]), ("open", pp["open"])]:
        for col in ("excess", "excess_ann", "exc_63d", "exc_126d", "exc_252d"):
            d_rows.append({"group": lab, "measure": col, **dist(pp.loc[m, col])})
    dist_df = pd.DataFrame(d_rows)
    dist_df.to_csv(OUT / "per_pick_distribution.csv", index=False)

    # ---------------------------------------------------------------- (a) and (c)
    A = view_a(tr, cal, P, spy, bench, end_i)
    C, nopen = view_c(tr, cal, P, end_i)
    port_rows = []

    def port_row(name, r, extra=None):
        st = series_stats(r, bret["SPY"], rf_d)
        row = {"portfolio": name, **st}
        for k in ("SPY", "QQQ", "RSP"):
            b = bret[k].reindex(r.index)
            row[f"{k}_cagr"] = series_stats(b.fillna(0), None)["cagr"]
            row[f"excess_vs_{k}"] = row["cagr"] - row[f"{k}_cagr"]
        row["SPY_vol"] = series_stats(bret["SPY"].reindex(r.index).fillna(0))["vol"]
        row["SPY_max_dd"] = series_stats(bret["SPY"].reindex(r.index).fillna(0))["max_dd"]
        row.update(extra or {})
        port_rows.append(row)
        return row
    port_row("(a) equal $ per pick, sells into SPY (time-weighted)", A["twr"],
             {"terminal_wealth": A["terminal"], "invested": A["invested"], "irr": A["irr"],
              **{f"{k}_terminal": v["terminal"] for k, v in A["bench"].items()},
              **{f"{k}_irr": v["irr"] for k, v in A["bench"].items()},
              "pme_SPY": A["terminal"] / A["bench"]["SPY"]["terminal"]})
    port_row("(c) calendar-time EW, monthly reset", C)
    C_daily, _ = view_c(tr, cal, P, end_i, daily_rebal=True)
    port_row("(c') calendar-time EW, daily reset", C_daily)
    # whole pick held to SA's last sell
    trw = make_tranches(book, cal, P, end_i, whole_to_last=True)
    Aw = view_a(trw, cal, P, spy, bench, end_i)
    port_row("(a) check: whole pick held to SA's last sell", Aw["twr"],
             {"terminal_wealth": Aw["terminal"], "irr": Aw["irr"], "SPY_irr": Aw["bench"]["SPY"]["irr"],
              "pme_SPY": Aw["terminal"] / Aw["bench"]["SPY"]["terminal"]})
    # entry timing sensitivity
    timing = []
    for lab, kw in [("previous close (before announcement)", {"prev_close": True}),
                    ("pick-date close (base)", {}), ("+1 session", {"lag": 1}), ("+5 sessions", {"lag": 5}),
                    ("+21 sessions", {"lag": 21})]:
        t2 = make_tranches(book, cal, P, end_i, **kw)
        a2 = view_a(t2, cal, P, spy, bench, end_i)
        c2, _ = view_c(t2, cal, P, end_i)
        sc = series_stats(c2)
        sb = series_stats(bret["SPY"].reindex(c2.index).fillna(0))
        timing.append({"entry": lab, "a_irr": a2["irr"], "a_spy_irr": a2["bench"]["SPY"]["irr"],
                       "a_irr_excess": a2["irr"] - a2["bench"]["SPY"]["irr"],
                       "a_pme": a2["terminal"] / a2["bench"]["SPY"]["terminal"],
                       "c_cagr": sc["cagr"], "c_spy_cagr": sb["cagr"], "c_excess": sc["cagr"] - sb["cagr"]})
    timing = pd.DataFrame(timing)
    timing.to_csv(OUT / "entry_timing.csv", index=False)

    # ---------------------------------------------------------------- regressions
    reg = regress(C, ffd, ffm, "(c) calendar-time EW")
    reg += regress(A["twr"], ffd, ffm, "(a) equal $ per pick TWR")

    # ---------------------------------------------------------------- concentration
    contrib = pd.Series(A["contrib"]).sort_values(ascending=False)
    cdf = contrib.rename("excess_wealth_vs_spy").to_frame()
    cdf["share_of_total"] = cdf["excess_wealth_vs_spy"] / contrib.sum()
    cdf["n_picks"] = tr.groupby("symbol")["pick"].nunique().reindex(cdf.index)
    cdf.index.name = "symbol"
    cdf.to_csv(OUT / "contribution_by_ticker.csv")
    lo = []
    for k in (0, 1, 3, 5, 10):
        ex = tuple(contrib.index[:k])
        ak = view_a(tr, cal, P, spy, bench, end_i, exclude=ex)
        ck, _ = view_c(tr, cal, P, end_i, exclude=ex)
        sc = series_stats(ck)
        sb = series_stats(bret["SPY"].reindex(ck.index).fillna(0))
        rk = [x for x in regress(ck, ffd, ffm, "") if x["freq"] == "daily" and x["model"] == "FF5+UMD"][0]
        ppk = pp[~pp["symbol"].isin(ex)]
        lo.append({"left_out": k, "tickers": " ".join(ex), "a_irr": ak["irr"], "a_spy_irr": ak["bench"]["SPY"]["irr"],
                   "a_irr_excess": ak["irr"] - ak["bench"]["SPY"]["irr"],
                   "a_pme": ak["terminal"] / ak["bench"]["SPY"]["terminal"],
                   "c_cagr": sc["cagr"], "c_excess_vs_spy": sc["cagr"] - sb["cagr"],
                   "c_ff5umd_alpha": rk["alpha_ann"], "c_ff5umd_t": rk["alpha_t"],
                   "pick_excess_mean": ppk["excess"].mean(), "pick_excess_median": ppk["excess"].median(),
                   "pick_exc252_mean": ppk["exc_252d"].mean(), "pick_exc252_median": ppk["exc_252d"].median()})
    lo = pd.DataFrame(lo)
    lo.to_csv(OUT / "leave_top_k_out.csv", index=False)
    for k in (1, 3, 5, 10):
        ex = tuple(contrib.index[:k])
        ck, _ = view_c(tr, cal, P, end_i, exclude=ex)
        reg += [dict(x, portfolio=f"(c) without top {k}") for x in regress(ck, ffd, ffm, "")
                if x["model"] in ("CAPM", "FF5+UMD", "FF5+UMD+QMJ+BAB")]

    # ---------------------------------------------------------------- placebo
    panel = pd.read_parquet(S / "screen_bt" / "panel.parquet")
    sims, actual_c, decs, n_bad = placebo(book, tr, cal, P, panel, end_i, nsim=a.nsim)
    sims.to_csv(OUT / "placebo_sims.csv.gz", index=False, compression="gzip")
    spy_c = series_stats(bret["SPY"].reindex(C.index).fillna(0))["cagr"]
    pl = []
    for kind, g in sims.groupby("kind"):
        pl.append({"placebo": kind, "nsim": len(g), "actual_cagr": actual_c, "spy_cagr": spy_c,
                   "placebo_median": g["cagr"].median(), "placebo_p5": g["cagr"].quantile(.05),
                   "placebo_p95": g["cagr"].quantile(.95), "share_placebo_above_actual": (g["cagr"] >= actual_c).mean(),
                   "placebo_median_minus_spy": g["cagr"].median() - spy_c})
    pl = pd.DataFrame(pl)
    pl.to_csv(OUT / "placebo.csv", index=False)
    dd_ = pd.Series([d for d in decs if d is not None])
    summ["placebo_excluded_bad_price_series"] = n_bad
    summ["pick_momentum_deciles"] = dd_.value_counts().sort_index().to_dict()

    # ---------------------------------------------------------------- cohorts, years, decay
    coh = []
    for y, g in pp.groupby("cohort"):
        sub = tr[tr["pick"].isin(book.index[book["picked"].str[:4] == y])]
        ay = view_a(sub, cal, P, spy, bench, end_i)
        coh.append({"cohort": y, "n": len(g), "still_open": int(g["open"].sum()),
                    "excess_mean": g["excess"].mean(), "excess_median": g["excess"].median(),
                    "hit_rate": (g["excess"] > 0).mean(), "excess_ann_median": g["excess_ann"].median(),
                    "exc_126d_mean": g["exc_126d"].mean(), "exc_126d_median": g["exc_126d"].median(),
                    "exc_252d_mean": g["exc_252d"].mean(), "exc_252d_median": g["exc_252d"].median(),
                    "exc_252d_n": g["exc_252d"].notna().sum(),
                    "irr": ay["irr"], "spy_irr": ay["bench"]["SPY"]["irr"],
                    "pme_spy": ay["terminal"] / ay["bench"]["SPY"]["terminal"]})
    coh = pd.DataFrame(coh)
    coh.to_csv(OUT / "cohorts.csv", index=False)
    decay = []
    for lab, ys in [("2022-23 picks", ("2022", "2023")), ("2024-25 picks", ("2024", "2025")), ("2026 picks", ("2026",))]:
        g = pp[pp["cohort"].isin(ys)]
        for h in ("exc_63d", "exc_126d", "exc_252d"):
            x = g[h].dropna()
            decay.append({"group": lab, "horizon": h, "n": len(x), "mean": x.mean(), "median": x.median(),
                          "hit_rate": (x > 0).mean(), "t_mean": tstat(x)})
    decay = pd.DataFrame(decay)
    decay.to_csv(OUT / "decay.csv", index=False)
    # calendar-year returns
    cy = []
    series = {"(a) TWR": A["twr"], "(c) EW": C, "SPY": bret["SPY"], "QQQ": bret["QQQ"], "RSP": bret["RSP"]}
    for y in range(2022, 2027):
        row = {"year": y}
        for k, r in series.items():
            r = r[(r.index.year == y) & (r.index >= C.index[0])].dropna()
            nav = (1 + r).cumprod()
            row[k] = nav.iloc[-1] - 1
            row[f"{k} max_dd"] = float((nav / nav.cummax().clip(lower=1) - 1).min())
        cy.append(row)
    cy = pd.DataFrame(cy)
    cy.to_csv(OUT / "calendar_years.csv", index=False)
    # 2022 drawdown detail: worst peak-to-trough of (c) inside 2022-07..2023-06 vs SPY
    w22 = C[(C.index >= "2022-07-01") & (C.index <= "2023-06-30")]
    nav = (1 + w22).cumprod()
    dd = nav / nav.cummax() - 1
    trough = dd.idxmin()
    peak = nav[:trough].idxmax()
    spyw = bret["SPY"].reindex(w22.index).fillna(0)
    sn = (1 + spyw).cumprod()
    summ["drawdown_2022"] = {"peak": str(peak.date()), "trough": str(trough.date()), "c_dd": float(dd.min()),
                             "spy_same_window": float(sn[trough] / sn[peak] - 1),
                             "spy_max_dd_window": float((sn / sn.cummax() - 1).min()),
                             "c_2022H2": float(nav[nav.index <= "2022-12-31"].iloc[-1] - 1),
                             "spy_2022H2": float(sn[sn.index <= "2022-12-31"].iloc[-1] - 1),
                             "energy_share_2022_picks": float((pp[pp["cohort"] == "2022"]["sector_sa"].isin(["Energy", "Materials"])).mean())}
    # sector mix of the open book through time is visible in tranches.csv

    # ---------------------------------------------------------------- event study (existing file)
    ev = pd.read_csv(ROOT / "data" / "steve_cress" / "event_study.csv")
    ev = ev[ev["source"] == "Alpha Picks"]
    evs = ev[ev["field"].isin(["open", "close"])].groupby(["day", "field"])["abnormal_vs_spy"].agg(
        ["count", "mean", "median", lambda x: (x > 0).mean()]).rename(columns={"<lambda_0>": "share_pos"}).reset_index()
    evs.to_csv(OUT / "announcement_reaction.csv", index=False)

    # ---------------------------------------------------------------- SA stated returns vs ours
    rawc = {s: P.s[s]["close"].reindex(cal, method="ffill").values for s in tr["symbol"].unique()}
    snap = cal_index(cal, pos["snapshot_date"].max(), after=True) - 1
    cmp_rows = []
    for _, r in pos.iterrows():
        s = r["symbol"]
        if s not in adjc:
            continue
        ei = cal_index(cal, r["picked_date"])
        xi = cal_index(cal, r["closed_date"]) if pd.notna(r["closed_date"]) else snap
        row = {"symbol": s, "picked": r["picked_date"], "closed": r["closed_date"], "sa_return": r["reported_return_pct"] / 100}
        for lab, e in (("prev_close", ei - 1), ("pick_close", ei)):
            tr_ = adjc[s][xi] / adjc[s][e] - 1
            pr_ = rawc[s][xi] / rawc[s][e] - 1
            split = abs(math.log((1 + pr_) / (1 + tr_))) > 0.25
            row[f"tr_{lab}"] = tr_
            row[f"pr_{lab}"] = np.nan if split else pr_
        cmp_rows.append(row)
    cmp_ = pd.DataFrame(cmp_rows)
    for c in ("tr_prev_close", "tr_pick_close", "pr_prev_close", "pr_pick_close"):
        cmp_[f"diff_{c}"] = cmp_[c] - cmp_["sa_return"]
    cmp_.to_csv(OUT / "sa_stated_vs_ours.csv", index=False)
    summ["sa_vs_ours"] = {c: {"median_abs_diff": float(cmp_[f"diff_{c}"].abs().median()),
                              "mean_diff": float(cmp_[f"diff_{c}"].mean()),
                              "share_within_2pp": float((cmp_[f"diff_{c}"].abs() < 0.02).mean())}
                          for c in ("tr_prev_close", "tr_pick_close", "pr_prev_close", "pr_pick_close")}
    big = cmp_.assign(d=cmp_["diff_tr_pick_close"].abs()).sort_values("d", ascending=False).head(8)
    summ["sa_vs_ours_largest"] = big[["symbol", "picked", "closed", "sa_return", "tr_pick_close", "pr_prev_close"]].to_dict("records")
    # SA-style headline: average of SA's stated returns vs ours
    summ["sa_stated_mean_return"] = float(cmp_["sa_return"].mean())

    # ---------------------------------------------------------------- Annual / H2 Top 10
    tl = picks[picks["source"] != "Alpha Picks"].copy()
    tl_rows = []
    for _, r in tl.iterrows():
        s = r["symbol"]
        if P.adj(s) is None:
            continue
        a_ = px_on_cal(P, s, cal)
        hm = str(r["published_time"])[:5]
        ei = cal_index(cal, r["published_date"], after=hm >= "16:00")
        yr = int(str(r["list_id"])[:4])
        xi = min(int(cal.searchsorted(pd.Timestamp(f"{yr}-12-31"), side="right")) - 1, end_i)
        li = int(cal.searchsorted(P.adj(s).index[-1], side="right")) - 1
        xi_eff = min(xi, li)
        ret = a_[xi_eff] / a_[ei] - 1
        if xi_eff < xi:   # delisted inside the year: cash into SPY
            ret = (1 + ret) * spy[xi] / spy[xi_eff] - 1
        row = {"source": r["source"], "list": r["list_id"], "symbol": s, "entry": cal[ei].date(), "exit": cal[xi].date(),
               "ret": ret}
        for k, b in bench.items():
            row[f"ret_{k}"] = b[xi] / b[ei] - 1
        row["excess"] = ret - row["ret_SPY"]
        tl_rows.append(row)
    tl_df = pd.DataFrame(tl_rows)
    tl_df.to_csv(OUT / "top10_per_pick.csv", index=False)
    lists = tl_df.groupby(["source", "list"]).agg(n=("ret", "size"), ew_ret=("ret", "mean"), spy=("ret_SPY", "first"),
                                                  qqq=("ret_QQQ", "first"), rsp=("ret_RSP", "first"),
                                                  entry=("entry", "first"), exit=("exit", "first"),
                                                  median_excess=("excess", "median"),
                                                  hit=("excess", lambda x: (x > 0).mean())).reset_index()
    lists["excess_vs_spy"] = lists["ew_ret"] - lists["spy"]
    lists.to_csv(OUT / "top10_lists.csv", index=False)
    # chained: hold the list EW (buy and hold) from publication to year end, SPY otherwise
    chain = []
    for src in ("Annual Top 10", "H2 Top 10"):
        r = bret["SPY"].copy()
        for (s_, l), g in tl_df[tl_df["source"] == src].groupby(["source", "list"]):
            ei = cal_index(cal, g["entry"].iloc[0])
            xi = cal_index(cal, g["exit"].iloc[0])
            vals = np.zeros(xi - ei + 1)
            for s in g["symbol"]:
                a_ = px_on_cal(P, s, cal)
                vals += a_[ei:xi + 1] / a_[ei]
            v = pd.Series(vals / len(g), index=cal[ei:xi + 1])
            r.loc[v.index[1:]] = v.pct_change().dropna().values
        start = cal[cal_index(cal, tl_df[tl_df["source"] == src]["entry"].min())]
        r = r[r.index > start]
        st = series_stats(r, bret["SPY"], rf_d)
        sb = series_stats(bret["SPY"].reindex(r.index).fillna(0))
        row = {"portfolio": f"{src}: list EW from publication to year end, SPY otherwise", **st,
               "SPY_vol": sb["vol"], "SPY_max_dd": sb["max_dd"]}
        for k in ("SPY", "QQQ", "RSP"):
            row[f"{k}_cagr"] = series_stats(bret[k].reindex(r.index).fillna(0))["cagr"]
            row[f"excess_vs_{k}"] = row["cagr"] - row[f"{k}_cagr"]
        port_rows.append(row)
        reg += [dict(x, portfolio=src) for x in regress(r, ffd, ffm, src) if x["model"] in ("CAPM", "FF5+UMD")]
        chain.append(row)
    pd.DataFrame(reg).to_csv(OUT / "factor_regressions.csv", index=False)
    ports = pd.DataFrame(port_rows)
    ports.to_csv(OUT / "portfolios.csv", index=False)
    pp.to_csv(OUT / "per_pick.csv", index=False)
    summ["top10_per_pick"] = {src: dist(g["excess"]) for src, g in tl_df.groupby("source")}

    # ---------------------------------------------------------------- Part 2: Buffett
    pidx = build_panel_idx(panel)
    F = Fundamentals(S / "apv" / "clean_yearly.parquet", S / "pm" / "fund_yearly.parquet")
    rfp = pd.read_parquet(S / "return_factors_panel.parquet")
    rfp["avail"] = pd.to_datetime(rfp["fiscal_end"]) + pd.Timedelta(days=120)
    rfidx = {s: g.sort_values("avail") for s, g in rfp.groupby("symbol")}

    sc_rows = []
    for i, b in book.iterrows():
        d = pd.Timestamp(b["picked"])
        r = panel_row(pidx, b["symbol"], d)
        row = {"symbol": b["symbol"], "picked": b["picked"]}
        if r is not None:
            qcols = [c for c in r.index if c.startswith("q_") and pd.notna(r[c])]
            failed = [QLABEL.get(c, c) for c in qcols if r[c] < 0.5]
            row.update({"panel_year": int(r["year"]), "branch": r["branch"], "status": r["status"],
                        "quality": r["quality_score"], "value": r["value_score"], "total": r["total_score"],
                        "criteria_passed": r["quality_passed"], "criteria_scored": len(qcols),
                        "failed_criteria": "; ".join(failed)})
        g = rfidx.get(b["symbol"])
        if g is not None:
            k = g[g["avail"] <= d]
            if not k.empty:
                row.update({"rf_composite": k.iloc[-1]["composite"], "rf_allpass": bool(k.iloc[-1]["allpass"]),
                            "rf_gate": bool(k.iloc[-1]["gate"])})
        sc_rows.append(row)
    sc = pd.DataFrame(sc_rows)
    sc = sc.merge(pp[["symbol", "picked", "excess", "excess_ann", "exc_252d", "exc_126d", "open", "years_held"]],
                  on=["symbol", "picked"], how="left")

    def grp(r):
        if pd.isna(r.get("quality")):
            return "not scorable"
        return "quality >= 7" if r["quality"] >= 7 else "quality < 7"
    sc["buffett_group"] = sc.apply(grp, axis=1)
    sc["q7_v05"] = (sc["quality"] >= 7) & (sc["value"] >= 0.5)
    # T1
    t1 = []
    for lab, m in [("quality >= 7", sc["buffett_group"] == "quality >= 7"),
                   ("quality < 7", sc["buffett_group"] == "quality < 7"),
                   ("not scorable", sc["buffett_group"] == "not scorable"),
                   ("secondary: quality >= 7 & value >= 0.5", sc["q7_v05"]),
                   ("all", sc.index == sc.index)]:
        g = sc[m]
        keys = set(zip(g["symbol"], g["picked"]))
        sel = [i for i, b in book.iterrows() if (b["symbol"], b["picked"]) in keys]
        sub = tr[tr["pick"].isin(sel)]
        row = {"group": lab, "n": len(g), "excess_mean": g["excess"].mean(), "excess_median": g["excess"].median(),
               "excess_ann_median": g["excess_ann"].median(), "exc_252d_mean": g["exc_252d"].mean(),
               "exc_252d_median": g["exc_252d"].median(), "exc_252d_n": g["exc_252d"].notna().sum(),
               "hit_rate": (g["excess"] > 0).mean()}
        if len(sub):
            cg, _ = view_c(sub, cal, P, end_i)
            sb = series_stats(bret["SPY"].reindex(cg.index).fillna(0))
            row.update({"c_cagr": series_stats(cg)["cagr"], "c_spy_cagr": sb["cagr"],
                        "c_excess": series_stats(cg)["cagr"] - sb["cagr"], "c_start": str(cg.index[0].date())})
            ag = view_a(sub, cal, P, spy, bench, end_i)
            row.update({"a_irr": ag["irr"], "a_spy_irr": ag["bench"]["SPY"]["irr"],
                        "a_pme": ag["terminal"] / ag["bench"]["SPY"]["terminal"]})
        t1.append(row)
    t1 = pd.DataFrame(t1)
    a_ = sc[sc["buffett_group"] == "quality >= 7"]
    b_ = sc[sc["buffett_group"] == "quality < 7"]
    summ["T1"] = {"welch_t_excess_ann": welch_t(a_["excess_ann"], b_["excess_ann"]),
                  "welch_t_exc_252d": welch_t(a_["exc_252d"], b_["exc_252d"]),
                  "spearman_quality_excess_ann": spearman(sc["quality"], sc["excess_ann"]),
                  "spearman_quality_exc_252d": spearman(sc["quality"], sc["exc_252d"]),
                  "spearman_rfcomposite_exc_252d": spearman(sc.get("rf_composite"), sc["exc_252d"]),
                  "spearman_value_exc_252d": spearman(sc["value"], sc["exc_252d"])}
    t1.to_csv(OUT / "T1_buffett_filter_on_alpha_picks.csv", index=False)

    # characteristics
    fb = pd.read_csv(ROOT / "data" / "buffett_pit" / "first_buys.csv")
    fb = fb[fb["symbol"].notna()].copy()
    fb["sym"] = fb["symbol"].str.replace(".US", "", regex=False)
    mk = panel[(panel["year"] >= 2022) & panel["status"].isin(["ok", "ok_non_usd"]) & (panel["market_cap"] >= 3e8)].copy()
    mk["sym"] = mk["symbol"].str[:-3]
    allsyms = set(book["symbol"]) | set(tl["symbol"]) | set(fb["sym"]) | set(mk["sym"])
    P.load(sorted(allsyms), start="1996-01-01")
    ch = []
    for _, b in book.iterrows():
        ch.append({"group": "Alpha Picks", **characteristics(b["symbol"], b["picked"], F, P, pidx)})
    for _, r in tl.iterrows():
        ch.append({"group": r["source"], **characteristics(r["symbol"], r["published_date"], F, P, pidx)})
    for _, r in fb.iterrows():
        g = "Buffett first buys 2012+" if r["period"] >= "2012" else "Buffett first buys before 2012"
        c = characteristics(r["sym"], r["period"], F, P, pidx)
        if pd.isna(c.get("market_cap")):
            c["market_cap"] = r["market_cap"]
        ch.append({"group": g, "buffett_quality": r["quality_score"], **c})
    for _, r in mk.iterrows():
        ch.append({"group": "Market (>= $300m, 30 Apr 2022-26)", **characteristics(r["sym"], r["entry_date"], F, P, pidx)})
    ch = pd.DataFrame(ch)
    ch[~ch["group"].str.startswith("Market")].to_csv(OUT / "characteristics_rows.csv", index=False)
    feats = ["market_cap", "pe", "ev_ebit", "rev_g1", "rev_g3", "eps_g1", "rev_g_next_realised", "op_margin",
             "gross_margin", "roic", "mom_12_1", "vol_1y"]
    order = ["Alpha Picks", "Annual Top 10", "H2 Top 10", "Buffett first buys 2012+", "Buffett first buys before 2012",
             "Market (>= $300m, 30 Apr 2022-26)"]
    cs = []
    for gname in order:
        g = ch[ch["group"] == gname]
        row = {"group": gname, "n": len(g), "loss_maker_share": g["loss_maker"].astype(float).mean()}
        for f in feats:
            row[f"{f}_median"] = g[f].median()
            row[f"{f}_n"] = g[f].notna().sum()
        row["mom_12_1_share_top_third_vs_market"] = np.nan
        cs.append(row)
    cs = pd.DataFrame(cs)
    # momentum percentile of each pick within the market cross-section of the nearest 30 April
    mm = ch[ch["group"].str.startswith("Market")].copy()
    mm["yr"] = pd.to_datetime(mm["date"]).dt.year
    def mom_pct(row):
        x = mm[mm["yr"] == min(max(pd.Timestamp(row["date"]).year, 2022), 2026)]["mom_12_1"].dropna()
        return (x < row["mom_12_1"]).mean() if pd.notna(row["mom_12_1"]) and len(x) else np.nan
    for gname in order[:5]:
        g = ch[ch["group"] == gname]
        if gname.startswith("Buffett"):
            continue
        pc = g.apply(mom_pct, axis=1)
        cs.loc[cs["group"] == gname, "mom_12_1_share_top_third_vs_market"] = (pc >= 2 / 3).mean()
        cs.loc[cs["group"] == gname, "mom_12_1_pctile_median"] = pc.median()
    cs.to_csv(OUT / "characteristics_summary.csv", index=False)
    # sectors
    sec = ch[ch["group"].isin(order)].groupby(["group", "sector"]).size().unstack(0).fillna(0)
    sec = (sec / sec.sum()).round(3)[[o for o in order if o in sec.columns]]
    sec = sec[sec.max(axis=1) > 0]
    sec.to_csv(OUT / "sectors.csv")
    # holding period and turnover
    eps_ = pd.read_csv(ROOT / "data" / "buffett_pit" / "holding_episodes.csv")
    closed = pp[~pp["open"]]
    yrs_span = (END - pd.Timestamp("2022-07-01")).days / 365.25
    avg_open = nopen[nopen.index >= "2022-07-05"].mean()
    hold = {"alpha_picks_closed_median_years": closed["years_held"].median(),
            "alpha_picks_closed_mean_years": closed["years_held"].mean(),
            "alpha_picks_share_still_open": pp["open"].mean(),
            "alpha_picks_open_median_years_so_far": pp.loc[pp["open"], "years_held"].median(),
            "alpha_picks_avg_open_positions": avg_open,
            "alpha_picks_full_exits_per_year": (~pp["open"]).sum() / yrs_span,
            "alpha_picks_turnover_per_year": ((~pp["open"]).sum() / yrs_span) / avg_open,
            "buffett_episodes": len(eps_), "buffett_median_years": eps_["yrs"].median(),
            "buffett_share_still_held": (eps_["sold"].astype(str) == "held").mean()}
    summ["holding"] = hold
    sc.to_csv(OUT / "buffett_scores_per_pick.csv", index=False)

    # T2: momentum on the Buffett pool (panel 2012-2025)
    pn = panel[(panel["year"] >= 2012) & (panel["year"] <= 2025) & (panel["status"] == "ok")
               & panel["branch"].isin(["general", "cyclical"]) & (panel["market_cap"] >= 1e9)].copy()
    pn["sym"] = pn["symbol"].str[:-3]
    pn["r1"] = pn["tsr_1"].where(pn["tsr_1"].notna(), pn["ret_to_delist_1"])
    pn = pn[pn["r1"].notna() & pn["spy_1"].notna() & pn["entry_date"].notna()]
    P.load(sorted(set(pn["sym"])), start="2010-01-01")
    pn["mom"] = [price_feats(P.adj(s), pd.Timestamp(d)).get("mom_12_1", np.nan) for s, d in zip(pn["sym"], pn["entry_date"])]
    pn = pn[pn["mom"].notna()]
    t2y = []
    for y, g in pn.groupby("year"):
        row = {"year": y}
        for lab, pool in (("quality7", g[g["quality_score"] >= 7]), ("all_1bn", g)):
            cut = pool["mom"].quantile(2 / 3)
            top = pool[pool["mom"] >= cut]
            bot = pool[pool["mom"] <= pool["mom"].quantile(1 / 3)]
            row[f"{lab}_n"] = len(pool)
            row[f"{lab}_pool_exc"] = (pool["r1"] - pool["spy_1"]).mean()
            row[f"{lab}_top_exc"] = (top["r1"] - top["spy_1"]).mean()
            row[f"{lab}_bottom_exc"] = (bot["r1"] - bot["spy_1"]).mean()
            row[f"{lab}_top_minus_pool"] = row[f"{lab}_top_exc"] - row[f"{lab}_pool_exc"]
        t2y.append(row)
    t2y = pd.DataFrame(t2y)
    t2y.to_csv(OUT / "T2_momentum_on_buffett_pool_by_year.csv", index=False)
    t2 = []
    for lab in ("quality7", "all_1bn"):
        for col in ("pool_exc", "top_exc", "bottom_exc", "top_minus_pool"):
            x = t2y[f"{lab}_{col}"]
            for per, m in (("2012-2025", t2y["year"] >= 2012), ("2012-2018", t2y["year"] <= 2018),
                           ("2019-2025", t2y["year"] >= 2019)):
                t2.append({"pool": lab, "measure": col, "period": per, "mean": x[m].mean(), "t": tstat(x[m]),
                           "years_positive": int((x[m] > 0).sum()), "years": int(m.sum())})
    t2 = pd.DataFrame(t2)
    t2.to_csv(OUT / "T2_momentum_on_buffett_pool.csv", index=False)

    # ---------------------------------------------------------------- summary + report
    summ.update({
        "end": str(END.date()),
        "portfolios": ports.to_dict("records"),
        "per_pick": dist_df.to_dict("records"),
        "timing": timing.to_dict("records"),
        "leave_out": lo.to_dict("records"),
        "cohorts": coh.to_dict("records"),
        "decay": decay.to_dict("records"),
        "calendar_years": cy.to_dict("records"),
        "regressions": pd.DataFrame(reg).to_dict("records"),
        "contrib_top10": cdf.head(10).reset_index().to_dict("records"),
        "contrib_total": float(contrib.sum()),
        "announcement": evs.to_dict("records"),
        "top10_lists": lists.to_dict("records"),
        "T1": {**summ.get("T1", {}), "table": t1.to_dict("records")},
        "T2": t2.to_dict("records"),
        "placebo": pl.to_dict("records"),
        "sectors": sec.reset_index().to_dict("records"),
        "characteristics": cs.to_dict("records"),
        "buffett_scores": {"n": len(sc), "groups": sc["buffett_group"].value_counts().to_dict(),
                           "quality_median": float(sc["quality"].median()),
                           "value_median": float(sc["value"].median()),
                           "value_zero_share": float((sc["value"] == 0).mean()),
                           "rf_allpass_share": float(sc["rf_allpass"].mean()) if "rf_allpass" in sc else None},
    })
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1, default=lambda o: None if (isinstance(o, float) and math.isnan(o)) else str(o)))
    write_report(summ, sc, cdf, OUT)
    print("done", OUT)


# ----------------------------------------------------------------------------- report


def write_report(s, sc, cdf, out):
    if "render" in globals():
        (out / "report_zh.md").write_text(globals()["render"](s, sc, cdf))



# ----------------------------------------------------------------------------- report text (Chinese)


def _p(x, sign=False, d=1):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%"


def _f(x, d=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x:.{d}f}"


def _tbl(rows, cols, heads):
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for r in rows:
        out.append("| " + " | ".join(c(r) if callable(c) else str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


def render(s, sc, cdf):
    A = [r for r in s["portfolios"] if r["portfolio"].startswith("(a) equal")][0]
    C = [r for r in s["portfolios"] if r["portfolio"].startswith("(c) calendar")][0]
    check = [r for r in s["portfolios"] if "check" in r["portfolio"]][0]
    ann = [r for r in s["portfolios"] if r["portfolio"].startswith("Annual")][0]
    h2 = [r for r in s["portfolios"] if r["portfolio"].startswith("H2")][0]
    reg = pd.DataFrame(s["regressions"])
    def rg(pf, fq, m):
        x = reg[(reg["portfolio"] == pf) & (reg["freq"] == fq) & (reg["model"] == m)]
        return x.iloc[0] if len(x) else None
    c_ff5d = rg("(c) calendar-time EW", "daily", "FF5+UMD")
    c_ff5m = rg("(c) calendar-time EW", "monthly", "FF5+UMD")
    c_capd = rg("(c) calendar-time EW", "daily", "CAPM")
    lo = {r["left_out"]: r for r in s["leave_out"]}
    pl = {r["placebo"]: r for r in s["placebo"]}
    pp = {(r["group"], r["measure"]): r for r in s["per_pick"]}
    tim = {r["entry"]: r for r in s["timing"]}
    coh = s["cohorts"]
    dec = {(r["group"], r["horizon"]): r for r in s["decay"]}
    cs = {r["group"]: r for r in s["characteristics"]}
    t1 = {r["group"]: r for r in s["T1"]["table"]}
    t2 = {(r["pool"], r["measure"], r["period"]): r for r in s["T2"]}
    hd = s["holding"]
    comp = s["completeness"]
    top5 = cdf.head(5)
    top5_share = top5["share_of_total"].sum()
    ev = {(r["day"], r["field"]): r for r in s["announcement"]}
    dd = s["drawdown_2022"]
    sv = s["sa_vs_ours"]
    L = []
    w = L.append
    w("# Seeking Alpha「Alpha Picks」超额收益核验,以及与巴菲特选股逻辑的比较")
    w("")
    w(f"脚本:`scripts/alpha_picks_verify.py`(设计和预先固定的检验写在文档字符串里)。价格数据截至 {s['end']};"
      f"SA 持仓表快照 {comp['snapshot']}。所有收益均为含股息的总收益(EODHD 复权收盘价)。")
    w("")
    w("## 结论(先说答案)")
    w("")
    w(f"1. **按读者实际能成交的方式复现,Alpha Picks 确实大幅跑赢了 SPY。** 2022-07 起,每只推荐等额买入、按 SA 的卖出日"
      f"卖出、闲钱放 SPY(口径 a):时间加权年化 {_p(A['cagr'])},同期 SPY {_p(A['SPY_cagr'])}、QQQ {_p(A['QQQ_cagr'])}、"
      f"等权标普 RSP {_p(A['RSP_cagr'])};资金加权 IRR {_p(A['irr'])} vs 同日同额买 SPY {_p(A['SPY_irr'])}"
      f"(QQQ {_p(A['QQQ_irr'])},RSP {_p(A['RSP_irr'])}),期末财富是 SPY 方案的 {_f(A['pme_SPY'])} 倍。"
      f"日历时间等权组合(口径 c)年化 {_p(C['cagr'])} vs SPY {_p(C['SPY_cagr'])}。")
    w(f"2. **但代价是高波动、高贝塔:** 波动率 {_p(C['vol'])}(SPY {_p(C['SPY_vol'])}),贝塔 {_f(C['beta'])},"
      f"最大回撤 {_p(C['max_dd'])}(SPY {_p(C['SPY_max_dd'])})。")
    w(f"3. **超额主要是动量暴露,扣掉动量后的 alpha 不稳健。** 日度 FF5+动量回归:动量载荷 {_f(c_ff5d['b_UMD'])}"
      f"(t {_f(c_ff5d['t_UMD'], 1)}),alpha {_p(c_ff5d['alpha_ann'])}/年,t = {_f(c_ff5d['alpha_t'])}(不显著);"
      f"月度同一模型 alpha {_p(c_ff5m['alpha_ann'])}/年,t = {_f(c_ff5m['alpha_t'])},但只有 {int(c_ff5m['n'])} 个月。"
      f"{comp['alpha_picks']} 只推荐里 {s['pick_momentum_deciles'].get(9, 0)} 只在推荐日处于全市场 12-1 月动量最高的 10%。")
    w(f"4. **高度集中:** 超额财富的 {_p(top5_share, d=0)} 来自 5 个代码({', '.join(top5.index)})。剔除贡献最大的 3 个代码后,"
      f"口径 c 超额降到 {_p(lo[3]['c_excess_vs_spy'], True)}/年(日度 FF5+UMD alpha t {_f(lo[3]['c_ff5umd_t'])});剔除前 5 个后"
      f" {_p(lo[5]['c_excess_vs_spy'], True)}/年(t {_f(lo[5]['c_ff5umd_t'])});剔除前 10 个后 {_p(lo[10]['c_excess_vs_spy'], True)}/年。"
      f"单只推荐的超额中位数为 {_p(pp[('all', 'excess')]['median'], True)}(均值 {_p(pp[('all', 'excess')]['mean'], True)}),"
      f"跑赢 SPY 的比例只有 {_p(pp[('all', 'excess')]['hit_rate'], d=0)}。")
    w(f"5. **但它不只是「买动量股」。** 安慰剂检验:在每个推荐日把推荐股换成同一动量十分位(市值 ≥ 5 亿美元)的随机股票,"
      f"进出场日期完全相同,{pl['momentum-matched']['nsim']} 次模拟的年化中位数 {_p(pl['momentum-matched']['placebo_median'])}"
      f"(5%-95%:{_p(pl['momentum-matched']['placebo_p5'])} 至 {_p(pl['momentum-matched']['placebo_p95'])}),"
      f"实际 {_p(pl['momentum-matched']['actual_cagr'])};只有 {_p(pl['momentum-matched']['share_placebo_above_actual'])} 的模拟达到实际值。"
      f"也就是说 SA 在高动量股里挑中了极少数超级赢家(APP、CLS、SMCI、POWL、MOD),这既可能是 EPS 修正/成长评分的真实信息,"
      f"也可能是 4.4 年里的运气;样本太短,两者无法可靠区分。")
    w(f"6. **衰减与近期表现:** 2026 年推荐(共 {[c for c in coh if c['cohort'] == '2026'][0]['n']} 只)目前大幅落后:"
      f"126 个交易日超额均值 {_p(dec[('2026 picks', 'exc_126d')]['mean'], True)}(t {_f(dec[('2026 picks', 'exc_126d')]['t_mean'])}),"
      f"2026 年组合 {_p([r for r in s['calendar_years'] if r['year'] == 2026][0]['(c) EW'], True)} vs SPY "
      f"{_p([r for r in s['calendar_years'] if r['year'] == 2026][0]['SPY'], True)}。2022-23 与 2024-25 两批在 1 年期超额上相近"
      f"(均值 {_p(dec[('2022-23 picks', 'exc_252d')]['mean'], True)} vs {_p(dec[('2024-25 picks', 'exc_252d')]['mean'], True)}),"
      f"没有明显衰减,但 2026 的反转说明这类策略会有很深的阶段性回撤。")
    w(f"7. **年度 Top 10 文章表现最好,H2 Top 10 不行。** 年度清单(5 份)从发布日持有到年底、其余时间 SPY:年化 {_p(ann['cagr'])}"
      f" vs SPY {_p(ann['SPY_cagr'])}(其中 2024 清单 +128%,含 APP、CLS、MOD);H2 清单(4 份)年化 {_p(h2['cagr'])} vs SPY {_p(h2['SPY_cagr'])}。")
    w(f"8. **与巴菲特逻辑几乎正交。** Alpha Picks 在推荐日的巴菲特质量分中位数 {_f(s['buffett_scores']['quality_median'])}/9,"
      f"{_p(s['buffett_scores']['value_zero_share'], d=0)} 的价值分为 0;只有 {s['buffett_scores']['groups'].get('quality >= 7', 0)} 只"
      f"达到质量 ≥ 7(我们筛选的门槛)。贡献最大的 5 个代码里只有 CLS 通过(两次推荐 7.6 / 7.3,"
      f"仍因营业利润率低扣分);APP 上市年限不够无法评分,SMCI、POWL、MOD 未通过。通过与未通过巴菲特质量筛选的推荐,1 年超额中位数分别 {_p(t1['quality >= 7']['exc_252d_median'], True)}"
      f" 和 {_p(t1['quality < 7']['exc_252d_median'], True)},差异不显著(Welch t {_f(s['T1']['welch_t_exc_252d'])})。"
      f"质量分和推荐后收益的秩相关 {_f(s['T1']['spearman_quality_exc_252d'])}:巴菲特质量既不帮助也不损害 SA 的选股。")
    w(f"9. **反过来,把 SA 式动量加到巴菲特股票池上也没用:** 2012-2025 每年 4 月 30 日,质量 ≥ 7、市值 ≥ 10 亿美元的股票里"
      f"取 12-1 月动量最高的三分之一,比整个池子每年 {_p(t2[('quality7', 'top_minus_pool', '2012-2025')]['mean'], True)}"
      f"(t {_f(t2[('quality7', 'top_minus_pool', '2012-2025')]['t'])}),2019 年后 {_p(t2[('quality7', 'top_minus_pool', '2019-2025')]['mean'], True)}。"
      f"简单的年度 12-1 月动量在大中盘股里过去十几年本身就没有超额(同样的倾斜在全部 ≥ 10 亿美元股票里 "
      f"{_p(t2[('all_1bn', 'top_minus_pool', '2012-2025')]['mean'], True)}/年)。SA 的效果如果是真的,来自动量以外的部分"
      f"(EPS 修正、成长、半月一次的高换手),不是「动量」这一项。")
    w("")
    w("**诚实的判断:** 超额收益是真实发生过的(不是幸存者偏差、不是入场价格作弊、不是 SA 自报数字的问题,"
      "我们用读者能成交的价格独立复现了),而且 SA 在高动量股里挑出了随机高动量股票挑不出的大赢家。但从统计上看,"
      "它是「高贝塔 + 强动量 + 少数几只十倍股」的组合:CAPM alpha 的 t 值只有 "
      f"{_f(c_capd['alpha_t'])}(日度),扣除动量后日度 t {_f(c_ff5d['alpha_t'])},去掉 3-5 只股票后基本消失,"
      "而且只有 4.4 年、2026 年已经明显回吐。它更像一个押注右尾的动量/成长策略,对于能承受 30% 回撤和持有 30-50 个小中盘股的人,"
      "过去确实赚到了钱;但「未来稳定跑赢」的证据不足。和巴菲特逻辑相比,两者选的是几乎不重叠的股票,"
      "预先设定的两个组合检验(巴菲特质量过滤 SA 推荐;SA 式动量用于巴菲特股票池)都没有改进。")
    w("")
    # ---------------- details
    w("## 1. 数据与完整性")
    w("")
    w(f"- `picks` 表 Alpha Picks {comp['alpha_picks']} 条,推荐日 {comp['pick_dates']} 个(首日 2022-07-01 一次推荐 "
      f"{comp['picks_on_launch_day']} 只,之后每月 1 日和 15 日各 1 只)。与 SA 持仓表(当前 {comp['current_rows']} 行 + 已平仓 "
      f"{comp['closed_rows']} 行)逐条核对:持仓表里的每一条推荐都在 `picks` 里;`picks` 多出 2026-12-01 的 HPE(快照之后的新推荐)。")
    w(f"- 缺口:2026 年 11 月只有 11-02 一次推荐,**11-16 的推荐两张表都没有**(快照当天)。其余每月都有 2 个推荐日,"
      "没有发现被删除的失败推荐(早期亏损的 LTHM、HLIT、ARCH 等都在平仓表里)。")
    w(f"- 部分卖出:{comp['picks_with_partial_sells']} 只推荐被分多次卖出(例如 POWL 2023-05-15 有 3 条平仓记录,CAAP、AGX 卖了两次仍持有)。"
      "SA 不公布每次卖出比例,本文按「每条平仓记录 + 仍持有部分」等分;另做「整只持有到最后一次卖出」的检验"
      f"(年化 {_p(check['cagr'])},IRR {_p(check['irr'])} vs SPY {_p(check['SPY_irr'])},结论不变)。")
    w(f"- 价格:{len(s['missing_prices'])} 个代码缺价格。期间没有推荐在持有中退市(ARCH、TA、LTHM 都在退市/合并前被 SA 卖出)。"
      "B(Barrick,2025 年由 GOLD 改代码)、CVSA、HAPN 等改名代码的收益与 SA 数字吻合(VISN 的差异见第 9 节)。")
    w("")
    w("## 2. 组合表现(口径 a / c,对比 SPY、QQQ、RSP)")
    w("")
    rows = [r for r in s["portfolios"]]
    w(_tbl(rows, ["portfolio", lambda r: r["start"], lambda r: _p(r["cagr"]), lambda r: _p(r["SPY_cagr"]),
                  lambda r: _p(r["QQQ_cagr"]), lambda r: _p(r["RSP_cagr"]), lambda r: _p(r["vol"]),
                  lambda r: _p(r["max_dd"]), lambda r: _f(r.get("beta")), lambda r: _f(r.get("sharpe"))],
           ["组合", "开始", "年化", "SPY", "QQQ", "RSP", "波动", "最大回撤", "贝塔", "夏普"]))
    w("")
    w(f"口径 a 的资金加权:投入 {A['invested']} 美元(每只 1 美元),期末 {_f(A['terminal_wealth'])} 美元;"
      f"同日同额买 SPY {_f(A['SPY_terminal'])}、QQQ {_f(A['QQQ_terminal'])}、RSP {_f(A['RSP_terminal'])}。")
    w("")
    w("分年(2022 年从 7 月 5 日起):")
    w("")
    w(_tbl(s["calendar_years"], ["year", lambda r: _p(r["(a) TWR"], True), lambda r: _p(r["(c) EW"], True),
                                 lambda r: _p(r["SPY"], True), lambda r: _p(r["QQQ"], True), lambda r: _p(r["RSP"], True),
                                 lambda r: _p(r["(c) EW max_dd"]), lambda r: _p(r["SPY max_dd"])],
           ["年份", "(a)", "(c)", "SPY", "QQQ", "RSP", "(c) 年内最大回撤", "SPY 年内最大回撤"]))
    w("")
    w(f"**2022 年回撤:** 最初的推荐 50% 是能源和原材料(AMR、ARCH、VLO、COP、NUE、CVX、SU 等)。口径 c 在 {dd['peak']} 至 "
      f"{dd['trough']} 下跌 {_p(dd['c_dd'])},同一窗口 SPY {_p(dd['spy_same_window'])};但整个 2022 下半年组合 "
      f"{_p(dd['c_2022H2'], True)},SPY {_p(dd['spy_2022H2'], True)}。能源超配在 2022 年是帮忙而不是拖累,"
      "真正的大回撤出现在 2025 年和 2026 年(见上表)。")
    w("")
    w("## 3. 单只推荐的超额分布(口径 b)")
    w("")
    rows = [r for r in s["per_pick"] if r["group"] == "all"]
    names = {"excess": "持有期超额(到 SA 卖出或至今)", "excess_ann": "年化超额(持有 ≥ 3 个月)", "exc_63d": "63 个交易日超额",
             "exc_126d": "126 个交易日超额", "exc_252d": "252 个交易日超额"}
    w(_tbl(rows, [lambda r: names[r["measure"]], "n", lambda r: _p(r["mean"], True), lambda r: _p(r["median"], True),
                  lambda r: _p(r["hit_rate"], d=0), lambda r: _p(r["p10"], True), lambda r: _p(r["p90"], True),
                  lambda r: _f(r["t_mean"])],
           ["口径", "n", "均值", "中位数", "跑赢比例", "10 分位", "90 分位", "均值 t"]))
    w("")
    w("均值远高于中位数:典型的推荐跑输 SPY,少数推荐涨了几倍到十几倍(APP +1,189% 超额)。这就是右偏的动量/成长组合的形态。")
    w("")
    w("## 4. 因子回归(口径 c,Newey-West t)")
    w("")
    rr = [r for r in s["regressions"] if r["portfolio"] in ("(c) calendar-time EW",)]
    w(_tbl(rr, ["freq", "model", "n", lambda r: _p(r["alpha_ann"], True), lambda r: _f(r["alpha_t"]),
                lambda r: _f(r.get("b_Mkt-RF")), lambda r: _f(r.get("b_SMB")), lambda r: _f(r.get("b_HML")),
                lambda r: _f(r.get("b_RMW")), lambda r: _f(r.get("b_CMA")), lambda r: _f(r.get("b_UMD")),
                lambda r: _f(r.get("t_UMD"), 1), lambda r: _f(r.get("b_QMJ")), lambda r: _f(r.get("b_BAB")), lambda r: _f(r["r2"])],
           ["频率", "模型", "n", "alpha/年", "t", "Mkt", "SMB", "HML", "RMW", "CMA", "UMD", "t(UMD)", "QMJ", "BAB", "R²"]))
    w("")
    w("要点:市场贝塔约 1.25、明显的小盘(SMB)和动量(UMD)载荷,盈利能力(RMW)和投资(CMA)为负或接近 0,QMJ 为负——"
      "也就是说 SA 选的不是「高质量」公司,而是高动量、偏小盘、高贝塔的公司。日度 FF5+UMD 加上滞后市场因子(检验非同步交易)"
      "alpha 基本不变。日度回归样本多、t 值更可信;月度只有约 50 个观测,t 值偏乐观。AQR 日度 QMJ/BAB 无法下载(代理拒绝),只用了月度。")
    w("")
    w("## 5. 集中度与剔除检验")
    w("")
    w(_tbl(cdf.head(10).reset_index().to_dict("records"),
           ["symbol", lambda r: _f(r["excess_wealth_vs_spy"]), lambda r: _p(r["share_of_total"], d=0), "n_picks"],
           ["代码", "超额财富(每只推荐投 1 美元)", "占总超额", "推荐次数"]))
    w(f"\n总超额财富 {_f(s['contrib_total'])} 美元(投入 {A['invested']} 美元)。")
    w("")
    w(_tbl(s["leave_out"], ["left_out", lambda r: r["tickers"] if isinstance(r["tickers"], str) else "-",
                            lambda r: _p(r["a_irr_excess"], True), lambda r: _f(r["a_pme"]),
                            lambda r: _p(r["c_excess_vs_spy"], True), lambda r: _p(r["c_ff5umd_alpha"], True),
                            lambda r: _f(r["c_ff5umd_t"]), lambda r: _p(r["pick_exc252_median"], True)],
           ["剔除前 k 个", "代码", "(a) IRR - SPY", "(a) PME", "(c) 年化超额", "(c) FF5+UMD alpha(日)", "t", "252 日超额中位数"]))
    w("")
    w("安慰剂(同样的进出场日期,随机替换股票,市值 ≥ 5 亿美元;排除价格序列有单日 4 倍跳变的 "
      f"{s.get('placebo_excluded_bad_price_series', '-')} 只):")
    w("")
    w(_tbl(s["placebo"], ["placebo", "nsim", lambda r: _p(r["actual_cagr"]), lambda r: _p(r["placebo_median"]),
                          lambda r: _p(r["placebo_p5"]), lambda r: _p(r["placebo_p95"]),
                          lambda r: _p(r["share_placebo_above_actual"]), lambda r: _p(r["spy_cagr"])],
           ["替换方式", "次数", "实际年化", "模拟中位数", "5%", "95%", "模拟 ≥ 实际的比例", "SPY"]))
    w("")
    w("解读:随机的高动量股票(同一十分位)在同样的时间表下只得到约等于 SPY 的收益,所以 SA 的结果不是「买高动量」机械地带来的;"
      "实际结果在安慰剂分布的极右端。但这个检验把每次推荐看作独立,而结果由 3-5 只股票决定,"
      "等价于问「在高动量股里随机抽 110 次,能抽到 APP/CLS/SMCI 这种量级的赢家吗」——答案是很少能。"
      "这是 SA 有信息的最强证据,同时也是最依赖少数样本的证据。")
    w("")
    w("## 6. 公告反应:优势是否只属于即时交易的订阅者?")
    w("")
    w(f"按已有事件研究(data/steve_cress/event_study.csv,前一日收盘为基准,相对 SPY):推荐日开盘 "
      f"{_p(ev[(1, 'open')]['mean'], True)}(中位数 {_p(ev[(1, 'open')]['median'], True)}),推荐日收盘 "
      f"{_p(ev[(1, 'close')]['mean'], True)}(中位数 {_p(ev[(1, 'close')]['median'], True)},{_p(ev[(1, 'close')]['share_pos'], d=0)} 为正),"
      f"第 2 天开盘 {_p(ev[(2, 'open')]['mean'], True)}。推荐本身会推高股价约 1-2%,但之后不回落。")
    w("")
    w(_tbl(s["timing"], ["entry", lambda r: _p(r["a_irr"]), lambda r: _p(r["a_irr_excess"], True), lambda r: _f(r["a_pme"]),
                         lambda r: _p(r["c_cagr"]), lambda r: _p(r["c_excess"], True)],
           ["入场价", "(a) IRR", "(a) IRR - SPY", "(a) PME", "(c) 年化", "(c) - SPY"]))
    w("")
    w("即使晚 1 周甚至 1 个月才买,超额也几乎不变:收益来自之后几个月到几年的趋势,而不是公告当天的跳涨,"
      "不需要即时交易。(推荐日之前的收盘价不是读者能拿到的价格,只作对照。)")
    w("")
    w("## 7. 按推荐年份分组与衰减")
    w("")
    w(_tbl(coh, ["cohort", "n", "still_open", lambda r: _p(r["excess_mean"], True), lambda r: _p(r["excess_median"], True),
                 lambda r: _p(r["hit_rate"], d=0), lambda r: _p(r["exc_252d_mean"], True), lambda r: _p(r["exc_252d_median"], True),
                 lambda r: _p(r["irr"]), lambda r: _p(r["spy_irr"]), lambda r: _f(r["pme_spy"])],
           ["推荐年份", "n", "仍持有", "持有期超额均值", "中位数", "跑赢比例", "252 日超额均值", "中位数", "IRR", "SPY IRR", "PME"]))
    w("")
    w(_tbl(s["decay"], ["group", "horizon", "n", lambda r: _p(r["mean"], True), lambda r: _p(r["median"], True),
                        lambda r: _p(r["hit_rate"], d=0), lambda r: _f(r["t_mean"])],
           ["分组", "期限", "n", "均值", "中位数", "跑赢比例", "t"]))
    w("")
    w("2022-23 和 2024-25 两批推荐的表现差不多(都是均值高、中位数低),没有看到随时间(或订阅人数增加)衰减;"
      "2026 年推荐则全面落后(半导体/光通信/存储推荐集中下跌)。2026 的数据还很短,不能据此判断策略失效,但它提醒这类组合的回撤可以持续一整年。")
    w("")
    w("## 8. 年度 Top 10 与 H2 Top 10")
    w("")
    w(_tbl(s["top10_lists"], ["source", "list", "n", "entry", "exit", lambda r: _p(r["ew_ret"], True), lambda r: _p(r["spy"], True),
                              lambda r: _p(r["qqq"], True), lambda r: _p(r["rsp"], True), lambda r: _p(r["excess_vs_spy"], True),
                              lambda r: _p(r["median_excess"], True), lambda r: _p(r["hit"], d=0)],
           ["来源", "清单", "n", "入场", "出场", "等权收益", "SPY", "QQQ", "RSP", "超额", "单只超额中位数", "跑赢比例"]))
    w("")
    ra = [r for r in s["regressions"] if r["portfolio"] in ("Annual Top 10", "H2 Top 10") and r["freq"] == "daily"]
    w(_tbl(ra, ["portfolio", "model", lambda r: _p(r["alpha_ann"], True), lambda r: _f(r["alpha_t"]), lambda r: _f(r.get("b_UMD"))],
           ["组合(日度)", "模型", "alpha/年", "t", "UMD"]))
    w("")
    w("年度清单 5 份里 5 份跑赢 SPY,超额统计上比 Alpha Picks 更强,但只有 5 个独立观测,而且 2024 清单(APP、CLS、MOD 同时在内)"
      "贡献了大部分;H2 清单 4 份里 3 份跑输。")
    w("")
    w("## 9. SA 自报收益 vs 我们的计算")
    w("")
    w(_tbl([dict(k=k, **v) for k, v in sv.items()],
           [lambda r: {"tr_prev_close": "总收益,前一日收盘入场", "tr_pick_close": "总收益,推荐日收盘入场",
                       "pr_prev_close": "价格收益,前一日收盘入场", "pr_pick_close": "价格收益,推荐日收盘入场"}[r["k"]],
            lambda r: _p(r["median_abs_diff"]), lambda r: _p(r["mean_diff"], True), lambda r: _p(r["share_within_2pp"], d=0)],
           ["我们的口径", "与 SA 差异绝对值中位数", "平均差(我们 - SA)", "相差 < 2 个百分点的比例"]))
    w("")
    w("SA 表里的收益最接近「不含股息的价格收益、从推荐前收盘价起算」。所以 SA 自报的数字略微高估了读者能拿到的入场价,"
      "又低估了股息。最大的单项差异是 VISN(CommScope 改名):2026 年 4 月有一笔很大的特别分配,SA 记 -26%,"
      "含分配的总收益约 +50%。整体上我们的复现与 SA 的公开数字一致,不存在 SA 数字明显美化的问题。"
      "需要注意的是 SA 的「组合收益」是各推荐收益的简单平均,不考虑资金何时投入;本文的 IRR/PME 是更公平的比较。")
    w("")
    w("## 10. 与巴菲特选股逻辑的比较")
    w("")
    w("### 10.1 推荐日的巴菲特评分")
    w("")
    w(f"用推荐日之前最近一次(4 月 30 日)的时点评分(`seekingalpha_quant/scoring/buffett.py`):{s['buffett_scores']['n']} 只中"
      f"质量 ≥ 7 的 {s['buffett_scores']['groups'].get('quality >= 7', 0)} 只,< 7 的 {s['buffett_scores']['groups'].get('quality < 7', 0)} 只,"
      f"无法评分(上市年限不够、无基本面)的 {s['buffett_scores']['groups'].get('not scorable', 0)} 只(APP、UBER、CRDO、OKTA、SNDK 等)。"
      f"质量分中位数 {_f(s['buffett_scores']['quality_median'])},价值分中位数 {_f(s['buffett_scores']['value_median'])}。"
      f"回报因子综合分(return_factors)全部通过的只有 {_p(s['buffett_scores']['rf_allpass_share'], d=0)}。")
    w("")
    from collections import Counter
    cnt = Counter(x.strip() for f in sc["failed_criteria"].dropna() for x in str(f).split(";") if x.strip())
    w("最常见的未通过项(得分 < 0.5):" + "、".join(f"{k} {v} 次" for k, v in cnt.most_common(8)) + "。"
      "一半推荐被评分程序归为「周期股」分支,未通过的正是「低成本生产者」「能熬过行业低谷」「穿越周期的 ROIC」——"
      "SA 买的是处在周期上行、盈利刚刚加速的公司,巴菲特要的是在低谷也能赚钱的公司。")
    w("")
    w("贡献最大的推荐会被巴菲特筛选拒绝的原因:")
    w("")
    top = list(cdf.head(8).index)
    sub = sc[sc["symbol"].isin(top)].sort_values("picked")
    w(_tbl(sub.to_dict("records"), ["symbol", "picked", lambda r: r.get("branch") if isinstance(r.get("branch"), str) else "-",
                                    lambda r: _f(r.get("quality")), lambda r: _f(r.get("value")),
                                    lambda r: r["failed_criteria"] if isinstance(r.get("failed_criteria"), str) else
                                    ("上市年限不够,无法评分" if r.get("status") == "insufficient_history" else "-")],
           ["代码", "推荐日", "分支", "质量 0-9", "价值 0-1", "未通过的条件"]))
    w("")
    w("### 10.2 预先设定的检验 T1:用巴菲特质量过滤 SA 推荐")
    w("")
    w(_tbl(s["T1"]["table"], ["group", "n", lambda r: _p(r["excess_median"], True), lambda r: _p(r["exc_252d_mean"], True),
                              lambda r: _p(r["exc_252d_median"], True), lambda r: _p(r["hit_rate"], d=0),
                              lambda r: _p(r.get("c_cagr")), lambda r: _p(r.get("c_excess"), True), lambda r: _p(r.get("a_irr")),
                              lambda r: _f(r.get("a_pme"))],
           ["分组", "n", "持有期超额中位数", "252 日超额均值", "中位数", "跑赢比例", "(c) 年化", "(c) - SPY", "(a) IRR", "(a) PME"]))
    w("")
    w(f"质量 ≥ 7 vs < 7:年化超额 Welch t = {_f(s['T1']['welch_t_excess_ann'])},252 日超额 t = {_f(s['T1']['welch_t_exc_252d'])};"
      f"质量分与 252 日超额的秩相关 {_f(s['T1']['spearman_quality_exc_252d'])},价值分 {_f(s['T1']['spearman_value_exc_252d'])},"
      f"回报因子综合分 {_f(s['T1']['spearman_rfcomposite_exc_252d'])}。**结论:巴菲特质量过滤对 SA 推荐没有增益**:"
      "通过者的中位数略好、但均值不更好,而日历组合因为丢掉了 SMCI、POWL、MOD、APP 而更差。样本只有 20 只通过,任何差异都在噪声范围内。")
    w("")
    w("### 10.3 特征对比(决策日时点)")
    w("")
    order = ["Alpha Picks", "Annual Top 10", "H2 Top 10", "Buffett first buys 2012+", "Buffett first buys before 2012",
             "Market (>= $300m, 30 Apr 2022-26)"]
    feats = [("market_cap_median", "市值中位数(十亿美元)", lambda v: _f(v / 1e9, 1)), ("pe_median", "P/E", _f),
             ("ev_ebit_median", "EV/EBIT", _f), ("loss_maker_share", "亏损公司占比", lambda v: _p(v, d=0)),
             ("rev_g1_median", "收入增长(近 1 年)", lambda v: _p(v)), ("rev_g3_median", "收入增长(3 年年化)", lambda v: _p(v)),
             ("eps_g1_median", "EPS 增长(近 1 年,两年均盈利)", lambda v: _p(v)),
             ("rev_g_next_realised_median", "下一财年实际收入增长", lambda v: _p(v)),
             ("op_margin_median", "营业利润率", lambda v: _p(v)), ("gross_margin_median", "毛利率", lambda v: _p(v)),
             ("roic_median", "ROIC(税后,投入资本)", lambda v: _p(v)), ("mom_12_1_median", "12-1 月动量", lambda v: _p(v, True)),
             ("mom_12_1_pctile_median", "动量在全市场的百分位(中位数)", lambda v: _p(v, d=0)),
             ("vol_1y_median", "过去 1 年波动率", lambda v: _p(v))]
    head = ["特征(中位数)", "Alpha Picks", "年度 Top 10", "H2 Top 10", "巴菲特首次买入 2012+", "巴菲特首次买入 2012 前", "市场(≥3 亿美元)"]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for k, lab, fm in feats:
        vals = []
        for g in order:
            v = cs.get(g, {}).get(k)
            vals.append(fm(v) if v is not None and not (isinstance(v, float) and math.isnan(v)) else "-")
        out.append("| " + lab + " | " + " | ".join(vals) + " |")
    out.append("| 样本数 | " + " | ".join(str(cs[g]["n"]) for g in order) + " |")
    w("\n".join(out))
    w("")
    w(f"持有期与换手:Alpha Picks 已平仓推荐的持有期中位数 {_f(hd['alpha_picks_closed_median_years'], 1)} 年"
      f"(均值 {_f(hd['alpha_picks_closed_mean_years'], 1)} 年),一半推荐仍持有;平均同时持有 {_f(hd['alpha_picks_avg_open_positions'], 0)} 只,"
      f"每年完全卖出约 {_f(hd['alpha_picks_full_exits_per_year'], 0)} 只、每年新买 24 只(按持仓数计的年换手约 {_p(hd['alpha_picks_turnover_per_year'], d=0)}"
      f",按新买入计约 70%)。巴菲特 13F 持有段 {hd['buffett_episodes']} 段,持有期中位数 {_f(hd['buffett_median_years'], 1)} 年,"
      f"{_p(hd['buffett_share_still_held'], d=0)} 至今仍持有。")
    w("")
    w("行业分布(EODHD 行业分类,占比):")
    w("")
    w(_tbl(s["sectors"], [lambda r: r["sector"] if isinstance(r["sector"], str) and r["sector"] else "未知"]
           + [(lambda g: (lambda r: _p(r.get(g), d=0)))(g) for g in order],
           ["行业"] + head[1:]))
    w("")
    w("### 10.4 预先设定的检验 T2:SA 式动量用于巴菲特股票池")
    w("")
    w(_tbl([r for r in s["T2"]], ["pool", "measure", "period", lambda r: _p(r["mean"], True), lambda r: _f(r["t"]),
                                  lambda r: f"{r['years_positive']}/{r['years']}"],
           ["股票池", "指标(年度,相对 SPY)", "时段", "均值", "t", "为正的年数"]))
    w("")
    w("pool = 质量 ≥ 7、一般+周期分支、市值 ≥ 10 亿美元(quality7)或全部 ≥ 10 亿美元(all_1bn);top/bottom = 12-1 月动量最高/最低三分之一,"
      "等权,持有 1 年。动量倾斜没有改进巴菲特池(2012-2018 小幅为正,2019 后为负)。EPS 修正没有时点数据,无法检验。")
    w("")
    w("## 11. 两种哲学的经济解释")
    w("")
    w("- **SA Quant(Alpha Picks)是短到中期的「趋势 + 盈利上修」策略。** 评级由动量、EPS 修正、成长、盈利能力、估值五项打分,"
      "实际选出的公司:过去一年股价已经翻倍(动量中位数在全市场第 94 百分位),EPS 增长约 40%,收入增长 15%,"
      "但利润率和 ROIC 只是市场平均,估值高于市场(P/E 约 24 倍 vs 19 倍),波动率 46%。它赚的是「基本面改善被市场逐步定价」"
      "的钱:分析师上修和价格趋势都有持续性(投资者对新信息反应不足),一旦盈利加速被确认,股价可能连涨多年(SMCI、APP、CLS、POWL)。"
      "它在盈利周期上行、风险偏好高、行业主题(AI 服务器、数据中心电力、广告科技)持续的环境里最有效;在动量崩溃/风格反转时"
      "(2025 年 4 月、2026 年)会集中回撤,因为持仓高度相关、高贝塔。")
    w("- **巴菲特是长期的「耐久质量 + 合理价格」策略。** 要求 10 年以上稳定的高资本回报、低杠杆、穿越周期的盈利、"
      "管理层理性配置资本,然后在价格合理时买入、持有 5 年以上。它赚的是「复利 + 估值不吃亏」的钱,在市场追逐成长、"
      "质量股被低估时最有效(以及在熊市里少亏);但我们之前的检验显示,2012 年以后这种筛选相对 SPY 没有显著超额,"
      "巴菲特本人 2011 年后的新买入也落后于 SPY(data/screen_variants/summary_zh.md、data/picks_postmortem/report_zh.md、"
      "data/long_history/summary.md)。")
    w("- **两者选的股票几乎不重叠**:Alpha Picks 里只有 18% 达到巴菲特质量门槛,而达到门槛的那部分(META、GOOGL、CMCSA、PEP、PYPL 等)"
      "并没有更好的结果;SA 的大赢家恰恰是巴菲特框架会拒绝的「周期上行中的二线公司」或「历史太短的成长公司」。")
    w("- **值得考虑的组合**(都必须当作新假设,在样本外检验):(1) 核心-卫星:以低成本指数或巴菲特式质量组合为核心,"
      "小比例跟随 Alpha Picks,利用两者低相关;这是风险配置问题,不需要相信任何一方有稳定 alpha。"
      "(2) 用 SA 的盈利上修信号(而不是价格动量)给巴菲特池择时,这需要时点的分析师预测数据,我们目前没有。"
      "本次预先设定的两个直接组合(T1、T2)都没有改进,不建议在 4.4 年的样本上继续调参数:任何「更好的过滤条件」"
      "几乎必然是对 APP、SMCI、CLS 这几只股票的过拟合。")
    w("")
    w("## 方法与局限")
    w("")
    w("- 入场:推荐日收盘(SA 只给日期,盘中发布;推荐日收盘是所有读者都能成交的第一个确定价格),与 scripts/steve_cress_*.py 一致;"
      "已检查这些脚本的入场规则(盘中/盘前发布用当天收盘,16:00 后发布用下一交易日收盘),没有发现错误。"
      "出场:SA 平仓记录日期的收盘。部分卖出比例未知,按等分处理。")
    w("- 口径 (a) 每只推荐 1 美元新资金,卖出后转入 SPY;IRR/PME 与同日同额买基准比较。口径 (c) 每只推荐一个仓位(到最后一次卖出),"
      "每月初及每次有推荐进出时重设等权。")
    w("- 因子:Ken French 日度/月度 FF5 + 动量(至 2026-10 / 2026-09),AQR QMJ/BAB 月度美国(至 2026-09)。Newey-West 滞后日度 5、月度 3。")
    w("- 巴菲特评分:每年 4 月 30 日的时点面板,用推荐日之前最近的一期(最多滞后约 1 年)。特征:clean_yearly(EODHD/FMP/SEC 交叉核对)"
      "按申报日取最近一期;市值用面板市值按复权价格滚动;非美元报表公司不算估值比率。「下一财年实际收入增长」是事后实现值,不是当时的预期。")
    w("- 样本只有 4.4 年、110 只推荐,结果由 5 只股票主导;所有 t 值都应打折看。T1、T2 在看结果之前固定,其余分组为描述性。")
    w("- 输出文件:portfolios.csv、per_pick.csv、per_pick_distribution.csv、tranches.csv、factor_regressions.csv、"
      "contribution_by_ticker.csv、leave_top_k_out.csv、placebo.csv、entry_timing.csv、announcement_reaction.csv、cohorts.csv、"
      "decay.csv、calendar_years.csv、top10_lists.csv、top10_per_pick.csv、sa_stated_vs_ours.csv、buffett_scores_per_pick.csv、"
      "T1_buffett_filter_on_alpha_picks.csv、T2_momentum_on_buffett_pool*.csv、characteristics_summary.csv、characteristics_rows.csv(不含市场样本)、"
      "sectors.csv、summary.json。")
    w("")
    return "\n".join(L)


if __name__ == "__main__":
    main()

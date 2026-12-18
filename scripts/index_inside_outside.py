"""Does the excess return of our US strategies come from stocks inside the index (SPY / QQQ) or outside it?

Question (user): looking only at US stocks, is the excess return earned inside the index
(S&P 500 / Nasdaq-100) rather than outside it? Earlier reports (data/alpha_picks_verify,
data/sa_quant_replica, data/screen_variants) found that a few huge winners carry most of the excess;
this script asks where those winners sat at the time they were bought.

Membership is POINT IN TIME: a stock counts as "inside" only if it was an index member on the
portfolio formation date (SMCI and VST joined the S&P 500 in 2024, after most of their run, so
holding them in 2023 counts as "outside").

Membership sources (cached in S/ioi/raw; fetched only when missing)
  * S&P 500: fja05680/sp500 "S&P 500 Historical Components & Changes (Updated).csv" (daily member
    lists 1996 -> 2026-08-18; Norgate-derived before 2019, Wikipedia changes after; tickers mostly
    contemporaneous, delisted ones with a -YYYYMM suffix). The Supabase table index_membership and
    data/sp500_membership_changes.csv only start in 2018-11 and agree with it after that date.
    Plus EODHD fundamentals/GSPC.INDX HistoricalTickerComponents (10 credits) for members whose
    EODHD symbol differs from the list's ticker (GAP for GPS, DINO for HFC, BFH for ADS, ...).
  * Nasdaq-100: jmccarrell/n100tickers YAML data files (Jan-1 member list per year 2003-2026 and
    every change on Nasdaq's effective date; read as data, the package code is not run). EODHD's
    NDX.INDX has no history (current members only).
  Mapping index tickers to our EODHD symbols, per month-end: (1) exact ticker; (2) EODHD's renamed
  delisted variants (FB -> FB_old, BBT -> BBT_old); (3) renames found by price continuity: the
  list ticker's own EODHD price series closes within 0.2% of one of our symbols' close on at least
  half of the months it is otherwise unmatched (PKI -> RVTY, MYL -> VTRS, SYMC -> GEN, TMK -> GL,
  DOW -> DD, VIAC -> PARA_old2; rename_map.csv); (4) S&P 500 only: EODHD's GSPC history for codes
  the list did not match; (5) every symbol with the same CIK as a matched one (share classes).
  membership_coverage.csv reports, per month, how many members matched and why the rest did not:
  most unmatched members are non-US-domiciled (MDT, ACN, ETN, CB, AON, JCI, LIN ...; our universe
  is US-address common stocks only, so no strategy here could hold them) or delisted firms whose
  EODHD fundamentals we never downloaded (XLNX, PXD, TIF, TWX, WBA ...: a hole in the universe
  itself, shared by every strategy, not a membership error).
  Validation: the cap-weighted return of matched S&P 500 members vs SPY, and of matched Nasdaq-100
  members vs QQQ (membership_validation.csv).
  "R1000 proxy" = the 1000 largest stocks of our rated universe by point-in-time market cap.

Strategies decomposed
  1. US SA Quant replica (scripts/sa_quant_replica.py, same data, cleaning, ratings, holdings,
     costs and Engine): Strong Buy, top 20, AP imitation (12 months and unlimited), plus the bucket
     EW / cap-weighted benchmarks, in every bucket (micro, small, mid, large, ap, all). For each
     month the holdings are split by the membership on the rating date (the formation date; trades
     happen at the next close). Additive decomposition of the monthly net excess over SPY:
         net - spy = sum_sleeves [ sum_{i in sleeve} w_i (r_i - spy) - (1 + gross) x cost_sleeve ]
     (cost of a sale goes to the sleeve the stock is in on the sale date). Contribution a year =
     12 x mean monthly contribution; share = contribution / total (arithmetic) excess; t from
     Newey-West (3 lags). Each sleeve is also run as its own portfolio (weights renormalised inside
     the sleeve, same costs; an empty month holds SPY): CAGR, excess vs SPY and QQQ, and vs the
     matching universe sleeve (EW and cap-weighted of the bucket's members in the same sleeve) to
     separate "picks better inside the index" from "the index sleeve just did better".
     Schemes: spx (in / out of the S&P 500), spx3 (S&P 500 / R1000-proxy ex S&P / rest),
     ndx (in / out of the Nasdaq-100), spy_qqq (in either / in neither).
  2. Real SA Alpha Picks (data/alpha_picks_verify/per_pick.csv: one row per pick, entry at the
     first tradable price after publication, held to the close or the latest price; equal dollars
     per pick as SA does) and Steven Cress Top 10 lists (data/steve_cress/returns.csv, entry at the
     first close after publication, in-year horizon): membership on the pick date; dollar excess
     over SPY per pick (equal dollars) by sleeve, top contributors with membership.
  3. US Buffett screens (scripts/screen_variants_backtest.py, same panel, cleaning, paths and
     weights): S0 (U1, EW: the shortlist), S3 q7 v0.5 in U3 and U2, cap-weighted and 5%-capped,
     S5 U3 cw. Formation 30 April, membership on 30 April. Yearly buy-and-hold makes the
     decomposition exact: sleeve contribution = sum_{i in sleeve} w_i (R_i - R_SPY) - cost share.
  4. Base rates in our rated universe (US common stocks >= $50m, cleaned as the replica): of the
     stocks that more than doubled in the next 12 months (and the top 1% by 12-month return), what
     share was inside the S&P 500 / Nasdaq-100 at the start (count and start-market-cap weighted),
     and what share of all dollar gains each sleeve produced; EW and CW returns of inside vs
     outside stocks, overall and within size buckets.

Periods: MAIN 2012-01 to latest (clean sample), FULL 2005-latest (2005-2011 survivor-biased),
AP era 2022-06 to latest.

Usage
  python scripts/index_inside_outside.py --scratch S [stages...]
  stages: membership saq picks screen base summary (default: all)
Writes data/index_inside_outside/*.csv and summary_zh.md. No Supabase writes.
"""
import argparse
import bisect
import collections
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "data" / "index_inside_outside"
SCR = Path(os.environ.get("SA_SCRATCH", "scratch"))
SP_FILE = "S&P 500 Historical Components & Changes (Updated).csv"
SP_URL = "https://raw.githubusercontent.com/fja05680/sp500/master/" + urllib.parse.quote(SP_FILE)
N100_URL = ("https://raw.githubusercontent.com/jmccarrell/n100tickers/main/src/nasdaq_100_ticker_history/"
            "n100-ticker-changes-{y}.yaml")
EODHD_GSPC = "https://eodhd.com/api/fundamentals/GSPC.INDX?fmt=json"   # key injected by the proxy
PERIODS = [("MAIN 2012-latest", "2012-01", "2099"), ("FULL 2005-latest", "2005-01", "2099"),
           ("AP era 2022-06-latest", "2022-06", "2099")]
SCHEMES = {"spx": ["in_spx", "out_spx"], "spx3": ["in_spx", "r1000_ex_spx", "rest"],
           "ndx": ["in_ndx", "out_ndx"], "spy_qqq": ["in_spx_or_ndx", "in_neither"]}
SLEEVE_ZH = {"in_spx": "标普500内", "out_spx": "标普500外", "r1000_ex_spx": "前1000大但不在标普500",
             "rest": "前1000名以外", "in_ndx": "纳指100内", "out_ndx": "纳指100外",
             "in_spx_or_ndx": "标普500或纳指100内", "in_neither": "两个指数都不在"}


def day(d):
    if isinstance(d, str):
        d = dt.date.fromisoformat(d[:10])
    if isinstance(d, pd.Timestamp):
        d = d.date()
    return (d - dt.date(1970, 1, 1)).days


def dstr(x):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).isoformat()


def ym_of(m):
    return dstr(m)[:7]


def norm_t(t):
    return re.sub(r"-\d{6}$", "", t.strip()).replace(".", "-").replace("/", "-")


def base_of(sym):
    return sym[:-3] if sym.endswith(".US") else sym


def base0_of(sym):
    return re.sub(r"(_old\d*|\d)$", "", base_of(sym))


def nw_t(x, lags=3):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 6:
        return np.nan
    e = x - x.mean()
    s = e @ e / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean() / math.sqrt(s / n)) if s > 0 else np.nan


def cagr_m(r):
    r = np.asarray(r, float)
    return float(np.prod(1 + r) ** (12 / len(r)) - 1) if len(r) else np.nan


# ================================================================ membership
def fetch(url, path, headers=None):
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, timeout=60, headers=headers or {})
    r.raise_for_status()
    path.write_bytes(r.content)
    return path


class Lists:
    """Point-in-time ticker sets: sp(d) and ndx(d) for an int day d."""

    def __init__(self, scr):
        raw = scr / "ioi" / "raw"
        f = pd.read_csv(fetch(SP_URL, raw / "sp500" / SP_FILE))
        self.sp_d = [day(x) for x in f["date"]]
        self.sp_s = [frozenset(norm_t(t) for t in s.split(",")) for s in f["tickers"]]
        ev = []
        for y in range(2003, dt.date.today().year + 1):
            p = raw / "n100" / "src" / "nasdaq_100_ticker_history" / f"n100-ticker-changes-{y}.yaml"
            try:
                fetch(N100_URL.format(y=y), p)
            except requests.HTTPError:
                continue
            d = yaml.load(p.read_text(), Loader=yaml.BaseLoader)   # all scalars as strings ("ON" is a ticker)
            cur = set(norm_t(t) for t in d["tickers_on_Jan_1"])
            ev.append((day(f"{y}-01-01"), frozenset(cur)))
            for k, ch in sorted((d.get("changes") or {}).items(), key=lambda kv: str(kv[0])):
                cur = (cur - set(norm_t(t) for t in ch.get("difference") or [])) | set(
                    norm_t(t) for t in ch.get("union") or [])
                ev.append((day(str(k)), frozenset(cur)))
        self.nd_d = [e[0] for e in ev]
        self.nd_s = [e[1] for e in ev]
        g = json.loads(fetch(EODHD_GSPC, raw / "GSPC.json").read_text())["HistoricalTickerComponents"]
        self.gspc = [(norm_t(x["Code"]), day(x["StartDate"]) if x.get("StartDate") else -10 ** 6,
                      day(x["EndDate"]) if x.get("EndDate") else 10 ** 7) for x in g.values()]
        self.sp_last = self.sp_d[-1]

    def sp(self, d):
        k = bisect.bisect_right(self.sp_d, d) - 1
        return self.sp_s[k] if k >= 0 else frozenset()

    def ndx(self, d):
        k = bisect.bisect_right(self.nd_d, d) - 1
        return self.nd_s[k] if k >= 0 else frozenset()

    def gspc_codes(self, d):
        return {c for c, s, e in self.gspc if s <= d < e}


def first_pass(g, tickers):
    """Tickers matched by exact symbol or EODHD's renamed delisted variants; returns hits, unmatched."""
    ex = set(g["base"])
    hits, un = set(), []
    for t in tickers:
        if t in ex:
            hits.add(t + ".US")
            continue
        c = g[g["base0"] == t]
        if len(c):
            hits.add(c.sort_values("mcap", ascending=False)["symbol"].iloc[0])
        else:
            un.append(t)
    return hits, un


def build_rename_map(scr, P, L):
    """Renames by price continuity (see module doc). P: raw replica panel (me, symbol, close, mcap)."""
    from seekingalpha_quant.data.eodhd_parts import read_eod
    import pyarrow.parquet as pq
    P = P.assign(base=P["symbol"].map(base_of), base0=P["symbol"].map(base0_of))
    un = collections.defaultdict(list)
    for m, g in P.groupby("me"):
        for idx, tk in (("spx", L.sp(m)), ("ndx", L.ndx(m))):
            if not tk:
                continue
            _, u = first_pass(g, tk)
            for t in u:
                un[t].append(m)
    span = set()
    for f in (scr / "eodus").glob("*.parquet"):
        span |= set(pq.read_table(f, columns=["symbol"]).column(0).unique().to_pylist())
    cands = {}
    for s in span:
        b0 = base0_of(s)
        if b0 in un:
            cands.setdefault(b0, []).append(s)
    E = read_eod(scr / "eodus", ["close"], symbols={s for v in cands.values() for s in v})
    E["d"] = E["date"].values.astype("datetime64[D]").astype(np.int64)
    ser = {s: (g["d"].values, g["close"].values) for s, g in E.groupby("symbol", observed=True)}
    Pm = {m: g for m, g in P.groupby("me")}
    rows = []
    for t, ms in un.items():
        ms = sorted(set(ms))
        hit = collections.Counter()
        n_ok = 0
        for m in ms:
            g = Pm[m]
            for s in sorted(cands.get(t, [])):
                d, c = ser.get(s, (np.array([]), None))
                k = np.searchsorted(d, m, side="right") - 1
                if k < 0 or m - d[k] > 5:
                    continue
                h = g.loc[(g["close"] / c[k] - 1).abs() < 0.002, "symbol"]
                n_ok += 1
                for x in h:
                    hit[x] += 1
                break
        if not hit:
            continue
        s, n = hit.most_common(1)[0]
        if n >= 3 and n >= 0.5 * n_ok and base0_of(s) != t:
            rows.append({"ticker": t, "symbol": s, "months_unmatched": len(ms), "months_with_price": n_ok,
                         "months_close_equal": n, "first": ym_of(ms[0]), "last": ym_of(ms[-1])})
    return pd.DataFrame(rows)


def match_members(D, L, rename, extras=True):
    """D: rows (d, symbol, cik, mcap) for one or more dates. Adds in_spx, in_ndx; returns D, coverage rows."""
    D = D.copy()
    D["base"] = D["symbol"].map(base_of)
    D["base0"] = D["symbol"].map(base0_of)
    ren = collections.defaultdict(list)
    for t, s in zip(rename["ticker"], rename["symbol"]):
        ren[t].append(s)
    D["in_spx"] = False
    D["in_ndx"] = False
    cov = []
    for d, g in D.groupby("d"):
        for idx, tk in (("spx", L.sp(d)), ("ndx", L.ndx(d))):
            if not tk:
                continue
            hits, un = first_pass(g, tk)
            act = set(g["symbol"])
            un2 = []
            for t in un:
                h = [s for s in ren.get(t, []) if s in act]
                if h:
                    hits.add(h[0])
                else:
                    un2.append(t)
            n_extra = 0
            if idx == "spx" and extras:
                for c in L.gspc_codes(d):
                    s = c + ".US"
                    if s in act and s not in hits:
                        hits.add(s)
                        n_extra += 1
            ciks = set(g.loc[g["symbol"].isin(hits), "cik"].dropna())
            m = g["symbol"].isin(hits) | g["cik"].isin(ciks)
            D.loc[g.index[m.values], "in_" + idx] = True
            cov.append({"d": d, "index": idx, "list_tickers": len(tk), "matched_tickers": len(tk) - len(un2),
                        "eodhd_gspc_extra": n_extra, "unmatched": len(un2), "unmatched_list": " ".join(sorted(un2))})
    return D, cov


def stage_membership(a):
    t0 = time.time()
    L = Lists(a.scratch)
    P = pd.read_parquet(a.scratch / "saq" / "panel.parquet", columns=["me", "symbol", "close", "mcap", "cik",
                                                                       "after_delist"])
    P = P[~P["after_delist"].astype(bool) & (P["me"] >= day("2004-12-31"))]
    rp = a.scratch / "ioi" / "rename_map.csv"
    if rp.exists():
        rename = pd.read_csv(rp)
    else:
        rename = build_rename_map(a.scratch, P, L)
        rename.to_csv(rp, index=False)
    OUT.mkdir(parents=True, exist_ok=True)
    rename.to_csv(OUT / "rename_map.csv", index=False)
    D = P.rename(columns={"me": "d"})[["d", "symbol", "cik", "mcap", "close"]]
    D, cov = match_members(D, L, rename)
    meta = pd.read_parquet(a.scratch / "saq" / "meta.parquet")
    foreign = set(meta.loc[~meta["us_address"].astype(bool), "symbol"].map(base0_of))
    C = pd.DataFrame(cov)
    C["month"] = C["d"].map(ym_of)
    C["unmatched_non_us"] = [sum(t in foreign for t in s.split()) for s in C["unmatched_list"]]
    C["unmatched_other"] = C["unmatched"] - C["unmatched_non_us"]
    C.drop(columns=["d"]).to_csv(OUT / "membership_coverage.csv", index=False)
    M = D.loc[D["in_spx"] | D["in_ndx"], ["d", "symbol", "cik", "in_spx", "in_ndx"]]
    M.to_parquet(a.scratch / "ioi" / "membership_monthly.parquet", index=False)
    # compact intervals for the repo
    iv = []
    for idx in ("spx", "ndx"):
        x = M[M["in_" + idx]].sort_values(["symbol", "d"])
        months = sorted(D["d"].unique())
        pos = {m: k for k, m in enumerate(months)}
        for s, g in x.groupby("symbol"):
            ks = [pos[m] for m in g["d"]]
            st = ks[0]
            for k0, k1 in zip(ks, ks[1:] + [None]):
                if k1 is None or k1 != k0 + 1:
                    iv.append({"index": idx, "symbol": s, "first_month_end": dstr(months[st]),
                               "last_month_end": dstr(months[k0])})
                    st = k1
    pd.DataFrame(iv).to_csv(OUT / "membership_intervals.csv", index=False)
    print(f"membership: {len(M)} member-months, {time.time() - t0:.0f}s", flush=True)
    return L, rename


def load_membership(a):
    M = pd.read_parquet(a.scratch / "ioi" / "membership_monthly.parquet")
    spx = collections.defaultdict(set)
    ndx = collections.defaultdict(set)
    for d, s, i1, i2 in zip(M["d"], M["symbol"], M["in_spx"], M["in_ndx"]):
        if i1:
            spx[d].add(s)
        if i2:
            ndx[d].add(s)
    return spx, ndx


# ================================================================ 1. SA Quant replica
def categories(R, spx, ndx):
    """Per month: symbol -> (spx, spx3, ndx, spy_qqq) categories, for the rated universe R."""
    R = R.copy()
    R["rk"] = R.groupby("me")["mcap"].rank(ascending=False, method="first")
    cat = {}
    for m, g in R.groupby("me"):
        S, N = spx.get(m, set()), ndx.get(m, set())
        d = {}
        for s, rk in zip(g["symbol"], g["rk"]):
            i1, i2 = s in S, s in N
            d[s] = ("in_spx" if i1 else "out_spx",
                    "in_spx" if i1 else ("r1000_ex_spx" if rk <= 1000 else "rest"),
                    "in_ndx" if i2 else "out_ndx",
                    "in_spx_or_ndx" if (i1 or i2) else "in_neither")
        cat[m] = d
    return cat


SCHEME_POS = {"spx": 0, "spx3": 1, "ndx": 2, "spy_qqq": 3}
DEFAULT_CAT = ("out_spx", "rest", "out_ndx", "in_neither")


def decompose(eng, W, months, cat, scheme):
    """Additive monthly decomposition of net - SPY by sleeve (replicates Engine.run's costs)."""
    j = SCHEME_POS[scheme]
    prev, prev_c, prev_cat = {}, {}, {}
    rows, stock = [], collections.defaultdict(lambda: [0.0, 0, 0])
    for m in months:
        w = W.get(m) or {}
        d = eng.d.get(m, {})
        sp = eng.spy[m]
        cm = cat.get(m, {})
        cost = collections.defaultdict(float)
        scost = {}
        for s in set(w) | set(prev):
            t = abs(w.get(s, 0.0) - prev.get(s, 0.0))
            if t == 0:
                continue
            x = d.get(s)
            rate = x[2] if x is not None else prev_c.get(s, 0.01)
            k = cm[s][j] if s in cm else prev_cat.get(s, DEFAULT_CAT[j])
            cost[k] += t * rate
            scost[s] = t * rate
        c_tot = sum(cost.values())
        row = {"me": m, "spy": sp}
        if not w:
            gross = sp
            for k, v in cost.items():
                row["c_" + k] = row.get("c_" + k, 0.0) - (1 + gross) * v
            row["gross"], row["net"] = gross, (1 + gross) * (1 - c_tot) - 1
            rows.append(row)
            prev, prev_c, prev_cat = {}, {}, {}
            continue
        rets = {}
        gross = 0.0
        for s, wt in w.items():
            x = d.get(s)
            r = x[0] if x is not None else np.nan
            if not np.isfinite(r):
                r = sp
            rets[s] = r
            gross += wt * r
        for s, wt in w.items():
            k = cm[s][j] if s in cm else DEFAULT_CAT[j]
            row["w_" + k] = row.get("w_" + k, 0.0) + wt
            row["n_" + k] = row.get("n_" + k, 0) + 1
            row["c_" + k] = row.get("c_" + k, 0.0) + wt * (rets[s] - sp)
            st = stock[s]
            st[0] += wt * (rets[s] - sp) - (1 + gross) * scost.get(s, 0.0)
            st[1] += 1
            st[2] += int(k == SCHEMES[scheme][0])
        for k, v in cost.items():
            row["c_" + k] = row.get("c_" + k, 0.0) - (1 + gross) * v
        for s in set(scost) - set(w):          # sales: cost to the stock's account
            stock[s][0] -= (1 + gross) * scost[s]
        row["gross"], row["net"] = gross, (1 + gross) * (1 - c_tot) - 1
        rows.append(row)
        prev = {s: wt * (1 + rets[s]) / (1 + gross) for s, wt in w.items()}
        prev_c = {s: (d[s][2] if s in d else 0.01) for s in w}
        prev_cat = {s: (cm[s][j] if s in cm else DEFAULT_CAT[j]) for s in w}
    out = pd.DataFrame(rows).set_index("me").fillna(0.0)
    return out, stock


def sleeve_weights(W, cat, scheme, sleeve):
    j = SCHEME_POS[scheme]
    out = {}
    for m, w in W.items():
        if not w:
            out[m] = None
            continue
        cm = cat.get(m, {})
        x = {s: v for s, v in w.items() if (cm[s][j] if s in cm else DEFAULT_CAT[j]) == sleeve}
        tot = sum(x.values())
        out[m] = {s: v / tot for s, v in x.items()} if tot > 0 else None
    return out


def stage_saq(a):
    import sa_quant_replica as saq
    t0 = time.time()
    saq.SPYG = saq.load_spy(a.scratch / "letter" / "eod" / "SPY.json")
    globals()["saq"] = saq
    P, R, cl, E, spy_m, iwm_m, spy, true_me = saq.prepare(a)
    months = [m for m in sorted(E) if saq.ym_of(m) >= saq.RATE_START]
    qqq = saq.load_spy(a.scratch / "letter" / "eod" / "QQQ.json")
    qqq_m = {m: saq.series_at(qqq, v[1]) / saq.series_at(qqq, v[0]) - 1 for m, v in E.items()}
    eng = saq.Engine(R, spy_m, months)
    spx, ndx = load_membership(a)
    cat = categories(R, spx, ndx)
    print(f"saq prepared {time.time() - t0:.0f}s", flush=True)
    names = dict(zip(R["symbol"], R["name"]))
    kinds = ["SB", "top20", "AP", "APb", "EW", "CW"]
    rows, top, checks = [], [], []
    for u in saq.UNIVS:
        H = {}
        for k in kinds:
            if k in ("AP", "APb"):
                H[k] = saq.holdings_ap(R, u, months, max_hold=12 if k == "AP" else None)[0]
            else:
                H[k] = saq.holdings_simple(R, u, k)
        # sleeve benchmark runs (EW / CW of the bucket, per sleeve)
        bench = {}
        for sch, sls in SCHEMES.items():
            for sl in sls:
                for bk in ("EW", "CW"):
                    o, _ = eng.run(sleeve_weights(H[bk], cat, sch, sl))
                    bench[(sch, sl, bk)] = o.set_index("me")["net"]
        for k in kinds:
            W = H[k]
            base_out = eng.run(W)[0].set_index("me")
            for sch, sls in SCHEMES.items():
                dcp, stock = decompose(eng, W, months, cat, sch)
                if sch == "spx":
                    checks.append({"universe": u, "strategy": k,
                                   "max_abs_diff_net_vs_engine": float((dcp["net"] - base_out["net"]).abs().max())})
                sl_runs = {sl: eng.run(sleeve_weights(W, cat, sch, sl))[0].set_index("me")["net"] for sl in sls}
                for pl, lo, hi in PERIODS:
                    pm = saq.period_months(months, lo, hi)
                    x = dcp.loc[pm]
                    sp = x["spy"]
                    qq = pd.Series(qqq_m).loc[pm]
                    exc = x["net"] - sp
                    tot = {"universe": u, "strategy": k, "scheme": sch, "period": pl, "sleeve": "TOTAL",
                           "months": len(pm), "cagr": cagr_m(x["net"]), "spy_cagr": cagr_m(sp),
                           "qqq_cagr": cagr_m(qq), "excess_cagr_vs_spy": cagr_m(x["net"]) - cagr_m(sp),
                           "excess_cagr_vs_qqq": cagr_m(x["net"]) - cagr_m(qq),
                           "contrib_ann": 12 * exc.mean(), "contrib_t": nw_t(exc), "contrib_share": 1.0,
                           "avg_weight": 1.0}
                    rows.append(tot)
                    for sl in sls:
                        c = x.get("c_" + sl, pd.Series(0.0, index=x.index))
                        wv = x.get("w_" + sl, pd.Series(0.0, index=x.index))
                        nv = x.get("n_" + sl, pd.Series(0.0, index=x.index))
                        sr = sl_runs[sl].loc[pm]
                        held = wv > 0
                        r = {"universe": u, "strategy": k, "scheme": sch, "period": pl, "sleeve": sl,
                             "months": len(pm), "months_held": int(held.sum()), "avg_weight": float(wv.mean()),
                             "avg_names": float(nv[held].mean()) if held.any() else 0.0,
                             "contrib_ann": 12 * c.mean(), "contrib_t": nw_t(c),
                             "contrib_share": 12 * c.mean() / (12 * exc.mean()) if exc.mean() > 0 else np.nan,
                             "cagr": cagr_m(sr), "spy_cagr": cagr_m(sp), "qqq_cagr": cagr_m(qq),
                             "excess_cagr_vs_spy": cagr_m(sr) - cagr_m(sp), "excess_cagr_vs_qqq": cagr_m(sr) - cagr_m(qq),
                             "excess_t_vs_spy": nw_t(sr - sp)}
                        if held.any():
                            hm = held[held].index
                            r["cagr_held_months"] = cagr_m(sr.loc[hm])
                            r["spy_cagr_held_months"] = cagr_m(sp.loc[hm])
                        for bk in ("EW", "CW"):
                            b = bench[(sch, sl, bk)].loc[pm]
                            r[f"bench_{bk.lower()}_cagr"] = cagr_m(b)
                            r[f"excess_vs_bench_{bk.lower()}"] = cagr_m(sr) - cagr_m(b)
                            r[f"t_vs_bench_{bk.lower()}"] = nw_t(sr - b)
                        rows.append(r)
                if sch == "spx3" and k in ("SB", "top20", "AP", "APb"):
                    # top contributors over MAIN (from the spx3 run; membership share = months in S&P 500)
                    pm = set(saq.period_months(months, "2012-01", "2099"))
                    _, st_main = decompose(eng, {m: W.get(m) for m in months if m in pm}, sorted(pm), cat, "spx3")
                    tot_exc = float((dcp.loc[sorted(pm), "net"] - dcp.loc[sorted(pm), "spy"]).sum())
                    lst = sorted(st_main.items(), key=lambda kv: -kv[1][0])[:15]
                    for rank, (s, (cs, nm, nin)) in enumerate(lst, 1):
                        first_held = next((m for m in sorted(pm) if W.get(m) and s in W[m]), None)
                        cm0 = cat.get(first_held, {}).get(s, DEFAULT_CAT)
                        top.append({"universe": u, "strategy": k, "rank": rank, "symbol": s.replace(".US", ""),
                                    "name": names.get(s), "contrib_sum": cs, "share_of_total_excess_sum":
                                    cs / tot_exc if tot_exc > 0 else np.nan, "months_held": nm,
                                    "share_months_in_spx": nin / nm if nm else np.nan,
                                    "sleeve_when_first_held": cm0[1], "in_ndx_when_first_held": cm0[2] == "in_ndx",
                                    "first_held": ym_of(first_held) if first_held else ""})
        print(f"  {u} done {time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "saq_sleeves.csv", index=False, float_format="%.5g")
    pd.DataFrame(top).to_csv(OUT / "saq_top_contributors.csv", index=False, float_format="%.5g")
    pd.DataFrame(checks).to_csv(OUT / "saq_check_vs_engine.csv", index=False, float_format="%.3g")
    print(f"saq done {time.time() - t0:.0f}s", flush=True)
    return P, R, E, spy_m, qqq_m, months, cat


# ================================================================ 2. real picks
def spy_series(scr, name="SPY"):
    x = json.loads((scr / "letter" / "eod" / f"{name}.json").read_text())
    x = sorted((day(r["date"]), float(r["adjusted_close"])) for r in x if r.get("adjusted_close"))
    return np.array([a for a, _ in x]), np.array([b for _, b in x])


def at(S, d):
    k = np.searchsorted(S[0], d, side="right") - 1
    return S[1][k] if k >= 0 else np.nan


def pick_membership(L, rename, tickers_dates, meta_ciks):
    """Index membership of a ticker on a date, from the ticker lists (contemporaneous tickers)."""
    rev = collections.defaultdict(set)
    for t, s in zip(rename["ticker"], rename["symbol"]):
        rev[base_of(s)].add(t)
    out = []
    for t, d in tickers_dates:
        tt = norm_t(t)
        alias = {tt} | rev.get(tt, set())
        i1 = bool(alias & L.sp(d)) or any(c == tt and s <= d < e for c, s, e in L.gspc)
        i2 = bool(alias & L.ndx(d))
        out.append((i1, i2))
    return out


def stage_picks(a):
    L = Lists(a.scratch)
    rename = pd.read_csv(OUT / "rename_map.csv")
    spy = spy_series(a.scratch)
    rows, tops = [], []
    # Alpha Picks: per pick (equal dollars at entry), to the close or the latest price
    ap = pd.read_csv(ROOT / "data" / "alpha_picks_verify" / "per_pick.csv")
    mem = pick_membership(L, rename, [(s, day(p)) for s, p in zip(ap["symbol"], ap["picked"])], None)
    ap["in_spx"] = [m[0] for m in mem]
    ap["in_ndx"] = [m[1] for m in mem]
    ap["src"] = "Alpha Picks"
    ap["excess_qqq"] = ap["ret"] - ap["ret_qqq"]
    # Steven Cress Top 10 (annual and H2 lists), in-year horizon
    sc = pd.read_csv(ROOT / "data" / "steve_cress" / "returns.csv")
    sc = sc[(sc["horizon"] == "in_year") & sc["entry_date"].notna()].copy()   # VRNA 2023: no prices
    sc["return"] = sc["return"].astype(float)
    qqq = spy_series(a.scratch, "QQQ")
    sc["ret"] = sc["return"]
    sc["ret_spy"] = [at(spy, day(e1)) / at(spy, day(e0)) - 1 for e0, e1 in zip(sc["entry_date"], sc["exit_date"])]
    sc["ret_qqq"] = [at(qqq, day(e1)) / at(qqq, day(e0)) - 1 for e0, e1 in zip(sc["entry_date"], sc["exit_date"])]
    sc["excess"] = sc["ret"] - sc["ret_spy"]
    sc["excess_qqq"] = sc["ret"] - sc["ret_qqq"]
    mem = pick_membership(L, rename, [(t, day(e)) for t, e in zip(sc["ticker"], sc["entry_date"])], None)
    sc["in_spx"] = [m[0] for m in mem]
    sc["in_ndx"] = [m[1] for m in mem]
    sc["symbol"] = sc["ticker"]
    sc["picked"] = sc["entry_date"]
    sc["src"] = "Steven Cress Top 10 (" + sc["year"].astype(str) + ")"
    sc["src_all"] = "Steven Cress Top 10 (all lists)"
    per = []
    for src, x in [("Alpha Picks", ap), ("Steven Cress Top 10 (all lists)", sc)] + \
            [(s, g) for s, g in sc.groupby("src")]:
        tot = x["excess"].sum()
        for sch, col in (("spx", "in_spx"), ("ndx", "in_ndx"), ("spy_qqq", None)):
            flag = x[col] if col else (x["in_spx"] | x["in_ndx"])
            for lab, msk in ((SCHEMES[sch][0], flag), (SCHEMES[sch][1], ~flag)):
                y = x[msk]
                rows.append({"source": src, "scheme": sch, "sleeve": lab, "picks": len(y), "share_of_picks":
                             len(y) / len(x), "mean_ret": y["ret"].mean(), "mean_ret_spy": y["ret_spy"].mean(),
                             "mean_excess_vs_spy": y["excess"].mean(), "median_excess_vs_spy": y["excess"].median(),
                             "hit_rate_vs_spy": (y["excess"] > 0).mean(),
                             "mean_excess_vs_qqq": y["excess_qqq"].mean(),
                             "sum_excess_vs_spy": y["excess"].sum(),
                             "share_of_total_excess": y["excess"].sum() / tot if tot > 0 else np.nan,
                             "t_mean_excess": y["excess"].mean() / (y["excess"].std(ddof=1) / math.sqrt(len(y)))
                             if len(y) > 2 else np.nan,
                             "total_excess_sum": tot, "picks_total": len(x)})
        if src in ("Alpha Picks", "Steven Cress Top 10 (all lists)"):
            z = x.sort_values("excess", ascending=False).head(15)
            for rank, r in enumerate(z.itertuples(), 1):
                tops.append({"source": src, "rank": rank, "symbol": r.symbol, "picked": r.picked,
                             "ret": r.ret, "ret_spy": r.ret_spy, "excess_vs_spy": r.excess,
                             "share_of_total_excess": r.excess / tot if tot > 0 else np.nan,
                             "in_spx_at_pick": r.in_spx, "in_ndx_at_pick": r.in_ndx})
            per.append(x[["src", "symbol", "picked", "ret", "ret_spy", "excess", "in_spx", "in_ndx"]])
    pd.DataFrame(rows).to_csv(OUT / "picks_sleeves.csv", index=False, float_format="%.5g")
    pd.DataFrame(tops).to_csv(OUT / "picks_top_contributors.csv", index=False, float_format="%.5g")
    pd.concat(per).to_csv(OUT / "picks_membership.csv", index=False, float_format="%.5g")
    print("picks done", flush=True)


# ================================================================ 3. Buffett screens
SCREEN_VARIANTS = [("U1", "gc", "S0", "ew"), ("U3", "gc", "S3_q7_v0.5", "cw"), ("U3", "gc", "S3_q7_v0.5", "cw5"),
                   ("U2", "gc", "S3_q7_v0.5", "cw"), ("U2", "gc", "S3_q7_v0.5", "cw5"), ("U3", "gc", "S5", "cw"),
                   ("U1", "gc", "S2", "cw5"), ("U3", "any", "BENCH", "cw"), ("U3", "any", "BENCH", "ew"),
                   ("U1", "any", "BENCH", "ew")]


def stage_screen(a):
    import screen_variants_backtest as sv
    import buffett_screen_backtest as bt
    t0 = time.time()
    L = Lists(a.scratch)
    rename = pd.read_csv(OUT / "rename_map.csv")
    p = pd.read_parquet(a.scratch / "screen_bt" / "panel.parquet")
    sv.SD, sv.SV = bt.load_series(a.scratch / "letter" / "eod" / "SPY.json", "adjusted_close")
    sv.SD = sv.SD.astype(np.int64)
    cand = p[(p["year"] >= sv.FIRST_YEAR) & p["us_address"] & (p["market_cap"] > 0)]
    sv.PR = sv.load_prices(a.scratch / "eodus", set(cand["symbol"]))
    sv.OUT = a.scratch / "ioi" / "screen_tmp"
    sv.OUT.mkdir(parents=True, exist_ok=True)
    b, _ = sv.build_base(p)
    Pp, _ = sv.build_paths(b)
    g0 = sv.entry_index(sv.FIRST_YEAR)
    sim = sv.Sim(b, Pp, g0)
    print(f"screen base {time.time() - t0:.0f}s", flush=True)
    # membership on 30 April
    D = pd.DataFrame({"d": b["T"].astype(int), "symbol": b["symbol"], "cik": b["cik"], "mcap": b["market_cap"]},
                     index=b.index)
    Dm, _ = match_members(D, L, rename)
    b["in_spx"] = Dm["in_spx"]
    b["in_ndx"] = Dm["in_ndx"]
    b["rk"] = b.groupby("year")["market_cap"].rank(ascending=False, method="first")
    lab = {}
    for sch in SCHEMES:
        if sch == "spx":
            lab[sch] = np.where(b["in_spx"], "in_spx", "out_spx")
        elif sch == "spx3":
            lab[sch] = np.where(b["in_spx"], "in_spx", np.where(b["rk"] <= 1000, "r1000_ex_spx", "rest"))
        elif sch == "ndx":
            lab[sch] = np.where(b["in_ndx"], "in_ndx", "out_ndx")
        else:
            lab[sch] = np.where(b["in_spx"] | b["in_ndx"], "in_spx_or_ndx", "in_neither")
    lab = {k: pd.Series(v, index=b.index) for k, v in lab.items()}
    spy_d = np.r_[0.0, sv.SV[g0 + 1:] / sv.SV[g0:-1] - 1]
    cal = sv.SD[g0:]

    def sel_of(u, br, rule, how, Y):
        g = sim.rows[Y]
        g = g[g[u]]
        if rule == "BENCH":
            return g.index, sv.weights(g, how)
        s = sv.select(g, u, br, rule)
        return s.index, sv.weights(s, how)

    def cagr_d(r, a_, z_):
        x = np.nan_to_num(r[a_ + 1:z_])
        days = cal[z_ - 1] - cal[a_]
        return float(np.prod(1 + x) ** (365.25 / days) - 1)

    rows, tops = [], []
    for (u, br, rule, how) in SCREEN_VARIANTS:
        vname = f"{u}/{br}/{rule}/{how}"
        # yearly exact decomposition
        yr = []
        prev = None
        last_cat = {}
        held_spx = collections.defaultdict(list)
        stock = collections.defaultdict(float)
        stock_main = collections.defaultdict(float)
        for Y in sim.years:
            pp = Pp[Y]
            if pp["e1"] <= pp["e0"]:
                continue
            Lh = pp["e1"] - pp["e0"]
            labs, w = sel_of(u, br, rule, how, Y)
            R_spy = sv.SV[pp["e1"]] / sv.SV[pp["e0"]] - 1
            row = {"year": Y, "days": Lh, "spy": R_spy}
            if len(labs):
                rr = sim.pos[Y].loc[labs].values
                Ri = pp["M"][rr, Lh] - 1
                syms = list(b.loc[labs, "symbol"])
                new = dict(zip(syms, w))
                row["gross"] = float(w @ Ri)
            else:
                Ri, syms, new = np.array([]), [], {sv.SPYKEY: 1.0}
                row["gross"] = R_spy
            tw = {}
            for s in set(new) | set(prev or {}):
                tw[s] = abs(new.get(s, 0) - (prev or {}).get(s, 0)) if prev is not None else new.get(s, 0)
            symcat = {s: {sch: lab[sch].loc[l_] for sch in SCHEMES} for s, l_ in zip(syms, labs)}
            for sch in SCHEMES:
                for sl in SCHEMES[sch]:
                    row[f"{sch}:w_{sl}"] = 0.0
                    row[f"{sch}:c_{sl}"] = 0.0
                row[f"{sch}:c_spy_parking"] = 0.0
            for s, wi, ri in zip(syms, w, Ri):
                for sch in SCHEMES:
                    sl = symcat[s][sch]
                    row[f"{sch}:w_{sl}"] += wi
                    row[f"{sch}:c_{sl}"] += wi * (ri - R_spy)
                stock[s] += wi * (ri - R_spy)
                if Y >= 2012:
                    held_spx[s].append(symcat[s]["spx"] == "in_spx")
                    stock_main[s] += wi * (ri - R_spy)
            for s, t in tw.items():
                cst = sv.COST * t * (1 + row["gross"])
                for sch in SCHEMES:
                    if s in symcat:
                        sl = symcat[s][sch]
                    elif s == sv.SPYKEY:
                        sl = "spy_parking"
                    else:
                        sl = (last_cat.get(s) or {}).get(sch, "spy_parking")
                    row[f"{sch}:c_{sl}"] -= cst
                stock[s] -= cst
                if Y >= 2012:
                    stock_main[s] -= cst
            row["cost"] = sv.COST * sum(tw.values())
            row["net"] = (1 + row["gross"]) * (1 - row["cost"]) - 1
            yr.append(row)
            # drifted weights for the next rebalance
            if len(labs):
                V = 1 + row["gross"]
                alive = pp["alive1"][rr]
                prev = {}
                for s, wi, ri, al in zip(syms, w, Ri, alive):
                    k = s if al else sv.SPYKEY
                    prev[k] = prev.get(k, 0) + wi * (1 + ri) / V
                last_cat = symcat
            else:
                prev = {sv.SPYKEY: 1.0}
                last_cat = {}
        Yd = pd.DataFrame(yr).set_index("year")
        Yd.to_csv(a.scratch / "ioi" / f"screen_{vname.replace('/', '_')}.csv")
        # standalone sleeves (daily, compounded, net)
        sl_r = {}
        for sch in SCHEMES:
            for sl in SCHEMES[sch]:
                def wf(Y, sch=sch, sl=sl):
                    labs, w = sel_of(u, br, rule, how, Y)
                    if not len(labs):
                        return labs, w
                    m = (lab[sch].loc[labs] == sl).values
                    if not m.any():
                        return labs[:0], np.array([])
                    return labs[m], w[m] / w[m].sum()
                gr, ne, _ = sim.run(1, wf)
                sl_r[(sch, sl)] = ne
        gr_all, ne_all, _ = sim.run(1, lambda Y: sel_of(u, br, rule, how, Y))
        qqq = spy_series(a.scratch, "QQQ")
        q_d = np.array([at(qqq, d) for d in cal])
        q_d = np.r_[0.0, q_d[1:] / q_d[:-1] - 1]
        for pl, y0, y1 in (("MAIN 2012-latest", 2012, None), ("FULL 1999-latest", 1999, None),
                           ("2019-latest", 2019, None)):
            a_ = sv.entry_index(y0) - g0
            z_ = len(ne_all)
            full = Yd[(Yd.index >= y0) & (Yd["days"] >= 240)]
            exc = full["net"] - full["spy"]
            spy_c = cagr_d(spy_d, a_, z_)
            for sch in SCHEMES:
                rows.append({"variant": vname, "scheme": sch, "period": pl, "sleeve": "TOTAL",
                             "years": len(full), "cagr": cagr_d(ne_all, a_, z_), "spy_cagr": spy_c,
                             "qqq_cagr": cagr_d(q_d, a_, z_), "excess_cagr_vs_spy": cagr_d(ne_all, a_, z_) - spy_c,
                             "excess_cagr_vs_qqq": cagr_d(ne_all, a_, z_) - cagr_d(q_d, a_, z_),
                             "contrib_ann": exc.mean(), "contrib_t": exc.mean() / (exc.std(ddof=1) / math.sqrt(len(exc))),
                             "contrib_share": 1.0, "avg_weight": 1.0})
                for sl in SCHEMES[sch] + ["spy_parking"]:
                    c = full.get(f"{sch}:c_{sl}", pd.Series(0.0, index=full.index)).fillna(0.0)
                    wv = full.get(f"{sch}:w_{sl}", pd.Series(0.0, index=full.index)).fillna(0.0)
                    r = {"variant": vname, "scheme": sch, "period": pl, "sleeve": sl, "years": len(full),
                         "years_held": int((wv > 0).sum()), "avg_weight": float(wv.mean()),
                         "contrib_ann": float(c.mean()),
                         "contrib_t": float(c.mean() / (c.std(ddof=1) / math.sqrt(len(c)))) if c.std() > 0 else np.nan,
                         "contrib_share": float(c.mean() / exc.mean()) if exc.mean() > 0 else np.nan}
                    if sl != "spy_parking":
                        ne = sl_r[(sch, sl)]
                        r.update({"cagr": cagr_d(ne, a_, z_), "spy_cagr": spy_c, "qqq_cagr": cagr_d(q_d, a_, z_),
                                  "excess_cagr_vs_spy": cagr_d(ne, a_, z_) - spy_c,
                                  "excess_cagr_vs_qqq": cagr_d(ne, a_, z_) - cagr_d(q_d, a_, z_)})
                    rows.append(r)
        tot = sum(v for v in stock_main.values())
        for rank, (s, v) in enumerate(sorted(stock_main.items(), key=lambda kv: -kv[1])[:10], 1):
            h = held_spx.get(s, [])
            tops.append({"variant": vname, "rank": rank, "symbol": s.replace(".US", ""), "contrib_sum_2012_on": v,
                         "share_of_total_contrib": v / tot if tot > 0 else np.nan, "years_held_2012_on": len(h),
                         "years_held_in_spx": int(sum(h)), "in_spx_first_year_held": h[0] if h else None})
        print(f"  {vname} {time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "screen_sleeves.csv", index=False, float_format="%.5g")
    pd.DataFrame(tops).to_csv(OUT / "screen_top_contributors.csv", index=False, float_format="%.5g")
    print(f"screen done {time.time() - t0:.0f}s", flush=True)


# ================================================================ 4. base rates
def stage_base(a, ctx=None):
    import sa_quant_replica as saq
    t0 = time.time()
    if ctx is None:
        saq.SPYG = saq.load_spy(a.scratch / "letter" / "eod" / "SPY.json")
        P, R, cl, E, spy_m, iwm_m, spy, true_me = saq.prepare(a)
        months = [m for m in sorted(E) if saq.ym_of(m) >= saq.RATE_START]
        qqq = saq.load_spy(a.scratch / "letter" / "eod" / "QQQ.json")
        qqq_m = {m: saq.series_at(qqq, v[1]) / saq.series_at(qqq, v[0]) - 1 for m, v in E.items()}
        spx, ndx = load_membership(a)
        cat = categories(R, spx, ndx)
    else:
        P, R, E, spy_m, qqq_m, months, cat = ctx
    R = R[R["me"].isin(months)].copy()
    R["spx"] = [cat[m][s][0] == "in_spx" for m, s in zip(R["me"], R["symbol"])]
    R["ndx"] = [cat[m][s][2] == "in_ndx" for m, s in zip(R["me"], R["symbol"])]
    R["cat3"] = [cat[m][s][1] for m, s in zip(R["me"], R["symbol"])]
    # forward 12-month return from the panel's monthly returns (missing months earn SPY)
    pos = {m: k for k, m in enumerate(months)}
    ret = {(s, m): r for s, m, r in zip(P["symbol"], P["me"], P["ret"]) if m in pos}
    fwd = []
    for s, m in zip(R["symbol"], R["me"]):
        k = pos[m]
        if k + 12 > len(months):
            fwd.append(np.nan)
            continue
        g = 1.0
        for mm in months[k:k + 12]:
            r = ret.get((s, mm), np.nan)
            g *= 1 + (r if np.isfinite(r) else spy_m[mm])
        fwd.append(g - 1)
    R["fwd12"] = fwd
    spy12 = {}
    for m in months:
        k = pos[m]
        spy12[m] = np.prod([1 + spy_m[mm] for mm in months[k:k + 12]]) - 1 if k + 12 <= len(months) else np.nan
    R["spy12"] = R["me"].map(spy12)
    rows = []
    X0 = R[np.isfinite(R["fwd12"])]
    for pl, lo, hi in PERIODS[:2]:
        X = X0[(X0["ym"] >= lo) & (X0["ym"] <= hi)]
        X = X.assign(top1=X.groupby("me")["fwd12"].rank(ascending=False, pct=True) <= 0.01,
                     dbl=X["fwd12"] > 1.0, gain=X["mcap"] * X["fwd12"],
                     xgain=X["mcap"] * (X["fwd12"] - X["spy12"]))
        for grp_name, gcol in (("spx", "spx"), ("ndx", "ndx"), ("spy_qqq", None), ("spx3", "cat3")):
            if gcol == "cat3":
                keys = X["cat3"]
            elif gcol:
                keys = np.where(X[gcol], SCHEMES[grp_name][0], SCHEMES[grp_name][1])
            else:
                keys = np.where(X["spx"] | X["ndx"], "in_spx_or_ndx", "in_neither")
            X = X.assign(_k=keys)
            for k_, g in X.groupby("_k"):
                rows.append({
                    "period": pl, "scheme": grp_name, "sleeve": k_,
                    "share_of_stock_months": len(g) / len(X),
                    "share_of_start_mcap": g["mcap"].sum() / X["mcap"].sum(),
                    "share_of_doublers_count": g["dbl"].sum() / X["dbl"].sum(),
                    "share_of_doublers_start_mcap": g.loc[g["dbl"], "mcap"].sum() / X.loc[X["dbl"], "mcap"].sum(),
                    "share_of_doublers_dollar_gain": g.loc[g["dbl"], "gain"].sum() / X.loc[X["dbl"], "gain"].sum(),
                    "share_of_top1pct_count": g["top1"].sum() / X["top1"].sum(),
                    "share_of_top1pct_dollar_gain": g.loc[g["top1"], "gain"].sum() / X.loc[X["top1"], "gain"].sum(),
                    "share_of_all_dollar_gains": g["gain"].sum() / X["gain"].sum(),
                    "prob_double_12m": g["dbl"].mean(), "prob_top1pct": g["top1"].mean(),
                    "mean_fwd12_ew": g["fwd12"].mean(), "median_fwd12": g["fwd12"].median(),
                    "share_beating_spy_12m": (g["fwd12"] > g["spy12"]).mean()})
    pd.DataFrame(rows).to_csv(OUT / "base_rates_winners.csv", index=False, float_format="%.5g")
    # EW / CW returns of inside vs outside (liquid universe 'all'), overall and by size bucket
    eng = saq.Engine(R, spy_m, months)
    out = []
    for univ in ["all", "large", "mid", "small", "ap"]:
        for k in ("EW", "CW"):
            W = saq.holdings_simple(R, univ, k)
            for sch in ("spx", "spx3", "ndx", "spy_qqq"):
                for sl in SCHEMES[sch]:
                    Wk = sleeve_weights(W, cat, sch, sl)
                    if not any(v for v in Wk.values()):
                        continue
                    o = eng.run(Wk)[0].set_index("me")["net"]
                    for pl, lo, hi in PERIODS:
                        pm = saq.period_months(months, lo, hi)
                        held = [m for m in pm if Wk.get(m)]
                        sp = pd.Series(spy_m).loc[pm]
                        out.append({"universe": univ, "weighting": k, "scheme": sch, "sleeve": sl, "period": pl,
                                    "months_nonempty": len(held), "avg_names": np.mean([len(Wk[m]) for m in held])
                                    if held else 0, "cagr": cagr_m(o.loc[pm]), "spy_cagr": cagr_m(sp),
                                    "qqq_cagr": cagr_m(pd.Series(qqq_m).loc[pm]),
                                    "excess_vs_spy": cagr_m(o.loc[pm]) - cagr_m(sp), "t_vs_spy": nw_t(o.loc[pm] - sp)})
    pd.DataFrame(out).to_csv(OUT / "base_rates_sleeve_returns.csv", index=False, float_format="%.5g")
    # validation: cap-weighted matched members vs SPY / QQQ (no liquidity filter, gross)
    val = []
    for idx, col, bm in (("spx", "spx", spy_m), ("ndx", "ndx", qqq_m)):
        rs = []
        for m, g in R.groupby("me"):
            g = g[g[col] & np.isfinite(g["ret"])]
            if len(g):
                rs.append((m, float(np.average(g["ret"], weights=g["mcap"])), len(g)))
        V = pd.DataFrame(rs, columns=["me", "r", "n"]).set_index("me")
        for pl, lo, hi in PERIODS:
            pm = [m for m in saq.period_months(months, lo, hi) if m in V.index]
            b_ = pd.Series(bm).loc[pm]
            d = V.loc[pm, "r"] - b_
            val.append({"index": idx, "period": pl, "avg_matched_members": V.loc[pm, "n"].mean(),
                        "cw_matched_cagr": cagr_m(V.loc[pm, "r"]), "etf_cagr": cagr_m(b_),
                        "corr_monthly": float(np.corrcoef(V.loc[pm, "r"], b_)[0, 1]),
                        "tracking_error_ann": float(d.std() * math.sqrt(12))})
    pd.DataFrame(val).to_csv(OUT / "membership_validation.csv", index=False, float_format="%.5g")
    print(f"base done {time.time() - t0:.0f}s", flush=True)


# ================================================================ summary
NOTES_ZH = """
## 结论(先说答案)

**问题:只看美股,超额收益是不是都来自指数(SPY / QQQ)内部,而不是指数外?**

**答案:不是,而且对 SA 的真实产品恰恰相反。** 要分三层看:

1. **按「超额的美元从哪里来」——SA 的真实推荐主要来自指数外。** 真实 Alpha Picks 110 次推荐(2022-07 至今,每只等额,
   从推荐后第一个可交易价格起算)里,推荐当天在标普 500 内的 34 次(31%),平均超额 +4.4%(中位 +1.2%,t 0.5),
   只贡献了全部超额美元的 **4%**;不在标普 500 的 76 次平均超额 +53%(中位 **-12%**,t 2.2),贡献 **96%**。
   贡献最大的 7 只(APP、CLS、POWL、SMCI、STRL、MOD、EAT,合计约等于全部净超额:101%)推荐时**全都不在标普 500,也不在纳指 100**;
   第一只指数内的是第 8 名 MU。SMCI(2024-03)、APP(2025)是涨完一大段之后才进的标普 500。没有一只推荐是「只在纳指 100、
   不在标普 500」的,所以「SPY 或 QQQ 内」和「标普 500 内」结果一样。Steven Cress 年度 Top 10(2022-2026,48 只):
   指数内 13 只,平均超额 +28%(t 1.8),贡献 19%;指数外 35 只,平均 +46%(中位只有 +9%,t 2.0),贡献 **81%**
   (APP、SMCI、CLS×2、MOD 是前 5,合计 74%)。
2. **按「每单位仓位的效率」和 2012 年以来的长期复制——指数内更好,指数外整体拖后腿。** SA Quant 复制(2012 至今,扣成本):
   - AP 股票池 / 全市场里,AP 仿制和前 20 名只有 13-22% 仓位在标普 500 内,但指数内子组合单独跑年化 **+1.6% 到 +4.2% vs SPY**
     (t 0.6-1.1),指数外子组合 **-4.7% 到 -8.1%**(t -0.8 到 -1.8)。全市场 AP 仿制总超额 -6.8%/年,其中指数内贡献 +0.7%/年,
     指数外 -5.7%/年(t -2.0)。Strong Buy 和 AP 仿制不限期在两边都略负。
   - 但这主要是因为**指数外的股票池本身就弱**:2012 年以来标普 500 外的股票等权年化 9.5%、市值加权 10.1%,
     比 SPY(14.2%)每年落后 4-5 个百分点;指数内等权 12.9%、市值加权 14.6%。和同分组基准比,选股本身的超额:
     前 20 名和 AP 仿制在指数内 +1.2% 到 +3.8%(相对指数内市值加权,t ≤ 1.0),在指数外 -1.4% 到 -4.0%;
     Strong Buy 在指数内 -2.6%、指数外约 0;AP 仿制不限期在指数内 -1% 到 -2%、指数外 +1%。都不显著(|t| ≤ 1.3)。
   - 大盘组(> $100 亿)76-87% 仓位在标普 500 内:AP 仿制总超额 +1.6%/年,其中指数内贡献 +1.4%(t 0.8),指数外 +0.5%;
     前 20 名的指数外部分(大盘但不在标普 500,如上市不久或未盈利的公司)年化只有 6.9%,拖累 -1.3%/年。
   - AP 时代(2022-06 至今)情况变了:AP 池的 AP 仿制 +9.8%/年 vs SPY,指数内贡献 +3.5%(t 1.8,权重 17%),
     指数外 +6.0%(t 1.1,权重 83%),即 37% / 63%;按单位仓位,指数内仍然更高(子组合 +19% vs +7% 对 SPY)。
3. **巴菲特筛选:有超额的版本 99% 来自指数内,但那是因为它们本来就几乎全在指数内。** S3 q7 v0.5 市值加权(U3)
   97.7% 仓位在标普 500 内,+2.4%/年的超额 99% 来自指数内,主要是 AAPL、GOOGL(各占约 73%)、MSFT,全部是标普 500 成分;
   5% 上限版本 -0.3%/年(指数内贡献 -1.5%/年)。现行短名单 S0 等权 99.8% 在指数外,-3.4%/年。S5 市值加权 +2.0%,
   NVDA/AAPL/GOOGL 是前 3,也都在指数内。
4. **基础比例:指数外是「彩票池」。** 2012 年以来,12 个月内翻倍的股票(股票-月)**95% 在标普 500 之外**(标普 500 只占
   股票数的 15%);指数外股票的翻倍概率 5.4%,指数内只有 1.7%。12 个月收益前 1% 的股票 98% 在指数外。但这些多是小票:
   按期初市值算,翻倍股的 65%、翻倍带来的美元收益的 61% 在标普 500 内;所有股票的美元收益中 86% 来自标普 500 内
   (它们占期初市值的 80%)。收益分布:指数外 12 个月中位数 +6.0%、指数内 +11.5%,但均值几乎一样(13.6% vs 14.1%)——
   指数外靠少数大涨股把平均数拉上去,典型的一只是跑输的。前 1000 大但不在标普 500 的股票(Russell 1000 代理)也一样弱
   (等权 9.3%,市值加权 9.8%)。

**一句话:** 「超额来自一小部分涨飞的股票」是对的,但这些股票在 SA 买入时**大多在指数外**,它们是涨着涨着才进了指数。
指数外的平均股票(和平均推荐)是跑输的,中位推荐是亏的;只有在 2022-2025 这种动量/AI 行情里,少数右尾股票才把整体拉成正超额。
2012 年以来的长期复制里,指数外选股整体是负贡献,指数内选股略正。对 QQQ 来说几乎所有子组合都跑输(2012 年以来 QQQ 18.5%/年)。

**注意事项:**
- 成分数据:标普 500 用 fja05680/sp500 的每日成分表(到 2026-08-18,之后的调整没有),纳指 100 用 n100tickers 数据文件
  (2003-2026-11)。代码映射见文档字符串;改名用价格连续性识别(rename_map.csv)。检验:匹配到的标普 500 成分市值加权
  对 SPY 年化 14.6% vs 14.2%,跟踪误差 0.5%,相关 0.999;纳指 100 对 QQQ 跟踪误差 2.3%(外国公司不在我们的股票池)。
- 我们的美股池只有美国注册公司(MDT、ACN、ETN、CB、AON、LIN 等约 20 家标普成分本来就不在池里),并且缺少一些已退市大公司的财报
  (2012 年每月约 59 家标普成分缺失,如 XLNX、PXD、TIF、TWX;2020 年后降到 < 15 家)。这是所有策略共同的股票池缺口,不是成分判断错误。
- 真实 Alpha Picks 和 Cress Top 10 没有扣交易成本;Cress 只有年度名单(returns.csv 不含 H2 名单),VRNA 无价格被剔除;
  推荐数量少(110 / 48),t 值只是参考。
- 「前 1000 大」是我们股票池按时点市值排的前 1000 名,不是真正的 Russell 1000。
- 12 个月前瞻收益里,退市后按 SPY 计(对破产股偏乐观,和复制回测的规则一样)。
"""


def pc(x, nd=1, sign=True):
    if x is None or not np.isfinite(x):
        return ""
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def f2(x, nd=2):
    return "" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in r) + " |")
    return "\n".join(out)


def stage_summary(a):
    S = pd.read_csv(OUT / "saq_sleeves.csv")
    UZ = {"micro": "微盘", "small": "小盘", "mid": "中盘", "large": "大盘", "ap": "AP 池", "all": "全部"}
    KZ = {"SB": "Strong Buy", "top20": "前 20", "AP": "AP 仿制 12 个月", "APb": "AP 仿制不限期",
          "EW": "同组等权", "CW": "同组市值加权"}
    parts = [f"# 超额收益来自指数内还是指数外?(scripts/index_inside_outside.py)\n\n生成日期 {dt.date.today()}。"
             "成分股按**组合形成日**的时点成分判断(SMCI、VST 2024 年才进标普 500,之前持有算「指数外」)。\n",
             NOTES_ZH]
    tabs = [("spx", "MAIN 2012-latest", "标普 500 内 / 外,2012 至今", None),
            ("spx", "AP era 2022-06-latest", "标普 500 内 / 外,AP 时代 2022-06 至今", ["ap", "all", "large", "mid"]),
            ("spx3", "MAIN 2012-latest", "标普 500 / 前 1000 大但不在标普 / 其余,2012 至今", ["ap", "all", "large", "mid"]),
            ("spy_qqq", "MAIN 2012-latest", "标普 500 或纳指 100 内 / 两者都不在,2012 至今", ["ap", "all", "large"])]
    for sch, per, title, univs in tabs:
        x = S[(S["scheme"] == sch) & (S["period"] == per) & (S["universe"].isin(univs or list(UZ)))]
        if univs:
            x = x[x["strategy"].isin(["SB", "top20", "AP", "APb", "CW"])]
        t = []
        for (u, k), g in x.groupby(["universe", "strategy"], sort=False):
            tot = g[g["sleeve"] == "TOTAL"].iloc[0]
            for _, r in g[g["sleeve"] != "TOTAL"].iterrows():
                ok = r["months_held"] >= 0.5 * r["months"]
                t.append({"股票池": UZ[u], "策略": KZ[k], "总超额 vs SPY": pc(tot["excess_cagr_vs_spy"]),
                          "分组": SLEEVE_ZH[r["sleeve"]], "平均权重": pc(r["avg_weight"], 0, False),
                          "贡献/年": pc(r["contrib_ann"]), "贡献 t": f2(r["contrib_t"], 1),
                          "占总超额": pc(r["contrib_share"], 0, False) if np.isfinite(r["contrib_share"]) else "(总超额 ≤ 0)",
                          "单独年化": pc(r["cagr"], 1, False) if ok else "(持有月 < 50%)",
                          "单独超额 vs SPY": pc(r["excess_cagr_vs_spy"]) if ok else "",
                          "t": f2(r["excess_t_vs_spy"], 1) if ok else "",
                          "vs QQQ": pc(r["excess_cagr_vs_qqq"]) if ok else "",
                          "vs 同组同分组等权": pc(r["excess_vs_bench_ew"]) if ok else "",
                          "vs 同组同分组市值加权": pc(r["excess_vs_bench_cw"]) if ok else "",
                          "t ": f2(r["t_vs_bench_cw"], 1) if ok else ""})
        parts.append(f"\n## SA Quant 复制:{title}(扣成本)\n\n" + md(pd.DataFrame(t)))
    T = pd.read_csv(OUT / "saq_top_contributors.csv")
    x = T[(T["strategy"].isin(["AP", "top20", "SB"])) & (T["universe"].isin(["all", "ap", "large"])) & (T["rank"] <= 8)]
    parts.append("\n## SA Quant 复制:最大贡献者(2012 至今,w × (r − SPY) 求和)\n\n" + md(pd.DataFrame({
        "股票池": x["universe"].map(UZ), "策略": x["strategy"].map(KZ), "名次": x["rank"], "代码": x["symbol"],
        "贡献合计": x["contrib_sum"].map(lambda v: pc(v)), "占总超额": x["share_of_total_excess_sum"].map(lambda v: pc(v, 0, False)),
        "首次持有": x["first_held"], "首次持有时分组": x["sleeve_when_first_held"].map(SLEEVE_ZH),
        "持有月中在标普 500 的比例": x["share_months_in_spx"].map(lambda v: pc(v, 0, False))})))
    Pk = pd.read_csv(OUT / "picks_sleeves.csv")
    x = Pk[Pk["scheme"].isin(["spx", "spy_qqq"])]
    parts.append("\n## 真实 Alpha Picks / Steven Cress Top 10(每只等额,推荐日成分)\n\n" + md(pd.DataFrame({
        "来源": x["source"], "分组": x["sleeve"].map(SLEEVE_ZH), "推荐数": x["picks"],
        "占推荐数": x["share_of_picks"].map(lambda v: pc(v, 0, False)),
        "平均超额 vs SPY": x["mean_excess_vs_spy"].map(pc), "中位超额": x["median_excess_vs_spy"].map(pc),
        "跑赢 SPY 比例": x["hit_rate_vs_spy"].map(lambda v: pc(v, 0, False)), "t": x["t_mean_excess"].map(lambda v: f2(v, 1)),
        "超额合计": x["sum_excess_vs_spy"].map(pc), "占总超额": x["share_of_total_excess"].map(lambda v: pc(v, 0, False))})))
    Tp = pd.read_csv(OUT / "picks_top_contributors.csv")
    x = Tp[Tp["rank"] <= 10]
    parts.append("\n### 最大贡献者(推荐日是否在指数内)\n\n" + md(pd.DataFrame({
        "来源": x["source"], "名次": x["rank"], "代码": x["symbol"], "推荐日": x["picked"],
        "收益": x["ret"].map(lambda v: pc(v, 0)), "超额 vs SPY": x["excess_vs_spy"].map(lambda v: pc(v, 0)),
        "占总超额": x["share_of_total_excess"].map(lambda v: pc(v, 0, False)),
        "推荐日在标普 500": x["in_spx_at_pick"].map({True: "是", False: "否"}),
        "推荐日在纳指 100": x["in_ndx_at_pick"].map({True: "是", False: "否"})})))
    Sc = pd.read_csv(OUT / "screen_sleeves.csv")
    x = Sc[(Sc["scheme"].isin(["spx", "spx3"])) & (Sc["period"] == "MAIN 2012-latest")]
    t = []
    for (v, sch), g in x.groupby(["variant", "scheme"], sort=False):
        tot = g[g["sleeve"] == "TOTAL"].iloc[0]
        for _, r in g[g["sleeve"] != "TOTAL"].iterrows():
            if r["sleeve"] == "spy_parking" and abs(r["avg_weight"]) < 1e-9 and abs(r["contrib_ann"]) < 1e-4:
                continue
            ok = r.get("years_held", 0) >= 0.5 * r["years"]
            t.append({"变体": v, "总超额 vs SPY": pc(tot["excess_cagr_vs_spy"]), "年度超额均值": pc(tot["contrib_ann"]),
                      "分组": SLEEVE_ZH.get(r["sleeve"], "空仓停在 SPY"), "平均权重": pc(r["avg_weight"], 0, False),
                      "贡献/年": pc(r["contrib_ann"]), "t": f2(r["contrib_t"], 1),
                      "占总超额": pc(r["contrib_share"], 0, False) if np.isfinite(r["contrib_share"]) else "(总超额 ≤ 0)",
                      "单独年化": pc(r.get("cagr"), 1, False) if ok else "(持有年 < 50%)",
                      "单独超额 vs SPY": pc(r.get("excess_cagr_vs_spy")) if ok else ""})
    parts.append("\n## 巴菲特筛选(2012-04 至今,净值,4 月 30 日成分)\n\n" + md(pd.DataFrame(t)))
    St = pd.read_csv(OUT / "screen_top_contributors.csv")
    x = St[(St["rank"] <= 5) & ~St["variant"].str.contains("BENCH")]
    parts.append("\n### 巴菲特筛选最大贡献者(2012 至今)\n\n" + md(pd.DataFrame({
        "变体": x["variant"], "名次": x["rank"], "代码": x["symbol"], "贡献合计": x["contrib_sum_2012_on"].map(pc),
        "占总贡献": x["share_of_total_contrib"].map(lambda v: pc(v, 0, False)),
        "持有年数": x["years_held_2012_on"], "其中在标普 500 的年数": x["years_held_in_spx"]})))
    B = pd.read_csv(OUT / "base_rates_winners.csv")
    x = B[B["period"] == "MAIN 2012-latest"]
    parts.append("\n## 基础比例:12 个月内翻倍的股票在哪里?(2012 至今,所有已评级美股 ≥ 5000 万美元)\n\n" + md(pd.DataFrame({
        "分组": x["sleeve"].map(SLEEVE_ZH), "占股票数": x["share_of_stock_months"].map(lambda v: pc(v, 0, False)),
        "占市值": x["share_of_start_mcap"].map(lambda v: pc(v, 0, False)),
        "翻倍概率": x["prob_double_12m"].map(lambda v: pc(v, 1, False)),
        "占翻倍股数": x["share_of_doublers_count"].map(lambda v: pc(v, 0, False)),
        "占翻倍股期初市值": x["share_of_doublers_start_mcap"].map(lambda v: pc(v, 0, False)),
        "占翻倍股美元收益": x["share_of_doublers_dollar_gain"].map(lambda v: pc(v, 0, False)),
        "占前 1% 股数": x["share_of_top1pct_count"].map(lambda v: pc(v, 0, False)),
        "占全部美元收益": x["share_of_all_dollar_gains"].map(lambda v: pc(v, 0, False)),
        "12 个月等权均值": x["mean_fwd12_ew"].map(lambda v: pc(v, 1)),
        "12 个月中位数": x["median_fwd12"].map(lambda v: pc(v, 1))})))
    Br = pd.read_csv(OUT / "base_rates_sleeve_returns.csv")
    x = Br[(Br["period"] == "MAIN 2012-latest") & Br["scheme"].isin(["spx", "spx3"])]
    parts.append("\n## 指数内 / 外本身的收益(2012 至今,流动性过滤后,月度再平衡,扣成本)\n\n" + md(pd.DataFrame({
        "股票池": x["universe"].map(UZ), "加权": x["weighting"].map({"EW": "等权", "CW": "市值加权"}),
        "分组": x["sleeve"].map(SLEEVE_ZH), "平均只数": x["avg_names"].map(lambda v: f"{v:.0f}"),
        "年化": x["cagr"].map(lambda v: pc(v, 1, False)), "超额 vs SPY": x["excess_vs_spy"].map(pc),
        "t": x["t_vs_spy"].map(lambda v: f2(v, 1))})))
    V = pd.read_csv(OUT / "membership_validation.csv")
    C = pd.read_csv(OUT / "membership_coverage.csv")
    cv = C[C["month"] >= "2012-01"].groupby("index")[["list_tickers", "matched_tickers", "unmatched_non_us",
                                                       "unmatched_other"]].mean().round(1).reset_index()
    parts.append("\n## 成分数据检验\n\n" + md(V.round(4)) + "\n\n每月平均(2012 至今):\n\n" + md(cv))
    (OUT / "summary_zh.md").write_text("\n".join(parts) + "\n")
    print("summary written")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stages", nargs="*", default=["membership", "saq", "picks", "screen", "base", "summary"])
    ap.add_argument("--scratch", type=Path, default=SCR)
    a = ap.parse_args()
    (a.scratch / "ioi").mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = None
    for st in a.stages:
        if st == "membership":
            stage_membership(a)
        elif st == "saq":
            ctx = stage_saq(a)
        elif st == "picks":
            stage_picks(a)
        elif st == "screen":
            stage_screen(a)
        elif st == "base":
            stage_base(a, ctx)
        elif st == "summary":
            stage_summary(a)


if __name__ == "__main__":
    main()

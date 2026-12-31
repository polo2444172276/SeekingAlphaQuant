"""Back-test the MVIS US Listed Semiconductor 25 rules (the index VanEck SMH tracks) from Dec 1998.

Question: would SMH-like rules also have done well before the current SMH launched (2011-12-20),
especially through the dot-com bust and 2008?

Rules replicated (MarketVector index guide, as quoted in SEC filings 424B2 of BMO / Bank of Montreal 2025-26):
  * universe: US exchange-listed common stocks and ADRs deriving >= 50% (25% for current members) of
    revenue from semiconductors / semiconductor equipment
  * size / liquidity: non-members full mcap > $150m, 3-month ADV >= $1m at the current and the two previous
    review cut-offs, >= 250k shares traded per month over the last 6 months; members: mcap > $75m,
    3m ADV >= $0.2m (2 of 3 cut-offs) and ADV >= $0.6m (1 of 3) or 200k shares/month
  * free float >= 10% (new) / 5% (members)
  * selection (semi-annual, March and September): largest 50 by full mcap -> rank by free-float mcap and by
    3m ADV, add the ranks, sort; top 10 in, then current members ranked 11-40, then fill to 25
  * weighting (quarterly, Mar/Jun/Sep/Dec): free-float mcap; Large-Weights = names > 4.5% (at least 5, at
    most 10); if Large-Weights > 50% they are scaled to 50% (Small-Weights to 50%); within Large: max 20%,
    min 5%; within Small: max 4.5%; excess redistributed pro rata inside the group
  * cut-off: last business day of Feb/May/Aug/Nov; cap factors with prices of the Wednesday before the second
    Friday; implemented at the close of the third Friday of Mar/Jun/Sep/Dec
  * a deleted stock (merger, delisting) is not replaced; its weight goes pro rata to the others

Data (see data/semis_backtest/summary_zh.md for caveats):
  * prices: EODHD raw parts in Supabase Storage (eodhd/eod/exchange=US) + cached EODHD calls for extras
  * shares outstanding: EODHD quarterly outstandingShares (split-adjusted, lagged 45 days) and, for names
    without it (mostly delisted ones), shares parsed from SEC 10-K/10-Q/20-F cover pages (point in time by
    filing date) and dei:EntityCommonStockSharesOutstanding
  * universe: EODHD GICS sub-industry / industry "Semiconductors", "Semiconductor (Materials &) Equipment"
    plus delisted names found by name in EODHD's delisted list; solar, bitcoin-miner ASIC makers and
    duplicate ticker histories removed by hand (lists below)

Usage: python scripts/semis_index_data.py all      (inputs: Storage parts, universe, EODHD extras, SEC shares)
       python scripts/semis_index_backtest.py [--work DIR] [--report-only]
Results and a Chinese write-up: data/semis_backtest/ (summary_zh.md).
"""
import argparse
import json
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "semis_backtest"
START_SEL = "1998-12-18"        # first (initial) selection, index starts the next day
END = "2026-12-29"              # last date with stock prices in the Storage parts

# ---------------- universe judgement ----------------
EXCLUDE = {
    # solar / non-semis that EODHD tags as semiconductors
    "ESLRQ.US", "TSL_old.US", "JASO.US", "HQCL.US", "YGE.US", "CSUN.US", "ENERQ.US", "DQ.US", "SDLI.US",
    "MMAT.US", "LEXR.US", "SMOD.US", "SMOD1.US", "WOLF_old1.US", "IPGP.US", "KOPN.US", "LASR.US",
    "CAN.US", "ICG.US", "BTCT.US", "OIIM.US", "DPMI.US", "FABC.US", "MOSY.US", "ADNWW.US", "NVTSW.US", "LAESV.US", "OLED.US", "ATE.US", "ASMI.US",
    "SPIR_old.US", "SEV_old.US", "AFCO_old.US", "CSRE_old2.US", "GIG1.US", "EMAN.US",
    # duplicate histories of the same company (kept: QRVO from 2015, CREE, ONTO, XCRA, PENG, CHRT, FABC, ON)
    "WOLF_old2.US", "NANO_old.US", "LTXC.US", "SGH.US", "GFS_old.US", "LDIS.US", "ONNN.US",
}
EXTRA = ["BBRC_old.US", "SILI.US", "DPMI.US", "SNPS.US", "CDNS.US", "ALSC.US", "SIGM.US", "TRIDQ.US",
         "IFNNY.US", "ARM.LSE"]
EDA = {"SNPS.US", "CDNS.US"}
# eligibility windows (US exchange listing or semis revenue share >= 50%)
WINDOW = {
    "QCOM.US": ("2000-09-01", None),      # handset/infrastructure businesses sold 1999-2000
    "QRVO.US": ("2015-01-02", None),      # before that the series is RF Micro Devices (kept as RFMD.US)
    "IFNNY.US": ("2000-03-13", "2009-04-20"),  # NYSE ADR IFX until April 2009, OTC afterwards
    "ARM.LSE": ("2009-07-24", "2016-09-02"),   # proxy for the Nasdaq ADR ARMH (LSE price x GBPUSD)
}
# approximate free-float factors (controlling holders); everything else 1.0
FREE_FLOAT = [
    ("SILI.US", None, None, 0.20),            # Vishay owned ~80%
    ("AGR_old.US", None, "2002-06-01", 0.42),  # Lucent kept ~58% until the June 2002 spin-off
    ("FSL_old.US", None, "2004-12-02", 0.32),  # Motorola held ~68% until the Dec 2004 spin-off
    ("FSL.US", None, "2013-06-01", 0.25),      # private-equity owners after the 2011 IPO
    ("NXPI.US", None, "2013-06-01", 0.35),     # private-equity owners after the 2010 IPO
    ("AVGO.US", None, "2011-06-01", 0.50),     # Silver Lake / KKR after the 2009 IPO
    ("IFNNY.US", None, "2001-06-01", 0.30),    # Siemens held ~70% in 2000
    ("IFNNY.US", "2001-06-01", "2006-05-01", 0.60),
    ("ON.US", None, "2005-06-01", 0.45),       # TPG
    ("FCS.US", None, "2001-06-01", 0.60),
    ("GFS.US", None, None, 0.20),              # Mubadala ~80%
    ("ARM.US", None, None, 0.10),              # SoftBank ~90%
]
# ADS ratios for SEC cover counts, which are in ordinary shares
ADS_RATIO = {"CHRT.US": 10, "SPIL.US": 5, "SPRD.US": 3, "ACTS_old.US": 6, "VIMC.US": 4}
# manual level fixes checked against known market caps (Chartered: ADS ratio and the 2008 share
# consolidation leave the estimate 10x too high; true ~ $12bn in March 2000, ~ $2bn in 2007)
MCAP_FIX = {"CHRT.US": 0.1}
ARM_SHARES = 1.40e9      # ARM Holdings plc ordinary shares 2009-2016 (~1.33-1.41bn)


def load_prices(work):
    c = duckdb.connect()
    info = pd.read_csv(work / "work/cands_info.csv")
    syms = sorted((set(info.symbol) | set(EXTRA)) - EXCLUDE)
    q = ",".join(f"'{s}'" for s in syms)
    cache = work / "work/panel_cache.parquet"
    if not cache.exists():
        allq = ",".join(f"'{s}'" for s in sorted(set(info.symbol) | set(EXTRA)))
        c.sql(f"copy (select symbol, date, close, adjusted_close adj, volume::double volume "
              f"from '{work}/raw/eod/*.parquet' where symbol in ({allq}) and date >= '1997-06-01') "
              f"to '{cache}' (format parquet)")
    px = c.sql(f"select * from '{cache}' where symbol in ({q}) and date <= '{END}'").df()
    extra = []
    for s in syms:
        f = work / f"cache/eodhd/eod_{s}.json"
        if s in set(px.symbol) or not f.exists():
            continue
        d = pd.DataFrame(json.load(open(f)))
        d["symbol"] = s
        d["volume"] = d["volume"].astype(float)
        extra.append(d.rename(columns={"adjusted_close": "adj"})[["symbol", "date", "close", "adj", "volume"]])
    px = pd.concat([px] + extra, ignore_index=True)
    px["date"] = pd.to_datetime(px["date"])
    px["volume"] = px["volume"].astype(float)
    px = px[(px.date >= "1997-06-01") & (px.date <= END)].drop_duplicates(["symbol", "date"])
    # ARM.LSE: pence -> USD
    fx = pd.DataFrame(json.load(open(work / "cache/eodhd/eod_GBPUSD.FOREX.json")))
    fx = fx.assign(date=pd.to_datetime(fx.date)).set_index("date")["close"]
    m = px.symbol == "ARM.LSE"
    f = px.loc[m, "date"].map(fx).ffill().values / 100.0
    px.loc[m, ["close", "adj"]] = px.loc[m, ["close", "adj"]].values * f[:, None]
    px.loc[m, "volume"] = px.loc[m, "volume"] / 3.0 * 0.5     # ADS units, roughly half the LSE turnover
    return px, info


def wide(px, col):
    return px.pivot(index="date", columns="symbol", values=col).sort_index()


def split_factor(close, adj):
    """F[t] = product of split ratios after t (detected as >20% jumps in close/adj)."""
    r = (close / adj).ffill()
    j = r / r.shift(1)
    ev = (j > 1.2) | (j < 1 / 1.2)
    inv = pd.DataFrame(np.where(ev, 1 / j, 1.0), index=close.index, columns=close.columns)
    # F[t] = prod_{s > t} inv[s]
    logs = np.log(inv.fillna(1.0))
    rev = logs[::-1].cumsum()[::-1] - logs
    return np.exp(rev)


SPLITS = np.array([2, 3, 1.5, 4, 5, 10, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 6, 1 / 8, 1 / 10, 1 / 15, 1 / 20])


def sec_split_free(x):
    """Raw SEC share counts -> units of the last filing, by undoing jumps that match a split ratio."""
    r = (x / x.shift(1)).fillna(1.0)
    f = np.ones(len(x))
    for i, v in enumerate(r.values):
        k = np.abs(np.log(v / SPLITS))
        if k.min() < 0.03:
            f[i] = SPLITS[k.argmin()]
    after = np.cumprod(f[::-1])[::-1]          # product of ratios at or after i
    later = np.append(after[1:], 1.0)          # product strictly after i
    return x * later


def load_mcap(work, info, dates, sadj_close):
    """Daily full market cap (USD) per symbol, point in time.

    EODHD quarterly outstandingShares (split-adjusted, available 45 days after quarter end) x split-adjusted
    price. Where EODHD has no count (mostly delisted names), SEC cover-page counts are used (available at the
    filing date): split jumps undone, units tied to EODHD where both overlap, then checked against the
    10-K cover's 'aggregate market value held by non-affiliates' (AMV): if the estimate is off by more than
    a factor 2.5 (taking AMV ~ 95% of full mcap; the AMV parse is too noisy for finer corrections), the AMV-implied level is used until the next 10-K. That
    catches price series adjusted for spin-offs (Conexant, Cypress) and unit errors.
    """
    c = duckdb.connect()
    syms = list(sadj_close.columns)
    q = ",".join(f"'{s}'" for s in syms)
    eod_sh = {}
    for s, j in c.sql(f"select symbol, json from '{work}/raw/fund/*.parquet' where symbol in ({q}) "
                      f"order by fetched_at").fetchall():
        d = json.loads(j)
        qd = (d.get("outstandingShares") or {}).get("quarterly") or {}
        if isinstance(qd, dict) and qd:
            ser = pd.Series({pd.Timestamp(v["dateFormatted"]) + pd.Timedelta(days=45): float(v["shares"])
                             for v in qd.values() if v.get("shares")})
            ser = ser[ser > 0].sort_index()
            eod_sh[s] = ser[~ser.index.duplicated()]
    sec = pd.read_csv(work / "work/sec_shares_raw.csv")
    amv = pd.read_csv(work / "work/sec_amv.csv")
    amv["d"] = pd.to_datetime(amv.amv_date, errors="coerce").fillna(
        pd.to_datetime(amv.filing_date) - pd.Timedelta(days=60))
    cik_of = {r.symbol: int(r.cik) for r in info.itertuples() if pd.notna(r.cik)}
    out, notes = {}, []

    def daily(ser):
        return ser.reindex(dates.union(ser.index)).ffill().reindex(dates)

    for s in syms:
        px = sadj_close[s]
        eod = daily(eod_sh[s]) if s in eod_sh else None
        secm = None
        if s in cik_of:
            x = sec[(sec.cik == cik_of[s]) & sec.shares.notna() & ~sec.form.str.startswith("dei")].copy()
            x["d"] = pd.to_datetime(x.filing_date, errors="coerce")
            x = x.dropna(subset=["d"])
            x = x[x.shares > 1e5].groupby("d").shares.median().sort_index()
            if len(x) >= 2:
                med = x.rolling(5, center=True, min_periods=1).median()
                x = x[(np.log(x / med)).abs() < 0.4]
                x = sec_split_free(x) / ADS_RATIO.get(s, 1)
                sh = daily(x)
                if eod is not None:
                    both = sh.notna() & eod.notna()
                    if both.sum() > 60:
                        sh = sh * float((eod[both] / sh[both]).median())
                m = sh.bfill() * px
                # AMV check
                a_ = amv[amv.cik == cik_of[s]].sort_values("d")
                corr = pd.Series(np.nan, index=dates)
                ks = []
                for r in a_.itertuples():
                    i = dates.searchsorted(r.d)
                    if i >= len(dates) or pd.isna(m.iloc[i]) or m.iloc[i] <= 0:
                        continue
                    ks.append((dates[i], r.amv / 0.95 / m.iloc[i]))
                if ks:
                    kv = pd.Series([k for _, k in ks], index=[d for d, _ in ks])
                    kv = kv[~kv.index.duplicated()]
                    kv = kv.rolling(3, center=True, min_periods=1).median()
                    kv = kv.where((kv < 0.4) | (kv > 2.5), 1.0)
                    if (kv != 1.0).any():
                        notes.append((s, kv[kv != 1.0].round(2).to_dict()))
                    corr = daily(kv).bfill()
                    m = m * corr
                secm = m
        if s == "ARM.LSE":
            out[s] = ARM_SHARES * px
            continue
        if eod is not None:
            m = eod * px
            if secm is not None:
                m = m.where(eod.notna(), secm)
            else:
                m = (eod.bfill() * px)
            out[s] = m
        elif secm is not None:
            out[s] = secm
    for s, f in MCAP_FIX.items():
        if s in out:
            out[s] = out[s] * f
    return pd.DataFrame(out).reindex(columns=syms), notes


def ff_factor(sym, d):
    f = 1.0
    for s, a, b, v in FREE_FLOAT:
        if s == sym and (a is None or d >= pd.Timestamp(a)) and (b is None or d < pd.Timestamp(b)):
            f = v
    return f


def third_friday(y, m):
    d = pd.Timestamp(y, m, 15)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7)


def prev_bday(dates, d):
    i = dates.searchsorted(d, side="right") - 1
    return dates[max(i, 0)]


def cap_weights(mc):
    """4.5% / 20% / 50% scheme on a Series of free-float market caps."""
    w = (mc / mc.sum()).sort_values(ascending=False)
    n_large = int(np.clip((w > 0.045).sum(), 5, 10))
    large, small = w.iloc[:n_large].copy(), w.iloc[n_large:].copy()
    if large.sum() > 0.5 and len(small):
        large *= 0.5 / large.sum()
        small *= 0.5 / small.sum()

    def clip(g, lo, hi):
        g = g.copy()
        tot = g.sum()
        fixed = pd.Series(False, index=g.index)
        for _ in range(100):
            over = (g > hi + 1e-12) & ~fixed
            under = (g < lo - 1e-12) & ~fixed
            if not over.any() and not under.any():
                break
            g[over] = hi
            g[under] = lo
            fixed |= over | under
            free = ~fixed
            if free.sum() == 0 or g[free].sum() <= 0:
                break
            g[free] *= (tot - g[fixed].sum()) / g[free].sum()
        return g

    if len(large):
        large = clip(large, 0.05 if large.sum() >= 0.05 * len(large) else 0.0, 0.20)
    if len(small):
        small = clip(small, 0.0, 0.045)
    w = pd.concat([large, small])
    return w / w.sum()


def run(work, include_eda=True, capping=True, label="base"):
    px, info = load_prices(work)
    close, adj, vol = wide(px, "close"), wide(px, "adj"), wide(px, "volume")
    dates = adj.index
    syms = [s for s in adj.columns if include_eda or s not in EDA]
    close, adj, vol = close[syms], adj[syms], vol[syms]
    # eligibility windows
    for s, (a, b) in WINDOW.items():
        if s in adj:
            m = pd.Series(True, index=dates)
            if a:
                m &= dates >= pd.Timestamp(a)
            if b:
                m &= dates <= pd.Timestamp(b)
            for df in (close, adj, vol):
                df.loc[~m.values, s] = np.nan
    F = split_factor(close, adj)
    sadj_close = close / F                              # split-adjusted price (today's share units)
    dollar_vol = vol * sadj_close
    raw_vol = vol / F
    mcap, notes = load_mcap(work, info, dates, sadj_close)
    bad = (F < 1e-3) | (F > 1e4) | (mcap > 6e12)
    mcap = mcap.mask(bad.reindex(columns=mcap.columns, fill_value=False))
    adv3 = dollar_vol.rolling(63, min_periods=40).mean()
    shm6 = raw_vol.rolling(126, min_periods=100).sum() / 6.0
    adj_ff = adj.ffill()
    lastdate = adj.apply(lambda c: c.last_valid_index())

    reviews = []
    for y in range(1998, 2027):
        for mth in (3, 6, 9, 12):
            tf = third_friday(y, mth)
            if tf < pd.Timestamp(START_SEL) or tf > pd.Timestamp(END):
                continue
            reviews.append((tf, mth in (3, 9) or tf == pd.Timestamp(START_SEL)))
    members = []
    cons_rows, w_rows = [], []
    level = pd.Series(np.nan, index=dates)
    units = None
    first = True

    def cutoff(tf, months_back=0):
        mth = tf.month - 1 - months_back
        y = tf.year
        while mth <= 0:
            mth += 12
            y -= 1
        end = pd.Timestamp(y, mth, 1) + pd.offsets.MonthEnd(0)
        return prev_bday(dates, end)

    rev_iter = iter(reviews)
    next_rev = next(rev_iter, None)
    value = 1000.0
    for i, d in enumerate(dates):
        if d < pd.Timestamp(START_SEL):
            continue
        # daily drift
        if units is not None:
            p = adj_ff.loc[d, units.index]
            value = float((units * p).sum())
            # a stock past its last trading day (merger, delisting) leaves at its last price;
            # its value is spread pro rata over the remaining members
            dead = [s for s in units.index if d > lastdate[s]]
            if dead:
                keep = units.index.difference(dead)
                pk = p[keep]
                units = (units[keep] * pk) / (units[keep] * pk).sum() * value / pk
                members = [m for m in members if m not in dead]
            level[d] = value
        if next_rev is not None and d == prev_bday(dates, next_rev[0]):
            tf, is_sel = next_rev
            co = cutoff(tf)
            if is_sel:
                prev = [cutoff(tf, 3), cutoff(tf, 6)]
                mc = mcap.loc[co]
                a0, a1, a2 = adv3.loc[co], adv3.loc[prev[0]], adv3.loc[prev[1]]
                sh = shm6.loc[co]
                elig = []
                for s in syms:
                    if pd.isna(mc.get(s)) or pd.isna(close.loc[co, s]):
                        continue
                    member = s in members
                    fff = ff_factor(s, co)
                    if member:
                        ok = (mc[s] > 75e6 and fff >= 0.05
                              and sum(x >= 0.2e6 for x in (a0[s], a1[s], a2[s]) if pd.notna(x)) >= 2
                              and (any(pd.notna(x) and x >= 0.6e6 for x in (a0[s], a1[s], a2[s]))
                                   or (pd.notna(sh[s]) and sh[s] >= 200e3)))
                    else:
                        ok = (mc[s] > 150e6 and fff >= 0.10
                              and all(pd.notna(x) and x >= 1e6 for x in (a0[s], a1[s], a2[s]))
                              and pd.notna(sh[s]) and sh[s] >= 250e3)
                    if ok:
                        elig.append(s)
                top50 = mc[elig].sort_values(ascending=False).iloc[:50]
                ff = pd.Series({s: top50[s] * ff_factor(s, co) for s in top50.index})
                rk = ff.rank(ascending=False, method="first") + a0[top50.index].rank(ascending=False, method="first")
                order = sorted(top50.index, key=lambda s: (rk[s], -ff[s]))
                if first:
                    sel = order[:25]
                    first = False
                else:
                    sel = order[:10]
                    sel += [s for s in order[10:40] if s in members][:25 - len(sel)]
                    sel += [s for s in order if s not in sel][:25 - len(sel)]
                members = sel
                for r_, s in enumerate(order, 1):
                    cons_rows.append(dict(review=tf.date(), symbol=s, rank=r_, selected=s in sel,
                                          full_mcap=mc[s], ff_mcap=ff[s], adv3=a0[s]))
            # weights at the Wednesday before the second Friday
            wd = tf - pd.Timedelta(days=9)
            wd = prev_bday(dates, wd)
            live = [s for s in members if pd.notna(adj_ff.loc[wd, s]) and pd.notna(mcap.loc[wd, s]) and lastdate[s] >= d]
            ffm = pd.Series({s: mcap.loc[wd, s] * ff_factor(s, wd) for s in live})
            w = cap_weights(ffm) if capping else ffm / ffm.sum()
            u = w / adj_ff.loc[wd, w.index]
            p_now = adj_ff.loc[d, w.index]
            units = u / (u * p_now).sum() * value
            members = list(w.index)
            for s in w.index:
                w_rows.append(dict(rebalance=d.date(), symbol=s, weight=w[s],
                                   name=info.set_index("symbol").name.get(s, s)))
            level[d] = value
            next_rev = next(rev_iter, None)
    level = level.dropna()
    return level, pd.DataFrame(cons_rows), pd.DataFrame(w_rows)


# ---------------- statistics ----------------
def load_bench(work):
    out = {}
    for s, f in [("SPY", "SPY.US"), ("QQQ", "QQQ.US"), ("SOXX", "SOXX.US"), ("SMH", "SMH.US"),
                 ("SOX (price)", "SOX.INDX")]:
        d = pd.DataFrame(json.load(open(work / f"cache/eodhd/eod_{f}.json")))
        out[s] = d.assign(date=pd.to_datetime(d.date)).set_index("date")["adjusted_close"]
    return pd.DataFrame(out)


def load_rf(work):
    d = pd.DataFrame(json.load(open(work / "cache/eodhd/eod_IRX.INDX.json")))
    return d.assign(date=pd.to_datetime(d.date)).set_index("date")["close"] / 100.0


def stats(series, spy, start, end, rf):
    """CAGR, vol, max drawdown (peak/trough/recovery), Sharpe and alpha over 3-month T-bills (^IRX)."""
    s = series[(series.index >= pd.Timestamp(start)) & (series.index <= pd.Timestamp(end))].dropna()
    if len(s) < 30:
        return None
    r = s.pct_change().dropna()
    rfd = (rf.reindex(r.index, method="ffill") / 252.0).fillna(0.0)
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    vol = r.std() * np.sqrt(252)
    dd = s / s.cummax() - 1
    trough = dd.idxmin()
    peak = s[:trough].idxmax()
    rec = s[trough:][s[trough:] >= s[peak]]
    full = series.dropna()
    rec_any = full[trough:][full[trough:] >= s[peak]]     # recovery may come after the period ends
    b = spy.reindex(s.index).pct_change().dropna()
    j = pd.concat([r - rfd, b - rfd.reindex(b.index)], axis=1, join="inner").dropna()
    beta = np.cov(j.iloc[:, 0], j.iloc[:, 1])[0, 1] / j.iloc[:, 1].var()
    alpha = (j.iloc[:, 0].mean() - beta * j.iloc[:, 1].mean()) * 252
    ex = r - rfd
    return dict(start=s.index[0].date(), end=s.index[-1].date(), cagr=cagr, cumulative=s.iloc[-1] / s.iloc[0] - 1,
                vol=vol, sharpe=ex.mean() * 252 / vol, max_dd=dd.min(), peak=peak.date(),
                trough=trough.date(),
                recovered=(rec.index[0].date() if len(rec) else
                           (rec_any.index[0].date() if len(rec_any) else None)),
                years_to_recover=(((rec_any.index[0] - peak).days / 365.25) if len(rec_any) else None),
                beta_spy=beta, alpha_spy=alpha)


PERIODS = [("1998-12-18", "2011-12-20"), ("1999-12-31", "2011-12-20"), ("2000-12-29", "2011-12-20"),
           ("2000-03-10", "2002-10-09"), ("2007-10-31", "2009-03-09"), ("2011-12-20", END),
           ("2016-12-30", END), ("2021-12-31", END), ("1998-12-18", END), ("1999-03-10", END),
           ("2001-07-13", END)]


def report(work):
    df = pd.read_csv(OUT / "daily_index.csv", index_col=0, parse_dates=True)
    rf = load_rf(work)
    rows = []
    for a0, b0 in PERIODS:
        for col in df.columns:
            st = stats(df[col], df["SPY"], a0, b0, rf)
            if st and abs((pd.Timestamp(st["start"]) - pd.Timestamp(a0)).days) <= 7:
                rows.append(dict(period=f"{a0}..{b0}", series=col, **st))
    st = pd.DataFrame(rows)
    st.to_csv(OUT / "stats.csv", index=False, float_format="%.4f")
    ye = df.resample("YE").last()
    yearly = ye.pct_change()
    yearly.iloc[0] = ye.iloc[0] / df.iloc[0] - 1
    yearly.index = yearly.index.year
    yearly.to_csv(OUT / "calendar_year_returns.csv", float_format="%.4f")
    # validation vs SMH (current ETF from 2011-12-20)
    v = df[["Backtest MVIS-25 rules", "Backtest excl. EDA", "SMH"]].loc["2011-12-20":].dropna()
    r = v.pct_change().dropna()
    ann = v.resample("YE").last()
    ann = pd.concat([v.iloc[[0]], ann]).pct_change().dropna()
    ann.index = ann.index.year
    val = ann.rename(columns={"Backtest MVIS-25 rules": "backtest", "Backtest excl. EDA": "backtest_ex_eda"})
    val["diff_bt_minus_smh"] = val.backtest - val.SMH
    val["diff_exeda_minus_smh"] = val.backtest_ex_eda - val.SMH
    val.to_csv(OUT / "validation_vs_smh.csv", float_format="%.4f")
    te = (r["Backtest MVIS-25 rules"] - r["SMH"]).std() * np.sqrt(252)
    print("daily corr vs SMH:", r.corr().round(4).to_dict(), "tracking error", round(te, 4))
    print(val.round(4).to_string())
    print(st[st.series.isin(["Backtest MVIS-25 rules", "SMH", "SPY", "QQQ", "SOXX"])].round(3).to_string())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/claude-0/s/969588396201/scratchpad/semis")
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args()
    work = Path(a.work)
    OUT.mkdir(parents=True, exist_ok=True)
    if not a.report_only:
        level, cons, wts = run(work)
        lvl_noeda, _, _ = run(work, include_eda=False, label="no_eda")
        lvl_nocap, _, _ = run(work, capping=False, label="no_cap")
        bench = load_bench(work)
        df = pd.concat([level.rename("Backtest MVIS-25 rules"), lvl_noeda.rename("Backtest excl. EDA"),
                        lvl_nocap.rename("Backtest uncapped"), bench], axis=1).sort_index()
        df = df[(df.index >= pd.Timestamp(START_SEL)) & (df.index <= pd.Timestamp(END))]
        df.to_csv(OUT / "daily_index.csv", float_format="%.6f")
        cons.to_csv(OUT / "selection_ranks.csv", index=False, float_format="%.0f")
        wts.to_csv(OUT / "constituents_weights.csv", index=False, float_format="%.5f")
    report(work)


if __name__ == "__main__":
    main()

"""Rank every ETF worldwide by long-run average log return (data from scripts/etf_fetch.py).

Average log return = annualised mean daily log return of adjusted_close = (ln P_end - ln P_start) / years
= ln(1 + CAGR). Computed in local currency and in USD (FX = 1 / USDXXX.FOREX close, forward-filled).
Ranking is by the USD figure so listings in different currencies are comparable.

Phases (all read the local cache written by etf_fetch.py --local DIR):
  stats       per-symbol cleaning + metrics -> DIR/stats.parquet, DIR/cleaning.csv, DIR/yearly.parquet
  candidates  symbols that need ETF fundamentals (top of each ranking) -> DIR/fund_list.txt
  crosscheck  Yahoo chart API adjusted closes for the top 50 -> data/etf/crosscheck.csv
  report      merge fundamentals, rank, write data/etf/*.csv, meta.json, summary tables

Cleaning (every fix is logged in cleaning.csv):
  - adjusted_close <= 0 / NaN rows dropped
  - spike that reverts within 5 trading days (|move| > 22%, return to within 25% of the jump): bad print,
    the move is netted out
  - single jump whose price ratio is within 4% of a split ratio (2,3,4,5,8,10,15,20,25,50,100,... or the
    inverse; 100 = GBX/GBP unit change): treated as an unadjusted split, the split factor is removed
  - remaining |daily move| > 40% on an unleveraged ETF: kept but logged (large_move_kept)
  - stale: more than 40% zero-return days, or a gap of more than 60 calendar days: flagged, left out of
    the rankings
Usage: python scripts/etf_rank.py --local DIR --phase stats|candidates|crosscheck|report
"""
import argparse
import glob
import gzip
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[1] / "data" / "etf"
MINOR = {"GBX": ("GBP", 100.0), "ZAC": ("ZAR", 100.0), "ILA": ("ILS", 100.0)}
LOCAL_BENCH = {"US": "SPY.US", "LSE": "ISF.LSE", "XETRA": "EXS1.XETRA", "TO": "XIU.TO", "SW": "CSSMI.SW",
               "PA": "CAC.PA", "AS": "IAEX.AS", "KO": "069500.KO", "SHG": "510050.SHG",
               "SHE": "159901.SHE", "AU": "STW.AU", "HK": "2800.HK", "JSE": "STX40.JSE",
               "MX": "NAFTRACISHRS.MX", "SA": "BOVA11.SA", "TW": "0050.TW", "TWO": "0050.TW"}
USD_BENCH = {"spy": "SPY.US", "acwi": "ACWI.US"}
WINDOWS = [2006, 2011, 2016]
SPLIT_RATIOS = np.array([2, 3, 4, 5, 6, 8, 10, 12, 15, 16, 20, 25, 30, 40, 50, 75, 100, 200, 250, 500, 1000])
LEV_RE = re.compile(
    r"(\b[1-9](\.\d)?x\b|\bx[1-9]\b|\b-[1-9]x\b|ultra|leverag|\blev\b|levdax|\bdaily\b|\bbull\b|\bbear\b|"
    r"inverse|\bshort\b(?![- ]?(term|duration|maturity|dated|tenor|horizon))|\bdouble\b|\btriple\b|"
    r"2倍|杠杆|反向|레버리지|인버스|\bbx\b|\bpro ?shares\b|direxion|\bgeared\b|\bmini-?futures?\b)", re.I)
INV_RE = re.compile(r"(inverse|\bshort\b(?![- ]?(term|duration|maturity|dated))|\bbear\b|-[1-9]x|反向|인버스)",
                    re.I)
CEF_RE = re.compile(r"(fund,? inc|closed[- ]end|\binc\.?$|\bcorp(oration)?\.?$|municipal fund|income fund\b|"
                    r"opportunity fund\b|\bfund ltd|investment trust plc|\btrust plc|\bplc$)", re.I)
# typed "ETF" by EODHD but single companies / ADRs (checked by hand)
NOT_ETF = {"ABLX.BR", "ARMH_old.US", "GMM_old.US", "PVD.US"}
NON_ETF_RE = re.compile(r"(ordinary shares|\bN\.?V\.?$|\bS\.?A\.?$|\bAG$|\bJSC\b|joint stock|precidian)", re.I)
ETN_RE = re.compile(r"(\betn\b|xbt provider|bitcoin tracker|exchange[- ]traded note|\bipath\b|\betc\b|exchange traded commodit)", re.I)


# ---------------- helpers ----------------
def load_fx(local):
    fx = pd.read_parquet(local / "forex.parquet")
    fx["date"] = pd.to_datetime(fx["date"])
    fx = fx[fx.ccy_per_usd > 0]
    return {c: g.set_index("date").ccy_per_usd.sort_index() for c, g in fx.groupby("currency")}


def fx_log(fx, ccy, dates):
    """log(units of local currency per USD) on the given dates (NaN if unknown)."""
    if ccy == "USD":
        return np.zeros(len(dates))
    base, div = MINOR.get(ccy, (ccy, 1.0))
    s = fx.get(base)
    if s is None:
        return np.full(len(dates), np.nan)
    v = s.reindex(s.index.union(dates)).ffill().reindex(dates).values
    return np.log(v * div)


def clean(sym, d, p, lev, log):
    """Return cleaned daily log returns r (len(p)-1) and flags."""
    r = np.diff(np.log(p))
    n = len(r)
    i = 0
    while i < n:
        a = r[i]
        if abs(a) > 0.2:   # > ~22% move
            # spike that reverts within 5 days
            for k in range(1, 6):
                if i + k >= n:
                    break
                tot = r[i:i + k + 1].sum()
                if abs(r[i + k]) > 0.5 * abs(a) and np.sign(r[i + k]) != np.sign(a) and abs(tot) < 0.25 * abs(a):
                    log.append((sym, str(d[i + 1]), "spike_revert", round(float(math.exp(a)), 4), k))
                    r[i:i + k] = 0.0
                    r[i + k] = tot
                    i += k
                    break
            else:
                ratio = math.exp(abs(a))
                j = np.argmin(np.abs(SPLIT_RATIOS / ratio - 1))
                if ratio > 1.8 and abs(SPLIT_RATIOS[j] / ratio - 1) < (0.01 if lev else 0.025):
                    kind = "unit_change_x100" if SPLIT_RATIOS[j] == 100 else "split_unadjusted"
                    log.append((sym, str(d[i + 1]), kind, round(float(math.exp(a)), 4), int(SPLIT_RATIOS[j])))
                    r[i] = a - np.sign(a) * math.log(SPLIT_RATIOS[j])
                elif abs(a) > math.log(1.4) and not lev:
                    log.append((sym, str(d[i + 1]), "large_move_kept", round(float(math.exp(a)), 4), 0))
        i += 1
    return r


def ann(total, d0, d1):
    yrs = (d1 - d0).days / 365.25
    return total / yrs if yrs > 0.5 else np.nan


def series_stats(sym, g, ccy, fx, lev, log, start=None):
    g = g[(g.adjusted_close > 0) & g.adjusted_close.notna()].drop_duplicates("date").sort_values("date")
    if len(g) < 20:
        return None, None
    d = pd.to_datetime(g.date).values.astype("datetime64[D]")
    # a gap > 60 days usually means a recycled ticker (an older, different security) or a long halt:
    # keep the segment after the last such gap
    gap = np.where(np.diff(d).astype(int) > 60)[0]
    if len(gap):
        log.append((sym, str(d[gap[-1] + 1]), "truncated_after_gap", np.nan, int(np.diff(d)[gap[-1]].astype(int))))
        g = g.iloc[gap[-1] + 1:]
        d = d[gap[-1] + 1:]
    if start is not None and len(d) and d[0] < np.datetime64(start) - np.timedelta64(30, "D"):
        k = int(np.searchsorted(d, np.datetime64(start)))
        log.append((sym, str(d[0]), "truncated_before_inception", np.nan, str(start)))
        g, d = g.iloc[k:], d[k:]
    # bad first prints (e.g. 999999.9999 on the listing day)
    p = g.adjusted_close.values.astype(float)
    while len(p) > 20 and abs(math.log(p[1] / p[0])) > 0.4:
        log.append((sym, str(d[0]), "first_print_dropped", round(float(p[1] / p[0]), 4), 0))
        g, d, p = g.iloc[1:], d[1:], p[1:]
    if len(g) < 20:
        return None, None
    r = clean(sym, d, p, lev, log)
    # data break: a remaining one-day move beyond x3 / /3 (x5 for leveraged) that is no split ratio.
    # The older segment is a different security or junk prints: keep the part after the last break.
    brk = np.where(np.abs(r) > math.log(5 if lev else 3))[0]
    if len(brk):
        k = brk[-1] + 1
        log.append((sym, str(d[k]), "truncated_at_break", round(float(math.exp(r[k - 1])), 4), k))
        g, d, r = g.iloc[k:], d[k:], r[k:]
        if len(g) < 20:
            return None, None
    dates = pd.DatetimeIndex(d)
    # dividend-adjustment check: adjusted vs unadjusted close (both split- and print-cleaned). A gap
    # above ~15%/yr, or one ex-day worth > 25%, means the vendor's adjustment factors are broken.
    pc = g.close.values.astype(float)
    if (pc > 0).all() and len(pc) == len(r) + 1:
        rc = clean(sym, d, pc.copy(), lev, [])
        ok = np.abs(rc) <= 0.2          # split days (and crashes) in the unadjusted close are left out
        diff = (r - rc)[ok]
        adj_gap = diff.sum() / max((d[-1] - d[0]).astype(int) / 365.25, 0.5)
        adj_jump = float(diff.max()) if len(diff) else 0.0
    else:
        adj_gap, adj_jump = np.nan, np.nan
    cum = np.concatenate([[0.0], np.cumsum(r)])
    lfx = fx_log(fx, ccy, dates)
    ok_fx = np.where(np.isfinite(lfx))[0]
    if len(ok_fx):                      # USD value relative to the start: subtract the starting FX level
        lfx = lfx - lfx[ok_fx[0]]
    cum_usd = cum - lfx
    d0, d1 = dates[0], dates[-1]
    yrs = (d1 - d0).days / 365.25
    n = len(r)
    per_year = n / yrs if yrs > 0 else np.nan
    dd = cum - np.maximum.accumulate(cum)
    ddu = cum_usd - np.fmax.accumulate(np.where(np.isnan(cum_usd), -np.inf, cum_usd))
    gaps = np.diff(d).astype(int)
    vol = g.volume.values
    close = g.close.values
    last_yr = dates >= d1 - pd.Timedelta(days=365)
    dv = np.median(close[last_yr] * vol[last_yr]) / (math.exp(lfx[-1]) if not np.isnan(lfx[-1]) else np.nan)
    yr = pd.Series(np.concatenate([[0.0], r]), index=dates)
    yr_usd = pd.Series(np.concatenate([[0.0], np.diff(cum_usd)]), index=dates)
    years = yr.groupby(dates.year).sum()
    years_usd = yr_usd.groupby(dates.year).sum()
    full = [y for y in years.index if (y > d0.year or d0 <= pd.Timestamp(y, 1, 10))
            and (y < d1.year or d1 >= pd.Timestamp(y, 12, 15))]
    row = {
        "symbol": sym, "first": d0.date(), "last": d1.date(), "years": yrs, "n_obs": n + 1,
        "obs_per_year": per_year,
        "ann_log_local": cum[-1] / yrs if yrs > 0.5 else np.nan,
        "ann_log_usd": cum_usd[-1] / yrs if yrs > 0.5 and not np.isnan(cum_usd[-1]) else np.nan,
        "vol_local": r.std() * math.sqrt(per_year) if n > 20 else np.nan,
        "vol_usd": np.nanstd(np.diff(cum_usd)) * math.sqrt(per_year) if n > 20 else np.nan,
        "maxdd_local": 1 - math.exp(dd.min()), "maxdd_usd": 1 - math.exp(np.nanmin(ddu)),
        "worst_year_local": math.exp(years[full].min()) - 1 if full else np.nan,
        "worst_year": min(full, key=lambda y: years[y]) if full else None,
        "best_year_local": math.exp(years[full].max()) - 1 if full else np.nan,
        "worst_year_usd": math.exp(years_usd[full].min()) - 1 if full else np.nan,
        "zero_ret_share": float((r == 0).mean()) if n else np.nan,
        "adj_gap": adj_gap, "adj_jump": adj_jump,
        # variance ratio of 20-day vs daily returns: << 1 means bouncing bad prints (noise), ~1 a real price
        "vr20": (np.var(np.diff(cum[::20])) / (20 * np.var(r))) if n > 400 and np.var(r) > 0 else np.nan,
        "max_gap_days": int(gaps.max()) if len(gaps) else 0,
        "med_dollar_vol_usd_1y": dv, "last_close": float(close[-1]),
        "raw_ann_log_local": (math.log(p[-1] / p[0]) / yrs) if yrs > 0.5 else np.nan,
    }
    for w in WINDOWS:
        ws = pd.Timestamp(w, 1, 1)
        if d0 <= ws + pd.Timedelta(days=14) and d1 > ws + pd.Timedelta(days=365):
            k = int(np.searchsorted(dates.values, ws.to_datetime64()))
            row[f"w{w}_local"] = ann(cum[-1] - cum[k], dates[k], d1)
            row[f"w{w}_usd"] = ann(cum_usd[-1] - cum_usd[k], dates[k], d1)
            row[f"w{w}_end"] = d1.date()
    yearly = pd.DataFrame({"symbol": sym, "year": years.index, "log_local": years.values,
                           "log_usd": years_usd.reindex(years.index).values,
                           "full": [y in full for y in years.index]})
    return row, (yearly, pd.Series(cum_usd, index=dates), pd.Series(cum, index=dates))


def bench_ann(cum, d0, d1):
    """Annualised log return of a benchmark cumulative-log series between two dates (None if not covered)."""
    if cum is None or cum.index[0] > pd.Timestamp(d0) + pd.Timedelta(days=14) or \
            cum.index[-1] < pd.Timestamp(d1) - pd.Timedelta(days=14):
        return np.nan
    a = cum.asof(pd.Timestamp(d0)) if pd.Timestamp(d0) >= cum.index[0] else cum.iloc[0]
    b = cum.asof(pd.Timestamp(d1))
    return ann(b - a, pd.Timestamp(d0), pd.Timestamp(d1))


# ---------------- phases ----------------
def phase_stats(local):
    lst = pd.read_parquet(local / "listings.parquet").set_index("symbol")
    fx = load_fx(local)
    lst["lev_name"] = lst.name.fillna("").str.contains(LEV_RE)
    files = sorted(glob.glob(str(local / "eod" / "*.parquet")))
    rows, years, log = [], [], []
    bench_syms = set(LOCAL_BENCH.values()) | set(USD_BENCH.values())
    # inception dates from fundamentals (where fetched): price rows long before inception are another security
    inception = {s: v["inception"] for s, v in load_fund(local).items()
                 if v.get("inception") and str(v["inception"])[:4].isdigit() and str(v["inception"]) > "1990"}
    bench = {}
    t0 = time.time()
    for fi, f in enumerate(files):
        df = pd.read_parquet(f, columns=["symbol", "date", "close", "adjusted_close", "volume"])
        for sym, g in df.groupby("symbol", sort=False):
            if sym not in lst.index:
                continue
            L = lst.loc[sym]
            row, extra = series_stats(sym, g, L.currency, fx, bool(L.lev_name), log,
                                      inception.get(sym))
            if row is None:
                continue
            rows.append(row)
            years.append(extra[0])
            if sym in bench_syms:
                bench[sym] = (extra[1], extra[2])
        if fi % 10 == 0:
            print(f"  {fi + 1}/{len(files)} files, {len(rows)} symbols, {time.time() - t0:.0f}s", flush=True)
    st = pd.DataFrame(rows).set_index("symbol")
    st = st.join(lst[["code", "exchange", "venue", "name", "country", "currency", "isin", "delisted",
                      "lev_name"]])
    # excess returns vs benchmarks over each ETF's own dates
    for k, b in USD_BENCH.items():
        cu = bench.get(b, (None, None))[0]
        st[f"bench_{k}_usd"] = [bench_ann(cu, a, z) for a, z in zip(st["first"], st["last"])]
        st[f"excess_{k}_usd"] = st.ann_log_usd - st[f"bench_{k}_usd"]
        for w in WINDOWS:
            ws = pd.Timestamp(w, 1, 1)
            st[f"w{w}_excess_{k}_usd"] = [
                (v - bench_ann(cu, ws, e)) if pd.notna(v) else np.nan
                for v, e in zip(st[f"w{w}_usd"], st[f"w{w}_end"])]
    lb = []
    for s, ex, a, z in zip(st.index, st.exchange, st["first"], st["last"]):
        b = LOCAL_BENCH.get(ex)
        lb.append(bench_ann(bench.get(b, (None, None))[1], a, z) if b else np.nan)
    st["local_bench"] = st.exchange.map(LOCAL_BENCH)
    st["bench_local_local"] = lb
    st["excess_local_bench"] = st.ann_log_local - st.bench_local_local
    st["noisy"] = (st.vr20 < 0.35) & (st.vol_local > 0.35) & ~st.lev_name
    st["adj_suspect"] = (st.adj_gap > 0.15) | (st.adj_jump > 0.25)
    st["stale"] = (st.zero_ret_share > 0.4) | (st.max_gap_days > 60) | (st.obs_per_year < 120) | st.noisy | \
        st.adj_suspect
    st.reset_index().to_parquet(local / "stats.parquet")
    pd.concat(years).to_parquet(local / "yearly.parquet")
    pd.DataFrame(log, columns=["symbol", "date", "fix", "price_ratio", "detail"]).to_csv(
        local / "cleaning.csv", index=False)
    print(f"stats: {len(st)} symbols, {len(log)} cleaning events", flush=True)


def dedupe(st):
    """One primary listing per ISIN: longest history, then most liquid."""
    st = st.copy()
    st["group"] = st["isin"].where(st["isin"].notna() & (st["isin"].str.len() == 12), st.symbol)
    # Latin-American "SIC"-style listings of US ETFs often carry no ISIN: group them with the US listing
    us = st[st.exchange == "US"].set_index("code")["group"]
    m = st["isin"].isna() & st.exchange.isin(["MX", "SN", "BA", "LIM", "SA"]) & st.code.isin(us.index)
    st.loc[m, "group"] = st.loc[m, "code"].map(us)
    st = st.sort_values(["group", "years", "med_dollar_vol_usd_1y"], ascending=[True, False, False])
    st["n_listings"] = st.groupby("group").symbol.transform("size")
    return st.drop_duplicates("group", keep="first")


def rankable(st, lev=False):
    m = ~st.stale & st.ann_log_usd.notna() & ~st.cef_suspect & ~st.is_etn
    m &= st.is_lev if lev else ~st.is_lev
    return st[m]


def add_flags(st, fund):
    st = st.copy()
    desc = st.symbol.map(lambda s: (fund.get(s) or {}).get("desc", "")).fillna("")
    lev_desc = desc.str.contains(r"(leveraged|inverse|daily investment results|\b(200|300|-100|-200|-300)%|"
                                 r"two times|three times|twice the daily|opposite of the daily|-1x|-2x|-3x)", case=False)
    st["is_lev"] = st.lev_name | lev_desc
    st["is_inverse"] = st.name.fillna("").str.contains(INV_RE) | desc.str.contains(
        r"(inverse|opposite)", case=False)
    st["is_etn"] = st.name.fillna("").str.contains(ETN_RE)
    nm = st.name.fillna("")
    st["cef_suspect"] = (nm.str.contains(CEF_RE) | nm.str.contains(NON_ETF_RE) | st.symbol.isin(NOT_ETF)) & \
        ~nm.str.contains(r"\bETF\b|UCITS")
    return st


def phase_candidates(local, n=200):
    st = add_flags(pd.read_parquet(local / "stats.parquet"), {})
    st = dedupe(st)
    pick = set()
    for y in (10, 15, 20):
        pick |= set(rankable(st[st.years >= y]).nlargest(n, "ann_log_usd").symbol)
        pick |= set(rankable(st[st.years >= y], lev=True).nlargest(30, "ann_log_usd").symbol)
    for w in WINDOWS:
        pick |= set(rankable(st[st[f"w{w}_usd"].notna()]).nlargest(60, f"w{w}_usd").symbol)
    # name-unflagged ETFs with very high returns may be leveraged: they are in the top lists already
    (local / "fund_list.txt").write_text("\n".join(sorted(pick)) + "\n")
    print(f"candidates: {len(pick)}")


def yahoo_symbol(code, ex):
    suf = {"US": "", "LSE": ".L", "XETRA": ".DE", "TO": ".TO", "SW": ".SW", "PA": ".PA", "AS": ".AS",
           "KO": ".KS", "SHG": ".SS", "SHE": ".SZ", "AU": ".AX", "JSE": ".JO", "MX": ".MX", "SA": ".SA",
           "TW": ".TW", "TWO": ".TWO", "ST": ".ST", "OL": ".OL", "MC": ".MC", "CO": ".CO", "HE": ".HE",
           "WAR": ".WA", "BK": ".BK", "SN": ".SN", "VI": ".VI", "BR": ".BR", "LS": ".LS", "NEO": ".NE"}
    if ex == "HK":
        return code.zfill(4) + ".HK"
    return None if ex not in suf else code.replace(".", "-") + suf[ex] if ex == "US" else code + suf[ex]


def phase_crosscheck(local, top):
    S = requests.Session()
    S.verify = "/root/.ccr/ca-bundle.crt"
    S.headers["User-Agent"] = "Mozilla/5.0"
    st = pd.read_parquet(local / "stats.parquet").set_index("symbol")
    out = []
    cache = local / "yahoo"
    cache.mkdir(exist_ok=True)
    for sym in top:
        code, ex = sym.rsplit(".", 1)
        ys = yahoo_symbol(code, ex)
        row = {"symbol": sym, "yahoo": ys}
        if ys:
            fp = cache / f"{ys}.json"
            if not fp.exists():
                r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ys}",
                          params={"period1": 0, "period2": int(time.time()), "interval": "1d",
                                  "events": "div,split"}, timeout=60)
                time.sleep(0.4)
                fp.write_text(r.text if r.status_code == 200 else "{}")
            try:
                res = json.loads(fp.read_text())["chart"]["result"][0]
                ts = pd.to_datetime(res["timestamp"], unit="s").normalize()
                adj = pd.Series(res["indicators"]["adjclose"][0]["adjclose"], index=ts).dropna()
                adj = adj[adj > 0]
                a = st.loc[sym]
                d0 = max(pd.Timestamp(a["first"]), adj.index[0])
                d1 = min(pd.Timestamp(a["last"]), adj.index[-1])
                adj = adj[~adj.index.duplicated()]
                yraw = ann(math.log(adj.asof(d1) / adj[adj.index >= d0].iloc[0]), d0, d1)
                # the same cleaning as for EODHD (Yahoo also misses splits on some European listings)
                yr = clean(sym, adj.index.values.astype("datetime64[D]"), adj.values.astype(float), True, [])
                ycum = pd.Series(np.concatenate([[0.0], np.cumsum(yr)]), index=adj.index)
                yv = ann(ycum.asof(d1) - ycum[ycum.index >= d0].iloc[0], d0, d1)
                d10 = max(d0, d1 - pd.Timedelta(days=3653))
                row.update({"yahoo_first": adj.index[0].date(), "window_start": d0.date(), "window_end": d1.date(),
                            "yahoo_ann_log_local_raw": yraw, "yahoo_ann_log_local": yv, "start_10y": d10.date(),
                            "yahoo_10y": ann(ycum.asof(d1) - ycum[ycum.index >= d10].iloc[0], d10, d1)})
            except Exception as e:  # noqa: BLE001
                row["error"] = type(e).__name__
        out.append(row)
    cc = pd.DataFrame(out)
    cc.to_csv(local / "crosscheck_raw.csv", index=False)
    return cc


def eodhd_window(local, sym, d0, d1, lev):
    """EODHD cleaned ann log return over [d0, d1] (recomputed from the cached parts)."""
    for f in glob.glob(str(local / "eod" / f"{sym.rsplit('.', 1)[1]}-*.parquet")):
        df = pd.read_parquet(f, columns=["symbol", "date", "adjusted_close"], filters=[("symbol", "==", sym)])
        if len(df):
            df = df[df.adjusted_close > 0].sort_values("date")
            d = pd.to_datetime(df.date).values.astype("datetime64[D]")
            r = clean(sym, d, df.adjusted_close.values.astype(float), lev, [])
            cum = pd.Series(np.concatenate([[0.0], np.cumsum(r)]), index=pd.DatetimeIndex(d))
            a = cum[cum.index >= pd.Timestamp(d0)].iloc[0]
            return ann(cum.asof(pd.Timestamp(d1)) - a, pd.Timestamp(d0), pd.Timestamp(d1))
    return np.nan


def load_fund(local):
    out = {}
    for f in glob.glob(str(local / "fund" / "*.json.gz")):
        sym = Path(f).name[:-8]
        d = json.loads(gzip.decompress(Path(f).read_bytes()))
        g, e = d.get("General") or {}, d.get("ETF_Data") or {}
        aa = e.get("Asset_Allocation") or {}
        stock = sum(float((aa.get(k) or {}).get("Net_Assets_%") or 0) for k in ("Stock US", "Stock non-US"))
        bond = float((aa.get("Bond") or {}).get("Net_Assets_%") or 0)
        sw = e.get("Sector_Weights") or {}
        top_sector = max(sw.items(), key=lambda kv: float(kv[1].get("Equity_%") or 0), default=(None, {}))
        name = g.get("Name") or ""
        desc = g.get("Description") or ""
        idx = e.get("Index_Name")
        active = bool(re.search(r"\bactive\b|actively managed", name + " " + desc, re.I)) and not \
            re.search(r"(seeks to track|tracks the|replicate)", desc, re.I)
        # NetExpenseRatio (US funds) is a fraction, Ongoing_Charge (UCITS / others) is in percent; 0 = missing
        ter = pd.to_numeric(e.get("NetExpenseRatio"), errors="coerce")
        if not ter > 0:
            ter = pd.to_numeric(e.get("Ongoing_Charge"), errors="coerce") / 100
        ter = ter if ter > 0 else np.nan
        out[sym] = {"category": g.get("Category"), "desc": desc, "index_name": idx,
                    "expense_ratio": ter, "aum": pd.to_numeric(e.get("TotalAssets"), errors="coerce"),
                    "inception": e.get("Inception_Date"), "holdings_count": e.get("Holdings_Count"),
                    "domicile": e.get("Domicile"), "issuer": e.get("Company_Name"),
                    "active": active, "equity_pct": stock, "bond_pct": bond,
                    "top_sector": top_sector[0] if float(top_sector[1].get("Equity_%") or 0) > 0 else None,
                    "top_sector_pct": float(top_sector[1].get("Equity_%") or 0)}
    return out


def classify(r):
    """Coarse type used for the category mix (fundamentals first, name second)."""
    name = (r.get("name") or "").lower()
    cat = (r.get("category") or "") if isinstance(r.get("category"), str) else ""
    if r.get("is_lev"):
        return "leveraged/inverse"
    if re.search(r"bitcoin|ether|crypto|btc\b", name):
        return "crypto"
    if re.search(r"gold|silver|precious|commodit|oil|metal|mining|miners", name + " " + cat.lower()):
        return "commodity/gold/miners"
    if re.search(r"bond|treasury|credit|income|gilt|govt|government|corporate|aggregate", name + " " + cat.lower()):
        return "bond"
    if re.search(r"semiconductor|tech|innovation|internet|software|cyber|robot|ai\b|cloud|digital|nasdaq|qqq|"
                 r"biotech|health|pharma|clean|solar|energy|financ|bank|consumer|real estate|reit|homebuild|"
                 r"defen|aerospace|india|china|korea|japan|taiwan|vietnam|brazil|mexico|emerging|dividend|"
                 r"momentum|quality|growth|value|small|mid", name + " " + cat.lower()):
        if re.search(r"health|biotech|pharma", name + " " + cat.lower()):
            return "healthcare/biotech"
        if re.search(r"nasdaq|qqq|100\b|technology|tech|semiconductor|software|internet|innovation|cyber|cloud|ai\b",
                     name + " " + cat.lower()):
            return "tech/Nasdaq/innovation"
        if re.search(r"momentum|quality|growth|value|dividend|small|mid", name + " " + cat.lower()):
            return "factor/size/style"
        if re.search(r"india|china|korea|japan|taiwan|vietnam|brazil|mexico|emerging", name + " " + cat.lower()):
            return "single country/EM"
        return "other sector/thematic"
    if r.get("top_sector_pct", 0) and r.get("top_sector_pct") > 50:
        return "other sector/thematic"
    return "broad equity/other"


COLS = ["rank", "symbol", "isin", "name", "exchange", "currency", "type", "active", "expense_ratio", "aum",
        "first", "last", "years", "ann_log_local", "ann_log_usd", "excess_spy_usd", "excess_acwi_usd",
        "excess_local_bench", "vol_usd", "sharpe_like_usd", "maxdd_usd", "worst_year_usd", "worst_year",
        "n_listings", "delisted", "alive", "is_inverse", "is_etn", "category", "index_name", "crosscheck"]


def fmt_table(df, cols, n=20):
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.head(n).iterrows():
        cells = []
        for c in cols:
            v = r.get(c)
            if isinstance(v, float):
                if math.isnan(v):
                    v = ""
                elif c in ("years",):
                    v = f"{v:.1f}"
                elif c in ("aum",):
                    v = f"{v / 1e9:.2f}"
                elif c in ("sharpe_like_usd",):
                    v = f"{v:.2f}"
                else:
                    v = f"{100 * v:.1f}%"
            cells.append(str(v if v is not None else "").replace("|", "/")[:60])
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def phase_report(local):
    OUT.mkdir(parents=True, exist_ok=True)
    st = pd.read_parquet(local / "stats.parquet")
    fund = load_fund(local)
    st = add_flags(st, fund)
    fcols = ["category", "index_name", "expense_ratio", "aum", "inception", "holdings_count", "domicile",
             "issuer", "active", "equity_pct", "bond_pct", "top_sector", "top_sector_pct"]
    F = pd.DataFrame.from_dict(fund, orient="index").reindex(columns=fcols)
    st = st.join(F, on="symbol")
    st["active"] = st["active"].astype("boolean")
    st["type"] = [classify(r) for r in st.to_dict("records")]
    asof = pd.Timestamp(st["last"].max())
    st["alive"] = ~st.delisted & (pd.to_datetime(st["last"]) >= asof - pd.Timedelta(days=30))
    st["sharpe_like_usd"] = st.ann_log_usd / st.vol_usd
    cc = pd.read_csv(local / "crosscheck.csv") if (local / "crosscheck.csv").exists() else pd.DataFrame()
    if len(cc):
        st = st.merge(cc[["symbol", "crosscheck"]], on="symbol", how="left")
    else:
        st["crosscheck"] = None
    d = dedupe(st)
    meta = {"asof": str(asof.date()), "listings": int(len(pd.read_parquet(local / "listings.parquet"))),
            "with_prices": int(len(st)), "unique_products": int(len(d)), "rankings": {}}
    tables = {}
    for y in (10, 15, 20):
        u = rankable(d[d.years >= y]).sort_values("ann_log_usd", ascending=False)
        u.insert(0, "rank", range(1, len(u) + 1))
        u[COLS].head(300).to_csv(OUT / f"ranking_unlev_{y}y.csv", index=False)
        lv = rankable(d[d.years >= y], lev=True).sort_values("ann_log_usd", ascending=False)
        lv.insert(0, "rank", range(1, len(lv) + 1))
        lv[COLS].head(100).to_csv(OUT / f"ranking_lev_{y}y.csv", index=False)
        tables[f"u{y}"], tables[f"l{y}"] = u, lv
        meta["rankings"][f"unlev_{y}y"] = {"n": int(len(u)), "median_ann_log_usd": float(u.ann_log_usd.median()),
                                           "share_beating_spy": float((u.excess_spy_usd > 0).mean()),
                                           "share_beating_local": float((u.excess_local_bench > 0).mean())}
        meta["rankings"][f"lev_{y}y"] = {"n": int(len(lv))}
    for w in WINDOWS:
        u = rankable(d[d[f"w{w}_usd"].notna() & d.alive]).sort_values(f"w{w}_usd", ascending=False)
        u.insert(0, "rank", range(1, len(u) + 1))
        cols = ["rank", "symbol", "isin", "name", "exchange", "currency", "type", "expense_ratio",
                f"w{w}_local", f"w{w}_usd", f"w{w}_excess_spy_usd", f"w{w}_excess_acwi_usd", "vol_usd",
                "maxdd_usd", "is_etn"]
        u[cols].head(200).to_csv(OUT / f"ranking_window_{w}.csv", index=False)
        tables[f"w{w}"] = u
        meta["rankings"][f"window_{w}"] = {
            "n": int(len(u)), "median_usd": float(u[f"w{w}_usd"].median()),
            "spy_usd": float((u[f"w{w}_usd"] - u[f"w{w}_excess_spy_usd"]).median()),
            "share_beating_spy": float((u[f"w{w}_excess_spy_usd"] > 0).mean())}

    # survivorship (one row per product, launch year = first price date)
    d["launch_year"] = pd.to_datetime(d["first"]).dt.year
    sv = d.groupby("launch_year").agg(launched=("symbol", "size"), alive=("alive", "sum")).reset_index()
    sv["share_alive"] = sv.alive / sv.launched
    one = d[(d.years >= 1) & ~d.stale & ~d.is_lev & d.ann_log_usd.notna()]
    med = one.groupby("alive").ann_log_usd.median()
    surv = {"median_ann_log_usd_alive": float(med.get(True, np.nan)),
            "median_ann_log_usd_dead": float(med.get(False, np.nan)),
            "n_alive": int(one.alive.sum()), "n_dead": int((~one.alive).sum()),
            "median_years_dead": float(one[~one.alive].years.median())}
    for y in (10, 15, 20):
        u = tables[f"u{y}"]
        surv[f"top50_{y}y_dead"] = int((~u.head(50).alive).sum())
        surv[f"median_{y}y_all"] = float(u.ann_log_usd.median())
        surv[f"median_{y}y_survivors_only"] = float(u[u.alive].ann_log_usd.median())
        surv[f"share_dead_{y}y"] = float((~u.alive).mean())
    sv.to_csv(OUT / "survivorship_by_launch_year.csv", index=False)
    meta["survivorship"] = surv

    # category mix of the top 50 / all
    mix = {}
    for k in ("u10", "u15", "u20"):
        mix[k + "_top50"] = tables[k].head(50).type.value_counts().to_dict()
        mix[k + "_all"] = tables[k].type.value_counts().to_dict()
    meta["category_mix"] = mix

    # listings summary per exchange
    lst = pd.read_parquet(local / "listings.parquet")
    ls = lst.groupby("exchange").agg(active=("delisted", lambda x: int((~x).sum())),
                                     delisted=("delisted", "sum")).reset_index()
    g = st.groupby("exchange").agg(with_prices=("symbol", "size"),
                                   y10=("years", lambda x: int((x >= 10).sum())),
                                   y15=("years", lambda x: int((x >= 15).sum())),
                                   y20=("years", lambda x: int((x >= 20).sum())),
                                   first=("first", "min"),
                                   stale=("stale", "sum")).reset_index()
    ls = ls.merge(g, on="exchange", how="left").sort_values("active", ascending=False)
    ls.to_csv(OUT / "listings_summary.csv", index=False)
    cl = pd.read_csv(local / "cleaning.csv")
    cl.to_csv(OUT / "cleaning.csv", index=False)
    meta["cleaning"] = cl.fix.value_counts().to_dict()
    meta["stale_flagged"] = int(st.stale.sum())
    meta["fundamentals_fetched"] = len(fund)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    st.to_parquet(local / "stats_full.parquet")
    # markdown tables for the summary
    show = ["rank", "symbol", "isin", "name", "type", "expense_ratio", "years", "ann_log_local", "ann_log_usd",
            "excess_spy_usd", "vol_usd", "maxdd_usd", "worst_year_usd", "alive"]
    md = []
    for k, title in (("u15", "≥15 年(非杠杆)"), ("u20", "≥20 年(非杠杆)"), ("u10", "≥10 年(非杠杆)"),
                     ("l15", "杠杆/反向 ≥15 年"), ("l10", "杠杆/反向 ≥10 年")):
        md.append(f"### {title}\n\n" + fmt_table(tables[k], show, 20))
    for w in WINDOWS:
        md.append(f"### 固定窗口 {w}-01-01 至今(仍在市,非杠杆)\n\n" + fmt_table(
            tables[f"w{w}"], ["rank", "symbol", "name", "type", "expense_ratio", f"w{w}_local", f"w{w}_usd",
                              f"w{w}_excess_spy_usd", "vol_usd", "maxdd_usd"], 15))
    (local / "tables.md").write_text("\n\n".join(md))
    print(json.dumps(meta, indent=1, default=str)[:4000])


def phase_crosscheck_all(local):
    st = add_flags(pd.read_parquet(local / "stats.parquet"), load_fund(local))
    d = dedupe(st)
    top = []
    for y in (10, 15, 20):
        top += list(rankable(d[d.years >= y]).nlargest(50, "ann_log_usd").symbol)
    top += list(rankable(d[d.years >= 15], lev=True).nlargest(10, "ann_log_usd").symbol)
    top = list(dict.fromkeys(top))
    cc = phase_crosscheck(local, top)
    s = st.set_index("symbol")
    e = []
    for _, r in cc.iterrows():
        if pd.notna(r.get("yahoo_ann_log_local")):
            e.append(eodhd_window(local, r.symbol, r.window_start, r.window_end, bool(s.loc[r.symbol, "is_lev"])))
        else:
            e.append(np.nan)
    cc["eodhd_ann_log_local"] = e
    cc["eodhd_10y"] = [eodhd_window(local, r.symbol, r.start_10y, r.window_end, bool(s.loc[r.symbol, "is_lev"]))
                       if pd.notna(r.get("yahoo_10y")) else np.nan for _, r in cc.iterrows()]
    cc["diff"] = cc.eodhd_ann_log_local - cc.yahoo_ann_log_local
    cc["diff_10y"] = cc.eodhd_10y - cc.yahoo_10y
    cc["crosscheck"] = np.where(cc.yahoo_ann_log_local.isna(), "no_second_source",
                                np.where(cc["diff"].abs() <= 0.01, "ok",
                                         np.where(cc["diff_10y"].abs() <= 0.01, "ok_last_10y_only", "disagree")))
    cc = cc.merge(s[["name", "ann_log_local", "years"]], left_on="symbol", right_index=True, how="left")
    cc.to_csv(local / "crosscheck.csv", index=False)
    OUT.mkdir(parents=True, exist_ok=True)
    cc.to_csv(OUT / "crosscheck.csv", index=False)
    print(cc.crosscheck.value_counts().to_dict())
    print(cc[cc.crosscheck != "ok"][["symbol", "name", "yahoo", "diff", "diff_10y", "crosscheck"]].to_string())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", required=True)
    ap.add_argument("--phase", required=True, choices=["stats", "candidates", "crosscheck", "report"])
    a = ap.parse_args()
    local = Path(a.local)
    {"stats": phase_stats, "candidates": phase_candidates, "crosscheck": phase_crosscheck_all,
     "report": phase_report}[a.phase](local)


if __name__ == "__main__":
    main()

"""Is a rising number of 13F holders a useful signal? SA picks + S&P 500 test.

Inputs (from load_13f_holders.py, in WORKDIR): holders_by_cusip.parquet,
cusip_map.parquet; S&P 500 daily prices Parquet dir; data/steve_cress CSVs.

CUSIPs change on splits / share-class changes (SMCI 2024, CLS 2024), so a
ticker is matched on the 6-character issuer prefix, and per quarter the
CUSIP with the most holders under that prefix is used.

Point in time: a quarter's holder count is used only from quarter end + 46
days (the 45-day 13F deadline has passed).

Signals per stock and quarter:
  h_chg_q   holders now / holders a quarter earlier - 1
  h_chg_y   holders now / holders four quarters earlier - 1
  net_new   (new - exited filers) / holders a quarter earlier
  breadth   (new + added - trimmed - exited) / holders a quarter earlier
  *_pct     percentile of the above among all CUSIPs with >= 20 holders

Part 1: SA picks - signal at pick date vs 12-month result.
Part 2: S&P 500 cross-section each quarter (date = deadline): rank IC of the
signals with the next 3- and 12-month return, alone and after removing price
momentum (12-1 month return), plus a momentum x holder-change double sort.

    python scripts/sa_picks_13f.py WORKDIR SP500_PARQUET_DIR
"""
import os
import sys

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alpha_picks_prices as app  # noqa: E402

D = os.path.join(app.ROOT, "data", "steve_cress")


def holder_panel(work):
    h = pd.read_parquet(os.path.join(work, "holders_by_cusip.parquet"))
    h = h[h.period >= "2020-12-31"].copy()
    h["issuer6"] = h.cusip.str[:6]
    h = h.sort_values("n_holders").groupby(["issuer6", "period"]).tail(1)
    h = h.sort_values(["issuer6", "period"])
    g = h.groupby("issuer6")
    prev_ok = g.period.shift(1) == h.period - pd.offsets.QuarterEnd(1)
    h["h_prev"] = np.where(prev_ok, g.n_holders.shift(1), np.nan)
    y_ok = g.period.shift(4) == h.period - pd.offsets.QuarterEnd(4)
    h["h_prev4"] = np.where(y_ok, g.n_holders.shift(4), np.nan)
    h["h_chg_q"] = h.n_holders / h.h_prev - 1
    h["h_chg_y"] = h.n_holders / h.h_prev4 - 1
    h["net_new"] = (h.n_new - h.n_exit) / h.h_prev
    h["breadth"] = (h.n_new + h.n_add - h.n_trim - h.n_exit) / h.h_prev
    h["avail"] = h.period + pd.Timedelta(days=46)
    sig = ["h_chg_q", "h_chg_y", "net_new", "breadth"]
    base = h.h_prev >= 20
    for s in sig:
        h[s + "_pct"] = np.nan
        h.loc[base, s + "_pct"] = h[base].groupby("period")[s].rank(pct=True)
    return h, sig


def asof(h, issuer6, date):
    x = h[(h.issuer6 == issuer6) & (h.avail <= date)]
    return x.iloc[-1] if len(x) else None


def part1(h, sig, cmap):
    v = pd.read_csv(os.path.join(D, "sa_picks_12m_with_traits.csv"))
    rows = []
    for _, p in v.iterrows():
        c = cmap.get(p.ticker)
        r = asof(h, c[:6], pd.Timestamp(p.picked) - pd.Timedelta(days=1)) if c else None
        rows.append({**p.to_dict(), **({k: r[k] for k in ["period", "n_holders", "h_prev", "h_prev4"] + sig
                                         + [s + "_pct" for s in sig]} if r is not None else {})})
    P = pd.DataFrame(rows)
    P.to_csv(os.path.join(D, "sa_picks_13f.csv"), index=False, float_format="%.4f")
    P = P.dropna(subset=["h_chg_q_pct"])
    q = P.ret_12m.quantile([.2, .8])
    P["grp"] = np.where(P.ret_12m >= q[.8], "3 winner", np.where(P.ret_12m <= q[.2], "1 loser", "2 middle"))
    cols = ["n_holders", "h_chg_q", "h_chg_y", "net_new", "h_chg_q_pct", "h_chg_y_pct", "net_new_pct", "breadth_pct"]
    print(f"\n=== Part 1: SA picks with 13F data: {len(P)}")
    print("mean percentile of holder-change signals among all stocks:")
    print(P[[s + "_pct" for s in sig]].mean().round(2).to_dict())
    print(P.groupby("grp")[cols].median().round(2).to_string())
    print("rank corr with next-12m return:",
          {s: round(P[s].rank().corr(P.ret_12m.rank()), 2) for s in cols + ["m12_1"]})
    for s in ["h_chg_y_pct", "h_chg_q_pct"]:
        g = P.groupby(pd.qcut(P[s], 3, labels=["low", "mid", "high"]), observed=True).agg(
            n=("ret_12m", "size"), mean=("ret_12m", "mean"), median=("ret_12m", "median"),
            lose30=("ret_12m", lambda x: (x < -.3).mean()), beat=("ex_spy", lambda x: (x > 0).mean()))
        print("--- picks by", s); print(g.round(2).to_string())
    return P


def part2(h, sig, cmap, pq):
    px = duckdb.sql(f"select symbol, date, adj_close from read_parquet('{pq}/*.parquet')").df()
    U = px.pivot(index="date", columns="symbol", values="adj_close").sort_index()
    U.index = pd.to_datetime(U.index)
    days = U.index
    inv = {c[:6]: s for s, c in cmap.items() if s in U.columns}
    hh = h[h.issuer6.isin(inv)].copy()
    hh["symbol"] = hh.issuer6.map(inv)
    out = []
    for per, g in hh.groupby("period"):
        d0 = days[days >= per + pd.Timedelta(days=46)]
        if len(d0) == 0:
            continue
        i = days.get_loc(d0[0])
        if i < 252:
            continue
        p0 = U.iloc[i]
        mom = U.iloc[i - 21] / U.iloc[i - 252] - 1
        f3 = U.iloc[i + 63] / p0 - 1 if i + 63 < len(days) else pd.Series(np.nan, index=U.columns)
        f12 = U.iloc[i + 252] / p0 - 1 if i + 252 < len(days) else pd.Series(np.nan, index=U.columns)
        x = g.set_index("symbol")[sig + [s + "_pct" for s in sig] + ["n_holders"]]
        x = x.join(pd.DataFrame({"mom": mom, "f3": f3, "f12": f12}), how="inner")
        x = x[p0.reindex(x.index).notna()]
        x["date"], x["period"] = d0[0], per
        out.append(x)
    X = pd.concat(out).reset_index().rename(columns={"index": "symbol"})
    X = X.dropna(subset=["mom", "h_chg_q"])

    def ic(df, s, f):
        d = df.dropna(subset=[s, f])
        return d[s].rank().corr(d[f].rank()) if len(d) > 50 else np.nan

    def resid_ic(df, s, f):
        d = df.dropna(subset=[s, f, "mom"])
        if len(d) < 50:
            return np.nan
        a, b = d[s].rank(), d.mom.rank()
        r = a - np.polyval(np.polyfit(b, a, 1), b)
        return r.corr(d[f].rank())

    rows = []
    for per, g in X.groupby("period"):
        r = {"period": per.date(), "n": len(g), "corr_sig_mom": ic(g, "h_chg_y", "mom")}
        for f in ["f3", "f12"]:
            r[f"IC_mom_{f}"] = ic(g, "mom", f)
            for s in ["h_chg_q", "h_chg_y", "net_new", "breadth"]:
                r[f"IC_{s}_{f}"] = ic(g, s, f)
                r[f"ICres_{s}_{f}"] = resid_ic(g, s, f)
        rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(D, "sp500_13f_signal_ic.csv"), index=False, float_format="%.4f")
    print(f"\n=== Part 2: S&P 500, {len(X)} stock-quarters, {X.period.nunique()} quarters")
    print("avg rank corr(holder chg 1y, price mom 12-1):", round(R.corr_sig_mom.mean(), 2))
    cols = [c for c in R.columns if c.startswith("IC")]
    s = pd.DataFrame({"mean": R[cols].mean(), "t": R[cols].mean() / R[cols].std() * np.sqrt(R[cols].notna().sum()),
                      "n_q": R[cols].notna().sum()})
    print(s.round(3).to_string())
    # double sort: momentum tercile x 1y holder change tercile, next 12m return (minus that quarter's mean)
    Y = X.dropna(subset=["f12", "h_chg_y"]).copy()
    Y["f12x"] = Y.f12 - Y.groupby("period").f12.transform("mean")
    Y["mom_t"] = Y.groupby("period").mom.transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=[1, 2, 3]))
    Y["hol_t"] = Y.groupby("period").h_chg_y.transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=[1, 2, 3]))
    print("next-12m excess return (vs quarter mean), rows = price momentum tercile, cols = 1y holder change tercile")
    print((Y.pivot_table(index="mom_t", columns="hol_t", values="f12x", aggfunc="mean", observed=True) * 100).round(1))
    print(Y.pivot_table(index="mom_t", columns="hol_t", values="f12x", aggfunc="size", observed=True))
    return R


def main():
    work, pq = sys.argv[1], sys.argv[2]
    cm = pd.read_parquet(os.path.join(work, "cusip_map.parquet"))
    cmap = dict(zip(cm.symbol, cm.cusip))
    h, sig = holder_panel(work)
    pd.set_option("display.width", 220)
    part1(h, sig, cmap)
    part2(h, sig, cmap, pq)


if __name__ == "__main__":
    main()

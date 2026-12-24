"""Why does the trailing-vol risk-parity mix of SPY and the SA pair beat every fixed mix?

Series (net of T-bill funding, as in alpha_picks_pairs_funding.py): SPY - rf and the beta-hedged,
daily-rebalanced pair - rf, for --book all (default) or ap.
Risk parity: w_spy,t = (1/vol_spy) / (1/vol_spy + 1/vol_ls), vols = std of the previous N days
(shift(1), so day t uses data up to t-1). Checks:
  1. same-sample comparison (risk parity has no weights for the first N days),
  2. window N in {21, 42, 63, 126, 252},
  3. static mix at the average risk-parity weight vs the dynamic one (timing value),
  4. vol-managed single legs (r * target / trailing vol),
  5. by-year Sharpe, 6. block bootstrap of the Sharpe gap vs the best fixed mix.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "steve_cress")


def sharpe(r):
    r = r.dropna()
    return r.mean() / r.std() * np.sqrt(252)


def best_fixed(a, b):
    """In-sample max-Sharpe fixed weight w on a (1-w on b), w in [0, 1]."""
    ws = np.linspace(0, 1, 101)
    s = [sharpe(w * a + (1 - w) * b) for w in ws]
    i = int(np.nanargmax(s))
    return ws[i], s[i]


def rp_weights(a, b, n):
    va, vb = a.rolling(n).std().shift(1), b.rolling(n).std().shift(1)
    return ((1 / va) / (1 / va + 1 / vb)).dropna()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--book", choices=["ap", "all"], default="all")
    A = p.parse_args()
    pre = "" if A.book == "ap" else f"{A.book}_"
    pr = pd.read_csv(os.path.join(D, f"alpha_picks_pairs_daily_{pre}sa.csv"), index_col=0, parse_dates=True)
    idx = pr["beta_rebal"].dropna().index
    sid = db.security_ids("US")["^IRX"]
    irx = pd.Series({pd.Timestamp(r["date"]): r["close"] for r in db.select(
        "prices_daily", {"security_id": f"eq.{sid}", "select": "date,close", "date": "gte.2021-10-01"})}).sort_index()
    rate = irx.reindex(irx.index.union(idx)).ffill().shift(1).reindex(idx) / 100
    rf = rate * pd.Series(idx, index=idx).diff().dt.days.fillna(1) / 365
    spy = pr["spy"].reindex(idx).fillna(0) - rf
    ls = pr["beta_rebal"].reindex(idx) - rf
    out = []

    print(f"book {A.book}: {idx[0].date()} -> {idx[-1].date()}, corr {spy.corr(ls):+.2f}")
    print("\n1-3. window N | days | RP Sharpe | same-days: SPY, L/S, 50/50, best fixed (w_spy) | "
          "static at avg RP weight | avg w_spy (min-max)")
    for n in (21, 42, 63, 126, 252):
        w = rp_weights(spy, ls, n)
        d = w.index
        rp = w * spy[d] + (1 - w) * ls[d]
        wb, sb = best_fixed(spy[d], ls[d])
        st = w.mean() * spy[d] + (1 - w.mean()) * ls[d]
        row = dict(window=n, days=len(d), start=d[0].date(), rp=sharpe(rp), spy=sharpe(spy[d]), ls=sharpe(ls[d]),
                   fifty=sharpe(0.5 * spy[d] + 0.5 * ls[d]), best_fixed=sb, best_w_spy=wb,
                   static_avg=sharpe(st), avg_w_spy=w.mean(), min_w=w.min(), max_w=w.max())
        out.append(row)
        print(f"  {n:4d} | {len(d)} from {d[0].date()} | {row['rp']:.2f} | {row['spy']:.2f} {row['ls']:.2f} "
              f"{row['fifty']:.2f} {sb:.2f} ({wb:.2f}) | {row['static_avg']:.2f} | {w.mean():.2f} "
              f"({w.min():.2f}-{w.max():.2f})")

    # 4. vol-managed single legs, N = 63, same days as RP-63
    n = 63
    w = rp_weights(spy, ls, n)
    d = w.index
    print("\n4. vol-managed single legs (scale = 1 / trailing 63d vol), same days:")
    for name, r in (("SPY", spy), ("L/S", ls)):
        vm = (r / r.rolling(n).std().shift(1))[d]
        print(f"  {name}: plain {sharpe(r[d]):.2f} -> vol-managed {sharpe(vm):.2f}")

    # 5. by year
    rp = w * spy[d] + (1 - w) * ls[d]
    wb, _ = best_fixed(spy[d], ls[d])
    fx = wb * spy[d] + (1 - wb) * ls[d]
    yr = pd.DataFrame({
        "avg_w_spy": w.groupby(d.year).mean(),
        "SPY": spy[d].groupby(d.year).apply(sharpe), "L/S": ls[d].groupby(d.year).apply(sharpe),
        "best_fixed": fx.groupby(d.year).apply(sharpe), "RP63": rp.groupby(d.year).apply(sharpe),
        "SPY_vol": spy[d].groupby(d.year).std() * np.sqrt(252), "LS_vol": ls[d].groupby(d.year).std() * np.sqrt(252)})
    print("\n5. by year (Sharpe; vols annualised):")
    print(yr.round(2).to_string())

    # 6. block bootstrap of Sharpe(RP63) - Sharpe(best fixed weight chosen in-sample)
    rng = np.random.default_rng(0)
    a, b = rp.values, fx.values
    T, blk, reps = len(a), 21, 2000
    diffs = []
    for _ in range(reps):
        starts = rng.integers(0, T - blk, T // blk + 1)
        ix = np.concatenate([np.arange(s, s + blk) for s in starts])[:T]
        sa, sb_ = a[ix], b[ix]
        diffs.append(sa.mean() / sa.std() * np.sqrt(252) - sb_.mean() / sb_.std() * np.sqrt(252))
    diffs = np.array(diffs)
    print(f"\n6. Sharpe gap RP63 - best fixed: {sharpe(rp) - sharpe(fx):+.2f}; bootstrap 90% interval "
          f"[{np.percentile(diffs, 5):+.2f}, {np.percentile(diffs, 95):+.2f}], share <= 0: {np.mean(diffs <= 0):.0%}")
    pd.DataFrame(out).to_csv(os.path.join(D, f"alpha_picks_pairs_riskparity_{A.book}.csv"), index=False,
                             float_format="%.4f")
    w.rename("w_spy").to_frame().assign(w_ls=1 - w).to_csv(
        os.path.join(D, f"alpha_picks_pairs_riskparity_weights_{A.book}.csv"), float_format="%.4f")


if __name__ == "__main__":
    main()

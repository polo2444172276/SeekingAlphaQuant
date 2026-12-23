"""Alpha Picks pairs after funding cost, and SPY + pairs combinations.

Funding (the user's assumption): all capital is borrowed at the 13-week T-bill rate (^IRX in
prices_daily, yesterday's close, i.e. known in advance), charged on 1 dollar of capital per dollar
of portfolio every calendar day (rate/365 per day, weekends charged on Monday).
A second, more realistic line for the beta-hedged pair also credits the short proceeds with
T-bill minus a 0.50 %/yr borrow fee (prime-broker rebate), on the hedge-ratio-sized short.

Combinations: SPY (funded) + k x pair overlay, for fixed k, and a vol-targeted mix whose
weights use only the trailing 63 days. The in-sample max-Sharpe mix is printed as an upper bound
only (it uses the whole sample, i.e. look-ahead).

Reads data/steve_cress/alpha_picks_pairs_daily_sa.csv, _lots_sa.csv, alpha_picks_vs_spmo_daily.csv;
writes alpha_picks_pairs_funded.png and alpha_picks_pairs_combo.csv.
"""
import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "steve_cress")
BORROW_FEE = 0.005


def stats(r):
    eq = (1 + r).cumprod()
    return dict(ann_return=eq.iloc[-1] ** (252 / len(r)) - 1, ann_vol=r.std() * np.sqrt(252),
                sharpe=r.mean() / r.std() * np.sqrt(252), max_dd=(eq / eq.cummax() - 1).min(),
                total=eq.iloc[-1] - 1)


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--book", choices=["ap", "all"], default="ap")
    ap_.add_argument("--ex", help="daily file of a PAIRS_EXCLUDE run, for a robustness line")
    A = ap_.parse_args()
    PRE = "" if A.book == "ap" else f"{A.book}_"
    SUF = "" if A.book == "ap" else f"_{A.book}"
    NAVF, NAVC, LONG = {"ap": ("alpha_picks_vs_spmo_daily.csv", "AlphaPicks", "AP"),
                        "all": ("sa_picks_vs_spmo_daily.csv", "AllSA", "All SA")}[A.book]
    pr = pd.read_csv(os.path.join(D, f"alpha_picks_pairs_daily_{PRE}sa.csv"), index_col=0, parse_dates=True)
    nav = pd.read_csv(os.path.join(D, NAVF), index_col=0, parse_dates=True)
    idx = pr["beta_rebal"].dropna().index
    sid = db.security_ids("US")["^IRX"]
    irx = pd.Series({pd.Timestamp(r["date"]): r["close"] for r in db.select(
        "prices_daily", {"security_id": f"eq.{sid}", "select": "date,close", "date": "gte.2022-01-01"})}).sort_index()
    rate = irx.reindex(irx.index.union(idx)).ffill().shift(1).reindex(idx) / 100   # yesterday's rate
    gap = pd.Series(idx, index=idx).diff().dt.days.fillna(1)
    rf = rate * gap / 365                                                           # daily funding cost

    lots = pd.read_csv(os.path.join(D, f"alpha_picks_pairs_lots_{PRE}sa.csv"))
    hbar = lots["hedge_beta"].mean()          # average short size per dollar long, for the rebate line
    ap = nav[NAVC].pct_change().reindex(idx).fillna(0)
    spy = nav["SPY"].pct_change().reindex(idx).fillna(0)
    ex = {  # returns net of funding
        f"{LONG} long-only": ap - rf,
        "SPY": spy - rf,
        "L/S daily rebal 1:1": pr["dollar_rebal"].reindex(idx) - rf,
        "L/S beta hedge": pr["beta_rebal"].reindex(idx) - rf,
        "L/S beta hedge + short rebate": pr["beta_rebal"].reindex(idx) - rf + hbar * (rate - BORROW_FEE).clip(lower=0) * gap / 365,
    }
    print(f"{idx[0].date()} -> {idx[-1].date()}, avg T-bill {rate.mean():.2%}, total funding {((1+rf).prod()-1):.1%}")
    rows = []
    for k, r in ex.items():
        s = stats(r)
        rows.append(dict(name=k, **s))
    # combinations: SPY funded + k x L/S (beta hedge, funded), the overlay needs no extra cash in practice,
    # but we keep charging funding on it (conservative, the user's assumption)
    ls, sp = ex["L/S beta hedge"], ex["SPY"]
    combos = {}
    for k in (0.5, 1.0):
        combos[f"SPY + {k:g}x L/S"] = sp + k * ls
    # vol-targeted 50/50 risk budget, trailing 63-day vols (past only)
    vs, vl = sp.rolling(63).std().shift(1), ls.rolling(63).std().shift(1)
    w_s = (1 / vs) / (1 / vs + 1 / vl)
    rp = (w_s * sp + (1 - w_s) * ls).dropna()
    lev = (sp.std() / rp.std())               # scale to SPY's vol (constant, in-sample scale; Sharpe unaffected)
    combos["risk parity (trailing vols), scaled to SPY vol"] = rp * lev
    if A.ex:
        exl = pd.read_csv(A.ex, index_col=0, parse_dates=True)["beta_rebal"].reindex(idx).fillna(0) - rf
        for k in (0.5, 1.0):
            combos[f"SPY + {k:g}x L/S without APP/CLS/SMCI/POWL"] = sp + k * exl
    for k, r in combos.items():
        rows.append(dict(name=k, **stats(r.dropna())))
    out = pd.DataFrame(rows)
    rho = sp.corr(ls)
    s1, s2 = stats(sp)["sharpe"], stats(ls)["sharpe"]
    smax = np.sqrt(s1 ** 2 + (s2 - rho * s1) ** 2 / (1 - rho ** 2))
    print(out.round(3).to_string(index=False))
    print(f"corr(SPY, L/S) {rho:+.2f}; in-sample max Sharpe (look-ahead upper bound) {smax:.2f}")
    out.to_csv(os.path.join(D, f"alpha_picks_pairs_combo{SUF}.csv"), index=False, float_format="%.4f")

    # chart: two panels, same log scale
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), dpi=200, sharey=True)
    p1 = [(f"{LONG} long-only", "#257de0", 2.2), ("SPY", "#8a8a8a", 2.0), ("L/S daily rebal 1:1", "#00b894", 1.6),
          ("L/S beta hedge", "#6a4ce2", 2.0), ("L/S beta hedge + short rebate", "#ee7fac", 1.6)]
    p2 = [("SPY", "#8a8a8a", 2.0), ("L/S beta hedge", "#6a4ce2", 1.6), ("SPY + 0.5x L/S", "#f47230", 1.8),
          ("SPY + 1x L/S", "#00b894", 2.0)]
    allr = {**ex, **combos}
    for ax, spec, title in ((axes[0], p1, "Net of T-bill funding on all capital"),
                            (axes[1], p2, "SPY plus a pair overlay (both funded)")):
        for name, c, lw in spec:
            g = (1 + allr[name].dropna()).cumprod()
            s = stats(allr[name].dropna())
            ax.plot(g.index, g.values, color=c, lw=lw, label=f"{name}  ({s['total']:+.0%}, Sharpe {s['sharpe']:.2f})")
        ax.set_yscale("log")
        ticks = [0.8, 1, 1.5, 2, 3, 4]
        ax.set_yticks(ticks)
        ax.set_yticklabels([f"{t:g}" for t in ticks])
        ax.minorticks_off()
        ax.axhline(1, color="#bbbbbb", lw=0.8)
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
        for spn in ("top", "right"):
            ax.spines[spn].set_visible(False)
        for spn in ("left", "bottom"):
            ax.spines[spn].set_color("#bbbbbb")
        ax.tick_params(colors="#555555", labelsize=8)
        ax.set_title(title, loc="left", fontsize=11, color="#111111")
        ax.legend(loc="upper left", frameon=False, fontsize=7.8, labelcolor="#222222")
    axes[0].set_ylabel("Growth of $1, net of funding (log scale)", color="#333333", fontsize=9)
    fig.suptitle(f"{LONG if A.book == 'all' else 'Alpha Picks'} pairs after funding cost, {idx[0]:%Y-%m} to {idx[-1]:%Y-%m-%d}  "
                 f"(13-week T-bill, avg {rate.mean():.1%}; no trading costs)", x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    p = os.path.join(D, f"alpha_picks_pairs_funded{SUF}.png")
    fig.savefig(p)
    print(p)


if __name__ == "__main__":
    main()

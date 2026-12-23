"""Plot growth of $1: Alpha Picks long-only vs the long-pick / short-peers variants.

--book ap (default): long-only = alpha_picks_vs_spmo_daily.csv AlphaPicks;
--book all: long-only = sa_picks_vs_spmo_daily.csv AllSA (Top 10 + H2 Top 10 + Alpha Picks).
Pair curves from alpha_picks_pairs_daily_[book_]{sa,12m}.csv; --ex FILE adds the ex-top-winners curve
(a daily file from a PAIRS_EXCLUDE run). Writes alpha_picks_pairs_pnl[_all].png.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ap_ = argparse.ArgumentParser()
ap_.add_argument("--book", choices=["ap", "all"], default="ap")
ap_.add_argument("--ex")
A = ap_.parse_args()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "steve_cress")
PRE = "" if A.book == "ap" else f"{A.book}_"
NAVF, NAVC, LONG = {"ap": ("alpha_picks_vs_spmo_daily.csv", "AlphaPicks", "Alpha Picks"),
                    "all": ("sa_picks_vs_spmo_daily.csv", "AllSA", "All SA picks")}[A.book]
nav = pd.read_csv(os.path.join(D, NAVF), index_col=0, parse_dates=True)
sa = pd.read_csv(os.path.join(D, f"alpha_picks_pairs_daily_{PRE}sa.csv"), index_col=0, parse_dates=True)
m12 = pd.read_csv(os.path.join(D, f"alpha_picks_pairs_daily_{PRE}12m.csv"), index_col=0, parse_dates=True)
start, end = sa.index[0], sa.index[-1]


def from_nav(s):
    s = s[(s.index >= start - pd.Timedelta(days=3)) & (s.index <= end)].dropna()
    return s / s.iloc[0]


def from_ret(r):
    r = r.dropna()
    g = (1 + r).cumprod()
    return pd.concat([pd.Series([1.0], index=[r.index[0] - pd.Timedelta(days=1)]), g])


series = [  # label, curve, color (default categorical order), width
    (f"{LONG} long-only (original)", from_nav(nav[NAVC]), "#257de0", 2.4),
    ("SPY", from_nav(nav["SPY"]), "#8a8a8a", 2.0),
    ("Long pick / short peers, buy-and-hold 1:1", from_ret(sa["dollar"]), "#f47230", 1.6),
    ("Long / short, daily rebalanced 1:1", from_ret(sa["dollar_rebal"]), "#00b894", 1.6),
    ("Long / short, daily rebalanced, beta hedge", from_ret(sa["beta_rebal"]), "#6a4ce2", 2.2),
    ("Same, fixed 12-month hold", from_ret(m12["beta_rebal"]), "#ee7fac", 1.6),
]
if A.ex:
    ex = pd.read_csv(A.ex, index_col=0, parse_dates=True)
    series.append(("Beta hedge, without APP / CLS / SMCI / POWL", from_ret(ex["beta_rebal"]), "#f2a600", 1.6))

fig, ax = plt.subplots(figsize=(11, 6.2), dpi=200)
ends = []
for lab, s, c, lw in series:
    ax.plot(s.index, s.values, color=c, lw=lw, label=f"{lab}  ({s.iloc[-1] - 1:+.0%})", solid_capstyle="round")
    ends.append((s.iloc[-1], c))
ax.set_yscale("log")
ticks = [0.6, 0.8, 1, 1.5, 2, 3, 4, 6]
ax.set_yticks(ticks)
ax.set_yticklabels([f"{t:g}" for t in ticks])
ax.minorticks_off()
ax.axhline(1, color="#bbbbbb", lw=0.8)
ax.grid(axis="y", color="#e6e6e6", lw=0.6)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"):
    ax.spines[sp].set_color("#bbbbbb")
ax.tick_params(colors="#555555", labelsize=9)
ax.set_ylabel("Growth of $1 (log scale)", color="#333333", fontsize=10)
ax.set_title(f"{LONG}: long-only vs long pick / short S&P 500 peers, {start:%Y-%m} to {end:%Y-%m-%d}",
             loc="left", fontsize=12, color="#111111", pad=22)
ax.text(0, 1.015, "No look-ahead: next-day entry and exit, point-in-time peers, hedge betas from the 252 days before "
        "entry. No costs, borrow fees or interest on short proceeds.", transform=ax.transAxes, fontsize=8,
        color="#666666")
ax.legend(loc="upper left", frameon=False, fontsize=8.5, labelcolor="#222222")
fig.tight_layout()
out = os.path.join(D, f"alpha_picks_pairs_pnl{'' if A.book == 'ap' else '_' + A.book}.png")
fig.savefig(out)
print(out)

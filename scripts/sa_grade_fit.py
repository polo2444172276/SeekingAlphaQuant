"""Score a quant snapshot against Seeking Alpha's own factor grades.

Loss = mean squared error, in grade notches (A+ = 12 ... F = 0), over the
five factor grades (valuation, growth, profitability, momentum, revisions)
of the stocks in data/steve_cress/sa_grade_replication/sa_grades_<date>.csv.

Usage: python scripts/sa_grade_fit.py SNAPSHOT.csv [--truth CSV] [--detail]
"""

import argparse
import os

import pandas as pd

GRADES = ["F", "D-", "D", "D+", "C-", "C", "C+", "B-", "B", "B+", "A-", "A", "A+"]
NOTCH = {g: i for i, g in enumerate(GRADES)}
FACTORS = ["valuation", "growth", "profitability", "momentum", "eps_revisions"]
HERE = os.path.dirname(__file__)
DEFAULT_TRUTH = os.path.join(HERE, "..", "data", "steve_cress", "sa_grade_replication", "sa_grades_2026-12-24.csv")


def evaluate(snapshot, truth):
    snap = snapshot.set_index("ticker")
    rows = []
    for _, t in truth.iterrows():
        for f in FACTORS:
            ours = snap.at[t.ticker, f"{f}_grade"] if t.ticker in snap.index else None
            sa_n = NOTCH[t[f]]
            ours_n = NOTCH.get(ours) if isinstance(ours, str) else None
            # A missing grade counts as a neutral guess (C+), not as zero error.
            err = (ours_n if ours_n is not None else NOTCH["C+"]) - sa_n
            rows.append({"ticker": t.ticker, "factor": f, "sa": t[f], "ours": ours, "err": err})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot")
    ap.add_argument("--truth", default=DEFAULT_TRUTH)
    ap.add_argument("--detail", action="store_true")
    a = ap.parse_args()
    res = evaluate(pd.read_csv(a.snapshot), pd.read_csv(a.truth))
    mse = (res.err ** 2).mean()
    print(f"MSE {mse:.2f} notches^2 (RMSE {mse ** 0.5:.2f}); exact {int((res.err == 0).sum())}/{len(res)}, "
          f"within 1 notch {int((res.err.abs() <= 1).sum())}/{len(res)}")
    print("per factor MSE: " + ", ".join(f"{f} {(g.err ** 2).mean():.1f}" for f, g in res.groupby("factor", sort=False)))
    snap = pd.read_csv(a.snapshot).set_index("ticker")
    if "quant_score" in snap:
        t = pd.read_csv(a.truth).set_index("ticker")
        q = snap.reindex(t.index)["quant_score"]
        print(f"quant score (1-5) MAE {(q - t.quant_score).abs().mean():.2f}: "
              + ", ".join(f"{k} {v:.2f}/{s:.2f}" for k, v, s in zip(t.index, q, t.quant_score)))
    if a.detail:
        print(res.pivot(index="ticker", columns="factor", values="ours")[FACTORS].to_string())
        print(res.pivot(index="ticker", columns="factor", values="err")[FACTORS].to_string())


if __name__ == "__main__":
    main()

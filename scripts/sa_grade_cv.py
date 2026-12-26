"""Tune the factor-grade model on SA's own grades with 5-fold cross-validation.

Re-scores a wide snapshot (raw metrics for ~4,200 stocks) offline under a
grid of candidate settings per factor. Factors are tuned separately: a
factor's grade depends only on its own metrics, and the loss (MSE in grade
notches, A+ = 12 ... F = 0) is a sum over factors.

For each fold the best setting per factor is picked on the training stocks
and scored on the held-out ones; the CV MSE is the average over all held-out
cells. Repeated over several random splits to average out split noise.

Usage: python scripts/sa_grade_cv.py SNAPSHOT.csv TRUTH.csv [TRUTH2.csv ...]
       [--repeats 20] [--folds 5]
"""

import argparse
import copy
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from seekingalpha_quant import config  # noqa: E402
from seekingalpha_quant.factors.base import compute_factor_score  # noqa: E402

GRADES = ["F", "D-", "D", "D+", "C-", "C", "C+", "B-", "B", "B+", "A-", "A", "A+"]
NOTCH = {g: i for i, g in enumerate(GRADES)}
FACTORS = ["valuation", "growth", "profitability", "momentum", "eps_revisions"]
BASE = {
    "valuation": config.VALUATION_METRICS,
    "growth": config.GROWTH_METRICS,
    "profitability": config.PROFITABILITY_METRICS,
    "momentum": config.MOMENTUM_METRICS,
    "eps_revisions": config.EPS_REVISIONS_METRICS,
}
GROWTH_ABS = {  # NM-off-negative-base metric -> |base| version
    "ebitda_growth_ttm": "ebitda_growth_ttm_abs",
    "ebit_growth_ttm": "ebit_growth_ttm_abs",
    "eps_growth_ttm": "eps_growth_ttm_abs",
    "cfo_growth_ttm": "cfo_growth_ttm_abs",
    "eps_growth_fwd": "eps_growth_fwd_abs",
}
NM_OF = {v: k for k, v in GROWTH_ABS.items()}
CAGR = ["revenue_cagr_3y", "ebitda_cagr_3y", "ebit_cagr_3y", "eps_cagr_3y", "cfo_cagr_3y"]


def grid():
    """{factor: [(name, metrics, scoring, shift)]}. The first entry of each
    factor is the step-16 setting; the grid scores raw metrics itself,
    so it ignores config.FACTOR_GRADE_SHIFT and per-metric scoring. `shift` moves the factor
    percentile before the letter cutoffs (positive = stricter)."""
    g = {f: [] for f in FACTORS}

    for scoring, vs5y, peg, shift in itertools.product(
            ["zscore", "percentile"], [1, 0, 2], [1, 2], [0, 5, 10, 15, 20]):
        m = copy.deepcopy(BASE["valuation"])
        m["valuation_vs_5y"]["weight"] = vs5y
        m["peg_ratio"] = dict(m["peg_ratio"], weight=peg)
        for spec in m.values():
            spec["scoring"] = scoring
        g["valuation"].append((f"{scoring} vs5y={vs5y} peg={peg} shift={shift}", m, scoring, shift))

    for base, cagr, fwd, shift in itertools.product(
            ["nm", "abs"], [0, 0.5, 1], [1, 2], [0, -10, -5, 5, 10]):
        m = {}
        for k, spec in BASE["growth"].items():
            k = NM_OF.get(k, k)
            col = GROWTH_ABS.get(k, k) if base == "abs" else k
            m[col] = dict(spec, weight=fwd if k.endswith("_fwd") else 1)
        if cagr:
            m.update({c: {"higher_is_better": True, "weight": cagr} for c in CAGR})
        g["growth"].append((f"base={base} cagr3y={cagr} fwd={fwd} shift={shift}", m, "zscore", shift))

    for cfo, shift in itertools.product([20, 5, 10, 40], [0, -5, 5]):
        m = copy.deepcopy(BASE["profitability"])
        m["cfo_ttm"]["weight"] = cfo
        g["profitability"].append((f"cfo={cfo} shift={shift}", m, "zscore", shift))

    for shift in [0, -5, 5]:
        g["momentum"].append((f"shift={shift}", BASE["momentum"], "zscore", shift))

    for up_share, shift in itertools.product([0, 1], [0, -10, -5, 5, 10]):
        m = copy.deepcopy(BASE["eps_revisions"])
        if up_share:
            m["fy1_up_share"] = {"higher_is_better": True, "weight": up_share}
        g["eps_revisions"].append((f"up_share={up_share} shift={shift}", m, "zscore", shift))
    return g


def grade_notches(snap, metrics, scoring, shift):
    old = config.METRIC_SCORING
    config.METRIC_SCORING = scoring
    try:
        pct = compute_factor_score(snap, metrics)
    finally:
        config.METRIC_SCORING = old
    return (pct - shift).map(lambda p: NOTCH[config.percentile_to_grade(p)] if pd.notna(p) else NOTCH["C+"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot")
    ap.add_argument("truth", nargs="+")
    ap.add_argument("--repeats", type=int, default=20)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--out")
    args = ap.parse_args()

    snap = pd.read_csv(args.snapshot)
    truth = pd.concat([pd.read_csv(t) for t in args.truth]).drop_duplicates("ticker").set_index("ticker")
    idx = snap.index[snap.ticker.isin(truth.index)]
    tick = snap.loc[idx, "ticker"].values
    truth = truth.loc[tick]
    print(f"{len(tick)} stocks with SA grades, {len(snap)} in the scoring universe")

    # squared error per (factor, variant, stock)
    G = grid()
    sq, err = {}, {}
    for f in FACTORS:
        sa = truth[f].map(NOTCH).values
        e = np.array([grade_notches(snap, m, s, sh).loc[idx].values - sa for _, m, s, sh in G[f]])
        err[f], sq[f] = e, e.astype(float) ** 2
        print(f"  {f}: {len(G[f])} variants")

    n = len(tick)
    rng = np.random.default_rng(0)
    cv = {f: [] for f in FACTORS}
    base_cv = {f: [] for f in FACTORS}
    picks = {f: {} for f in FACTORS}
    for _ in range(args.repeats):
        folds = np.array_split(rng.permutation(n), args.folds)
        for test in folds:
            train = np.setdiff1d(np.arange(n), test)
            for f in FACTORS:
                best = int(np.argmin(sq[f][:, train].mean(axis=1)))  # ties -> earliest (current model first)
                picks[f][best] = picks[f].get(best, 0) + 1
                cv[f].append(sq[f][best, test])
                base_cv[f].append(sq[f][0, test])

    def mean(lst):
        return float(np.concatenate(lst).mean())

    rows, final = [], {}
    for f in FACTORS:
        full_best = int(np.argmin(sq[f].mean(axis=1)))
        final[f] = G[f][full_best][0]
        rows.append({
            "factor": f,
            "current (all 40)": sq[f][0].mean(),
            "CV current": mean(base_cv[f]),
            "CV tuned": mean(cv[f]),
            "best on all": sq[f][full_best].mean(),
            "chosen on all": G[f][full_best][0],
        })
    tab = pd.DataFrame(rows).set_index("factor")
    pd.set_option("display.width", 200)
    print(tab.round(2).to_string())
    tot = lambda c: tab[c].mean()  # equal cells per factor
    print(f"\nTOTAL MSE  current {tot('current (all 40)'):.2f} | CV current {tot('CV current'):.2f}"
          f" | CV tuned {tot('CV tuned'):.2f} | tuned in-sample {tot('best on all'):.2f}")
    print("\nHow often each setting was chosen across folds:")
    for f in FACTORS:
        top = sorted(picks[f].items(), key=lambda kv: -kv[1])[:4]
        print(f"  {f}: " + "; ".join(f"{G[f][k][0]} ({v})" for k, v in top))
    if args.out:
        with open(args.out, "w") as fh:
            json.dump({"table": tab.reset_index().to_dict("records"), "final": final}, fh, indent=1, default=float)


if __name__ == "__main__":
    main()

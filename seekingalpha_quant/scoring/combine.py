"""Combine the five per-factor scores into one overall Quant Rating."""

import functools

import pandas as pd

from seekingalpha_quant.config import FACTOR_WEIGHTS, QUANT_SCORE_CUTOFFS, percentile_to_rating

FACTORS = ("valuation", "growth", "profitability", "momentum", "eps_revisions", "sector_specific")


def combine_factors(factor_frames, sector_col="sector"):
    """factor_frames: {factor_name: DataFrame(ticker, sector_col, f'{factor_name}_score', f'{factor_name}_grade')}

    Returns one DataFrame keyed by ticker with every factor's score/grade,
    plus overall_score (weighted average of factor scores, ignoring any
    factor missing for a given ticker and renormalizing the weights that
    are present) and overall_rating.
    """
    missing = set(FACTORS) - set(factor_frames)
    if missing:
        raise ValueError(f"missing factor frames: {sorted(missing)}")

    merged = functools.reduce(
        lambda left, right: pd.merge(left, right, on=["ticker", sector_col], how="outer"),
        (factor_frames[f] for f in FACTORS),
    )

    score_cols = [f"{f}_score" for f in FACTORS]
    weights = pd.Series({f"{f}_score": FACTOR_WEIGHTS[f] for f in FACTORS})

    scores = merged[score_cols]
    present_weight = scores.notna().mul(weights, axis=1).sum(axis=1)
    weighted_sum = scores.mul(weights, axis=1).sum(axis=1, skipna=True)
    # float("nan"), not pd.NA: keeps `overall` a plain float64 Series so the
    # `p == p` NaN-check below (NaN != NaN) works instead of raising on
    # pd.NA's ambiguous boolean value.
    overall = weighted_sum / present_weight.replace(0, float("nan"))

    merged["quant_score"] = merged.apply(sa_quant_score, axis=1)
    merged["quant_rating"] = merged["quant_score"].apply(
        lambda q: next(r for c, r in QUANT_SCORE_CUTOFFS if q >= c) if q == q else None)
    merged["overall_score"] = overall
    merged["overall_rating"] = merged["overall_score"].apply(
        lambda p: percentile_to_rating(p) if p == p else None
    )
    return merged


GRADE_NOTCH = {g: i for i, g in enumerate(
    ["F", "D-", "D", "D+", "C-", "C", "C+", "B-", "B", "B+", "A-", "A", "A+"])}
SA_FACTORS = ("valuation", "growth", "profitability", "momentum", "eps_revisions")


# SA's FAQ: a stock is "disqualified from anything higher than a Neutral
# rating" with "a D+ or worse for Growth, Momentum, and EPS Revisions and a
# D- or worse for Value and Profitability".
CAP_AT = {"valuation": "D-", "profitability": "D-", "growth": "D+", "momentum": "D+", "eps_revisions": "D+"}
HOLD_MAX = 3.49


def sa_quant_score(row):
    """SA-style 1-5 Quant score from the five factor grades.

    Base: rises with the average grade (observed: 4.7-5.0 with no weak
    factor). Capped at Hold by SA's documented disqualification rule above.
    SA also uses size and risk, which this ignores.
    """
    grades = {f: row.get(f"{f}_grade") for f in SA_FACTORS}
    notches = [GRADE_NOTCH[g] for g in grades.values() if isinstance(g, str)]
    if not notches:
        return float("nan")
    base = min(5.0, 1.0 + 4.0 * (sum(notches) / len(notches)) / 9.5)
    if any(isinstance(g, str) and GRADE_NOTCH[g] <= GRADE_NOTCH[CAP_AT[f]] for f, g in grades.items()):
        base = min(base, HOLD_MAX)
    return round(base, 2)

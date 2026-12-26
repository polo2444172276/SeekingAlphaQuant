"""Shared sector-relative percentile ranking used by every factor."""

import numpy as np
import pandas as pd

from seekingalpha_quant import config


def sector_percentile(series, sector, higher_is_better=True):
    """Rank each value within its sector group as a 0-100 percentile.

    NaNs are ignored for ranking purposes and returned as NaN (a missing
    metric should not silently count against or for a stock).
    """
    df = pd.DataFrame({"value": series, "sector": sector})
    ranked = df.groupby("sector")["value"].rank(pct=True, na_option="keep")
    percentile = ranked * 100
    if not higher_is_better:
        percentile = 100 - percentile
    return percentile


def sector_zscore(series, sector, higher_is_better=True, clip=3.0):
    """(value - sector median) / sector std, clipped to +-3, returned on a
    0-100 scale (50 = sector median). Steven Cress: SA scores every metric
    as a Z score against the sector average or median, within +-3."""
    df = pd.DataFrame({"value": series, "sector": sector})
    g = df.groupby("sector")["value"]
    med = g.transform("median")
    # robust scale (MAD): growth rates, multiples and dollar CFO have long tails
    sd = (df["value"] - med).abs().groupby(df["sector"]).transform("median") * 1.4826
    z = ((df["value"] - med) / sd.replace(0, float("nan"))).clip(-clip, clip)
    if not higher_is_better:
        z = -z
    return 50 + z * (50 / clip)


def compute_factor_score(df, metrics, sector_col="sector"):
    """Combine a set of raw metric columns into one 0-100 factor score.

    `metrics` is a {column_name: spec} mapping, e.g.
    seekingalpha_quant.config.VALUATION_METRICS. spec keys:
      higher_is_better  bool
      positive_only     values <= 0 are "NM" (not meaningful, e.g. a
                        negative P/E) and left out, as SA does
      weight            relative weight in the factor (default 1)
      sectors           only graded for these sectors (e.g. P/FFO for REITs)
      log               score log(value): a multiple's ratio to the sector median
      scoring           "percentile" / "zscore", overrides config.METRIC_SCORING
    config.SECTOR_METRIC_EXCLUDE drops metrics that SA shows as "-" for a
    sector (e.g. EV multiples and margins for banks).
    Averages the metric percentiles present for a given row (weighted) and
    ignores missing ones, rather than requiring every metric to be populated.
    """
    pcts, weights = {}, {}
    for column, spec in metrics.items():
        if column not in df:
            continue
        values = pd.to_numeric(df[column], errors="coerce")
        if spec.get("positive_only"):
            values = values.where(values > 0)
        if spec.get("log"):
            # multiples: score the ratio to the sector median (log scale)
            values = np.log(values.where(values > 0))
        if spec.get("sectors"):
            values = values.where(df[sector_col].isin(spec["sectors"]))
        excluded = [sec for sec, cols in config.SECTOR_METRIC_EXCLUDE.items() if column in cols]
        if excluded:
            values = values.where(~df[sector_col].isin(excluded))
        method = spec.get("scoring", config.METRIC_SCORING)
        scorer = sector_zscore if method == "zscore" else sector_percentile
        pcts[column] = scorer(values, df[sector_col], higher_is_better=spec["higher_is_better"])
        weights[column] = spec.get("weight", 1.0)

    pct = pd.DataFrame(pcts, index=df.index)
    w = pd.Series(weights)
    present = pct.notna().mul(w, axis=1)
    score = pct.fillna(0).mul(w, axis=1).sum(axis=1) / present.sum(axis=1).replace(0, float("nan"))
    if config.RERANK_FACTOR_SCORES:
        # An average of percentiles bunches up near 50; SA's factor grades
        # use the whole A+..F range, so rank the average again within sector.
        score = sector_percentile(score, df[sector_col])
    return score

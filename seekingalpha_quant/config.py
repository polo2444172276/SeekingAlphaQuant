"""Configuration for the Seeking Alpha Quant Rating replica.

Exact Seeking Alpha weights and percentile cutoffs are not publicly
disclosed. The values below are a documented, configurable approximation —
tune them in one place rather than scattering magic numbers through the
factor/scoring code.
"""

import os

FMP_API_KEY = os.environ.get("FMP_API_KEY", "")
FMP_BASE_URL = "https://financialmodelingprep.com"

# Snapshot "as of" date (YYYY-MM-DD). Price-based metrics stop at this date's
# close; default today. Set with SNAPSHOT_AS_OF to rescore a past day.
SNAPSHOT_AS_OF = os.environ.get("SNAPSHOT_AS_OF") or None

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".cache")

# --- Metrics per factor -----------------------------------------------
# higher_is_better=False means the raw metric is inverted before ranking
# (e.g. a lower P/E is a better valuation score).
# SA's valuation set (TTM and forward). Non-positive multiples are NM.
_LOW = {"higher_is_better": False, "positive_only": True, "log": True}
VALUATION_METRICS = {
    "pe_nongaap_ttm": _LOW,
    "pe_nongaap_fwd": _LOW,
    "pe_gaap_ttm": _LOW,
    "peg_ratio": _LOW,
    "ev_sales_ttm": _LOW,
    "ev_sales_fwd": _LOW,
    "ev_ebitda_ttm": _LOW,
    "ev_ebit_ttm": _LOW,
    "ps_ttm": _LOW,
    "ps_fwd": _LOW,
    "pb_ratio": _LOW,
    "pcf_ttm": _LOW,
    "dividend_yield": {"higher_is_better": True},
    "p_ffo_ttm": {"higher_is_better": False, "positive_only": True, "sectors": ["Real Estate"]},
    "valuation_vs_5y": {"higher_is_better": False, "weight": 2},
}
# 5-fold CV on 40 stocks (scripts/sa_grade_cv.py): valuation metrics fit SA
# better as sector percentiles than as robust Z scores.
for _spec in VALUATION_METRICS.values():
    _spec["scoring"] = "percentile"

# SA's growth set: TTM year-over-year and forward (FY1 estimate vs last FY).
# EBITDA = EBIT + D&A from the statements (FMP's EBITDA field is unreliable).
# Earnings/cash-flow growth is measured off |base| (a shrinking loss counts
# as growth; BA gets A+ growth from SA): 5-fold CV on 40 stocks preferred it
# to leaving a negative base NM, and forward growth at double weight.
GROWTH_METRICS = {
    "revenue_growth_ttm": {"higher_is_better": True},
    "revenue_growth_fwd": {"higher_is_better": True, "weight": 2},
    "ebitda_growth_ttm_abs": {"higher_is_better": True},
    "ebit_growth_ttm_abs": {"higher_is_better": True},
    "eps_growth_ttm_abs": {"higher_is_better": True},
    "eps_growth_fwd_abs": {"higher_is_better": True, "weight": 2},
    "cfo_growth_ttm_abs": {"higher_is_better": True},
}

# SA's profitability set (TTM, from EODHD quarterly statements). SA's
# profitability grade tracks its cash-from-operations grade in all 10 stocks
# checked (data/steve_cress/sa_grade_replication/): CFO in dollars is a size
# measure and carries a heavy weight.
PROFITABILITY_METRICS = {
    "gross_margin_ttm": {"higher_is_better": True},
    "ebit_margin_ttm": {"higher_is_better": True},
    "ebitda_margin_ttm": {"higher_is_better": True},
    "net_margin_ttm": {"higher_is_better": True},
    "fcf_margin_ttm": {"higher_is_better": True},
    "roe_ttm": {"higher_is_better": True},
    "rotc_ttm": {"higher_is_better": True},
    "roa_ttm": {"higher_is_better": True},
    "capex_to_sales": {"higher_is_better": False},
    "asset_turnover": {"higher_is_better": True},
    "cfo_ttm": {"higher_is_better": True, "weight": 40},
    "cash_per_share": {"higher_is_better": True},
}

# SA: price return (no dividends) over 3M / 6M / 9M / 1Y, calendar-month anchored.
MOMENTUM_METRICS = {
    "price_return_3m": {"higher_is_better": True},
    "price_return_6m": {"higher_is_better": True},
    "price_return_9m": {"higher_is_better": True},
    "price_return_12m": {"higher_is_better": True},
}

# SA grades revisions by the FY1 up-revision share (last 90 days) within
# sector. EODHD has up/down counts for 30 days only, and that 30-day share
# fit SA worse (on both universes) than the 90-day change in the FY1
# consensus EPS, which covers SA's window -- so only the latter is used.
EPS_REVISIONS_METRICS = {
    "fy1_eps_trend_90d": {"higher_is_better": True},
}

# One metric per sector, each only populated for the sector(s) it applies
# to (every other row is NaN for that column) -- sector_percentile ranks
# within-sector and treats NaN as "no opinion", so a ticker in a
# not-yet-covered sector (Energy, Industrials, Basic Materials, Utilities)
# just gets sector_specific_score = None rather than a penalized 0.
# See seekingalpha_quant/data/sector_specific.py for how each is computed
# and why the others (same-store sales, SaaS net-revenue-retention,
# regulated utility ROE, O&G reserves) aren't -- they aren't in any
# standard financial statement, so there's nothing to compute from FMP.
SECTOR_SPECIFIC_METRICS = {
    "rule_of_40": {"higher_is_better": True},        # Technology, Communication Services
    "nim_proxy": {"higher_is_better": True},          # Financial Services
    "ffo_margin": {"higher_is_better": True},         # Real Estate
    "rd_intensity": {"higher_is_better": True},       # Healthcare
    "inventory_turnover": {"higher_is_better": True}, # Consumer Cyclical, Consumer Defensive
}

FACTOR_METRICS = {
    "valuation": VALUATION_METRICS,
    "growth": GROWTH_METRICS,
    "profitability": PROFITABILITY_METRICS,
    "momentum": MOMENTUM_METRICS,
    "eps_revisions": EPS_REVISIONS_METRICS,
    "sector_specific": SECTOR_SPECIFIC_METRICS,
}

# --- Combining factors into an overall rating ---------------------------
# SA has five factors; the sector-specific score is kept as a column for
# reference but carries no weight (it inflated e.g. PLD's overall score).
# combine_factors() renormalizes over whichever factors are present.
# scoring.combine.sa_quant_score gives the SA-style 1-5 score with its
# weak-factor cap.
FACTOR_WEIGHTS = {
    "valuation": 1 / 5,
    "growth": 1 / 5,
    "profitability": 1 / 5,
    "momentum": 1 / 5,
    "eps_revisions": 1 / 5,
    "sector_specific": 0.0,
}

# Metrics SA shows as "-" (not applicable) for a whole sector.
SECTOR_METRIC_EXCLUDE = {
    "Financials": [
        "ev_sales_ttm", "ev_sales_fwd", "ev_ebitda_ttm", "ev_ebit_ttm",
        "gross_margin_ttm", "ebit_margin_ttm", "ebitda_margin_ttm", "fcf_margin_ttm",
        "rotc_ttm", "capex_to_sales", "asset_turnover", "ebitda_growth_ttm", "ebit_growth_ttm",
    ],
    # REITs are valued on FFO, not earnings (p_ffo_ttm below).
    "Real Estate": ["pe_nongaap_ttm", "pe_nongaap_fwd", "pe_gaap_ttm", "peg_ratio"],
}

# How each metric is scored within its sector: "percentile" (rank) or
# "zscore" (vs sector median / std, clipped +-3, as Steven Cress describes).
METRIC_SCORING = "zscore"  # robust (median / MAD); multiples on log scale

# Re-rank each factor's averaged metric percentiles within sector before
# grading (see factors/base.py).
RERANK_FACTOR_SCORES = True

# Percentile (0-100, inclusive lower bound) -> letter grade, highest first.
GRADE_CUTOFFS = [
    (97, "A+"),
    (90, "A"),
    (80, "A-"),
    (70, "B+"),
    (60, "B"),
    (50, "B-"),
    (40, "C+"),
    (30, "C"),
    (20, "C-"),
    (15, "D+"),
    (10, "D"),
    (5, "D-"),
    (0, "F"),
]

# SA's 1-5 quant score -> rating (Guo & Jame, Univ. of Kentucky, citing SA):
# Strong Sell < 1.5 <= Sell < 2.5 <= Hold < 3.5 <= Buy < 4.5 <= Strong Buy.
QUANT_SCORE_CUTOFFS = [(4.5, "Strong Buy"), (3.5, "Buy"), (2.5, "Hold"), (1.5, "Sell"), (0, "Strong Sell")]

# Percentile (0-100, inclusive lower bound) -> overall rating, highest first.
RATING_CUTOFFS = [
    (80, "Strong Buy"),
    (60, "Buy"),
    (40, "Hold"),
    (20, "Sell"),
    (0, "Strong Sell"),
]


# --- Small-cap / "under the radar" screen -------------------------------
# Thresholds for scripts/run_smallcap_snapshot.py's coverage+liquidity
# screen (not part of the 5-factor Quant Rating weighting -- these filter
# which rows are worth a human's attention, they don't affect any score).
SMALLCAP_MAX_COVERAGE = 5          # total analyst ratings outstanding (grades-consensus)
SMALLCAP_MIN_DOLLAR_VOLUME = 5_000_000  # trailing-20-day average $ volume


# Per-factor shift of the percentile before the letter cutoffs (positive =
# stricter). SA hands out F valuation grades to most expensive large caps.
# Chosen by 5-fold CV on 40 stocks (scripts/sa_grade_cv.py).
FACTOR_GRADE_SHIFT = {"valuation": 5, "growth": 5, "profitability": -5}


def percentile_to_grade(percentile, factor=None):
    percentile = percentile - FACTOR_GRADE_SHIFT.get(factor, 0)
    for cutoff, grade in GRADE_CUTOFFS:
        if percentile >= cutoff:
            return grade
    return GRADE_CUTOFFS[-1][1]


def percentile_to_rating(percentile):
    for cutoff, rating in RATING_CUTOFFS:
        if percentile >= cutoff:
            return rating
    return RATING_CUTOFFS[-1][1]

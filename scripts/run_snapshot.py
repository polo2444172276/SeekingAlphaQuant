"""One-off: today's Seeking-Alpha-style Quant factor grades for the configured
ticker universe (seekingalpha_quant/data/universe.py).

Usage:
    python scripts/run_snapshot.py
    python scripts/run_snapshot.py --tickers AAPL MSFT
"""

import argparse
import datetime as dt
import os
import sys

import pandas as pd

from dotenv import load_dotenv

# Must run before importing seekingalpha_quant.config, which reads
# FMP_API_KEY from the environment at import time.
load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from seekingalpha_quant.data.fmp_client import FMPClient
from seekingalpha_quant.data.universe import TICKERS
from seekingalpha_quant.data.fundamentals import build_fundamentals_panel
from seekingalpha_quant.data.prices import build_momentum_panel, fetch_price_history
from seekingalpha_quant.data.estimates import build_eps_revisions_panel
from seekingalpha_quant.data.sector_specific import build_sector_specific_panel
from seekingalpha_quant.data import eodhd_fundamentals
from seekingalpha_quant.factors import (
    valuation, growth, profitability, momentum, eps_revisions, sector_specific,
)
from seekingalpha_quant.scoring.combine import combine_factors
from seekingalpha_quant.config import FACTOR_METRICS, SNAPSHOT_AS_OF


def main():
    parser = argparse.ArgumentParser(description="Run today's factor-grade snapshot.")
    parser.add_argument("--tickers", nargs="*", help="Subset of tickers (default: full universe)")
    parser.add_argument("--wide-universe", action="store_true",
                        help="Grade against ~4,300 US listed stocks (EODHD peers), as SA does")
    parser.add_argument("--out-dir", default=os.path.join(os.path.dirname(__file__), "..", "data", "snapshots"))
    args = parser.parse_args()

    if not os.environ.get("FMP_API_KEY"):
        sys.exit("FMP_API_KEY is not set. Copy .env.example to .env and fill in your key.")

    tickers = args.tickers or TICKERS
    client = FMPClient()

    print(f"Fetching fundamentals for {len(tickers)} tickers...", file=sys.stderr)
    fundamentals_df = build_fundamentals_panel(client, tickers)

    # SA groups by GICS sector; FMP's own sector names stay in fmp_sector
    # (the sector-specific metrics are keyed on them).
    print("Fetching EODHD fundamentals (GICS sector, statements, estimates)...", file=sys.stderr)
    eodhd_df = eodhd_fundamentals.build_panel(fundamentals_df["ticker"])
    fundamentals_df = fundamentals_df.rename(columns={"sector": "fmp_sector"}).merge(eodhd_df, on="ticker", how="left")
    fundamentals_df["sector"] = fundamentals_df["gics_sector"].fillna(fundamentals_df["fmp_sector"])
    fundamentals_df = eodhd_fundamentals.add_valuation_metrics(fundamentals_df)
    print("Fetching 5-year prices for own-history valuation...", file=sys.stderr)
    closes = {}
    for t in fundamentals_df["ticker"]:
        hist = fetch_price_history(client, t, lookback_days=5 * 366 + 120, adjusted=False)
        closes[t] = hist["close"] if not hist.empty else None
    fundamentals_df = eodhd_fundamentals.add_history_metrics(fundamentals_df, closes)

    print(f"Fetching price history for momentum...", file=sys.stderr)
    momentum_df = build_momentum_panel(client, tickers)
    momentum_df = momentum_df.merge(fundamentals_df[["ticker", "sector"]], on="ticker", how="left")

    print(f"Fetching analyst grade changes for EPS revisions proxy...", file=sys.stderr)
    eps_df = build_eps_revisions_panel(client, tickers)
    eps_df = eps_df.merge(fundamentals_df, on="ticker", how="left")

    print("Fetching sector-specific fundamentals...", file=sys.stderr)
    sector_df = build_sector_specific_panel(client, fundamentals_df["ticker"], fundamentals_df["fmp_sector"])
    sector_df = sector_df.merge(
        fundamentals_df[["ticker", "sector", "fmp_sector", "revenue_growth_yoy", "net_margin"]], on="ticker", how="left"
    )
    is_rule40_sector = sector_df["fmp_sector"].isin(["Technology", "Communication Services"])
    sector_df.loc[is_rule40_sector, "rule_of_40"] = (
        sector_df.loc[is_rule40_sector, "revenue_growth_yoy"] + sector_df.loc[is_rule40_sector, "net_margin"]
    ) * 100

    if args.wide_universe:
        from seekingalpha_quant.data import wide_universe
        print("Building wide-universe peers (EODHD)...", file=sys.stderr)
        as_of = SNAPSHOT_AS_OF or dt.date.today().isoformat()
        peer_f, peer_m, peer_closes = wide_universe.build_peer_panels(as_of, exclude=fundamentals_df["ticker"])
        peer_f = eodhd_fundamentals.add_valuation_metrics(peer_f)
        peer_f = eodhd_fundamentals.add_history_metrics(peer_f, peer_closes)
        print(f"  {len(peer_f)} peers", file=sys.stderr)
        fundamentals_df["is_peer"] = False
        fundamentals_df = pd.concat([fundamentals_df, peer_f], ignore_index=True)
        momentum_df = pd.concat([momentum_df, peer_m.merge(peer_f[["ticker", "sector"]], on="ticker")], ignore_index=True)
        eps_df = pd.concat([eps_df, peer_f], ignore_index=True)
        sector_df = pd.concat([sector_df, peer_f[["ticker", "sector"]]], ignore_index=True)

    factor_frames = {
        "valuation": valuation.compute(fundamentals_df),
        "growth": growth.compute(fundamentals_df),
        "profitability": profitability.compute(fundamentals_df),
        "momentum": momentum.compute(momentum_df),
        "eps_revisions": eps_revisions.compute(eps_df),
        "sector_specific": sector_specific.compute(sector_df),
    }

    result = combine_factors(factor_frames)

    # Sub-metric raw values, for the dashboard's per-factor drill-down --
    # combine_factors only keeps the aggregated factor score/grade, so pull
    # the underlying numbers straight from the raw panels instead of
    # recomputing anything.
    raw_metric_cols = [
        col for metrics in FACTOR_METRICS.values() for col in metrics
    ] + ["return_1w"] + [c for c in fundamentals_df.columns
                          if c.endswith(("_abs", "_cagr_3y", "_growth_ttm", "_growth_fwd"))] + (["is_peer"] if args.wide_universe else [])
    raw_metric_cols = list(dict.fromkeys(raw_metric_cols))
    raw_panels = fundamentals_df.merge(
        momentum_df.drop(columns=["sector"], errors="ignore"), on="ticker", how="outer"
    ).merge(
        eps_df[["ticker"] + [c for c in eps_df.columns if c not in fundamentals_df.columns]],
        on="ticker", how="outer"
    ).merge(
        sector_df.drop(columns=["sector", "fmp_sector", "revenue_growth_yoy", "net_margin"], errors="ignore"),
        on="ticker", how="outer",
    )
    result = result.merge(
        raw_panels[["ticker"] + raw_metric_cols], on="ticker", how="left"
    )

    result = result.sort_values("overall_score", ascending=False)

    display_cols = [
        "ticker", "sector",
        "valuation_grade", "growth_grade", "profitability_grade",
        "momentum_grade", "eps_revisions_grade", "sector_specific_grade",
        "overall_score", "overall_rating",
    ]
    print(result[display_cols].to_string(index=False))

    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{SNAPSHOT_AS_OF or dt.date.today().isoformat()}.csv")
    result.to_csv(out_path, index=False)
    print(f"\nSaved snapshot to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()

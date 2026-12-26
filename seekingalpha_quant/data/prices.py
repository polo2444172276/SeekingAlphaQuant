"""Daily price history and trailing-return momentum metrics per ticker."""

import datetime as dt
import sys

import pandas as pd

from seekingalpha_quant import config
from seekingalpha_quant.data.fmp_client import SymbolNotEntitled


def fetch_price_history(client, ticker, lookback_days=380, adjusted=True):
    """Fetch daily adjusted close history covering the trailing `lookback_days`.

    Uses dividend-adjusted close (both split- and dividend-adjusted), not
    FMP's plain "full" endpoint -- that one is split-adjusted only, which
    understates trailing returns for higher-dividend-yield names.

    Well under FMP's ~5000-row-per-request cap, so a single call suffices
    (unlike the multi-decade backfill case in the sibling backtest project).
    Returns an empty DataFrame if FMP 402s the symbol under the current plan.
    """
    start = (dt.date.today() - dt.timedelta(days=lookback_days)).isoformat()
    # adjusted=False: split-adjusted only ("full" endpoint, column `close`) --
    # SA's momentum is price return, without dividends.
    path = "/stable/historical-price-eod/dividend-adjusted" if adjusted else "/stable/historical-price-eod/full"
    try:
        rows = client.get(path, {"symbol": ticker, "from": start})
    except SymbolNotEntitled as exc:
        print(f"[skip] {ticker}: {exc}", file=sys.stderr)
        return pd.DataFrame()
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()
    if config.SNAPSHOT_AS_OF:
        df = df[df.index <= pd.Timestamp(config.SNAPSHOT_AS_OF)]
    return df


def _return_since(df, close_col, days_ago):
    if df.empty:
        return None
    target = df.index.max() - pd.Timedelta(days=days_ago)
    past = df[df.index <= target]
    if past.empty:
        return None
    start_price = past[close_col].iloc[-1]
    end_price = df[close_col].iloc[-1]
    if not start_price:
        return None
    return end_price / start_price - 1


def _return_months(df, close_col, months):
    """Price return since the same calendar day `months` months ago (last
    close on or before it), the way SA's 3M/6M/9M/1Y figures are anchored."""
    if df.empty:
        return None
    target = df.index.max() - pd.DateOffset(months=months)
    past = df[df.index <= target]
    if past.empty:
        return None
    start_price = past[close_col].iloc[-1]
    if not start_price:
        return None
    return df[close_col].iloc[-1] / start_price - 1


def _return_ytd(df, close_col):
    if df.empty:
        return None
    year_start = pd.Timestamp(year=df.index.max().year, month=1, day=1)
    past = df[df.index <= year_start]
    if past.empty:
        # No trading day on/before Jan 1 in range (e.g. new listing) — use the
        # earliest available bar this year as the baseline instead.
        this_year = df[df.index.year == df.index.max().year]
        if this_year.empty:
            return None
        start_price = this_year[close_col].iloc[0]
    else:
        start_price = past[close_col].iloc[-1]
    end_price = df[close_col].iloc[-1]
    if not start_price:
        return None
    return end_price / start_price - 1


def _avg_dollar_volume(df, close_col, days=20):
    """Trailing N-day average $ volume -- a liquidity proxy (not a scored
    factor metric, used by scripts/run_smallcap_snapshot.py's screen)."""
    if df.empty or "volume" not in df:
        return None
    recent = df.iloc[-days:]
    dollar_vol = recent[close_col] * recent["volume"]
    return dollar_vol.mean() if not dollar_vol.empty else None


def compute_momentum_row(client, ticker):
    df = fetch_price_history(client, ticker)
    close_col = "adjClose"
    return {
        "ticker": ticker,
        "return_1w": _return_since(df, close_col, 7),
        "return_1m": _return_since(df, close_col, 30),
        "return_3m": _return_since(df, close_col, 91),
        "return_6m": _return_since(df, close_col, 182),
        "return_9m": _return_since(df, close_col, 273),
        "return_12m": _return_since(df, close_col, 365),
        "return_ytd": _return_ytd(df, close_col),
        "avg_dollar_volume": _avg_dollar_volume(df, close_col),
        **_price_returns(client, ticker),
    }


def _price_returns(client, ticker):
    df = fetch_price_history(client, ticker, adjusted=False)
    return {f"price_return_{m}m": _return_months(df, "close", m) for m in (3, 6, 9, 12)}


def build_momentum_panel(client, tickers):
    rows = [compute_momentum_row(client, ticker) for ticker in tickers]
    return pd.DataFrame(rows)

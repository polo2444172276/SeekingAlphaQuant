"""A Seeking-Alpha-sized universe (~4,300 US listed common stocks).

SA grades each stock against its whole sector across ~4,300 US stocks; the
S&P 500 alone puts every large cap mid-table on size-type metrics (cash
from operations in dollars above all). Peers come from EODHD:
  - listing: NYSE / NASDAQ / AMEX common stocks (exchange-symbol-list)
  - liquidity: 20-day average dollar volume >= MIN_DOLLAR_VOLUME, price >= $1
  - prices: the bulk end-of-day Parquet files in Supabase Storage
    (eodhd/eod/exchange=US/), topped up with eod-bulk-last-day
  - fundamentals and estimates: eodhd_fundamentals (as for the core names)
FMP is used only for the core universe; peers get the same metric columns
computed from EODHD data.
"""

import datetime as dt
import json
import os

import numpy as np
import pandas as pd
import requests

from seekingalpha_quant import config
from seekingalpha_quant.data import eodhd_fundamentals

MIN_DOLLAR_VOLUME = 300_000
MIN_PRICE = 1.0
EXCHANGES = ("NYSE", "NASDAQ", "AMEX", "NYSE ARCA", "NYSE MKT", "BATS")
BULK_PREFIX = "eodhd/eod/exchange=US/"
LOCAL_DIR = os.path.join(config.CACHE_DIR, "eodhd_bulk")


def _download_bulk_parquet():
    """Mirror the bulk EOD Parquet files from Supabase Storage (once)."""
    from seekingalpha_quant.data import supabase_db as db
    os.makedirs(LOCAL_DIR, exist_ok=True)
    names, off = [], 0
    while True:
        r = db._req("POST", f"/storage/v1/object/list/{db.BUCKET}",
                    json={"prefix": BULK_PREFIX, "limit": 1000, "offset": off}).json()
        names += [x["name"] for x in r]
        if len(r) < 1000:
            break
        off += 1000
    for n in names:
        p = os.path.join(LOCAL_DIR, n)
        if not os.path.exists(p):
            with open(p + ".tmp", "wb") as f:
                f.write(db.download(BULK_PREFIX + n))
            os.rename(p + ".tmp", p)


def _bulk_day(date):
    """One day of EODHD bulk EOD (cached on disk)."""
    p = os.path.join(LOCAL_DIR, f"lastday_{date}.json")
    if not os.path.exists(p):
        r = requests.get("https://eodhd.com/api/eod-bulk-last-day/US",
                         params={"date": date, "fmt": "json"}, timeout=120)
        r.raise_for_status()
        with open(p, "w") as f:
            f.write(r.text)
    rows = json.load(open(p))
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.rename(columns={"code": "symbol"})
    return df[["symbol", "date", "close", "adjusted_close", "volume"]]


def load_prices(as_of, start="2021-06-01"):
    """Daily close / adjusted_close / volume for all US symbols up to as_of."""
    import duckdb
    _download_bulk_parquet()
    con = duckdb.connect()
    df = con.sql(
        f"select replace(symbol, '.US', '') symbol, date, close, adjusted_close, volume "
        f"from read_parquet('{LOCAL_DIR}/*.parquet') where date >= '{start}' and date <= '{as_of}'"
    ).df()
    df["date"] = pd.to_datetime(df["date"])
    last = df["date"].max()
    for d in pd.bdate_range(last + pd.Timedelta(days=1), as_of):
        day = _bulk_day(d.date().isoformat())
        if not day.empty:
            day["date"] = pd.to_datetime(day["date"])
            df = pd.concat([df, day], ignore_index=True)
    return df.drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])


def split_adjusted(g):
    """Split-adjusted (not dividend-adjusted) close for one symbol: keep only
    the large jumps (splits) of adjusted_close / close, drop the small ones
    (dividends)."""
    ratio = (g["adjusted_close"] / g["close"]).replace([np.inf, -np.inf], np.nan).ffill()
    step = ratio / ratio.shift(1)
    split = step.where((step > 1.25) | (step < 0.8), 1.0).fillna(1.0)
    # factor applied to dates before each split: product of 1/step over later splits
    factor = (1.0 / split)[::-1].cumprod()[::-1].shift(-1).fillna(1.0)
    return g["close"] * factor


def select_peers(prices, as_of, exclude=()):
    syms = requests.get("https://eodhd.com/api/exchange-symbol-list/US",
                        params={"fmt": "json", "type": "common_stock"}, timeout=120).json()
    listed = {s["Code"] for s in syms if s["Exchange"] in EXCHANGES}
    recent = prices[prices["date"] > pd.Timestamp(as_of) - pd.Timedelta(days=30)]
    liq = recent.groupby("symbol").agg(
        dv=("close", lambda c: (c * recent.loc[c.index, "volume"]).tail(20).mean()),
        px=("close", "last"),
    )
    ok = liq[(liq.dv >= MIN_DOLLAR_VOLUME) & (liq.px >= MIN_PRICE)].index
    return sorted(set(ok) & listed - set(exclude))


def _months_return(close, months):
    if close.empty:
        return None
    target = close.index.max() - pd.DateOffset(months=months)
    past = close[close.index <= target]
    if past.empty or not past.iloc[-1]:
        return None
    return close.iloc[-1] / past.iloc[-1] - 1


def build_peer_panels(as_of, exclude=()):
    """Returns (fundamentals-like df, momentum df, {symbol: close series})."""
    prices = load_prices(as_of)
    peers = select_peers(prices, as_of, exclude)
    prices = prices[prices["symbol"].isin(peers)]
    closes, mom = {}, []
    for sym, g in prices.groupby("symbol"):
        c = split_adjusted(g.set_index("date"))
        closes[sym] = c
        mom.append({"ticker": sym, **{f"price_return_{m}m": _months_return(c, m) for m in (3, 6, 9, 12)}})
    data = eodhd_fundamentals.fetch_many(peers)
    rows = []
    for sym in peers:
        d = data.get(sym) or {}
        r = eodhd_fundamentals.derive_metrics(sym, d, as_of)
        hl = eodhd_fundamentals._section(d, "Highlights")
        bs = eodhd_fundamentals._quarters(d, "Balance_Sheet", as_of)
        b = bs[0] if bs else {}
        num = eodhd_fundamentals._num
        price = closes[sym].iloc[-1] if sym in closes and not closes[sym].empty else None
        shares = num(eodhd_fundamentals._section(d, "SharesStats").get("SharesOutstanding"))
        mcap = price * shares if price and shares else num(hl.get("MarketCapitalization"))
        debt = num(b.get("shortLongTermDebtTotal")) or 0.0
        cash = num(b.get("cashAndShortTermInvestments")) or num(b.get("cash")) or 0.0
        equity = num(b.get("totalStockholderEquity"))
        r.update({
            "price": price, "market_cap": mcap,
            "enterprise_value": mcap + debt - cash if mcap else None,
            "pb_ratio": mcap / equity if mcap and equity else None,
            "peg_ratio": num(hl.get("PEGRatio")),
            "dividend_yield": num(hl.get("DividendYield")),
            "sector": r["gics_sector"], "is_peer": True,
        })
        rows.append(r)
    return pd.DataFrame(rows), pd.DataFrame(mom), closes

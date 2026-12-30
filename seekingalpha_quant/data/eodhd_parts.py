"""Read EODHD Parquet parts from Storage (eodhd/eod/..., eodhd/fundamentals/...) when the same symbol
appears in several parts, so the newest data wins.

Part names (bucket market-data, eodhd/{eod,fundamentals}/exchange=EX/):
  part-<YYYYMMDDTHHMM>-<NNNN>.parquet   backfill (scripts/eodhd_backfill.py): full history per symbol
  part-<YYYYMMDDTHHMM>-b<NNNN>.parquet  daily update (scripts/eodhd_daily_update.py): only the new days
                                        (bulk last-day prices or per-symbol increments), "partial"
  part-<YYYYMMDDTHHMM>-f<NNNN>.parquet  daily update: full history refetched after a split / dividend,
                                        or for a new listing
  fundamentals: part-<run>-<NNNN> (backfill), part-<run>-e/r/n<NNNN> (daily: earnings, rotation, new)
Plain name order is run order: the run stamp comes first and has a fixed width, and within one run
"-0001" < "-b0001" < "-f0001" (digits sort before letters), so a refetch beats the same run's bulk rows.

Prices: per symbol, F = the newest full-history part holding it. Rows from F are used for every date up
to F's last date (older parts are dropped: their adjusted_close is on an older split / dividend basis);
after that date, the newest partial part wins per date. A symbol with no full part (e.g. a listing only
seen in bulk rows) takes the newest row per date.
Fundamentals: newest fetched_at per symbol, ties broken by part name (later part wins).
"""
import glob
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


def part_files(eod_dir):
    """Sorted *.parquet files of a directory (or a list of paths), oldest part first."""
    if isinstance(eod_dir, (list, tuple)):
        files = [str(f) for f in eod_dir]
    else:
        files = glob.glob(str(Path(eod_dir) / "*.parquet"))
    return sorted(files, key=lambda f: Path(f).name)


def is_partial(name):
    """True for a daily part with only new days (…-b0001.parquet)."""
    return Path(name).stem.rsplit("-", 1)[-1].startswith("b")


def read_eod(eod_dir, columns, symbols=None, min_date=None):
    """All rows of the parts, resolved so each (symbol, date) appears once (see module doc).
    columns must include symbol and date; returns a DataFrame with those columns, sorted by symbol, date."""
    cols = list(dict.fromkeys(["symbol", "date"] + list(columns)))
    sym_set = pa.array(sorted(symbols)) if symbols is not None else None
    tabs, seen, multi = [], set(), set()
    for rank, f in enumerate(part_files(eod_dir)):
        t = pq.read_table(f, columns=cols)
        if sym_set is not None:
            t = t.filter(pc.is_in(t.column("symbol"), value_set=sym_set))
        if min_date is not None:
            t = t.filter(pc.greater_equal(t.column("date"), pa.scalar(min_date, t.schema.field("date").type)))
        if not t.num_rows:
            continue
        u = set(pc.unique(t.column("symbol")).to_pylist())
        multi |= u & seen
        seen |= u
        for c in ("open", "high", "low", "close", "adjusted_close"):   # some parts store int64 prices
            i = t.schema.get_field_index(c)
            if i >= 0 and t.schema.field(c).type != pa.float64():
                t = t.set_column(i, c, pc.cast(t.column(c), pa.float64()))
        t = t.append_column("_rank", pa.array(np.full(t.num_rows, rank, np.int32)))
        t = t.append_column("_full", pa.array(np.full(t.num_rows, not is_partial(f))))
        tabs.append(t)
    if not tabs:
        return pd.DataFrame(columns=cols)
    df = pa.concat_tables(tabs, promote_options="default").to_pandas(strings_to_categorical=True)
    df["_d"] = df["date"].values.astype("datetime64[D]").astype(np.int64)
    if multi:                       # symbols in more than one part: resolve (module doc)
        mm = df["symbol"].isin(multi).values
        m = df[mm]
        frank = m[m["_full"]].groupby("symbol", observed=True)["_rank"].max()
        fr = m["symbol"].map(frank).astype(float).fillna(-1).values
        top = m[m["_rank"].values == fr]
        fmax = m["symbol"].map(top.groupby("symbol", observed=True)["_d"].max()).astype(float).fillna(-1).values
        keep = (m["_rank"].values == fr) | (m["_d"].values > fmax)
        df = pd.concat([df[~mm], m[keep]])
        df = df.sort_values(["symbol", "_d", "_rank"], kind="stable").drop_duplicates(["symbol", "_d"], keep="last")
    else:
        df = df.sort_values(["symbol", "_d"], kind="stable")
    return df.drop(columns=["_rank", "_full", "_d"]).reset_index(drop=True)


def newest_fund(files, symbols=None):
    """{symbol: file} with the newest fundamentals per symbol (fetched_at, then part name)."""
    best = {}
    for f in part_files(files):
        t = pq.read_table(f, columns=["symbol", "fetched_at"])
        for s, w in zip(t.column("symbol").to_pylist(), t.column("fetched_at").to_pylist()):
            if symbols is not None and s not in symbols:
                continue
            k = (str(w or ""), Path(f).name)
            if s not in best or k >= best[s][0]:
                best[s] = (k, f)
    return {s: f for s, (k, f) in best.items()}

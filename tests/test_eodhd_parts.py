"""Newest-part rules for EODHD Parquet parts (seekingalpha_quant/data/eodhd_parts.py)."""
import datetime as dt
import json

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from seekingalpha_quant.data.eodhd_parts import is_partial, newest_fund, part_files, read_eod


def _write(path, rows):
    t = pa.Table.from_pylist(rows)
    pq.write_table(t, path)


def _rows(sym, days, close, adj):
    return [{"symbol": sym, "date": d, "open": c, "high": c, "low": c, "close": c, "adjusted_close": a,
             "volume": 1000} for d, c, a in zip(days, close, adj)]


def test_names_sort_in_run_order():
    names = ["part-20261216T0030-b0001.parquet", "part-20261207T0018-0001.parquet",
             "part-20261216T0030-f0002.parquet", "part-20261215T0049-0042.parquet"]
    assert [n for n in part_files(names)] == ["part-20261207T0018-0001.parquet", "part-20261215T0049-0042.parquet",
                                              "part-20261216T0030-b0001.parquet", "part-20261216T0030-f0002.parquet"]
    assert is_partial("x/part-20261216T0030-b0001.parquet")
    assert not is_partial("part-20261216T0030-f0002.parquet") and not is_partial("part-20261207T0018-0001.parquet")


def test_split_refetch_has_no_jump(tmp_path):
    d0 = dt.date(2026, 11, 2)
    days = [d0 + dt.timedelta(days=i) for i in range(30)]
    # backfill (run 1): 20 days at a raw price of 100 (adjusted = raw), plus another symbol
    _write(tmp_path / "part-20261207T0018-0001.parquet",
           _rows("X.US", days[:20], [100.0] * 20, [100.0] * 20) + _rows("Y.US", days[:20], [10.0] * 20, [10.0] * 20))
    # daily run 2: bulk rows for days 20-24; a 2:1 split on day 25 is not known yet
    _write(tmp_path / "part-20261216T0030-b0001.parquet",
           _rows("X.US", days[20:25], [100.0] * 5, [100.0] * 5) + _rows("Y.US", days[20:25], [10.0] * 5, [10.0] * 5))
    # daily run 3: bulk day 25 (post split, raw 50), and the full refetch: adjusted halved before the split
    _write(tmp_path / "part-20261217T0030-b0002.parquet", _rows("X.US", days[25:26], [50.0], [50.0]))
    _write(tmp_path / "part-20261217T0030-f0003.parquet",
           _rows("X.US", days[:26], [100.0] * 25 + [50.0], [50.0] * 26))
    # daily run 4: bulk days 26-29, plus day 24 again on the old basis (a catch-up overlap): the
    # refetched full history covers day 24, so its value wins
    _write(tmp_path / "part-20261218T0030-b0004.parquet",
           _rows("X.US", days[24:25], [100.0], [100.0]) + _rows("X.US", days[26:], [50.0] * 4, [50.0] * 4))

    df = read_eod(tmp_path, ["close", "adjusted_close"])
    x = df[df["symbol"] == "X.US"]
    assert len(x) == 30 and x["date"].is_unique
    a = x["adjusted_close"].to_numpy()
    assert np.allclose(a, 50.0), a                         # continuous: no artificial 2x jump
    assert np.max(np.abs(np.diff(np.log(a)))) < 1e-12
    y = df[df["symbol"] == "Y.US"]
    assert len(y) == 25 and np.allclose(y["adjusted_close"], 10.0)
    # symbols filter
    assert set(read_eod(tmp_path, ["close"], {"Y.US"})["symbol"].astype(str)) == {"Y.US"}


def test_newest_fund(tmp_path):
    def w(name, recs):
        pq.write_table(pa.Table.from_pylist([{"symbol": s, "fetched_at": f, "json": json.dumps({})}
                                             for s, f in recs]), tmp_path / name)
    w("part-20261207T0018-0002.parquet", [("A.US", "2026-12-07"), ("B.US", "2026-12-07")])
    w("part-20261216T0030-e0005.parquet", [("A.US", "2026-12-16")])
    w("part-20261216T0030-r0006.parquet", [("B.US", "2026-12-07")])      # same day: later part wins
    m = newest_fund(part_files(tmp_path))
    assert m["A.US"].endswith("e0005.parquet") and m["B.US"].endswith("r0006.parquet")

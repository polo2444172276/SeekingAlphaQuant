"""Daily adj_close for every Alpha Picks name + comparison ETFs, DB first.

Reads prices_daily from Supabase. A ticker that is missing, or whose last row
is more than 5 days older than today, is fetched with steve_cress_prices.get
(Yahoo, FMP fallback); only dates the DB does not have are inserted, so rows
from another source are never overwritten.

    from alpha_picks_prices import load
    px = load(["SPMO", "SPY"])   # DataFrame, index=date, columns=tickers (adj_close)
"""
import csv
import os
import sys
from datetime import date, timedelta

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import steve_cress_prices as live  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BENCH = ["SPMO", "SPY", "MTUM", "QQQ", "RSP", "IWM", "XMMO", "SPHB"]


def alpha_picks_lots():
    """One dict per lot: ticker, picked, closed (None=open)."""
    d = os.path.join(ROOT, "data", "steve_cress")
    cur = list(csv.DictReader(open(os.path.join(d, "alpha_picks_current.csv"))))
    clo = list(csv.DictReader(open(os.path.join(d, "alpha_picks_closed.csv"))))
    return cur, clo


def _db_rows(sid):
    return db.select("prices_daily", {"security_id": f"eq.{sid}", "select": "date,adj_close",
                                      "order": "date"})


def load(tickers, start="2022-06-01"):
    need = (pd.Timestamp(start) + pd.Timedelta(days=10)).date().isoformat()
    ids = db.security_ids("US")
    new = [t for t in tickers if t not in ids]
    if new:
        with db.change_note("alpha picks vs SPMO study: add missing tickers"):
            db.upsert("securities", [{"market": "US", "symbol": t} for t in new], on_conflict="market,symbol")
        ids = db.security_ids("US")
    stale = date.today() - timedelta(days=5)
    series = {}
    for t in tickers:
        rows = _db_rows(ids[t])
        have = {r["date"] for r in rows}
        if not rows or date.fromisoformat(rows[-1]["date"]) < stale or rows[0]["date"] > need:
            fetched, src = live._yahoo(t), "yahoo"
            if not fetched:
                fetched, src = live._fmp(t), "fmp"
            recs = [{"security_id": ids[t], "date": r[0].isoformat(), "open": r[1], "high": r[2],
                     "low": r[3], "close": r[4], "adj_close": r[5], "source": src}
                    for r in fetched if r[0].isoformat() not in have]
            if recs:
                with db.change_note(f"alpha picks vs SPMO study: {t} dates missing from DB (insert only)"):
                    db.upsert("prices_daily", recs, on_conflict="security_id,date", batch=5000)
                print(f"  + {t}: {len(recs)} new rows", file=sys.stderr)
                rows = _db_rows(ids[t])
        series[t] = pd.Series({pd.Timestamp(r["date"]): r["adj_close"] for r in rows}, name=t)
    px = pd.concat(series, axis=1).sort_index()
    return px[px.index >= start]

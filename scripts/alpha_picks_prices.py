"""Daily adj_close for every Alpha Picks name + comparison ETFs, DB first.

Reads prices_daily from Supabase. A ticker that is missing, or whose last row
is more than 5 days older than today, is refetched in full (Yahoo, FMP fallback)
and resynced with resync(): every row of the same source whose close or
adj_close changed is rewritten (so dividend/split re-adjustments reach old rows
too), rows from another source are never overwritten, and bars of a session
that has not closed yet are never written.

    from alpha_picks_prices import load
    px = load(["SPMO", "SPY"])   # DataFrame, index=date, columns=tickers (adj_close)
"""
import csv
import os
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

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


def last_closed_session():
    """Latest US trading date whose close is final (16:30 New York or later)."""
    now = datetime.now(ZoneInfo("America/New_York"))
    d = now.date() if now.hour * 60 + now.minute >= 16 * 60 + 30 else now.date() - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def yahoo_since(t, start):
    """Yahoo daily bars from `start` (a date) on; same tuples as steve_cress_prices._yahoo."""
    p1 = int(datetime(start.year, start.month, start.day, tzinfo=ZoneInfo("UTC")).timestamp())
    js = live._get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}"
                   f"?period1={p1}&period2=9999999999&interval=1d&events=div,splits",
                   {"User-Agent": "research-script/1.0"})
    if not js or not js.get("chart", {}).get("result"):
        return []
    res = js["chart"]["result"][0]
    q = (res.get("indicators", {}).get("quote") or [{}])[0]
    if not q.get("close"):
        return []
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
    out = []
    for i, ts in enumerate(res.get("timestamp") or []):
        row = (q["open"][i], q["high"][i], q["low"][i], q["close"][i], adj[i])
        if None not in row:
            out.append((datetime.fromtimestamp(ts, ZoneInfo("UTC")).date(),) + row)
    return out


def resync(t, sid, note, fetched=None, src=None, replace_sources=()):
    """Rewrite t's prices_daily rows from a fresh fetch covering every stored date. Returns counts.

    The fetch starts at the ticker's first stored date, so a dividend or split
    re-adjustment reaches all old rows and adj_close stays on one basis.
    Rows from another source are left alone unless that source is listed in
    replace_sources (only with the data owner's OK; say so in the note)."""
    old = {r["date"]: r for r in db.select("prices_daily", {"security_id": f"eq.{sid}",
                                                             "select": "date,close,adj_close,source"})}
    if fetched is None:
        start = date.fromisoformat(min(old)) if old else date(2022, 1, 1)
        fetched, src = yahoo_since(t, min(start, date(2022, 1, 1))), "yahoo"
        if not fetched:
            fetched, src = live._fmp(t), "fmp"
    cut = last_closed_session()
    recs, other = [], 0
    for r in fetched:
        d = r[0].isoformat()
        if r[0] > cut:
            continue
        o = old.get(d)
        if o and o["source"] != src and o["source"] not in replace_sources:
            other += 1
            continue
        if o and abs(o["close"] - r[4]) <= 1e-6 * abs(r[4]) and abs(o["adj_close"] - r[5]) <= 1e-6 * abs(r[5]):
            continue
        recs.append({"security_id": sid, "date": d, "open": r[1], "high": r[2], "low": r[3],
                     "close": r[4], "adj_close": r[5], "source": src})
    if recs:
        with db.change_note(note):
            db.upsert("prices_daily", recs, on_conflict="security_id,date", batch=5000)
    return {"ticker": t, "source": src, "written": len(recs), "new": sum(r["date"] not in old for r in recs),
            "skipped_other_source": other, "db_only_dates": len(set(old) - {r[0].isoformat() for r in fetched})}


def load(tickers, start="2022-06-01"):
    need = (pd.Timestamp(start) + pd.Timedelta(days=10)).date().isoformat()
    ids = db.security_ids("US")
    new = [t for t in tickers if t not in ids]
    if new:
        with db.change_note("alpha picks vs SPMO study: add missing tickers"):
            db.upsert("securities", [{"market": "US", "symbol": t} for t in new], on_conflict="market,symbol")
        ids = db.security_ids("US")
    stale = last_closed_session() - timedelta(days=4)
    series = {}
    for t in tickers:
        rows = _db_rows(ids[t])
        if not rows or date.fromisoformat(rows[-1]["date"]) < stale or rows[0]["date"] > need:
            c = resync(t, ids[t], f"{t}: refetch full history, rewrite changed rows (same source only)")
            if c["written"]:
                print(f"  ~ {t}: {c['written']} rows written ({c['new']} new)", file=sys.stderr)
                rows = _db_rows(ids[t])
        series[t] = pd.Series({pd.Timestamp(r["date"]): r["adj_close"] for r in rows}, name=t)
    px = pd.concat(series, axis=1).sort_index()
    return px[px.index >= start]

"""Resumable EODHD backfill: full daily price history and fundamentals for every stock,
within the daily API-credit budget, stored as Parquet in Supabase Storage.

Each run continues where the last one stopped. The full backfill finished 2026-12-15; the daily scheduled
task now runs scripts/eodhd_daily_update.py (incremental prices, corporate-action refetches, new listings,
fundamentals refresh). Run this script only to fill gaps (e.g. --only FILE).

Queue, in priority order (each symbol needs `eod` = 1 credit and `fund` = 10 credits):
  0  every stock Berkshire / Buffett ever held (us/buffett/holdings_quarterly.parquet)
  1  US common stocks on NYSE / NASDAQ / NYSE MKT / AMEX / NYSE ARCA / BATS, listed and delisted
     (OTC / pink sheets left out)
  2  major markets, one exchange at a time (prices, then fundamentals, then the next exchange),
     so each market can be scored as soon as it is complete: London (LSE), Toronto (TO),
     XETRA, Paris (PA), Hong Kong (HK), Shanghai (SHG), Shenzhen (SHE), Korea (KO, KQ),
     Australia (AU). Japan and India are not on EODHD (exchange not found, 2026-12) and
     FMP's plan has no non-US statements, so they are missing.
  3  common stocks on every other EODHD exchange, listed and delisted, except the German
     regional venues (F, STU, MU, DU, HM, HA, BE), which mostly repeat foreign listings
Within a priority level, all `eod` jobs run before its `fund` jobs, so price history lands first.

Storage (bucket market-data):
  eodhd/eod/exchange=EX/part-<run>-<n>.parquet           symbol, date, open, high, low, close,
                                                          adjusted_close, volume
  eodhd/fundamentals/exchange=EX/part-<run>-<n>.parquet  symbol, fetched_at, json (General,
        Highlights, Valuation, SharesStats, outstandingShares, SplitsDividends, Earnings,
        AnalystRatings, Financials with
        yearly + quarterly statements, each line carrying its filing_date)
  eodhd/backfill/state.json                               {symbol: {"eod": date, "fund": date}}
A symbol is marked done only after its part file is uploaded.

Usage: python scripts/eodhd_backfill.py [--reserve 3000] [--max-credits N] [--priority 3]
       [--local DIR]   (also keep a local copy: DIR/eod/*.parquet, DIR/fund/SYMBOL.json.gz)
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import gzip
import io
import json
import os
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

EODHD = "https://eodhd.com/api/"
# HK is served but missing from exchanges-list, so it is named here.
MAJOR_EXCHANGES = ["LSE", "TO", "XETRA", "PA", "HK", "SHG", "SHE", "KO", "KQ", "AU"]
US_EXCHANGES = {"NYSE", "NASDAQ", "NYSE MKT", "AMEX", "NYSE ARCA", "BATS"}
SKIP_EXCHANGES = {"US", "F", "STU", "MU", "DU", "HM", "HA", "BE",  # US handled separately
                  "MONEY", "EUFUND", "GBOND", "FOREX", "CC"}
COST = {"eod": 1, "fund": 10}
STATE = "eodhd/backfill/state.json"
FLUSH = {"eod": 400, "fund": 150}   # symbols per part file

S = requests.Session()
S.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
if os.environ.get("EODHD_API_TOKEN"):
    S.params = {"api_token": os.environ["EODHD_API_TOKEN"]}


def api(path, **params):
    for attempt in range(6):
        try:
            r = S.get(EODHD + path, params={"fmt": "json", **params}, timeout=120)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 404:
            return None
        if r.status_code in (402, 403):   # daily limit reached
            raise SystemExit(f"EODHD refused ({r.status_code}): daily limit reached?")
        time.sleep(2 ** attempt)
    return None


def credits_left():
    u = api("user")
    return int(u["dailyRateLimit"]) - int(u["apiRequests"]) if u else 0


# ---------------- queue ----------------
def buffett_symbols():
    h = pd.read_parquet(io.BytesIO(db.download("us/buffett/holdings_quarterly.parquet")))
    return sorted(set(h["eodhd_symbol"].dropna()))


def listing(exchange):
    out = []
    for delisted in (0, 1):
        for x in api(f"exchange-symbol-list/{exchange}", **({"delisted": 1} if delisted else {})) or []:
            if x.get("Type") == "Common Stock":
                out.append((x["Code"], x.get("Exchange"), bool(delisted)))
    return out


def build_queue(max_priority):
    q = [(0, s) for s in buffett_symbols()]
    if max_priority >= 1:
        q += [(1, f"{c}.US") for c, ex, _ in listing("US") if ex in US_EXCHANGES]
    if max_priority >= 2:  # 2.00, 2.01, ...: one major exchange finishes before the next starts
        for i, ex in enumerate(MAJOR_EXCHANGES):
            q += [(2 + i / 100, f"{c}.{ex}") for c, _, _ in listing(ex)]
    if max_priority >= 3:
        exchanges = [x["Code"] for x in api("exchanges-list") or []
                     if x["Code"] not in SKIP_EXCHANGES and x["Code"] not in MAJOR_EXCHANGES]
        for ex in exchanges:
            q += [(3, f"{c}.{ex}") for c, _, _ in listing(ex)]
    seen, out = set(), []
    for p, s in q:
        if s not in seen:
            seen.add(s)
            out.append((p, s))
    return out


# ---------------- fetch ----------------
FUND_KEYS = ("General", "Highlights", "Valuation", "SharesStats", "outstandingShares", "SplitsDividends",
             "Earnings", "AnalystRatings")


def fetch_eod(sym):
    rows = api(f"eod/{urllib.parse.quote(sym)}", period="d") or []
    return [{"symbol": sym, **{k: r.get(k) for k in ("date", "open", "high", "low", "close",
                                                     "adjusted_close", "volume")}} for r in rows]


def fetch_fund(sym):
    d = api(f"fundamentals/{urllib.parse.quote(sym)}")
    if not isinstance(d, dict) or "General" not in d:
        return None
    keep = {k: d.get(k) for k in FUND_KEYS}
    fin = d.get("Financials") or {}
    keep["Financials"] = {k: {p: (fin.get(k) or {}).get(p) or {} for p in ("yearly", "quarterly")}
                          for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow")}
    return keep


def eod_table(rows):
    df = pd.DataFrame(rows, columns=["symbol", "date", "open", "high", "low", "close",
                                     "adjusted_close", "volume"])
    df["date"] = pd.to_datetime(df["date"]).dt.date
    for c in ("open", "high", "low", "close", "adjusted_close"):   # float64 always: integer-priced
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")  # markets (KRW, IDR) gave int64
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype("int64")
    return pa.Table.from_pandas(df.sort_values(["symbol", "date"]), preserve_index=False)


def to_parquet(table):
    buf = io.BytesIO()
    pq.write_table(table, buf, compression="zstd", compression_level=15)
    return buf.getvalue()


# ---------------- main loop ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reserve", type=int, default=3000, help="credits to leave unused")
    ap.add_argument("--max-credits", type=int, help="spend at most this many credits this run")
    ap.add_argument("--priority", type=int, default=3, help="highest priority level to queue")
    ap.add_argument("--kinds", default="eod,fund")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--local")
    ap.add_argument("--only", help="file with one EODHD symbol per line: queue just these")
    args = ap.parse_args()
    run = dt.datetime.utcnow().strftime("%Y%m%dT%H%M")
    today = dt.date.today().isoformat()
    local = Path(args.local) if args.local else None
    if local:
        (local / "eod").mkdir(parents=True, exist_ok=True)
        (local / "fund").mkdir(parents=True, exist_ok=True)

    try:
        state = json.loads(db.download(STATE))
    except RuntimeError:
        state = {}
    budget = credits_left() - args.reserve
    if args.max_credits is not None:
        budget = min(budget, args.max_credits)
    queue = [(0, s.strip()) for s in open(args.only) if s.strip()] if args.only \
        else build_queue(args.priority)
    kinds = args.kinds.split(",")
    todo = [(p, k, s) for p, s in queue for k in kinds if not state.get(s, {}).get(k)]
    todo.sort(key=lambda t: (t[0], kinds.index(t[1])))
    print(f"run {run}: queue {len(queue)} symbols, {len(todo)} jobs open, budget {budget} credits",
          flush=True)
    if budget <= 0 or not todo:
        return

    spent, part = 0, 0
    with db.change_note(f"EODHD backfill run {run} (scripts/eodhd_backfill.py)"):
        i = 0
        while i < len(todo) and spent < budget:
            kind = todo[i][1]
            batch = []
            while i < len(todo) and todo[i][1] == kind and len(batch) < FLUSH[kind] \
                    and spent + COST[kind] * (len(batch) + 1) <= budget:
                batch.append(todo[i][2])
                i += 1
            if not batch:
                break
            fn = fetch_eod if kind == "eod" else fetch_fund
            with cf.ThreadPoolExecutor(args.workers) as pool:
                results = dict(zip(batch, pool.map(fn, batch)))
            spent += COST[kind] * len(batch)
            by_ex = {}
            for s in batch:
                by_ex.setdefault(s.rsplit(".", 1)[1], []).append(s)
            for ex, syms in by_ex.items():
                part += 1
                if kind == "eod":
                    rows = [r for s in syms for r in (results[s] or [])]
                    if rows:
                        data = to_parquet(eod_table(rows))
                        db.upload(f"eodhd/eod/exchange={ex}/part-{run}-{part:04d}.parquet", data)
                        if local:
                            (local / "eod" / f"{ex}-{run}-{part:04d}.parquet").write_bytes(data)
                else:
                    recs = [{"symbol": s, "fetched_at": today,
                             "json": json.dumps(results[s], separators=(",", ":"))}
                            for s in syms if results[s]]
                    if recs:
                        db.upload(f"eodhd/fundamentals/exchange={ex}/part-{run}-{part:04d}.parquet",
                                  to_parquet(pa.Table.from_pylist(recs)))
                        if local:
                            for r in recs:
                                (local / "fund" / f"{r['symbol']}.json.gz").write_bytes(
                                    gzip.compress(r["json"].encode()))
                for s in syms:   # empty answers are marked too, so they are not retried daily
                    state.setdefault(s, {})[kind] = today if results[s] else f"empty:{today}"
            db.upload(STATE, json.dumps(state).encode(), "application/json")
            print(f"{kind}: {i}/{len(todo)} jobs, {spent} credits", flush=True)

    open_jobs = sum(1 for p, s in queue for k in kinds if not state.get(s, {}).get(k))
    print(json.dumps({"run": run, "spent": spent, "open_jobs": open_jobs,
                      "open_credits": sum(COST[k] for p, s in queue for k in kinds
                                          if not state.get(s, {}).get(k))}), flush=True)


if __name__ == "__main__":
    main()

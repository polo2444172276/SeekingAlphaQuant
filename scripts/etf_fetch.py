"""Resumable EODHD fetch of every ETF worldwide (listed and delisted): listings, full daily price
history, FX rates, and (on request) ETF fundamentals. Stored as Parquet in Supabase Storage.

Steps (each can be run alone with --steps):
  listings  exchange-symbol-list/{EX} and ?delisted=1 for every EODHD exchange (1 credit per call), keep
            Type == "ETF". German regional venues (F, STU, MU, DU, HM, HA, BE) are skipped: they repeat
            XETRA / foreign listings. HK is served but missing from exchanges-list, so it is added.
            -> eodhd/etf/listings.parquet (code, exchange, symbol, venue, name, country, currency, isin,
               delisted)
  eod       full daily history per symbol (1 credit), same schema as eodhd/eod parts
            -> eodhd/etf/eod/exchange=EX/part-<run>-<n>.parquet
  fx        USDXXX.FOREX daily history for every listing currency (1 credit each; use 1/USDXXX, not
            XXXUSD, which EODHD rounds to 4 decimals) -> eodhd/etf/forex.parquet
  fund      fundamentals (10 credits) for the symbols in --fund-list: General + ETF_Data (the full
            Holdings list is dropped, Top_10_Holdings kept)
            -> eodhd/etf/fundamentals/exchange=EX/part-<run>-<n>.parquet (symbol, fetched_at, json)
State: eodhd/etf/state.json {symbol: {"eod": date, "fund": date}}; a symbol is marked done only after its
part file is uploaded, so an interrupted run continues where it stopped.

Usage: python scripts/etf_fetch.py [--steps listings,eod,fx] [--max-credits N] [--reserve 3000]
       [--local DIR] [--fund-list FILE]
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import gzip
import io
import json
import sys
import urllib.parse
from pathlib import Path

import pandas as pd
import pyarrow as pa

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eodhd_backfill as bf  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

SKIP = {"F", "STU", "MU", "DU", "HM", "HA", "BE", "MONEY", "EUFUND", "GBOND", "FOREX", "CC"}
EXTRA = ["HK"]
STATE = "eodhd/etf/state.json"
LISTINGS = "eodhd/etf/listings.parquet"
FOREX = "eodhd/etf/forex.parquet"
FLUSH = {"eod": 400, "fund": 100}
COST = {"eod": 1, "fund": 10}


def step_listings(local):
    exchanges = [x["Code"] for x in bf.api("exchanges-list") or [] if x["Code"] not in SKIP] + EXTRA
    rows = []
    for ex in exchanges:
        for delisted in (0, 1):
            for x in bf.api(f"exchange-symbol-list/{ex}", **({"delisted": 1} if delisted else {})) or []:
                if x.get("Type") == "ETF":
                    rows.append({"code": x["Code"], "exchange": ex, "symbol": f"{x['Code']}.{ex}",
                                 "venue": x.get("Exchange"), "name": x.get("Name"),
                                 "country": x.get("Country"), "currency": x.get("Currency"),
                                 "isin": x.get("Isin") or None, "delisted": bool(delisted)})
        print(f"  {ex}: {sum(r['exchange'] == ex for r in rows)} ETFs", flush=True)
    df = pd.DataFrame(rows)
    # a code listed as both active and delisted: keep the active row (EODHD serves one history per symbol)
    df = df.sort_values(["symbol", "delisted"]).drop_duplicates("symbol", keep="first")
    data = bf.to_parquet(pa.Table.from_pandas(df, preserve_index=False))
    db.upload(LISTINGS, data)
    if local:
        (local / "listings.parquet").write_bytes(data)
    print(f"listings: {len(df)} ETFs ({(~df.delisted).sum()} active, {df.delisted.sum()} delisted) on "
          f"{df.exchange.nunique()} exchanges", flush=True)
    return df


def load_listings(local):
    if local and (local / "listings.parquet").exists():
        return pd.read_parquet(local / "listings.parquet")
    return pd.read_parquet(io.BytesIO(db.download(LISTINGS)))


def fetch_fund(sym):
    d = bf.api(f"fundamentals/{urllib.parse.quote(sym)}")
    if not isinstance(d, dict) or "General" not in d:
        return None
    etf = dict(d.get("ETF_Data") or {})
    etf.pop("Holdings", None)
    return {"General": d.get("General"), "Technicals": d.get("Technicals"), "ETF_Data": etf}


def run_jobs(kind, syms, state, budget, run, local, workers):
    spent, part, i = 0, 0, 0
    fn = bf.fetch_eod if kind == "eod" else fetch_fund
    while i < len(syms) and spent + COST[kind] <= budget:
        batch = []
        while i < len(syms) and len(batch) < FLUSH[kind] and spent + COST[kind] * (len(batch) + 1) <= budget:
            batch.append(syms[i])
            i += 1
        with cf.ThreadPoolExecutor(workers) as pool:
            results = dict(zip(batch, pool.map(fn, batch)))
        spent += COST[kind] * len(batch)
        by_ex = {}
        for s in batch:
            by_ex.setdefault(s.rsplit(".", 1)[1], []).append(s)
        today = dt.date.today().isoformat()
        for ex, ss in by_ex.items():
            part += 1
            if kind == "eod":
                rows = [r for s in ss for r in (results[s] or [])]
                if rows:
                    data = bf.to_parquet(bf.eod_table(rows))
                    db.upload(f"eodhd/etf/eod/exchange={ex}/part-{run}-{part:04d}.parquet", data)
                    if local:
                        (local / "eod" / f"{ex}-{run}-{part:04d}.parquet").write_bytes(data)
            else:
                recs = [{"symbol": s, "fetched_at": today, "json": json.dumps(results[s], separators=(",", ":"))}
                        for s in ss if results[s]]
                if recs:
                    db.upload(f"eodhd/etf/fundamentals/exchange={ex}/part-{run}-{part:04d}.parquet",
                              bf.to_parquet(pa.Table.from_pylist(recs)))
                    if local:
                        for r in recs:
                            (local / "fund" / f"{r['symbol']}.json.gz").write_bytes(gzip.compress(r["json"].encode()))
            for s in ss:
                state.setdefault(s, {})[kind] = today if results[s] else f"empty:{today}"
        db.upload(STATE, json.dumps(state).encode(), "application/json")
        print(f"{kind}: {i}/{len(syms)} symbols, {spent} credits", flush=True)
    return spent


def step_fx(listings, local):
    cur = sorted({c for c in listings.currency.dropna().unique()} - {"USD"})
    base = {"GBX": "GBP", "ZAC": "ZAR", "ILA": "ILS"}   # minor units: rate / 100 handled by the ranker
    pairs = sorted({base.get(c, c) for c in cur if c not in ("Unknown",)})
    out = []
    for c in pairs:
        rows = bf.api(f"eod/USD{c}.FOREX", period="d") or []
        out += [{"currency": c, "date": r["date"], "usd_per_unit_inv": r.get("close")} for r in rows]
        print(f"  USD{c}: {len(rows)} days", flush=True)
    df = pd.DataFrame(out).rename(columns={"usd_per_unit_inv": "ccy_per_usd"})
    df["date"] = pd.to_datetime(df["date"]).dt.date
    data = bf.to_parquet(pa.Table.from_pandas(df, preserve_index=False))
    db.upload(FOREX, data)
    if local:
        (local / "forex.parquet").write_bytes(data)
    return len(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", default="listings,eod,fx")
    ap.add_argument("--reserve", type=int, default=3000)
    ap.add_argument("--max-credits", type=int)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--local")
    ap.add_argument("--fund-list")
    a = ap.parse_args()
    run = dt.datetime.utcnow().strftime("%Y%m%dT%H%M")
    local = Path(a.local) if a.local else None
    if local:
        for d in ("eod", "fund"):
            (local / d).mkdir(parents=True, exist_ok=True)
    steps = a.steps.split(",")
    budget = bf.credits_left() - a.reserve
    if a.max_credits is not None:
        budget = min(budget, a.max_credits)
    try:
        state = json.loads(db.download(STATE))
    except RuntimeError:
        state = {}
    spent = 0
    with db.change_note(f"ETF fetch run {run} (scripts/etf_fetch.py)"):
        if "listings" in steps:
            lst = step_listings(local)
            spent += 2 * lst.exchange.nunique()
        else:
            lst = load_listings(local)
        if "fx" in steps:
            spent += step_fx(lst, local)
        if "eod" in steps:
            # active first, then delisted; big exchanges first so they complete early
            order = lst.assign(n=lst.groupby("exchange").symbol.transform("size")) \
                .sort_values(["delisted", "n", "symbol"], ascending=[True, False, True])
            todo = [s for s in order.symbol if not state.get(s, {}).get("eod")]
            print(f"eod: {len(todo)} open of {len(order)}, budget {budget - spent}", flush=True)
            spent += run_jobs("eod", todo, state, budget - spent, run, local, a.workers)
        if "fund" in steps and a.fund_list:
            syms = [s.strip() for s in open(a.fund_list) if s.strip()]
            todo = [s for s in syms if not state.get(s, {}).get("fund")]
            print(f"fund: {len(todo)} open of {len(syms)}", flush=True)
            spent += run_jobs("fund", todo, state, budget - spent, run, local, a.workers)
    open_eod = sum(1 for s in lst.symbol if not state.get(s, {}).get("eod"))
    print(json.dumps({"run": run, "spent_est": spent, "open_eod": open_eod}), flush=True)


if __name__ == "__main__":
    main()

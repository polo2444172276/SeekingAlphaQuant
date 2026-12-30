"""Daily incremental EODHD update after the one-off backfill (scripts/eodhd_backfill.py): new price days,
full-history refetches after splits / dividends, new listings, and fresh fundamentals, within the daily
API-credit budget. Writes new Parquet parts to Supabase Storage (bucket market-data); never deletes or
overwrites a part.

Universe: every symbol in the backfill state (eodhd/backfill/state.json; US = NYSE / NASDAQ / NYSE MKT /
AMEX / NYSE ARCA / BATS common stocks, other exchanges = all common stocks, listed and delisted) plus new
listings this job has added (eodhd/daily/state.json "symbols").

Steps (in this order; the run stops a step when the budget is used up and continues the next day)
  1  listings: exchange-symbol-list/{EX} (1 credit per exchange): active common stocks. Codes not in the
     universe are queued as new listings (US: only the six exchanges above).
  2  prices, per exchange, from the day after the exchange's last update ("last"; first run: the day
     before the backfill fetched the exchange). Two modes, whichever costs fewer credits:
     bulk    trading days since "last" from a few reference symbols (eod?from=, 1 credit each), then per
             day eod-bulk-last-day/{EX}?date=D for prices, type=splits and type=dividends (100 credits
             each, 300 a day). Rows are kept for universe symbols only.
     symbol  per active universe symbol eod?from=last+1, div?from= and splits?from= (3 credits a symbol),
             used for small exchanges (3 x active symbols < 300 x days) and for a gap of more than
             --max-catchup trading days.
     The new days go into one part per exchange and run: eodhd/eod/exchange=EX/part-<run>-b0001.parquet
     (same schema as the backfill: symbol, date, open, high, low, close, adjusted_close, volume).
  3  corporate actions: every universe symbol with a split or dividend on one of the new days gets its
     full eod history refetched (1 credit): eodhd/eod/exchange=EX/part-<run>-f<n>.parquet. Readers take,
     per symbol, the newest full-history part for the dates it covers and newer "-b" rows only after it
     (seekingalpha_quant/data/eodhd_parts.py; part names sort in run order).
  4  new listings: full eod (1) + fundamentals (10), at most --max-new a run; the rest wait in the state.
  5  fundamentals after earnings: calendar/earnings (1 credit) for report dates in the last
     --earn-window days; a symbol of the universe is refetched (10 credits) once report_date +
     --earn-lag days has passed and its fundamentals are older than that (EODHD fills statements a few
     days after the report). Parts eodhd/fundamentals/exchange=EX/part-<run>-e<n>.parquet.
  6  rotation: the rest of the active universe, oldest fundamentals first, at most --rotation-max symbols
     (default 2000 = 20k credits) and only from the budget left above --reserve: part-<run>-r<n>.parquet.
     fetched_at is the fetch date; readers keep the newest fetched_at per symbol (then the later part).

State: eodhd/daily/state.json = {"exchanges": {EX: {"last": date, "mode": .., "refs": [..]}},
"symbols": {new listing: {"added", "eod", "fund"}}, "fund": {symbol: date}, "eod_full": {symbol: date},
"refetch_queue": [symbols with a split / dividend still to refetch], "runs": [last 60 run reports]}. Uploaded after every step.

Budget: credits left = dailyRateLimit - apiRequests (EODHD /user). The counter resets shortly after 00:13
UTC, but only rolls over on the first billed request of the day, so when it still shows yesterday the
script first spends 1 credit (eod AAPL.US) and reads it again; when it still shows yesterday, or fewer than --reserve + 500
credits are left, the job exits with code 5 so the scheduler can retry later. Other exit codes: 0 ok,
1 error.

Report: one JSON line at the end (credits spent, dates added per exchange, corporate-action refetches,
fundamentals refreshed by earnings / rotation, new listings, bytes uploaded, Storage growth).

Storage growth (first real run 2026-12-15: 34.2 MB for 31 exchange-days and 387 refetches): bulk days
~60 KB per exchange and day, a refetched full eod history ~84 KB, a fundamentals record ~13 KB; with the
defaults about 45 MB a day (~16 GB a year), most of it the rotation (2000 x 13 KB). Superseded parts stay in Storage (nothing is deleted);
compacting them (rewrite + delete old parts) needs the user's consent and is not implemented.

Usage: python scripts/eodhd_daily_update.py [--dry-run] [--reserve 3000] [--max-credits N]
       [--exchanges US,LSE] [--rotation-max 2000] [--max-new 500] [--earn-lag 3] [--earn-window 30]
       [--max-catchup 10] [--skip prices,new,earnings,rotation]
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import random
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd
import pyarrow as pa

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eodhd_backfill as bf  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

STATE = "eodhd/daily/state.json"
BULK_COST = 100
EXIT_RETRY = 5
MAJOR = ["US"] + bf.MAJOR_EXCHANGES
FIXED_REFS = {"US": ["AAPL.US", "MSFT.US", "JPM.US"], "LSE": ["SHEL.LSE", "HSBA.LSE", "AZN.LSE"]}
EOD_COLS = ["symbol", "date", "open", "high", "low", "close", "adjusted_close", "volume"]


class Budget:
    def __init__(self, n):
        self.left, self.spent = n, 0

    def can(self, c):
        return self.left - c >= 0

    def take(self, c):
        self.left -= c
        self.spent += c


class Run:
    def __init__(self, a):
        self.a = a
        self.run = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M")
        self.today = dt.datetime.now(dt.timezone.utc).date()
        self.n = 0
        self.bytes = 0
        self.report = {"run": self.run, "dates_added": {}, "modes": {}, "corp_action_refetch": {},
                       "fund_earnings": 0, "fund_rotation": 0, "new_listings": 0, "new_listings_queued": 0,
                       "bytes_uploaded": 0, "bytes_by_kind": {"eod_bulk": 0, "eod_full": 0, "fund": 0}}

    def part(self, kind, ex, tag, data, bkind):
        self.n += 1
        path = f"eodhd/{kind}/exchange={ex}/part-{self.run}-{tag}{self.n:04d}.parquet"
        if not self.a.dry_run:
            db.upload(path, data)
        self.bytes += len(data)
        self.report["bytes_uploaded"] = self.bytes
        self.report["bytes_by_kind"][bkind] += len(data)
        return path


def load_json(path, default):
    try:
        return json.loads(db.download(path))
    except RuntimeError:
        return default


def user_info():
    u = bf.api("user") or {}
    return u


def days_between(a, b):
    """Weekdays in (a, b]."""
    n, d = 0, a + dt.timedelta(days=1)
    while d <= b:
        n += d.weekday() < 5
        d += dt.timedelta(days=1)
    return n


def parse_d(s):
    return dt.date.fromisoformat(str(s)[-10:])


# ---------------------------------------------------------------- fetch helpers
def pmap(fn, items, workers):
    with cf.ThreadPoolExecutor(workers) as pool:
        return dict(zip(items, pool.map(fn, items)))


def eod_since(sym, since):
    rows = bf.api(f"eod/{urllib.parse.quote(sym)}", period="d", **({"from": since.isoformat()} if since else {}))
    return [{"symbol": sym, **{k: r.get(k) for k in EOD_COLS[1:]}} for r in rows or [] if isinstance(r, dict)]


def actions_since(sym, since, until):
    """Ex-dates of splits / dividends in (since-1, until]."""
    out = []
    for ep in ("div", "splits"):
        for r in bf.api(f"{ep}/{urllib.parse.quote(sym)}", **{"from": since.isoformat()}) or []:
            d = r.get("date") if isinstance(r, dict) else None
            if d and since <= parse_d(d) <= until:
                out.append((ep, d))
    return out


# ---------------------------------------------------------------- main steps
def universe(bstate, dstate):
    u = {}
    for s, v in bstate.items():
        u.setdefault(s.rsplit(".", 1)[1], set()).add(s)
    for s in dstate["symbols"]:
        u.setdefault(s.rsplit(".", 1)[1], set()).add(s)
    return u


def step_listings(R, exchanges, U, dstate, budget):
    """Active common stocks per exchange (1 credit each); queues new listings."""
    active = {}
    for ex in exchanges:
        if R.a.dry_run or not budget.can(1):
            continue
        budget.take(1)
        rows = bf.api(f"exchange-symbol-list/{ex}") or []
        if not rows:
            print(f"  {ex}: no listing from EODHD, exchange skipped today", flush=True)
            continue
        act = set()
        for x in rows:
            if x.get("Type") != "Common Stock":
                continue
            if ex == "US" and x.get("Exchange") not in bf.US_EXCHANGES:
                continue
            act.add(f"{x['Code']}.{ex}")
        active[ex] = act
        new = act - U.get(ex, set())
        if len(new) > max(50, 0.2 * len(U.get(ex, ()))):      # a vendor glitch, not real listings
            print(f"  {ex}: {len(new)} unknown codes in the listing: too many, not queued", flush=True)
            continue
        for s in sorted(new):
            dstate["symbols"][s] = {"added": R.today.isoformat(), "eod": None, "fund": None}
            U.setdefault(ex, set()).add(s)
            R.report["new_listings_queued"] += 1
    return active


def init_last(ex, bstate):
    """First run: the day before the backfill fetched most of the exchange's prices."""
    ds_ = sorted(parse_d(v["eod"]) for s, v in bstate.items() if s.endswith("." + ex) and v.get("eod"))
    return (ds_[len(ds_) // 10] if ds_ else dt.date.today()) - dt.timedelta(days=1)


def plan_exchange(R, ex, est, n_active):
    last = parse_d(est["last"])
    wd = days_between(last, R.today)
    bulk = 3 * BULK_COST * max(wd, 1)
    sym = 3 * n_active
    mode = "symbol" if (sym < bulk or wd > R.a.max_catchup) else "bulk"
    return last, wd, mode, (sym if mode == "symbol" else bulk + 5)


def write_eod(R, ex, rows, tag):
    if not rows:
        return
    df = pd.DataFrame(rows, columns=EOD_COLS)
    df = df.dropna(subset=["date"])
    if df.empty:
        return
    R.part("eod", ex, tag, bf.to_parquet(bf.eod_table(df.to_dict("records"))), "eod_bulk" if tag == "b" else "eod_full")


def refetch_full(R, ex, syms, dstate, budget):
    """Full eod history for symbols (1 credit each), in parts of 400 symbols."""
    syms = sorted(syms)
    done = []
    for i in range(0, len(syms), 400):
        chunk = [s for s in syms[i:i + 400]]
        chunk = chunk[:max(0, min(len(chunk), budget.left))]
        if not chunk:
            break
        budget.take(len(chunk))
        res = pmap(bf.fetch_eod, chunk, R.a.workers)
        rows = [r for s in chunk for r in (res[s] or [])]
        write_eod(R, ex, rows, "f")
        for s in chunk:
            if res[s]:
                dstate["eod_full"][s] = R.today.isoformat()
        done += chunk
    return done


def step_prices(R, ex, U, active, dstate, bstate, budget):
    est = dstate["exchanges"].setdefault(ex, {"last": init_last(ex, bstate).isoformat()})
    act = sorted((active.get(ex) or set()) & U.get(ex, set())) if ex in active else None
    n_active = len(act) if act is not None else len(U.get(ex, ()))
    last, wd, mode, cost = plan_exchange(R, ex, est, n_active)
    R.report["modes"][ex] = mode
    if wd == 0:
        q = [s for s in dstate["refetch_queue"] if s.endswith("." + ex)]
        if q and not R.a.dry_run:
            done = refetch_full(R, ex, q, dstate, budget)
            dstate["refetch_queue"] = sorted(set(dstate["refetch_queue"]) - set(done))
            return f"up to date; {len(done)} queued refetches done"
        return "up to date"
    if R.a.dry_run:
        return f"{mode}: {wd} weekdays since {last}, ~{cost} credits (+ refetches)"
    if act is None:
        return "skipped: no listing"
    if not budget.can(cost):
        return f"skipped: needs ~{cost} credits, {budget.left} left"
    univ = U.get(ex, set())
    new_rows, affected = [], set()
    since = last + dt.timedelta(days=1)
    dates = []
    if mode == "bulk":
        refs = [s for s in (est.get("refs") or FIXED_REFS.get(ex) or []) if s in univ] or \
            random.Random(ex).sample(act, min(5, len(act)))
        budget.take(len(refs))
        rres = pmap(lambda s: eod_since(s, since), refs, R.a.workers)
        # a date counts only if most reference symbols have it (one stale or odd reference once
        # added 2026-12-25, a US holiday)
        cnt = {}
        for s_ in refs:
            for d_ in {r["date"][:10] for r in rres[s_] if r.get("date")}:
                cnt[d_] = cnt.get(d_, 0) + 1
        dates = sorted(d_ for d_, n_ in cnt.items() if n_ * 2 > len(refs))
        dates = [d for d in dates if parse_d(d) > last]
        if len(dates) > R.a.max_catchup:          # long gap: one call per symbol covers it
            mode = "symbol"
            if not budget.can(3 * len(act)):
                return f"skipped: {len(dates)} days missed, symbol mode needs {3 * len(act)} credits"
    if mode == "symbol":
        budget.take(len(act))
        res = pmap(lambda s: eod_since(s, since), act, R.a.workers)
        new_rows = [r for s in act for r in res[s]]
        budget.take(2 * len(act))
        acts = pmap(lambda s: actions_since(s, since, R.today), act, R.a.workers)
        affected = {s for s, x in acts.items() if x}
        dates = sorted({str(r["date"])[:10] for r in new_rows if r.get("date")})
    else:
        done_dates = []
        for d in dates:
            if not budget.can(3 * BULK_COST):
                break
            budget.take(3 * BULK_COST)
            px = bf.api(f"eod-bulk-last-day/{ex}", date=d) or []
            for r in px:
                s = f"{r.get('code')}.{ex}"
                if s in univ:
                    new_rows.append({"symbol": s, **{k: r.get(k) for k in EOD_COLS[1:]}})
            for typ in ("splits", "dividends"):
                for r in bf.api(f"eod-bulk-last-day/{ex}", date=d, type=typ) or []:
                    s = f"{r.get('code')}.{ex}"
                    if s in univ:
                        affected.add(s)
            done_dates.append(d)
        dates = done_dates
        if new_rows:      # reference symbols for the next run: the five largest by turnover
            tv = {}
            for r in new_rows:
                try:
                    tv[r["symbol"]] = max(tv.get(r["symbol"], 0), float(r["close"] or 0) * float(r["volume"] or 0))
                except (TypeError, ValueError):
                    pass
            est["refs"] = [s for s, _ in sorted(tv.items(), key=lambda x: -x[1])[:5]]
    write_eod(R, ex, new_rows, "b")
    queue = dstate["refetch_queue"]
    affected |= {s for s in queue if s.rsplit(".", 1)[1] == ex}
    done = refetch_full(R, ex, affected, dstate, budget)
    # refetches the budget did not cover wait for the next run (their new days are already marked done)
    dstate["refetch_queue"] = sorted((set(queue) | affected) - set(done))
    R.report["corp_action_refetch"][ex] = len(done)
    if dates:
        est["last"] = max(dates)[:10]
        R.report["dates_added"][ex] = len(dates)
        R.report.setdefault("last_date", {})[ex] = est["last"]
    est["mode"], est["run"] = mode, R.run
    return f"{mode}: {len(dates)} days, {len(new_rows)} rows, {len(done)} refetched after splits / dividends"


def fund_job(R, syms, tag, dstate, budget):
    """Fundamentals (10 credits each) in parts of 150 symbols per exchange."""
    syms = list(syms)[:budget.left // 10]
    got = []
    for i in range(0, len(syms), 150):
        chunk = syms[i:i + 150]
        budget.take(10 * len(chunk))
        res = pmap(bf.fetch_fund, chunk, R.a.workers)
        by_ex = {}
        for s in chunk:
            by_ex.setdefault(s.rsplit(".", 1)[1], []).append(s)
        for ex, ss in by_ex.items():
            recs = [{"symbol": s, "fetched_at": R.today.isoformat(),
                     "json": json.dumps(res[s], separators=(",", ":"))} for s in ss if res[s]]
            if recs:
                R.part("fundamentals", ex, tag, bf.to_parquet(pa.Table.from_pylist(recs)), "fund")
        for s in chunk:
            dstate["fund"][s] = R.today.isoformat() if res[s] else f"empty:{R.today.isoformat()}"
            if res[s]:
                got.append(s)
        db.upload(STATE, json.dumps(dstate).encode(), "application/json")
    return got


def last_fund(s, bstate, dstate):
    vals = [x for x in ((bstate.get(s) or {}).get("fund"), dstate["fund"].get(s),
                        (dstate["symbols"].get(s) or {}).get("fund")) if x]
    return max((parse_d(x) for x in vals), default=dt.date(1900, 1, 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print the plan and credit estimate, fetch nothing")
    ap.add_argument("--reserve", type=int, default=3000)
    ap.add_argument("--max-credits", type=int)
    ap.add_argument("--exchanges", help="comma list (default: every exchange in the backfill state)")
    ap.add_argument("--rotation-max", type=int, default=2000)
    ap.add_argument("--max-new", type=int, default=500)
    ap.add_argument("--earn-lag", type=int, default=3)
    ap.add_argument("--earn-window", type=int, default=30)
    ap.add_argument("--max-catchup", type=int, default=10)
    ap.add_argument("--skip", default="", help="comma list of steps to skip: prices,new,earnings,rotation")
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    skip = set(filter(None, a.skip.split(",")))
    R = Run(a)
    t0 = time.time()

    u = user_info()
    fresh = str(u.get("apiRequestsDate", ""))[:10] == R.today.isoformat()
    if not fresh and not a.dry_run:
        # EODHD's /user counter (itself free) only rolls over to the new day on the first billed
        # request, so a stale date would never change by waiting: spend 1 credit, then read it again.
        bf.api("eod/AAPL.US", period="d", **{"from": (R.today - dt.timedelta(days=7)).isoformat()})
        u = user_info()
        fresh = str(u.get("apiRequestsDate", ""))[:10] == R.today.isoformat()
    left = int(u.get("dailyRateLimit", 0)) - int(u.get("apiRequests", 0))
    print(f"run {R.run}: {left} credits left (counter date {u.get('apiRequestsDate')}), reserve {a.reserve}",
          flush=True)
    if not a.dry_run and (left < a.reserve + 500 or not fresh or left < 0):
        print("credits not available yet (counter not reset or below the reserve): retry later", flush=True)
        return EXIT_RETRY
    budget = Budget(max(0, left - a.reserve))
    if a.max_credits is not None:
        budget.left = min(budget.left, a.max_credits)
    start_left = budget.left

    bstate = json.loads(db.download(bf.STATE))
    dstate = load_json(STATE, {})
    for k in ("exchanges", "symbols", "fund", "eod_full"):
        dstate.setdefault(k, {})
    dstate.setdefault("refetch_queue", [])
    dstate.setdefault("runs", [])
    U = universe(bstate, dstate)
    exchanges = [e.strip().upper() for e in a.exchanges.split(",")] if a.exchanges else \
        sorted(U, key=lambda e: (MAJOR.index(e) if e in MAJOR else len(MAJOR), -len(U[e])))
    if a.dry_run:
        budget.left = max(0, left - a.reserve) if fresh else 100000 - a.reserve

    # 1 listings
    active = step_listings(R, exchanges, U, dstate, budget)
    print(f"listings: {len(active)} exchanges, {R.report['new_listings_queued']} new listings queued, "
          f"{budget.spent} credits", flush=True)
    est_total = len(exchanges)

    # 2 + 3 prices and corporate actions
    with db.change_note(f"EODHD daily update run {R.run} (scripts/eodhd_daily_update.py)"):
        if "prices" not in skip:
            for ex in exchanges:
                msg = step_prices(R, ex, U, active, dstate, bstate, budget)
                if a.dry_run:
                    est = dstate["exchanges"][ex]
                    last, wd, mode, cost = plan_exchange(R, ex, est, len(U.get(ex, ())))
                    est_total += cost if wd else 0
                print(f"  {ex}: {msg} | {budget.spent} credits", flush=True)
                if not a.dry_run:
                    db.upload(STATE, json.dumps(dstate).encode(), "application/json")

        # 4 new listings
        if "new" not in skip:
            todo = [s for s, v in dstate["symbols"].items() if not v.get("eod") or not v.get("fund")][:a.max_new]
            est_total += 11 * len(todo)
            if todo and not a.dry_run:
                todo = todo[:budget.left // 11]
                by_ex = {}
                for s in todo:
                    by_ex.setdefault(s.rsplit(".", 1)[1], []).append(s)
                for ex, ss in by_ex.items():
                    refetch_full(R, ex, ss, dstate, budget)
                fund_job(R, todo, "n", dstate, budget)
                for s in todo:
                    v = dstate["symbols"][s]
                    v["eod"] = dstate["eod_full"].get(s) or f"empty:{R.today}"
                    v["fund"] = dstate["fund"].get(s)
                R.report["new_listings"] = len(todo)
            print(f"new listings: {len(todo)} {'planned' if a.dry_run else 'fetched'} | {budget.spent} credits",
                  flush=True)

        # 5 fundamentals after earnings
        refreshed = set()
        if "earnings" not in skip:
            if a.dry_run:
                print("earnings: calendar not fetched in a dry run (1 credit; typically 200-2000 symbols a day "
                      "in earnings season = 2k-20k credits)", flush=True)
            elif budget.can(1):
                budget.take(1)
                cal = bf.api("calendar/earnings", **{"from": (R.today - dt.timedelta(days=a.earn_window)).isoformat(),
                                                     "to": R.today.isoformat()}) or {}
                univ = set().union(*U.values())
                want = {}
                for e in cal.get("earnings") or []:
                    s, rd = e.get("code"), e.get("report_date")
                    if s not in univ or not rd:
                        continue
                    due = parse_d(rd) + dt.timedelta(days=a.earn_lag)
                    if due <= R.today and last_fund(s, bstate, dstate) < due:
                        want[s] = min(want.get(s, due), due)
                todo = sorted(want, key=lambda s: want[s])
                refreshed = set(fund_job(R, todo, "e", dstate, budget))
                R.report["fund_earnings"] = len(refreshed)
                R.report["fund_earnings_due"] = len(want)
                print(f"earnings: {len(want)} symbols due, {R.report['fund_earnings']} refreshed | "
                      f"{budget.spent} credits", flush=True)

        # 6 rotation
        if "rotation" not in skip:
            pool = [s for ex in exchanges for s in (active.get(ex) or set()) & U.get(ex, set())
                    if s not in refreshed and not str(dstate["fund"].get(s, "")).startswith("empty")
                    and dstate["fund"].get(s) != R.today.isoformat()]
            pool.sort(key=lambda s: (last_fund(s, bstate, dstate), s))
            n = a.rotation_max if a.dry_run else min(a.rotation_max, len(pool))
            if a.dry_run:
                est_total += 10 * n
                print(f"rotation: up to {n} symbols ({10 * n} credits) if the budget allows", flush=True)
            else:
                n = min(n, budget.left // 10)
                R.report["fund_rotation"] = len(fund_job(R, pool[:n], "r", dstate, budget))
                print(f"rotation: {R.report['fund_rotation']} refreshed (oldest fetch "
                      f"{last_fund(pool[0], bstate, dstate) if pool else '-'}) | {budget.spent} credits", flush=True)

        R.report["credits_spent_est"] = budget.spent
        if a.dry_run:
            R.report["credits_plan_est"] = est_total
        else:
            u2 = user_info()
            R.report["credits_spent"] = (int(u2.get("apiRequests", 0)) - int(u.get("apiRequests", 0))) if u2 else None
            R.report["credits_left"] = int(u2.get("dailyRateLimit", 0)) - int(u2.get("apiRequests", 0)) if u2 else None
            R.report["runtime_s"] = round(time.time() - t0)
            dstate["runs"] = (dstate["runs"] + [R.report])[-60:]
            db.upload(STATE, json.dumps(dstate).encode(), "application/json")
    R.report["budget_start"] = start_left
    print(json.dumps(R.report), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""One-off repair (2026-12-19): resync prices_daily from a fresh full Yahoo fetch.

Why: alpha_picks_prices.load used to insert only missing dates. That (1) stored
an intraday price for 2026-12-17 (written 14:29 New York), and (2) left older
rows on an out-of-date dividend/split adjustment basis, so adj_close jumped at
the seam. MTUM's older rows also over-adjusted every dividend (~4x).
Checked three ways against Yahoo and EODHD first: data/steve_cress/price_data_notes.md.

    python scripts/prices_resync_yahoo.py TICKERS_FILE [MORE TICKERS...]
"""
import ast
import csv
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alpha_picks_prices import db, resync  # noqa: E402

NOTE = ("resync from full Yahoo fetch: replaces intraday 2026-12-17 bars and stale adj_close basis "
        "left by insert-only top-ups (same source only; other-source rows untouched)")

if __name__ == "__main__":
    tick = []
    for a in sys.argv[1:]:
        tick += [x.strip() for x in open(a)] if os.path.isfile(a) else [a]
    tick = sorted({t for t in tick if t})
    ids = db.security_ids("US")
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "steve_cress", "prices_resync_2026-12-19.csv")
    done = {r["ticker"]: r for r in csv.DictReader(open(p))} if os.path.exists(p) else {}
    if os.environ.get("RESYNC_DONE_LOG"):  # stderr lines of an interrupted run
        for line in open(os.environ["RESYNC_DONE_LOG"]):
            r = ast.literal_eval(line)
            done.setdefault(r["ticker"], r)
    out = list(done.values())
    for t in tick:
        if t in done:
            continue
        for attempt in range(6):
            try:
                c = resync(t, ids[t], NOTE)
                break
            except Exception as e:  # noqa: BLE001  (Yahoo 429: back off and retry)
                print(f"  {t}: {e}; sleeping", file=sys.stderr)
                time.sleep(30 * (attempt + 1))
        else:
            raise SystemExit(f"giving up at {t}")
        out.append(c)
        print(c, file=sys.stderr)
        time.sleep(1)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

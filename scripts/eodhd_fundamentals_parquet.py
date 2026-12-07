"""DEPRECATED (2026-12): raw vendor statements are no longer stored in Supabase; use
scripts/build_clean_fundamentals.py --upload (us/fundamentals/clean_yearly.parquet).

Pack cached EODHD yearly fundamentals into Parquet and upload to Supabase Storage.

One file per statement: {prefix}/eodhd_yearly_{income,balance,cashflow}.parquet, long-to-wide:
one row per (symbol, period_end) with every numeric field EODHD returns as a float column,
plus filing_date and currency. Registers each file in data_files.

Usage: python scripts/eodhd_fundamentals_parquet.py CACHE_DIR PREFIX MARKET
  e.g. ... /tmp/buffett_eodhd_cache us/fundamentals US
"""
import glob
import gzip
import hashlib
import io
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

cache, prefix, market = sys.argv[1], sys.argv[2].rstrip("/"), sys.argv[3]
STMTS = {"Income_Statement": "income", "Balance_Sheet": "balance", "Cash_Flow": "cashflow"}
rows = {k: [] for k in STMTS}
for p in sorted(glob.glob(os.path.join(cache, "*.json.gz"))):
    d = json.loads(gzip.decompress(open(p, "rb").read()))
    sym = os.path.basename(p)[: -len(".json.gz")]
    for k in STMTS:
        for date, s in (d["yearly"].get(k) or {}).items():
            r = {"symbol": sym, "period_end": date, "filing_date": s.get("filing_date"),
                 "currency": s.get("currency_symbol")}
            for f, v in s.items():
                if f in ("date", "filing_date", "currency_symbol"):
                    continue
                try:
                    r[f] = float(v) if v is not None else None
                except (TypeError, ValueError):
                    pass
            rows[k].append(r)

with db.change_note(f"EODHD yearly fundamentals ({market}) as Parquet, from the Buffett screen fetch"):
    for k, name in STMTS.items():
        df = pd.DataFrame(rows[k])
        df["period_end"] = pd.to_datetime(df.period_end, errors="coerce").dt.date
        df["filing_date"] = pd.to_datetime(df.filing_date, errors="coerce").dt.date
        buf = io.BytesIO()
        df.to_parquet(buf, index=False, compression="zstd")
        data = buf.getvalue()
        path = f"{prefix}/eodhd_yearly_{name}.parquet"
        db.upload(path, data)
        db.upsert("data_files", [{"path": path, "market": market, "kind": f"fundamentals_yearly_{name}",
                                  "year": None, "rows": len(df), "min_date": str(df.period_end.min()),
                                  "max_date": str(df.period_end.max()),
                                  "sha256": hashlib.sha256(data).hexdigest()}], on_conflict="path")
        print(path, len(df), "rows", df.symbol.nunique(), "symbols", f"{len(data)/1e6:.1f} MB")

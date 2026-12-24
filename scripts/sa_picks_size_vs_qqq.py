"""Size of SA picks at the pick date, and their sector mix vs QQQ (Nasdaq-100).

1. Market cap at pick: sa_picks_valuation.csv (FMP historical market cap, day before entry);
   the 14 picks it left out (ADRs) are fetched from FMP the same way.
   Buckets (common convention): mega >= $200B, large $10-200B, mid $2-10B, small $0.3-2B, micro < $0.3B.
   Relative size: percentile of the pick's cap among S&P 500 members on that date
   (us/sp500/market_cap_daily parquet, through 2025-12).
2. Sector mix vs QQQ: today's QQQ holdings (EODHD fundamentals QQQ.US, ETF_Data.Holdings), snapshotted
   to Storage us/qqq/holdings/snapshot=<date>.parquet. EODHD has no constituent history, so this is
   today's Nasdaq-100, not point-in-time. Sectors: securities.sector (GICS) where we have the name,
   else EODHD's Morningstar sector mapped to GICS names. Count share (equal weight) and QQQ weight share.
Writes data/steve_cress/sa_picks_size.csv and sa_picks_sectors_vs_qqq.csv.
"""
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
from datetime import date

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "steve_cress")
MAP = {"Technology": "Information Technology", "Consumer Cyclical": "Consumer Discretionary",
       "Consumer Cyclicals": "Consumer Discretionary", "Consumer Defensive": "Consumer Staples",
       "Healthcare": "Health Care", "Financial Services": "Financials", "Basic Materials": "Materials"}
BUCKETS = [(200, "mega >=200B"), (10, "large 10-200B"), (2, "mid 2-10B"), (0.3, "small 0.3-2B"), (0, "micro <0.3B")]


def get(url, headers=None):
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=60) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001
            if a == 3:
                raise
            time.sleep(2 ** a)


def fmp_cap(t, before):
    start = (pd.Timestamp(before) - pd.Timedelta(days=14)).date()
    js = get(f"https://financialmodelingprep.com/stable/historical-market-capitalization?symbol={t}&from={start}"
             f"&to={before}", {"apikey": "proxy-injected"}) or []
    v = [x for x in js if x.get("marketCap") and x["date"] <= str(before)]
    return max(v, key=lambda x: x["date"])["marketCap"] / 1e9 if v else np.nan


def size():
    v = pd.read_csv(os.path.join(D, "sa_picks_valuation.csv"))
    for i in v.index[v.mcap_bn.isna()]:
        v.at[i, "mcap_bn"] = fmp_cap(v.at[i, "ticker"], (pd.Timestamp(v.at[i, "picked"]) - pd.Timedelta(days=1)).date())
    v["bucket"] = [next(n for lo, n in BUCKETS if c >= lo) if pd.notna(c) else None for c in v.mcap_bn]
    mc = pd.read_parquet(io.BytesIO(db.download("us/sp500/market_cap_daily/fmp_2018-12_2025-12.parquet")))
    mc["date"] = pd.to_datetime(mc["date"])
    days = np.sort(mc.date.unique())
    pct = []
    for _, r in v.iterrows():
        d = pd.Timestamp(r.picked) - pd.Timedelta(days=1)
        if d > days[-1] or pd.isna(r.mcap_bn):
            pct.append(np.nan)
            continue
        dd = days[days <= np.datetime64(d)][-1]
        caps = mc.loc[mc.date == dd, "market_cap"] / 1e9
        pct.append((caps < r.mcap_bn).mean())
    v["sp500_pct"] = pct
    v[["src", "list", "ticker", "picked", "sector", "mcap_bn", "bucket", "sp500_pct"]].to_csv(
        os.path.join(D, "sa_picks_size.csv"), index=False, float_format="%.4f")
    print(f"{len(v)} picks, cap known {v.mcap_bn.notna().sum()}")
    print("market cap at pick ($B):", v.mcap_bn.describe(percentiles=[.1, .25, .5, .75, .9]).round(2).to_dict())
    print((v.bucket.value_counts(normalize=True) * 100).round(1).to_string())
    print("by list, median cap ($B):", v.groupby("src").mcap_bn.median().round(1).to_dict())
    print("by year, median cap ($B):", v.groupby(v.picked.str[:4]).mcap_bn.median().round(1).to_dict())
    s = v.sp500_pct.dropna()
    print(f"vs S&P 500 members on the day (n={len(s)}): median percentile {s.median():.0%}; "
          f"below the smallest S&P 500 member {np.mean(s == 0):.0%}; below the S&P 500 median {np.mean(s < .5):.0%}")


def qqq():
    js = get("https://eodhd.com/api/fundamentals/QQQ.US?fmt=json")
    h = pd.DataFrame(js["ETF_Data"]["Holdings"].values())
    h = h.rename(columns={"Code": "symbol", "Assets_%": "weight"})[["symbol", "Name", "Sector", "Industry", "weight"]]
    snap = date.today().isoformat()
    buf = io.BytesIO()
    h.assign(snapshot_date=snap, source="eodhd").to_parquet(buf, index=False)
    path = f"us/qqq/holdings/snapshot={snap}.parquet"
    with db.change_note("QQQ holdings snapshot (EODHD) for SA picks sector comparison"):
        db.upload(path, buf.getvalue())
        db.upsert("data_files", [{"path": path, "market": "US", "kind": "etf_holdings", "year": int(snap[:4]),
                                  "rows": len(h), "min_date": snap, "max_date": snap,
                                  "sha256": hashlib.sha256(buf.getvalue()).hexdigest()}], on_conflict="path")
    secs = {r["symbol"]: r["sector"] for r in db.select("securities", {"market": "eq.US", "select": "symbol,sector"})}
    h["symbol"] = h.symbol.str.replace(".", "-", regex=False)
    h["gics"] = [secs.get(s) or MAP.get(x, x) for s, x in zip(h.symbol, h.Sector)]
    h["weight"] = h.weight / h.weight.sum()
    picks = pd.read_csv(os.path.join(D, "sa_picks_sectors.csv"), index_col=0)["All picks"]
    t = pd.DataFrame({"SA picks": picks, "QQQ by count": h.gics.value_counts(normalize=True),
                      "QQQ by weight": h.groupby("gics").weight.sum()}).fillna(0)
    t["vs QQQ count"] = t["SA picks"] - t["QQQ by count"]
    t["vs QQQ weight"] = t["SA picks"] - t["QQQ by weight"]
    t = t.sort_values("QQQ by weight", ascending=False)
    t.to_csv(os.path.join(D, "sa_picks_sectors_vs_qqq.csv"), float_format="%.4f")
    print(f"\nQQQ holdings {len(h)} (snapshot {snap}), mapped from securities: {h.symbol.isin(secs).mean():.0%}")
    print((t * 100).round(1).to_string())
    pk = pd.read_csv(os.path.join(D, "sa_picks_size.csv"))
    print(f"SA picks that are in today's Nasdaq-100: {pk.ticker.isin(h.symbol).mean():.0%} of picks "
          f"({sorted(set(pk.ticker) & set(h.symbol))})")
    print(f"QQQ smallest holding cap ref: weight-min {h.weight.min():.2%}")


if __name__ == "__main__":
    size()
    qqq()

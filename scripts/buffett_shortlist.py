"""Today's shortlist: high Buffett-criteria scores in stocks institutions can't easily own or
don't watch (low dollar volume, few analysts), with calm prices.

Inputs: data/buffett_screen/results.csv (scripts/buffett_screen.py) and the local copy from
scripts/eodhd_backfill.py --local DIR (eod/*.parquet, fund/SYMBOL.json.gz).

Per stock:
  adv_usd      median daily dollar volume (close x volume) over the last 60 trading days
  vol_1y       annualised standard deviation of daily log returns (adjusted close), last 252 days
  max_dd_1y    worst peak-to-trough fall over the last 252 days
  analysts     analysts with a rating (EODHD AnalystRatings: strong buy + buy + hold + sell +
               strong sell; missing = 0)
  pct_institutions / pct_insiders   EODHD SharesStats

Why a dollar-volume cap keeps institutions out: a fund putting 2% of $1bn ($20m) into one
stock, trading at most 10% of daily volume, needs ~$20m/day for a ten-day entry.

Usage: python scripts/buffett_shortlist.py DIR [--no-attention] [--max-adv 10e6] [--min-adv 1e5]
       [--max-analysts 3] [--max-vol 0.40] [--min-quality 7] [--min-value 0]
Writes data/buffett_screen/shortlist_all.csv (every candidate with metrics and filter flags),
shortlist.csv (non-banks passing every filter) and shortlist_banks.csv (banks passing every filter).
"""
import argparse
import glob
import gzip
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
import sys; sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "buffett_screen"


def price_metrics(g):
    g = g.sort_values("date").tail(252)
    if len(g) < 120:
        return {}
    last60 = g.tail(60)
    adv = float((last60["close"] * last60["volume"]).median())
    a = g["adjusted_close"].astype(float)
    r = np.log(a / a.shift(1)).dropna()
    r = r[np.isfinite(r)]
    dd = float((a / a.cummax() - 1).min())
    return {"adv_usd": adv, "vol_1y": float(r.std() * math.sqrt(252)), "max_dd_1y": dd,
            "ret_1y": float(a.iloc[-1] / a.iloc[0] - 1), "last_date": str(g["date"].iloc[-1]),
            "last_close": float(g["close"].iloc[-1])}


def fund_metrics(d):
    ar = d.get("AnalystRatings") or {}
    ss = d.get("SharesStats") or {}
    hl = d.get("Highlights") or {}
    n = sum(int(ar.get(k) or 0) for k in ("StrongBuy", "Buy", "Hold", "Sell", "StrongSell")) \
        if "AnalystRatings" in d else None   # not fetched (older cache): unknown, not zero
    return {"analysts": n, "analyst_rating": ar.get("Rating"), "target_price": ar.get("TargetPrice"),
            "pct_institutions": ss.get("PercentInstitutions"), "pct_insiders": ss.get("PercentInsiders"),
            "market_cap_now": hl.get("MarketCapitalization"), "pe": hl.get("PERatio"),
            "dividend_yield": hl.get("DividendYield"), "description": (d.get("General") or {}).get("Description")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--max-adv", type=float, default=10e6)
    ap.add_argument("--min-adv", type=float, default=1e5)
    ap.add_argument("--max-analysts", type=int, default=3)
    ap.add_argument("--max-vol", type=float, default=0.40)
    ap.add_argument("--min-quality", type=float, default=7)
    ap.add_argument("--min-value", type=float, default=0.0)
    ap.add_argument("--no-attention", action="store_true",
                    help="skip the attention filters (max dollar volume, max analysts); keep the "
                         "min dollar volume as a tradability floor. Writes shortlist_broad*.csv")
    a = ap.parse_args()
    src = Path(a.src)

    res = pd.read_csv(OUT / "results.csv", low_memory=False)
    res = res[res["status"].isin(["ok", "ok_non_usd"])].copy()
    res["eodhd"] = res["symbol"].astype(str) + ".US"
    eod = pd.concat(pd.read_parquet(f) for f in glob.glob(str(src / "eod" / "*.parquet")))
    eod = eod[eod["symbol"].isin(set(res["eodhd"]))]
    pm = {s: price_metrics(g) for s, g in eod.groupby("symbol")}
    fm = {}
    for s in res["eodhd"]:
        f = src / "fund" / f"{s}.json.gz"
        if f.exists():
            fm[s] = fund_metrics(json.loads(gzip.decompress(f.read_bytes())))
    res = res[res["eodhd"].isin(pm.keys() & fm.keys())]
    extra = pd.DataFrame([{"eodhd": s, **pm[s], **fm[s]} for s in res["eodhd"]])
    df = res.merge(extra, on="eodhd")

    # a second share class of a company whose main class trades elsewhere (BF-A vs BF-B):
    # its low volume says nothing about institutional access or attention
    allres = pd.read_csv(OUT / "results.csv", low_memory=False, usecols=["symbol", "cik"])
    classes = allres.dropna(subset=["cik"]).groupby("cik")["symbol"].apply(list).to_dict()
    df["other_classes"] = df["cik"].map(lambda c: ",".join(x for x in classes.get(c, []))
                                        if isinstance(c, (int, float)) and c == c else "")
    df["other_classes"] = [",".join(x for x in o.split(",") if x and x != s_)
                           for o, s_ in zip(df["other_classes"], df["symbol"])]
    df["f_single_class"] = df["other_classes"] == ""
    # US companies only: SEC says 10-K filer (not 20-F/40-F) incorporated or based in the US.
    # Foreign companies (ADRs, and foreign ordinary shares listed here like Ituran) are covered
    # and traded at home. CIKs come from SEC's ticker file: vendor CIKs go stale.
    from seekingalpha_quant.data import sec_ids
    cache = Path(a.src) / "sec_ids"
    tmap = sec_ids.ticker_map(cache)
    df["cik"] = [tmap.get(s_) or c for s_, c in zip(df["symbol"], df["cik"])]
    info = {s_: (sec_ids.filer_info(c, cache) if c == c and c else None) for s_, c in zip(df["symbol"], df["cik"])}
    df["sec_annual_form"] = df["symbol"].map(lambda s_: (info[s_] or {}).get("annual_form"))
    df["sec_domicile"] = df["symbol"].map(lambda s_: (info[s_] or {}).get("inc") or (info[s_] or {}).get("hq"))
    df["f_us_company"] = [(i["us"] if i else (st == "ok" and ctry == "US"))
                          for i, st, ctry in zip((info[s_] for s_ in df["symbol"]), df["status"], df["country"])]
    df["f_quality"] = df["quality_score"] >= a.min_quality
    df["f_value"] = df["value_score"].fillna(0) >= a.min_value
    df["f_adv"] = df["adv_usd"].between(a.min_adv, float("inf") if a.no_attention else a.max_adv)
    df["f_analysts"] = (True if a.no_attention
                        else df["analysts"].notna() & (df["analysts"] <= a.max_analysts))
    df["f_vol"] = df["vol_1y"] <= a.max_vol
    flags = ["f_quality", "f_value", "f_adv", "f_analysts", "f_vol", "f_single_class", "f_us_company"]
    df["filters_passed"] = df[flags].sum(axis=1)
    df = df.sort_values(["filters_passed", "total_score"], ascending=False)
    lead = ["symbol", "name", "branch", "sector", "industry", "total_score", "quality_score",
            "value_score", "adv_usd", "analysts", "vol_1y", "max_dd_1y", "ret_1y", "market_cap_now",
            "pe", "dividend_yield", "pct_institutions", "pct_insiders", "last_close", "last_date",
            "filters_passed"] + flags
    df = df[lead + [c for c in df.columns if c not in lead]]
    tag = "_broad" if a.no_attention else ""
    df.to_csv(OUT / f"shortlist{tag}_all.csv", index=False)
    passed = df[df[flags].all(axis=1)]
    # banks get their own list: their low volatility and low coverage would otherwise fill the
    # main list (2026-12: 35 of 53), and their risk sits in FDIC data, not in ten calm years
    short = passed[passed["branch"] != "bank"]
    short.to_csv(OUT / f"shortlist{tag}.csv", index=False)
    passed[passed["branch"] == "bank"].to_csv(OUT / f"shortlist{tag}_banks.csv", index=False)
    print(f"banks passing every filter: {(passed['branch'] == 'bank').sum()} (shortlist{tag}_banks.csv)")
    adr = df[df[[f for f in flags if f != "f_us_company"]].all(axis=1) & ~df["f_us_company"]]
    print("foreign / ADR passing the rest:", ", ".join(adr["symbol"]))
    print("second share classes passing the rest:", ", ".join(
        df[df[[f for f in flags if f != "f_single_class"]].all(axis=1) & ~df["f_single_class"]]["symbol"]))
    print(f"candidates {len(df)}; pass quality {df.f_quality.sum()}, adv {df.f_adv.sum()}, "
          f"analysts {df.f_analysts.sum()}, vol {df.f_vol.sum()}; all filters {len(short)}")
    pd.set_option("display.width", 250)
    print(short[["symbol", "name", "branch", "industry", "total_score", "quality_score", "value_score",
                 "adv_usd", "analysts", "vol_1y", "market_cap_now", "pct_insiders"]]
          .head(60).to_string(index=False, float_format=lambda x: f"{x:,.2f}"))


if __name__ == "__main__":
    main()

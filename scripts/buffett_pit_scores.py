"""Point-in-time Buffett-criteria scores for every stock Berkshire held, at every 13F quarter.

For each (quarter end T, holding):
  * statements: only fiscal years whose 10-K was filed by T (EODHD `filing_date`; where EODHD
    has none, the fiscal year end + 90 days)
  * market cap: close on the last trading day <= T times the latest quarterly share count filed
    by T (fiscal quarter end + 45 days if no filing date). EODHD restates share counts for later
    splits (KO FY1998: 4.9bn shares, real 2.47bn) while `close` is the unadjusted price, so the
    close is put on today's share basis: divided by every later split (found from jumps in
    close / adjusted_close), the same rule as scripts/buffett_screen_backtest.py. A split the
    vendor did not restate (its share count jumps by the split ratio around it) is applied to
    the shares instead. Before 2026-12-08 this script multiplied the raw close by the restated
    count, which overstated market caps of later-split holdings (KO end-1998 $334bn, real ~$165bn)
  * 10-year Treasury yield: monthly close from EODHD US10Y.GBOND (1980 on)
  * 10 years of statements when available; quarters before that use 7-9 years (`years_used`)
  * SEC acquisitions are not used (they would need filing dates too): criterion 8 uses the
    goodwill proxy

Inputs: the backfill's local copy (scripts/eodhd_backfill.py --local DIR) or the same files
downloaded from Storage, plus us/buffett/holdings_quarterly.parquet.
Writes data/buffett_pit/scores.csv, first_buys.csv and summary.json.

Usage: python scripts/buffett_pit_scores.py DIR
"""
import bisect
import datetime as dt
import glob
import gzip
import io
import json
import statistics as st
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402
from seekingalpha_quant.scoring import buffett as bf  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import buffett_screen_backtest as sb  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "data" / "buffett_pit"


def d_(s):
    return dt.date.fromisoformat(s[:10])


def available(entry, date, lag):
    f = entry.get("filing_date")
    if f and d_(f) > d_(date):
        return d_(f)
    return d_(date) + dt.timedelta(days=lag)


def pit_view(fund, T):
    """The fundamentals a reader could have had on date T, in the layout bf.score expects."""
    fin = fund["Financials"]
    yearly = {}
    for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow"):
        yearly[k] = {date: e for date, e in (fin[k]["yearly"] or {}).items()
                     if available(e, date, 90) <= T}
    return yearly


def shares_at(fund, T):
    q = fund["Financials"]["Balance_Sheet"]["quarterly"] or {}
    best = None
    for date, e in q.items():
        sh = bf.num(e.get("commonStockSharesOutstanding"))
        if sh and sh > 0 and available(e, date, 45) <= T and (best is None or date > best[0]):
            best = (date, sh)
    if best is None:
        for date, e in (fund["Financials"]["Balance_Sheet"]["yearly"] or {}).items():
            sh = bf.num(e.get("commonStockSharesOutstanding"))
            if sh and sh > 0 and available(e, date, 90) <= T and (best is None or date > best[0]):
                best = (date, sh)
    return best


class Prices:
    def __init__(self, df, fund):
        df = df[(df["close"] > 0) & (df["adjusted_close"] > 0)].sort_values("date")
        self.dates = list(df["date"])
        close = df["close"].to_numpy(float)
        adj = df["adjusted_close"].to_numpy(float)
        days = np.array([sb.day(x) for x in self.dates])
        self.days = days
        self.close = close
        pts = sb.share_points((fund or {}).get("Financials") or {})
        self.splits = sb.classify_splits(sb.detect_splits(close, adj), days, pts)
        self.rclose = sb.split_basis_close(close, self.splits)   # on the restated share basis

    def at(self, T):
        i = bisect.bisect_right(self.dates, T) - 1
        if i < 0 or (T - self.dates[i]).days > 10:
            return None
        return i


def market_cap(prices, fund, T):
    i = prices.at(T)
    sh = shares_at(fund, T)
    if i is None or sh is None:
        return None, None
    k = 1.0
    for j, r, kind in prices.splits:   # a split the vendor did not restate, between share date and T
        if kind == "as_reported" and sb.day(d_(sh[0])) < prices.days[j] <= prices.days[i]:
            k *= r
    return float(prices.rclose[i] * sh[1] * k), float(prices.close[i])


def main(src):
    src = Path(src)
    OUT.mkdir(parents=True, exist_ok=True)
    h = pd.read_parquet(io.BytesIO(db.download("us/buffett/holdings_quarterly.parquet")))
    h = h[(h["source"] == "13F") & (h["put_call"].isna() | (h["put_call"] == ""))]
    h = h.groupby(["period", "cusip"], as_index=False).agg(
        eodhd_symbol=("eodhd_symbol", "first"), issuer=("issuer", "first"),
        weight_pct=("weight_pct", "sum"), value_usd=("value_usd", "sum"))
    eod = pd.concat(pd.read_parquet(f, columns=["symbol", "date", "close", "adjusted_close"])
                    for f in glob.glob(str(src / "eod" / "*.parquet")))
    eod["date"] = pd.to_datetime(eod["date"]).dt.date
    funds = {}
    for f in glob.glob(str(src / "fund" / "*.json.gz")):
        funds[Path(f).name[:-8]] = json.loads(gzip.decompress(Path(f).read_bytes()))
    prices = {s: Prices(g, funds.get(s)) for s, g in eod.groupby("symbol")}
    ty_m = json.loads(Path(src / "us10y_monthly.json").read_text())
    ty_dates = [d_(x["date"]) for x in ty_m]

    def ten_year(T):
        i = max(bisect.bisect_right(ty_dates, T) - 1, 0)
        return float(ty_m[i]["close"]) / 100

    rows = []
    for r in h.itertuples():
        T = d_(str(r.period))
        row = {"period": str(r.period)[:10], "cusip": r.cusip, "symbol": r.eodhd_symbol,
               "issuer": r.issuer, "weight_pct": r.weight_pct, "value_usd": r.value_usd}
        fund = funds.get(r.eodhd_symbol) if isinstance(r.eodhd_symbol, str) else None
        p = prices.get(r.eodhd_symbol) if isinstance(r.eodhd_symbol, str) else None
        if fund is None:
            row["status"] = "no_symbol" if not isinstance(r.eodhd_symbol, str) else "no_fundamentals"
            rows.append(row)
            continue
        view = {"General": fund["General"], "yearly": pit_view(fund, T)}
        mcap, px = market_cap(p, fund, T) if p else (None, None)
        view["MarketCapitalization"] = mcap
        try:
            res = bf.score(view, ten_year(T), None, min_years=7)
        except (ZeroDivisionError, st.StatisticsError, TypeError, ValueError) as e:
            res = {"status": f"error: {e}"}
        if res.get("status") == "insufficient_history":
            n = len(view["yearly"]["Income_Statement"])
            res["status"] = "no_statements" if n == 0 else f"insufficient_history_{n}y"
        if mcap is None and res.get("status") in ("ok", "ok_non_usd"):
            res["value_score"], res["status"] = None, "ok_no_price"
            res["total_score"] = res["quality_score"]
        row.update(res, ten_year_yield=ten_year(T), price=px)
        rows.append(row)

    df = pd.DataFrame(rows).sort_values(["period", "weight_pct"], ascending=[True, False])
    lead = ["period", "symbol", "issuer", "cusip", "weight_pct", "value_usd", "branch", "status",
            "years_used", "latest_fy", "total_score", "quality_score", "value_score",
            "quality_passed", "quality_count", "market_cap", "price", "ten_year_yield"]
    df = df[lead + sorted(c for c in df.columns if c not in lead)]
    df.to_csv(OUT / "scores.csv", index=False)

    ok = df[df["quality_score"].notna()]
    first = df.sort_values("period").groupby("cusip", as_index=False).first()
    first = first[first["period"] > df["period"].min()]   # bought after the first 13F
    first.to_csv(OUT / "first_buys.csv", index=False)
    fb = first[first["quality_score"].notna()]

    def wavg(g, c):
        g = g[g[c].notna()]
        return round((g[c] * g["weight_pct"]).sum() / g["weight_pct"].sum(), 2) if len(g) else None

    by_year = {}
    for y, g in ok.assign(year=ok["period"].str[:4]).groupby("year"):
        q4 = g[g["period"] == g["period"].max()]
        by_year[y] = {"positions_scored": int(len(q4)),
                      "weight_scored_pct": round(q4["weight_pct"].sum(), 1),
                      "w_quality": wavg(q4, "quality_score"), "w_value": wavg(q4, "value_score")}
    summary = {
        "rows": len(df),
        "status_counts": df["status"].fillna("none").value_counts().to_dict(),
        "weight_coverage_by_year": by_year,
        "first_buys_scored": int(len(fb)),
        "first_buys_quality_mean": round(fb["quality_score"].mean(), 2) if len(fb) else None,
        "first_buys_value_mean": round(fb["value_score"].dropna().mean(), 2) if len(fb) else None,
        "first_buys_branch_counts": fb["branch"].value_counts().to_dict(),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])

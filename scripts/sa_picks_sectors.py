"""Sector mix of all SA picks (Annual Top 10, H2 Top 10, Alpha Picks) vs the S&P 500.

Benchmark shares per pick: the S&P 500 members on the pick date (point-in-time index_membership),
by count (equal weight). Over / under-weight = pick share - average benchmark share.
GICS labels are today's (securities.sector / industry). Writes data/steve_cress/sa_picks_sectors.csv.
"""
import os
import sys
from collections import Counter

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "steve_cress")


def main():
    secs = {r["id"]: r for r in db.select("securities", {"market": "eq.US", "select": "id,symbol,sector,industry"})}
    sym = {r["symbol"]: r for r in secs.values()}
    picks = db.select("picks", {"select": "source,symbol,published_date"})
    mem = db.select("index_membership", {"index_code": "eq.SP500", "select": "security_id,start_date,end_date"})
    rows, bench = [], Counter()
    for p in picks:
        m = sym.get(p["symbol"])
        d = p["published_date"]
        members = [secs[x["security_id"]] for x in mem if x["start_date"] <= d and (x["end_date"] is None or x["end_date"] > d)
                   and x["security_id"] in secs]
        n = len(members)
        for s, c in Counter(x["sector"] for x in members).items():
            bench[s] += c / n / len(picks)
        rows.append(dict(source=p["source"], symbol=p["symbol"], date=d, sector=(m or {}).get("sector"),
                         industry=(m or {}).get("industry"), in_sp500=any(x["symbol"] == p["symbol"] for x in members)))
    df = pd.DataFrame(rows)
    tab = pd.crosstab(df.sector, df.source, normalize="columns").reindex(sorted((set(df.sector) | set(bench)) - {None}))
    tab["All picks"] = df.sector.value_counts(normalize=True)
    tab["S&P 500 (count)"] = pd.Series(bench)
    tab = tab.fillna(0)
    tab["over/under"] = tab["All picks"] - tab["S&P 500 (count)"]
    tab = tab.sort_values("over/under", ascending=False)
    tab.to_csv(os.path.join(OUT, "sa_picks_sectors.csv"), float_format="%.4f")
    print(f"{len(df)} picks, {df.symbol.nunique()} names, in S&P 500 at pick: {df.in_sp500.mean():.0%}, "
          f"missing sector: {df.sector.isna().sum()}")
    print((tab * 100).round(1).to_string())
    print("\ntop industries (picks):")
    print(df.industry.value_counts().head(12).to_string())
    df["year"] = df.date.str[:4]
    print("\nby year (share of picks):")
    print((pd.crosstab(df.sector, df.year, normalize="columns") * 100).round(0).to_string())


if __name__ == "__main__":
    main()

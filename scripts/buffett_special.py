"""Two Buffett-partnership-style screens on US stocks, from data already fetched.

1. Quality in temporary trouble (American Express 1964, GEICO 1976, Washington Post 1973):
   quality score >= 7, price down >= 30% from its 2-year high, and the business still earning:
   how far the latest year's operating margin fell from its 10-year median is shown so the
   "trouble" can be judged. Universe: the stocks with price history in the backfill copy.

2. Hidden assets (Sanborn Map 1958, Graham net-nets): the balance sheet alone covers much of
   the price. Per stock, from the latest balance sheet (quarterly where fetched, else yearly):
     net_fin  = cash & short-term investments + long-term investments - total liabilities
     ncav     = current assets - total liabilities (Graham's net current asset value)
   Passes when net_fin >= 50% of market cap or ncav >= market cap, and the business is not
   burning cash (3-year average free cash flow >= 0). Cash burners are listed apart: their
   cash pays for losses (most are biotech), it is not hidden value. Banks, insurers and other
   financials are left out: their balance sheets are made of financial assets by nature.

Usage: python scripts/buffett_special.py BACKFILL_DIR EODHD_CACHE [BULK_US_JSON]
Writes data/buffett_screen/special_trouble.csv and special_hidden_assets.csv (+ _burners).
"""
import glob
import gzip
import json
import statistics as st
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.scoring.buffett import num, z  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "data" / "buffett_screen"


def latest_bs(fund, cache):
    """(date, balance sheet) from quarterly statements if we have them, else the yearly."""
    if fund:
        q = fund["Financials"]["Balance_Sheet"]["quarterly"] or {}
        q = {k: v for k, v in q.items() if num(v.get("totalAssets"))}
        if q:
            k = max(q)
            return k, q[k]
    y = cache["yearly"]["Balance_Sheet"] if cache else {}
    y = {k: v for k, v in y.items() if num(v.get("totalAssets"))}
    if y:
        k = max(y)
        return k, y[k]
    return None, None


def yearly_series(cache, stmt, field, n):
    y = cache["yearly"][stmt]
    ks = sorted(y, reverse=True)[:n]
    return [num(y[k].get(field)) for k in ks]


def fcf_avg3(cache):
    cf = cache["yearly"]["Cash_Flow"]
    ks = sorted(cf, reverse=True)[:3]
    vals = []
    for k in ks:
        f = num(cf[k].get("freeCashFlow"))
        if f is None:
            ocf, cap = num(cf[k].get("totalCashFromOperatingActivities")), num(cf[k].get("capitalExpenditures"))
            f = ocf - abs(cap or 0) if ocf is not None else None
        if f is not None:
            vals.append(f)
    return st.mean(vals) if vals else None


def fx_rates(currencies):
    """Units of each currency per USD, latest EODHD close (USDxxx.FOREX; 1 credit each)."""
    import os
    import requests
    sess = requests.Session()
    sess.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
    out = {"USD": 1.0}
    for c in sorted(set(currencies) - {"USD", None}):
        r = sess.get(f"https://eodhd.com/api/eod/USD{c}.FOREX", params={"fmt": "json", "order": "d", "limit": 1},
                     timeout=60)
        if r.status_code == 200 and r.json():
            out[c] = float(r.json()[0]["close"])
    return out


def main(backfill, cache_dir, bulk=None):
    backfill, cache_dir = Path(backfill), Path(cache_dir)
    res = pd.read_csv(OUT / "results.csv", low_memory=False, keep_default_na=False, na_values=[""])
    res["symbol"] = res["symbol"].astype(str)
    dvol = {}
    if bulk and Path(bulk).exists():
        for r in json.loads(Path(bulk).read_text()):
            dvol[r["code"]] = (r.get("close") or 0) * (r.get("volume") or 0)

    def load(p):
        return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else None

    # ---------- 2. hidden assets: every US stock with a balance sheet ----------
    # foreign reporters keep their books in local currency while the market cap is in USD
    curs = set()
    for f in cache_dir.glob("*.json.gz"):
        b = load(f)["yearly"]["Balance_Sheet"]
        if b:
            curs.add(b[max(b)].get("currency_symbol"))
    fx = fx_rates(curs)
    rows = []
    for r in res.itertuples():
        if str(r.status).startswith("excluded") or r.branch in ("bank", "insurance") \
                or str(r.sector) == "Financials":
            continue
        cache = load(cache_dir / f"{r.symbol}.json.gz")
        if not cache:
            continue
        fund = load(backfill / "fund" / f"{r.symbol}.US.json.gz")
        date, b = latest_bs(fund, cache)
        mcap = num((fund or {}).get("Highlights", {}).get("MarketCapitalization")) if fund else None
        mcap = mcap or num(cache.get("MarketCapitalization"))
        if not b or not mcap or mcap < 20e6:
            continue
        cur = b.get("currency_symbol") or "USD"
        if cur not in fx:
            continue
        k = 1 / fx[cur]   # local currency -> USD
        cash = k * (num(b.get("cashAndShortTermInvestments")) or z(b.get("cash")) + z(b.get("shortTermInvestments")))
        lti = k * z(b.get("longTermInvestments"))
        liab = k * z(b.get("totalLiab"))
        net_fin = cash + lti - liab
        ncav = k * z(b.get("totalCurrentAssets")) - liab
        fcf3 = fcf_avg3(cache)
        fcf3 = fcf3 * k if fcf3 is not None else None   # yearly statements share the currency
        op = [o * k if o is not None else None
              for o in yearly_series(cache, "Income_Statement", "operatingIncome", 1)]
        rows.append({"symbol": r.symbol, "name": r.name, "industry": r.industry, "status": r.status,
                     "quality_score": r.quality_score, "bs_date": date, "currency": cur, "market_cap": mcap,
                     "cash_st": cash, "lt_investments": lti, "total_liab": liab,
                     "net_fin_to_mcap": net_fin / mcap, "ncav_to_mcap": ncav / mcap,
                     "fcf_avg3": fcf3, "fcf_yield_avg3": fcf3 / mcap if fcf3 is not None else None,
                     "op_income_last": op[0] if op else None,
                     "runway_years": net_fin / -fcf3 if fcf3 and fcf3 < 0 and net_fin > 0 else None,
                     "dollar_volume_last_day": dvol.get(r.symbol)})
    ha = pd.DataFrame(rows)
    hit = (ha["net_fin_to_mcap"] >= 0.5) | (ha["ncav_to_mcap"] >= 1.0)
    ok = hit & (ha["fcf_avg3"].fillna(-1) >= 0)
    ha[ok].sort_values("net_fin_to_mcap", ascending=False).to_csv(OUT / "special_hidden_assets.csv", index=False)
    ha[hit & ~ok].sort_values("net_fin_to_mcap", ascending=False).to_csv(
        OUT / "special_hidden_assets_burners.csv", index=False)
    print(f"hidden assets: {len(ha)} stocks checked, {int(hit.sum())} hit, {int(ok.sum())} not burning cash")

    # ---------- 1. quality in temporary trouble ----------
    sa = pd.read_csv(OUT / "shortlist_all.csv", low_memory=False)
    eod = pd.concat(pd.read_parquet(f) for f in glob.glob(str(backfill / "eod" / "*.parquet")))
    eod = eod[eod["symbol"].isin(set(sa["symbol"].astype(str) + ".US"))]
    dd = {}
    for s, g in eod.groupby("symbol"):
        g = g.sort_values("date")
        last = g["date"].iloc[-1]
        w = g[g["date"] >= last - pd.Timedelta(days=730)] if hasattr(last, "year") else g.tail(504)
        a = w["adjusted_close"].astype(float)
        hi_i = a.idxmax()
        dd[s[:-3]] = {"dd_from_2y_high": float(a.iloc[-1] / a.max() - 1),
                      "high_date": str(w.loc[hi_i, "date"])[:10]}
    sa = sa.merge(pd.DataFrame.from_dict(dd, orient="index"), left_on="symbol", right_index=True)
    margins = {}
    for s in sa["symbol"]:
        c = load(cache_dir / f"{s}.json.gz")
        if not c:
            continue
        op = yearly_series(c, "Income_Statement", "operatingIncome", 10)
        rev = yearly_series(c, "Income_Statement", "totalRevenue", 10)
        m = [o / r_ for o, r_ in zip(op, rev) if o is not None and r_]
        if len(m) >= 5:
            margins[s] = {"op_margin_last": m[0], "op_margin_med10": st.median(m),
                          "rev_growth_last": (rev[0] / rev[1] - 1) if rev[1] else None}
    sa = sa.merge(pd.DataFrame.from_dict(margins, orient="index"), left_on="symbol", right_index=True, how="left")
    tr = sa[(sa["quality_score"] >= 7) & (sa["dd_from_2y_high"] <= -0.30)
            & (sa["market_cap_now"] >= 50e6)].copy()
    tr = tr.sort_values(["value_score", "quality_score"], ascending=False)
    cols = ["symbol", "name", "branch", "industry", "quality_score", "value_score", "total_score",
            "dd_from_2y_high", "high_date", "op_margin_last", "op_margin_med10", "rev_growth_last",
            "adv_usd", "analysts", "market_cap_now", "pe", "expected_return", "owner_yield"]
    tr[[c for c in cols if c in tr.columns]].to_csv(OUT / "special_trouble.csv", index=False)
    print(f"trouble: {len(sa)} stocks with prices, {len(tr)} with quality >= 7 and down >= 30% from 2y high")


if __name__ == "__main__":
    main(*sys.argv[1:])

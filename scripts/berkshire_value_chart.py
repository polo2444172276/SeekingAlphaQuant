"""Berkshire market cap vs. book value vs. listed stocks (13F) + cash, quarterly 1998Q4-2026Q3.

Data: Buffett holdings Parquet in Supabase (us/buffett/holdings_quarterly.parquet) and EODHD
(BRK-A daily price, BRK-B B-equivalent shares, quarterly balance sheet). Market cap =
B-equivalent shares x (BRK-A close / 1500), so the 2010 B-share split does not matter.
Writes data/berkshire/brk_value_quarterly.csv and brk_value_chart.png.
"""
import io
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

OUT = ROOT / "data" / "berkshire"
S = requests.Session()
S.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")


def eodhd(path, **p):
    p["fmt"] = "json"
    if os.environ.get("EODHD_API_TOKEN"):
        p["api_token"] = os.environ["EODHD_API_TOKEN"]
    import time
    for attempt in range(8):
        r = S.get("https://eodhd.com/api/" + path, params=p, timeout=60)
        if r.status_code == 429:
            time.sleep(10 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


h = pd.read_parquet(io.BytesIO(db.download("us/buffett/holdings_quarterly.parquet")))
h = h[(h.source == "13F") & (h.put_call.fillna("") == "")]
f13 = h.groupby("period").value_usd.sum().rename("stocks_13f")
f13.index = pd.to_datetime(f13.index)

sh = pd.DataFrame(list(eodhd("fundamentals/BRK-B.US", filter="outstandingShares::quarterly").values()))
sh = sh.assign(period=pd.to_datetime(sh.dateFormatted)).set_index("period").shares.astype(float).sort_index()

bs = eodhd("fundamentals/BRK-B.US", filter="Financials::Balance_Sheet::quarterly")


def cash_tbills(date, v):
    """Cash & equivalents, plus short-term investments from 2018. Before 2018 Berkshire kept
    T-bills inside cash equivalents and EODHD's shortTermInvestments held fixed-maturity bonds
    (it jumps between quarters); from 2016-12-31 T-bills have their own line (cash falls
    from $85B to $28B that quarter while short-term investments rise to $58B)."""
    cash = float(v.get("cash") or v.get("cashAndEquivalents") or "nan")
    sti = float(v.get("shortTermInvestments") or 0)
    return cash + sti if date >= pd.Timestamp("2016-12-31") else cash


bs = pd.DataFrame({pd.Timestamp(k): {"book_value": float(v["totalStockholderEquity"] or "nan"),
                                     "cash_tbills": cash_tbills(pd.Timestamp(k), v)}
                   for k, v in bs.items()}).T.sort_index()

px = pd.DataFrame(eodhd("eod/BRK-A.US", **{"from": "1998-09-01"}))
px = px.assign(date=pd.to_datetime(px.date)).set_index("date").close.astype(float)

df = pd.DataFrame(index=f13.index).join(f13)
df["price_a"] = [px[:d].iloc[-1] for d in df.index]
df["shares_b_equiv"] = [sh[:d].iloc[-1] for d in df.index]
df = df.join(bs, how="left")
df["market_cap"] = df.shares_b_equiv * df.price_a / 1500
# 13F filings that are clearly incomplete (e.g. 2000Q2-Q3, ~$4-6B vs ~$35B around them):
# below half of the median of the surrounding four quarters -> treat as missing.
nb = df.stocks_13f.rolling(5, center=True, min_periods=3).median()
df["f13_incomplete"] = df.stocks_13f < 0.5 * nb
df.loc[df.f13_incomplete, "stocks_13f"] = float("nan")
df["stocks_plus_cash"] = df.stocks_13f + df.cash_tbills
df["p_to_book"] = df.market_cap / df.book_value
df["mcap_to_stocks_cash"] = df.market_cap / df.stocks_plus_cash
OUT.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT / "brk_value_quarterly.csv", index_label="period")

# ---- chart: two panels, one y-axis each ----
BLUE, ORANGE, AQUA, TXT, TXT2 = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#cccccc", "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT2})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 9), sharex=True,
                             gridspec_kw={"height_ratios": [3, 2], "hspace": 0.12})
series = [("market_cap", "Market cap", BLUE), ("book_value", "Book value", ORANGE),
          ("stocks_plus_cash", "Listed stocks + cash & T-bills (13F + balance sheet)", AQUA)]
for (col, label, c), dy in zip(series, (0, 6, -6)):
    s = df[col] / 1e9
    a1.plot(s.index, s.values, color=c, lw=2, label=label)
    a1.annotate(label.split(" (")[0], (s.dropna().index[-1], s.dropna().values[-1]), xytext=(6, dy),
                textcoords="offset points", va="center", color=TXT, fontsize=10)
a1.set_yscale("log")
a1.set_yticks([50, 100, 200, 500, 1000])
a1.set_yticklabels(["$50B", "$100B", "$200B", "$500B", "$1T"])
a1.grid(axis="y", color="#eeeeee")
a1.set_title("Berkshire Hathaway: market value vs. what the 13F and balance sheet show (quarterly, log scale)",
             loc="left", color=TXT, fontsize=12)
a1.legend(loc="upper left", frameon=False)
for col, label, c in [("p_to_book", "Market cap ÷ book value", ORANGE),
                      ("mcap_to_stocks_cash", "Market cap ÷ (13F stocks + cash)", AQUA)]:
    s = df[col]
    a2.plot(s.index, s.values, color=c, lw=2, label=label)
a2.axhline(1, color="#999999", lw=1, ls="--")
a2.grid(axis="y", color="#eeeeee")
a2.set_ylabel("ratio (×)")
a2.legend(loc="upper right", frameon=False)
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
a2.set_xlim(df.index[0], df.index[-1] + pd.Timedelta(days=1700))
fig.text(0.01, 0.005, "Sources: SEC 13F (Berkshire, summed across subsidiaries); EODHD BRK-A price, shares, balance sheet. "
         "Market cap = B-equivalent shares × BRK-A price / 1500.", fontsize=8, color=TXT2)
fig.savefig(OUT / "brk_value_chart.png", dpi=150, bbox_inches="tight")
print(df[["market_cap", "book_value", "stocks_13f", "cash_tbills", "p_to_book", "mcap_to_stocks_cash"]]
      .iloc[[0, 8, 20, 40, 60, 80, 100, -1]].to_string())

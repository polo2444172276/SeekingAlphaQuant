"""12-month return attribution of every SA pick: market, sector, stock-specific.

For each pick (Annual Top 10, H2 Top 10, Alpha Picks), over the 12 months after entry
(first close on/after publication; next day if published after the 16:00 ET close):

    r_i,t = a + b_m * r_SPY,t + b_s * (r_sector,t - r_SPY,t) + e_t      (daily log returns, OLS)

r_sector is the equal-weighted daily return of the S&P 500 members in the pick's GICS sector
(`securities.sector`), excluding the pick itself, from the Parquet files in Storage
(`us/sp500/prices_daily/year=YYYY.parquet`). Betas are estimated in-sample over the same
12 months (ex-post, returns-based attribution). Log returns add up, so

    total = market (b_m * sum r_SPY) + sector (b_s * sum(r_sector - r_SPY)) + specific (rest)

Everything is in log points (0.10 ~ +10.5 %). The simple total return is reported too.
Windows that end after the last sector data date are marked partial.

Writes data/steve_cress/picks_attribution_12m.csv.
"""
import io
import os
import sys
from datetime import date, timedelta

import duckdb
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

OUT = os.path.join(ROOT, "data", "steve_cress", "picks_attribution_12m.csv")


def load_sp500():
    files = db.select("data_files", {"path": "like.us/sp500/prices_daily/*", "select": "path"})
    con = duckdb.connect()
    frames = []
    for f in files:
        frames.append(pd.read_parquet(io.BytesIO(db.download(f["path"])), columns=["symbol", "date", "adj_close"]))
    px = pd.concat(frames)
    px["date"] = pd.to_datetime(px["date"])
    px = px.dropna().sort_values(["symbol", "date"])
    px["r"] = np.log(px["adj_close"]).groupby(px["symbol"]).diff()
    return px.dropna(subset=["r"])


def series(sid):
    rows = db.select("prices_daily", {"security_id": f"eq.{sid}", "select": "date,adj_close", "order": "date"})
    s = pd.Series({pd.Timestamp(r["date"]): r["adj_close"] for r in rows if r["adj_close"]}).sort_index()
    return s


def main():
    secs = {r["id"]: r for r in db.select("securities", {"market": "eq.US", "select": "id,symbol,sector"})}
    sym_sector = {r["symbol"]: r["sector"] for r in secs.values()}
    picks = db.select("picks", {"select": "source,list_id,symbol,security_id,published_date,published_time"})

    sp = load_sp500()
    sp["sector"] = sp["symbol"].map(sym_sector)
    last_sector_date = sp["date"].max()
    # per-sector daily sum and count, so the pick itself can be removed
    agg = sp.groupby(["sector", "date"])["r"].agg(["sum", "count"])
    spr = sp.set_index(["symbol", "date"])["r"]

    ids = db.security_ids("US")
    spy = series(ids["SPY"])
    r_m = np.log(spy).diff().dropna()

    out = []
    for p in picks:
        sec = secs[p["security_id"]]
        s = series(p["security_id"])
        if s.empty:
            continue
        pub = pd.Timestamp(p["published_date"])
        after_close = (p.get("published_time") or "00:00") >= "16:00"
        entry_candidates = s.index[s.index > pub] if after_close else s.index[s.index >= pub]
        if len(entry_candidates) == 0:
            continue
        entry = entry_candidates[0]
        target = entry + pd.DateOffset(years=1)
        end = min(target, last_sector_date, s.index[-1])
        partial = end < target
        w = s[(s.index >= entry) & (s.index <= end)]
        if len(w) < 40:
            continue
        r_i = np.log(w).diff().dropna()
        a = agg.loc[sec["sector"]] if sec["sector"] in agg.index.get_level_values(0) else None
        if a is None:
            continue
        a = a.reindex(r_i.index)
        own = spr.reindex(pd.MultiIndex.from_arrays([[sec["symbol"]] * len(r_i), r_i.index])).values
        own = np.nan_to_num(own, nan=0.0)
        own_in = (~np.isnan(spr.reindex(pd.MultiIndex.from_arrays([[sec["symbol"]] * len(r_i), r_i.index])).values)).astype(int)
        r_s = (a["sum"].values - own) / (a["count"].values - own_in)
        df = pd.DataFrame({"ri": r_i.values, "rm": r_m.reindex(r_i.index).values, "rs": r_s}, index=r_i.index).dropna()
        if len(df) < 40:
            continue
        X = np.column_stack([np.ones(len(df)), df["rm"], df["rs"] - df["rm"]])
        coef, *_ = np.linalg.lstsq(X, df["ri"].values, rcond=None)
        resid = df["ri"].values - X @ coef
        tot = df["ri"].sum()
        mkt = coef[1] * df["rm"].sum()
        sct = coef[2] * (df["rs"] - df["rm"]).sum()
        ss_tot = ((df["ri"] - df["ri"].mean()) ** 2).sum()
        out.append(dict(
            source=p["source"], list_id=p["list_id"], symbol=p["symbol"], sector=sec["sector"],
            published=p["published_date"], entry=entry.date(), end=df.index[-1].date(), partial=partial,
            days=len(df), beta_mkt=coef[1], beta_sector=coef[2],
            r2=1 - (resid ** 2).sum() / ss_tot if ss_tot else np.nan,
            total_simple=np.exp(tot) - 1, total_log=tot, market_log=mkt, sector_log=sct,
            specific_log=tot - mkt - sct,
            spy_log=df["rm"].sum(), sector_avg_log=df["rs"].sum(),
            idio_vol=resid.std() * np.sqrt(252),
        ))
    res = pd.DataFrame(out).sort_values(["published", "source", "symbol"])
    res.to_csv(OUT, index=False, float_format="%.4f")
    print(f"{len(res)} picks -> {OUT} (sector data through {last_sector_date.date()})")
    full = res[~res["partial"]]
    for src, g in full.groupby("source"):
        print(f"{src:14} n={len(g):3}  total {g.total_log.mean():+.3f}  market {g.market_log.mean():+.3f}  "
              f"sector {g.sector_log.mean():+.3f}  specific {g.specific_log.mean():+.3f}  "
              f"specific>0 {np.mean(g.specific_log > 0):.0%}")


if __name__ == "__main__":
    main()

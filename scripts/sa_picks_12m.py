"""SA picks with a fixed 12-month hold per pick (vs the "actual" rules).

Every pick (Annual/H2 Top 10 name, Alpha Pick) buys $1 at the entry close
(Top 10: first trading day on/after publication; Alpha Picks: pick date or
next trading day) and is sold at the close of the first trading day on/after
entry + 1 year, whatever SA did. Picks younger than a year are still held.
No rebalancing; portfolio return is time-weighted (see alpha_picks_vs_spmo.nav).

Also reports the per-pick 12-month return distribution (each pick on its own).
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alpha_picks_prices as app  # noqa: E402
import alpha_picks_vs_spmo as ap  # noqa: E402
import sa_picks_vs_spmo as sa  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

OUT = os.path.join(app.ROOT, "data", "steve_cress")


def main():
    cur, clo = app.alpha_picks_lots()
    days = app.load(["SPY"], start="2021-12-01").index
    T = sa.top10_lots(days)
    A = sorted({(l["ticker"], l["picked"]) for l in ap.lots()}, key=lambda x: x[1])
    tick = sorted({l["ticker"] for l in T} | {t for t, _ in A} | set(app.BENCH))
    px = app.load(tick, start="2021-12-01")
    end = px.index[-2] if px.index[-1] >= pd.Timestamp.today().normalize() else px.index[-1]
    px = px.loc[:end]
    tdays = px.index

    def lot(src, t, picked, lst):
        e = tdays[tdays >= pd.Timestamp(picked)][0]
        x = tdays[tdays >= e + pd.DateOffset(years=1)]
        s = px[t]
        p0 = s.loc[e:].dropna()
        p1 = s.loc[:x[0]].dropna() if len(x) else s.dropna()
        return {"src": src, "list": lst, "ticker": t, "picked": str(e.date()),
                "closed": str(x[0].date()) if len(x) else None, "w": 1.0,
                "ret_12m": p1.iloc[-1] / p0.iloc[0] - 1 if len(x) and len(p0) else None,
                "spy_12m": (px.SPY.loc[x[0]] / px.SPY.loc[e] - 1) if len(x) else None,
                "spmo_12m": (px.SPMO.loc[x[0]] / px.SPMO.loc[e] - 1) if len(x) else None}

    L12 = [lot("Top10", l["ticker"], l["picked"], l["list"]) for l in T] + \
          [lot("AlphaPicks", t, p, "AP") for t, p in A]
    lots = pd.DataFrame(L12)
    lots.to_csv(os.path.join(OUT, "sa_picks_12m_lots.csv"), index=False, float_format="%.4f")

    def L(src):
        return [l for l in L12 if src is None or l["src"] == src]

    ports = {
        "Top10_12m": ap.nav(px, end, L("Top10"), sa.START, "Top10_12m")[0],
        "AP_12m": ap.nav(px, end, L("AlphaPicks"), "2022-07-01", "AP_12m")[0],
        "AllSA_12m": ap.nav(px, end, L(None), sa.START, "AllSA_12m")[0],
        "AllSA_actual": ap.nav(px, end, T + ap.lots(), sa.START, "AllSA_actual")[0],
    }
    D = pd.concat(list(ports.values()) + [px[["SPMO", "SPY", "QQQ"]].pct_change()], axis=1, sort=True)
    D = D.loc[D.index > sa.START]
    lvl = (1 + D.fillna(0)).cumprod()
    lvl.to_csv(os.path.join(OUT, "sa_picks_12m_daily.csv"), float_format="%.6f")

    rows = []
    for c in lvl:
        s0 = "2022-07-01" if c == "AP_12m" else sa.START
        x = lvl[c].loc[s0:]
        x = x / (x.iloc[0] / (1 + D[c].fillna(0).loc[x.index[0]]))       # base = entry close
        yrs = (x.index[-1] - pd.Timestamp(s0)).days / 365.25
        r = D[c].loc[x.index].dropna()
        rows.append({"portfolio": c, "from": s0, "total": x.iloc[-1] - 1, "cagr": x.iloc[-1] ** (1 / yrs) - 1,
                     "vol": r.std() * 252 ** .5, "max_dd": (x / x.cummax() - 1).min(),
                     "corr_SPMO": r.corr(D.SPMO.loc[r.index])})
    summ = pd.DataFrame(rows)
    yr = (1 + D.fillna(0)).groupby(D.index.year).prod() - 1
    yr.loc[2022, "AP_12m"] = (1 + D.AP_12m.loc["2022-07-01":"2022-12-31"]).prod() - 1

    done = lots.dropna(subset=["ret_12m"])
    dist = done.groupby("src").agg(n=("ret_12m", "size"), mean=("ret_12m", "mean"), median=("ret_12m", "median"),
                                   win_rate=("ret_12m", lambda s: (s > 0).mean()),
                                   beat_spy=("ret_12m", lambda s: (s > done.loc[s.index, "spy_12m"]).mean()),
                                   spy_mean=("spy_12m", "mean"), spmo_mean=("spmo_12m", "mean"))

    with db.change_note("SA picks with fixed 12-month hold"):
        db.insert("analysis_results", [{"analysis": "sa_picks_12m", "params": {
            "hold": "12 months from entry close, $1 per pick, no rebalancing"},
            "result": ap._clean({"summary": summ.to_dict("records"),
                                 "by_year": yr.reset_index().to_dict("records"),
                                 "per_pick": dist.reset_index().to_dict("records")})}])
    pd.set_option("display.width", 200)
    print(summ.round(3).to_string(index=False))
    print(yr.round(3))
    print(dist.round(3))
    print(done.sort_values("ret_12m")[["src", "list", "ticker", "picked", "ret_12m"]].iloc[[0, 1, 2, -3, -2, -1]])


if __name__ == "__main__":
    main()

"""All Seeking Alpha / Steven Cress picks vs SPMO, from January 2022.

The Alpha Picks-only study (alpha_picks_vs_spmo.py) starts 2022-07. This one
adds the "Top 10 Stocks for <year>" and H2 Top 10 lists (table `picks`), which
go back to 2022-01-19, and compares three portfolios with SPMO & co.:

  Top10   every annual / H2 list name, equal dollars at entry, held
          buy-and-hold until the next annual list is entered (rollover).
          Entry = close of the first trading day on/after publication
          (all lists were published before 16:00 ET).
  AlphaPicks  as in alpha_picks_vs_spmo.py.
  AllSA   Top10 lots + Alpha Picks lots in one book, equal dollars per lot.

Outputs data/steve_cress/sa_picks_vs_spmo_*.csv and an analysis_results row.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alpha_picks_prices as app  # noqa: E402
import alpha_picks_vs_spmo as ap  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

OUT = os.path.join(app.ROOT, "data", "steve_cress")
BENCH = app.BENCH
START = "2022-01-19"


def top10_lots(days):
    p = db.select("picks", {"source": "in.(Annual Top 10,H2 Top 10)",
                            "select": "source,list_id,published_date,published_time,symbol"})
    lists = {}
    for r in p:
        lists.setdefault((r["source"], r["list_id"], r["published_date"], r["published_time"]), []).append(r["symbol"])

    def entry(d, t):
        d = pd.Timestamp(d)
        if t and t >= "16:00":
            d += pd.Timedelta(days=1)
        return days[days >= d][0]

    meta = sorted(((entry(k[2], k[3]), k) for k in lists), key=lambda x: x[0])
    annual = [e for e, k in meta if k[0] == "Annual Top 10"]
    L = []
    for e, k in meta:
        nxt = [a for a in annual if a > e]
        exit_ = str(nxt[0].date()) if nxt else None
        for t in lists[k]:
            L.append({"ticker": t, "picked": str(e.date()), "closed": exit_, "w": 1.0, "list": k[1]})
    return L


def factor_reg(y, X):
    ok = y.notna() & X.SPY.notna() & X.SPMO.notna()
    y, X = y[ok], X[ok]
    Z = np.column_stack([np.ones(len(X)), X.SPY, X.SPMO - X.SPY])
    coef, *_ = np.linalg.lstsq(Z, y, rcond=None)
    res = y - Z @ coef
    se = np.sqrt(np.diag(res.var(ddof=3) * np.linalg.inv(Z.T @ Z)))
    return {"alpha_ann": coef[0] * 252, "t_alpha": coef[0] / se[0], "b_spy": coef[1],
            "b_mom": coef[2], "t_mom": coef[2] / se[2], "r2": 1 - res.var() / y.var(),
            "r2_spy_only": y.corr(X.SPY) ** 2}


def main():
    cur, clo = app.alpha_picks_lots()
    days0 = app.load(["SPY"], start="2021-12-01").index
    T = top10_lots(days0)
    tick = sorted({l["ticker"] for l in T} | {r["ticker"] for r in cur + clo} | set(BENCH))
    px = app.load(tick, start="2021-12-01")
    end = px.index[-2] if px.index[-1] >= pd.Timestamp.today().normalize() else px.index[-1]
    missing = sorted({l["ticker"] for l in T if px[l["ticker"]].loc[l["picked"]:].dropna().empty})
    if missing:
        print("no prices after entry for:", missing)

    A = ap.lots()
    ports = {
        "Top10": ap.nav(px, end, T, START, "Top10")[0],
        "AlphaPicks": ap.nav(px, end, A, "2022-07-01", "AlphaPicks")[0],
        "AllSA": ap.nav(px, end, T + A, START, "AllSA")[0],
    }
    bret = px[BENCH].loc[:end].pct_change(fill_method=None)
    D = pd.concat(list(ports.values()) + [bret], axis=1, sort=True).loc[ports["Top10"].index]
    D = D[D.index > START]

    rows, regs, years = [], [], []
    windows = {"full_2022-01": (START, None), "from_2022-07": ("2022-07-01", None),
               "2022H1": (START, "2022-06-30")}
    for y in range(2022, 2027):
        windows[str(y)] = (f"{y}-01-01", f"{y}-12-31")
    for wname, (a, b) in windows.items():
        X = D.loc[a:b]
        for p in ports:
            y = X[p].dropna()
            if len(y) < 40:
                continue
            Xb = X.loc[y.index]
            r = {"window": wname, "portfolio": p, "days": len(y), "ret": (1 + y).prod() - 1,
                 "SPMO_ret": (1 + Xb.SPMO).prod() - 1, "SPY_ret": (1 + Xb.SPY).prod() - 1}
            for bb in ["SPMO", "SPY", "MTUM", "XMMO", "IWM", "QQQ", "RSP"]:
                r[f"corr_{bb}"] = y.corr(Xb[bb])
            r["corr_excess_SPMO"] = (y - Xb.SPY).corr(Xb.SPMO - Xb.SPY)
            r["corr_excess_XMMO"] = (y - Xb.SPY).corr(Xb.XMMO - Xb.SPY)
            r["corr_weekly_SPMO"] = ((1 + y).resample("W-FRI").prod() - 1).corr(
                (1 + Xb.SPMO).resample("W-FRI").prod() - 1)
            r.update({f"reg_{k}": v for k, v in factor_reg(y, Xb).items()})
            rows.append(r)
    res = pd.DataFrame(rows)

    roll = pd.DataFrame({f"{p}_vs_SPMO": D[p].rolling(126).corr(D.SPMO) for p in ports})
    lvl = (1 + D.fillna(0)).cumprod()
    res.to_csv(os.path.join(OUT, "sa_picks_vs_spmo_windows.csv"), index=False, float_format="%.4f")
    pd.concat([lvl, roll.add_prefix("roll126_")], axis=1).to_csv(
        os.path.join(OUT, "sa_picks_vs_spmo_daily.csv"), float_format="%.6f")
    pd.DataFrame(T).to_csv(os.path.join(OUT, "sa_top10_lots.csv"), index=False)

    with db.change_note("SA picks (Top10 + Alpha Picks) vs SPMO correlation study from 2022-01"):
        db.insert("analysis_results", [{"analysis": "sa_picks_vs_spmo", "params": {
            "start": START, "top10": "equal $ per name, hold to next annual list entry",
            "alpha_picks": "equal $ per pick, trims split equally"},
            "result": ap._clean({"windows": res.to_dict("records")})}])

    pd.set_option("display.width", 250)
    cols = ["window", "portfolio", "days", "ret", "SPMO_ret", "SPY_ret", "corr_SPMO", "corr_SPY", "corr_MTUM",
            "corr_XMMO", "corr_IWM", "corr_excess_SPMO", "corr_weekly_SPMO", "reg_b_spy", "reg_b_mom",
            "reg_t_mom", "reg_alpha_ann", "reg_t_alpha", "reg_r2", "reg_r2_spy_only"]
    print(res[cols].round(2).to_string(index=False))
    print(roll.resample("QE").last().round(2).to_string())


if __name__ == "__main__":
    main()

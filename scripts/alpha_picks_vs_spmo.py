"""How closely does the Alpha Picks portfolio track SPMO (S&P 500 Momentum)?

1. Rebuild a daily Alpha Picks NAV from the picked/closed lists
   (data/steve_cress/alpha_picks_*.csv): every pick buys the same dollar
   amount at the pick-date close and is held until its closed date (exit at
   that close). A lot that SA closed in several steps (trims, e.g. POWL) is
   split into equal pieces, one per close row plus one if it is still held.
   Portfolio daily return = value-weighted return of lots held the day
   before (buy-and-hold weights, sale proceeds reinvested pro rata).
2. Compare its daily / weekly / monthly returns with SPMO and other ETFs:
   correlation, beta, R^2, rolling correlation, and a two-factor regression
   AP = a + b1*SPY + b2*(SPMO - SPY) to separate market beta from momentum.

Writes data/steve_cress/alpha_picks_vs_spmo*.csv and saves a summary in
analysis_results.
"""
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alpha_picks_prices as app  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

OUT = os.path.join(app.ROOT, "data", "steve_cress")
BENCH = app.BENCH


def lots():
    cur, clo = app.alpha_picks_lots()
    closes = defaultdict(list)
    for r in clo:
        closes[(r["ticker"], r["picked"])].append(r["closed"])
    held = {(r["ticker"], r["picked"]) for r in cur}
    out = []
    for key in set(closes) | held:
        exits = sorted(closes.get(key, [])) + ([None] if key in held else [])
        for e in exits:
            out.append({"ticker": key[0], "picked": key[1], "closed": e, "w": 1 / len(exits)})
    return out


def nav(px, end, L=None, start="2022-07-01", name="AlphaPicks"):
    """Daily return of an equal-dollar-per-lot buy-and-hold portfolio.

    L: lots {ticker, picked (entry date, enter at that close), closed (exit
    close, None=open), w (initial dollars)}; default: Alpha Picks lots."""
    px = px[px.index <= end]
    ret = px.pct_change(fill_method=None)
    days = px.index[px.index >= start]
    L = lots() if L is None else L
    val = pd.DataFrame(0.0, index=days, columns=range(len(L)))
    for i, l in enumerate(L):
        s = px[l["ticker"]].ffill()
        p0 = s[s.index >= l["picked"]]
        if p0.empty:
            continue
        stop = l["closed"] or str(days[-1].date())
        seg = s[(s.index >= p0.index[0]) & (s.index <= stop)]
        val.loc[seg.index, i] = l["w"] * seg / p0.iloc[0]
    # daily return: lots held at t-1 close, their value at t vs t-1
    held_prev = val.shift(1)
    grown = pd.DataFrame(index=days, columns=val.columns, dtype=float)
    for i, l in enumerate(L):
        r = ret[l["ticker"]].reindex(days).fillna(0.0)
        grown[i] = held_prev[i] * (1 + r)
    r = (grown.sum(axis=1) / held_prev.sum(axis=1) - 1).iloc[1:]
    weights = val.iloc[-1] / val.iloc[-1].sum()
    w = defaultdict(float)
    for i, l in enumerate(L):
        if l["closed"] is None:
            w[(l["ticker"], l["picked"])] += weights[i]
    return r.rename(name), w


def _clean(o):
    """JSON-safe copy: numpy -> float, NaN -> None."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (float, np.floating, np.integer)):
        return None if np.isnan(o) else float(o)
    return o


def stats(a, b):
    c = a.corr(b)
    beta = np.cov(a, b)[0, 1] / b.var()
    return c, beta, c * c


def main():
    cur, clo = app.alpha_picks_lots()
    tick = sorted({r["ticker"] for r in cur + clo} | set(BENCH))
    px = app.load(tick)
    end = px.index[-2] if px.index[-1] >= pd.Timestamp.today().normalize() else px.index[-1]
    ap, w = nav(px, end)

    # sanity check: model weights vs SA holding_pct (snapshot 2026-11-16)
    ap_chk, w_chk = nav(px, "2026-11-16")
    cmp = pd.DataFrame([{"ticker": r["ticker"], "picked": r["picked"], "sa_pct": float(r["holding_pct"]),
                         "model_pct": 100 * w_chk[(r["ticker"], r["picked"])]} for r in cur])
    wcorr = cmp.sa_pct.corr(cmp.model_pct)

    bret = px[BENCH].loc[:end].pct_change(fill_method=None).reindex(ap.index)
    D = pd.concat([ap, bret], axis=1).dropna()
    lvl = (1 + D).cumprod()
    W = lvl.resample("W-FRI").last().pct_change().dropna()
    M = lvl.resample("ME").last().pct_change().dropna()

    rows = []
    for freq, X in [("daily", D), ("weekly", W), ("monthly", M)]:
        for b in BENCH:
            c, beta, r2 = stats(X.AlphaPicks, X[b])
            ex = (X.AlphaPicks - X.SPY).corr(X[b] - X.SPY) if b != "SPY" else np.nan
            rows.append({"freq": freq, "bench": b, "n": len(X), "corr": c, "beta": beta, "r2": r2,
                         "corr_excess_vs_SPY": ex})
    corr = pd.DataFrame(rows)

    # two-factor regression: AP = a + b1*SPY + b2*(SPMO-SPY)
    reg = {}
    for freq, X in [("daily", D), ("weekly", W), ("monthly", M)]:
        Z = np.column_stack([np.ones(len(X)), X.SPY, X.SPMO - X.SPY])
        coef, *_ = np.linalg.lstsq(Z, X.AlphaPicks, rcond=None)
        res = X.AlphaPicks - Z @ coef
        s2 = res.var(ddof=3)
        se = np.sqrt(np.diag(s2 * np.linalg.inv(Z.T @ Z)))
        r2 = 1 - res.var() / X.AlphaPicks.var()
        ann = {"daily": 252, "weekly": 52, "monthly": 12}[freq]
        reg[freq] = {"alpha_ann": coef[0] * ann, "t_alpha": coef[0] / se[0], "b_spy": coef[1], "t_spy": coef[1] / se[1],
                     "b_mom": coef[2], "t_mom": coef[2] / se[2], "r2": r2,
                     "r2_spy_only": X.AlphaPicks.corr(X.SPY) ** 2}

    by_year = []
    for y, X in D.groupby(D.index.year):
        e = {"year": y, "days": len(X), "AP_ret": (1 + X.AlphaPicks).prod() - 1,
             "SPMO_ret": (1 + X.SPMO).prod() - 1, "SPY_ret": (1 + X.SPY).prod() - 1}
        for b in ["SPMO", "SPY", "MTUM", "IWM", "XMMO"]:
            e[f"corr_{b}"] = X.AlphaPicks.corr(X[b])
        e["corr_excess_SPMO"] = (X.AlphaPicks - X.SPY).corr(X.SPMO - X.SPY)
        by_year.append(e)
    by_year = pd.DataFrame(by_year)

    roll = pd.DataFrame({b: D.AlphaPicks.rolling(126).corr(D[b]) for b in ["SPMO", "SPY", "IWM", "XMMO"]})
    roll["excess_SPMO"] = (D.AlphaPicks - D.SPY).rolling(126).corr(D.SPMO - D.SPY)

    total = {k: float(v) for k, v in (lvl.iloc[-1] - 1).items()}
    yrs = len(D) / 252
    vol = (D.std() * np.sqrt(252)).to_dict()
    cagr = {k: (1 + v) ** (1 / yrs) - 1 for k, v in total.items()}
    dd = (lvl / lvl.cummax() - 1).min().to_dict()

    corr.to_csv(os.path.join(OUT, "alpha_picks_vs_spmo_corr.csv"), index=False, float_format="%.4f")
    by_year.to_csv(os.path.join(OUT, "alpha_picks_vs_spmo_by_year.csv"), index=False, float_format="%.4f")
    pd.concat([lvl, roll.add_prefix("roll126_corr_")], axis=1).to_csv(
        os.path.join(OUT, "alpha_picks_vs_spmo_daily.csv"), float_format="%.6f")
    cmp.to_csv(os.path.join(OUT, "alpha_picks_model_weights_check.csv"), index=False, float_format="%.3f")

    summary = {"period": [str(D.index[0].date()), str(D.index[-1].date())], "weight_check_corr": wcorr,
               "total_return": total, "cagr": cagr, "vol": vol, "max_dd": dd, "regression": reg,
               "corr": corr.to_dict("records"), "by_year": by_year.to_dict("records")}
    with db.change_note("alpha picks vs SPMO correlation study"):
        db.insert("analysis_results", [{"analysis": "alpha_picks_vs_spmo", "params": {"method": "equal-dollar per pick, buy-and-hold, trims split equally"}, "result": _clean(summary)}])

    pd.set_option("display.width", 200)
    print(f"period {summary['period']}  weight check corr(SA holding%, model%) = {wcorr:.3f}")
    print(pd.DataFrame({"total": total, "cagr": cagr, "vol": vol, "maxdd": dd}).round(3))
    print(corr.round(3).to_string(index=False))
    print(pd.DataFrame(reg).round(3))
    print(by_year.round(3).to_string(index=False))
    print(roll.dropna().describe().round(3))


if __name__ == "__main__":
    main()

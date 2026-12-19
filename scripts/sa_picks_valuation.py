"""Point-in-time valuation of every SA pick at the day before entry.

Statements: quarterly income + balance sheet from the `fundamentals` table
(statement income/balance, source fmp); tickers missing there are fetched
from FMP (/stable/income-statement, /stable/balance-sheet-statement) and
upserted, keyed on accepted_at so only filings public before the pick are used.
Market cap: FMP /stable/historical-market-capitalization (split-safe), last
value on/before the signal date.

Per pick: TTM P/E, P/S, EV/EBITDA, EV/Sales, TTM revenue growth, TTM net
income growth, latest-quarter revenue YoY, operating margin TTM vs its average
over the prior 12 quarters ("margin vs history", a cyclical-peak flag).
Non-USD reporters (most ADRs) are left out because statement currency does
not match the USD market cap.

Input:  data/steve_cress/sa_picks_12m_with_traits.csv (+ pending picks from
        sa_picks_12m_lots.csv). Output: data/steve_cress/sa_picks_valuation.csv
"""
import json
import os
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = os.path.join(ROOT, "data", "steve_cress")
FMP = "https://financialmodelingprep.com/stable"


def fmp(path):
    req = urllib.request.Request(f"{FMP}/{path}", headers={"apikey": "proxy-injected"})
    for a in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001
            if a == 3:
                return []
            time.sleep(2 ** a)


def statements(t, sid):
    """{'income': [...], 'balance': [...]} quarterly rows with accepted_at, DB first."""
    out = {}
    for st, ep in [("income", "income-statement"), ("balance", "balance-sheet-statement")]:
        rows = db.select("fundamentals", {"security_id": f"eq.{sid}", "statement": f"eq.{st}",
                                          "source": "eq.fmp", "select": "period_end,accepted_at,data"})
        if not rows:
            got = fmp(f"{ep}?symbol={t}&period=quarter&limit=48") or []
            recs = [{"security_id": sid, "statement": st, "period_end": x["date"],
                     "fiscal_period": f"{x.get('fiscalYear')}{x.get('period')}",
                     "accepted_at": (x.get("acceptedDate") or x.get("filingDate") or x["date"]) + "-05:00"
                     if len((x.get("acceptedDate") or "")) > 10 else (x.get("filingDate") or x["date"]) + "T16:00:00-05:00",
                     "data": x, "source": "fmp"} for x in got if x.get("date")]
            if recs:
                with db.change_note(f"SA picks valuation study: FMP quarterly {st} for {t}"):
                    db.upsert("fundamentals", recs, on_conflict="security_id,statement,period_end,accepted_at")
            rows = [{"period_end": r["period_end"], "accepted_at": r["accepted_at"], "data": r["data"]} for r in recs]
        out[st] = sorted(rows, key=lambda r: r["period_end"])
    return out


def mcap_series(t, start, end):
    js = fmp(f"historical-market-capitalization?symbol={t}&from={start}&to={end}") or []
    return pd.Series({pd.Timestamp(x["date"]): x["marketCap"] for x in js if x.get("marketCap")}).sort_index()


def snapshot(stm, mc, sig):
    known = lambda rows: [r for r in rows if pd.Timestamp(r["accepted_at"][:10]) <= sig]  # noqa: E731
    inc, bal = known(stm["income"]), known(stm["balance"])
    if len(inc) < 8 or not bal or mc.loc[:sig].empty:
        return None
    if inc[-1]["data"].get("reportedCurrency", "USD") != "USD":
        return {"non_usd": True}
    q = pd.DataFrame([r["data"] for r in inc])
    cap = mc.loc[:sig].iloc[-1]
    b = bal[-1]["data"]
    debt = b.get("totalDebt") or 0
    cash = b.get("cashAndShortTermInvestments") or b.get("cashAndCashEquivalents") or 0
    ev = cap + debt - cash
    ttm = q.tail(4)
    prev = q.iloc[-8:-4]
    rev, ni, ebitda, opi = (ttm[c].sum() for c in ["revenue", "netIncome", "ebitda", "operatingIncome"])
    rev0, ni0 = prev.revenue.sum(), prev.netIncome.sum()
    hist = q.iloc[-16:-4]
    hist_m = (hist.operatingIncome.sum() / hist.revenue.sum()) if len(hist) >= 8 and hist.revenue.sum() > 0 else np.nan
    return {"mcap_bn": cap / 1e9, "pe": cap / ni if ni > 0 else np.nan, "ps": cap / rev if rev > 0 else np.nan,
            "ev_sales": ev / rev if rev > 0 else np.nan, "ev_ebitda": ev / ebitda if ebitda > 0 else np.nan,
            "rev_g": rev / rev0 - 1 if rev0 > 0 else np.nan,
            "ni_g": ni / ni0 - 1 if ni0 > 0 and ni > 0 else np.nan,
            "rev_g_lastq": q.revenue.iloc[-1] / q.revenue.iloc[-5] - 1 if q.revenue.iloc[-5] > 0 else np.nan,
            "op_margin": opi / rev if rev > 0 else np.nan, "op_margin_hist": hist_m,
            "margin_vs_hist": (opi / rev - hist_m) if rev > 0 else np.nan,
            "neg_earnings": ni <= 0, "last_q": inc[-1]["period_end"]}


def main():
    done = pd.read_csv(os.path.join(D, "sa_picks_12m_with_traits.csv"))
    lots = pd.read_csv(os.path.join(D, "sa_picks_12m_lots.csv"))
    picks = lots.merge(done[["src", "ticker", "picked", "sector", "m12_1", "m12_1_pct", "off_52w_high", "ex_spy"]],
                       on=["src", "ticker", "picked"], how="left")
    ids = db.security_ids("US")
    rows = []
    for t, g in picks.groupby("ticker"):
        stm = statements(t, ids[t])
        mc = mcap_series(t, "2021-06-01", "2026-12-31")
        for _, p in g.iterrows():
            sig = pd.Timestamp(p.picked) - pd.Timedelta(days=1)
            s = snapshot(stm, mc, sig) or {"no_data": True}
            rows.append({**p.to_dict(), **s})
        print(f"  {t}: {len(stm['income'])} q, mcap {len(mc)}", file=sys.stderr)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(D, "sa_picks_valuation.csv"), index=False, float_format="%.4f")
    print(out[["pe", "ps", "ev_ebitda", "rev_g"]].describe().round(2))


if __name__ == "__main__":
    main()

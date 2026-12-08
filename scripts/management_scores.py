"""Management scorecard: what managers did with the money, and whether they own the stock.

Buffett judges managers by behaviour, most of which leaves numbers behind:

  incr_roic        return on the capital added over the window: change in after-tax operating
                   profit / change in invested capital (equity + debt - cash), 3-year averages at
                   both ends. Capital that was added should earn more than it costs.
  value_per_retained  Buffett's one-dollar test: market value created per dollar kept (net income
                   minus dividends minus net buybacks) over the window.
  buyback_timing   average price paid relative to the window's average price, weighted by the
                   dollars spent on buybacks (< 1: bought when cheap). Only with material buybacks.
  impairment_ratio goodwill impairments / acquisition spending over the window (SEC XBRL):
                   how much of what was bought was later written off.
  insider_pct      share of stock held by insiders (EODHD SharesStats)
  insider_net_buy  open-market insider buys minus sells over 3 years / market cap (EODHD
                   insider-transactions, Form 4 codes P and S; option exercises and grants ignored)

Other ways to misuse capital (added 2026-12), all over the same window:
  sbc_offset       stock comp / buyback dollars: buybacks that only soak up shares handed to staff
  share_cagr       yearly change in share count (> 0: dilution, e.g. issuing stock when cheap)
  debt_funded      part of dividends + buybacks not covered by free cash flow and matched by a
                   rise in debt, as a share of those payouts
  div_to_fcf_3y    dividends / free cash flow, last 3 years (> 1: dividend not earned)
  cash_hoard       cash + short-term investments / total assets, last 3 years, when less than
                   half of earnings went back to owners (general and cyclical branches only)
  invest_cut       fall in (R&D + capex) / revenue, last 3 years vs years 4-8 back, counted only
                   when the operating margin rose by 3 points or more at the same time

mgmt_skill is the average of the available 0-1 scores of the first six measures; each of the
later six that scores below 0.5 is a red flag (listed in red_flags) and takes 0.1 off:
mgmt_score = mgmt_skill - 0.1 x n_red_flags. It is reported next to the
Buffett score, not added to it: whether it predicts returns is for the backtest to show.

Usage: python scripts/management_scores.py SCRATCH [--insiders] [--min-quality 7]
  SCRATCH holds eodhd_cache/, backfill/eod/, backfill/fund/, sec_acq.json, sec_facts/.
  --insiders fetches EODHD insider transactions (10 credits each) for stocks with
  quality >= --min-quality. Writes data/buffett_screen/management.csv.
"""
import argparse
import datetime as dt
import glob
import gzip
import json
import math
import statistics as st
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seekingalpha_quant.data import sec_ids  # noqa: E402
from seekingalpha_quant.data.sec_facts import annual, by_year, concept  # noqa: E402
from seekingalpha_quant.scoring.buffett import ramp  # noqa: E402

OUT = ROOT / "data" / "buffett_screen"
YEARS = 10
TAX = 0.21


def z(x):
    try:
        v = float(x)
        return v if v == v else 0.0
    except (TypeError, ValueError):
        return 0.0


def prices(eod_dir, symbols):
    dset = ds.dataset(sorted(glob.glob(f"{eod_dir}/*.parquet")))
    want = [f"{s}.US" for s in symbols]
    t = dset.to_table(columns=["symbol", "date", "close", "adjusted_close"],
                      filter=ds.field("symbol").isin(want)).to_pandas()
    t["symbol"] = t["symbol"].str[:-3]
    t["date"] = pd.to_datetime(t["date"])
    return {s: g.sort_values("date").drop_duplicates("date").set_index("date") for s, g in t.groupby("symbol")}


def fiscal_window(px, end):
    """Prices in the fiscal year ending at `end`."""
    e = pd.Timestamp(end)
    return px[(px.index > e - pd.Timedelta(days=365)) & (px.index <= e)]


def capital_metrics(sym, rows, cf, px, acq, facts):
    rows = sorted(rows, key=lambda r: r["fiscal_end"], reverse=True)[:YEARS]
    out = {}
    if len(rows) < 6:
        return out
    ic = [z(r["equity"]) + z(r["total_debt"]) - z(r["cash_st"]) for r in rows]
    nopat = [z(r["operating_income"]) * (1 - TAX) for r in rows]
    n = min(3, len(rows) // 3)
    d_nopat = st.mean(nopat[:n]) - st.mean(nopat[-n:])
    d_ic = st.mean(ic[:n]) - st.mean(ic[-n:])
    if d_ic > 0:
        out["incr_roic"] = d_nopat / d_ic
    elif d_nopat > 0:
        out["incr_roic"] = math.inf          # grew profit while taking capital out
    # dollar test: market value created per dollar retained
    years = [r["fiscal_end"] for r in rows]
    ni = sum(z(r["net_income"]) for r in rows[:-1])
    div = sum(-z((cf.get(y) or {}).get("dividendsPaid")) for y in years[:-1])
    bb = sum(-z((cf.get(y) or {}).get("salePurchaseOfStock")) for y in years[:-1])
    retained = ni - abs(div) - max(bb, 0)
    if px is not None and len(px):
        # shares in the clean file are restated for later splits (Apple 1992: 13.7bn), so the
        # price must be too. adjusted_close also takes out dividends; use splits only: a split
        # shows up as a one-day jump of >= 20% in close / adjusted_close.
        f = (px["close"] / px["adjusted_close"]).replace([np.inf, -np.inf], np.nan).ffill()
        step = f / f.shift(1)
        jump = step.where((step > 1.2) | (step < 1 / 1.2), 1.0).fillna(1.0)
        split_px = px["close"] * jump[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)  # jump on a split day = 1/ratio

        def mcap(r):
            w = split_px[split_px.index <= pd.Timestamp(r["fiscal_end"])]
            return w.iloc[-1] * z(r["shares"]) if len(w) and z(r["shares"]) > 0 else None
        m1, m0 = mcap(rows[0]), mcap(rows[-1])
        # the test says little when almost everything was paid out: a tiny denominator turns
        # ordinary price moves into +600x / -90x. Require retained >= 10% of earnings.
        if m1 and m0 and retained > 0 and retained >= 0.10 * ni:
            out["value_per_retained"] = (m1 - m0) / retained
        # buyback timing: price paid vs the window's average (adjusted prices, so splits don't matter)
        allp = px[(px.index > pd.Timestamp(years[-1])) & (px.index <= pd.Timestamp(years[0]))]["adjusted_close"]
        spent, wsum = 0.0, 0.0
        for y in years[:-1]:
            b = -z((cf.get(y) or {}).get("salePurchaseOfStock"))
            w = fiscal_window(px, y)["adjusted_close"]
            if b > 0 and len(w) and len(allp):
                spent += b
                wsum += b * (w.mean() / allp.mean())
        out["buyback_spent"] = spent
        if spent > 0:
            out["buyback_timing"] = wsum / spent
        if m1:
            out["buyback_to_mcap"] = spent / m1
            out["mcap_fy"] = m1
    # acquisitions vs later write-offs
    imp = by_year(annual(facts, ["GoodwillImpairmentLoss", "GoodwillAndIntangibleAssetImpairment"])) if facts else {}
    y0 = int(years[-1][:4])
    out["impairments"] = sum(v for y, v in imp.items() if y > y0)
    out["acquisitions"] = acq
    if acq and acq > 0:
        out["impairment_ratio"] = out["impairments"] / acq
    return out


def allocation_metrics(rows, cf, inc, branch):
    """Bad-allocation checks 2, 3, 6, 7, 9, 10 (see module docstring)."""
    rows = sorted(rows, key=lambda r: r["fiscal_end"], reverse=True)[:YEARS]
    out = {}
    if len(rows) < 6:
        return out
    yrs = [r["fiscal_end"] for r in rows]
    c = lambda y, k: z((cf.get(y) or {}).get(k))
    div = [abs(c(y, "dividendsPaid")) for y in yrs]
    bb = [max(-c(y, "salePurchaseOfStock"), 0.0) for y in yrs]
    sbc = [max(z(r["sbc"]), 0.0) for r in rows]           # negative vendor SBC is noise
    fcf = [z(r["operating_cf"]) - abs(z(r["capex"])) for r in rows]
    ni = [z(r["net_income"]) for r in rows]
    if sum(bb) > 0:
        out["sbc_offset"] = sum(sbc) / sum(bb)
    # 2-year averages at both ends: vendor share counts have one-year glitches
    sh = [z(r["shares"]) for r in rows]
    s1, s0 = st.mean(sh[:2]), st.mean(sh[-2:])
    if s1 > 0 and s0 > 0 and min(sh[:2] + sh[-2:]) > 0:
        out["share_cagr"] = max(min((s1 / s0) ** (1 / (len(rows) - 2)) - 1, 0.5), -0.5)
    pay = sum(div) + sum(bb)
    if pay > 0:
        excess = pay - sum(fcf)
        debt_rise = z(rows[0]["total_debt"]) - z(rows[-1]["total_debt"])
        out["debt_funded"] = min(max(min(excess, debt_rise), 0.0) / pay, 1.0)
    if sum(div[:3]) > 0:
        f3 = sum(fcf[:3])
        out["div_to_fcf_3y"] = sum(div[:3]) / f3 if f3 > 0 else 9.99
    if branch in ("general", "cyclical"):
        ta = [z(r["total_assets"]) for r in rows[:3]]
        if min(ta) > 0:
            share = st.mean(z(r["cash_st"]) / t for r, t in zip(rows[:3], ta))
            payout = pay / sum(ni) if sum(ni) > 0 else 1.0
            out["cash_share"] = share
            out["cash_hoard"] = share if payout < 0.5 else 0.0
    rev = [z(r["revenue"]) for r in rows]
    rd = [z((inc.get(y) or {}).get("researchDevelopment")) for y in yrs]
    inv = [(abs(z(r["capex"])) + d) / v if v > 0 else None for r, d, v in zip(rows, rd, rev)]
    om = [z(r["operating_income"]) / v if v > 0 else None for r, v in zip(rows, rev)]
    recent, prior = [x for x in inv[:3] if x is not None], [x for x in inv[3:8] if x is not None]
    om_r, om_p = [x for x in om[:3] if x is not None], [x for x in om[3:8] if x is not None]
    if recent and prior and om_r and om_p and st.mean(prior) > 0.01:
        cut = 1 - st.mean(recent) / st.mean(prior)
        out["invest_cut_raw"] = cut
        out["invest_cut"] = cut if st.mean(om_r) - st.mean(om_p) >= 0.03 else 0.0
    return out


def insider_trades(sym, cache):
    p = Path(cache) / f"{sym}.json"
    if not p.exists():
        frm = (dt.date.today() - dt.timedelta(days=3 * 365)).isoformat()
        r = requests.get("https://eodhd.com/api/insider-transactions",
                         params={"code": f"{sym}.US", "from": frm, "limit": 1000, "fmt": "json"}, timeout=60)
        if r.status_code != 200:
            return None
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(r.text)
    try:
        return json.loads(p.read_text())
    except json.JSONDecodeError:
        return None


def insider_metrics(trades, mcap):
    if trades is None:
        return {}
    buy = sum(z(t.get("transactionAmount")) * z(t.get("transactionPrice")) for t in trades if t.get("transactionCode") == "P")
    sell = sum(z(t.get("transactionAmount")) * z(t.get("transactionPrice")) for t in trades if t.get("transactionCode") == "S")
    buyers = {t.get("ownerCik") for t in trades if t.get("transactionCode") == "P"}
    out = {"insider_buy_3y": buy, "insider_sell_3y": sell, "insider_buyers_3y": len(buyers)}
    if mcap:
        out["insider_net_buy"] = (buy - sell) / mcap
    return out


def score(m):
    comp = {}
    if "incr_roic" in m:
        comp["s_incr_roic"] = ramp(m["incr_roic"], 0.05, 0.20)
    if "value_per_retained" in m:
        comp["s_value_per_retained"] = ramp(m["value_per_retained"], 0.5, 1.5)
    if m.get("buyback_timing") is not None and m.get("buyback_to_mcap", 0) >= 0.02:
        comp["s_buyback_timing"] = ramp(m["buyback_timing"], 1.15, 0.90)
    if m.get("acquisitions") and m.get("mcap_fy") and m["acquisitions"] >= 0.02 * m["mcap_fy"]:
        comp["s_acquisitions"] = ramp(m.get("impairment_ratio", 0), 0.5, 0.1)
    if m.get("insider_pct") is not None:
        comp["s_insider_pct"] = ramp(m["insider_pct"], 1.0, 10.0)
    if m.get("insider_net_buy") is not None:
        comp["s_insider_trades"] = ramp(m["insider_net_buy"], -0.005, 0.002)
    if m.get("sbc_offset") is not None and m.get("buyback_to_mcap", 0) >= 0.02:
        comp["s_sbc_offset"] = ramp(m["sbc_offset"], 0.8, 0.3)
    if m.get("share_cagr") is not None:
        comp["s_dilution"] = ramp(m["share_cagr"], 0.05, 0.005)
    if m.get("debt_funded") is not None:
        comp["s_debt_funded"] = ramp(m["debt_funded"], 0.4, 0.05)
    if m.get("div_to_fcf_3y") is not None:
        comp["s_dividend_cover"] = ramp(m["div_to_fcf_3y"], 1.2, 0.8)
    if m.get("cash_hoard") is not None:
        comp["s_cash_hoard"] = ramp(m["cash_hoard"], 0.5, 0.25)
    if m.get("invest_cut") is not None:
        comp["s_invest_cut"] = ramp(m["invest_cut"], 0.4, 0.15)
    flags = {"s_sbc_offset": "buybacks_offset_sbc", "s_dilution": "dilution",
             "s_debt_funded": "debt_funded_payouts", "s_dividend_cover": "dividend_not_covered",
             "s_cash_hoard": "cash_hoard", "s_invest_cut": "investment_cut"}
    skill = [v for k, v in comp.items() if k not in flags]
    red = [flags[k] for k in flags if k in comp and comp[k] < 0.5]
    # most companies pass the red-flag checks: averaging them in would bunch every score near
    # the top, so they subtract 0.1 each from the average of the skill components instead
    base = st.mean(skill) if skill else None
    comp["mgmt_skill"] = round(base, 3) if base is not None else None
    comp["red_flags"] = ",".join(red)
    comp["n_red_flags"] = len(red)
    comp["mgmt_score"] = round(max(base - 0.1 * len(red), 0.0), 3) if base is not None else None
    comp["mgmt_components"] = len(skill)
    return comp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scratch")
    ap.add_argument("--insiders", action="store_true")
    ap.add_argument("--min-quality", type=float, default=7.0)
    a = ap.parse_args()
    S = Path(a.scratch)
    res = pd.read_csv(OUT / "results.csv", low_memory=False)
    res = res[res["status"] == "ok"]
    clean = pd.read_parquet(ROOT / "data" / "clean" / "clean_yearly.parquet")
    clean = clean.astype(object).where(clean.notna(), None)
    rows_by = {s: g.to_dict("records") for s, g in clean.groupby("symbol")}
    sec_acq = json.loads((S / "sec_acq.json").read_text()) if (S / "sec_acq.json").exists() else {}
    tmap = sec_ids.ticker_map(S / "fdic" / "sec_ids")
    syms = res["symbol"].tolist()
    print(f"{len(syms)} scored stocks; loading prices", flush=True)
    px = prices(S / "backfill" / "eod", syms)
    out = []
    t0 = time.time()
    for i, r in enumerate(res.itertuples(), 1):
        sym = r.symbol
        p = S / "eodhd_cache" / f"{sym}.json.gz"
        e = json.loads(gzip.decompress(p.read_bytes())) if p.exists() else {}
        cf = (e.get("yearly") or {}).get("Cash_Flow") or {}
        cik = tmap.get(sym) or (int(r.cik) if r.cik == r.cik else None)
        facts = {}
        if cik:   # goodwill write-offs (two tags; companyconcept keeps the download small)
            for tag in ("GoodwillImpairmentLoss", "GoodwillAndIntangibleAssetImpairment"):
                facts.update(concept(cik, tag, S / "sec_concepts_mgmt"))
        acq = None
        sa = sec_acq.get(str(int(cik)).zfill(10)) if cik else None
        if sa and sa.get("by_end"):
            rows = sorted(rows_by.get(sym, []), key=lambda x: x["fiscal_end"], reverse=True)[:YEARS]
            e0 = rows[-1]["fiscal_end"] if rows else "0000"
            acq = sum(float(v) for e, v in sa["by_end"].items() if e > e0)
        m = {"symbol": sym, "name": r.name, "branch": r.branch, "total_score": r.total_score,
             "quality_score": r.quality_score}
        m.update(capital_metrics(sym, rows_by.get(sym, []), cf, px.get(sym), acq, facts))
        inc = (e.get("yearly") or {}).get("Income_Statement") or {}
        m.update(allocation_metrics(rows_by.get(sym, []), cf, inc, r.branch))
        f = S / "backfill" / "fund" / f"{sym}.US.json.gz"
        if f.exists():
            ss = json.loads(gzip.decompress(f.read_bytes())).get("SharesStats") or {}
            if ss.get("PercentInsiders") is not None:
                m["insider_pct"] = float(ss["PercentInsiders"])
        if a.insiders and r.quality_score >= a.min_quality:
            m.update(insider_metrics(insider_trades(sym, S / "insider_tx"), m.get("mcap_fy") or r.market_cap))
        m.update(score(m))
        out.append(m)
        if i % 500 == 0:
            print(f"{i}/{len(res)} in {time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(out).sort_values("total_score", ascending=False)
    df.to_csv(OUT / "management.csv", index=False)
    print(f"wrote {len(df)} rows; with mgmt_score: {df['mgmt_score'].notna().sum()}")


if __name__ == "__main__":
    main()

"""Why do five US semiconductor ETFs (SMH, SOXX, PSI, XSD, FTXL) return so differently?

Three questions:
  1. How each index selects and weights stocks (rules table, hand-written from index-provider sources).
  2. What characteristics the resulting portfolios have (size, concentration, sub-industry mix, ADR share,
     valuation, growth, profitability, momentum, volatility) at the start and end of 2026.
  3. What return and risk those characteristics bring: 2026 return attribution by stock and sub-industry,
     approximate 2023/2024 attribution for the cap-weighted pair (SMH vs SOXX), long-history
     risk/return (2012-2026 and the common window since FTXL's launch), drawdown capture, rolling
     correlation / tracking error and a factor regression.

Data: EODHD (prices, ETF holdings as of 2026-12-30, share counts) cached in --cache; clean fundamentals
us/fundamentals/clean_yearly.parquet from Supabase Storage. Nothing is written to Supabase.

Weights at the start of 2026 are not published in our data, so they are reconstructed two ways:
  rules     quarterly rebalanced simulation of each index's weighting rule over the members held on
            2026-12-30 (SMH: cap weight, 20% / 4.5% / 50% capping; SOXX: top-5 8%, rest 4%, ADRs <= 10%;
            PSI: 8 largest 5% each, other 22 share 60%; XSD: equal weight; FTXL: factor weights unknown,
            so its 2026-12-30 weights are held fixed and reset quarterly).
  backcast  buy-and-hold back-cast of the 2026-12-30 weights: w_start ~ w_end / (1 + r_2026).
Both miss names that left an index during 2026; the gap to the actual ETF return shows how much that matters.

Usage: python scripts/semis_etf_compare.py [--cache DIR]
"""
import argparse
import io
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "semis_etf_compare"
ETFS = ["SMH", "SOXX", "PSI", "XSD", "FTXL"]
OTHER = ["SPY", "QQQ", "IWM", "MTUM", "RSP", "BIL"]
FX = {"TWD": "USDTWD.FOREX", "EUR": "USDEUR.FOREX", "KRW": "USDKRW.FOREX"}
# EODHD maps some holdings to the SPAC ticker that a company merged into (by CUSIP); use the live ticker.
TICKER_FIX = {"DMYI.US": "IONQ.US", "LOKB.US": "NVTS.US", "TSEM.TA": "TSEM.US"}
DROP = {"AGPXX.US"}  # money-market sweep
FOREIGN = {"TSM", "ASML", "ASX", "STM", "UMC", "ARM", "SKHY", "TSEM"}  # non-US issuers (ADRs / foreign ordinaries)
ADRS = FOREIGN - {"TSEM"}  # Tower trades as ordinary shares on Nasdaq

GROUP = {}
for g, names in {
    "NVDA": ["NVDA"],
    "AVGO": ["AVGO"],
    "TSM": ["TSM"],
    "CPU/GPU/accelerators (AMD, INTC, ARM, CBRS)": ["AMD", "INTC", "ARM", "CBRS"],
    "Memory (MU, SK hynix, RMBS, PENG)": ["MU", "SKHY", "RMBS", "PENG"],
    "Equipment & materials": ["ASML", "AMAT", "LRCX", "KLAC", "TER", "ENTG", "MKSI", "ACLS", "ACMR", "AEIS",
                              "COHU", "FORM", "KLIC", "ONTO", "UCTT", "PLAB", "AXTI"],
    "Analog / power / MCU": ["TXN", "ADI", "MCHP", "ON", "NXPI", "MPWR", "STM", "ALGM", "POWI", "DIOD", "VSH",
                             "AOSL", "NVEC", "INDI", "WOLF", "NVTS"],
    "Networking / connectivity (MRVL, ALAB, CRDO, ...)": ["MRVL", "ALAB", "CRDO", "MTSI", "SMTC", "COHR"],
    "Mobile / RF / edge (QCOM, SWKS, SLAB, ...)": ["QCOM", "SWKS", "SLAB", "SYNA", "CRUS", "MXL", "PI", "SITM",
                                                   "CEVA", "AMBA", "AMBQ", "LSCC"],
    "Foundry / packaging ex-TSM": ["UMC", "TSEM", "AMKR", "ASX"],
    "EDA / IP": ["CDNS", "SNPS", "ADEA"],
    "Other (solar, quantum, display, distribution)": ["FSLR", "RGTI", "IONQ", "OLED", "KOPN", "AVT"],
}.items():
    for n in names:
        GROUP[n] = g

RULES = [
    dict(etf="SMH", issuer="VanEck", index="MVIS US Listed Semiconductor 25 (MarketVector)", expense_ratio=0.0035,
         universe="US-listed semiconductor companies incl. foreign ADRs (TSM, ASML, SK hynix); >=50% revenue "
                  "from semiconductors / semi equipment; liquidity floors (approx. $1m 3-month ADV, 250k "
                  "shares a month)",
         n_names="25", selection="25 largest by (free-float) market cap among eligible",
         weighting="free-float market cap; single name <= 20%; names above 4.5% together <= 50%, the rest "
                   "capped at 4.5%",
         factors="none (pure size)", rebalance="semi-annual review Mar/Sep, quarterly rebalance",
         consequence="most concentrated: NVDA/TSM/AVGO ~1/3 of fund; full ADR exposure",
         sources="marketvector.com index page; Nasdaq 'SOX Research Highlights' (2021) comparison table"),
    dict(etf="SOXX", issuer="iShares", index="NYSE Semiconductor Index (ICE; PHLX SOX until 2021)",
         expense_ratio=0.0033,
         universe="US-listed semiconductor companies (ICE classification), ADRs allowed but capped",
         n_names="30", selection="30 largest by float market cap",
         weighting="modified float cap: top 5 <= 8% each, others <= 4%; ADRs together <= 10%",
         factors="none (size, with flat caps)",
         rebalance="quarterly; ICE notice of 2026-11-04: semi-annual reconstitution from 2026-12-21, "
                   "proposal to drop the 10% ADR cap rejected",
         consequence="caps flatten the top: NVDA ~8% vs ~20% in SMH; TSM/ASML small (ADR cap); "
                     "more weight in #6-#30 (AMD, MU, INTC, analog)",
         sources="Nasdaq 'SOX Research Highlights' (2021); ICE ICESEMI methodology update 2026-11-04"),
    dict(etf="PSI", issuer="Invesco", index="Dynamic Semiconductor Intellidex (ICE)", expense_ratio=0.0057,
         universe="US semiconductor companies (US listed, no ADRs in holdings)",
         n_names="30", selection="ranked on a multi-factor 'investment merit' score: price momentum, earnings "
                                 "momentum, quality, management action, value",
         weighting="tiered equal weight: 8 largest selected names 5% each (40%), other 22 share 60% "
                   "(~2.73% each) - confirmed by 2026-12-30 holdings",
         factors="momentum, earnings revisions, quality, value",
         rebalance="quarterly reconstitution and rebalance (Feb/May/Aug/Nov)",
         consequence="no single-name concentration, mid/small tilt, high turnover, momentum chasing",
         sources="Invesco fund description (via etf.pionline.com, Seeking Alpha); ICE Intellidex methodology "
                 "(DZE section)"),
    dict(etf="XSD", issuer="State Street SPDR", index="S&P Semiconductors Select Industry Index",
         expense_ratio=0.0035,
         universe="S&P Total Market Index stocks in GICS sub-industry Semiconductors (not Semiconductor "
                  "Equipment), US companies; float-cap and liquidity (FALR) screens",
         n_names="~40-45 (44 on 2026-12-30)", selection="all eligible names passing size/liquidity screens",
         weighting="modified equal weight (equal weight, with liquidity-based caps for illiquid names)",
         factors="none, but equal weight = strong small-cap tilt",
         rebalance="quarterly rebalance (Mar/Jun/Sep/Dec)",
         consequence="no equipment (no AMAT/LRCX/KLAC/ASML), no ADRs, NVDA ~2.6%; small caps "
                     "and story stocks (quantum: IONQ, RGTI; FSLR) get the same weight as NVDA",
         sources="S&P Select Industry Indices methodology; S&P announcement 2026-12-11 on Select Industry "
                 "weighting constraints; XSD product page"),
    dict(etf="FTXL", issuer="First Trust", index="Nasdaq US Smart Semiconductor Index", expense_ratio=0.0060,
         universe="semiconductor stocks in the Nasdaq US Benchmark Index (incl. equipment)",
         n_names="30 most liquid (37 holdings on 2026-12-30)",
         selection="30 most liquid by trading value",
         weighting="combined score of three factors - low volatility (trailing 1y), value, growth - sets weights",
         factors="low volatility, value, growth",
         rebalance="quarterly (value data as of prior quarter-end)",
         consequence="overweights cheap / low-vol large caps (QCOM, MU, INTC, NXPI, ON); NVDA only ~5-6%",
         sources="Nasdaq index page NQSSSE; Nasdaq US Smart Sector family methodology"),
]


# ---------------------------------------------------------------- data
def eod(sym, cache):
    f = Path(cache) / "eod" / f"{sym}.json"
    if not f.exists():
        r = requests.get(f"https://eodhd.com/api/eod/{sym}", params={"fmt": "json", "from": "2005-01-01"},
                         timeout=120, verify=os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt"))
        r.raise_for_status()
        f.write_text(r.text)
    d = pd.DataFrame(json.loads(f.read_text()))
    if d.empty:
        return pd.Series(dtype=float)
    return pd.Series(d.adjusted_close.values, index=pd.to_datetime(d.date))


def fund(sym, cache):
    f = Path(cache) / "fund" / f"{sym}.json"
    if not f.exists():
        r = requests.get(f"https://eodhd.com/api/fundamentals/{sym}", params={"fmt": "json"}, timeout=120,
                         verify=os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt"))
        r.raise_for_status()
        d = r.json()
        if sym.split(".")[0] not in ETFS:
            d = {k: d.get(k) for k in ["General", "Highlights", "Valuation", "SharesStats", "Technicals"]}
        f.write_text(json.dumps(d))
    return json.loads(f.read_text())


def holdings(cache):
    rows = []
    for e in ETFS:
        d = fund(f"{e}.US", cache)
        for k, v in d["ETF_Data"]["Holdings"].items():
            if k in DROP:
                continue
            sym = TICKER_FIX.get(k, k)
            rows.append(dict(etf=e, symbol=sym.split(".")[0], eodhd_holding=k, name=v["Name"],
                             weight=v["Assets_%"] / 100))
    h = pd.DataFrame(rows)
    h["weight"] = h.weight / h.groupby("etf").weight.transform("sum")
    h["group"] = h.symbol.map(GROUP).fillna("Other (solar, quantum, display, distribution)")
    h["foreign"] = h.symbol.isin(FOREIGN)
    return h


# ---------------------------------------------------------------- weighting rules
def cap_redistribute(w, cap):
    """Cap weights at `cap` (scalar or Series), redistribute the excess pro rata to uncapped names."""
    w = w / w.sum()
    cap = pd.Series(cap, index=w.index) if np.isscalar(cap) else cap.reindex(w.index)
    for _ in range(100):
        over = w > cap + 1e-12
        if not over.any():
            break
        excess = (w[over] - cap[over]).sum()
        w[over] = cap[over]
        free = ~over & (w < cap - 1e-12)
        w[free] += excess * w[free] / w[free].sum()
    return w


def w_smh(mcap):
    """MVIS capping as we read it: names whose market-cap weight is above 4.5% are scaled pro rata so that
    together they are 50%, then capped at 20%; the rest share the remainder pro rata, capped at 4.5%.
    Checked on the Dec-2026 rebalance (half-L1 gap ~9pp vs the 2026-12-30 holdings) and gives NVDA 20%,
    TSM ~10%, AVGO ~11% at the start of 2026."""
    w = (mcap / mcap.sum()).sort_values(ascending=False).astype(float)
    big = w[w > 0.045].index
    small = w.index.difference(big)
    if w[big].sum() > 0.5:
        w[big] *= 0.5 / w[big].sum()
    w[big] = w[big].clip(upper=0.20)
    rest = 1 - w[big].sum()
    if 0.045 * len(small) >= rest:
        w[small] = cap_redistribute(w[small] / w[small].sum(), 0.045 / rest) * rest
    else:
        w[small] = 0.045
    return w / w.sum()


def w_soxx(mcap, foreign, c5=0.08, c=0.04, adr_cap=0.10):
    """ICE Semiconductor as we read it: 5 largest non-ADR names <= 8%, all others <= 4%, ADRs together <= 10%.
    Calibrated on the Dec-2026 rebalance (~9pp half-L1 gap vs 2026-12-30 holdings; a 10% top cap fits worse)."""
    m = mcap.sort_values(ascending=False).astype(float)
    adr = m.index[m.index.isin(foreign)]
    dom = m.index.difference(adr)
    cap = pd.Series(c, index=m.index)
    cap[m[dom].sort_values(ascending=False).index[:5]] = c5
    w = cap_redistribute(m.copy(), cap)
    if w[adr].sum() > adr_cap:
        w[adr] = w[adr] * adr_cap / w[adr].sum()
        w[dom] = cap_redistribute(w[dom].copy() / w[dom].sum(), cap[dom] / (1 - adr_cap)) * (1 - adr_cap)
    return w / w.sum()


def w_psi(mcap):
    m = mcap.sort_values(ascending=False)
    w = pd.Series(0.60 / max(len(m) - 8, 1), index=m.index)
    w.iloc[:8] = 0.05
    return w / w.sum()


def w_xsd(mcap):
    return pd.Series(1 / len(mcap), index=mcap.index)


def third_friday(y, m):
    d = pd.Timestamp(y, m, 15)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7)


def rebalance_dates(start, end, months):
    out = [pd.Timestamp(start)]
    for y in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        for m in months:
            d = third_friday(y, m)
            if pd.Timestamp(start) < d < pd.Timestamp(end):
                out.append(d)
    return sorted(out)


def simulate(px, members, weight_fn, start, end, months, mcap_now):
    """Quarterly-rebalanced portfolio. Returns (portfolio return, linked contributions, start weights,
    weights by rebalance)."""
    p = px.loc[:end]
    dates = rebalance_dates(start, end, months)
    total, contrib, wlog = 1.0, pd.Series(0.0, index=members), {}
    for i, d0 in enumerate(dates):
        d1 = dates[i + 1] if i + 1 < len(dates) else pd.Timestamp(end)
        p0 = p.loc[:d0].ffill().iloc[-1]
        p1 = p.loc[:d1].ffill().iloc[-1]
        live = [s for s in members if s in p.columns and pd.notna(p0.get(s)) and
                p[s].loc[:d0].notna().sum() > 5]
        mcap = (mcap_now[live] * p0[live] / px[live].ffill().iloc[-1]).dropna()
        w = weight_fn(mcap)
        wlog[d0] = w
        r = (p1[w.index] / p0[w.index] - 1).fillna(0)
        contrib[w.index] += w * r * total
        total *= 1 + (w * r).sum()
    return total - 1, contrib, wlog[dates[0]], wlog


def mcaps(syms, cache):
    out = {}
    for s in syms:
        try:
            d = fund(f"{s}.US", cache)
        except Exception:  # noqa: BLE001
            continue
        mc = (d.get("Highlights") or {}).get("MarketCapitalization")
        if mc:
            out[s] = float(mc)
    return pd.Series(out)


# ---------------------------------------------------------------- characteristics
def characteristics(w, asof, px, mcap_now, fy, fx):
    """Weighted characteristics of portfolio w (Series symbol -> weight) as of `asof`."""
    w = w[w > 0] / w[w > 0].sum()
    p = px.loc[:asof].ffill()
    last = p.iloc[-1]
    mc = (mcap_now * last / px.ffill().iloc[-1]).reindex(w.index)
    ret = px.loc[:asof].pct_change(fill_method=None)
    soxx = ret["SOXX"].iloc[-252:]
    rows = {}
    for s in w.index:
        r = ret[s].iloc[-252:].dropna() if s in ret else pd.Series(dtype=float)
        mom = (p[s].iloc[-22] / p[s].iloc[-253] - 1) if s in p and p[s].iloc[-253:].notna().all() else np.nan
        beta = r.cov(soxx.reindex(r.index)) / soxx.reindex(r.index).var() if len(r) > 120 else np.nan
        f = fy[(fy.symbol == s) & (fy.filing_date <= asof)].sort_values("fiscal_end")
        g = gm = om = roe = ep = sp = np.nan
        if len(f) and pd.notna(mc.get(s)):
            a = f.iloc[-1]
            rate = 1.0 if a.currency == "USD" else fx.get(a.currency, pd.Series(dtype=float)).loc[:asof].iloc[-1] \
                if a.currency in fx else np.nan
            if len(f) > 1 and f.iloc[-2].revenue and f.iloc[-2].revenue > 0:
                g = a.revenue / f.iloc[-2].revenue - 1
            if a.revenue and a.revenue > 0:
                gm, om = a.gross_profit / a.revenue, a.operating_income / a.revenue
                sp = a.revenue / rate / mc[s]
            if a.equity and a.equity > 0:
                roe = a.net_income / a.equity
            ep = a.net_income / rate / mc[s]
        rows[s] = dict(mcap=mc.get(s), mom12_1=mom, vol1y=r.std() * np.sqrt(252) if len(r) > 120 else np.nan,
                       beta_soxx=beta, rev_growth=g, gross_margin=gm, op_margin=om, roe=roe, ey=ep, sy=sp)
    x = pd.DataFrame(rows).T.astype(float)

    def wavg(col, clip=None):
        v = x[col].clip(*clip) if clip else x[col]
        ok = v.notna()
        return (w[ok] * v[ok]).sum() / w[ok].sum() if ok.any() else np.nan

    mcs = x.mcap.sort_values()
    cw = w.reindex(mcs.index).cumsum()
    out = dict(
        n_names=len(w), eff_n=1 / (w ** 2).sum(), top1=w.max(), top3=w.nlargest(3).sum(), top5=w.nlargest(5).sum(),
        wavg_mcap_bn=wavg("mcap") / 1e9, wmedian_mcap_bn=mcs[cw >= 0.5].iloc[0] / 1e9 if len(mcs) else np.nan,
        mega_200bn=w[x.mcap >= 200e9].sum(), large_10_200bn=w[(x.mcap >= 10e9) & (x.mcap < 200e9)].sum(),
        mid_2_10bn=w[(x.mcap >= 2e9) & (x.mcap < 10e9)].sum(), small_lt2bn=w[x.mcap < 2e9].sum(),
        foreign_adr=w[w.index.isin(FOREIGN)].sum(),
        pe_harmonic=1 / wavg("ey") if wavg("ey") > 0 else np.nan,
        ps_harmonic=1 / wavg("sy") if wavg("sy") > 0 else np.nan,
        rev_growth=wavg("rev_growth", (-0.5, 2.0)), gross_margin=wavg("gross_margin", (-1, 1)),
        op_margin=wavg("op_margin", (-1, 1)), roe=wavg("roe", (-1, 1.5)),
        mom12_1=wavg("mom12_1"), vol1y=wavg("vol1y"), beta_soxx=wavg("beta_soxx"),
        coverage_fund=w[x.ey.notna()].sum(),
    )
    for g in sorted(set(GROUP.values())):
        out["grp: " + g] = w[[GROUP.get(s) == g for s in w.index]].sum()
    return out, x


# ---------------------------------------------------------------- risk / return
def max_dd(r):
    c = (1 + r).cumprod()
    return (c / c.cummax() - 1).min()


def risk_table(px, start, end, etfs):
    d = px.loc[start:end, etfs + ["SOXX", "QQQ", "BIL"]].dropna()
    d = d.loc[:, ~d.columns.duplicated()]
    r = d.pct_change().dropna()
    m = d.resample("ME").last().pct_change().dropna()
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    rf = (d.BIL.iloc[-1] / d.BIL.iloc[0]) ** (1 / yrs) - 1
    rows = []
    for e in etfs:
        ann = (d[e].iloc[-1] / d[e].iloc[0]) ** (1 / yrs) - 1
        vol = r[e].std() * np.sqrt(252)
        up, dn = m.SOXX > 0, m.SOXX < 0
        rows.append(dict(
            etf=e, start=d.index[0].date(), end=d.index[-1].date(), ann_return=ann, ann_vol=vol,
            sharpe=(ann - rf) / vol, max_drawdown=max_dd(r[e]),
            beta_soxx=r[e].cov(r.SOXX) / r.SOXX.var(), beta_qqq=r[e].cov(r.QQQ) / r.QQQ.var(),
            corr_soxx=r[e].corr(r.SOXX),
            te_vs_soxx=(r[e] - r.SOXX).std() * np.sqrt(252),
            upside_capture=m.loc[up, e].mean() / m.loc[up, "SOXX"].mean(),
            downside_capture=m.loc[dn, e].mean() / m.loc[dn, "SOXX"].mean()))
    return pd.DataFrame(rows)


def episodes(px, etfs):
    """Each ETF's return over SOXX peak-to-trough drawdowns and the following recoveries."""
    s = px.SOXX.dropna()
    eps = {"2018 trade war (peak->trough)": ("2018-03-12", "2018-12-24"),
           "2020 Covid crash": ("2020-02-19", "2020-03-18"),
           "2022 bear market": ("2021-12-27", "2022-10-13"),
           "2024 Jul-Aug AI pullback": ("2024-07-10", "2024-08-07"),
           "2023 rally (Oct-22 trough -> Dec-23)": ("2022-10-13", "2023-12-29")}
    rows = []
    for name, (a, b) in eps.items():
        seg = px.loc[a:b, etfs + ["SOXX", "QQQ"]]
        seg = seg.loc[:, ~seg.columns.duplicated()]
        rr = seg.ffill().iloc[-1] / seg.bfill().iloc[0] - 1
        rows.append(dict(episode=name, start=a, end=b, **{k: rr.get(k) for k in etfs + ["QQQ"]}))
    # also each ETF's own 2026 max drawdown
    return pd.DataFrame(rows)


def factor_regression(px, etfs, start):
    m = px.resample("ME").last().pct_change(fill_method=None).loc[start:]
    f = pd.DataFrame({"SOXX-BIL": m.SOXX - m.BIL, "NVDA-SOXX": m.NVDA - m.SOXX,
                      "MU-SOXX (memory)": m.MU - m.SOXX, "IWM-SPY (size)": m.IWM - m.SPY,
                      "MTUM-SPY (momentum)": m.MTUM - m.SPY})
    rows = []
    for e in etfs:
        if e == "SOXX":
            continue
        y = (m[e] - m.SOXX).rename("y")
        X = f.drop(columns="SOXX-BIL").join(f["SOXX-BIL"]).join(y).dropna()
        Xm = np.column_stack([np.ones(len(X)), X.drop(columns="y").values])
        b, *_ = np.linalg.lstsq(Xm, X.y.values, rcond=None)
        resid = X.y.values - Xm @ b
        se = np.sqrt(np.diag(np.linalg.inv(Xm.T @ Xm)) * resid.var(ddof=Xm.shape[1]))
        r2 = 1 - resid.var() / X.y.var(ddof=0)
        row = dict(etf=e, dep="ETF - SOXX monthly", months=len(X), r2=r2, alpha_ann=b[0] * 12,
                   alpha_t=b[0] / se[0])
        for name, bi, si in zip(X.drop(columns="y").columns, b[1:], se[1:]):
            row[f"b[{name}]"] = bi
            row[f"t[{name}]"] = bi / si
        rows.append(row)
    return pd.DataFrame(rows)


def rolling_stats(px, etfs):
    r = px[etfs].pct_change(fill_method=None)
    rows = []
    for y in range(2017, 2027):
        seg = r.loc[str(y)].dropna()
        for e in etfs:
            if e == "SOXX":
                continue
            rows.append(dict(year=y, etf=e, corr_soxx=seg[e].corr(seg.SOXX),
                             te_vs_soxx=(seg[e] - seg.SOXX).std() * np.sqrt(252),
                             ret_gap_vs_soxx=(1 + seg[e]).prod() - (1 + seg.SOXX).prod()))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="/tmp/claude-0/s/969588396201/scratchpad/semis_rules")
    a = ap.parse_args()
    for sub in ("eod", "fund"):
        (Path(a.cache) / sub).mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(RULES).to_csv(OUT / "rules.csv", index=False)
    h = holdings(a.cache)
    h.to_csv(OUT / "holdings_20261230.csv", index=False)
    syms = sorted(set(h.symbol))
    px = pd.DataFrame({s: eod(f"{s}.US", a.cache) for s in syms + ETFS + OTHER})
    fx = {c: eod(code, a.cache) for c, code in FX.items()}
    px = px.loc["2005":]
    mc_now = mcaps(syms, a.cache)

    # --- overlap
    piv = h.pivot_table(index="symbol", columns="etf", values="weight", aggfunc="sum").fillna(0)[ETFS]
    ov = pd.DataFrame({e1: {e2: np.minimum(piv[e1], piv[e2]).sum() for e2 in ETFS} for e1 in ETFS})
    ov.to_csv(OUT / "overlap_20261230.csv")
    wide = piv.copy()
    wide["group"] = wide.index.map(GROUP)
    wide["n_etfs"] = (piv > 0).sum(axis=1)
    wide.sort_values("SMH", ascending=False).to_csv(OUT / "weights_wide_20261230.csv")

    # --- 2026 reconstruction
    start, end = "2025-12-31", "2026-12-30"
    rfn = {"SMH": (w_smh, [3, 6, 9, 12]), "SOXX": (lambda m: w_soxx(m, ADRS), [3, 6, 9, 12]),
           "PSI": (w_psi, [2, 5, 8, 11]), "XSD": (w_xsd, [3, 6, 9, 12])}
    actual = {e: px[e].loc[end] / px[e].loc[start] - 1 for e in ETFS}
    attr, recon, startw = [], [], {}
    for e in ETFS:
        mem = h[h.etf == e].set_index("symbol").weight
        r26 = (px[mem.index].loc[end] / px[mem.index].loc[start] - 1)
        ok = r26.notna()
        # back-cast buy-and-hold
        w0 = (mem[ok] / (1 + r26[ok]))
        w0 = w0 / w0.sum()
        bc_ret = (w0 * r26[ok]).sum()
        bc_contrib = w0 * r26[ok]
        if e in rfn:
            fn, months = rfn[e]
            sim_ret, sim_contrib, sim_w0, _ = simulate(px, list(mem.index), fn, start, end, months, mc_now)
        else:
            fixed = mem.copy()
            sim_ret, sim_contrib, sim_w0, _ = simulate(
                px, list(mem.index), lambda m, f=fixed: f[m.index] / f[m.index].sum(), start, end,
                [3, 6, 9, 12], mc_now)
        startw[e] = sim_w0
        recon.append(dict(etf=e, actual_2026=actual[e], rules_sim_2026=sim_ret, backcast_2026=bc_ret,
                          resid_rules=actual[e] - sim_ret, resid_backcast=actual[e] - bc_ret,
                          weight_new_listings_end2026=mem[~ok].sum(),
                          new_listings=",".join(mem[~ok].index)))
        for s in mem.index:
            attr.append(dict(etf=e, symbol=s, group=GROUP.get(s, "Other (solar, quantum, display, distribution)"),
                             w_end_2026=mem[s], w_start_rules=sim_w0.get(s, 0.0), w_start_backcast=w0.get(s, 0.0),
                             ret_2026=r26.get(s), contrib_rules=sim_contrib.get(s, 0.0),
                             contrib_backcast=bc_contrib.get(s, 0.0)))
    attr = pd.DataFrame(attr)
    recon = pd.DataFrame(recon)
    attr.to_csv(OUT / "attribution_2026_by_stock.csv", index=False)
    recon.to_csv(OUT / "reconstruction_check_2026.csv", index=False)
    grp = attr.pivot_table(index="group", columns="etf", values="contrib_rules", aggfunc="sum").fillna(0)[ETFS]
    grpw = attr.pivot_table(index="group", columns="etf", values="w_start_rules", aggfunc="sum").fillna(0)[ETFS]
    grp.loc["TOTAL (rules sim)"] = grp.sum()
    grp.loc["ACTUAL ETF"] = [actual[e] for e in ETFS]
    grp.to_csv(OUT / "attribution_2026_by_group.csv")
    grpw.to_csv(OUT / "weights_start2026_by_group.csv")

    # --- 2023 / 2024: cap-weighted pair, universe = all names in our panel (approximate)
    pair = []
    univ = [s for s in syms if s in mc_now.index]
    for y, (s0, s1) in {2023: ("2022-12-30", "2023-12-29"), 2024: ("2023-12-29", "2024-12-31"),
                        2025: ("2024-12-31", "2025-12-31")}.items():
        live = [s for s in univ if pd.notna(px[s].loc[:s0].iloc[-1]) and s not in
                {"FSLR", "RGTI", "IONQ", "OLED", "KOPN", "AVT", "COHR", "PENG"}]
        mc0 = (mc_now[live] * px[live].loc[:s0].iloc[-1] / px[live].ffill().iloc[-1]).sort_values(ascending=False)
        top = {"SMH": list(mc0.index[:25]),
               "SOXX": [s for s in mc0.index if s not in {"CDNS", "SNPS"}][:30]}
        for e, fn in (("SMH", w_smh), ("SOXX", lambda m: w_soxx(m, ADRS))):
            ret, contrib, w0, _ = simulate(px, top[e], fn, s0, s1, [3, 6, 9, 12], mc_now)
            for s in top[e]:
                pair.append(dict(year=y, etf=e, symbol=s, group=GROUP.get(s), w_start=w0.get(s, 0),
                                 ret=px[s].loc[s1] / px[s].loc[:s0].iloc[-1] - 1, contrib=contrib.get(s, 0),
                                 sim_total=ret, actual=px[e].loc[s1] / px[e].loc[s0] - 1))
    pair = pd.DataFrame(pair)
    pair.to_csv(OUT / "attribution_2023_2025_smh_soxx_approx.csv", index=False)

    # --- characteristics
    fy = pd.read_parquet(Path(a.cache) / "clean_yearly.parquet") if (Path(a.cache) / "clean_yearly.parquet").exists() \
        else pd.read_parquet(io.BytesIO(__import__("seekingalpha_quant.data.supabase_db", fromlist=["x"])
                                         .download("us/fundamentals/clean_yearly.parquet")))
    fy["filing_date"] = pd.to_datetime(fy.filing_date).dt.strftime("%Y-%m-%d")
    fy = fy[fy.symbol.isin(syms)]
    ch, stock_x = {}, []
    for e in ETFS:
        c0, x0 = characteristics(startw[e], start, px, mc_now, fy, fx)
        mem = h[h.etf == e].set_index("symbol").weight
        c1, x1 = characteristics(mem, end, px, mc_now, fy, fx)
        ch[(e, "start2026_rules")] = c0
        ch[(e, "end2026_holdings")] = c1
        stock_x.append(x0.assign(asof=start))
        stock_x.append(x1.assign(asof=end))
    chdf = pd.DataFrame(ch)
    chdf.to_csv(OUT / "characteristics.csv")
    sx = pd.concat(stock_x)
    sx.reset_index(names="symbol").drop_duplicates(["symbol", "asof"]).to_csv(OUT / "stock_characteristics.csv",
                                                                             index=False)

    # --- long history
    rt = pd.concat([risk_table(px, "2011-12-30", end, ["SMH", "SOXX", "PSI", "XSD", "QQQ"]).assign(window="2012-2026"),
                    risk_table(px, "2016-09-30", end, ETFS + ["QQQ"]).assign(window="2016-10 to 2026 (FTXL live)")])
    rt.to_csv(OUT / "risk_return_long.csv", index=False)
    episodes(px, ETFS).to_csv(OUT / "drawdown_episodes.csv", index=False)
    cal = px[ETFS + ["SPY", "QQQ"]].resample("YE").last().pct_change(fill_method=None).loc["2012":]
    cal.index = cal.index.year
    cal.to_csv(OUT / "calendar_returns.csv")
    factor_regression(px, ETFS, "2016-10-31").to_csv(OUT / "factor_regression_monthly.csv", index=False)
    rolling_stats(px, ETFS).to_csv(OUT / "yearly_corr_te_vs_soxx.csv", index=False)
    dd26 = {e: max_dd(px[e].loc[start:end].pct_change().dropna()) for e in ETFS}
    meta = dict(asof_holdings="2026-12-30 (EODHD ETF_Data)", window_2026=[start, end], max_dd_2026=dd26,
                ticker_fixes=TICKER_FIX)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    print(recon.round(3).to_string())
    print((grp * 100).round(1).to_string())


if __name__ == "__main__":
    main()

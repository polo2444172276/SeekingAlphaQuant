"""EODHD fundamentals: GICS sector, quarterly statements, estimate trends.

FMP has no estimate-revision counts, no GICS sector and no forward
revenue/EBITDA estimates; EODHD's fundamentals endpoint has all three. One
call per ticker (filtered to the sections used here), trimmed to the last 28
quarters (7 years) and cached on disk per day like the FMP client
(FMP_CACHE_DATE pins the day). In cloud sessions the proxy injects the key.
"""

import datetime as dt
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from seekingalpha_quant import config

URL = "https://eodhd.com/api/fundamentals/{symbol}.US"
SECTIONS = ",".join([
    "General::GicSector", "General::GicIndustry", "Highlights", "Valuation", "SharesStats",
    "Earnings::Trend", "Earnings::History",
    "Financials::Income_Statement::quarterly", "Financials::Cash_Flow::quarterly",
    "Financials::Balance_Sheet::quarterly",
])
KEEP_QUARTERS = 28


def _cache_path(symbol):
    day = os.environ.get("FMP_CACHE_DATE") or dt.date.today().isoformat()
    d = os.path.join(config.CACHE_DIR, "eodhd", day)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{symbol}.json")


def _trim(data):
    for key, value in list(data.items()):
        if key.startswith("Financials::") or key == "Earnings::History":
            if isinstance(value, dict):
                data[key] = dict(sorted(value.items(), reverse=True)[:KEEP_QUARTERS])
    return data


def fetch(symbol, session=None):
    path = _cache_path(symbol)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    params = {"fmt": "json", "filter": SECTIONS}
    key = os.environ.get("EODHD_API_KEY")
    if key:
        params["api_token"] = key
    eod_symbol = symbol.replace(".", "-")
    for attempt in range(4):
        r = (session or requests).get(URL.format(symbol=eod_symbol), params=params, timeout=60)
        if r.status_code == 429:
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 404:
            data = {}
            break
        r.raise_for_status()
        data = _trim(r.json() if r.text.strip() not in ("", "[]") else {})
        break
    else:
        print(f"[eodhd] {symbol}: rate limited", file=sys.stderr)
        return {}
    with open(path, "w") as f:
        json.dump(data, f)
    return data


def fetch_many(symbols, workers=8):
    session = requests.Session()
    with ThreadPoolExecutor(workers) as ex:
        return dict(zip(symbols, ex.map(lambda s: fetch(s, session), symbols)))


# --- Derived metrics ----------------------------------------------------

def _section(data, key):
    """A dict section of the EODHD payload ({} when missing or malformed)."""
    v = data.get(key) if isinstance(data, dict) else None
    return v if isinstance(v, dict) else {}


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def _quarters(data, section, as_of):
    """Quarterly rows filed on or before as_of, newest first."""
    rows = _section(data, f"Financials::{section}::quarterly").values()
    out = []
    for r in rows:
        if not isinstance(r, dict) or not r.get("date"):
            continue
        filed = r.get("filing_date") or r.get("date")
        if filed <= as_of:
            out.append(r)
    return sorted(out, key=lambda r: r["date"], reverse=True)


def _ttm(rows, field, offset=0):
    """Sum of 4 quarters starting `offset` quarters back (None if any missing)."""
    vals = [_num(r.get(field)) for r in rows[offset:offset + 4]]
    if len(vals) < 4 or any(v is None for v in vals):
        return None
    return sum(vals)


def _growth(now, before):
    """YoY growth; NM (None) when the base is not positive, like SA."""
    if now is None or before is None or before <= 0:
        return None
    return now / before - 1


def _growth_abs(now, before):
    """Growth off |base|: defined for a negative or small base (a loss that
    shrinks counts as growth). Candidate for SA's handling, tested in the fit."""
    if now is None or before is None or before == 0:
        return None
    return (now - before) / abs(before)


def _cagr(now, before, years):
    if now is None or before is None or now <= 0 or before <= 0:
        return None
    return (now / before) ** (1 / years) - 1


def _ratio(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def _trend(data, period):
    for r in _section(data, "Earnings::Trend").values():
        if isinstance(r, dict) and r.get("period") == period:
            return r
    return {}


def derive_metrics(symbol, data, as_of):
    data = data if isinstance(data, dict) else {}
    inc = _quarters(data, "Income_Statement", as_of)
    cf = _quarters(data, "Cash_Flow", as_of)
    bs = _quarters(data, "Balance_Sheet", as_of)
    hist = sorted(
        (r for r in _section(data, "Earnings::History").values()
         if isinstance(r, dict) and r.get("reportDate") and r["reportDate"] <= as_of and _num(r.get("epsActual")) is not None),
        key=lambda r: r["reportDate"], reverse=True,
    )

    def ttm_pair(rows, field):
        return _ttm(rows, field), _ttm(rows, field, 4)

    rev, rev_1y = ttm_pair(inc, "totalRevenue")
    gp = _ttm(inc, "grossProfit")
    ebit, ebit_1y = ttm_pair(inc, "ebit")
    dep, dep_1y = ttm_pair(cf, "depreciation")
    ni, ni_1y = ttm_pair(inc, "netIncome")
    cfo, cfo_1y = ttm_pair(cf, "totalCashFromOperatingActivities")
    capex = _ttm(cf, "capitalExpenditures")
    ebitda = ebit + dep if ebit is not None and dep is not None else None
    ebitda_1y = ebit_1y + dep_1y if ebit_1y is not None and dep_1y is not None else None
    eps = [_num(r.get("epsActual")) for r in hist[:16]]
    eps_ttm = sum(eps[:4]) if len(eps) >= 4 else None
    eps_ttm_1y = sum(eps[4:8]) if len(eps) >= 8 else None
    eps_ttm_3y = sum(eps[12:16]) if len(eps) >= 16 else None
    rev_3y, ebitda_3y = _ttm(inc, "totalRevenue", 12), None
    ebit_3y, dep_3y = _ttm(inc, "ebit", 12), _ttm(cf, "depreciation", 12)
    if ebit_3y is not None and dep_3y is not None:
        ebitda_3y = ebit_3y + dep_3y
    cfo_3y = _ttm(cf, "totalCashFromOperatingActivities", 12)

    last_bs = bs[0] if bs else {}
    assets = _num(last_bs.get("totalAssets"))
    equity = _num(last_bs.get("totalStockholderEquity"))
    debt = _num(last_bs.get("shortLongTermDebtTotal")) or 0.0
    cash = _num(last_bs.get("cashAndShortTermInvestments")) or _num(last_bs.get("cash"))
    shares = _num(_section(data, "SharesStats").get("SharesOutstanding"))

    fy1, fy2 = _trend(data, "0y"), _trend(data, "+1y")
    up = _num(fy1.get("epsRevisionsUpLast30days")) or 0.0
    down = _num(fy1.get("epsRevisionsDownLast30days")) or 0.0
    eps_now, eps_90 = _num(fy1.get("epsTrendCurrent")), _num(fy1.get("epsTrend90daysAgo"))
    capex_abs = abs(capex) if capex is not None else None

    return {
        "ticker": symbol,
        "gics_sector": data.get("General::GicSector") or None,
        "gics_industry": data.get("General::GicIndustry") or None,
        "revenue_ttm": rev,
        "ebitda_ttm": ebitda,
        "ebit_ttm": ebit,
        "ffo_ttm": ni + dep if ni is not None and dep is not None else None,
        "cfo_ttm": cfo,
        "net_income_ttm": ni,
        "eps_ttm_eodhd": eps_ttm,
        "fy1_eps_est": _num(fy1.get("earningsEstimateAvg")),
        "fy2_eps_est": _num(fy2.get("earningsEstimateAvg")),
        "fy1_revenue_est": _num(fy1.get("revenueEstimateAvg")),
        # Growth, TTM vs prior TTM and forward (FY1 estimate vs last FY)
        "revenue_growth_ttm": _growth(rev, rev_1y),
        "ebitda_growth_ttm": _growth(ebitda, ebitda_1y),
        "ebit_growth_ttm": _growth(ebit, ebit_1y),
        "eps_growth_ttm": _growth(eps_ttm, eps_ttm_1y),
        "cfo_growth_ttm": _growth(cfo, cfo_1y),
        # candidates: growth off |base| (defined for losses) and 3-year CAGRs
        "ebitda_growth_ttm_abs": _growth_abs(ebitda, ebitda_1y),
        "ebit_growth_ttm_abs": _growth_abs(ebit, ebit_1y),
        "eps_growth_ttm_abs": _growth_abs(eps_ttm, eps_ttm_1y),
        "cfo_growth_ttm_abs": _growth_abs(cfo, cfo_1y),
        "eps_growth_fwd_abs": _growth_abs(_num(fy1.get("earningsEstimateAvg")), _num(fy1.get("earningsEstimateYearAgoEps"))),
        "revenue_cagr_3y": _cagr(rev, rev_3y, 3),
        "ebitda_cagr_3y": _cagr(ebitda, ebitda_3y, 3),
        "ebit_cagr_3y": _cagr(ebit, ebit_3y, 3),
        "eps_cagr_3y": _cagr(eps_ttm, eps_ttm_3y, 3),
        "cfo_cagr_3y": _cagr(cfo, cfo_3y, 3),
        "revenue_growth_fwd": _num(fy1.get("revenueEstimateGrowth")),
        "eps_growth_fwd": _growth(_num(fy1.get("earningsEstimateAvg")), _num(fy1.get("earningsEstimateYearAgoEps"))),
        "eps_growth_fy2": _num(fy2.get("earningsEstimateGrowth")),
        # Profitability (SA's set)
        "gross_margin_ttm": _ratio(gp, rev),
        "ebit_margin_ttm": _ratio(ebit, rev),
        "ebitda_margin_ttm": _ratio(ebitda, rev),
        "net_margin_ttm": _ratio(ni, rev),
        "fcf_margin_ttm": _ratio(cfo - capex_abs if cfo is not None and capex_abs is not None else None, rev),
        "roe_ttm": _ratio(ni, equity) if equity and equity > 0 else None,
        "rotc_ttm": _ratio(ebit, (equity or 0) + debt) if (equity or 0) + debt > 0 else None,
        "roa_ttm": _ratio(ni, assets),
        "capex_to_sales": _ratio(capex_abs, rev),
        "asset_turnover": _ratio(rev, assets),
        "cash_per_share": _ratio(cash, shares),
        # Revisions (EODHD has 30-day counts; SA uses 90 days)
        "fy1_up_revisions_30d": up,
        "fy1_down_revisions_30d": down,
        "fy1_up_share": up / (up + down) if up + down > 0 else None,
        "fy1_eps_trend_90d": _growth(eps_now, eps_90) if eps_90 and eps_90 > 0 else (
            (eps_now - eps_90) / abs(eps_90) if eps_now is not None and eps_90 else None),
    }


def build_panel(symbols, as_of=None):
    import pandas as pd
    as_of = as_of or config.SNAPSHOT_AS_OF or dt.date.today().isoformat()
    data = fetch_many(list(symbols))
    return pd.DataFrame([derive_metrics(s, data.get(s) or {}, as_of) for s in symbols])


def add_valuation_metrics(df):
    """SA's valuation multiples, from FMP price / market cap / EV and the
    EODHD TTM statements and FY1 estimates (needs both merged into df)."""
    def div(a, b):
        a, b = df[a], df[b]
        return (a / b).where(b != 0)
    df["pe_nongaap_ttm"] = div("price", "eps_ttm_eodhd")
    df["pe_nongaap_fwd"] = div("price", "fy1_eps_est")
    df["pe_gaap_ttm"] = div("market_cap", "net_income_ttm")
    df["ev_sales_ttm"] = div("enterprise_value", "revenue_ttm")
    df["ev_sales_fwd"] = div("enterprise_value", "fy1_revenue_est")
    df["ev_ebitda_ttm"] = div("enterprise_value", "ebitda_ttm")
    df["ev_ebit_ttm"] = div("enterprise_value", "ebit_ttm")
    df["ps_ttm"] = div("market_cap", "revenue_ttm")
    df["ps_fwd"] = div("market_cap", "fy1_revenue_est")
    df["pcf_ttm"] = div("market_cap", "cfo_ttm")
    df["p_ffo_ttm"] = div("market_cap", "ffo_ttm")  # FFO ~ net income + D&A
    df["dividend_yield"] = df["dividend_yield"].where(df["dividend_yield"] > 0)
    return df


HISTORY_PAIRS = {  # current multiple column -> (numerator, denominator) in history
    "pe_gaap_ttm": ("mcap", "ni"),
    "ps_ttm": ("mcap", "rev"),
    "pb_ratio": ("mcap", "equity"),
    "pcf_ttm": ("mcap", "cfo"),
    "ev_sales_ttm": ("ev", "rev"),
    "ev_ebitda_ttm": ("ev", "ebitda"),
    "ev_ebit_ttm": ("ev", "ebit"),
}


def five_year_averages(data, close, market_cap_now, as_of, years=5):
    """Average of each multiple at the last 4*years quarter ends (TTM figures,
    price at the quarter end). Market cap is scaled from today's by the
    split-adjusted price (share-count changes are ignored)."""
    import pandas as pd
    data = data if isinstance(data, dict) else {}
    if close is None or close.empty or not market_cap_now or market_cap_now != market_cap_now:
        return {}
    inc = _quarters(data, "Income_Statement", as_of)
    cf = _quarters(data, "Cash_Flow", as_of)
    bs = {r["date"]: r for r in _quarters(data, "Balance_Sheet", as_of)}
    cf_by_date = {r["date"]: i for i, r in enumerate(cf)}
    p_now = close.iloc[-1]
    vals = {k: [] for k in HISTORY_PAIRS}
    for i in range(min(4 * years, max(len(inc) - 3, 0))):
        q = inc[i]["date"]
        past = close[close.index <= pd.Timestamp(q)]
        if past.empty or q not in cf_by_date or q not in bs:
            continue
        j = cf_by_date[q]
        b = bs[q]
        mcap = market_cap_now * past.iloc[-1] / p_now
        debt = _num(b.get("shortLongTermDebtTotal")) or 0.0
        cash = _num(b.get("cashAndShortTermInvestments")) or _num(b.get("cash")) or 0.0
        ebit, dep = _ttm(inc, "ebit", i), _ttm(cf, "depreciation", j)
        x = {
            "mcap": mcap, "ev": mcap + debt - cash,
            "ni": _ttm(inc, "netIncome", i), "rev": _ttm(inc, "totalRevenue", i),
            "equity": _num(b.get("totalStockholderEquity")),
            "cfo": _ttm(cf, "totalCashFromOperatingActivities", j),
            "ebit": ebit, "ebitda": ebit + dep if ebit is not None and dep is not None else None,
        }
        for k, (n, d) in HISTORY_PAIRS.items():
            if x[n] and x[d] and x[n] > 0 and x[d] > 0:
                vals[k].append(x[n] / x[d])
    return {f"{k}_5y_avg": sum(v) / len(v) for k, v in vals.items() if len(v) >= 8}


def add_history_metrics(df, closes, as_of=None):
    """Adds <multiple>_5y_avg columns and valuation_vs_5y: the median, over
    the multiples, of current / own 5-year average - 1 (SA shows every
    valuation metric against the stock's own 5Y average)."""
    import pandas as pd
    as_of = as_of or config.SNAPSHOT_AS_OF or dt.date.today().isoformat()
    data = fetch_many(list(df["ticker"]))
    rows = []
    for _, r in df.iterrows():
        avgs = five_year_averages(data.get(r.ticker) or {}, closes.get(r.ticker), r.market_cap, as_of)
        rel = []
        for k in HISTORY_PAIRS:
            cur, avg = r.get(k), avgs.get(f"{k}_5y_avg")
            if avg and cur == cur and cur is not None and cur > 0:
                rel.append(cur / avg - 1)
        avgs["valuation_vs_5y"] = float(pd.Series(rel).median()) if rel else None
        avgs["ticker"] = r.ticker
        rows.append(avgs)
    return df.merge(pd.DataFrame(rows), on="ticker", how="left")

"""Buffett-style scoring of one company from 10 years of yearly statements (EODHD layout).

See docs/buffett_criteria.md. Every company is routed to one branch, each with its own
criteria; every criterion scores 0-1 (1 at the threshold, 0 at a floor, linear between).
Quality is rescaled to 0-9 in every branch and valuation is 0-1, so totals are out of 10.

  general    the original 10 criteria (with the fixes below)
  cyclical   energy, materials, homebuilders, autos, airlines, shipping, semis equipment,
             or any company whose operating margin swings a lot (CV > 0.5 or >= 2 loss years)
  bank       banks, mortgage lenders/REITs, and leveraged lenders (equity/assets < 20%)
  insurance  insurers (brokers are scored as general)

Excluded: shell companies (SPACs), royalty trusts and limited partnerships.
"""
import math
import re
import statistics as st

YEARS = 10

CYCLICAL_INDUSTRIES = {
    "Oil & Gas E&P", "Oil & Gas Integrated", "Oil & Gas Equipment & Services", "Oil & Gas Drilling",
    "Oil & Gas Refining & Marketing", "Steel", "Aluminum", "Copper", "Other Industrial Metals & Mining",
    "Gold", "Silver", "Other Precious Metals & Mining", "Coking Coal", "Thermal Coal", "Uranium",
    "Chemicals", "Agricultural Inputs", "Building Materials", "Lumber & Wood Production",
    "Paper & Paper Products", "Residential Construction", "Auto Manufacturers", "Auto Parts",
    "Recreational Vehicles", "Airlines", "Marine Shipping", "Trucking",
    "Semiconductor Equipment & Materials", "Farm & Heavy Construction Machinery",
}
NON_CYCLICAL_SECTORS = {"Health Care", "Healthcare", "Consumer Staples", "Consumer Defensive", "Utilities"}
BANK_INDUSTRIES = {"Banks - Regional", "Banks - Diversified", "Mortgage Finance", "REIT - Mortgage"}
LEVERAGE_TEST_INDUSTRIES = {"Credit Services", "Capital Markets", "Investment Banking & Investment Services",
                            "Financial Conglomerates"}
TRUST_RE = re.compile(r"royalty trust|^mesabi trust|\btrust units?\b", re.I)
LP_RE = re.compile(r"\bL\.?P\.?$|\bpartners,? l\.?p\b|\bLP\b", re.I)


# ---------------- helpers ----------------
def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def z(x):
    v = num(x)
    return v if v is not None else 0.0


def ramp(x, floor, full):
    """0 at floor, 1 at full, linear between; works for full < floor too (lower is better)."""
    if x is None or x != x:
        return 0.0
    if full >= floor:
        return 1.0 if x >= full else 0.0 if x <= floor else (x - floor) / (full - floor)
    return 1.0 if x <= full else 0.0 if x >= floor else (floor - x) / (floor - full)


def first(*vals):
    for v in vals:
        v = num(v)
        if v is not None:
            return v
    return None


def goodwill_plus_intangibles(b):
    """EODHD's intangibleAssets sometimes already includes goodwill (checked against SEC
    filings: Omega Flex, CompX, Cass). When it equals goodwill, count it once."""
    g, i = z(b.get("goodWill")), z(b.get("intangibleAssets"))
    if g > 0 and abs(i - g) <= 0.005 * g:
        return g
    return g + i


def series(d, min_years=YEARS):
    """Last YEARS fiscal years (newest first) as plain lists, or None if fewer than min_years."""
    y = d["yearly"]
    inc, bal, cfs = y["Income_Statement"], y["Balance_Sheet"], y["Cash_Flow"]
    dates = sorted((k for k in inc if k in bal and k in cfs
                    and (num(inc[k].get("totalRevenue")) or num(inc[k].get("netIncome")) is not None)),
                   reverse=True)[:YEARS]
    if len(dates) < min_years:
        return None
    I, B, C = [inc[k] for k in dates], [bal[k] for k in dates], [cfs[k] for k in dates]
    s = {"dates": dates,
         "currency": I[0].get("currency_symbol") or d["General"].get("CurrencyCode"),
         "rev": [z(x.get("totalRevenue")) for x in I],
         "op": [z(x.get("operatingIncome")) for x in I],
         "gp": [num(x.get("grossProfit")) for x in I],
         "ni": [z(x.get("netIncome")) for x in I],
         "dna": [abs(first(x.get("depreciationAndAmortization"), c.get("depreciation")) or 0.0)
                 for x, c in zip(I, C)],
         "eq": [z(x.get("totalStockholderEquity")) for x in B],
         "assets": [z(x.get("totalAssets")) for x in B],
         "sh": [z(x.get("commonStockSharesOutstanding")) for x in B],
         "intang": [goodwill_plus_intangibles(x) for x in B],
         "cash": [first(x.get("cashAndShortTermInvestments"), x.get("cash")) or 0.0 for x in B],
         "debt": [first(x.get("shortLongTermDebtTotal")) if num(x.get("shortLongTermDebtTotal")) is not None
                  else z(x.get("shortTermDebt")) + z(x.get("longTermDebt")) for x in B],
         "fcf": [first(x.get("freeCashFlow")) if num(x.get("freeCashFlow")) is not None
                 else z(x.get("totalCashFromOperatingActivities")) - abs(z(x.get("capitalExpenditures")))
                 for x in C],
         "capex": [abs(z(x.get("capitalExpenditures"))) for x in C],
         # EODHD sometimes fills this with negative or unrelated numbers (FMP / SEC show the
         # real, small figure): a negative stock-based compensation is treated as none
         "sbc": [max(z(x.get("stockBasedCompensation")), 0.0) for x in C]}
    s["owner"] = [a - b for a, b in zip(s["fcf"], s["sbc"])]
    return s


def per_share_cagr(vals, shares):
    """CAGR between the average of the oldest 3 and newest 3 years, per share."""
    new = [v / s for v, s in zip(vals[:3], shares[:3]) if s > 0]
    old = [v / s for v, s in zip(vals[-3:], shares[-3:]) if s > 0]
    if not new or not old:
        return None, None, None
    n, o = st.mean(new), st.mean(old)
    g = (n / o) ** (1 / (len(vals) - 3)) - 1 if n > 0 and o > 0 else None
    return g, n, o


def stability(vals):
    """min / median, 0 if any year is a loss."""
    m = st.median(vals)
    if m <= 0 or any(v <= 0 for v in vals):
        return 0.0, (min(vals) / m if m > 0 else None)
    return ramp(min(vals) / m, 0.0, 0.5), min(vals) / m


def acquisitions(s, sec):
    """5-year cash paid for acquisitions: SEC 10-K facts matched to fiscal years (within 15
    days), else the 5-year rise in goodwill + intangibles."""
    if sec and sec.get("tag"):
        import datetime as dt
        ends = {dt.date.fromisoformat(k): v for k, v in sec["by_end"].items()}
        total, matched = 0.0, 0
        for d in s["dates"][:5]:
            dd = dt.date.fromisoformat(d)
            hit = [v for e, v in ends.items() if abs((e - dd).days) <= 15]
            if hit:
                total += hit[0]
                matched += 1
        oldest = dt.date.fromisoformat(s["dates"][-1])
        if matched or any(e >= oldest for e in ends):   # filer uses the tag: missing year = no deals
            return total, "sec"
    return max(s["intang"][0] - s["intang"][5], 0.0), "goodwill_proxy"


# ---------------- branch selection ----------------
def branch(general, s, fdic=None):
    name, industry = general.get("Name") or "", general.get("Industry") or ""
    sector = general.get("GicSector") or general.get("Sector") or ""
    if industry == "Shell Companies":
        return "excluded_shell"
    # "X Energy Trust", "Mesabi Trust": a trust outside banking / REITs / asset management is a
    # royalty or liquidating vehicle
    trust_word = re.search(r"\btrust\b", name, re.I) and not industry.startswith(
        ("REIT", "Banks", "Asset Management", "Capital Markets", "Insurance"))
    if not industry.startswith("REIT") and (TRUST_RE.search(name) or LP_RE.search(name) or trust_word):
        return "excluded_trust_mlp"
    # closed-end funds and BDCs: portfolios of securities, not operating businesses
    if industry == "Asset Management" and re.search(r"\b(fund|investors|trust|income|bdc|capital corp)\b",
                                                    name, re.I):
        return "excluded_fund"
    if industry in BANK_INDUSTRIES or industry.startswith("Banks"):
        return "bank"
    if industry.startswith("Insurance") and industry != "Insurance Brokers":
        return "insurance"
    # lenders and brokers carry bank-like leverage; with FDIC data checked (fdic is not None) only
    # a company that owns an insured bank counts as one (Mastercard, Western Union do not)
    if industry in LEVERAGE_TEST_INDUSTRIES and s and s["assets"][0] > 0 and s["eq"][0] / s["assets"][0] < 0.20 \
            and (fdic is None or fdic):
        return "bank"
    if s is None:
        return "general"
    if industry in CYCLICAL_INDUSTRIES:
        return "cyclical"
    margins = [o / r for o, r in zip(s["op"], s["rev"]) if r > 0]
    if len(margins) >= 8:
        mean = st.mean(margins)
        cv = st.pstdev(margins) / mean if mean > 0 else float("inf")
        loss_years = sum(o < 0 for o in s["op"])
        # write-downs (Kraft Heinz) also swing margins: not in defensive sectors or financials;
        # 4+ loss years in 10 is a weak business, not a cycle: it stays general (and scores low)
        if (cv > 0.5 or loss_years >= 2) and loss_years <= 3 and "Financ" not in sector and sector not in NON_CYCLICAL_SECTORS \
                and (general.get("Sector") or "") not in NON_CYCLICAL_SECTORS:
            return "cyclical"
    return "general"


# ---------------- scoring ----------------
def score(d, ten_year_yield, sec=None, min_years=YEARS, fdic=None, ins=None, any_currency=False):
    """any_currency: d["MarketCapitalization"] is already in the statement currency (non-US markets,
    scripts/market_models.py), so the value score is computed for any currency.
    fdic: None = not checked (old v2 bank rules); {} = checked, no FDIC-insured bank found;
    dict = seekingalpha_quant.data.fdic.metrics() for the company's banks.
    ins: seekingalpha_quant.scoring.insurance.metrics() (SEC underwriting data) for insurers."""
    g = d["General"]
    s = series(d, min_years)
    br = branch(g, s, fdic)
    out = {"branch": br}
    if br.startswith("excluded"):
        out["status"] = br
        return out
    if s is None:
        out["status"] = "insufficient_history"
        return out
    out["currency"] = s["currency"]
    out["latest_fy"] = s["dates"][0]
    out["years_used"] = len(s["dates"])
    usd = any_currency or s["currency"] in (None, "USD")
    mcap = z(d.get("MarketCapitalization"))
    out["market_cap"] = mcap
    fn = {"general": general_scores, "cyclical": cyclical_scores,
          "bank": bank_scores, "insurance": insurance_scores}[br]
    v3 = fdic is not None   # v3 financial rules (FDIC checks, stricter thresholds) only when FDIC was checked
    if br == "bank":
        quality, value, detail = bank_scores(s, mcap, ten_year_yield, sec, fdic=fdic, strict=v3)
    elif br == "insurance":
        quality, value, detail = insurance_scores(s, mcap, ten_year_yield, sec, strict=v3,
                                                  ins=ins, industry=g.get("Industry") or "")
    else:
        quality, value, detail = fn(s, mcap, ten_year_yield, sec)
    out.update(detail)
    for k, v in quality.items():
        out[f"q_{k}"] = round(v, 3)
    out["quality_score"] = round(sum(quality.values()) * 9 / len(quality), 2)
    if detail.get("bank_veto"):
        out["quality_score"] = min(out["quality_score"], 6.0)
    out["quality_passed"] = sum(v >= 0.999 for v in quality.values())
    out["quality_count"] = len(quality)
    out["value_score"] = round(value, 2) if usd else None
    out["total_score"] = round(out["quality_score"] + (out["value_score"] or 0), 2)
    out["status"] = "ok" if usd else "ok_non_usd"
    return out


def general_scores(s, mcap, ty, sec):
    op, rev, owner, sh = s["op"], s["rev"], s["owner"], s["sh"]
    det, q = {}, {}
    q["1_stability"], det["min_op_to_median"] = stability(op)
    margins = [o / r for o, r in zip(op, rev) if r > 0]
    det["median_op_margin"] = st.median(margins) if margins else None
    q["2_op_margin"] = ramp(det["median_op_margin"], 0.05, 0.10)
    # 3 return on tangible invested capital; if tangible capital <= 0 (goodwill larger than
    #   equity, e.g. Kraft Heinz) use invested capital including goodwill instead.
    rets = []
    for o, e, i, de, ca in zip(op, s["eq"], s["intang"], s["debt"], s["cash"]):
        cap = e - i + de - ca
        if cap <= 0:
            cap = e + de - ca
        rets.append(o / cap if cap > 0 else (math.inf if o > 0 else -math.inf))
    det["median_rotic"] = st.median_low(rets)
    q["3_rotic"] = ramp(det["median_rotic"], 0.08, 0.15)
    det["cash_conversion"] = sum(owner) / sum(op) if sum(op) > 0 else None
    q["4_cash_conversion"] = ramp(det["cash_conversion"], 0.30, 0.60)
    net_debt = s["debt"][0] - s["cash"][0]
    det["net_debt_to_op"] = net_debt / op[0] if op[0] > 0 else None
    q["5_leverage"] = 1.0 if net_debt <= 0 else (ramp(det["net_debt_to_op"], 4, 2) if op[0] > 0 else 0.0)
    det["owner_ps_cagr"], new, old = per_share_cagr(owner, sh)
    q["6_per_share_growth"] = ramp(det["owner_ps_cagr"], -0.05, 0.0) if det["owner_ps_cagr"] is not None \
        else float(new is not None and old is not None and new > 0 and new > old)
    det["share_change_5y"] = sh[0] / sh[5] - 1 if sh[0] > 0 and sh[5] > 0 else None
    q["7_share_count"] = ramp(det["share_change_5y"], 0.10, 0.0) if det["share_change_5y"] is not None else 0.0
    acq, det["acq_source"] = acquisitions(s, sec)
    fcf5 = sum(s["fcf"][:5])
    det["acq_5y"], det["fcf_5y"] = acq, fcf5
    det["acq_to_fcf_5y"] = acq / fcf5 if fcf5 > 0 else (0.0 if acq == 0 else math.inf)
    q["8_acquisitions"] = ramp(det["acq_to_fcf_5y"], 2.0, 1.0)
    # 9 pricing power OR turnover: level = max(gross margin score, asset turnover score);
    #   stability = relative gross-margin range (range / median)
    gms = [g_ / r for g_, r in zip(s["gp"], rev) if g_ is not None and r > 0]
    turns = [r / a for r, a in zip(rev, s["assets"]) if a > 0]
    det["median_gm"] = st.median(gms) if len(gms) >= 5 else None
    det["median_asset_turnover"] = st.median(turns) if turns else None
    det["gm_rel_range"] = (max(gms) - min(gms)) / det["median_gm"] if det["median_gm"] and det["median_gm"] > 0 else None
    level = max(ramp(det["median_gm"], 0.25, 0.40), ramp(det["median_asset_turnover"], 1.0, 2.0))
    q["9_pricing_or_turnover"] = 0.5 * level + 0.5 * ramp(det["gm_rel_range"], 0.50, 0.25)
    # 10 valuation: expected return = owner-earnings yield on EV + per-share growth (capped)
    ev = mcap + s["debt"][0] - s["cash"][0]
    det["ev"] = ev
    det["owner_yield"] = st.mean(owner[:5]) / ev if ev > 0 else None
    # growth: half the past 10y per-share rate, capped at 5% (about long-run nominal GDP);
    #   full past growth capped at 10% made a 45x-earnings compounder look cheap
    gr = min(max(0.5 * (det["owner_ps_cagr"] if det["owner_ps_cagr"] is not None else 0.0), -0.05), 0.05)
    det["expected_return"] = det["owner_yield"] + gr if det["owner_yield"] is not None else None
    value = ramp(det["expected_return"], ty, 0.10)
    return q, value, det


def cyclical_scores(s, mcap, ty, sec):
    op, rev, owner = s["op"], s["rev"], s["owner"]
    det, q = {}, {}
    margins = [o / r for o, r in zip(op, rev) if r > 0]
    det["avg_op_margin"] = st.mean(margins) if margins else None
    det["loss_years"] = sum(o < 0 for o in op)
    q["C1_cycle_profitability"] = 0.5 * ramp(det["avg_op_margin"], 0.05, 0.10) + 0.5 * ramp(det["loss_years"], 4, 2)
    caps = [e + de - ca for e, de, ca in zip(s["eq"], s["debt"], s["cash"])]
    rets = [o / c for o, c in zip(op, caps) if c > 0]
    det["avg_roic_incl_goodwill"] = st.mean(rets) if rets else None
    q["C2_cycle_roic"] = ramp(det["avg_roic_incl_goodwill"], 0.06, 0.12)
    det["worst_op_margin"] = min(margins) if margins else None
    q["C3_low_cost"] = ramp(det["worst_op_margin"], -0.05, 0.0)
    avg_op = st.mean(op)
    net_debt = s["debt"][0] - s["cash"][0]
    det["net_debt_to_avg_op"] = net_debt / avg_op if avg_op > 0 else None
    q["C4_survive_trough"] = 1.0 if net_debt <= 0 else (ramp(det["net_debt_to_avg_op"], 3.0, 1.5) if avg_op > 0 else 0.0)
    peak = max(range(len(op)), key=lambda i: op[i])
    det["peak_capex_to_dna"] = s["capex"][peak] / s["dna"][peak] if s["dna"][peak] > 0 else None
    det["share_change_10y"] = s["sh"][0] / s["sh"][-1] - 1 if s["sh"][0] > 0 and s["sh"][-1] > 0 else None
    q["C5_capital_discipline"] = 0.5 * ramp(det["peak_capex_to_dna"], 2.5, 1.5) + \
        0.5 * (ramp(det["share_change_10y"], 0.10, 0.0) if det["share_change_10y"] is not None else 0.0)
    ev = mcap + s["debt"][0] - s["cash"][0]
    det["ev"] = ev
    det["normal_owner_yield"] = st.mean(owner) / ev if ev > 0 else None
    det["margin_vs_cycle_avg"] = (margins[0] / det["avg_op_margin"]) if margins and det["avg_op_margin"] and det["avg_op_margin"] > 0 else None
    c6 = ramp(det["normal_owner_yield"], 0.03, ty + 0.02)
    c7 = ramp(det["margin_vs_cycle_avg"], 1.5, 1.0) if det["margin_vs_cycle_avg"] is not None else 0.0
    det["C6_normal_valuation"], det["C7_cycle_position"] = round(c6, 3), round(c7, 3)
    return q, 0.7 * c6 + 0.3 * c7, det


def _fin_common(s, mcap, ty, strict=True):
    ni, eq, sh = s["ni"], s["eq"], s["sh"]
    det, q = {}, {}
    q["B1_earnings_stability"], det["min_ni_to_median"] = stability(ni)
    roe = [n / ((e0 + e1) / 2) for n, e0, e1 in zip(ni, eq, eq[1:] + eq[-1:]) if e0 + e1 > 0]
    det["median_roe"] = st.median(roe) if roe else None
    # v3 (strict): banks' leverage makes 12% ROE ordinary; full marks need 15%
    q["B2_roe"] = ramp(det["median_roe"], 0.08, 0.15) if strict else ramp(det["median_roe"], 0.06, 0.12)
    det["bvps_cagr"], _, _ = per_share_cagr(eq, sh)
    q["B5_book_value_growth"] = (ramp(det["bvps_cagr"], 0.03, 0.08) if strict else ramp(det["bvps_cagr"], 0.0, 0.06)) \
        if det["bvps_cagr"] is not None else 0.0
    det["share_change_5y"] = sh[0] / sh[5] - 1 if sh[0] > 0 and sh[5] > 0 else None
    q["B6_share_count"] = ramp(det["share_change_5y"], 0.10, 0.0) if det["share_change_5y"] is not None else 0.0
    tbv = eq[0] - s["intang"][0]
    det["p_tbv"] = mcap / tbv if tbv > 0 else None
    det["earnings_yield_3y"] = st.mean(ni[:3]) / mcap if mcap > 0 else None
    value = 0.5 * (ramp(det["p_tbv"], 2.5, 1.2) if det["p_tbv"] is not None else 0.0) + \
        0.5 * ramp(det["earnings_yield_3y"], ty, ty + 0.02)
    return q, value, det


def bank_scores(s, mcap, ty, sec, fdic=None, strict=True):
    q, value, det = _fin_common(s, mcap, ty, strict)
    roa = [n / a for n, a in zip(s["ni"], s["assets"]) if a > 0]
    det["median_roa"] = st.median(roa) if roa else None
    q["B3_roa"] = ramp(det["median_roa"], 0.007, 0.013) if strict else ramp(det["median_roa"], 0.005, 0.010)
    det["equity_to_assets"] = s["eq"][0] / s["assets"][0] if s["assets"][0] > 0 else None
    q["B4_capital"] = ramp(det["equity_to_assets"], 0.07, 0.10) if strict else ramp(det["equity_to_assets"], 0.06, 0.09)
    if fdic is None:      # v2 rules: no FDIC check
        return q, value, det
    # v3: what a bank's own statements hide (FDIC Call Reports). No insured bank on file -> 0:
    # unproven counts as failed, because banks fail all at once.
    f = fdic or {}
    for k in ("fdic_first_year", "crisis_max_nco", "crisis_min_roa", "noncurrent", "cre_to_capital",
              "construction_to_capital", "uninsured_share", "unrealized_to_equity", "brokered_share",
              "efficiency", "max_nco", "nonint_dep_share", "deposit_cost", "loan_cagr_3y", "cre_growth_3y"):
        det[k] = f.get(k)
    if not f:
        q["B7_credit"] = q["B8_funding_rates"] = q["B9_deposit_franchise"] = q["B10_discipline"] = 0.0
        return q, value, det
    # B7 credit: survived 2008-11 (worst charge-offs, worst ROA), bad loans now, property-loan concentration
    if f.get("crisis_min_roa") is not None and f.get("fdic_first_year", 9999) <= 2008:
        crisis = 0.5 * ramp(f.get("crisis_max_nco"), 0.025, 0.008) + 0.5 * ramp(f["crisis_min_roa"], -0.005, 0.005)
    else:
        crisis = 0.3   # never tested by a credit cycle
    nonc = ramp(f["noncurrent"], 0.02, 0.005) if f.get("noncurrent") is not None else 0.5
    cre = min(ramp(f["cre_to_capital"], 4.0, 2.0) if f.get("cre_to_capital") is not None else 0.5,
              ramp(f["construction_to_capital"], 1.0, 0.5) if f.get("construction_to_capital") is not None else 1.0)
    q["B7_credit"] = (crisis + nonc + cre) / 3
    # B8 funding and rates: bond losses vs equity (SVB), uninsured and brokered deposits (runs)
    ur = ramp(f["unrealized_to_equity"], -0.30, -0.05) if f.get("unrealized_to_equity") is not None else 1.0
    un = ramp(f["uninsured_share"], 0.50, 0.25) if f.get("uninsured_share") is not None else 0.75
    br = ramp(f["brokered_share"], 0.15, 0.03) if f.get("brokered_share") is not None else 0.75
    q["B8_funding_rates"] = (ur + un + br) / 3
    # B9 deposit franchise (Buffett: cheap deposits): non-interest-bearing share and deposit cost
    ni = ramp(f["nonint_dep_share"], 0.10, 0.30) if f.get("nonint_dep_share") is not None else 0.5
    dc = ramp(f["deposit_cost"], 0.030, 0.015) if f.get("deposit_cost") is not None else 0.5
    q["B9_deposit_franchise"] = (ni + dc) / 2
    # B10 discipline (conservative management, lending not chasing growth): cost control, loan
    # growth, and CRE growth where CRE is already concentrated
    ef = ramp(f["efficiency"], 0.70, 0.55) if f.get("efficiency") is not None else 0.5
    lg = ramp(f["loan_cagr_3y"], 0.20, 0.10) if f.get("loan_cagr_3y") is not None else 0.5
    cg = 1.0
    if f.get("cre_growth_3y") is not None and (f.get("cre_to_capital") or 0) > 2.0:
        cg = ramp(f["cre_growth_3y"], 0.60, 0.30)
    q["B10_discipline"] = (ef + lg + cg) / 3
    # veto: bond losses above a quarter of equity is the SVB pattern; such a bank can't score high
    if f.get("unrealized_to_equity") is not None and f["unrealized_to_equity"] <= -0.25:
        det["bank_veto"] = "unrealized_losses_over_25pct_equity"
    return q, value, det


def insurance_scores(s, mcap, ty, sec, strict=True, ins=None, industry=""):
    q, value, det = _fin_common(s, mcap, ty, strict)
    from seekingalpha_quant.scoring.insurance import PC_INDUSTRIES
    if not strict or industry not in PC_INDUSTRIES:
        # life insurers: no combined ratio (benefits include reserve build-up); v2 has none
        return q, value, det
    m = ins or {}
    for k in ("median_combined_ratio", "worst_combined_ratio", "latest_combined_ratio", "median_loss_ratio",
              "reserve_dev", "float_cagr"):
        det[k] = m.get(k)
    # I1 underwriting profit (Buffett: combined ratio under 100%, also in bad years); no data -> 0.5
    if m.get("median_combined_ratio") is not None:
        q["I1_underwriting"] = 0.6 * ramp(m["median_combined_ratio"], 1.02, 0.95) + \
            0.4 * ramp(m["worst_combined_ratio"], 1.15, 1.02)
    else:
        q["I1_underwriting"] = 0.5
    # I2 honest reserves: prior-year claims coming in above what was booked is the classic blow-up
    q["I2_reserves"] = ramp(m["reserve_dev"], 0.03, -0.01) if m.get("reserve_dev") is not None else 0.5
    # I3 float growth (only worth having when underwriting is profitable)
    if m.get("float_cagr") is not None:
        q["I3_float_growth"] = ramp(m["float_cagr"], 0.0, 0.07) * (1.0 if q["I1_underwriting"] >= 0.5 else 0.5)
    else:
        q["I3_float_growth"] = 0.5
    return q, value, det

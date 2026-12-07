"""Underwriting metrics for property & casualty, specialty and reinsurance insurers (SEC XBRL).

Buffett on insurers: write business at an underwriting profit (combined ratio < 100%), keep
reserves honest (prior-year claims should not keep coming in higher than booked), and grow the
float (premiums held before claims are paid) at no cost.

  combined_ratio (operating)  (revenues - pretax income) / (revenues - investment income - gains)
                              = all non-investment costs / all non-investment revenue. Close to
                              the reported combined ratio; a bit higher (holding costs included).
  loss_ratio                  claims and claim expenses incurred / premiums earned
  reserve_dev                 prior-year claims development (+ = reserves were too low) / premiums
                              earned, summed over the years on file
  float_cagr                  growth of claims reserves + unearned premiums
Life insurers have no combined ratio (benefits include reserve build-up): not scored here.
"""
import statistics as st

from seekingalpha_quant.data.sec_facts import annual, by_year

PC_INDUSTRIES = {"Insurance - Property & Casualty", "Insurance - Specialty", "Insurance - Reinsurance",
                 "Insurance - Diversified", "Insurance"}

T = {
    "rev": ["Revenues"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"],
    "nii": ["NetInvestmentIncome", "InvestmentIncomeInterestAndDividend"],
    "gains": ["RealizedInvestmentGainsLosses", "GainLossOnInvestments",
              "MarketableSecuritiesRealizedGainLossExcludingOtherThanTemporaryImpairments",
              "DebtAndEquitySecuritiesGainLoss"],
    "prem": ["PremiumsEarnedNet", "PremiumsEarnedNetPropertyAndCasualty"],
    "claims": ["PolicyholderBenefitsAndClaimsIncurredNet", "IncurredClaimsPropertyCasualtyAndLiability",
               "LiabilityForUnpaidClaimsAndClaimsAdjustmentExpenseIncurredClaims1"],
    # Schedule VI (filed since ~2015); the rollforward tag before that
    "prior_dev": ["SupplementalInformationForPropertyCasualtyInsuranceUnderwritersPriorYearClaimsAndClaimsAdjustmentExpense",
                  "LiabilityForUnpaidClaimsAndClaimsAdjustmentExpenseIncurredClaimsPriorYears"],
}
T_INSTANT = {"reserves": ["LiabilityForClaimsAndClaimsAdjustmentExpense",
                          "LiabilityForUnpaidClaimsAndClaimsAdjustmentExpenseNet"],
             "unearned": ["UnearnedPremiums"]}


def metrics(facts, years=10):
    if not facts:
        return None
    s = {k: by_year(annual(facts, v)) for k, v in T.items()}
    s.update({k: by_year(annual(facts, v, instant=True)) for k, v in T_INSTANT.items()})
    yrs = sorted(s["prem"], reverse=True)[:years]
    if len(yrs) < 3:
        return None
    cr, lr = {}, {}
    for y in yrs:
        rev, pre, nii = s["rev"].get(y), s["pretax"].get(y), s["nii"].get(y)
        if rev and pre is not None and nii is not None:
            denom = rev - nii - (s["gains"].get(y) or 0.0)
            if denom > 0.3 * rev:          # mostly an underwriting business
                cr[y] = (rev - pre) / denom
        if s["claims"].get(y) is not None and s["prem"][y] > 0:
            lr[y] = s["claims"][y] / s["prem"][y]
    out = {"ins_years": len(yrs), "ins_cr_years": len(cr)}
    if cr:
        out["median_combined_ratio"] = st.median(cr.values())
        out["worst_combined_ratio"] = max(cr.values())
        out["latest_combined_ratio"] = cr[max(cr)]
    if lr:
        out["median_loss_ratio"] = st.median(lr.values())
    dev = [(s["prior_dev"][y], s["prem"][y]) for y in yrs if y in s["prior_dev"]]
    if dev:
        out["reserve_dev"] = sum(d for d, _ in dev) / sum(p for _, p in dev)
        out["reserve_dev_years"] = len(dev)
    fl = {y: (s["reserves"].get(y) or 0) + (s["unearned"].get(y) or 0) for y in yrs if y in s["reserves"]}
    if len(fl) >= 5:
        y1, y0 = max(fl), min(fl)
        if fl[y0] > 0 and fl[y1] > 0:
            out["float_cagr"] = (fl[y1] / fl[y0]) ** (1 / (y1 - y0)) - 1
    return out

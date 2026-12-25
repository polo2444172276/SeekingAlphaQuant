# JPM: SA quant grades vs our replica (2026-12-24)

- **SA**:
  - Quant **Hold 3.07**; SA Analysts Buy 3.58; Wall Street Buy 4.00.
  - Sector: Financials. Price $311.50.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_JPM/` (IMG_7524–7550, 27 files). Rank numbers not captured.
- **Ours**:
  - GICS Financials, 77 peers in our S&P 500 universe.
  - Overall Hold, score 53.0.
  - Sector-specific factor B+ (NIM proxy).

| factor | SA now (3M, 6M) | ours | ours re-ranked |
|---|---|---|---|
| Valuation | D- (D-, D-) | C+ | C |
| Growth | C (C-, D+) | B- | B- |
| Profitability | **F** (F, F) | B- | B |
| Momentum | B- (C+, C+) | C+ | C+ |
| Revisions | D+ (**A+**, B) | B- (proxy) | – |

## Findings

1. **Profitability F comes from one metric: cash from operations.**
   - JPM's other metrics are good: net margin 34.6 % A-, ROE 18.7 % A-, ROA 1.30 % C+, cash per share A+, net income per employee A-.
   - CFO is **−$84.2B, graded F** (sector median $254M; JPM's own 5-year average is −$28.5B).
   - The factor is F in all three snapshots (now, 3M, 6M).
   - This matches the other stocks: in every case so far the profitability grade followed the CFO grade (MU, HPE, F and KO all had CFO A+ and profitability A or A+).
   - So **CFO in dollars carries very large weight**, or works as a cap. For a bank, CFO swings with trading assets and deposits, so the grade is noise; SA does not special-case it.
   - Our replica has no CFO metric. That is the biggest single gap in profitability.
2. **SA drops metrics that don't apply to banks; we don't.**
   - SA shows "-" for all EV multiples, EV-based growth, gross, EBIT and EBITDA margin, FCF, ROTC, capex and asset turnover.
   - We still grade JPM on EV/Sales, EV/EBITDA, EBITDA growth, gross margin, EBITDA margin and ROIC.
   - Our P/CF is negative (−9.9) and graded **A**: the same negative-multiple bug as before.
3. **Valuation D- is mostly a universe effect.**
   - SA sector medians: P/E 9.9–10.8, P/B 1.22, P/S 2.82 (the Financials universe includes many small banks and insurers).
   - Our S&P 500 Financials median P/E is 13.0. JPM sits at that median for us, but at +20 to +40 % above it for SA.
   - SA's grades (P/E D / C-, P/S D, P/B D) are consistent with that.
4. **Growth: SA uses YoY and FWD only.**
   - Revenue YoY is **14.1 %** on SA against **3.3 %** in ours. Bank "revenue" is defined differently (SA probably uses net revenue; FMP's figure for banks differs).
   - Our 3-year and 5-year growth (A- each) lift our score. SA has no multi-year historical growth metrics.
   - EPS GAAP YoY +1.4 % D+, EPS FWD C-, EBIT FWD D+, DPS growth A-.
5. **Revisions D+: rank-of-up-share confirmed again, and it moves fast.**
   - 2 up / 11 down = **15 % up**, against a Financials median of 54 %. The grade is D+.
   - It was **A+ three months ago**. JPM missed Q3 on 10/13 (EPS −$0.19, revenue −$1.04B).
   - Note: the earnings summary box shows "EPS revisions ▲5 ▼4". That is a different count (next quarter); the grade uses FY1.
   - Our proxy gives B- because net upgrades are 0 against a median of 0. It has no information.
6. **Momentum: per-horizon grades agree, the universe does not.**
   - SA price returns: 3M −8.0 % B-, 6M −6.6 % B-, 9M +6.5 % B, 1Y −5.4 % C+.
   - Ours: −7.7 / −6.3 / +8.2 / −3.7. The 1Y gap of about 1.7 % is roughly the dividend yield (we use total return).
   - SA sector medians are −10.4 / −9.1 / +2.0 / −3.0; ours are +0.4 / +3.8 / +9.5 / 0.0. So JPM is above the median on SA and below it on ours.
   - Our extra 1M and YTD horizons are not in SA.
7. **Overall 3.07 supports the weak-factor penalty.**
   - JPM has three weak factors (F, D-, D+) and scores below the stocks with one weak factor (about 3.45).
   - The penalty looks cumulative: 0 weak factors gives 4.7–5.0, 1 gives about 3.45, 3 gives 3.07.

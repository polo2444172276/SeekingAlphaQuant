# F (Ford): SA quant grades vs our replica (2026-12-24)

- **SA**:
  - Quant **Strong Buy 4.71**; SA Analysts Hold 3.37; Wall Street Buy 3.76.
  - Consumer Discretionary / Automobile Manufacturers.
  - Ranked 211 of 4,306 overall, 27 of 475 in sector, 2 of 32 in industry.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_F/`.
- **Ours**: FMP Consumer Cyclical (51 peers); overall Hold (55).

| factor | SA now (3M, 6M) | ours | ours re-ranked |
|---|---|---|---|
| Valuation | A- (A+, A) | A- | A+ |
| Growth | B- (B-, C) | D | F |
| Profitability | **A+** (A+, A+) | D- | F |
| Momentum | B- (B-, B) | B- | B |
| Revisions | B+ (A-, B+) | A (proxy) | – |

Sector sizes: ranked 27 of 475 means SA's Consumer Discretionary universe has 475 names, against our 51. The whole-market universe is 4,306.

## Findings

1. **The overall rating is the clearest result.** Grades A-/B-/A+/B-/B+ with no factor below B- give a **Strong Buy 4.71**. NVDA (B+/A+/A+/D+/B) scored only 3.48.
   - All four stocks fit one rule: the worst factor sets the ceiling.
   - Stocks with one factor at D+ or worse sit at about 3.4–3.5. Ford, with none below B-, gets 4.7.
   - An equal-weight average cannot produce this. Model it as a minimum-weighted or penalised combination when fitting.
2. **Profitability A+ against mostly D metrics is the biggest anomaly so far.**
   - Ford's metric grades: gross margin F, EBIT margin D, EBITDA margin D+, net margin D, FCF margin D-, ROE D-, ROTC D, ROA D, capex/sales B+, asset turnover D+, cash from operations **A+** ($15.0B), cash per share B, net income per employee D-.
   - Yet the factor grade is A+ and has been A+ for 6 months.
   - Hypothesis: SA's profitability factor leans heavily on absolute size, i.e. cash from operations in dollars. NVDA ($159B), KO ($16B) and APP ($4.9B) also show CFO A/A+ and profitability A+.
   - Test on ICHR: a small cap with little CFO.
3. **SA drops non-meaningful metrics; we rank them as values.**
   - SA shows P/E GAAP TTM as NM and PEG GAAP TTM as "–". Both are ungraded and left out of the factor.
   - **Our bug**: a negative P/E (−6.5) and a negative EV/EBITDA (−145) rank as the *cheapest*, so both get A+, and PEG = 0 gets A-. Negative or zero multiples must become NaN before ranking.
   - In growth, EPS growth with a negative base is NM at SA. We rank −239 % etc. as F, which drags our growth to D/F against SA's B-.
4. **SA's growth uses forward and long-term items that rescue Ford.** EPS long-term growth 24.9 % gets A, ROE growth FWD gets B and capex growth gets B. Our trailing-only metrics are all negative.
5. **EBITDA is badly off in our data.** Our EBITDA margin is −0.7 %, SA's is +4.2 %. This confirms again that FMP's EBITDA is unreliable. Rebuild it as EBIT + D&A from the statements.
6. **Momentum matches well**:
   - SA: 3M 1.2 %, 6M −7.9 %, 9M 7.7 %, 1Y −4.6 %. Ours: 2.3 %, −7.6 %, 13.8 %, −0.2 %.
   - Ours runs higher by roughly Ford's 4.7 % dividend yield over 1Y, which confirms again that we use total return and SA uses price return. 9M is again the odd one out.
   - SA's Consumer Discretionary medians are all negative (−3.7 / −11.3 / −4.3 / −10.4 %), consistent with a broad small-cap universe.
7. **Revisions are not a monotone function of the up-share gap.**
   - Ford: 14 up / 2 down = 87.5 % up vs a 33.7 % sector median, +160 % → **B+**. APP's +101 % got A-.
   - So the gap to the sector median is not enough. The number of revisions (APP 26, F 16) or the down-share probably also counts.
   - This replaces the "monotone" claim in APP.md.

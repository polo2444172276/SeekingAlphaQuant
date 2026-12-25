# HPE: SA quant grades vs our replica (2026-12-24)

- **SA**:
  - Quant **Strong Buy 4.95**, the highest of the 5 stocks so far. SA Analysts Buy 4.00; Wall Street Buy 4.04.
  - Sector: Information Technology.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_HPE/` (32 files, IMG_7446–7477). The rank box was not captured.
- **Ours**:
  - FMP Technology (89 peers); GICS IT (73 peers).
  - Overall Buy (62.4).

| factor | SA now (3M, 6M) | ours | ours re-ranked (FMP / GICS) |
|---|---|---|---|
| Valuation | B (D, C) | A- | A / A+ |
| Growth | B+ (A-, B+) | B+ | A- |
| Profitability | **A** (A, A) | C- | D+ / D |
| Momentum | A (A+, A) | B+ | A- |
| Revisions | A+ (B+, A) | B- (proxy) | – |

## Findings

1. **Overall rating vs the weakest factor, now 5 stocks.** The pattern is monotone:

   | stock | weakest factor | rating |
   |---|---|---|
   | HPE | B | 4.95 |
   | F | B- | 4.71 |
   | NVDA | D+ | 3.48 |
   | KO | F | 3.47 |
   | APP | D- | 3.43 |

   HPE's other grades (B+/A/A/A+) are not better than NVDA's (A+/A+/B+/B), yet HPE rates 1.5 points higher. The weakest factor is the main driver.
2. **Profitability: the cash-from-operations signal again.**
   - Metric grades are mostly B: gross margin C-, EBIT margin B, EBITDA margin B, net margin B, levered FCF margin C, ROE B+, ROTC B, ROA B, capex/sales B+, asset turnover C, cash per share B+, net income per employee A-.
   - **CFO $6.57B gets A+** against a sector median of **$139M** (+4,611 %). The factor is A, above the metric average.
   - All 5 stocks now have CFO A/A+ and profitability A/A+, even Ford with D metrics. Absolute size (CFO in dollars) seems to carry large weight, or the factor is a model where size dominates.
   - We give C-: our 89 S&P tech peers have much higher margins than SA's ~600-name IT universe. SA's sector medians are EBIT margin 8.8 %, net margin 6.2 %, ROE 8.2 %, ROA 3.4 %. **The universe matters most here.**
3. **Revisions grade = rank of the up-share, not "% diff to sector".**
   - HPE: 21 up / 0 down (100 %). The IT sector median is **86.8 % up**, so the gap is only +15 %, but the grade is **A+**.
   - Ford's +160 % got B+; APP's +101 % got A-.
   - So the % diff column is display only. The grade is most likely the percentile of the up-share (or of up minus down) within the sector. 100 % is the ceiling, and many stocks sit there.
   - The count may break ties: HPE has 21, F 16 at 87.5 %.
   - Medians differ hugely by sector and season: IT 86.8 % up, Consumer Discretionary 33.7 %.
   - 5-year average up-share is 64.5 %, now +55 %.
4. **Valuation B despite mostly A-/A metrics.**
   - P/E non-GAAP TTM/FWD 12.8/9.7 (A-/A), GAAP 16.6/12.5 (A-/A), PEG FWD 0.36 A, EV/Sales B/B+, EV/EBITDA A-/A-, EV/EBIT B+/A, P/S B+/B+, P/B B-/B+, P/CF B+/A, dividend yield C+. Every multiple is 25–65 % below the sector median.
   - Against HPE's own 5-year averages: EV/Sales +38 %, P/B +93 %, P/S +61 %, P/CF +54 %.
   - The valuation factor was **D 3 months ago**, before a −20 % price move.
   - Hypothesis: the factor also scores the stock against its own history. That would explain B rather than A, as with the revisions "5Y avg" column. Test on other names: KO's F valuation could also reflect its own history.
5. **Growth matches** (B+ both). SA uses YoY *and* FWD values plus FCF, OCF, ROE and working-capital growth. NM values (EPS diluted YoY, EPS GAAP YoY/FWD) are excluded, as for F.
6. **Momentum matches closely**:
   - SA price returns: 3M −19.8 %, 6M +4.5 %, 9M +113.1 %, 1Y +108.4 %. Ours: −20.1 %, +8.9 %, +103 %, +110 %.
   - The 6M and 9M windows differ again, as for APP and F, so SA's window edges are not the same as ours.
   - SA's IT sector medians: −13.7 %, −16.8 %, +3.0 %, −0.9 %.
7. **Valuation and profitability are also not a simple metric average** for HPE: the factor is below the metric average for valuation and growth, and above it for profitability. A fitted weighted model, or a separate re-rank of the composite, is needed.

## Dividend scorecards (IMG_7478–7495; not part of the quant rating)

- Grades: Div Yield B+, Div Safety B, Div Growth D-, Consistency C-.
  - Consistency: 4 years of growth C+ (sector median 2.9); 11 years of payments C- (sector median 13).
- **Dividend growth D- while its metrics are mostly B/A-**:
  - 1Y TTM 9.6 % B, DPS growth FWD 11.3 % B+, FY1–FY3 B-, 3Y B-, 5Y C-, 10Y A-, revenue FWD B+, EPS FWD A-, FCF/share FWD A.
  - The clearest case yet that a factor grade is not an average of the visible metric grades.
  - Ford's dividend growth was also D- with D metrics. Hidden inputs (90-day coefficient of variation, degree of operating leverage, log price, return on net tangible assets) are listed with "–" for HPE's values. Missing inputs may also be scored as worst.
- Dividend safety again reuses profitability and leverage items (net margin, ROE, CFO, debt ratios, pension status −$74M D+) plus CAPM alpha 1.35 % A and active institutional ownership 72 % B.
- Dividend yield: SA uses forward FCF yield (8.47 % A-) and FY1 operating earnings yield (13.6 % A). These forward yields would also be good inputs for our valuation factor.

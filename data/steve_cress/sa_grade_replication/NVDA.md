# NVDA: SA quant grades vs our replica (2026-12-24)

- **SA** (screenshots in `docs/seekingalpha/articles/2026-12-24_quant_grades_NVDA/`, as of 12-24): Quant rating **Hold 3.48**.
- **Ours** (snapshot 12-24, S&P 500 Technology, 89 peers): overall Buy (65).

| factor | SA now (3M, 6M) | ours | ours, composite re-ranked within the sector |
|---|---|---|---|
| Valuation | **B+** (C-, D-) | C+ | C+ |
| Growth | A+ (A+, A+) | A | **A+** |
| Profitability | A+ (A+, A+) | A | A |
| Momentum | D+ (B, B-) | D | D- |
| Revisions | B (B, B-) | C+ (proxy) | – |

## Findings
1. **Our trailing (TTM) inputs match SA closely:**
   - P/E 15.27 vs SA 15.13; P/S 9.47 vs 9.43; P/B 12.91 vs 12.71; P/CF 21.66 vs 21.33.
   - Gross, operating and net margins and ROA are identical.
   - They differ on EBITDA margin (76.2 % vs 67.2 %), ROE (107 % vs 117 %), revenue growth YoY (65.5 % fiscal-year vs SA 93.3 %) and EBITDA growth (68 % vs 116 %).
2. **A factor grade is not the average of its metric grades.**
   - Average SA metric grade:

     | factor | metrics | average metric grade | SA factor grade |
     |---|---|---|---|
     | Valuation | 19 | C+ | B+ |
     | Growth | 21 | A- | A+ |
     | Profitability | 13 | A | A+ |
     | Momentum | 4 | C- | D+ |

   - Hypothesis: SA re-ranks the composite score within the sector, which spreads grades out.
     Re-ranking our growth composite gives A+, matching SA.
3. **Valuation:** SA likely weights earnings multiples more than sales and book multiples.
   - SA lists 19 metrics, TTM and forward, GAAP and non-GAAP.
   - Earnings-based (P/E ×4, PEG ×2, EV/EBITDA ×2, EV/EBIT ×2): mostly A/A-/B+/B. Average ≈ B+, which matches the factor grade.
   - Sales, book and cash-flow multiples plus dividend yield: mostly D.
   - We have 1 P/E and 1 PEG among 7 metrics, so sales and book multiples dominate (our grade C+).
4. **Momentum:**
   - SA uses only 3M, 6M, 9M and 1Y price performance; no 1M, no YTD. Values match ours within 1–3 points (dates differ by about a day).
   - SA's metric grades are milder than our percentiles (3M −37.6 %: SA D+, our 9th percentile = D-). That is consistent with a broader peer universe (all US IT stocks, including small caps).
5. **Revisions:**
   - SA uses FY1 EPS revisions over 90 days, as the *share* of revisions that are up (45 up = 95.7 %) or down (2 = 4.3 %), against the sector median (86.9 % / 13.4 %). It also shows the stock's own 5-year average.
   - Our proxy (analyst rating changes: +1 in 1M, −8 in 3M) is unrelated.
6. **Overall rating:** with grades B+/A+/A+/D+/B, an equal-weight average would be a Buy, yet SA gives Hold 3.48.
   Momentum (or a rule on weak momentum) carries more weight than equal. Fit the weights once all 10 stocks are in.

# KO: SA quant grades vs our replica (2026-12-24)

- **SA**: Quant **Hold 3.47**, Consumer Staples, ranked 824 of 4,307.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_KO/`.
- **Ours**: snapshot of 12-24, FMP Consumer Defensive, 33 S&P 500 peers. Overall Hold (53.7).

| factor | SA now (3M, 6M) | SA avg metric grade | ours | ours re-ranked |
|---|---|---|---|---|
| Valuation | **F** (F, D-) | D- (19 metrics) | D | **D-** |
| Growth | B+ (B, B-) | B (20) | **B+** | A- |
| Profitability | A+ (A+, A+) | A- (13) | A- | **A+** |
| Momentum | A- (A, A-) | A- (4) | B+ | **A-** |
| Revisions | A+ (A-, A-) | – | B- (proxy) | – |

SA also shows four dividend grades: Yield D+, Safety B+, Growth A, Consistency A+ (64 years). They are not part of the Quant rating.

## Findings

1. **Re-ranking the composite fits again.** On KO it matches SA on profitability and momentum and moves valuation toward SA's F. Growth matches without re-ranking. On NVDA it matched growth only. SA's factor grades are more extreme than the average of its metric grades on every factor of both stocks except KO momentum.
2. **Overall rating: a weak factor caps the score.** KO's grades are F/B+/A+/A-/A+ and it scores 3.47; NVDA's are B+/A+/A+/D+/B and it scores 3.48. Both are Holds. An equal-weight average would make both Buys. The common feature is one very weak factor: valuation F for KO, momentum D+ for NVDA. Hypothesis: a weak factor (around D+ or below) pulls the rating down non-linearly, or caps it. Test this on F, MU and ICHR.
3. **Momentum uses price return, not total return.**
   - Ours runs above SA by 1.5–3.3 points: 6M 18.3 vs 16.7, 9M 28.2 vs 26.0, 1Y 37.5 vs 34.2.
   - The gap is roughly KO's dividend yield; on NVDA (0.5 % yield) the two matched.
   - We use `adj_close`, so we should switch to `close` for momentum.
4. **Two systematic data definitions are confirmed on both stocks:**
   - Revenue growth YoY: SA uses TTM vs prior TTM (KO 7.11 %); we use the last fiscal year (1.87 %).
   - EBITDA: ours is higher on both stocks (KO margin 40.0 % vs 34.2 %, NVDA 76 % vs 67 %), so our EV/EBITDA is too low. FMP's EBITDA likely includes other income. We should rebuild it as operating income + D&A.
5. **The other trailing inputs match:**
   - P/E 27.65 vs 27.61, P/S 7.92 vs 7.89, P/B 10.83 vs 10.77, P/CF 24.93 vs 24.81.
   - Gross margin, net margin and ROA are identical; ROE is 42.0 vs 42.6.
6. **Revisions:**
   - SA counts FY1 EPS revisions over the last 90 days: 24 up, 0 down (100 % up), against a sector median of only 28 % up.
   - The sector median makes the grade relative to how revisions are running in the sector, so 100 % up in a sector where most revisions are down gives A+.
   - Our analyst-rating proxy shows 0/0 = B-.
   - The "▲11 ▼4" in the upcoming-quarter box is a different measure (next-quarter EPS) and is not used in the grade.

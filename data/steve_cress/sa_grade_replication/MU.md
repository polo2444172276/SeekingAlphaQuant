# MU: SA quant grades vs our replica (2026-12-24)

- **SA**:
  - Quant **Strong Buy 4.99**; SA Analysts Buy 3.83; Wall Street Strong Buy 4.55.
  - Sector: Information Technology. Price $760.19, 1Y +165 %.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_MU/` (IMG_7498–7523, 26 files).
  - The rank numbers were not captured.
- **Ours**: GICS IT (73 peers); overall Buy (74.9).

| factor | SA now (3M, 6M) | ours | ours re-ranked |
|---|---|---|---|
| Valuation | A (A, B+) | B+ | A |
| Growth | A+ (A+, A+) | A | A+ |
| Profitability | A+ (A+, A+) | A | A+ |
| Momentum | A (A+, A+) | B | B+ |
| Revisions | B- (B, B-) | D (proxy) | – |

## Findings

1. **Refines the overall-rating rule.**
   - MU's weakest factor is B-, the same as Ford's, yet MU scores 4.99 against Ford's 4.71.
   - So the rating is not set by the minimum alone. It behaves like an average of the factors plus a strong penalty for any grade at about D+ or below:
     - NVDA, KO and APP each have one such grade and sit at about 3.45.
     - F, HPE and MU have none, and their order follows the average (F < HPE < MU).
2. **Valuation A, earnings multiples dominate, and NM is not used.**
   - P/E 6.9 / 4.2 / 6.9 / 4.2, PEG 0.01 / 0.07, EV/EBITDA, EV/EBIT and P/CF all A or A+.
   - EV/Sales C/C+, P/S C-/C+ and P/B C-/B- barely pull it down. Dividend yield F, 0.07 %.
   - Against MU's own 5-year average, the multiples are far below (P/E −62 %, EV/EBITDA −72 %). That is consistent with the "own-history" idea from HPE.
   - Our re-ranked A matches.
3. **Growth and profitability are all A+ metrics** (revenue YoY +333 %, EBIT margin 79.7 %, ROE 104 %). Both match after re-ranking. Not informative; an easy case.
4. **Revisions confirm the "rank of the up-share" model.**
   - MU: 27 up / 3 down = **90 % up**, against the IT sector median of 86.8 %. The gap is +3.7 %, and the grade is **B-**.
   - HPE in the same sector, at 100 % up (21/0), got **A+**.
   - So in IT, where most stocks are near 100 % up after a strong earnings season, 90 % only reaches about the 60th percentile.
   - The grade is a within-sector rank of the up-share; the "% diff" column does not drive it.
   - MU's own 5-year average up-share is 60 % (+50 % now).
   - Ours gives D because we use a different proxy (EPS estimate drift).
5. **Momentum A with two C grades: the long horizons weigh more.**
   - SA price returns: 3M −29.7 % C-, 6M −27.5 % C, 9M +92.2 % A, 1Y +165.2 % A+. The factor is A, above the simple average (about B).
   - HPE had the same shape (C / B / A / A+ → A), Ford B- / B- / B / B → B-, and APP an average-like B.
   - So 9M and 1Y probably carry more weight, or the factor is a re-rank of a composite that rewards extreme 1Y moves.
   - Ours: −28.3 % / −36.1 % / +118 % / +171 %. 3M and 1Y match; **6M and 9M are off again** (−36 vs −28, +118 vs +92). This happened for APP, F and HPE too: SA's 6M/9M windows are not 126/189 trading days back. Probably a calendar-month anchor, but to be fitted.
6. **Profitability**: cash per share $55.06 A+ (sector median 2.44); net income per employee $2.08M A+. CFO $129.5B against a sector median of $139M. Everything is A+, so this case says nothing about the CFO-size hypothesis.

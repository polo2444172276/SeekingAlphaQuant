# APP: SA quant grades vs our replica (2026-12-24), partial

- Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_APP/`.
- Received so far: Profitability, Momentum, Revisions and the TTM growth-rates box.
- **Missing:** the ratings summary (quant score and the 5 grades), the Valuation table and the Growth grade table.
- SA sector: **Communication Services** (GICS). FMP files APP under Technology.

| factor | SA | ours, FMP Technology (89 peers) | ours, GICS Comm Services (24 S&P peers) |
|---|---|---|---|
| Valuation | ? | C- (re-ranked D) | D (re-ranked D-) |
| Growth | ? | A | A |
| Profitability | A+ | A+ | A+ |
| Momentum | B | B- (re-ranked B) | A- (re-ranked A) |
| Revisions | A- | – | – |

## Findings

1. **The sector label matters most for valuation.**
   - Moving APP from Technology to Communication Services pulls its P/E grade from C to D- and its PEG from C+ to D+, because Comm Services multiples are lower.
   - Growth and profitability barely move, since APP is extreme in either sector.
2. **The peer universe sets the sector medians.**
   - SA's Comm Services momentum medians are slightly negative: 3M −0.5 %, 6M −1.8 %, 9M −2.4 %, 1Y −2.4 %. The median of our 24 S&P Comm Services names is far higher.
   - SA's universe includes hundreds of small media and telecom names.
   - In the S&P-only peer group APP looks only average, so we grade its momentum too high (A-/A vs SA's B).
3. **Momentum values:**
   - 3M 61.8 vs ours 61.5, and 1Y −30.5 vs −30.6: these match.
   - 6M 8.8 vs 13.2 and 9M 16.0 vs 29.0: these do not. APP is very volatile, so the choice of start date (calendar months vs a trading-day count) moves the numbers a lot. The window definition needs checking.
   - SA's momentum grade B equals the average of its 4 metric grades (A+, B, B, C-). This is the first case where the factor grade is not more extreme than the metric average.
4. **Revisions grade vs "% diff to sector":**
   - FY1 revisions: 26 up, 0 down (100 % up) against a sector median of 49.9 % up, which is +101 % → A-.
   - Across the stocks so far: KO +257 % → A+, APP +101 % → A-, NVDA +10 % → B.
   - The grade is monotone in the % difference to the sector median of the up-share. Our proxy should be rebuilt on this.
5. **Data definitions, confirmed for the third time:**
   - Revenue growth YoY: SA uses TTM (57.8 %); we use the fiscal year (70 %).
   - EBITDA margin: ours is higher again (82.4 % vs 79.4 %).
   - Net margin matches (65.9 %).
   - ROE differs: SA 210 % vs ours 183 %. The equity denominator is probably defined differently (average vs ending equity).
6. **New:** SA's profitability page also shows each metric against APP's **own 5-year average** (e.g. EBIT margin +150 % above its 5Y average). That comparison column is display-only for now; whether it feeds the grade is unknown.

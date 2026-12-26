# ICHR: SA quant grades (2026-12-24)

- **SA**:
  - Quant **Hold 3.26**; SA Analysts Buy 4.11; Wall Street Strong Buy 4.87.
  - Sector: Information Technology; industry: Semiconductor Materials & Equipment.
  - Rank 1433 / 4305 overall, 217 / 546 in sector. Price $28.33.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_ICHR/` (IMG_7639–7654 and IMG_7661–7671, 27 files).
- **Ours**: no replica. ICHR is a small cap outside our S&P 500 snapshot. That is code-change item 9 (wider universe).

| factor | SA now | 3M ago | 6M ago |
|---|---|---|---|
| Valuation | **A+** | A+ | C+ |
| Growth | **A+** | A+ | A+ |
| Profitability | **D+** | D+ | D+ |
| Momentum | **D+** | A | A+ |
| Revisions | **A+** | A- | B |

## Findings

1. **Profitability D+ is the 10th CFO case, and the first from the low side.**
   - Metrics:

     | metric | value | grade |
     |---|---|---|
     | gross margin | 15.3 % | D- |
     | EBIT margin | 4.4 % | C |
     | EBITDA margin | 7.2 % | C |
     | net margin | 0.3 % | C- |
     | levered FCF margin | −4.7 % | D |
     | ROE | 0.45 % | C |
     | ROTC | 3.2 % | C+ |
     | ROA | 0.29 % | C |
     | capex/sales | – | B- |
     | asset turnover | – | A- |
     | cash per share | – | B+ |
     | net income per employee | – | C |

   - **CFO −$38.5M is graded D-** (sector median +$140M). The factor is **D+**.
   - The metric average is about C. Like the other nine cases, the factor follows the CFO grade, here pulled down.
   - A tiny but positive CFO would probably also grade poorly, since CFO in dollars is a size proxy. This supports the size effect we expected for small caps.
   - The oddities are notable too: a 0.45 % ROE is graded C, and net income per employee of $1.9K is graded C. The IT sector must have a long tail of loss-makers, so near-zero values sit mid-distribution.
2. **Valuation A+ with an earnings-multiple mix that averages about B.**
   - P/E: non-GAAP TTM 25.1 **C**, FWD 15.4 B; GAAP TTM 286 **F**, GAAP FWD C+.
   - PEG FWD 0.22 **A+**.
   - EV/Sales A- / A, EV/EBITDA B+ / B+, EV/EBIT B- / B+, P/S A- / A-, P/B A- / A. P/CF is NM.
   - The plain average is about B+, but the factor is **A+**.
   - Every 5Y comparison is far below its own history: P/E −59 % / −68 %, EV/EBITDA −67 % / −47 %, EV/EBIT −59 %, P/S −18 % / −22 %, P/B −31 %.
   - This is the 4th case pointing to an **own-history component**:
     - MU: far below its history, factor A.
     - ICHR: far below its history, factor A+.
     - HPE and XOM: above their history, factor below the metric average.
   - The 6M-ago C+ → 3M A+ jump is consistent with the price falling 50–68 % while history stayed high.
3. **Growth A+ is driven by forward metrics.**
   - Revenue YoY 15.2 % C+, FWD 24.2 % B+.
   - EBITDA YoY 915 % A+, FWD 68 % A; EBIT FWD 107 % A+; EPS diluted FWD 168 % A+; EPS LT growth 70 % A.
   - OCF FWD B-, ROE FWD A+, working capital A-, capex growth −22.9 % D.
   - Every YoY metric with a negative base is NM and excluded, not graded. SA drops NM entries rather than scoring them (code-change item 10).
   - The factor A+ sits well above the metric average again. Extreme forward values look heavily weighted, or the score is a mean of capped z-scores rather than of grades.
4. **Momentum D+: 1Y A- does not rescue it, so the short horizons count.**
   - SA price returns: 3M −49.8 % D-, 6M −68.3 % D-, 9M −44.6 % D, 1Y +50.5 % A-.
   - IT medians: −13.6 % / −16.3 % / +2.5 % / −0.8 %.
   - The factor is D+, roughly the plain average (D-, D-, D, A- ≈ D+).
   - MU (C- / C / A / A+ → A) suggested long horizons weigh more. ICHR suggests a closer-to-equal weighting.
   - A possible reconciliation: the grades are averaged as scores, not as letters, and the D-range floor (percentiles near 0) drags more.
   - The 9M median of +2.5 % against 3M/6M medians of −14 % / −16 % shows an IT sell-off over the last six months.
5. **Revisions A+:**
   - 7 up / 0 down = 100 %, against an IT median of 86.2 %.
   - HPE had the same 100 % in IT and got A+. XOM had 100 % in Energy (median 79.9 %) and got A-.
   - So the tie handling is **sector-dependent**. A plausible mechanism: percentile with average tie rank. Where many Energy names sit at 100 %, the tied rank is lower, about A-. In IT fewer names are tied at 100 %, so they rank about A+.
   - This is still to be checked against the full distribution.
6. **Overall 3.26 fits the D-cap model.**
   - Two factors at D+ (profitability, momentum) and three at A+.
   - The score is below the 3.43–3.49 single-D cluster, as with PLD (2.97) and JPM (3.07).
   - Tentative rule: **one D-range factor caps the rating at about 3.49; each further weak factor pulls it lower.** The A+ factors do not offset the weak ones.

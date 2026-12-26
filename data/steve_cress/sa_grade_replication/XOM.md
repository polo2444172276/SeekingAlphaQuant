# XOM: SA quant grades vs our replica (2026-12-24)

- **SA**:
  - Quant **Hold 3.49**; SA Analysts Buy 3.50; Wall Street Buy 3.66.
  - Sector: Energy. Price $160.16, 1Y +34.3 %.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_XOM/` (IMG_7619–7638, 20 files).
  - Not captured: the growth metric page and the rank numbers.
- **Ours**: GICS Energy, 21 peers. Overall Hold, score 50.0.

| factor | SA now (3M, 6M) | ours | ours re-ranked |
|---|---|---|---|
| Valuation | D (D-, D+) | C+ | C |
| Growth | C (C-, C) | C | D+ |
| Profitability | **A+** (A+, A+) | C | C |
| Momentum | B+ (B-, C) | B- | C+ |
| Revisions | A- (B-, B) | B+ (proxy) | – |

## Findings

1. **Profitability A+ with mediocre metrics: the clearest CFO case so far.**
   - Visible metrics: gross margin 29.8 % **C-**, EBIT margin C, EBITDA margin C, net margin B-, FCF margin C+, ROE B, ROTC B+, ROA B+, capex/sales D+, asset turnover A-, cash per share B+, net income per employee B+. Their average is about **B- / C+**.
   - **CFO $70.6B is A+** (sector median $637M). The factor is **A+**, in all three snapshots.
   - Our C comes from the margins alone; we have no CFO metric.
   - Tally across 9 stocks: profitability follows the CFO grade every time (JPM: CFO F gave profitability F; XOM: CFO A+ with C margins gave A+).
   - So **CFO in dollars (a size proxy) is the dominant input** of SA profitability.
2. **Valuation D, below the metric average again.**
   - The rows are mostly C: P/E C / C / C- / C+, PEG C- / C+, EV/Sales B- / B-, EV/EBITDA C- / C-, EV/EBIT C / B-, P/S C / C+, P/B D+ / D+, P/CF D / D+, dividend yield C-. The average is about C, but the factor is **D**.
   - XOM is above its own 5-year averages on most multiples (P/E GAAP +15 %, EV/EBITDA +12 %, EV/Sales +18 %).
   - So this is the third case after HPE (above its own history, factor below the metric average) and MU (far below its history, factor A). That supports an **own-history component** in valuation.
   - P/CF and P/B being weighted up is the alternative explanation.
3. **Momentum B+: we nearly match.**
   - SA price returns: 3M −1.2 % B+, 6M +17.0 % A-, 9M −3.2 % B, 1Y +34.3 % B.
   - Ours: −0.7 / +17.8 / −1.4 / +37.8 %. The 1Y gap of 3.5 % is about the 2.6 % dividend yield plus the window edge. 9M is off again.
   - SA Energy medians are −8.1 / +0.4 / −8.0 / +22.5 %, below ours (−2.7 / +4.3 / +0.6 / +33.4 %).
4. **Revisions A-: 100 % up is not automatically A+.**
   - 18 up / 0 down = 100 % up, against an Energy median of 79.9 %. The grade is **A-**. HPE, also at 100 % up (21 / 0, IT median 86.8 %), got A+.
   - So ties at 100 % are broken by something: probably the number of revisions, or a tie-averaged rank where many peers sit at 100 %. Revisions are still the up-share percentile, with tie handling to be fitted.
   - 3M ago the grade was B-. XOM beat revenue by $10.3B last quarter.
5. **Overall 3.49: any factor at D+ or worse caps the rating just below Buy (3.5).**
   - Stocks with exactly one factor ≤ D+ and strong others: NVDA 3.48 (momentum D+), KO 3.47 (valuation F), APP 3.43 (D-), XOM 3.49 (D).
   - All sit just under the 3.5 Buy threshold, whatever the other grades (XOM has A+ / A- / B+). That looks like a **hard cap**, not an average.
   - When the other factors are also weak, the score falls below the cap: PLD 2.97 (C, B-), JPM 3.07 (F, D-, D+).
   - Without any D-range factor, scores are 4.7–5.0 (F, HPE, MU).
   - Working model: `rating = min(f(weighted factor average), 3.49 if any factor ≤ D+)`.

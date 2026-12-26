# PLD: SA quant grades vs our replica (2026-12-24), partial

- **SA**:
  - Quant **Hold 2.97**; SA Analysts Buy 3.80; Wall Street Buy 4.29.
  - Sector: Real Estate. Price $133.04, 1Y +3.0 %.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_PLD/` (IMG_7591–7606).
  - Not yet captured: the rest of profitability (margins, ROE and the sector-median column), momentum, revisions and the rank box.
- **Ours**:
  - GICS Real Estate, 30 peers.
  - Overall **Buy 61**, against SA's Hold.
  - Sector-specific factor A (FFO margin).

| factor | SA now (3M, 6M) | ours | ours re-ranked |
|---|---|---|---|
| Valuation | D- (D-, D-) | C- | D+ |
| Growth | B+ (B+, B+) | B- | B- |
| Profitability | A (A, A) | B+ | A |
| Momentum | C (B, B) | C | C |
| Revisions | B- (A-, A-) | B+ (proxy) | – |

## Findings so far

1. **SA uses a REIT-specific metric set.**
   - **Valuation** adds P/FFO 21.6 and P/AFFO 24.8 (all **D-**, sector median about 14), price / rental revenue F, and dividend yield (D, 4 rows). It even includes leverage: debt/equity B+, net long debt/assets B, debt/capital B+.
   - P/E non-GAAP 30.0 is only C+ (median 29.4). So the FFO multiples, P/S and EV/EBITDA (D-) drive the D-.
   - We have no P/FFO. Our P/E and P/B (both B-) hold our score up at C-.
   - **Growth** uses about 35 rows: AFFO, FFO, dividend, EBITDA, revenue and "total operating revenue" growth, each at 3Y / 5Y / YoY / FWD.
   - **Profitability** uses AFFO payout ratios, AFFO / revenue, AFFO yield, cash dividend payout and CFO.
2. **The growth factor sits above the metric average again.**
   - The rows range from F/D (total operating revenue growth −19 % on a 3Y CAGR, probably a data artefact) and D+ (AFFO YoY / 3Y) to A (dividend 10Y CAGR 9.8 %, 13 years of dividend growth).
   - The simple average is about B- / C+, but the factor is **B+**. That is the same pattern as profitability on HPE and F: either heavy weights on a subset (FFO and forward growth?) or a non-linear aggregation.
3. **Profitability A with weak visible metrics; CFO A+ again.**
   - Visible metrics: AFFO payout D+ / D+, AFFO yield D-, asset turnover D, cash dividend payout C, AFFO / revenue B+, and **CFO $5.55B A+**.
   - The rest of the table (margins, ROE) is not captured yet, but this is now the 7th of 8 stocks where profitability follows the CFO grade. JPM, with CFO F, had profitability F.
4. **The overall rating needs the factor level, not only the count of weak factors.**
   - PLD has one weak factor (D-) plus C, B-, B+, A, and scores **2.97**.
   - NVDA, KO and APP also had one weak factor but higher other grades, and scored about 3.45.
   - JPM (F, D-, D+, C, B-) scored 3.07.
   - So the rating looks like a weighted average with very heavy penalties for grades below about C-, not a count.
5. **Our overall Buy vs SA's Hold** comes mainly from our sector-specific factor (A) and from our valuation being too lenient (no P/FFO).

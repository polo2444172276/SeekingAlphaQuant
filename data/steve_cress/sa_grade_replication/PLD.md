# PLD: SA quant grades vs our replica (2026-12-24)

- **SA**:
  - Quant **Hold 2.97**; SA Analysts Buy 3.80; Wall Street Buy 4.29.
  - Sector: Real Estate. Price $133.04, 1Y +3.0 %.
  - Screenshots: `docs/seekingalpha/articles/2026-12-24_quant_grades_PLD/` (IMG_7591–7618, 28 files). Rank box not captured.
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

## Findings

1. **SA uses a REIT-specific metric set.**
   - **Valuation** adds P/FFO 21.6 and P/AFFO 24.8 (all **D-**, sector median about 14), price / rental revenue F, and dividend yield (D, 4 rows). It even includes leverage: debt/equity B+, net long debt/assets B, debt/capital B+.
   - P/E non-GAAP 30.0 is only C+ (median 29.4). So the FFO multiples, P/S and EV/EBITDA (D-) drive the D-.
   - We have no P/FFO. Our P/E and P/B (both B-) hold our score up at C-.
   - **Growth** uses about 35 rows: AFFO, FFO, dividend, EBITDA, revenue and "total operating revenue" growth, each at 3Y / 5Y / YoY / FWD.
   - **Profitability** uses AFFO payout ratios, AFFO / revenue, AFFO yield, cash dividend payout and CFO.
2. **The growth factor sits above the metric average again.**
   - The rows range from F/D (total operating revenue growth −19 % on a 3Y CAGR, probably a data artefact) and D+ (AFFO YoY / 3Y) to A (dividend 10Y CAGR 9.8 %, 13 years of dividend growth).
   - The simple average is about B- / C+, but the factor is **B+**. That is the same pattern as profitability on HPE and F: either heavy weights on a subset (FFO and forward growth?) or a non-linear aggregation.
3. **Profitability A: about 30 rows, CFO A+ again.**
   - Payout ratios and yields are weak: AFFO payout D+ / D+, FFO payout C / C+, AFFO yield D-, FFO yield D-, asset turnover D.
   - Margins and coverage are good: EBIT 41.5 % A-, EBITDA 69.8 % A-, net margin 43.1 % A, FFO / revenue A, levered FCF margin A, interest coverage A-, ROA B+, ROE 7.9 % B, ROTC B-.
   - **CFO $5.55B is A+** (sector median $314M).
   - The visible average is roughly B / B+, but the factor is A.
   - This is the 8th of 8 stocks where profitability follows the CFO grade (JPM: CFO F gave profitability F).
4. **Revisions use FFO revisions for REITs.**
   - EPS FY1: 4 up / 0 down = 100 % up, against a sector median of 48.8 %. On its own that would be about A+.
   - FFO FY1: 9 up / 3 down = **75 % up**, against a sector median of 74.4 %. That is about the 50th percentile, i.e. **B-**, which matches the grade.
   - So FFO revisions replace (or dominate) EPS revisions for REITs, in the same way FFO replaces EPS in valuation.
   - 3M and 6M ago the grade was A-.
5. **Momentum C: we match.**
   - SA price returns: 3M −0.6 % C, 6M −5.6 % C+, 9M +2.1 % C, 1Y +3.0 % C+.
   - Ours: −0.1 / −4.1 / +4.6 / +5.9 % (total return; the 1Y gap of 2.9 % is about the 3.2 % dividend yield). Our factor is also C.
   - 9M is off again (+4.6 vs +2.1): the window-edge issue seen on every stock.
   - SA Real Estate medians (2.6 / −5.3 / 6.3 / 4.9 %) are not deeply negative here. The negative medians on other stocks were a feature of those sectors, not of SA in general.
6. **The overall rating needs the factor level, not only the count of weak factors.**
   - PLD has one weak factor (D-) plus C, B-, B+, A, and scores **2.97**.
   - NVDA, KO and APP also had one weak factor but higher other grades, and scored about 3.45.
   - JPM (F, D-, D+, C, B-) scored 3.07.
   - So the rating looks like a weighted average with very heavy penalties for grades below about C-, not a count.
7. **Our overall Buy vs SA's Hold** comes mainly from our sector-specific factor (A) and from our valuation being too lenient (no P/FFO).

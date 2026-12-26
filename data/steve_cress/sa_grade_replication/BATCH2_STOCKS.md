# Batch 2: out-of-sample stocks for the SA grade fit

- **Purpose**: the model was tuned on the first 10 stocks. These 30 test it out of sample.
- **What to capture**: one screenshot per stock of the "Ratings and factor grades" card: Quant score, the five grades Now / 3M / 6M, and the sector rank.
- **How they were chosen**:
  - every GICS sector;
  - large, mid and small caps;
  - the special cases the model handles differently: banks, insurers and asset managers, REITs, utilities, loss-making biotech and small caps, negative CFO;
  - a spread of our own predicted grades, including names that sit right at SA's Hold-cap thresholds.

| # | ticker | sector | why | our grades V / G / P / M / R |
|---|---|---|---|---|
| 1 | AAPL | IT | mega cap, buybacks (own-history test) | D / C+ / A+ / B+ / C- |
| 2 | MSFT | IT | mega cap, all mid grades | C / B / A+ / B / C+ |
| 3 | PLTR | IT | extreme valuation | F / A / A+ / A- / B |
| 4 | INTC | IT | turnaround, weak margins | C- / B- / B+ / C / C- |
| 5 | SOUN | IT | small cap, losses, negative CFO | B- / A- / D- / F / D+ |
| 6 | GOOGL | Comm. Services | mega cap | C- / A / A+ / C- / C |
| 7 | META | Comm. Services | mega cap | D / B+ / A+ / B- / C |
| 8 | AMZN | Cons. Discretionary | low GAAP margins, huge CFO | D+ / A / A+ / A- / B- |
| 9 | TSLA | Cons. Discretionary | extreme P/E | F / C+ / A- / B- / C+ |
| 10 | CVNA | Cons. Discretionary | levered, high momentum | D- / B / A- / A- / A- |
| 11 | WMT | Cons. Staples | defensive, expensive | D- / B- / A / B / B |
| 12 | COST | Cons. Staples | expensive, steady growth | D / B+ / A / B+ / B |
| 13 | OXY | Energy | second energy name (vs XOM) | B / B / A / B- / B+ |
| 14 | SLB | Energy | oil services | D+ / C- / A- / B- / C |
| 15 | WFC | Financials | second bank (bank metric set) | C / C+ / A+ / B- / C+ |
| 16 | PGR | Financials | insurer | C+ / C- / A+ / A- / B+ |
| 17 | BLK | Financials | asset manager | F / B+ / A / A / B |
| 18 | SOFI | Financials | fintech, CFO F | C- / A / F / D- / B+ |
| 19 | LLY | Health Care | expensive growth | D+ / A- / A+ / B+ / C- |
| 20 | UNH | Health Care | fallen large cap | B+ / B- / A+ / B- / B- |
| 21 | CRSP | Health Care | loss-making biotech | C- / B / F / C- / C |
| 22 | CAT | Industrials | cyclical | C- / A- / A+ / C- / C |
| 23 | BA | Industrials | losses, revisions F | B- / C- / A- / C- / F |
| 24 | RKLB | Industrials | small cap, losses | F / A / D- / C- / D |
| 25 | LIN | Materials | quality compounder | D- / C+ / A / A- / B |
| 26 | NEM | Materials | gold miner | C+ / B / A+ / B+ / B |
| 27 | O | Real Estate | net-lease REIT (FFO) | C- / A- / A / B- / B |
| 28 | EQIX | Real Estate | data-center REIT, expensive | F / A- / A / B / B |
| 29 | NEE | Utilities | utility, heavy capex | D / A / A+ / B- / C- |
| 30 | VST | Utilities | power producer, momentum | B / A+ / A- / C / D |

Our grades come from the 2026-12-24 wide-universe snapshot. They will be rescored as of the screenshot date.

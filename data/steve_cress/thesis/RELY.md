# RELY (Remitly Global): Alpha Pick, 2026-12-15

Source: SA article "Stock Buy: Sending Home Bigger Profits", Quant Research Team, published 2026-12-15 12:00 ET.
- Screenshots and OCR text: `docs/seekingalpha/articles/2026-12-15_rely_sending_home_bigger_profits/` (19 screenshots + `text.md`).
- Row in `picks`: id 201.

Our summary, in our own words.

## The business
- App for cross-border money transfers, used mostly by immigrants sending money home to 175+ countries.
- Revenue comes from a fee per transfer plus the spread on the currency exchange.
- Rivals:
  - the agent networks of Western Union and MoneyGram;
  - Euronet (Ria, Xoom);
  - Wise.
- Edge: digital-only cost structure, a wide payout network and a brand built in immigrant communities.
- New CEO since Feb 2026 (ex-Amazon marketplace/payments); the co-founder stays as chairman.
- Pitch: "one network, three revenue streams":
  1. consumer remittances, moving upmarket: large-transfer volume +50 % YoY;
  2. Remitly Business: 30k+ SMB users and Etsy as its first platform partner;
  3. the Global Card: debit card + account, material from 2028.
- New products are expected to grow from about 5 % of revenue (2026) to >10 % (2028).

## Why SA bought it (the thesis)
1. **Share gain in a slow industry moving from cash counters to phones.**
   - Q3 send volume +25 %; marketing fell to 19.7 % of revenue (−119 bp); transaction margin +300 bp to 68 %.
   - Tailwinds:
     - remittances to low/middle-income countries reached $729bn in 2025;
     - digital transfers cost about 4 % vs about 7 % for cash;
     - the G20 targets 3 % by 2030;
     - a 1 % US excise tax on *cash-funded* remittances (Jan 2026) does not hit Remitly's bank/card-funded flows.
2. **Operating leverage reaching the bottom line.**
   - Q3 revenue $510m (+22 %, above guidance); net income $67.6m (+665 %).
   - Adj. EBITDA $121m: nearly doubled, a 24 % margin.
   - FCF: $88m in the quarter, $291m over nine months.
   - AI: twice the product releases with flat resources; AI token costs −55 %.
3. **Guidance raised.**
   - 2026 revenue $1.99bn (+22 %); adj. EBITDA $441–443m vs $340–360m guided in February.
   - 2027: high-teens revenue growth, EBITDA margin about 22 %.
4. **Balance sheet and buybacks.**
   - $669m cash, no long-term debt, a $1bn revolver.
   - Buyback raised from $200m to $500m; 4.5m shares bought for $80m in 2026.
5. **Valuation, as SA argues it.**
   - Forward P/S 2.72x vs a sector median of 2.65x; forward EV/sales 2.41x, 14 % below the sector.
   - Forward non-GAAP PEG 0.21, about 80 % below the sector.
   - Forward non-GAAP P/E 13.3x vs its own 5-year average of 65.4x.
6. **Momentum:** +78 % in 2026.

**Risks SA lists:**
- Competition on fees and FX spreads, and costlier customer acquisition.
- A weaker job market or tighter immigration policy.
- Compliance penalties across many countries.
- Fraud, cyberattacks and outages.
- Dependence on banks, processors and payout partners.
- FX moves and liquidity needs.

## SA factor grades (as of 2026-12-15; sector-relative to **Financials**)

| factor | now | 3M ago | 6M ago |
|---|---|---|---|
| Valuation | C- | B | B- |
| Growth | A+ | A+ | A+ |
| Profitability | B | B | B |
| Momentum | A+ | A+ | B+ |
| Revisions | B+ | A- | A |

Valuation and Revisions have been getting *worse* over six months; Momentum improved.

**The article's metric tables:**
- **Growth:**

  | metric | value | sector median |
  |---|---|---|
  | revenue YoY | 23.0 % | 10.2 % |
  | revenue forward | 22.8 % | 8.3 % |
  | EBITDA YoY | 442 % | |
  | EBITDA forward | 57.2 % | 11.2 % |
  | long-term EPS CAGR (3–5 yr) | 64.8 % | 10.7 % |
  | levered FCF YoY | 39.6 % | |
  | operating cash flow YoY | 107 % | |
  | ROE growth YoY | 1,123 % | |
  | capex growth YoY | −42 % | |

  Capex growth is graded D-. Several forward EPS rows are "NM".
- **Profitability:** the margins are *below* the Financials median, but returns and turnover are far above it.

  | metric | value | sector median | grade |
  |---|---|---|---|
  | gross margin | 62.5 % | 60.9 % | C+ |
  | EBIT margin | 13.0 % | 24.9 % | D+ |
  | EBITDA margin | 13.6 % | | C- |
  | net margin | 19.1 % | | C |
  | levered FCF margin | 10.6 % | | C- |
  | ROE | 36.0 % | 12.1 % | A+ |
  | return on total capital | 14.7 % | | A- |
  | ROA | 22.0 % | 1.3 % | A+ |
  | asset turnover | 1.33x | 0.22x | A+ |
  | capex/sales | 0.8 % | | D+ |
  | cash from operations | $409m | | B- |
  | cash per share | | | C- |
  | net income per employee | | | C+ |

- **Revisions:** 6 FY1 EPS revisions up and 0 down in 90 days, vs a sector median of 53 % up.

## Observations
- **A sector-classification call drives the grades.**
  - SA grades RELY against **Financials** (GICS puts payments in Financials).
  - FMP calls it **Technology / Software-Infrastructure**.
  - Against Financials, a 62 % gross margin and 1.3x asset turnover look exceptional. Against software companies they would be ordinary.
- **The valuation case rests entirely on *forward, non-GAAP* numbers** and a comparison with its own unprofitable past (65x five-year average P/E).
  On SA's own grade, valuation fell from B to C- in three months: the stock ran ahead of earnings.
- **Same pattern as the winners so far:** profits inflecting up (net income ×7.7), not at a cyclical peak.
  The risks are policy (immigration) and price competition, not the cycle.

## Our replica vs SA's grades (`seekingalpha_quant/`, snapshot 2026-12-24)

**How we ran it:**
- `scripts/run_snapshot.py` on the S&P 500 + RELY + WU + EEFT (506 names), via FMP.
- RELY is not in our S&P 500 universe, so it had to be added by hand.
- Each grade is then recomputed with RELY placed in each peer group.

| factor | SA (2026-12-15, vs Financials) | ours, vs Technology (FMP's sector) | ours, vs Financial Services |
|---|---|---|---|
| Valuation | **C-** | B+ (71st pct) | C+ (41) |
| Growth | A+ | A- (87) | A (92) |
| Profitability | B | B- (52) | B- (58) |
| Momentum | A+ | A- (87) | A+ (97) |
| EPS Revisions | B+ | B- (54) | B- (53) |
| (sector-specific, ours only) | – | B+ (Rule of 40 = 49) | – |
| overall | (Alpha Pick) | Buy (71) | – |

### Where our system differs, ranked by effect on this stock
1. **Sector classification (largest effect).**
   - Our live snapshot uses FMP's sector, which puts RELY in Technology / Software-Infrastructure. SA uses GICS Financials.
   - Against software peers RELY looks cheap (valuation B+). Against financials it looks expensive (C+, near SA's C-).
   - Fix: rank on `securities.sector` (GICS), not FMP's sector.
2. **Universe.**
   - SA ranks within about 5,000 US stocks and ADRs. We rank within the S&P 500 only (73 Financials).
   - Only 29 % of SA picks were in the S&P 500 at the pick, so our system cannot grade most Alpha Picks at all.
3. **No forward (estimate-based) metrics.** SA's valuation and growth grades lean on them:
   - forward revenue growth, forward EBITDA growth, forward EPS growth and the 3–5-year EPS CAGR;
   - forward P/E (GAAP and non-GAAP), forward PEG, forward P/S and forward EV/sales.

   We use trailing numbers only. Our PEG of 0.011 (trailing P/E 16.3 ÷ trailing EPS growth of 274 %) is meaningless after a profit inflection.
   FMP's `analyst-estimates` endpoint could supply the forward inputs.
4. **EPS Revisions is a weak proxy.**
   - SA counts up/down revisions to FY1 EPS estimates over 90 days (6 up / 0 down here).
   - We count analyst *rating* upgrades minus downgrades. 48 % of S&P 500 stocks have zero net change over 3 months, and 71 % over 1 month, so most land in the middle (B-).
   - Fix: snapshot FMP consensus estimates daily into Supabase and build our own revision history from now on. Past history cannot be rebuilt from FMP.
5. **Different metric lists.**
   - **Growth:** SA adds EBIT growth, levered FCF growth, FCF/share growth, operating cash flow growth (YoY and forward), ROE growth, working-capital growth, capex growth and dividend growth. We add 3-year and 5-year per-share revenue and EPS growth, which SA does not grade.
   - **Profitability:** SA adds levered FCF margin, return on total capital, capex/sales, asset turnover, cash from operations (in dollars), cash per share and net income per employee. RELY's A+ on ROA, ROE and asset turnover is what lifts SA's grade to B despite weak margins. We have ROIC.
6. **Own-history comparison.** SA shows each metric against the stock's own 5-year average (e.g. forward P/E 13x vs 65x). Our grades are purely cross-sectional.
7. **Timing.** SA's grades are as of 12-15, ours as of 12-24. RELY rose about 30 % in the past month (YTD +105 % on 12-24 vs SA's +78 %), which by itself pushes valuation down and momentum up.
8. **Unknowns we approximate.**
   - The grade cutoffs and factor weights in `config.py` are guesses.
   - Our sixth "sector-specific" factor has no SA counterpart; SA shows five grades.
   - SA shows a grade history (now / 3M / 6M); our live snapshot has no history, although `backtest/` can rebuild one.

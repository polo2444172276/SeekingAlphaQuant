# Long-history tests: quality, quality + cheap and buy-low timing (French / AQR / Shiller)

Script: `scripts/long_history_factors.py` (sources, definitions and method in its docstring).
Data: French library (CRSP to 2026-09), AQR QMJ / BAB / quality deciles, Shiller CAPE, EODHD BRK-A monthly. Returns are gross, monthly, rebalanced each June; EW portfolios are compared with the EW market of the same file's universe, VW with the CRSP VW market.

This reading of the 2026-12-08 run is kept in the script (`FINDINGS`): update it when a rerun
changes the numbers. Data end: French / AQR 2026-09, Shiller 2026-12, BRK-A 2026-12.

Names: `OP_Hi30` = top 30% by operating profitability (FF, 1963+); `AQR_P10` = AQR top quality
decile (1957+); `Q32big` = big caps (above NYSE median) in the top OP quartile; `BM_Hi30` = top 30%
B/M (1926+); `QV25wide` = top 2 B/M quintiles x top 2 OP quintiles (4 cells of the 25 BE/ME x OP
sort, ~200 firms); `QV25top3x3` = top 3 x top 3 quintiles (~800 firms); `QV32bigwide` = big caps,
top 2 B/M quartiles x top 2 OP quartiles (~100 firms: the investable "quality + cheap");
`QV25` / `QV32big` = the single extreme corner cells (2-70 and 1-19 firms: too few to mean
anything, reported only for completeness); `QDEAR25` = high OP, lowest B/M quintile. `_VW` vs the
CRSP VW market, `_EW` vs the EW market of the same file's universe. Gross returns, no costs.

## Verdict

1. **Quality alone (long-only) beats the market by a little, almost always, and lost in few eras.**
   1963-2026: OP top 30% VW 12.2%/yr vs market 10.9% (+1.4%), with a slightly smaller max drawdown
   (-48% vs -50%); AQR's top quality decile +0.8% (1963+) / +1.3% (1957+); big-cap top OP quartile
   +0.9%. OP top 30% VW beat the market in 6 of 7 decades; it lost only in the 1970s (-0.3%) and in
   the 1973-81 stagflation (-1.2%). AQR P10 lost in the 1970s (-1.0%), the 1980s (-0.3%) and the
   2020s (-2.5%) and won big in the 1950s/60s and the 1990s (+4.6%). The 120-month rolling excess
   of OP top 30% VW was negative in only 12% of windows, but its median is only +1.4%/yr.
   Equal-weighted: OP top 30% EW +0.7%/yr vs the EW market (lost in the 1960s, 1970s and 1990s).
   **2012+ is not unusual for quality**: OP top 30% VW +1.3%/yr vs market (44th percentile of all
   177-month windows), AQR P10 -0.4% (13th pct). Quality kept working; it just is a small edge.
2. **Quality + cheap beats quality alone and the market over the long run, but not steadily, and it is
   in its worst stretch on record now.** 1963-2026 VW: `QV25wide` 13.7%/yr (+2.9% vs market),
   `QV25top3x3` 13.3% (+2.5%), `QV32bigwide` 13.0% (+2.2%), vs quality alone +0.8-1.4% and cheap
   alone (`BM_Hi30`) +3.0%. Cheapness, not quality, delivers most of the long-run premium; adding
   quality to cheap adds roughly nothing in VW (BM_Hi30 +3.0% vs QV25wide +2.9%) but cuts drawdowns
   in big caps (QV32bigwide -49% vs BM_Hi30 -61%). EW `QV25wide` +5.7%/yr vs EW market, mostly small
   firms. By decade (VW `QV25wide`): 1960s +0.7, 1970s +7.4, 1980s +3.5, 1990s +1.3, 2000s +8.6,
   2010s -4.4, 2020s +1.1. The big-cap version lost in the 1990s (-3.0), the 2010s (-1.9) and the
   2020s (-3.5). The payoff is lumpy: the 1973-81 stagflation and the 2000-02 bust (+23 to +27%/yr)
   carry much of it; in the 1995-2000 bubble the big-cap corner trailed by 7%/yr.
   **How unusual is 2012+?** For the window 2012-01..2026-09 (177 months), the excess of
   `QV32bigwide_VW` (-2.5%/yr) is lower than in 99.8% of all 583 such windows since 1963,
   `QV25top3x3_VW` (-2.0%) lower than 98%, `QV25wide_VW` (-1.6%) lower than 86% (its worst window
   ends 2020-08 at -5.1%). The 10-year windows ending in mid-2020 are the worst on record for the
   three wide quality + value variants (-3.7% to -6.8%/yr). The B/M-only portfolio, back to 1926, sits at the 17th
   percentile; its worst 14.75-year window also ends 2020-09 (-4.4%/yr), below the 1930s and the
   1990s. So yes: 2012+ is an outlier for "quality + cheap" (and for value), not for quality alone.
   The windows overlap heavily (there are only ~4 independent 15-year windows since 1963), so these
   percentiles describe how extreme the stretch is; they are not significance tests.
3. **Size explains much of our own 2012+ shortfall.** The EW market trailed the VW market by
   4.2%/yr in 2012+ (-2.5% in the 2010s, -5.6% in the 2020s), after leading by 6-9%/yr in the 1960s,
   1970s and 2000s. Our screen pool (equal-weighted, mostly mid/small caps) fought this head-wind:
   in the academic data, the EW top-OP portfolio beat the EW market in 2012+ (+1.0%) but trailed the
   VW market by 3.2%/yr. Our own EW quality pool (13.3% vs SPY 14.2%) did better than that, so its
   shortfall vs SPY is what the size head-wind alone predicts, not a failure of quality.
4. **Timing (all variants in the tables; the grid was fixed before results).**
   (a) Buying after the market fell >= 20% / 30% (7 / 4 bear markets since 1963, 10 / 5 since 1926):
   the quality + cheap corner did beat the market over the next 3-5 years on average (+3.1 to +6.1%/yr,
   hit rate 57-100%), but it does that from any start date too (random-date average +2.2 to +3.0%).
   The trigger adds maybe +1-3%/yr over a random date, on 4-7 overlapping events, i.e. no evidence.
   For quality alone (OP top 30%, AQR P10) buying after crashes was worse than a random date (-1.6 to
   +1.1% vs +1.2-1.4%): quality is defensive and lags in the rebound. As a strategy (in the corner
   only during the windows, else T-bills) every variant has a far lower CAGR than always holding the
   corner (e.g. 9.9% vs 13.7%), and "else the market" is also below always-in-the-corner.
   (b) CAPE below its trailing median -> quality, else T-bills: 5.7-7.3%/yr vs 11.7-13.7% always in
   quality; else the market: 10.5-12.1%, still below always-quality in all 20 variants. Quality
   returns were higher when CAPE was below its expanding median (15% vs 12%/yr), but CAPE has been
   above its long-run median most of the time since 1990, so the rule sat out most of the gains.
   (c) Style reversal vs momentum: after the corner trailed the market by >= 10-30% over 1-3 years,
   its next-12-month excess was higher than average (VW `QV25wide`: +3 to +38 pp above the
   unconditional +3.3%; big-cap and EW similar), and after it led, about average (momentum ~0).
   There is mean reversion in the style, but it shows up in few episodes (1-18 per cell, overlapping)
   and at 36 months it mostly fades (-4 to +12 pp). A switching rule (corner when the signal is on,
   else the market) never beat simply holding the corner: 10.7-12.0% vs 13.7% (VW), all 54 variants.
   (d) Value spread: no reliable link. Forward 36-month excess of `QV25wide_VW` is +2.4% / +2.3% /
   +3.8% by narrow / middle / wide terciles of the within-quality spread, and +0.8% / +4.0% / +3.4%
   for the broad spread; EW shows the opposite (narrow spread best). Holding the corner only when
   spreads are wide, else the market, is below always-in-the-corner in all 18 variants (-0.5 to
   -3.6%/yr); else quality-only, 14 of 18 are below and the other 4 are within +0.3%/yr. Note: the
   within-quality spread is at its 1963-2026 high (peak 2026-01; cheap high-OP stocks have never been
   this cheap relative to expensive high-OP stocks) and the broad spread is near its peaks (2000,
   2021). By the history that is not a timing signal, but it shows the 2012+ under-performance came
   from re-rating (expensive stocks got more expensive), not from the cheap corner earning less.
5. **Berkshire's alpha (BRK-A, 1984-12..2026-09).** CAPM alpha 8.1%/yr (t 2.9); with MKT, SMB, HML,
   UMD 5.7% (t 2.3); adding BAB and QMJ 2.9% (t 1.2), loadings HML 0.37, BAB 0.19, QMJ 0.25, beta
   0.87. This replicates "Buffett's Alpha": most of his excess return is exposure to cheap, safe,
   quality stocks. Alpha shrinks after 2000: 6-factor alpha 7.9%/yr before 2000 (t 1.4) vs 2.0%
   after (t 0.9); by decade 14.4% (1985-89), 7.3% (1990s), 2.2% (2000s), 3.7% (2010s), -0.9%
   (2020s); 2012+ -0.5% (t -0.2). CAPM alpha 2012+ is 3.0% (t 1.1) and BRK trailed the market
   (13.5% vs 14.9%). (BRK-A monthly prices on EODHD start in 1984-11, so 1965-84, his best years,
   are not in the regression.)

## Bottom line for the user (long-only)

- Over 60-100 years, "quality" alone is a modest, steady edge (+1-1.5%/yr VW, rarely negative over 10
  years); "quality + cheap" is a larger edge (+2-3%/yr VW) that comes in bursts (1970s, 2000-02) and
  can lag for 10-15 years. 2012-2026 is the worst such stretch for the combination since 1963, not a
  representative sample; it is also a period where the EW market lost 4%/yr to the VW market.
- None of the timing rules (drawdown, CAPE, style reversal/momentum, value spread; 138 strategy
  variants) beats simply holding the quality + cheap portfolio by more than noise: 134 are below it,
  4 spread variants that switch between it and quality-only are within +0.3%/yr. The only robust pattern is that
  the style mean-reverts after long under-performance, which argues for staying invested (or
  rebalancing into it), not for waiting.
- Caveats: gross returns with annual June rebalancing; the EW and small-cap corners are not
  investable at scale; the extreme single cells hold too few firms; French OP is profits over book
  equity (not our 0-9 quality score); percentiles of overlapping windows are descriptive. The
  wide corners (`QV25wide`, `QV25top3x3`, `QV32bigwide`, `Q32big`) were added after the first run
  showed that the single extreme cells hold 1-70 firms; the timing grid was not changed.

## Tables (generated)

### Number of firms per portfolio (French files, July of each year)

| portfolio | min | median | max | 1975-07 | 2000-07 | 2026-07 |
|---|---|---|---|---|---|---|
| OP_Hi30 | 351 | 802 | 1378 | 1236 | 1004 | 534 |
| OP_Hi20 | 254 | 505 | 982 | 887 | 626 | 353 |
| OP_Hi10 | 145 | 255 | 589 | 524 | 284 | 174 |
| OP_Lo30 | 402 | 1667 | 3701 | 1295 | 3239 | 1520 |
| BM_Hi30 | 124 | 982 | 2366 | 1320 | 1892 | 1038 |
| EP_Hi30 | 102 | 778 | 1467 | 1202 | 1195 | 616 |
| CFP_Hi30 | 99 | 690 | 1414 | 1238 | 1118 | 578 |
| QV25 | 2 | 25 | 73 | 59 | 36 | 10 |
| QV25wide | 40 | 203 | 444 | 367 | 309 | 143 |
| QV25top3x3 | 193 | 809 | 1308 | 1036 | 1166 | 572 |
| QDEAR25 | 141 | 276 | 535 | 362 | 294 | 215 |
| QV32big | 1 | 6 | 19 | 9 | 13 | 4 |
| QV32small | 1 | 43 | 162 | 53 | 57 | 30 |
| QV32bigwide | 37 | 99 | 154 | 115 | 140 | 93 |
| Q32big | 117 | 202 | 267 | 207 | 232 | 203 |

### Market (CRSP VW) CAGR by decade

| period | MKT_VW |
|---|---|
| 1927-29 | 16.8% |
| 1930s | -0.3% |
| 1940s | 9.5% |
| 1950s | 18.3% |
| 1960s | 8.7% |
| 1970s | 6.1% |
| 1980s | 16.9% |
| 1990s | 18.0% |
| 2000s | -0.4% |
| 2010s | 13.6% |
| 2020s | 15.0% |

### Size headwind: EW market vs VW market (CAGR)

| period | EW market (OP universe) | VW market | EW - VW |
|---|---|---|---|
| 1960s | 16.9% | 8.3% | 8.7% |
| 1970s | 12.2% | 6.1% | 6.1% |
| 1980s | 14.3% | 16.9% | -2.6% |
| 1990s | 16.5% | 18.0% | -1.4% |
| 2000s | 8.6% | -0.4% | 9.0% |
| 2010s | 11.1% | 13.6% | -2.5% |
| 2020s | 9.4% | 15.0% | -5.6% |
| 2012+ | 10.7% | 14.9% | -4.2% |
| 1963+ | 12.6% | 10.9% | 1.7% |

### Value-weighted: excess CAGR vs the VW market, by decade

| period | AQR_P10_VW | OP_Hi30_VW | Q32big_VW | BM_Hi30_VW | QV25top3x3_VW | QV25wide_VW | QV32bigwide_VW | QV25_VW | QV32big_VW | QDEAR25_VW |
|---|---|---|---|---|---|---|---|---|---|---|
| 1927-29 |  |  |  | 1.0% |  |  |  |  |  |  |
| 1930s |  |  |  | -2.9% |  |  |  |  |  |  |
| 1940s |  |  |  | 7.5% |  |  |  |  |  |  |
| 1950s | 7.8% |  |  | 3.7% |  |  |  |  |  |  |
| 1960s | 4.5% | 2.5% | 3.0% | 3.8% | 2.9% | 0.7% | 2.4% | -6.5% | -12.1% | 3.9% |
| 1970s | -1.0% | -0.3% | -1.2% | 7.7% | 6.8% | 7.4% | 7.1% | -4.7% | -0.6% | -3.0% |
| 1980s | -0.3% | 0.9% | 0.4% | 3.7% | 3.1% | 3.5% | 2.8% | 9.1% | 0.9% | 0.1% |
| 1990s | 4.6% | 1.7% | 1.5% | -1.6% | -3.3% | 1.3% | -3.0% | 3.3% | 4.5% | 2.3% |
| 2000s | 0.4% | 2.6% | 1.2% | 6.4% | 9.1% | 8.6% | 8.8% | 27.1% | 4.7% | 0.2% |
| 2010s | 1.0% | 1.0% | 1.4% | -2.4% | -0.3% | -4.4% | -1.9% | -10.1% | -18.5% | 1.7% |
| 2020s | -2.5% | 1.8% | 0.5% | 2.2% | -3.6% | 1.1% | -3.5% | -14.2% | -13.2% | 1.4% |

### Value-weighted: CAGR by decade

| period | AQR_P10_VW | OP_Hi30_VW | Q32big_VW | BM_Hi30_VW | QV25top3x3_VW | QV25wide_VW | QV32bigwide_VW | QV25_VW | QV32big_VW | QDEAR25_VW |
|---|---|---|---|---|---|---|---|---|---|---|
| 1927-29 |  |  |  | 17.8% |  |  |  |  |  |  |
| 1930s |  |  |  | -3.2% |  |  |  |  |  |  |
| 1940s |  |  |  | 17.0% |  |  |  |  |  |  |
| 1950s | 22.3% |  |  | 22.0% |  |  |  |  |  |  |
| 1960s | 12.7% | 11.1% | 11.6% | 12.1% | 11.6% | 9.4% | 11.0% | 2.1% | -3.4% | 12.6% |
| 1970s | 5.0% | 5.8% | 4.8% | 13.7% | 12.9% | 13.5% | 13.1% | 1.3% | 5.5% | 3.1% |
| 1980s | 16.6% | 17.8% | 17.3% | 20.6% | 19.9% | 20.3% | 19.7% | 26.0% | 17.8% | 17.0% |
| 1990s | 22.6% | 19.7% | 19.5% | 16.4% | 14.7% | 19.3% | 15.0% | 21.3% | 22.5% | 20.3% |
| 2000s | 0.0% | 2.2% | 0.8% | 6.0% | 8.7% | 8.2% | 8.4% | 26.8% | 4.3% | -0.2% |
| 2010s | 14.6% | 14.6% | 15.0% | 11.2% | 13.3% | 9.2% | 11.7% | 3.5% | -4.9% | 15.3% |
| 2020s | 12.5% | 16.8% | 15.5% | 17.1% | 11.4% | 16.0% | 11.4% | 0.8% | 1.7% | 16.4% |

### Equal-weighted: excess CAGR vs the EW market of the same universe, by decade

| period | OP_Hi30_EW | Q32big_EW | BM_Hi30_EW | QV25top3x3_EW | QV25wide_EW | QV32bigwide_EW | QV25_EW | QV32small_EW | QDEAR25_EW |
|---|---|---|---|---|---|---|---|---|---|
| 1927-29 |  |  | 0.5% |  |  |  |  |  |  |
| 1930s |  |  | 4.0% |  |  |  |  |  |  |
| 1940s |  |  | 8.7% |  |  |  |  |  |  |
| 1950s |  |  | 2.2% |  |  |  |  |  |  |
| 1960s | -0.7% | -4.7% | 4.1% | 1.3% | 7.1% | -3.8% | -2.2% | 12.1% | -1.9% |
| 1970s | -1.2% | -5.8% | 5.4% | 3.8% | 7.1% | 2.2% | -2.7% | 1.8% | -3.9% |
| 1980s | 2.8% | 3.9% | 6.7% | 9.6% | 12.9% | 6.9% | 13.8% | 16.4% | -1.8% |
| 1990s | -0.8% | -0.2% | 4.9% | 1.3% | 4.1% | -0.5% | 4.4% | 9.5% | -3.3% |
| 2000s | 2.3% | -1.6% | 4.6% | 4.2% | 5.9% | 2.1% | 7.8% | 9.9% | -2.4% |
| 2010s | 0.7% | 3.4% | -0.2% | 0.8% | -3.8% | 0.1% | -10.9% | -3.2% | 2.4% |
| 2020s | 1.5% | 0.6% | 4.9% | 5.0% | 8.8% | 2.2% | -0.3% | 0.6% | 0.1% |

### Regimes: excess CAGR (VW vs VW market; EW vs EW market)

| period | AQR_P10_VW | OP_Hi30_VW | Q32big_VW | BM_Hi30_VW | QV25top3x3_VW | QV25wide_VW | QV32bigwide_VW | QV25_VW | QV32big_VW | QDEAR25_VW | OP_Hi30_EW | Q32big_EW | BM_Hi30_EW | QV25top3x3_EW | QV25wide_EW | QV32bigwide_EW | QV25_EW | QV32small_EW | QDEAR25_EW |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stagflation 1973-81 | -1.9% | -1.2% | -2.6% | 8.2% | 6.7% | 4.2% | 5.1% | 9.6% | 0.3% | -3.9% | -1.1% | -9.0% | 4.9% | 3.1% | 5.0% | -1.2% | 5.9% | 8.2% | -4.2% |
| 1980s bull 1982-89 | -0.7% | 1.4% | 1.1% | 4.1% | 3.8% | 5.5% | 4.7% | 7.7% | 2.7% | 0.3% | 2.6% | 5.0% | 8.0% | 10.8% | 14.5% | 8.9% | 14.4% | 17.1% | -2.7% |
| bubble 1995-2000/03 | 8.3% | 1.7% | 1.1% | -2.8% | -7.0% | -1.1% | -6.7% | -0.9% | 0.3% | 1.7% | -3.6% | -1.8% | 4.2% | -2.6% | 0.9% | -3.0% | 3.7% | 11.3% | -4.3% |
| bust 2000/04-02/09 | 0.6% | 6.0% | 4.2% | 18.6% | 27.4% | 22.8% | 24.5% | 43.9% | 15.1% | 2.4% | 12.8% | 8.4% | 12.7% | 23.6% | 22.9% | 17.3% | -3.8% | 3.3% | 3.8% |
| 2000-09 | 0.4% | 2.6% | 1.2% | 6.4% | 9.1% | 8.6% | 8.8% | 27.1% | 4.7% | 0.2% | 2.3% | -1.6% | 4.6% | 4.2% | 5.9% | 2.1% | 7.8% | 9.9% | -2.4% |
| 2010-19 | 1.0% | 1.0% | 1.4% | -2.4% | -0.3% | -4.4% | -1.9% | -10.1% | -18.5% | 1.7% | 0.7% | 3.4% | -0.2% | 0.8% | -3.8% | 0.1% | -10.9% | -3.2% | 2.4% |
| 2020+ | -2.5% | 1.8% | 0.5% | 2.2% | -3.6% | 1.1% | -3.5% | -14.2% | -13.2% | 1.4% | 1.5% | 0.6% | 4.9% | 5.0% | 8.8% | 2.2% | -0.3% | 0.6% | 0.1% |
| 2012+ (our sample) | -0.5% | 1.3% | 0.7% | 0.6% | -2.3% | -1.8% | -2.8% | -13.1% | -12.5% | 1.3% | 1.0% | 2.0% | 2.2% | 2.6% | 1.6% | 1.2% | -7.7% | -2.9% | 1.3% |
| 1963+ full | 0.8% | 1.4% | 0.9% | 3.0% | 2.5% | 2.9% | 2.2% | 1.3% | -4.3% | 0.7% | 0.7% | -0.5% | 4.4% | 3.8% | 5.7% | 1.6% | 1.4% | 6.5% | -1.6% |
| 1926+ full | 1.3% | 1.4% | 0.9% | 2.7% | 2.5% | 2.9% | 2.2% | 1.3% | -4.3% | 0.7% | 0.7% | -0.5% | 4.3% | 3.8% | 5.7% | 1.6% | 1.4% | 6.5% | -1.6% |

### Long-short factors: mean annual return by decade (t-stat in the CSV)

| period | HML | UMD | BAB | QMJ | RMW | CMA |
|---|---|---|---|---|---|---|
| 1927-29 | 2.8% | 22.9% |  |  |  |  |
| 1930s | 4.0% | -0.3% | 5.0% |  |  |  |
| 1940s | 9.6% | 6.7% | 4.2% |  |  |  |
| 1950s | 3.6% | 10.7% | 5.0% | 3.2% |  |  |
| 1960s | 3.4% | 11.0% | 7.3% | 2.1% | 1.4% | -1.0% |
| 1970s | 7.8% | 9.8% | 7.8% | 1.4% | -0.6% | 6.2% |
| 1980s | 5.9% | 9.0% | 16.4% | 6.7% | 4.9% | 5.6% |
| 1990s | 0.1% | 13.5% | 7.4% | 5.2% | 2.3% | 0.2% |
| 2000s | 7.9% | 1.0% | 11.6% | 6.5% | 8.3% | 6.6% |
| 2010s | -2.3% | 3.2% | 9.5% | 4.3% | 1.4% | 0.2% |
| 2020s | 1.8% | 3.7% | 1.1% | 0.0% | 2.2% | 0.6% |
| stagflation 1973-81 | 7.6% | 12.3% | 7.9% | 0.2% | -0.9% | 5.3% |
| 1980s bull 1982-89 | 6.9% | 8.5% | 17.1% | 7.3% | 4.9% | 6.8% |
| bubble 1995-2000/03 | -2.5% | 17.2% | 2.5% | 4.4% | -2.7% | -0.9% |
| bust 2000/04-02/09 | 28.8% | 17.3% | 44.9% | 26.8% | 31.9% | 22.3% |
| 2000-09 | 7.9% | 1.0% | 11.6% | 6.5% | 8.3% | 6.6% |
| 2010-19 | -2.3% | 3.2% | 9.5% | 4.3% | 1.4% | 0.2% |
| 2020+ | 1.8% | 3.7% | 1.1% | 0.0% | 2.2% | 0.6% |
| 2012+ (our sample) | 0.0% | 2.9% | 6.2% | 2.2% | 1.1% | -0.2% |
| 1963+ full | 3.5% | 7.3% | 8.9% | 4.0% | 3.0% | 2.9% |
| 1926+ full | 4.2% | 7.4% | 7.8% | 3.9% | 3.0% | 2.9% |

### How unusual is the last window? Rolling annualised excess vs market

pct_rank_of_last = share of all historical windows with a lower excess than the window ending at the last month.

| series | window_m | n_windows | last_window | last_excess | pct_rank_of_last | median | p10 | p90 | min | min_end | share_negative |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AQR_P10_VW | 120 | 712 | 2016-10..2026-09 | -0.5% | 16.7% | 0.9% | -1.0% | 3.5% | -2.6% | 1983-06 | 26.5% |
| AQR_P10_VW | 177 | 655 | 2012-01..2026-09 | -0.4% | 12.8% | 0.9% | -0.6% | 2.7% | -2.1% | 1988-05 | 20.5% |
| OP_Hi30_VW | 120 | 640 | 2016-10..2026-09 | 1.8% | 72.2% | 1.4% | -0.1% | 2.2% | -1.4% | 1983-05 | 12.3% |
| OP_Hi30_VW | 177 | 583 | 2012-01..2026-09 | 1.1% | 43.7% | 1.3% | 0.1% | 2.1% | -0.6% | 1988-04 | 8.1% |
| Q32big_VW | 120 | 640 | 2016-10..2026-09 | 1.4% | 67.0% | 1.0% | -1.2% | 2.1% | -2.7% | 1983-08 | 25.2% |
| Q32big_VW | 177 | 583 | 2012-01..2026-09 | 0.6% | 47.2% | 0.7% | -0.8% | 1.8% | -1.6% | 1988-04 | 26.2% |
| BM_Hi30_VW | 120 | 1084 | 2016-10..2026-09 | 0.6% | 25.2% | 3.0% | -1.7% | 6.7% | -5.1% | 2020-05 | 21.4% |
| BM_Hi30_VW | 177 | 1027 | 2012-01..2026-09 | 0.5% | 16.5% | 3.1% | -0.8% | 6.1% | -4.4% | 2020-09 | 14.4% |
| QV25top3x3_VW | 120 | 640 | 2016-10..2026-09 | -2.6% | 4.2% | 2.8% | -2.0% | 6.0% | -3.7% | 2020-08 | 21.7% |
| QV25top3x3_VW | 177 | 583 | 2012-01..2026-09 | -2.0% | 1.9% | 3.3% | -1.1% | 5.1% | -2.5% | 2020-08 | 16.5% |
| QV25wide_VW | 120 | 640 | 2016-10..2026-09 | -0.9% | 19.5% | 3.4% | -3.4% | 6.9% | -6.8% | 2020-07 | 21.1% |
| QV25wide_VW | 177 | 583 | 2012-01..2026-09 | -1.6% | 13.6% | 4.1% | -2.3% | 5.7% | -5.1% | 2020-08 | 19.2% |
| QV32bigwide_VW | 120 | 640 | 2016-10..2026-09 | -2.8% | 5.9% | 2.8% | -2.4% | 5.1% | -4.3% | 2020-08 | 22.7% |
| QV32bigwide_VW | 177 | 583 | 2012-01..2026-09 | -2.5% | 0.2% | 2.9% | -1.6% | 4.7% | -2.6% | 2025-10 | 17.2% |
| QV25_VW | 120 | 640 | 2016-10..2026-09 | -9.1% | 19.7% | 4.8% | -13.3% | 15.2% | -17.4% | 2023-05 | 32.5% |
| QV25_VW | 177 | 583 | 2012-01..2026-09 | -11.4% | 2.7% | 5.9% | -6.0% | 15.8% | -12.6% | 2025-01 | 27.6% |
| OP_Hi30_EW | 120 | 640 | 2016-10..2026-09 | 1.4% | 68.4% | 0.8% | -1.0% | 2.0% | -2.2% | 2000-02 | 26.6% |
| OP_Hi30_EW | 177 | 583 | 2012-01..2026-09 | 0.9% | 43.7% | 1.0% | -0.6% | 1.7% | -1.1% | 1978-10 | 18.9% |
| QV25top3x3_EW | 120 | 640 | 2016-10..2026-09 | 3.2% | 50.3% | 3.2% | 0.8% | 6.7% | -1.4% | 2020-07 | 3.4% |
| QV25top3x3_EW | 177 | 583 | 2012-01..2026-09 | 2.4% | 28.1% | 3.1% | 1.3% | 6.1% | -0.9% | 2020-07 | 3.3% |
| QV25wide_EW | 120 | 640 | 2016-10..2026-09 | 3.2% | 31.1% | 5.6% | -0.6% | 9.4% | -6.9% | 2020-03 | 12.0% |
| QV25wide_EW | 177 | 583 | 2012-01..2026-09 | 1.4% | 17.7% | 5.6% | 0.4% | 8.6% | -4.3% | 2020-03 | 7.2% |

### Timing (a): after a market drawdown >= 20% / 30% (one trigger per bear market)

| threshold | hold_m | series | n_events | events_mean_port_ann | events_mean_bench_ann | events_mean_excess | events_hit_rate | random_mean_port_ann | random_mean_excess | share_months_invested | strat_else_tbill_cagr | strat_else_mkt_cagr | always_port_cagr | always_bench_cagr | span |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20.0% | 36 | QV25top3x3_VW | 7 | 13.3% | 9.8% | 3.5% | 57.1% | 13.5% | 2.5% | 32.0% | 7.5% | 12.1% | 13.3% | 10.9% | 1963-07..2026-09 |
| 20.0% | 60 | QV25top3x3_VW | 6 | 13.6% | 8.8% | 4.8% | 83.3% | 13.3% | 2.6% | 48.0% | 9.4% | 12.7% | 13.3% | 10.9% | 1963-07..2026-09 |
| 20.0% | 36 | QV25wide_VW | 7 | 14.1% | 9.8% | 4.3% | 71.4% | 14.0% | 3.0% | 32.0% | 7.5% | 12.2% | 13.7% | 10.9% | 1963-07..2026-09 |
| 20.0% | 60 | QV25wide_VW | 6 | 14.4% | 8.8% | 5.6% | 83.3% | 13.7% | 3.0% | 48.0% | 9.9% | 13.2% | 13.7% | 10.9% | 1963-07..2026-09 |
| 20.0% | 36 | QV32bigwide_VW | 7 | 12.9% | 9.8% | 3.1% | 57.1% | 13.2% | 2.2% | 32.0% | 7.3% | 12.0% | 13.0% | 10.9% | 1963-07..2026-09 |
| 20.0% | 60 | QV32bigwide_VW | 6 | 13.0% | 8.8% | 4.1% | 83.3% | 12.9% | 2.2% | 48.0% | 9.2% | 12.5% | 13.0% | 10.9% | 1963-07..2026-09 |
| 20.0% | 36 | OP_Hi30_VW | 7 | 10.9% | 9.8% | 1.1% | 71.4% | 12.3% | 1.4% | 32.0% | 6.5% | 11.2% | 12.2% | 10.9% | 1963-07..2026-09 |
| 20.0% | 60 | OP_Hi30_VW | 6 | 9.2% | 8.8% | 0.4% | 66.7% | 12.1% | 1.4% | 48.0% | 7.8% | 11.1% | 12.2% | 10.9% | 1963-07..2026-09 |
| 20.0% | 36 | AQR_P10_VW | 8 | 10.5% | 10.9% | -0.4% | 50.0% | 12.4% | 1.3% | 33.6% | 6.4% | 10.7% | 12.1% | 10.8% | 1957-07..2026-09 |
| 20.0% | 60 | AQR_P10_VW | 7 | 9.2% | 9.7% | -0.6% | 42.9% | 12.0% | 1.2% | 51.0% | 7.8% | 10.6% | 12.1% | 10.8% | 1957-07..2026-09 |
| 20.0% | 36 | BM_Hi30_VW | 10 | 8.3% | 6.2% | 2.1% | 60.0% | 13.5% | 2.9% | 29.2% | 4.3% | 10.9% | 13.1% | 10.4% | 1926-07..2026-09 |
| 20.0% | 60 | BM_Hi30_VW | 9 | 11.7% | 7.7% | 3.9% | 77.8% | 13.2% | 2.9% | 45.2% | 7.2% | 11.9% | 13.1% | 10.4% | 1926-07..2026-09 |
| 20.0% | 36 | QV25wide_EW | 7 | 22.4% | 11.9% | 10.5% | 100.0% | 19.2% | 6.0% | 32.0% | 9.9% | 15.9% | 18.5% | 12.8% | 1963-07..2026-09 |
| 20.0% | 60 | QV25wide_EW | 6 | 22.5% | 13.5% | 8.9% | 100.0% | 18.8% | 5.8% | 48.0% | 13.3% | 16.7% | 18.5% | 12.8% | 1963-07..2026-09 |
| 30.0% | 36 | QV25top3x3_VW | 4 | 17.7% | 11.7% | 5.9% | 75.0% | 13.5% | 2.5% | 19.0% | 7.1% | 11.9% | 13.3% | 10.9% | 1963-07..2026-09 |
| 30.0% | 60 | QV25top3x3_VW | 4 | 16.9% | 11.5% | 5.4% | 100.0% | 13.3% | 2.6% | 30.2% | 8.1% | 12.5% | 13.3% | 10.9% | 1963-07..2026-09 |
| 30.0% | 36 | QV25wide_VW | 4 | 16.7% | 11.7% | 5.0% | 75.0% | 14.0% | 3.0% | 19.0% | 6.9% | 11.8% | 13.7% | 10.9% | 1963-07..2026-09 |
| 30.0% | 60 | QV25wide_VW | 4 | 16.9% | 11.5% | 5.4% | 75.0% | 13.7% | 3.0% | 30.2% | 8.2% | 12.6% | 13.7% | 10.9% | 1963-07..2026-09 |
| 30.0% | 36 | QV32bigwide_VW | 4 | 17.8% | 11.7% | 6.1% | 75.0% | 13.2% | 2.2% | 19.0% | 7.1% | 12.0% | 13.0% | 10.9% | 1963-07..2026-09 |
| 30.0% | 60 | QV32bigwide_VW | 4 | 16.5% | 11.5% | 4.9% | 75.0% | 12.9% | 2.2% | 30.2% | 8.0% | 12.3% | 13.0% | 10.9% | 1963-07..2026-09 |
| 30.0% | 36 | OP_Hi30_VW | 4 | 12.2% | 11.7% | 0.5% | 50.0% | 12.3% | 1.4% | 19.0% | 6.1% | 10.9% | 12.2% | 10.9% | 1963-07..2026-09 |
| 30.0% | 60 | OP_Hi30_VW | 4 | 10.9% | 11.5% | -0.7% | 25.0% | 12.1% | 1.4% | 30.2% | 6.4% | 10.7% | 12.2% | 10.9% | 1963-07..2026-09 |
| 30.0% | 36 | AQR_P10_VW | 4 | 11.6% | 11.7% | -0.1% | 50.0% | 12.4% | 1.3% | 17.3% | 5.7% | 10.8% | 12.1% | 10.8% | 1957-07..2026-09 |
| 30.0% | 60 | AQR_P10_VW | 4 | 10.0% | 11.5% | -1.6% | 25.0% | 12.0% | 1.2% | 27.6% | 5.9% | 10.5% | 12.1% | 10.8% | 1957-07..2026-09 |
| 30.0% | 36 | BM_Hi30_VW | 5 | 3.7% | 3.6% | 0.2% | 60.0% | 13.5% | 2.9% | 15.0% | 3.1% | 10.2% | 13.1% | 10.4% | 1926-07..2026-09 |
| 30.0% | 60 | BM_Hi30_VW | 5 | 10.0% | 7.3% | 2.7% | 60.0% | 13.2% | 2.9% | 24.0% | 4.5% | 10.9% | 13.1% | 10.4% | 1926-07..2026-09 |
| 30.0% | 36 | QV25wide_EW | 4 | 26.2% | 21.0% | 5.1% | 100.0% | 19.2% | 6.0% | 19.0% | 8.5% | 13.7% | 18.5% | 12.8% | 1963-07..2026-09 |
| 30.0% | 60 | QV25wide_EW | 4 | 26.1% | 21.0% | 5.1% | 100.0% | 18.8% | 5.8% | 30.2% | 10.6% | 14.4% | 18.5% | 12.8% | 1963-07..2026-09 |

### Timing (b): CAPE below its trailing median -> quality portfolio, else T-bills / market

| series | median | else | span | share_in_quality | strat_cagr | strat_sharpe | strat_maxdd | always_cagr | always_sharpe | always_maxdd | bench_cagr | bench_sharpe | port_ann_when_cheap | port_ann_when_dear |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OP_Hi30_VW | expanding | tbill | 1963-07..2026-09 | 23.8% | 6.0% | 0.21 | -41.9% | 12.2% | 0.55 | -48.0% | 10.9% | 0.47 | 15.4% | 12.0% |
| OP_Hi30_VW | expanding | market | 1963-07..2026-09 | 23.8% | 10.8% | 0.46 | -50.0% | 12.2% | 0.55 | -48.0% | 10.9% | 0.47 | 15.4% | 12.0% |
| OP_Hi30_VW | rolling240 | tbill | 1963-07..2026-09 | 36.1% | 6.3% | 0.23 | -43.9% | 12.2% | 0.55 | -48.0% | 10.9% | 0.47 | 11.6% | 13.5% |
| OP_Hi30_VW | rolling240 | market | 1963-07..2026-09 | 36.1% | 11.0% | 0.48 | -48.6% | 12.2% | 0.55 | -48.0% | 10.9% | 0.47 | 11.6% | 13.5% |
| AQR_P10_VW | expanding | tbill | 1957-07..2026-09 | 22.7% | 5.8% | 0.23 | -39.1% | 12.1% | 0.56 | -47.6% | 10.8% | 0.48 | 15.1% | 11.9% |
| AQR_P10_VW | expanding | market | 1957-07..2026-09 | 22.7% | 10.5% | 0.47 | -48.3% | 12.1% | 0.56 | -47.6% | 10.8% | 0.48 | 15.1% | 11.9% |
| AQR_P10_VW | rolling240 | tbill | 1957-07..2026-09 | 33.0% | 5.7% | 0.20 | -45.4% | 12.1% | 0.56 | -47.6% | 10.8% | 0.48 | 10.5% | 13.7% |
| AQR_P10_VW | rolling240 | market | 1957-07..2026-09 | 33.0% | 10.6% | 0.48 | -49.3% | 12.1% | 0.56 | -47.6% | 10.8% | 0.48 | 10.5% | 13.7% |
| Q32big_VW | expanding | tbill | 1963-07..2026-09 | 23.8% | 5.8% | 0.19 | -41.5% | 11.7% | 0.52 | -48.9% | 10.9% | 0.47 | 14.6% | 11.6% |
| Q32big_VW | expanding | market | 1963-07..2026-09 | 23.8% | 10.6% | 0.45 | -49.5% | 11.7% | 0.52 | -48.9% | 10.9% | 0.47 | 14.6% | 11.6% |
| Q32big_VW | rolling240 | tbill | 1963-07..2026-09 | 36.1% | 6.0% | 0.20 | -44.6% | 11.7% | 0.52 | -48.9% | 10.9% | 0.47 | 10.9% | 13.1% |
| Q32big_VW | rolling240 | market | 1963-07..2026-09 | 36.1% | 10.7% | 0.46 | -49.5% | 11.7% | 0.52 | -48.9% | 10.9% | 0.47 | 10.9% | 13.1% |
| QV25wide_VW | expanding | tbill | 1963-07..2026-09 | 23.8% | 7.2% | 0.31 | -39.0% | 13.7% | 0.55 | -57.7% | 10.9% | 0.47 | 20.5% | 12.9% |
| QV25wide_VW | expanding | market | 1963-07..2026-09 | 23.8% | 12.0% | 0.52 | -52.4% | 13.7% | 0.55 | -57.7% | 10.9% | 0.47 | 20.5% | 12.9% |
| QV25wide_VW | rolling240 | tbill | 1963-07..2026-09 | 36.1% | 7.2% | 0.27 | -55.4% | 13.7% | 0.55 | -57.7% | 10.9% | 0.47 | 14.6% | 14.8% |
| QV25wide_VW | rolling240 | market | 1963-07..2026-09 | 36.1% | 11.9% | 0.50 | -58.2% | 13.7% | 0.55 | -57.7% | 10.9% | 0.47 | 14.6% | 14.8% |
| QV32bigwide_VW | expanding | tbill | 1963-07..2026-09 | 23.8% | 6.9% | 0.31 | -36.5% | 13.0% | 0.57 | -49.0% | 10.9% | 0.47 | 19.0% | 12.0% |
| QV32bigwide_VW | expanding | market | 1963-07..2026-09 | 23.8% | 11.7% | 0.51 | -51.0% | 13.0% | 0.57 | -49.0% | 10.9% | 0.47 | 19.0% | 12.0% |
| QV32bigwide_VW | rolling240 | tbill | 1963-07..2026-09 | 36.1% | 7.3% | 0.32 | -47.1% | 13.0% | 0.57 | -49.0% | 10.9% | 0.47 | 14.3% | 13.3% |
| QV32bigwide_VW | rolling240 | market | 1963-07..2026-09 | 36.1% | 12.1% | 0.53 | -50.1% | 13.0% | 0.57 | -49.0% | 10.9% | 0.47 | 14.3% | 13.3% |

### Timing (c): style reversal / momentum of the quality+cheap corner (forward annualised excess vs market)

| series | lookback_m | threshold | rule | forward_m | n_months | n_episodes | mean_fwd_excess | hit_rate | uncond_fwd_excess | diff_vs_uncond |
|---|---|---|---|---|---|---|---|---|---|---|
| QV25wide_VW | 12 | 10.0% | reversal_after_under | 12 | 93 | 18 | 9.7% | 64.5% | 3.3% | 6.4% |
| QV25wide_VW | 12 | 10.0% | momentum_after_over | 12 | 170 | 48 | 4.2% | 72.4% | 3.3% | 0.8% |
| QV25wide_VW | 12 | 20.0% | reversal_after_under | 12 | 14 | 5 | 24.1% | 100.0% | 3.3% | 20.7% |
| QV25wide_VW | 12 | 20.0% | momentum_after_over | 12 | 35 | 12 | 6.9% | 85.7% | 3.3% | 3.5% |
| QV25wide_VW | 12 | 30.0% | reversal_after_under | 12 | 0 | 0 |  |  | 3.3% |  |
| QV25wide_VW | 12 | 30.0% | momentum_after_over | 12 | 16 | 3 | 6.3% | 87.5% | 3.3% | 2.9% |
| QV25wide_VW | 12 | 10.0% | reversal_after_under | 36 | 93 | 18 | 6.0% | 69.9% | 2.9% | 3.1% |
| QV25wide_VW | 12 | 10.0% | momentum_after_over | 36 | 165 | 44 | 2.6% | 76.4% | 2.9% | -0.3% |
| QV25wide_VW | 12 | 20.0% | reversal_after_under | 36 | 14 | 5 | 9.4% | 78.6% | 2.9% | 6.5% |
| QV25wide_VW | 12 | 20.0% | momentum_after_over | 36 | 35 | 12 | 5.1% | 97.1% | 2.9% | 2.2% |
| QV25wide_VW | 12 | 30.0% | reversal_after_under | 36 | 0 | 0 |  |  | 2.9% |  |
| QV25wide_VW | 12 | 30.0% | momentum_after_over | 36 | 16 | 3 | 6.2% | 100.0% | 2.9% | 3.3% |
| QV25wide_VW | 24 | 10.0% | reversal_after_under | 12 | 112 | 13 | 9.7% | 69.6% | 3.4% | 6.3% |
| QV25wide_VW | 24 | 10.0% | momentum_after_over | 12 | 284 | 26 | 1.7% | 60.6% | 3.4% | -1.8% |
| QV25wide_VW | 24 | 20.0% | reversal_after_under | 12 | 36 | 6 | 22.5% | 88.9% | 3.4% | 19.1% |
| QV25wide_VW | 24 | 20.0% | momentum_after_over | 12 | 129 | 26 | 1.8% | 65.1% | 3.4% | -1.6% |
| QV25wide_VW | 24 | 30.0% | reversal_after_under | 12 | 5 | 2 | 40.9% | 100.0% | 3.4% | 37.5% |
| QV25wide_VW | 24 | 30.0% | momentum_after_over | 12 | 55 | 10 | 2.5% | 70.9% | 3.4% | -0.9% |
| QV25wide_VW | 24 | 10.0% | reversal_after_under | 36 | 112 | 13 | 4.4% | 69.6% | 2.9% | 1.5% |
| QV25wide_VW | 24 | 10.0% | momentum_after_over | 36 | 273 | 23 | 1.9% | 65.9% | 2.9% | -1.0% |
| QV25wide_VW | 24 | 20.0% | reversal_after_under | 36 | 36 | 6 | 7.9% | 66.7% | 2.9% | 5.0% |
| QV25wide_VW | 24 | 20.0% | momentum_after_over | 36 | 129 | 26 | 3.1% | 77.5% | 2.9% | 0.2% |
| QV25wide_VW | 24 | 30.0% | reversal_after_under | 36 | 5 | 2 | 14.4% | 100.0% | 2.9% | 11.5% |
| QV25wide_VW | 24 | 30.0% | momentum_after_over | 36 | 55 | 10 | 3.9% | 81.8% | 2.9% | 1.0% |
| QV25wide_VW | 36 | 10.0% | reversal_after_under | 12 | 113 | 16 | 7.6% | 62.8% | 3.6% | 4.0% |
| QV25wide_VW | 36 | 10.0% | momentum_after_over | 12 | 343 | 33 | 2.0% | 66.5% | 3.6% | -1.5% |
| QV25wide_VW | 36 | 20.0% | reversal_after_under | 12 | 40 | 8 | 6.7% | 55.0% | 3.6% | 3.2% |
| QV25wide_VW | 36 | 20.0% | momentum_after_over | 12 | 195 | 17 | 2.3% | 65.6% | 3.6% | -1.2% |
| QV25wide_VW | 36 | 30.0% | reversal_after_under | 12 | 9 | 1 | 28.2% | 100.0% | 3.6% | 24.6% |
| QV25wide_VW | 36 | 30.0% | momentum_after_over | 12 | 94 | 15 | 2.7% | 70.2% | 3.6% | -0.9% |
| QV25wide_VW | 36 | 10.0% | reversal_after_under | 36 | 113 | 16 | 2.9% | 61.1% | 2.9% | 0.0% |
| QV25wide_VW | 36 | 10.0% | momentum_after_over | 36 | 325 | 29 | 2.9% | 70.8% | 2.9% | -0.0% |
| QV25wide_VW | 36 | 20.0% | reversal_after_under | 36 | 40 | 8 | -1.2% | 35.0% | 2.9% | -4.1% |
| QV25wide_VW | 36 | 20.0% | momentum_after_over | 36 | 191 | 16 | 3.0% | 70.2% | 2.9% | 0.1% |
| QV25wide_VW | 36 | 30.0% | reversal_after_under | 36 | 9 | 1 | 9.4% | 100.0% | 2.9% | 6.5% |
| QV25wide_VW | 36 | 30.0% | momentum_after_over | 36 | 93 | 15 | 3.4% | 68.8% | 2.9% | 0.4% |
| QV32bigwide_VW | 12 | 10.0% | reversal_after_under | 12 | 48 | 11 | 8.1% | 62.5% | 2.4% | 5.7% |
| QV32bigwide_VW | 12 | 10.0% | momentum_after_over | 12 | 114 | 27 | 3.6% | 70.2% | 2.4% | 1.2% |
| QV32bigwide_VW | 12 | 20.0% | reversal_after_under | 12 | 12 | 3 | 33.9% | 100.0% | 2.4% | 31.5% |
| QV32bigwide_VW | 12 | 20.0% | momentum_after_over | 12 | 17 | 4 | 11.2% | 88.2% | 2.4% | 8.7% |
| QV32bigwide_VW | 12 | 30.0% | reversal_after_under | 12 | 1 | 1 | 60.4% | 100.0% | 2.4% | 58.0% |
| QV32bigwide_VW | 12 | 30.0% | momentum_after_over | 12 | 11 | 1 | 16.1% | 100.0% | 2.4% | 13.6% |
| QV32bigwide_VW | 12 | 10.0% | reversal_after_under | 36 | 48 | 11 | 8.6% | 91.7% | 2.1% | 6.5% |
| QV32bigwide_VW | 12 | 10.0% | momentum_after_over | 36 | 114 | 27 | 3.0% | 74.6% | 2.1% | 1.0% |
| QV32bigwide_VW | 12 | 20.0% | reversal_after_under | 36 | 12 | 3 | 15.4% | 100.0% | 2.1% | 13.3% |
| QV32bigwide_VW | 12 | 20.0% | momentum_after_over | 36 | 17 | 4 | 5.5% | 70.6% | 2.1% | 3.5% |
| QV32bigwide_VW | 12 | 30.0% | reversal_after_under | 36 | 1 | 1 | 27.4% | 100.0% | 2.1% | 25.4% |
| QV32bigwide_VW | 12 | 30.0% | momentum_after_over | 36 | 11 | 1 | 8.6% | 100.0% | 2.1% | 6.5% |
| QV32bigwide_VW | 24 | 10.0% | reversal_after_under | 12 | 59 | 9 | 11.3% | 72.9% | 2.3% | 9.0% |
| QV32bigwide_VW | 24 | 10.0% | momentum_after_over | 12 | 244 | 26 | 1.8% | 64.3% | 2.3% | -0.5% |
| QV32bigwide_VW | 24 | 20.0% | reversal_after_under | 12 | 18 | 2 | 30.2% | 100.0% | 2.3% | 27.9% |
| QV32bigwide_VW | 24 | 20.0% | momentum_after_over | 12 | 63 | 8 | 2.5% | 63.5% | 2.3% | 0.2% |
| QV32bigwide_VW | 24 | 30.0% | reversal_after_under | 12 | 7 | 2 | 49.2% | 100.0% | 2.3% | 46.9% |
| QV32bigwide_VW | 24 | 30.0% | momentum_after_over | 12 | 18 | 2 | 4.4% | 55.6% | 2.3% | 2.1% |
| QV32bigwide_VW | 24 | 10.0% | reversal_after_under | 36 | 57 | 8 | 7.6% | 86.0% | 2.0% | 5.6% |
| QV32bigwide_VW | 24 | 10.0% | momentum_after_over | 36 | 244 | 26 | 1.9% | 68.9% | 2.0% | -0.1% |
| QV32bigwide_VW | 24 | 20.0% | reversal_after_under | 36 | 18 | 2 | 13.7% | 100.0% | 2.0% | 11.7% |
| QV32bigwide_VW | 24 | 20.0% | momentum_after_over | 36 | 63 | 8 | 4.1% | 87.3% | 2.0% | 2.0% |
| QV32bigwide_VW | 24 | 30.0% | reversal_after_under | 36 | 7 | 2 | 23.4% | 100.0% | 2.0% | 21.4% |
| QV32bigwide_VW | 24 | 30.0% | momentum_after_over | 36 | 18 | 2 | 5.6% | 100.0% | 2.0% | 3.6% |
| QV32bigwide_VW | 36 | 10.0% | reversal_after_under | 12 | 69 | 16 | 11.3% | 71.0% | 2.2% | 9.1% |
| QV32bigwide_VW | 36 | 10.0% | momentum_after_over | 12 | 307 | 19 | 2.4% | 66.1% | 2.2% | 0.2% |
| QV32bigwide_VW | 36 | 20.0% | reversal_after_under | 12 | 24 | 3 | 26.5% | 95.8% | 2.2% | 24.3% |
| QV32bigwide_VW | 36 | 20.0% | momentum_after_over | 12 | 126 | 16 | 4.1% | 67.5% | 2.2% | 2.0% |
| QV32bigwide_VW | 36 | 30.0% | reversal_after_under | 12 | 6 | 2 | 48.7% | 100.0% | 2.2% | 46.6% |
| QV32bigwide_VW | 36 | 30.0% | momentum_after_over | 12 | 39 | 9 | 3.1% | 71.8% | 2.2% | 0.9% |
| QV32bigwide_VW | 36 | 10.0% | reversal_after_under | 36 | 68 | 15 | 4.8% | 69.1% | 2.0% | 2.8% |
| QV32bigwide_VW | 36 | 10.0% | momentum_after_over | 36 | 306 | 19 | 2.4% | 73.9% | 2.0% | 0.4% |
| QV32bigwide_VW | 36 | 20.0% | reversal_after_under | 36 | 24 | 3 | 12.0% | 100.0% | 2.0% | 10.0% |
| QV32bigwide_VW | 36 | 20.0% | momentum_after_over | 36 | 126 | 16 | 3.1% | 76.2% | 2.0% | 1.1% |
| QV32bigwide_VW | 36 | 30.0% | reversal_after_under | 36 | 6 | 2 | 23.9% | 100.0% | 2.0% | 21.8% |
| QV32bigwide_VW | 36 | 30.0% | momentum_after_over | 36 | 39 | 9 | 3.8% | 87.2% | 2.0% | 1.8% |
| QV25wide_EW | 12 | 10.0% | reversal_after_under | 12 | 55 | 6 | 12.8% | 72.7% | 5.6% | 7.2% |
| QV25wide_EW | 12 | 10.0% | momentum_after_over | 12 | 227 | 32 | 7.6% | 79.7% | 5.6% | 2.0% |
| QV25wide_EW | 12 | 20.0% | reversal_after_under | 12 | 21 | 8 | 26.5% | 95.2% | 5.6% | 20.9% |
| QV25wide_EW | 12 | 20.0% | momentum_after_over | 12 | 62 | 14 | 11.7% | 85.5% | 5.6% | 6.1% |
| QV25wide_EW | 12 | 30.0% | reversal_after_under | 12 | 3 | 1 | 50.2% | 100.0% | 5.6% | 44.6% |
| QV25wide_EW | 12 | 30.0% | momentum_after_over | 12 | 21 | 5 | 18.0% | 95.2% | 5.6% | 12.3% |
| QV25wide_EW | 12 | 10.0% | reversal_after_under | 36 | 55 | 6 | 10.5% | 78.2% | 5.2% | 5.4% |
| QV25wide_EW | 12 | 10.0% | momentum_after_over | 36 | 222 | 30 | 6.0% | 87.8% | 5.2% | 0.9% |
| QV25wide_EW | 12 | 20.0% | reversal_after_under | 36 | 21 | 8 | 15.0% | 81.0% | 5.2% | 9.8% |
| QV25wide_EW | 12 | 20.0% | momentum_after_over | 36 | 62 | 14 | 7.2% | 93.5% | 5.2% | 2.1% |
| QV25wide_EW | 12 | 30.0% | reversal_after_under | 36 | 3 | 1 | 27.3% | 100.0% | 5.2% | 22.1% |
| QV25wide_EW | 12 | 30.0% | momentum_after_over | 36 | 21 | 5 | 9.4% | 100.0% | 5.2% | 4.3% |
| QV25wide_EW | 24 | 10.0% | reversal_after_under | 12 | 70 | 7 | 10.7% | 62.9% | 5.5% | 5.2% |
| QV25wide_EW | 24 | 10.0% | momentum_after_over | 12 | 413 | 32 | 5.4% | 76.3% | 5.5% | -0.1% |
| QV25wide_EW | 24 | 20.0% | reversal_after_under | 12 | 33 | 8 | 22.3% | 87.9% | 5.5% | 16.8% |
| QV25wide_EW | 24 | 20.0% | momentum_after_over | 12 | 185 | 15 | 7.8% | 79.5% | 5.5% | 2.3% |
| QV25wide_EW | 24 | 30.0% | reversal_after_under | 12 | 8 | 1 | 48.9% | 100.0% | 5.5% | 43.4% |
| QV25wide_EW | 24 | 30.0% | momentum_after_over | 12 | 91 | 11 | 5.9% | 72.5% | 5.5% | 0.4% |
| QV25wide_EW | 24 | 10.0% | reversal_after_under | 36 | 70 | 7 | 7.5% | 70.0% | 5.1% | 2.4% |
| QV25wide_EW | 24 | 10.0% | momentum_after_over | 36 | 396 | 30 | 4.9% | 82.8% | 5.1% | -0.3% |
| QV25wide_EW | 24 | 20.0% | reversal_after_under | 36 | 33 | 8 | 13.5% | 75.8% | 5.1% | 8.3% |
| QV25wide_EW | 24 | 20.0% | momentum_after_over | 36 | 180 | 14 | 6.5% | 90.0% | 5.1% | 1.3% |
| QV25wide_EW | 24 | 30.0% | reversal_after_under | 36 | 8 | 1 | 26.7% | 100.0% | 5.1% | 21.6% |
| QV25wide_EW | 24 | 30.0% | momentum_after_over | 36 | 88 | 11 | 6.7% | 94.3% | 5.1% | 1.5% |
| QV25wide_EW | 36 | 10.0% | reversal_after_under | 12 | 73 | 6 | 9.2% | 54.8% | 5.5% | 3.7% |
| QV25wide_EW | 36 | 10.0% | momentum_after_over | 12 | 460 | 18 | 4.4% | 73.5% | 5.5% | -1.1% |
| QV25wide_EW | 36 | 20.0% | reversal_after_under | 12 | 35 | 7 | 13.0% | 54.3% | 5.5% | 7.5% |
| QV25wide_EW | 36 | 20.0% | momentum_after_over | 12 | 310 | 18 | 5.0% | 74.8% | 5.5% | -0.5% |
| QV25wide_EW | 36 | 30.0% | reversal_after_under | 12 | 12 | 1 | 42.2% | 100.0% | 5.5% | 36.6% |
| QV25wide_EW | 36 | 30.0% | momentum_after_over | 12 | 178 | 14 | 5.5% | 73.0% | 5.5% | 0.0% |
| QV25wide_EW | 36 | 10.0% | reversal_after_under | 36 | 73 | 6 | 5.0% | 54.8% | 5.1% | -0.1% |
| QV25wide_EW | 36 | 10.0% | momentum_after_over | 36 | 436 | 18 | 4.9% | 82.8% | 5.1% | -0.3% |
| QV25wide_EW | 36 | 20.0% | reversal_after_under | 36 | 35 | 7 | 6.9% | 54.3% | 5.1% | 1.7% |
| QV25wide_EW | 36 | 20.0% | momentum_after_over | 36 | 292 | 18 | 5.2% | 86.0% | 5.1% | 0.1% |
| QV25wide_EW | 36 | 30.0% | reversal_after_under | 36 | 12 | 1 | 25.4% | 100.0% | 5.1% | 20.3% |
| QV25wide_EW | 36 | 30.0% | momentum_after_over | 36 | 163 | 14 | 5.7% | 92.0% | 5.1% | 0.6% |

Switching strategy (corner next month if the signal is on, else the market):

| series | lookback_m | threshold | rule | share_in_corner | strat_cagr | always_corner_cagr | bench_cagr | span |
|---|---|---|---|---|---|---|---|---|
| QV25wide_VW | 12 | 10.0% | reversal_after_under | 12.4% | 11.2% | 13.5% | 10.7% | 1964-07..2026-09 |
| QV25wide_VW | 12 | 10.0% | momentum_after_over | 23.0% | 11.0% | 13.5% | 10.7% | 1964-07..2026-09 |
| QV25wide_VW | 12 | 20.0% | reversal_after_under | 1.9% | 11.0% | 13.5% | 10.7% | 1964-07..2026-09 |
| QV25wide_VW | 12 | 20.0% | momentum_after_over | 4.7% | 11.1% | 13.5% | 10.7% | 1964-07..2026-09 |
| QV25wide_VW | 12 | 30.0% | reversal_after_under | 0.0% | 10.7% | 13.5% | 10.7% | 1964-07..2026-09 |
| QV25wide_VW | 12 | 30.0% | momentum_after_over | 2.1% | 11.0% | 13.5% | 10.7% | 1964-07..2026-09 |
| QV25wide_VW | 24 | 10.0% | reversal_after_under | 15.2% | 11.2% | 13.7% | 10.8% | 1965-07..2026-09 |
| QV25wide_VW | 24 | 10.0% | momentum_after_over | 39.5% | 11.9% | 13.7% | 10.8% | 1965-07..2026-09 |
| QV25wide_VW | 24 | 20.0% | reversal_after_under | 4.9% | 11.3% | 13.7% | 10.8% | 1965-07..2026-09 |
| QV25wide_VW | 24 | 20.0% | momentum_after_over | 17.7% | 11.5% | 13.7% | 10.8% | 1965-07..2026-09 |
| QV25wide_VW | 24 | 30.0% | reversal_after_under | 0.7% | 11.1% | 13.7% | 10.8% | 1965-07..2026-09 |
| QV25wide_VW | 24 | 30.0% | momentum_after_over | 7.5% | 11.5% | 13.7% | 10.8% | 1965-07..2026-09 |
| QV25wide_VW | 36 | 10.0% | reversal_after_under | 15.6% | 12.0% | 13.8% | 10.9% | 1966-07..2026-09 |
| QV25wide_VW | 36 | 10.0% | momentum_after_over | 48.4% | 10.9% | 13.8% | 10.9% | 1966-07..2026-09 |
| QV25wide_VW | 36 | 20.0% | reversal_after_under | 5.5% | 11.1% | 13.8% | 10.9% | 1966-07..2026-09 |
| QV25wide_VW | 36 | 20.0% | momentum_after_over | 27.2% | 11.3% | 13.8% | 10.9% | 1966-07..2026-09 |
| QV25wide_VW | 36 | 30.0% | reversal_after_under | 1.2% | 10.9% | 13.8% | 10.9% | 1966-07..2026-09 |
| QV25wide_VW | 36 | 30.0% | momentum_after_over | 13.0% | 11.1% | 13.8% | 10.9% | 1966-07..2026-09 |
| QV32bigwide_VW | 12 | 10.0% | reversal_after_under | 6.6% | 10.7% | 12.9% | 10.7% | 1964-07..2026-09 |
| QV32bigwide_VW | 12 | 10.0% | momentum_after_over | 15.3% | 11.2% | 12.9% | 10.7% | 1964-07..2026-09 |
| QV32bigwide_VW | 12 | 20.0% | reversal_after_under | 1.6% | 11.2% | 12.9% | 10.7% | 1964-07..2026-09 |
| QV32bigwide_VW | 12 | 20.0% | momentum_after_over | 2.3% | 11.0% | 12.9% | 10.7% | 1964-07..2026-09 |
| QV32bigwide_VW | 12 | 30.0% | reversal_after_under | 0.1% | 10.8% | 12.9% | 10.7% | 1964-07..2026-09 |
| QV32bigwide_VW | 12 | 30.0% | momentum_after_over | 1.5% | 11.0% | 12.9% | 10.7% | 1964-07..2026-09 |
| QV32bigwide_VW | 24 | 10.0% | reversal_after_under | 8.3% | 11.3% | 13.0% | 10.8% | 1965-07..2026-09 |
| QV32bigwide_VW | 24 | 10.0% | momentum_after_over | 33.2% | 11.4% | 13.0% | 10.8% | 1965-07..2026-09 |
| QV32bigwide_VW | 24 | 20.0% | reversal_after_under | 2.4% | 10.8% | 13.0% | 10.8% | 1965-07..2026-09 |
| QV32bigwide_VW | 24 | 20.0% | momentum_after_over | 8.6% | 11.3% | 13.0% | 10.8% | 1965-07..2026-09 |
| QV32bigwide_VW | 24 | 30.0% | reversal_after_under | 1.0% | 11.2% | 13.0% | 10.8% | 1965-07..2026-09 |
| QV32bigwide_VW | 24 | 30.0% | momentum_after_over | 2.4% | 11.1% | 13.0% | 10.8% | 1965-07..2026-09 |
| QV32bigwide_VW | 36 | 10.0% | reversal_after_under | 10.1% | 11.6% | 12.7% | 10.9% | 1966-07..2026-09 |
| QV32bigwide_VW | 36 | 10.0% | momentum_after_over | 42.5% | 12.0% | 12.7% | 10.9% | 1966-07..2026-09 |
| QV32bigwide_VW | 36 | 20.0% | reversal_after_under | 3.3% | 11.2% | 12.7% | 10.9% | 1966-07..2026-09 |
| QV32bigwide_VW | 36 | 20.0% | momentum_after_over | 17.4% | 11.4% | 12.7% | 10.9% | 1966-07..2026-09 |
| QV32bigwide_VW | 36 | 30.0% | reversal_after_under | 0.8% | 11.2% | 12.7% | 10.9% | 1966-07..2026-09 |
| QV32bigwide_VW | 36 | 30.0% | momentum_after_over | 5.4% | 10.8% | 12.7% | 10.9% | 1966-07..2026-09 |
| QV25wide_EW | 12 | 10.0% | reversal_after_under | 7.4% | 12.7% | 18.4% | 12.8% | 1964-07..2026-09 |
| QV25wide_EW | 12 | 10.0% | momentum_after_over | 30.4% | 15.9% | 18.4% | 12.8% | 1964-07..2026-09 |
| QV25wide_EW | 12 | 20.0% | reversal_after_under | 2.8% | 13.2% | 18.4% | 12.8% | 1964-07..2026-09 |
| QV25wide_EW | 12 | 20.0% | momentum_after_over | 8.3% | 13.9% | 18.4% | 12.8% | 1964-07..2026-09 |
| QV25wide_EW | 12 | 30.0% | reversal_after_under | 0.4% | 13.1% | 18.4% | 12.8% | 1964-07..2026-09 |
| QV25wide_EW | 12 | 30.0% | momentum_after_over | 2.8% | 13.5% | 18.4% | 12.8% | 1964-07..2026-09 |
| QV25wide_EW | 24 | 10.0% | reversal_after_under | 9.5% | 12.5% | 18.2% | 12.8% | 1965-07..2026-09 |
| QV25wide_EW | 24 | 10.0% | momentum_after_over | 56.3% | 16.6% | 18.2% | 12.8% | 1965-07..2026-09 |
| QV25wide_EW | 24 | 20.0% | reversal_after_under | 4.5% | 13.5% | 18.2% | 12.8% | 1965-07..2026-09 |
| QV25wide_EW | 24 | 20.0% | momentum_after_over | 25.2% | 15.3% | 18.2% | 12.8% | 1965-07..2026-09 |
| QV25wide_EW | 24 | 30.0% | reversal_after_under | 1.1% | 13.1% | 18.2% | 12.8% | 1965-07..2026-09 |
| QV25wide_EW | 24 | 30.0% | momentum_after_over | 12.4% | 14.1% | 18.2% | 12.8% | 1965-07..2026-09 |
| QV25wide_EW | 36 | 10.0% | reversal_after_under | 10.1% | 13.1% | 17.8% | 12.5% | 1966-07..2026-09 |
| QV25wide_EW | 36 | 10.0% | momentum_after_over | 64.6% | 16.4% | 17.8% | 12.5% | 1966-07..2026-09 |
| QV25wide_EW | 36 | 20.0% | reversal_after_under | 4.8% | 12.8% | 17.8% | 12.5% | 1966-07..2026-09 |
| QV25wide_EW | 36 | 20.0% | momentum_after_over | 43.0% | 15.6% | 17.8% | 12.5% | 1966-07..2026-09 |
| QV25wide_EW | 36 | 30.0% | reversal_after_under | 1.7% | 12.5% | 17.8% | 12.5% | 1966-07..2026-09 |
| QV25wide_EW | 36 | 30.0% | momentum_after_over | 24.6% | 14.5% | 17.8% | 12.5% | 1966-07..2026-09 |

### Timing (d): value spread

Forward 36-month annualised excess of the corner vs market by spread tercile (expanding percentile):

| spread | series | bucket | n_months | mean_fwd36_excess | hit_rate |
|---|---|---|---|---|---|
| spread_q | QV25wide_VW | narrow (bottom third) | 178 | 2.4% | 62.4% |
| spread_q | QV25wide_VW | middle | 216 | 2.3% | 70.4% |
| spread_q | QV25wide_VW | wide (top third) | 269 | 3.8% | 72.1% |
| spread_q | QV32bigwide_VW | narrow (bottom third) | 178 | 2.2% | 72.5% |
| spread_q | QV32bigwide_VW | middle | 216 | 1.2% | 66.7% |
| spread_q | QV32bigwide_VW | wide (top third) | 269 | 2.8% | 65.1% |
| spread_q | QV25wide_EW | narrow (bottom third) | 178 | 8.1% | 94.4% |
| spread_q | QV25wide_EW | middle | 216 | 2.8% | 73.1% |
| spread_q | QV25wide_EW | wide (top third) | 269 | 4.9% | 77.0% |
| spread_broad | QV25wide_VW | narrow (bottom third) | 165 | 0.8% | 52.7% |
| spread_broad | QV25wide_VW | middle | 177 | 4.0% | 82.5% |
| spread_broad | QV25wide_VW | wide (top third) | 321 | 3.4% | 69.8% |
| spread_broad | QV32bigwide_VW | narrow (bottom third) | 165 | 1.2% | 65.5% |
| spread_broad | QV32bigwide_VW | middle | 177 | 1.9% | 78.0% |
| spread_broad | QV32bigwide_VW | wide (top third) | 321 | 2.7% | 62.9% |
| spread_broad | QV25wide_EW | narrow (bottom third) | 165 | 5.6% | 80.6% |
| spread_broad | QV25wide_EW | middle | 177 | 6.3% | 86.4% |
| spread_broad | QV25wide_EW | wide (top third) | 321 | 4.1% | 76.9% |

Strategy: corner when the spread percentile >= threshold, else the market / quality-only (OP top 30%):

| spread | series | pct_threshold | else | span | share_in_corner | strat_cagr | always_corner_cagr | bench_cagr | alt_cagr | strat_maxdd |
|---|---|---|---|---|---|---|---|---|---|---|
| spread_q | QV25wide_VW | 50.0% | market | 1968-08..2026-09 | 63.8% | 12.3% | 13.6% | 10.8% | 10.8% | -59.5% |
| spread_q | QV25wide_VW | 50.0% | quality_only | 1968-08..2026-09 | 63.8% | 12.8% | 13.6% | 10.8% | 12.1% | -56.0% |
| spread_q | QV25wide_VW | 67.0% | market | 1968-08..2026-09 | 43.0% | 12.7% | 13.6% | 10.8% | 10.8% | -50.3% |
| spread_q | QV25wide_VW | 67.0% | quality_only | 1968-08..2026-09 | 43.0% | 13.6% | 13.6% | 10.8% | 12.1% | -50.4% |
| spread_q | QV25wide_VW | 80.0% | market | 1968-08..2026-09 | 33.1% | 12.2% | 13.6% | 10.8% | 10.8% | -50.3% |
| spread_q | QV25wide_VW | 80.0% | quality_only | 1968-08..2026-09 | 33.1% | 13.4% | 13.6% | 10.8% | 12.1% | -46.9% |
| spread_q | QV32bigwide_VW | 50.0% | market | 1968-08..2026-09 | 63.8% | 11.5% | 12.8% | 10.8% | 10.8% | -50.0% |
| spread_q | QV32bigwide_VW | 50.0% | quality_only | 1968-08..2026-09 | 63.8% | 12.0% | 12.8% | 10.8% | 12.1% | -45.6% |
| spread_q | QV32bigwide_VW | 67.0% | market | 1968-08..2026-09 | 43.0% | 11.7% | 12.8% | 10.8% | 10.8% | -50.3% |
| spread_q | QV32bigwide_VW | 67.0% | quality_only | 1968-08..2026-09 | 43.0% | 12.6% | 12.8% | 10.8% | 12.1% | -41.6% |
| spread_q | QV32bigwide_VW | 80.0% | market | 1968-08..2026-09 | 33.1% | 11.3% | 12.8% | 10.8% | 10.8% | -50.3% |
| spread_q | QV32bigwide_VW | 80.0% | quality_only | 1968-08..2026-09 | 33.1% | 12.5% | 12.8% | 10.8% | 12.1% | -42.5% |
| spread_q | QV25wide_EW | 50.0% | market | 1968-08..2026-09 | 63.8% | 14.1% | 17.1% | 11.8% | 11.8% | -66.3% |
| spread_q | QV25wide_EW | 50.0% | quality_only | 1968-08..2026-09 | 63.8% | 14.9% | 17.1% | 11.8% | 12.5% | -64.0% |
| spread_q | QV25wide_EW | 67.0% | market | 1968-08..2026-09 | 43.0% | 13.9% | 17.1% | 11.8% | 11.8% | -61.2% |
| spread_q | QV25wide_EW | 67.0% | quality_only | 1968-08..2026-09 | 43.0% | 14.7% | 17.1% | 11.8% | 12.5% | -61.2% |
| spread_q | QV25wide_EW | 80.0% | market | 1968-08..2026-09 | 33.1% | 13.6% | 17.1% | 11.8% | 11.8% | -59.3% |
| spread_q | QV25wide_EW | 80.0% | quality_only | 1968-08..2026-09 | 33.1% | 14.5% | 17.1% | 11.8% | 12.5% | -59.7% |
| spread_broad | QV25wide_VW | 50.0% | market | 1968-08..2026-09 | 67.9% | 13.0% | 13.6% | 10.8% | 10.8% | -59.5% |
| spread_broad | QV25wide_VW | 50.0% | quality_only | 1968-08..2026-09 | 67.9% | 13.4% | 13.6% | 10.8% | 12.1% | -56.0% |
| spread_broad | QV25wide_VW | 67.0% | market | 1968-08..2026-09 | 50.3% | 12.5% | 13.6% | 10.8% | 10.8% | -52.0% |
| spread_broad | QV25wide_VW | 67.0% | quality_only | 1968-08..2026-09 | 50.3% | 13.5% | 13.6% | 10.8% | 12.1% | -44.6% |
| spread_broad | QV25wide_VW | 80.0% | market | 1968-08..2026-09 | 42.8% | 12.6% | 13.6% | 10.8% | 10.8% | -50.3% |
| spread_broad | QV25wide_VW | 80.0% | quality_only | 1968-08..2026-09 | 42.8% | 13.8% | 13.6% | 10.8% | 12.1% | -42.4% |
| spread_broad | QV32bigwide_VW | 50.0% | market | 1968-08..2026-09 | 67.9% | 12.3% | 12.8% | 10.8% | 10.8% | -50.0% |
| spread_broad | QV32bigwide_VW | 50.0% | quality_only | 1968-08..2026-09 | 67.9% | 12.7% | 12.8% | 10.8% | 12.1% | -45.6% |
| spread_broad | QV32bigwide_VW | 67.0% | market | 1968-08..2026-09 | 50.3% | 12.0% | 12.8% | 10.8% | 10.8% | -48.2% |
| spread_broad | QV32bigwide_VW | 67.0% | quality_only | 1968-08..2026-09 | 50.3% | 13.0% | 12.8% | 10.8% | 12.1% | -40.1% |
| spread_broad | QV32bigwide_VW | 80.0% | market | 1968-08..2026-09 | 42.8% | 11.8% | 12.8% | 10.8% | 10.8% | -50.3% |
| spread_broad | QV32bigwide_VW | 80.0% | quality_only | 1968-08..2026-09 | 42.8% | 13.0% | 12.8% | 10.8% | 12.1% | -40.6% |
| spread_broad | QV25wide_EW | 50.0% | market | 1968-08..2026-09 | 67.9% | 15.5% | 17.1% | 11.8% | 11.8% | -66.3% |
| spread_broad | QV25wide_EW | 50.0% | quality_only | 1968-08..2026-09 | 67.9% | 16.3% | 17.1% | 11.8% | 12.5% | -64.0% |
| spread_broad | QV25wide_EW | 67.0% | market | 1968-08..2026-09 | 50.3% | 13.8% | 17.1% | 11.8% | 11.8% | -61.2% |
| spread_broad | QV25wide_EW | 67.0% | quality_only | 1968-08..2026-09 | 50.3% | 14.8% | 17.1% | 11.8% | 12.5% | -61.2% |
| spread_broad | QV25wide_EW | 80.0% | market | 1968-08..2026-09 | 42.8% | 13.4% | 17.1% | 11.8% | 11.8% | -61.2% |
| spread_broad | QV25wide_EW | 80.0% | quality_only | 1968-08..2026-09 | 42.8% | 14.4% | 17.1% | 11.8% | 12.5% | -61.2% |

### Berkshire (BRK-A) alpha: MKT, SMB, HML, UMD, BAB, QMJ (Newey-West t)

| period | months | brk_cagr | mkt_cagr | alpha_ann | alpha_t | r2 | b_MKT_RF | b_SMB | b_HML | b_UMD | b_BAB | b_QMJ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full | 502 | 16.4% | 12.0% | 2.9% | 1.16 | 0.36 | 0.87 | -0.38 | 0.37 | -0.03 | 0.19 | 0.25 |
| 1985-89 | 61 | 45.4% | 19.2% | 14.4% | 1.21 | 0.39 | 0.92 | 0.11 | 0.46 | 0.65 | 0.25 | 0.15 |
| 1990s | 120 | 20.5% | 18.0% | 7.3% | 0.96 | 0.36 | 0.98 | -0.62 | 0.03 | -0.37 | 0.28 | -0.20 |
| 2000s | 120 | 5.9% | -0.4% | 2.2% | 0.48 | 0.43 | 0.65 | -0.41 | 0.57 | 0.01 | -0.02 | 0.24 |
| 2010s | 120 | 13.1% | 13.6% | 3.7% | 0.94 | 0.36 | 0.67 | -0.30 | 0.17 | -0.28 | 0.03 | 0.33 |
| 2020s | 81 | 12.4% | 15.0% | -0.9% | -0.28 | 0.54 | 0.77 | -0.48 | 0.42 | -0.07 | 0.23 | 0.07 |
| pre-2000 | 181 | 28.4% | 18.4% | 7.9% | 1.37 | 0.33 | 0.99 | -0.46 | 0.16 | -0.10 | 0.34 | -0.09 |
| 2000+ | 321 | 10.2% | 8.5% | 2.0% | 0.86 | 0.43 | 0.71 | -0.39 | 0.44 | -0.04 | 0.08 | 0.22 |
| 2012+ | 177 | 13.5% | 14.9% | -0.5% | -0.24 | 0.56 | 0.85 | -0.36 | 0.44 | 0.00 | 0.09 | 0.21 |

CAPM and FF3+UMD alphas:

| period | model | alpha_ann | alpha_t | r2 |
|---|---|---|---|---|
| full | CAPM | 8.1% | 2.94 | 0.23 |
| full | FF3+UMD | 5.7% | 2.26 | 0.34 |
| 1985-89 | CAPM | 23.4% | 2.75 | 0.32 |
| 1985-89 | FF3+UMD | 16.9% | 2.01 | 0.39 |
| 1990s | CAPM | 5.7% | 0.84 | 0.25 |
| 1990s | FF3+UMD | 7.1% | 1.07 | 0.35 |
| 2000s | CAPM | 5.5% | 1.21 | 0.11 |
| 2000s | FF3+UMD | 3.8% | 0.85 | 0.43 |
| 2010s | CAPM | 5.4% | 1.36 | 0.25 |
| 2010s | FF3+UMD | 6.2% | 1.45 | 0.34 |
| 2020s | CAPM | 2.4% | 0.50 | 0.35 |
| 2020s | FF3+UMD | -0.7% | -0.22 | 0.53 |
| pre-2000 | CAPM | 11.5% | 2.10 | 0.28 |
| pre-2000 | FF3+UMD | 8.5% | 1.62 | 0.32 |
| 2000+ | CAPM | 5.5% | 2.10 | 0.21 |
| 2000+ | FF3+UMD | 4.1% | 1.81 | 0.42 |
| 2012+ | CAPM | 3.0% | 1.09 | 0.39 |
| 2012+ | FF3+UMD | 1.0% | 0.49 | 0.54 |


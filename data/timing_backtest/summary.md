# Buy-low timing backtest: quality firms bought cheap / in trouble, held for years

Script: `scripts/buffett_timing_backtest.py` (method in its docstring). This reading of the
2026-12-08 run is kept in the script (`FINDINGS`): update it when a rerun changes the numbers.

Question: Buffett buys great businesses when they are cheap or in trouble and holds them. Take the
same point-in-time quality pool as `data/screen_backtest/` (quality >= 7, general + cyclical
branches, banks and insurers excluded, US, >= $100m real market cap, one symbol per CIK). Buy each
firm only when a "buy low" trigger fires, then hold 3 / 5 / 10 years. Does that beat (i) the same
firms bought at other dates, (ii) the pool bought mechanically, (iii) SPY? There are 43 trigger
variants (the grid was fixed in the code before the first run; all are reported), 2 quality
cut-offs and 7 exit rules. The numbers below are for quality >= 7 and a 5-year hold, as annualised
excess return vs SPY total return, unless stated otherwise.

## Verdict

- **No trigger beats SPY in the clean period.** In the main sample (entries 2012-2018) all 43
  variants have a negative mean excess. The best are `k_cape_cheap` -2.4%, `j_momentum` -2.6% and
  `d_ey_2x_ty` -3.2%; the worst are `b_dd52_50` -11.5% and `e_ebitev_top10` -9.4%. Hit rates are
  20-45%. In the holdout (2019+, 5-year windows from 2019-2021) every variant is between -4.2% and
  -8.8%. The quality pool itself trails SPY by 3.1%/yr (2012-2018) and 7.4% (2019+), so the bar is
  the cap-weighted mega-cap run, as in the screen backtest.
- **Timing does not beat buying the same pool on the same date.** The cleanest control is the whole
  pool bought in the same month: it uses no future information. Against it, 39 of 40 variants fall
  short in the main sample; the exception is `j_momentum` at +0.2%. Cheap-vs-own-history triggers
  are -0.6% to -2.5%, 52-week drawdowns -1.2% to -7.8%, top-decile EBIT/EV -6.3% (t -5.5) and the
  combined-score top 10 -4.9% (t -3.8). In the holdout the variants scatter around zero (-2.3% to
  +1.9%, none with |t| > 1.5). The pool bought every 30 April (-2.8%) does as well as or better than
  any trigger in 2012-2018.
- **Against the same firms at random dates, triggers look better, but the gain is an artefact of
  the control.** Bought at the trigger date, firms beat the same firms at random dates of the same
  period by +1 to +4%/yr (`a_ey_p20` +1.5%, `b_dd52_30` +1.1%, `m_combo_top10` +4.1%), with t of 2-4
  once each return is netted against its month's pool. The problem is that this control includes
  the months *before* the firm became cheap. A firm that will fall 30%, or become cheap, later in the
  period must have done badly from those earlier months. `random_control_before_after.csv` splits
  the random months into before and after the event (net of the month's pool, entries 2012+):

  | trigger | before | at the trigger | after |
  |---|---|---|---|
  | `a_ey_p20` | -3.3% | -0.8% | -1.3% |
  | `b_dd52_30` | -4.5% | -1.8% | -2.3% |
  | `m_combo_top10` | -8.7% | -3.5% | -3.8% |

  **The trigger month beats the later months by only -1.5 to +0.8%/yr** for every value and
  drawdown trigger (most +0.1 to +0.5%), about what momentum gets (+0.5%). The apparent timing gain only says "don't buy
  before the fall", which nobody could have known at the time.
- **The firms that get cheap are the weaker firms.** The event minus same-month pool gap is negative
  mostly because of *which* firms trigger, not when. In 2012-2018, firms that hit their own
  bottom-20% P/E, fell 30% or reached the top EBIT/EV decile then trailed the pool by 1-6%/yr over the
  next 5 years. Within a quality pool, cheapness is a weak sign of trouble ahead, not of a bargain.
  The worst cases are classic value traps (`worst_cases_q7_5y.csv`): Iconix 2015 (-89%/yr vs SPY),
  iRobot 2021 (-91%), Bed Bath & Beyond 2018-2021, Waddell & Reed, Knoll, Harte Hanks and Fossil. All
  had a high quality score and a value score of 1.0 on the statements; then the business eroded.
- **Market panics (c) don't help in the clean period.** SPY never fell 20% from 2012 through 2019, so
  the 20% trigger fires only in 2001-02, 2008-09, 2020 and 2022 (142 events in all). The 20 picks of
  2020 lost 7.5%/yr vs SPY over 5 years (-2% vs the pool). Over 1999+ the panic triggers beat the
  same-month pool by just +0.6% to +1.1% (t < 1.5, 4-5 episodes), and those gains come from 2002 and
  2009, which have survivorship bias.
- **Market-valuation timing (k):** as an event trigger it is about 0 vs the pool. As a portfolio
  switch, "pool when CAPE < its 20-year median, else SPY" made 14.4%/yr in 2012-2026, against 14.2%
  for SPY and 13.3% for the always-invested pool, with SPY's drawdown. That is mostly "hold SPY when
  the market is expensive". The cash version made 4.8%/yr: sitting out expensive markets was very
  costly. Since 1999 the CAPE switch (9.8%) lost to the plain pool (12.7%).
- **Staged buying (l)** moves results by 0.2-0.5%/yr; it spreads the entry and doesn't change any
  conclusion.
- **Momentum (j) is the only family that matches the pool.** `j_momentum` (above the 200-day average,
  positive 12-1 momentum) is +0.2% vs the same-month pool and `j_strong_momentum` -0.2%. Buying
  quality on weakness did worse than buying it on strength in 2012-2018: 20% below the 200-day
  average -4.9%, near the 52-week low -0.8%, RSI < 30 -0.7%. In the holdout the gaps are small.
- **The best results, read generously:** `i_buyback_cheap` (falling share count and P/E below its own
  median) and `d_ey_2x_ty` / `d_value_08`. They are roughly level with the pool in 2012-2018 (-0.3%
  to -0.5%) and between -1.0% and +1.3% in the holdout. Over 1999+, `i_buyback_cheap` is +0.9% (t 1.8),
  `d_ey_2x_ty` +0.3% and `d_value_08` 0.0%. Their 5-year-hold portfolios are the best after the CAPE
  events (13.7-13.9% vs 13.3% for the pool and 14.2% for SPY). None is significant, and with ~90
  trigger x pool combinations and several horizons, a few results like these are expected by chance.
- **Exit rule:** selling when P/E is back in the firm's own top 20% helps the portfolio a little
  (`a_ey_p20` 12.7% -> 13.7%, `d_value_08` 13.7% -> 14.2%), but it helps the controls just as much
  (April-30 pool 13.6% -> 14.0%). Holding until today and 10-year holds give the same ranking as
  5 years.
- **Quality >= 8** gives the same picture: event minus same-month pool is -10.2% to +0.5% in the main
  sample and -2.0% to +2.3% in the holdout.

**Bottom line.** In this data, buying quality firms when they are cheap doesn't beat buying the same
quality pool at any time, and nothing beats SPY after 2011. Buffett's record of buying at troughs (AXP
1964, KO 1988, WFC 1990) rests on judging that the business is intact. That is qualitative work the
statements can't show: Iconix and Bed Bath & Beyond looked identical to KO on our scores. A
mechanical price or valuation trigger doesn't capture it.

## Multiple-testing caution

The run computed 43 trigger variants x 2 quality cut-offs x 7 return definitions x 5 periods
(`results_all.csv`). The grid (20/30/40/50% drawdown, 10/20/33% own-history percentiles, 10/20/30%
panic, ...) was fixed in the code before the first results were seen. Nothing was dropped or retuned
afterwards. The only changes were bug fixes that didn't touch the grid: the drop-event portfolio
start month, missing-CIK duplicates such as IRBT/IRBTQ, and suppressing t-stats with fewer than 5
clusters. With this many tests, a few results with |t| > 2 will appear by chance. Treat a variant as
real only if it beats the same-month pool in both the main sample *and* the holdout. None does.

## Limitations

1. **Survivorship before 2012:** EODHD holds only firms delisted from about 2009 on, so 1999-2011
   entries are survivors. Every trigger looks good there (+3 to +5%/yr vs SPY), and so does the plain
   pool. Use the 2012+ rows.
2. **The holdout is short:** 5-year windows exist only for 2019-2021 entries. That is 3 entry years,
   dominated by the 2020 crash and the 2022 bear market. Holdout t-stats cluster by entry month and
   are optimistic.
3. **Delistings** are valued at the last close with proceeds into SPY. That is optimistic for
   bankruptcies, which concentrate in the drawdown triggers (8-13% of events delist within 5 years).
4. **Raw vendor fundamentals** (EODHD; possibly restated; not cross-checked with SEC). Only annual
   statements are used, so valuations rest on the latest fiscal year, which can be up to ~15 months
   old. Industry and branch labels are today's.
5. **Overlap and clustering:** events bunch in sell-offs (2008, 2020, 2022, 2025). t-stats cluster by
   entry year, but with only 7 years in the main sample they are rough.
6. **The random-date control is biased toward the trigger** (it conditions on the future; see above).
   The same-month pool is the reliable control. The portfolio table's `random_dates_cagr` has the same
   bias.
7. **Not tested:** insider buying (h); the local cache covers only 2023-2026 for ~640 current firms.
   Shiller's CAPE ends in 2023-09; after that it is extended with SPY's price, holding earnings fixed.
   That reads too high in 2024-2026, but CAPE is far above its median either way.
8. **The portfolio simulation** uses month-end prices (entry at the trigger month-end close, not the
   next day) and equal weights across hundreds of names. It includes no trading costs.
9. **Market caps:** the split rule still gets some firms wrong. GE (1:8 reverse split plus spin-offs)
   comes out ~40% low.


# Tables (generated)

Built by `scripts/buffett_timing_backtest.py` on 2026-12-08. Method in the script's docstring. Excess = annualised stock total return minus annualised SPY total return over the same dates (entry: first close after the trigger month-end). `vs_random` = event mean minus the mean of the same firms bought at random months of the same sample period while in the same pool (200 draws per event); `vs_pool_month` = event minus the whole pool bought in the same month (no future information in the control). `timing_adj` = the firm-matched random-date comparison with every return first measured against the pool of its own month (removes the market-era effect; the conditioning on the firm triggering in the period remains, see findings). t-stats cluster by entry year (`_mo`: by entry month, used for the holdout, which has only 3 entry years with 5-year returns; clusters < 5 give no t). Cool-down 3 years. Main sample = entries 2012-2018, holdout = 2019+ (5-year windows end by 2026-11, so the holdout's 5-year rows are entries 2019-2021).

## Universe and pool size (each April)

|   year |   universe |   pool_q7 |   pool_q8 |
|-------:|-----------:|----------:|----------:|
|   1999 |        449 |       109 |        44 |
|   2000 |        572 |       131 |        55 |
|   2001 |        661 |       164 |        61 |
|   2002 |        736 |       180 |        72 |
|   2003 |        792 |       202 |        81 |
|   2004 |        969 |       249 |       113 |
|   2005 |       1071 |       267 |       121 |
|   2006 |       1183 |       297 |       145 |
|   2007 |       1276 |       312 |       143 |
|   2008 |       1341 |       342 |       161 |
|   2009 |       1261 |       342 |       167 |
|   2010 |       1520 |       379 |       183 |
|   2011 |       1654 |       409 |       210 |
|   2012 |       1828 |       450 |       216 |
|   2013 |       1920 |       476 |       242 |
|   2014 |       2036 |       492 |       256 |
|   2015 |       2076 |       493 |       256 |
|   2016 |       2051 |       502 |       261 |
|   2017 |       2097 |       501 |       258 |
|   2018 |       2119 |       503 |       256 |
|   2019 |       2124 |       536 |       272 |
|   2020 |       2059 |       538 |       283 |
|   2021 |       2311 |       530 |       285 |
|   2022 |       2299 |       516 |       287 |
|   2023 |       2270 |       507 |       285 |
|   2024 |       2277 |       514 |       273 |
|   2025 |       2276 |       523 |       290 |
|   2026 |       2358 |       528 |       294 |

## Quality >= 7, hold 5 years: every trigger vs SPY and vs random dates

| trigger                      |   n_all |   n_main | main_mean   | main_median   |   main_hit |   t_vs_spy | main_vs_random   |   t_vs_random | main_vs_pool_month   |   t_vs_pool_month | main_timing_adj   |   t_timing_adj |   n_hold | hold_mean   | hold_vs_random   |   t_hold_vs_random_mo | hold_vs_pool_month   |   t_hold_vs_pool_mo | hold_timing_adj   |   t_hold_timing_adj_mo | all_vs_random   | all_vs_pool_month   | all_timing_adj   |
|:-----------------------------|--------:|---------:|:------------|:--------------|-----------:|-----------:|:-----------------|--------------:|:---------------------|------------------:|:------------------|---------------:|---------:|:------------|:-----------------|----------------------:|:---------------------|--------------------:|:------------------|-----------------------:|:----------------|:--------------------|:-----------------|
| a_ey_below_median            |    2625 |      880 | -3.5%       | -2.1%         |       0.41 |      -3.74 | +0.9%            |          1.47 | -0.6%                |             -0.87 | +0.7%             |           2.13 |      478 | -6.4%       | +1.3%            |                  4.29 | +0.5%                |                0.54 | +0.7%             |                   2.45 | +1.6%           | +0.2%               | +0.7%            |
| a_ey_p33                     |    2166 |      701 | -4.1%       | -3.2%         |       0.4  |      -3.47 | +1.1%            |          1.43 | -1.1%                |             -1.2  | +0.9%             |           1.89 |      401 | -6.0%       | +1.3%            |                  3.73 | +0.7%                |                1.04 | +0.6%             |                   2.49 | +1.9%           | +0.2%               | +1.0%            |
| a_ey_p20                     |    1761 |      531 | -4.8%       | -3.6%         |       0.38 |      -3.31 | +1.5%            |          2.02 | -1.8%                |             -1.58 | +1.3%             |           2.64 |      340 | -6.0%       | +1.4%            |                  2.72 | +0.7%                |                0.62 | +0.7%             |                   1.93 | +2.3%           | +0.2%               | +1.2%            |
| a_ey_p10                     |    1325 |      368 | -4.2%       | -1.8%         |       0.41 |      -2.25 | +2.3%            |          2.76 | -1.2%                |             -0.76 | +2.2%             |           3.22 |      274 | -6.4%       | +2.0%            |                  3.78 | +0.2%                |                0.18 | +1.2%             |                   3.73 | +3.1%           | +0.6%               | +1.8%            |
| a_ebitev_p33                 |    2000 |      618 | -4.3%       | -3.0%         |       0.38 |      -4.26 | +1.1%            |          1.65 | -1.3%                |             -1.89 | +1.0%             |           2.35 |      307 | -7.3%       | +1.2%            |                  2.13 | -0.5%                |               -0.43 | +0.6%             |                   1.51 | +2.1%           | -0.3%               | +0.9%            |
| a_ebitev_p20                 |    1635 |      468 | -4.9%       | -3.3%         |       0.38 |      -3.97 | +1.5%            |          2.68 | -1.9%                |             -2.17 | +1.3%             |           3.36 |      249 | -7.0%       | +1.6%            |                  2.29 | -0.2%                |               -0.19 | +0.8%             |                   1.58 | +2.6%           | -0.0%               | +1.2%            |
| a_ebitev_p10                 |    1191 |      305 | -5.5%       | -3.6%         |       0.39 |      -2.71 | +1.8%            |          1.99 | -2.5%                |             -1.47 | +1.5%             |           2.36 |      196 | -5.3%       | +3.1%            |                  3.25 | +1.4%                |                0.96 | +2.3%             |                   3.15 | +3.4%           | +0.4%               | +1.8%            |
| a_oy_p33                     |    2342 |      725 | -4.1%       | -3.1%         |       0.38 |      -5.06 | +1.2%            |          2.09 | -1.2%                |             -2.96 | +0.9%             |           1.95 |      391 | -6.6%       | +1.3%            |                  2.97 | +0.3%                |                0.35 | +0.7%             |                   1.66 | +2.0%           | -0.2%               | +0.9%            |
| a_oy_p20                     |    2008 |      578 | -4.7%       | -3.7%         |       0.37 |      -5.42 | +1.4%            |          1.85 | -1.6%                |             -3.52 | +1.2%             |           2.03 |      338 | -7.1%       | +1.3%            |                  2.73 | -0.2%                |               -0.28 | +0.7%             |                   1.7  | +2.1%           | -0.3%               | +0.9%            |
| a_oy_p10                     |    1671 |      463 | -4.2%       | -2.7%         |       0.41 |      -3.05 | +2.1%            |          2.95 | -1.1%                |             -1.06 | +2.0%             |           3.24 |      265 | -6.4%       | +2.0%            |                  2.96 | +0.5%                |                0.52 | +1.3%             |                   2.43 | +2.5%           | -0.1%               | +1.2%            |
| b_dd52_20                    |    2203 |      736 | -4.8%       | -3.4%         |       0.39 |      -7.5  | +0.3%            |          0.52 | -1.2%                |             -1.3  | +0.7%             |           2.14 |      380 | -7.6%       | +1.3%            |                  2.52 | -0.9%                |               -0.69 | +0.6%             |                   1.52 | +1.3%           | -0.5%               | +0.4%            |
| b_dd52_30                    |    1418 |      384 | -6.4%       | -5.1%         |       0.34 |      -4.87 | +1.1%            |          1.5  | -2.7%                |             -1.82 | +1.5%             |           3.13 |      286 | -7.1%       | +2.5%            |                  3.65 | -0.7%                |               -0.45 | +1.5%             |                   3.33 | +2.4%           | -1.0%               | +0.9%            |
| b_dd52_40                    |     845 |      193 | -9.3%       | -8.5%         |       0.3  |      -3.1  | +1.1%            |          0.68 | -5.6%                |             -2    | +1.7%             |           1.24 |      178 | -6.1%       | +3.8%            |                  3.91 | +0.2%                |                0.09 | +2.8%             |                   4.5  | +3.9%           | -0.7%               | +2.0%            |
| b_dd52_50                    |     456 |       87 | -11.5%      | -8.5%         |       0.23 |      -4.42 | +2.4%            |          1.12 | -7.8%                |             -3.48 | +2.9%             |           1.66 |       87 | -8.5%       | +4.9%            |                  6.11 | -2.3%                |               -1.14 | +3.8%             |                   6.49 | +6.1%           | +0.0%               | +3.8%            |
| b_dd3y_30                    |    1576 |      451 | -5.8%       | -4.3%         |       0.36 |      -5.5  | +1.4%            |          1.65 | -2.2%                |             -2.36 | +1.8%             |           3.21 |      298 | -6.8%       | +2.0%            |                  3.12 | -0.3%                |               -0.24 | +1.2%             |                   2.62 | +2.4%           | -0.9%               | +0.9%            |
| b_dd52_30_nofund             |    1599 |      442 | -6.7%       | -5.6%         |       0.33 |      -5.07 | +1.1%            |          1.68 | -3.1%                |             -2.02 | +1.6%             |           3.05 |      326 | -7.4%       | +2.2%            |                  3.01 | -1.0%                |               -0.66 | +1.2%             |                   2.63 | +2.1%           | -1.4%               | +0.8%            |
| c_panic_10                   |     186 |       20 | -10.1%      | -11.6%        |       0.2  |            | -2.9%            |               | -4.6%                |                   | -0.4%             |                |       16 | -7.2%       | +0.9%            |                       | -0.9%                |                     | -0.0%             |                        | +2.8%           | +1.1%               | +0.9%            |
| c_panic_20                   |     142 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |       20 | -7.5%       | +0.6%            |                       | -2.0%                |                     | -1.2%             |                        | +2.3%           | +0.6%               | +0.2%            |
| c_panic_30                   |      71 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |        0 |             |                  |                       |                      |                     |                   |                        | +3.6%           | +0.6%               | -0.0%            |
| d_value_08                   |    1838 |      664 | -3.5%       | -2.6%         |       0.41 |      -2.68 | +1.1%            |          1.68 | -0.5%                |             -0.55 | +0.9%             |           1.92 |      370 | -8.0%       | +0.6%            |                  1.43 | -1.0%                |               -1.06 | +0.0%             |                   0.09 | +1.1%           | -0.0%               | +0.6%            |
| d_ey_2x_ty                   |    2416 |      928 | -3.2%       | -2.4%         |       0.42 |      -3.87 | +1.1%            |          1.62 | -0.3%                |             -0.56 | +0.8%             |           1.72 |      590 | -6.5%       | +0.8%            |                  2.56 | +0.3%                |                0.47 | +0.1%             |                   0.47 | +0.7%           | +0.3%               | +0.6%            |
| e_ebitev_top10               |     844 |      282 | -9.4%       | -8.4%         |       0.29 |      -6.34 | +0.3%            |          0.38 | -6.3%                |             -5.51 | +0.2%             |           0.39 |      122 | -6.4%       | +1.3%            |                  1.41 | +1.1%                |                0.5  | +1.2%             |                   1.49 | +2.5%           | -1.2%               | +1.7%            |
| e_fcfy_top10                 |     561 |      209 | -7.2%       | -6.8%         |       0.31 |      -3.08 | +2.1%            |          1.78 | -3.9%                |             -2    | +2.3%             |           2.47 |      108 | -5.5%       | +2.5%            |                  2.93 | +1.9%                |                1.24 | +2.3%             |                   2.68 | +3.3%           | +0.1%               | +2.7%            |
| f_down20_eps_up              |    1145 |      327 | -7.0%       | -5.6%         |       0.32 |      -5.74 | +1.0%            |          1.28 | -3.5%                |             -2.87 | +1.3%             |           3.45 |      233 | -6.3%       | +2.4%            |                  4.77 | +0.2%                |                0.21 | +1.5%             |                   4.64 | +2.5%           | -0.8%               | +1.1%            |
| f_down20_fcfps_up            |    1078 |      301 | -5.7%       | -4.1%         |       0.36 |      -4.22 | +2.2%            |          2.16 | -2.2%                |             -1.5  | +2.4%             |           3.16 |      227 | -7.2%       | +3.2%            |                  5.68 | -0.7%                |               -0.45 | +2.3%             |                   6.56 | +2.7%           | -0.4%               | +1.4%            |
| i_buyback_cheap              |    1021 |      356 | -3.4%       | -2.4%         |       0.42 |      -2.83 | +0.9%            |          1.5  | -0.5%                |             -0.49 | +0.6%             |           1.42 |      191 | -5.7%       | +0.7%            |                  2.2  | +1.3%                |                1.34 | +0.3%             |                   0.74 | +2.1%           | +0.9%               | +1.1%            |
| j_below_ma200_10             |    2181 |      732 | -5.0%       | -3.9%         |       0.38 |     -10.16 | +0.5%            |          0.88 | -1.3%                |             -1.49 | +1.0%             |           3.96 |      386 | -7.6%       | +1.4%            |                  2.85 | -1.0%                |               -0.64 | +0.6%             |                   1.6  | +1.3%           | -0.8%               | +0.5%            |
| j_below_ma200_20             |    1255 |      329 | -8.7%       | -8.5%         |       0.32 |      -6.41 | +0.6%            |          0.77 | -4.9%                |             -3.53 | +1.1%             |           2.03 |      275 | -5.6%       | +3.0%            |                  3.9  | +0.7%                |                0.38 | +1.8%             |                   4.57 | +2.6%           | -1.1%               | +1.2%            |
| j_rsi_below_30               |    2745 |     1069 | -3.7%       | -2.8%         |       0.42 |      -5.55 | +0.4%            |          0.68 | -0.7%                |             -1.6  | +0.3%             |           1.01 |      532 | -7.6%       | +0.1%            |                  0.1  | -0.2%                |               -0.23 | +0.1%             |                   0.16 | +0.8%           | -0.2%               | +0.4%            |
| j_near_52w_low               |    2261 |      916 | -4.2%       | -3.3%         |       0.4  |      -8.12 | +0.8%            |          1.21 | -0.8%                |             -1.14 | +0.9%             |           2.4  |      302 | -8.8%       | +1.5%            |                  1.91 | -1.7%                |               -1.46 | +1.2%             |                   1.45 | +1.1%           | -0.5%               | +0.6%            |
| j_momentum                   |    3203 |     1228 | -2.6%       | -2.0%         |       0.43 |      -4.85 | +0.2%            |          0.38 | +0.2%                |              0.85 | -0.1%             |          -0.38 |      619 | -7.4%       | -0.1%            |                 -0.27 | -0.1%                |               -0.07 | -0.2%             |                  -0.61 | +0.6%           | +0.1%               | +0.1%            |
| j_strong_momentum            |    2881 |     1107 | -3.1%       | -2.6%         |       0.42 |      -4.32 | -0.5%            |         -0.73 | -0.2%                |             -0.6  | -0.7%             |          -2.62 |      580 | -7.8%       | -0.7%            |                 -1.63 | -0.2%                |               -0.22 | -0.6%             |                  -1.43 | +0.0%           | -0.1%               | -0.3%            |
| k_cape_cheap                 |    2181 |      776 | -2.4%       | -1.4%         |       0.45 |      -2.9  | +1.1%            |          1.61 | -0.0%                |             -0.07 | +0.5%             |           1.73 |      538 | -6.3%       | +1.1%            |                       | +0.0%                |                     | +0.0%             |                        | +0.4%           | -0.2%               | +0.0%            |
| k_erp_high                   |    3308 |     1307 | -3.3%       | -2.9%         |       0.41 |      -4.05 | +0.2%            |          0.3  | -0.3%                |             -0.64 | +0.1%             |           0.17 |      542 | -7.0%       | +1.0%            |                  3.62 | -0.3%                |               -0.36 | +0.3%             |                   0.78 | +1.0%           | -0.1%               | +0.3%            |
| m_combo_top10                |     496 |      129 | -7.7%       | -6.8%         |       0.31 |      -4.95 | +4.1%            |          4.21 | -4.9%                |             -3.8  | +3.8%             |           3.74 |       75 | -8.6%       | +1.8%            |                  1.48 | -1.2%                |               -0.49 | +1.8%             |                   1.57 | +4.1%           | -0.4%               | +2.6%            |
| m_combo_top25                |     936 |      272 | -5.4%       | -4.3%         |       0.37 |      -2.1  | +3.0%            |          3.27 | -2.4%                |             -1.07 | +2.7%             |           3.47 |      137 | -7.9%       | +2.7%            |                  3.24 | -0.5%                |               -0.3  | +2.6%             |                   3.34 | +3.3%           | -0.1%               | +1.8%            |
| ab_ey20_dd30                 |     984 |      242 | -7.8%       | -6.3%         |       0.32 |      -4.04 | +1.3%            |          1.2  | -4.4%                |             -2.4  | +1.4%             |           1.64 |      211 | -6.6%       | +2.9%            |                  4.55 | -0.3%                |               -0.2  | +1.7%             |                   4.22 | +3.5%           | -0.6%               | +1.7%            |
| ac_panic20_ey20              |     938 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |      262 | -4.2%       | +3.6%            |                       | +1.4%                |                     | +1.8%             |                        | +3.8%           | +0.9%               | +1.7%            |
| bd_dd30_value08              |     791 |      204 | -6.8%       | -6.4%         |       0.33 |      -4    | +2.4%            |          2.41 | -3.0%                |             -1.63 | +2.9%             |           2.7  |      181 | -7.9%       | +2.8%            |                  4.7  | -1.6%                |               -1.01 | +1.8%             |                   4.07 | +3.0%           | -0.3%               | +1.9%            |
| any_abcd                     |    2689 |      926 | -3.8%       | -2.9%         |       0.39 |      -4.14 | +0.9%            |          1.55 | -0.8%                |             -1.36 | +0.8%             |           2.22 |      486 | -7.4%       | +0.8%            |                  1.75 | -0.5%                |               -0.53 | +0.3%             |                   0.62 | +1.4%           | -0.2%               | +0.5%            |
| g_drop10_1d                  |    1646 |      456 | -6.1%       | -4.7%         |       0.36 |      -4.77 | +0.5%            |          0.67 | -2.8%                |             -2.77 | +0.7%             |           1.24 |      475 | -6.1%       | +1.6%            |                  2.36 | +0.1%                |                0.11 | +0.2%             |                   0.24 | +1.1%           | -0.9%               | +0.3%            |
| g_drop10_1w                  |    1645 |      454 | -6.0%       | -4.9%         |       0.35 |      -4.45 | +0.6%            |          0.7  | -2.7%                |             -2.46 | +0.8%             |           1.18 |      476 | -5.5%       | +2.1%            |                  4.27 | +0.6%                |                0.71 | +0.8%             |                   0.93 | +1.3%           | -0.7%               | +0.5%            |
| g_drop10_1m                  |    1637 |      455 | -6.1%       | -4.9%         |       0.35 |      -5.6  | +0.5%            |          0.59 | -2.8%                |             -3.62 | +0.7%             |           1.32 |      474 | -5.4%       | +2.0%            |                  6.01 | +1.0%                |                0.86 | +1.0%             |                   2.4  | +1.2%           | -0.7%               | +0.5%            |
| CONTROL april30_all_pool     |    8400 |     3414 | -2.8%       | -2.0%         |       0.43 |      -5.31 |                  |               |                      |                   |                   |                |     1603 | -7.1%       |                  |                       |                      |                     |                   |                        |                 |                     |                  |
| CONTROL every_month_all_pool |  100118 |    40933 | -3.1%       | -2.2%         |       0.43 |      -6.68 |                  |               |                      |                   |                   |                |    18567 | -7.4%       |                  |                       |                      |                     |                   |                        |                 |                     |                  |

## Quality >= 7, hold 3 years: every trigger vs SPY and vs random dates

| trigger                      |   n_all |   n_main | main_mean   | main_median   |   main_hit |   t_vs_spy | main_vs_random   |   t_vs_random | main_vs_pool_month   |   t_vs_pool_month | main_timing_adj   |   t_timing_adj |   n_hold | hold_mean   | hold_vs_random   |   t_hold_vs_random_mo | hold_vs_pool_month   |   t_hold_vs_pool_mo | hold_timing_adj   |   t_hold_timing_adj_mo | all_vs_random   | all_vs_pool_month   | all_timing_adj   |
|:-----------------------------|--------:|---------:|:------------|:--------------|-----------:|-----------:|:-----------------|--------------:|:---------------------|------------------:|:------------------|---------------:|---------:|:------------|:-----------------|----------------------:|:---------------------|--------------------:|:------------------|-----------------------:|:----------------|:--------------------|:-----------------|
| a_ey_below_median            |    3065 |      880 | -2.2%       | -1.6%         |       0.46 |      -2.15 | +1.7%            |          2.27 | -0.3%                |             -0.38 | +1.2%             |           2.54 |      918 | -6.9%       | +0.2%            |                  0.19 | -0.1%                |               -0.17 | -0.0%             |                  -0.04 | +1.4%           | +0.2%               | +0.7%            |
| a_ey_p33                     |    2552 |      701 | -2.4%       | -1.9%         |       0.44 |      -2.38 | +2.2%            |          4.43 | -0.5%                |             -0.7  | +1.7%             |           5.6  |      787 | -7.1%       | +0.8%            |                  0.84 | -0.4%                |               -0.43 | +0.5%             |                   1.16 | +1.8%           | +0.2%               | +1.1%            |
| a_ey_p20                     |    2092 |      531 | -3.9%       | -2.2%         |       0.42 |      -3.44 | +1.9%            |          3.24 | -2.1%                |             -2.15 | +1.4%             |           4.61 |      671 | -7.1%       | +0.9%            |                  0.7  | -0.4%                |               -0.45 | +0.5%             |                   0.99 | +2.1%           | -0.1%               | +1.1%            |
| a_ey_p10                     |    1593 |      368 | -3.2%       | -2.3%         |       0.43 |      -2.15 | +2.9%            |          4.32 | -1.3%                |             -0.93 | +2.5%             |           3.97 |      542 | -7.1%       | +2.2%            |                  1.23 | -0.7%                |               -0.71 | +1.5%             |                   2.21 | +3.1%           | +0.5%               | +2.0%            |
| a_ebitev_p33                 |    2338 |      618 | -2.7%       | -1.9%         |       0.44 |      -2.64 | +2.5%            |          3.72 | -0.9%                |             -1.01 | +2.0%             |           2.73 |      645 | -7.8%       | +0.9%            |                  0.62 | -0.9%                |               -0.83 | +0.6%             |                   0.94 | +2.1%           | -0.2%               | +1.0%            |
| a_ebitev_p20                 |    1926 |      468 | -3.7%       | -1.8%         |       0.44 |      -2.86 | +2.5%            |          4    | -1.9%                |             -2.1  | +1.9%             |           3.94 |      540 | -7.7%       | +1.3%            |                  0.73 | -0.8%                |               -0.68 | +1.0%             |                   1.16 | +2.6%           | -0.0%               | +1.4%            |
| a_ebitev_p10                 |    1436 |      305 | -4.8%       | -3.3%         |       0.44 |      -2.81 | +2.7%            |          3.62 | -2.9%                |             -2.02 | +2.1%             |           3.31 |      441 | -6.5%       | +2.7%            |                  1.28 | +0.5%                |                0.33 | +2.6%             |                   2.27 | +3.4%           | +0.4%               | +2.1%            |
| a_oy_p33                     |    2670 |      725 | -3.1%       | -2.6%         |       0.44 |      -3.49 | +2.0%            |          2.68 | -1.1%                |             -2.38 | +1.6%             |           2.42 |      719 | -7.5%       | +1.3%            |                  1.08 | -1.0%                |               -1.45 | +0.8%             |                   1.93 | +1.7%           | -0.4%               | +0.7%            |
| a_oy_p20                     |    2294 |      578 | -3.3%       | -1.8%         |       0.44 |      -3.07 | +2.6%            |          2.63 | -1.3%                |             -1.91 | +2.1%             |           2.53 |      624 | -7.0%       | +1.9%            |                  1.62 | -0.6%                |               -0.78 | +1.2%             |                   2.88 | +2.2%           | -0.2%               | +1.0%            |
| a_oy_p10                     |    1913 |      463 | -3.7%       | -2.8%         |       0.42 |      -2.08 | +2.3%            |          2.6  | -1.6%                |             -1.22 | +2.0%             |           2.84 |      507 | -7.1%       | +2.4%            |                  1.52 | -0.5%                |               -0.55 | +1.9%             |                   2.42 | +2.4%           | -0.4%               | +1.1%            |
| b_dd52_20                    |    2590 |      736 | -3.3%       | -2.6%         |       0.43 |      -4.95 | +1.3%            |          2.19 | -1.1%                |             -0.98 | +1.2%             |           2.73 |      767 | -6.9%       | +1.1%            |                  0.88 | -0.7%                |               -0.83 | +0.2%             |                   0.43 | +1.4%           | -0.4%               | +0.4%            |
| b_dd52_30                    |    1703 |      384 | -4.6%       | -4.0%         |       0.41 |      -3.14 | +2.6%            |          3.61 | -2.3%                |             -1.17 | +2.5%             |           2.84 |      571 | -7.6%       | +1.8%            |                  0.9  | -1.8%                |               -1.68 | +0.7%             |                   0.93 | +2.3%           | -1.0%               | +0.7%            |
| b_dd52_40                    |    1022 |      193 | -7.9%       | -7.4%         |       0.36 |      -3.36 | +3.0%            |          2.25 | -5.7%                |             -1.99 | +2.7%             |           2.26 |      355 | -6.7%       | +4.2%            |                  1.46 | -0.9%                |               -0.37 | +3.4%             |                   3.04 | +4.1%           | -0.7%               | +2.1%            |
| b_dd52_50                    |     532 |       87 | -8.3%       | -7.0%         |       0.28 |      -2.93 | +6.1%            |          2.35 | -5.8%                |             -2.21 | +6.7%             |           3.12 |      163 | -7.2%       | +8.3%            |                  2.06 | -1.9%                |               -0.49 | +7.6%             |                   3.41 | +7.5%           | +0.4%               | +4.7%            |
| b_dd3y_30                    |    1895 |      451 | -4.3%       | -3.6%         |       0.41 |      -3.81 | +2.7%            |          3.54 | -2.0%                |             -1.33 | +2.5%             |           2.61 |      617 | -7.7%       | +1.3%            |                  0.79 | -1.6%                |               -1.45 | +0.5%             |                   0.94 | +2.0%           | -1.1%               | +0.6%            |
| b_dd52_30_nofund             |    1898 |      442 | -5.1%       | -4.2%         |       0.4  |      -2.73 | +3.0%            |          3.47 | -2.8%                |             -1.34 | +2.9%             |           3.03 |      625 | -6.8%       | +2.4%            |                  1.23 | -1.1%                |               -1.16 | +1.2%             |                   1.86 | +2.4%           | -1.2%               | +1.0%            |
| c_panic_10                   |     222 |       20 | -13.1%      | -15.9%        |       0.25 |            | -7.4%            |               | -7.6%                |                   | -4.2%             |                |       52 | -9.7%       | -0.3%            |                 -0.15 | -3.0%                |               -1.69 | -0.3%             |                  -0.31 | +2.2%           | +0.1%               | +0.3%            |
| c_panic_20                   |     161 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |       39 | -12.2%      | -1.4%            |                       | -7.7%                |                     | -3.5%             |                        | +1.9%           | -0.6%               | -0.5%            |
| c_panic_30                   |      71 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |        0 |             |                  |                       |                      |                     |                   |                        | +6.2%           | +0.9%               | +0.7%            |
| d_value_08                   |    1983 |      664 | -1.7%       | -1.2%         |       0.47 |      -1.57 | +2.5%            |          3.03 | +0.4%                |              0.5  | +2.2%             |           3.63 |      515 | -6.9%       | +2.0%            |                  1.37 | -2.0%                |               -2.29 | +0.3%             |                   0.52 | +2.0%           | -0.2%               | +1.0%            |
| d_ey_2x_ty                   |    2623 |      928 | -2.2%       | -1.7%         |       0.45 |      -1.69 | +1.5%            |          1.79 | -0.3%                |             -0.34 | +1.1%             |           2.33 |      797 | -5.4%       | +2.0%            |                  2.01 | -0.7%                |               -1.16 | -0.0%             |                  -0.06 | +1.3%           | +0.1%               | +0.6%            |
| e_ebitev_top10               |     906 |      282 | -7.7%       | -5.6%         |       0.36 |      -5.98 | +2.3%            |          2.08 | -5.7%                |             -5.14 | +1.8%             |           2.11 |      184 | -4.8%       | +2.2%            |                  1.18 | +1.3%                |                0.57 | +1.2%             |                   0.83 | +3.7%           | -0.3%               | +2.5%            |
| e_fcfy_top10                 |     603 |      209 | -7.1%       | -6.7%         |       0.37 |      -2.37 | +2.5%            |          1.5  | -4.8%                |             -1.88 | +2.2%             |           1.7  |      150 | -5.0%       | +3.2%            |                  2.05 | +0.7%                |                0.42 | +2.2%             |                   1.88 | +3.8%           | -0.0%               | +2.8%            |
| f_down20_eps_up              |    1418 |      327 | -6.0%       | -4.1%         |       0.37 |      -4.06 | +2.1%            |          1.86 | -4.0%                |             -2.93 | +2.0%             |           2.93 |      506 | -7.8%       | +1.2%            |                  0.93 | -1.2%                |               -1.08 | +1.2%             |                   2.21 | +1.6%           | -1.2%               | +0.6%            |
| f_down20_fcfps_up            |    1280 |      301 | -5.1%       | -4.1%         |       0.4  |      -3.56 | +3.1%            |          3.17 | -2.9%                |             -1.77 | +3.1%             |           3.47 |      429 | -6.4%       | +3.4%            |                  1.86 | -0.6%                |               -0.49 | +2.5%             |                   3.57 | +2.8%           | -0.6%               | +1.2%            |
| i_buyback_cheap              |    1168 |      356 | -2.1%       | -1.4%         |       0.44 |      -1.42 | +1.7%            |          1.71 | -0.0%                |             -0.01 | +1.5%             |           1.9  |      338 | -6.0%       | -0.0%            |                 -0.02 | +0.5%                |                0.54 | -0.5%             |                  -0.8  | +1.9%           | +0.7%               | +0.9%            |
| j_below_ma200_10             |    2562 |      732 | -3.6%       | -3.1%         |       0.44 |      -2.83 | +1.7%            |          1.95 | -1.3%                |             -1.33 | +1.6%             |          10.47 |      767 | -6.6%       | +1.7%            |                  1.46 | -0.7%                |               -0.73 | +0.7%             |                   1.44 | +1.4%           | -0.8%               | +0.5%            |
| j_below_ma200_20             |    1474 |      329 | -7.0%       | -6.7%         |       0.36 |      -3.41 | +3.1%            |          2.8  | -4.6%                |             -2.16 | +3.0%             |           2.95 |      494 | -6.5%       | +3.7%            |                  1.39 | -1.7%                |               -0.92 | +2.1%             |                   2.6  | +3.0%           | -1.4%               | +1.3%            |
| j_rsi_below_30               |    3096 |     1069 | -2.4%       | -1.2%         |       0.46 |      -5.5  | +1.1%            |          3.14 | -0.2%                |             -0.52 | +0.9%             |           5.96 |      883 | -6.9%       | +0.0%            |                  0.02 | -0.3%                |               -0.39 | -0.3%             |                  -0.66 | +1.1%           | +0.0%               | +0.6%            |
| j_near_52w_low               |    2692 |      916 | -3.2%       | -2.1%         |       0.44 |      -3.35 | +1.4%            |          2.69 | -1.0%                |             -1.11 | +1.3%             |           3.33 |      733 | -7.8%       | +0.8%            |                  0.98 | -0.6%                |               -0.71 | +1.0%             |                   1.88 | +0.9%           | -0.4%               | +0.6%            |
| j_momentum                   |    3525 |     1228 | -2.1%       | -1.9%         |       0.45 |      -3.26 | -0.1%            |         -0.3  | -0.0%                |             -0.07 | -0.3%             |          -1.13 |      941 | -6.1%       | +0.0%            |                  0.01 | +0.6%                |                0.78 | -0.2%             |                  -0.35 | +0.6%           | +0.2%               | +0.1%            |
| j_strong_momentum            |    3096 |     1107 | -2.7%       | -1.6%         |       0.46 |      -2.89 | -0.9%            |         -1.18 | -0.3%                |             -0.53 | -0.9%             |          -1.5  |      795 | -5.8%       | -0.1%            |                 -0.16 | +0.5%                |                0.47 | -0.9%             |                  -1.49 | +0.5%           | +0.1%               | -0.1%            |
| k_cape_cheap                 |    2181 |      776 | -1.3%       | +0.2%         |       0.5  |      -3.24 | +1.5%            |          2.65 | +0.0%                |              0.1  | +0.7%             |           2.14 |      538 | +0.0%       | +6.6%            |                       | +0.0%                |                     | +0.6%             |                        | +2.7%           | -0.4%               | +0.2%            |
| k_erp_high                   |    3308 |     1307 | -2.5%       | -1.8%         |       0.45 |      -3.24 | +0.2%            |          0.34 | -0.2%                |             -0.35 | +0.3%             |           0.64 |      542 | -4.3%       | +3.5%            |                  4.08 | -0.9%                |               -1.12 | +0.5%             |                   1.29 | +2.0%           | -0.2%               | +0.5%            |
| m_combo_top10                |     549 |      129 | -8.4%       | -7.2%         |       0.38 |      -2.99 | +3.6%            |          2.01 | -6.4%                |             -2.42 | +3.5%             |           2.14 |      128 | -10.3%      | +3.4%            |                  1.66 | -3.4%                |               -1.21 | +3.8%             |                   2.26 | +4.2%           | -1.2%               | +2.8%            |
| m_combo_top25                |    1021 |      272 | -4.6%       | -3.8%         |       0.41 |      -2.07 | +3.7%            |          4.01 | -2.5%                |             -1.14 | +3.8%             |           3.89 |      222 | -9.9%       | +3.0%            |                  1.77 | -3.1%                |               -1.82 | +3.2%             |                   2.37 | +3.7%           | -0.7%               | +2.2%            |
| ab_ey20_dd30                 |    1202 |      242 | -5.8%       | -3.7%         |       0.41 |      -3.75 | +3.6%            |          6.55 | -3.9%                |             -1.98 | +3.1%             |           4.3  |      429 | -8.7%       | +1.9%            |                  0.94 | -2.8%                |               -1.88 | +1.1%             |                   1.68 | +3.3%           | -1.0%               | +1.5%            |
| ac_panic20_ey20              |    1084 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |      408 | -1.9%       | +6.4%            |                       | +0.9%                |                     | +2.6%             |                        | +4.5%           | +0.5%               | +1.6%            |
| bd_dd30_value08              |     899 |      204 | -4.5%       | -4.4%         |       0.42 |      -1.97 | +4.9%            |          3.28 | -2.2%                |             -0.71 | +4.9%             |           2.38 |      289 | -9.0%       | +3.2%            |                  1.41 | -4.2%                |               -2.11 | +1.5%             |                   1.87 | +3.5%           | -1.3%               | +1.6%            |
| any_abcd                     |    3073 |      926 | -2.5%       | -1.9%         |       0.44 |      -2.17 | +1.7%            |          2.08 | -0.5%                |             -0.76 | +1.3%             |           3.78 |      870 | -6.6%       | +0.9%            |                  0.81 | -0.3%                |               -0.44 | +0.3%             |                   0.64 | +1.6%           | -0.2%               | +0.6%            |
| g_drop10_1d                  |    1826 |      456 | -3.7%       | -2.6%         |       0.44 |      -3.49 | +2.4%            |          3.17 | -1.5%                |             -1.63 | +2.3%             |           5.27 |      655 | -4.3%       | +3.8%            |                  2.31 | -1.1%                |               -1.07 | +0.4%             |                   0.45 | +2.4%           | -0.8%               | +0.7%            |
| g_drop10_1w                  |    1825 |      454 | -4.0%       | -3.1%         |       0.43 |      -3.88 | +2.1%            |          2.54 | -1.7%                |             -2    | +2.1%             |           3.99 |      656 | -3.7%       | +4.3%            |                  2.53 | -0.6%                |               -0.57 | +0.9%             |                   1.23 | +2.6%           | -0.7%               | +0.8%            |
| g_drop10_1m                  |    1820 |      455 | -3.9%       | -2.8%         |       0.44 |      -3.73 | +2.1%            |          2.29 | -1.6%                |             -1.96 | +2.1%             |           3.68 |      657 | -3.9%       | +3.9%            |                  2.24 | +0.0%                |                0.02 | +1.4%             |                   2.83 | +2.5%           | -0.6%               | +0.9%            |
| CONTROL april30_all_pool     |    9422 |     3414 | -1.9%       | -1.0%         |       0.47 |      -2.78 |                  |               |                      |                   |                   |                |     2625 | -6.3%       |                  |                       |                      |                     |                   |                        |                 |                     |                  |
| CONTROL every_month_all_pool |  112337 |    40933 | -2.2%       | -1.4%         |       0.46 |      -3.61 |                  |               |                      |                   |                   |                |    30786 | -6.8%       |                  |                       |                      |                     |                   |                        |                 |                     |                  |

## Quality >= 8, hold 5 years: every trigger vs SPY and vs random dates

| trigger                      |   n_all |   n_main | main_mean   | main_median   |   main_hit |   t_vs_spy | main_vs_random   |   t_vs_random | main_vs_pool_month   |   t_vs_pool_month | main_timing_adj   |   t_timing_adj |   n_hold | hold_mean   | hold_vs_random   |   t_hold_vs_random_mo | hold_vs_pool_month   |   t_hold_vs_pool_mo | hold_timing_adj   |   t_hold_timing_adj_mo | all_vs_random   | all_vs_pool_month   | all_timing_adj   |
|:-----------------------------|--------:|---------:|:------------|:--------------|-----------:|-----------:|:-----------------|--------------:|:---------------------|------------------:|:------------------|---------------:|---------:|:------------|:-----------------|----------------------:|:---------------------|--------------------:|:------------------|-----------------------:|:----------------|:--------------------|:-----------------|
| a_ey_below_median            |    1338 |      460 | -3.9%       | -2.5%         |       0.41 |      -5.53 | +0.7%            |          1.67 | -1.5%                |             -2.64 | +0.3%             |           0.59 |      260 | -5.7%       | +1.9%            |                  5.95 | +1.2%                |                1.16 | +1.1%             |                   4.03 | +1.8%           | +0.1%               | +0.9%            |
| a_ey_p33                     |    1107 |      356 | -4.2%       | -2.8%         |       0.39 |      -3.53 | +1.1%            |          2.08 | -1.7%                |             -1.73 | +0.7%             |           1.43 |      216 | -5.5%       | +1.8%            |                  3.88 | +1.3%                |                1.25 | +0.9%             |                   2.03 | +2.1%           | +0.1%               | +1.1%            |
| a_ey_p20                     |     897 |      261 | -5.2%       | -4.1%         |       0.36 |      -3.13 | +1.3%            |          2.99 | -2.7%                |             -1.97 | +1.1%             |           2.65 |      179 | -4.7%       | +2.0%            |                  5.5  | +2.1%                |                1.91 | +1.2%             |                   3.8  | +2.6%           | +0.1%               | +1.4%            |
| a_ey_p10                     |     665 |      187 | -5.3%       | -3.9%         |       0.37 |      -2.2  | +2.5%            |          3.37 | -2.7%                |             -1.36 | +2.3%             |           3.81 |      132 | -5.6%       | +2.2%            |                  5.21 | +1.0%                |                1.18 | +1.4%             |                   3.92 | +3.2%           | -0.0%               | +1.8%            |
| a_ebitev_p33                 |    1011 |      317 | -5.0%       | -4.2%         |       0.36 |      -4.09 | +1.0%            |          1.66 | -2.5%                |             -2.53 | +0.8%             |           1.35 |      155 | -5.7%       | +1.9%            |                  2.81 | +1.2%                |                1.3  | +1.1%             |                   1.84 | +2.6%           | -0.2%               | +1.3%            |
| a_ebitev_p20                 |     816 |      237 | -6.0%       | -4.8%         |       0.33 |      -3.37 | +1.4%            |          2.41 | -3.5%                |             -2.61 | +1.3%             |           3.31 |      120 | -4.4%       | +2.7%            |                  4.4  | +2.3%                |                1.68 | +1.7%             |                   3.68 | +3.1%           | -0.1%               | +1.6%            |
| a_ebitev_p10                 |     602 |      155 | -7.3%       | -6.1%         |       0.34 |      -2.7  | +1.7%            |          1.81 | -4.9%                |             -2.16 | +1.5%             |           1.82 |       97 | -4.7%       | +3.0%            |                  2.84 | +2.0%                |                1.51 | +2.2%             |                   2.46 | +3.4%           | -0.3%               | +1.8%            |
| a_oy_p33                     |    1191 |      382 | -4.3%       | -2.7%         |       0.39 |      -4.37 | +1.3%            |          3.22 | -1.8%                |             -2.89 | +1.0%             |           2.64 |      198 | -6.2%       | +2.1%            |                  6.52 | +0.7%                |                1    | +1.3%             |                   4.98 | +2.4%           | -0.1%               | +1.3%            |
| a_oy_p20                     |    1003 |      289 | -5.4%       | -4.1%         |       0.36 |      -5.42 | +1.5%            |          3.33 | -2.8%                |             -5.7  | +1.3%             |           2.82 |      169 | -6.6%       | +2.3%            |                  4.77 | +0.2%                |                0.27 | +1.3%             |                   3.18 | +2.7%           | -0.3%               | +1.3%            |
| a_oy_p10                     |     833 |      225 | -5.4%       | -3.8%         |       0.38 |      -3.43 | +2.3%            |          3.43 | -2.6%                |             -2.46 | +2.1%             |           3.45 |      135 | -6.7%       | +2.1%            |                  3.29 | +0.0%                |                0.03 | +1.2%             |                   2.38 | +3.2%           | -0.2%               | +1.7%            |
| b_dd52_20                    |    1105 |      375 | -5.3%       | -4.3%         |       0.36 |      -5.43 | +0.3%            |          0.73 | -1.8%                |             -1.24 | +1.0%             |           2.78 |      215 | -7.0%       | +1.3%            |                  2.33 | -0.1%                |               -0.18 | +0.5%             |                   1.25 | +1.3%           | -0.6%               | +0.6%            |
| b_dd52_30                    |     657 |      180 | -8.0%       | -7.7%         |       0.29 |      -8.62 | +1.2%            |          1.06 | -4.5%                |             -3.76 | +1.7%             |           2.09 |      144 | -5.9%       | +2.6%            |                  3.78 | +0.8%                |                0.5  | +1.9%             |                   3.8  | +2.6%           | -1.0%               | +1.3%            |
| b_dd52_40                    |     369 |       81 | -13.4%      | -10.6%        |       0.12 |      -6    | +0.5%            |          0.28 | -9.9%                |             -4.52 | +1.3%             |           0.88 |       83 | -6.6%       | +4.6%            |                  3.96 | -0.1%                |               -0.02 | +3.8%             |                   4.03 | +4.1%           | -1.6%               | +2.4%            |
| b_dd52_50                    |     194 |       39 | -13.7%      | -8.5%         |       0.13 |      -3.87 | +3.1%            |          0.7  | -10.2%               |             -3.52 | +3.7%             |           0.9  |       36 | -7.5%       | +6.4%            |                  5.47 | -1.2%                |               -0.4  | +5.6%             |                   5    | +7.0%           | -0.3%               | +4.8%            |
| b_dd3y_30                    |     740 |      216 | -7.6%       | -7.1%         |       0.31 |      -5.69 | +1.3%            |          1.08 | -4.3%                |             -3.67 | +1.7%             |           1.84 |      147 | -6.2%       | +2.1%            |                  2.92 | +0.4%                |                0.29 | +1.3%             |                   2.4  | +2.6%           | -1.1%               | +1.2%            |
| b_dd52_30_nofund             |     739 |      214 | -8.7%       | -8.0%         |       0.27 |      -7.79 | +1.2%            |          1.34 | -5.3%                |             -3.96 | +1.7%             |           2.42 |      161 | -6.8%       | +2.3%            |                  3.08 | -0.1%                |               -0.08 | +1.4%             |                   2.86 | +2.3%           | -1.7%               | +1.1%            |
| c_panic_10                   |     186 |       20 | -10.1%      | -11.6%        |       0.2  |            | -2.4%            |               | -4.0%                |                   | +0.7%             |                |       16 | -7.2%       | +0.9%            |                       | -1.0%                |                     | -0.3%             |                        | +3.2%           | +1.0%               | +1.3%            |
| c_panic_20                   |     142 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |       20 | -7.5%       | +0.5%            |                       | -1.5%                |                     | -1.1%             |                        | +2.6%           | +0.6%               | +0.6%            |
| c_panic_30                   |      71 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |        0 |             |                  |                       |                      |                     |                   |                        | +3.4%           | +0.1%               | -0.1%            |
| d_value_08                   |    1042 |      377 | -4.2%       | -2.4%         |       0.41 |      -3.13 | +0.9%            |          1.61 | -1.7%                |             -1.98 | +0.6%             |           1.69 |      200 | -7.3%       | +0.8%            |                  1.99 | -0.3%                |               -0.26 | +0.1%             |                   0.23 | +1.4%           | -0.5%               | +0.5%            |
| d_ey_2x_ty                   |    1257 |      489 | -3.4%       | -2.5%         |       0.4  |      -5.03 | +1.0%            |          2.47 | -1.2%                |             -1.86 | +0.4%             |           0.85 |      335 | -6.2%       | +1.4%            |                  4.35 | +0.5%                |                0.46 | +0.4%             |                   1.52 | +0.6%           | -0.0%               | +0.2%            |
| e_ebitev_top10               |     387 |      134 | -10.6%      | -9.5%         |       0.22 |      -5.96 | +1.5%            |          1.98 | -7.9%                |             -4.9  | +1.3%             |           2.01 |       60 | -8.7%       | +1.1%            |                  1.37 | -1.0%                |               -0.47 | +1.2%             |                   1.66 | +2.1%           | -2.5%               | +1.5%            |
| e_fcfy_top10                 |     231 |       85 | -9.1%       | -8.3%         |       0.28 |      -4.4  | +2.5%            |          1.55 | -5.9%                |             -3.49 | +2.7%             |           1.82 |       46 | -8.5%       | +1.2%            |                  1.23 | -0.8%                |               -0.29 | +1.1%             |                   1.19 | +2.1%           | -1.3%               | +1.8%            |
| f_down20_eps_up              |     525 |      149 | -9.5%       | -8.6%         |       0.23 |      -6.31 | +0.7%            |          0.71 | -6.2%                |             -4.14 | +1.2%             |           2.3  |      103 | -5.4%       | +2.6%            |                  4.35 | +1.1%                |                0.88 | +1.8%             |                   3.63 | +2.9%           | -1.2%               | +1.4%            |
| f_down20_fcfps_up            |     504 |      142 | -6.7%       | -6.1%         |       0.3  |      -4.99 | +2.4%            |          2.12 | -3.2%                |             -1.95 | +2.9%             |           3.23 |      112 | -7.3%       | +3.4%            |                  5.94 | -0.7%                |               -0.4  | +2.4%             |                   5.32 | +2.6%           | -0.6%               | +1.3%            |
| i_buyback_cheap              |     570 |      202 | -4.0%       | -3.8%         |       0.4  |      -3.33 | +1.4%            |          2.39 | -1.5%                |             -1.62 | +1.0%             |           1.5  |      101 | -5.2%       | +1.1%            |                  1.75 | +1.8%                |                1.25 | +0.6%             |                   0.82 | +2.9%           | +0.9%               | +1.8%            |
| j_below_ma200_10             |    1078 |      384 | -5.2%       | -4.3%         |       0.37 |      -7.73 | +0.9%            |          1.27 | -1.7%                |             -1.45 | +1.5%             |           3.61 |      205 | -7.3%       | +1.0%            |                  1.85 | -0.5%                |               -0.39 | +0.1%             |                   0.37 | +1.2%           | -0.9%               | +0.5%            |
| j_below_ma200_20             |     566 |      148 | -11.4%      | -10.2%        |       0.22 |     -10.84 | +0.9%            |          0.57 | -7.8%                |             -6.01 | +1.5%             |           1.19 |      135 | -6.2%       | +3.1%            |                  4.77 | +0.2%                |                0.14 | +2.1%             |                   4.49 | +2.5%           | -2.0%               | +1.2%            |
| j_rsi_below_30               |    1414 |      562 | -3.8%       | -2.9%         |       0.4  |      -4.02 | +0.3%            |          0.62 | -1.2%                |             -1.73 | +0.2%             |           0.68 |      300 | -7.6%       | +0.5%            |                  0.87 | -0.1%                |               -0.07 | +0.3%             |                   0.88 | +0.8%           | -0.2%               | +0.5%            |
| j_near_52w_low               |    1181 |      489 | -4.0%       | -2.8%         |       0.4  |      -4.5  | +0.8%            |          1.15 | -0.9%                |             -0.88 | +1.0%             |           2.42 |      171 | -8.4%       | +1.6%            |                  2.23 | -1.3%                |               -1.07 | +1.1%             |                   1.4  | +1.4%           | -0.4%               | +0.7%            |
| j_momentum                   |    1661 |      668 | -1.9%       | -1.3%         |       0.45 |      -2.74 | +0.5%            |          1.08 | +0.5%                |              1.26 | +0.2%             |           0.87 |      338 | -7.3%       | +0.7%            |                  1.38 | +0.1%                |                0.11 | +0.3%             |                   0.77 | +0.8%           | +0.2%               | +0.3%            |
| j_strong_momentum            |    1485 |      604 | -2.4%       | -1.8%         |       0.45 |      -2.57 | +0.0%            |          0.05 | +0.1%                |              0.22 | -0.3%             |          -1.29 |      313 | -8.4%       | -0.4%            |                 -0.77 | -0.8%                |               -0.78 | -0.6%             |                  -1.29 | +0.1%           | -0.1%               | -0.1%            |
| k_cape_cheap                 |    1155 |      451 | -2.6%       | -1.3%         |       0.45 |      -2.05 | +0.7%            |          1.01 | -0.8%                |             -1.21 | -0.1%             |          -0.21 |      283 | -6.5%       | +1.0%            |                       | -0.0%                |                     | -0.2%             |                        | +0.6%           | -0.4%               | -0.1%            |
| k_erp_high                   |    1733 |      721 | -3.1%       | -2.1%         |       0.42 |      -3.09 | +0.2%            |          0.45 | -0.4%                |             -0.67 | +0.2%             |           1.14 |      306 | -6.6%       | +1.5%            |                  3.87 | +0.3%                |                0.27 | +0.6%             |                   1.45 | +1.1%           | +0.0%               | +0.5%            |
| m_combo_top10                |     407 |      116 | -8.2%       | -7.1%         |       0.34 |      -2.92 | +3.2%            |          3    | -5.7%                |             -2.62 | +2.9%             |           3.81 |       66 | -9.5%       | +2.2%            |                  2.12 | -2.0%                |               -0.86 | +2.0%             |                   2.06 | +3.0%           | -1.4%               | +1.8%            |
| m_combo_top25                |     740 |      226 | -5.3%       | -3.9%         |       0.38 |      -2.72 | +2.1%            |          3.75 | -2.9%                |             -1.83 | +1.8%             |           4.02 |      116 | -6.9%       | +2.9%            |                  3.46 | +0.6%                |                0.34 | +2.7%             |                   3.63 | +2.8%           | -0.5%               | +1.5%            |
| ab_ey20_dd30                 |     460 |      107 | -10.6%      | -9.7%         |       0.24 |      -7.52 | +1.8%            |          1.42 | -7.5%                |             -6.19 | +2.0%             |           1.78 |      101 | -5.0%       | +3.2%            |                  4.87 | +1.5%                |                0.89 | +2.3%             |                   4.42 | +4.0%           | -0.7%               | +2.3%            |
| ac_panic20_ey20              |     468 |        0 |             |               |            |            |                  |               |                      |                   |                   |                |      130 | -4.7%       | +2.9%            |                       | +1.4%                |                     | +1.4%             |                        | +3.7%           | +0.6%               | +1.9%            |
| bd_dd30_value08              |     420 |      107 | -8.6%       | -7.7%         |       0.31 |      -5.37 | +2.8%            |          2.75 | -4.9%                |             -2.52 | +3.5%             |           3.88 |       94 | -7.0%       | +2.8%            |                  4.55 | -0.5%                |               -0.31 | +1.8%             |                   2.89 | +3.1%           | -0.7%               | +1.7%            |
| any_abcd                     |    1397 |      498 | -4.3%       | -3.1%         |       0.37 |      -3.71 | +0.6%            |          0.93 | -1.8%                |             -2.27 | +0.3%             |           0.74 |      255 | -6.5%       | +1.2%            |                  3.03 | +0.5%                |                0.62 | +0.5%             |                   1.56 | +1.5%           | -0.5%               | +0.6%            |
| g_drop10_1d                  |     789 |      228 | -5.7%       | -4.4%         |       0.34 |      -4.02 | +1.2%            |          1.13 | -2.8%                |             -2.98 | +1.3%             |           1.69 |      252 | -5.3%       | +2.1%            |                  3.62 | +1.2%                |                0.99 | +0.9%             |                   1.11 | +1.3%           | -0.7%               | +0.8%            |
| g_drop10_1w                  |     789 |      227 | -5.8%       | -4.5%         |       0.35 |      -4.01 | +1.1%            |          0.98 | -2.9%                |             -2.88 | +1.3%             |           1.48 |      253 | -4.8%       | +2.4%            |                  5.21 | +1.6%                |                1.29 | +1.3%             |                   2.09 | +1.4%           | -0.6%               | +0.9%            |
| g_drop10_1m                  |     787 |      228 | -6.0%       | -4.2%         |       0.34 |      -4.22 | +1.1%            |          0.95 | -3.0%                |             -3.31 | +1.4%             |           1.74 |      254 | -4.9%       | +2.4%            |                  5.04 | +1.9%                |                1.41 | +1.6%             |                   2.65 | +1.4%           | -0.5%               | +1.0%            |
| CONTROL april30_all_pool     |    4140 |     1745 | -2.4%       | -1.5%         |       0.45 |      -3.75 |                  |               |                      |                   |                   |                |      839 | -7.3%       |                  |                       |                      |                     |                   |                        |                 |                     |                  |
| CONTROL every_month_all_pool |   49393 |    20964 | -2.7%       | -1.7%         |       0.44 |      -4.14 |                  |               |                      |                   |                   |                |     9789 | -7.6%       |                  |                       |                      |                     |                   |                        |                 |                     |                  |

## By holding period, quality >= 7, entries clean 2012+: mean annualised excess vs SPY

xval = hold until P/E is back in the firm's own top 20% (cap 10 years; open positions to today); its means are inflated for every row, controls included, because quick round trips (+20% in 4 months) annualise to large numbers: compare xval only with the controls and use the portfolio table. xtoday = hold to the end of the data; *_staged = 3 tranches 3 months apart.

| trigger                      | x3     | x5    | x10   | xval   | xtoday   | x3_staged   | x5_staged   | x5_vs_pool   | x10_vs_pool   | xval_vs_pool   | x5_staged_vs_pool   |
|:-----------------------------|:-------|:------|:------|:-------|:---------|:------------|:------------|:-------------|:--------------|:---------------|:--------------------|
| CONTROL april30_all_pool     | -3.8%  | -4.2% | -4.5% | +6.1%  | -5.0%    | -3.4%       | -3.9%       |              |               |                |                     |
| CONTROL every_month_all_pool | -4.2%  | -4.4% | -4.7% | +5.1%  | -5.9%    | -3.9%       | -4.2%       |              |               |                |                     |
| a_ebitev_p20                 | -5.8%  | -5.6% | -5.5% | +6.3%  | -6.0%    | -5.2%       | -5.1%       | -1.3%        | -0.9%         | +0.7%          | -1.1%               |
| a_ey_p20                     | -5.7%  | -5.3% | -6.1% | +5.5%  | -6.4%    | -5.2%       | -4.9%       | -0.8%        | -1.5%         | +0.2%          | -0.7%               |
| any_abcd                     | -4.5%  | -5.0% | -4.9% | +6.6%  | -5.9%    | -4.0%       | -4.6%       | -0.7%        | -0.2%         | +1.3%          | -0.6%               |
| b_dd52_30                    | -6.4%  | -6.7% | -7.4% | +9.7%  | -6.4%    | -6.0%       | -6.4%       | -1.8%        | -2.2%         | +1.8%          | -1.7%               |
| c_panic_20                   | -12.2% | -7.5% |       | -10.5% | -9.5%    | -11.5%      | -6.8%       | -2.0%        |               | -23.9%         | -1.4%               |
| d_value_08                   | -4.0%  | -5.1% | -4.2% | +7.4%  | -5.8%    | -3.4%       | -4.7%       | -0.7%        | +0.5%         | +1.2%          | -0.6%               |
| e_ebitev_top10               | -6.5%  | -8.5% | -7.7% | +3.3%  | -6.2%    | -5.1%       | -7.4%       | -4.1%        | -3.0%         | -2.2%          | -3.3%               |
| f_down20_eps_up              | -7.1%  | -6.7% | -7.1% | +7.6%  | -6.2%    | -6.7%       | -6.4%       | -2.0%        | -2.0%         | +1.1%          | -1.8%               |
| g_drop10_1w                  | -3.8%  | -5.7% |       |        |          |             |             | -1.0%        |               |                |                     |
| i_buyback_cheap              | -4.0%  | -4.2% | -4.6% | +4.4%  | -4.6%    | -3.4%       | -3.8%       | +0.2%        | +0.1%         | +0.3%          | +0.2%               |
| j_below_ma200_20             | -6.7%  | -7.3% | -7.9% | +8.0%  | -6.4%    | -6.2%       | -6.8%       | -2.4%        | -2.7%         | -1.0%          | -2.1%               |
| j_momentum                   | -3.9%  | -4.2% | -4.1% | +5.3%  | -6.3%    | -3.5%       | -4.0%       | +0.1%        | +0.4%         | +0.7%          | +0.1%               |
| k_cape_cheap                 | -0.8%  | -4.0% | -4.6% | +14.5% | -5.8%    | -0.4%       | -3.7%       | -0.0%        | -0.1%         | +0.8%          | -0.0%               |
| m_combo_top10                | -9.3%  | -8.0% | -8.8% | +4.7%  | -8.6%    | -8.8%       | -7.7%       | -3.5%        | -4.3%         | -1.2%          | -3.4%               |

## By holding period, quality >= 7, entries all 1999+: mean annualised excess vs SPY

xval = hold until P/E is back in the firm's own top 20% (cap 10 years; open positions to today); its means are inflated for every row, controls included, because quick round trips (+20% in 4 months) annualise to large numbers: compare xval only with the controls and use the portfolio table. xtoday = hold to the end of the data; *_staged = 3 tranches 3 months apart.

| trigger                      | x3    | x5    | x10   | xval   | xtoday   | x3_staged   | x5_staged   | x5_vs_pool   | x10_vs_pool   | xval_vs_pool   | x5_staged_vs_pool   |
|:-----------------------------|:------|:------|:------|:-------|:---------|:------------|:------------|:-------------|:--------------|:---------------|:--------------------|
| CONTROL april30_all_pool     | -0.9% | -1.4% | -1.5% | +7.6%  | -4.4%    | -0.8%       | -1.3%       |              |               |                |                     |
| CONTROL every_month_all_pool | -1.2% | -1.6% | -1.7% | +7.2%  | -5.0%    | -1.2%       | -1.5%       |              |               |                |                     |
| a_ebitev_p20                 | -0.2% | -0.1% | -0.7% | +8.6%  | -4.7%    | -0.2%       | -0.2%       | -0.0%        | +0.2%         | -0.3%          | -0.0%               |
| a_ey_p20                     | -0.6% | -0.4% | -0.9% | +7.0%  | -5.0%    | -0.6%       | -0.4%       | +0.2%        | +0.0%         | -1.4%          | +0.1%               |
| any_abcd                     | -0.7% | -1.1% | -1.2% | +8.4%  | -4.9%    | -0.6%       | -1.0%       | -0.2%        | -0.0%         | +0.5%          | -0.2%               |
| b_dd52_30                    | -1.0% | -1.3% | -1.6% | +11.7% | -5.3%    | -1.1%       | -1.3%       | -1.0%        | -1.0%         | +1.0%          | -1.0%               |
| c_panic_20                   | +2.2% | +2.7% | +2.3% | +7.5%  | -3.7%    | +1.9%       | +2.5%       | +0.6%        | +0.9%         | -5.5%          | +0.6%               |
| d_value_08                   | -0.5% | -1.4% | -0.9% | +9.2%  | -4.7%    | -0.5%       | -1.3%       | -0.0%        | +0.6%         | +0.9%          | -0.1%               |
| e_ebitev_top10               | +0.1% | -1.8% | -2.2% | +9.1%  | -4.7%    | +0.5%       | -1.5%       | -1.2%        | -1.2%         | +0.7%          | -1.1%               |
| f_down20_eps_up              | -1.6% | -1.0% | -1.3% | +8.8%  | -5.2%    | -1.7%       | -1.0%       | -0.8%        | -0.7%         | -0.8%          | -0.8%               |
| g_drop10_1w                  | -0.4% | -1.8% |       |        |          |             |             | -0.7%        |               |                |                     |
| i_buyback_cheap              | +0.2% | +0.1% | -0.2% | +8.4%  | -3.8%    | +0.3%       | +0.1%       | +0.9%        | +1.0%         | +1.0%          | +0.8%               |
| j_below_ma200_20             | -1.0% | -1.4% | -1.7% | +11.2% | -5.3%    | -1.1%       | -1.4%       | -1.1%        | -1.2%         | -0.2%          | -1.1%               |
| j_momentum                   | -0.8% | -1.3% | -1.4% | +9.2%  | -5.2%    | -0.7%       | -1.2%       | +0.1%        | +0.0%         | +2.2%          | +0.1%               |
| k_cape_cheap                 | +0.8% | -1.8% | -2.8% | +11.1% | -5.2%    | +0.7%       | -1.8%       | -0.2%        | -0.2%         | -0.1%          | -0.2%               |
| m_combo_top10                | -0.6% | -0.2% | -0.6% | +9.2%  | -5.9%    | -1.0%       | -0.5%       | -0.4%        | -0.4%         | -0.5%          | -0.7%               |

## Controls (no timing): whole pool every 30 April / every month

| trigger                      | pool   | period                         | ret   |      n | mean   | median   |   hit |   t_year |
|:-----------------------------|:-------|:-------------------------------|:------|-------:|:-------|:---------|------:|---------:|
| CONTROL april30_all_pool     | q7     | main 2012-2018                 | x3    |   3414 | -1.9%  | -1.0%    |  0.47 |    -2.78 |
| CONTROL april30_all_pool     | q7     | main 2012-2018                 | x5    |   3414 | -2.8%  | -2.0%    |  0.43 |    -5.31 |
| CONTROL april30_all_pool     | q7     | holdout 2019+                  | x3    |   2625 | -6.3%  | -5.6%    |  0.34 |    -3.08 |
| CONTROL april30_all_pool     | q7     | holdout 2019+                  | x5    |   1603 | -7.1%  | -6.0%    |  0.3  |          |
| CONTROL april30_all_pool     | q7     | clean 2012+                    | x3    |   6039 | -3.8%  | -2.9%    |  0.42 |    -3.43 |
| CONTROL april30_all_pool     | q7     | clean 2012+                    | x5    |   5017 | -4.2%  | -3.1%    |  0.39 |    -5.33 |
| CONTROL april30_all_pool     | q7     | early 1999-2011 (survivorship) | x3    |   3383 | +4.2%  | +3.7%    |  0.61 |     3.62 |
| CONTROL april30_all_pool     | q7     | early 1999-2011 (survivorship) | x5    |   3383 | +2.7%  | +2.5%    |  0.61 |     3.37 |
| CONTROL april30_all_pool     | q7     | all 1999+                      | x3    |   9422 | -0.9%  | -0.5%    |  0.48 |    -0.89 |
| CONTROL april30_all_pool     | q7     | all 1999+                      | x5    |   8400 | -1.4%  | -0.7%    |  0.47 |    -1.58 |
| CONTROL every_month_all_pool | q7     | main 2012-2018                 | x3    |  40933 | -2.2%  | -1.4%    |  0.46 |    -3.61 |
| CONTROL every_month_all_pool | q7     | main 2012-2018                 | x5    |  40933 | -3.1%  | -2.2%    |  0.43 |    -6.68 |
| CONTROL every_month_all_pool | q7     | holdout 2019+                  | x3    |  30786 | -6.8%  | -6.1%    |  0.34 |    -3.38 |
| CONTROL every_month_all_pool | q7     | holdout 2019+                  | x5    |  18567 | -7.4%  | -6.5%    |  0.3  |          |
| CONTROL every_month_all_pool | q7     | clean 2012+                    | x3    |  71719 | -4.2%  | -3.3%    |  0.41 |    -3.84 |
| CONTROL every_month_all_pool | q7     | clean 2012+                    | x5    |  59500 | -4.4%  | -3.5%    |  0.39 |    -5.93 |
| CONTROL every_month_all_pool | q7     | early 1999-2011 (survivorship) | x3    |  40618 | +3.9%  | +3.3%    |  0.6  |     3.73 |
| CONTROL every_month_all_pool | q7     | early 1999-2011 (survivorship) | x5    |  40618 | +2.6%  | +2.6%    |  0.6  |     3.15 |
| CONTROL every_month_all_pool | q7     | all 1999+                      | x3    | 112337 | -1.2%  | -0.8%    |  0.48 |    -1.17 |
| CONTROL every_month_all_pool | q7     | all 1999+                      | x5    | 100118 | -1.6%  | -0.8%    |  0.47 |    -1.81 |
| CONTROL april30_all_pool     | q8     | main 2012-2018                 | x3    |   1745 | -1.3%  | -0.1%    |  0.5  |    -2.22 |
| CONTROL april30_all_pool     | q8     | main 2012-2018                 | x5    |   1745 | -2.4%  | -1.5%    |  0.45 |    -3.75 |
| CONTROL april30_all_pool     | q8     | holdout 2019+                  | x3    |   1411 | -6.6%  | -5.3%    |  0.34 |    -3.5  |
| CONTROL april30_all_pool     | q8     | holdout 2019+                  | x5    |    839 | -7.3%  | -5.8%    |  0.28 |          |
| CONTROL april30_all_pool     | q8     | clean 2012+                    | x3    |   3156 | -3.6%  | -2.5%    |  0.42 |    -3.12 |
| CONTROL april30_all_pool     | q8     | clean 2012+                    | x5    |   2584 | -4.0%  | -2.8%    |  0.39 |    -4.33 |
| CONTROL april30_all_pool     | q8     | early 1999-2011 (survivorship) | x3    |   1556 | +4.5%  | +3.9%    |  0.62 |     3.97 |
| CONTROL april30_all_pool     | q8     | early 1999-2011 (survivorship) | x5    |   1556 | +3.2%  | +3.2%    |  0.63 |     4.24 |
| CONTROL april30_all_pool     | q8     | all 1999+                      | x3    |   4712 | -1.0%  | -0.3%    |  0.49 |    -0.86 |
| CONTROL april30_all_pool     | q8     | all 1999+                      | x5    |   4140 | -1.3%  | -0.5%    |  0.48 |    -1.32 |
| CONTROL every_month_all_pool | q8     | main 2012-2018                 | x3    |  20964 | -1.6%  | -0.5%    |  0.48 |    -2.62 |
| CONTROL every_month_all_pool | q8     | main 2012-2018                 | x5    |  20964 | -2.7%  | -1.7%    |  0.44 |    -4.14 |
| CONTROL every_month_all_pool | q8     | holdout 2019+                  | x3    |  16568 | -7.0%  | -6.0%    |  0.33 |    -3.8  |
| CONTROL every_month_all_pool | q8     | holdout 2019+                  | x5    |   9789 | -7.6%  | -6.5%    |  0.28 |          |
| CONTROL every_month_all_pool | q8     | clean 2012+                    | x3    |  37532 | -4.0%  | -2.9%    |  0.42 |    -3.44 |
| CONTROL every_month_all_pool | q8     | clean 2012+                    | x5    |  30753 | -4.2%  | -3.2%    |  0.39 |    -4.71 |
| CONTROL every_month_all_pool | q8     | early 1999-2011 (survivorship) | x3    |  18640 | +4.3%  | +3.9%    |  0.61 |     4.27 |
| CONTROL every_month_all_pool | q8     | early 1999-2011 (survivorship) | x5    |  18640 | +3.1%  | +3.1%    |  0.62 |     4.23 |
| CONTROL every_month_all_pool | q8     | all 1999+                      | x3    |  56172 | -1.2%  | -0.6%    |  0.48 |    -1.12 |
| CONTROL every_month_all_pool | q8     | all 1999+                      | x5    |  49393 | -1.5%  | -0.6%    |  0.48 |    -1.54 |

## By entry era, quality >= 7, 5-year hold

| trigger          | all 1999+   | clean 2012+   | early 1999-2011 (survivorship)   | holdout 2019+   | main 2012-2018   |
|:-----------------|:------------|:--------------|:---------------------------------|:----------------|:-----------------|
| a_ebitev_p20     | -0.1%       | -5.6%         | +4.2%                            | -7.0%           | -4.9%            |
| a_ey_p20         | -0.4%       | -5.3%         | +4.4%                            | -6.0%           | -4.8%            |
| any_abcd         | -1.1%       | -5.0%         | +3.2%                            | -7.4%           | -3.8%            |
| b_dd52_30        | -1.3%       | -6.7%         | +3.6%                            | -7.1%           | -6.4%            |
| c_panic_20       | +2.7%       | -7.5%         | +4.3%                            | -7.5%           |                  |
| d_value_08       | -1.4%       | -5.1%         | +3.4%                            | -8.0%           | -3.5%            |
| e_ebitev_top10   | -1.8%       | -8.5%         | +4.4%                            | -6.4%           | -9.4%            |
| f_down20_eps_up  | -1.0%       | -6.7%         | +4.4%                            | -6.3%           | -7.0%            |
| g_drop10_1w      | -1.8%       | -5.7%         | +3.2%                            | -5.5%           | -6.0%            |
| i_buyback_cheap  | +0.1%       | -4.2%         | +5.0%                            | -5.7%           | -3.4%            |
| j_below_ma200_20 | -1.4%       | -7.3%         | +4.0%                            | -5.6%           | -8.7%            |
| j_momentum       | -1.3%       | -4.2%         | +2.8%                            | -7.4%           | -2.6%            |
| k_cape_cheap     | -1.8%       | -4.0%         | +1.5%                            | -6.3%           | -2.4%            |
| m_combo_top10    | -0.2%       | -8.0%         | +5.2%                            | -8.6%           | -7.7%            |

vs firm-matched random dates:

| trigger          | all 1999+   | clean 2012+   | early 1999-2011 (survivorship)   | holdout 2019+   | main 2012-2018   |
|:-----------------|:------------|:--------------|:---------------------------------|:----------------|:-----------------|
| a_ebitev_p20     | +2.6%       | +1.8%         | +2.0%                            | +1.6%           | +1.5%            |
| a_ey_p20         | +2.3%       | +1.7%         | +2.2%                            | +1.4%           | +1.5%            |
| any_abcd         | +1.4%       | +1.0%         | +1.2%                            | +0.8%           | +0.9%            |
| b_dd52_30        | +2.4%       | +1.4%         | +2.2%                            | +2.5%           | +1.1%            |
| c_panic_20       | +2.3%       | -3.8%         | +0.5%                            | +0.6%           |                  |
| d_value_08       | +1.1%       | +1.0%         | +1.1%                            | +0.6%           | +1.1%            |
| e_ebitev_top10   | +2.5%       | +1.0%         | +3.2%                            | +1.3%           | +0.3%            |
| f_down20_eps_up  | +2.5%       | +1.5%         | +3.0%                            | +2.4%           | +1.0%            |
| g_drop10_1w      | +1.3%       | +0.6%         | +1.9%                            | +2.1%           | +0.6%            |
| i_buyback_cheap  | +2.1%       | +1.2%         | +2.1%                            | +0.7%           | +0.9%            |
| j_below_ma200_20 | +2.6%       | +1.5%         | +2.9%                            | +3.0%           | +0.6%            |
| j_momentum       | +0.6%       | +0.2%         | +0.4%                            | -0.1%           | +0.2%            |
| k_cape_cheap     | +0.4%       | +0.6%         | -0.0%                            | +1.1%           | +1.1%            |
| m_combo_top10    | +4.1%       | +3.1%         | +3.6%                            | +1.8%           | +4.1%            |

vs the whole pool bought the same month:

| trigger          | all 1999+   | clean 2012+   | early 1999-2011 (survivorship)   | holdout 2019+   | main 2012-2018   |
|:-----------------|:------------|:--------------|:---------------------------------|:----------------|:-----------------|
| a_ebitev_p20     | -0.0%       | -1.3%         | +1.0%                            | -0.2%           | -1.9%            |
| a_ey_p20         | +0.2%       | -0.8%         | +1.1%                            | +0.7%           | -1.8%            |
| any_abcd         | -0.2%       | -0.7%         | +0.3%                            | -0.5%           | -0.8%            |
| b_dd52_30        | -1.0%       | -1.8%         | -0.3%                            | -0.7%           | -2.7%            |
| c_panic_20       | +0.6%       | -2.0%         | +1.0%                            | -2.0%           |                  |
| d_value_08       | -0.0%       | -0.7%         | +0.8%                            | -1.0%           | -0.5%            |
| e_ebitev_top10   | -1.2%       | -4.1%         | +1.4%                            | +1.1%           | -6.3%            |
| f_down20_eps_up  | -0.8%       | -2.0%         | +0.3%                            | +0.2%           | -3.5%            |
| g_drop10_1w      | -0.7%       | -1.0%         | -0.4%                            | +0.6%           | -2.7%            |
| i_buyback_cheap  | +0.9%       | +0.2%         | +1.7%                            | +1.3%           | -0.5%            |
| j_below_ma200_20 | -1.1%       | -2.4%         | +0.1%                            | +0.7%           | -4.9%            |
| j_momentum       | +0.1%       | +0.1%         | +0.1%                            | -0.1%           | +0.2%            |
| k_cape_cheap     | -0.2%       | -0.0%         | -0.4%                            | +0.0%           | -0.0%            |
| m_combo_top10    | -0.4%       | -3.5%         | +1.7%                            | -1.2%           | -4.9%            |

## Distribution, quality >= 7, 5-year hold, entries 2012+

| trigger          |    n | p05    | p25    | median   | p75   | p95    |   hit | delisted_share   |
|:-----------------|-----:|:-------|:-------|:---------|:------|:-------|------:|:-----------------|
| a_ey_p20         |  871 | -33.0% | -13.5% | -4.0%    | +3.9% | +17.9% |  0.37 | +7.9%            |
| a_ebitev_p20     |  717 | -35.4% | -14.6% | -3.8%    | +4.4% | +20.6% |  0.39 | +9.5%            |
| b_dd52_30        |  670 | -35.1% | -16.7% | -5.8%    | +4.5% | +19.6% |  0.34 | +10.4%           |
| c_panic_20       |   20 | -35.8% | -13.5% | -6.0%    | +1.5% | +9.9%  |  0.35 | +10.0%           |
| d_value_08       | 1034 | -32.4% | -13.6% | -4.1%    | +4.5% | +19.0% |  0.38 | +9.4%            |
| e_ebitev_top10   |  404 | -37.2% | -18.1% | -7.4%    | +2.4% | +18.7% |  0.3  | +12.9%           |
| f_down20_eps_up  |  560 | -34.2% | -15.9% | -5.3%    | +3.2% | +17.5% |  0.33 | +8.4%            |
| i_buyback_cheap  |  547 | -31.9% | -11.9% | -3.0%    | +5.2% | +19.3% |  0.39 | +6.8%            |
| j_below_ma200_20 |  604 | -36.6% | -17.3% | -6.3%    | +4.9% | +19.3% |  0.36 | +11.9%           |
| j_momentum       | 1847 | -30.2% | -12.1% | -3.2%    | +4.7% | +18.7% |  0.39 | +8.3%            |
| k_cape_cheap     | 1314 | -32.0% | -12.2% | -2.9%    | +5.8% | +19.2% |  0.4  | +6.5%            |
| m_combo_top10    |  204 | -33.6% | -18.8% | -7.3%    | +2.8% | +18.4% |  0.31 | +7.8%            |
| any_abcd         | 1412 | -32.8% | -13.4% | -3.8%    | +4.4% | +18.5% |  0.38 | +8.9%            |
| g_drop10_1w      |  930 | -32.7% | -14.2% | -4.6%    | +4.0% | +18.6% |  0.36 |                  |

Worst cases per trigger: worst_cases_q7_5y.csv.

## Events per entry year, quality >= 7 (all triggers in events_by_year_q7.csv)

|   year |   a_ey_p20 |   a_ebitev_p20 |   b_dd52_30 |   c_panic_20 |   d_value_08 |   e_ebitev_top10 |   f_down20_eps_up |   g_drop10_1w |   i_buyback_cheap |   j_below_ma200_20 |   j_momentum |   k_cape_cheap |   m_combo_top10 |   any_abcd |
|-------:|-----------:|---------------:|------------:|-------------:|-------------:|-----------------:|------------------:|--------------:|------------------:|-------------------:|-------------:|---------------:|----------------:|-----------:|
|   1999 |         52 |             47 |          52 |            0 |           33 |               23 |                40 |            24 |                27 |                 32 |          101 |              0 |              29 |         84 |
|   2000 |         39 |             33 |          47 |            0 |           21 |               21 |                34 |            57 |                22 |                 46 |           44 |              0 |              17 |         53 |
|   2001 |         42 |             46 |          34 |           26 |           18 |               17 |                31 |            37 |                26 |                 22 |           41 |              0 |              19 |         40 |
|   2002 |         37 |             42 |          38 |            8 |           48 |               34 |                13 |            32 |                24 |                 37 |           91 |              0 |              18 |         84 |
|   2003 |         36 |             41 |          28 |           11 |           41 |               23 |                36 |            26 |                15 |                 18 |          105 |              0 |              19 |         63 |
|   2004 |         38 |             37 |          16 |           20 |           49 |               38 |                15 |            30 |                15 |                 12 |           85 |              0 |              19 |         71 |
|   2005 |         62 |             52 |          33 |            0 |           53 |               18 |                29 |            44 |                18 |                 14 |          106 |              0 |              23 |        100 |
|   2006 |         53 |             63 |          43 |            0 |           54 |               37 |                28 |            45 |                36 |                 29 |          133 |              0 |              17 |         91 |
|   2007 |         70 |             78 |          56 |            0 |           55 |               31 |                51 |            49 |                46 |                 55 |          110 |              0 |              29 |        102 |
|   2008 |        177 |            162 |         212 |           27 |          137 |               46 |               180 |           224 |                63 |                218 |           71 |            381 |              25 |        183 |
|   2009 |         95 |            115 |          67 |           10 |           87 |               50 |                63 |            29 |                58 |                 65 |          199 |             68 |              25 |        117 |
|   2010 |         71 |             70 |          25 |           10 |           82 |               62 |                12 |            26 |                63 |                 25 |          160 |             71 |              28 |        116 |
|   2011 |        118 |            132 |          97 |           10 |          126 |               40 |                53 |            92 |                61 |                 78 |          110 |            347 |              24 |        173 |
|   2012 |        109 |            101 |          36 |            0 |          100 |               35 |                51 |            58 |                38 |                 27 |          208 |            107 |              16 |        147 |
|   2013 |         62 |             58 |          15 |            0 |           82 |               40 |                12 |            42 |                45 |                 13 |          211 |            103 |              26 |        108 |
|   2014 |         52 |             55 |          41 |            0 |          102 |               48 |                32 |            47 |                55 |                 40 |          128 |            345 |              19 |        136 |
|   2015 |         93 |             79 |          93 |            0 |           91 |               48 |                74 |            74 |                52 |                 79 |          144 |            118 |              16 |        139 |
|   2016 |         76 |             68 |          53 |            0 |          103 |               47 |                50 |            92 |                59 |                 40 |          254 |            103 |              18 |        138 |
|   2017 |         54 |             43 |          40 |            0 |           85 |               30 |                24 |            56 |                49 |                 38 |          148 |              0 |              17 |        110 |
|   2018 |         85 |             64 |         106 |            0 |          101 |               34 |                84 |            85 |                58 |                 92 |          135 |              0 |              17 |        148 |
|   2019 |        137 |             86 |          83 |            0 |          107 |               27 |               105 |            87 |                80 |                 57 |          259 |              0 |              22 |        177 |
|   2020 |        156 |            124 |         175 |           20 |          166 |               38 |               117 |           351 |                69 |                196 |          157 |            538 |              28 |        202 |
|   2021 |         51 |             41 |          32 |            0 |          104 |               59 |                13 |            41 |                42 |                 27 |          208 |              0 |              26 |        114 |
|   2022 |        185 |            165 |         211 |           19 |           74 |               38 |               224 |            85 |                77 |                166 |          107 |              0 |              26 |        216 |
|   2023 |        144 |            127 |          70 |            0 |           67 |               22 |                47 |            93 |                72 |                 49 |          232 |              0 |              26 |        163 |
|   2024 |         53 |             51 |          38 |            0 |           54 |               25 |                31 |            95 |                46 |                 32 |          199 |              0 |              13 |         88 |
|   2025 |        162 |            152 |         172 |            0 |          104 |               42 |               130 |           142 |                70 |                133 |          107 |              0 |              26 |        231 |
|   2026 |        104 |            105 |         120 |            0 |           67 |               35 |                57 |           110 |                62 |                 92 |          214 |              0 |              24 |        155 |

## Portfolio simulation (equal weight, monthly rebalanced; no positions = SPY)

Each event is held 5 years (or, where marked, until the firm's P/E is back in its own top 20%, at most 10 years). Month-end to month-end returns (entry at the trigger month-end close, not the next day); a delisted position earns SPY until its planned exit. `random_dates_cagr`: the same firms entered at random months of their pool membership (10 draws). `CONTROL/k` rows: the whole pool, equal weight, rebalanced monthly, optionally switched to SPY or cash when the CAPE / ERP signal is off.

| start   | portfolio                                         | cagr   | vol    | max_dd   | spy_cagr   | spy_max_dd   | random_dates_cagr   |   avg_positions |   months_all_spy |   events |   share_months_in_pool |
|:--------|:--------------------------------------------------|:-------|:-------|:---------|:-----------|:-------------|:--------------------|----------------:|-----------------:|---------:|-----------------------:|
| 2012-01 | a_ey_p20                                          | +12.7% | +17.2% | -30.9%   | +14.2%     | -23.9%       | +11.7%              |          413.52 |                0 |     1523 |                        |
| 2012-01 | a_ebitev_p20                                      | +13.2% | +18.2% | -31.4%   | +14.2%     | -23.9%       | +11.7%              |          349.52 |                0 |     1319 |                        |
| 2012-01 | b_dd52_30                                         | +12.4% | +18.9% | -31.8%   | +14.2%     | -23.9%       | +12.2%              |          332.49 |                1 |     1285 |                        |
| 2012-01 | c_panic_20                                        | +11.4% | +15.1% | -27.6%   | +14.2%     | -23.9%       | +13.6%              |           12.37 |               98 |       39 |                        |
| 2012-01 | d_value_08                                        | +13.7% | +17.0% | -30.8%   | +14.2%     | -23.9%       | +12.2%              |          412.16 |                0 |     1407 |                        |
| 2012-01 | e_ebitev_top10                                    | +12.9% | +20.7% | -37.4%   | +14.2%     | -23.9%       | +10.7%              |          163.22 |                0 |      568 |                        |
| 2012-01 | f_down20_eps_up                                   | +11.4% | +18.4% | -31.7%   | +14.2%     | -23.9%       | +10.9%              |          285.3  |                1 |     1051 |                        |
| 2012-01 | g_drop10_1w                                       | +13.2% | +17.7% | -29.8%   | +14.2%     | -23.9%       | +13.0%              |          392.57 |                0 |     1458 |                        |
| 2012-01 | i_buyback_cheap                                   | +13.9% | +17.8% | -32.3%   | +14.2%     | -23.9%       | +13.6%              |          243.34 |                1 |      874 |                        |
| 2012-01 | j_below_ma200_20                                  | +11.2% | +19.9% | -33.5%   | +14.2%     | -23.9%       | +11.4%              |          286.35 |                1 |     1081 |                        |
| 2012-01 | j_momentum                                        | +13.2% | +15.5% | -25.2%   | +14.2%     | -23.9%       | +13.6%              |          760.65 |                0 |     2711 |                        |
| 2012-01 | k_cape_cheap                                      | +14.6% | +16.5% | -25.8%   | +14.2%     | -23.9%       | +13.1%              |          442.92 |               19 |     1314 |                        |
| 2012-01 | m_combo_top10                                     | +11.9% | +22.5% | -45.1%   | +14.2%     | -23.9%       | +8.2%               |           88.32 |                1 |      320 |                        |
| 2012-01 | any_abcd                                          | +13.7% | +16.7% | -29.0%   | +14.2%     | -23.9%       | +13.1%              |          626.36 |                0 |     2272 |                        |
| 2012-01 | g_drop10_1d                                       | +13.3% | +17.6% | -29.8%   | +14.2%     | -23.9%       | +13.1%              |          393.07 |                0 |     1460 |                        |
| 2012-01 | a_ey_p20 (exit: own P/E top 20%)                  | +13.7% | +18.3% | -33.8%   | +14.2%     | -23.9%       | +12.2%              |          306.23 |                0 |     1523 |                        |
| 2012-01 | b_dd52_30 (exit: own P/E top 20%)                 | +12.9% | +19.7% | -36.1%   | +14.2%     | -23.9%       | +12.8%              |          219.17 |                1 |     1285 |                        |
| 2012-01 | d_value_08 (exit: own P/E top 20%)                | +14.2% | +18.0% | -33.9%   | +14.2%     | -23.9%       | +12.2%              |          240.01 |                0 |     1407 |                        |
| 2012-01 | m_combo_top10 (exit: own P/E top 20%)             | +11.7% | +21.9% | -45.2%   | +14.2%     | -23.9%       | +7.3%               |           69.96 |                1 |      320 |                        |
| 2012-01 | any_abcd (exit: own P/E top 20%)                  | +14.2% | +17.6% | -31.9%   | +14.2%     | -23.9%       | +13.8%              |          395.17 |                0 |     2272 |                        |
| 2012-01 | CONTROL april30 pool, 5y hold                     | +13.6% | +15.8% | -26.2%   | +14.2%     | -23.9%       |                     |         2140.49 |              nan |     7609 |                        |
| 2012-01 | CONTROL april30 pool, exit: own P/E top 20%       | +14.0% | +17.5% | -32.4%   | +14.2%     | -23.9%       |                     |         1058.31 |              nan |     7609 |                        |
| 2012-01 | CONTROL/k pool EW monthly                         | +13.3% | +15.7% | -26.3%   | +14.2%     | -23.9%       |                     |                 |              nan |      nan |                   1    |
| 2012-01 | CONTROL/k pool if CAPE < 20y median else SPY      | +14.4% | +14.1% | -23.9%   | +14.2%     | -23.9%       |                     |                 |              nan |      nan |                   0.22 |
| 2012-01 | CONTROL/k pool if CAPE < 20y median else cash(0%) | +4.8%  | +5.8%  | -7.0%    | +14.2%     | -23.9%       |                     |                 |              nan |      nan |                   0.22 |
| 2012-01 | CONTROL/k pool if ERP > 20y median else SPY       | +14.7% | +15.1% | -26.3%   | +14.2%     | -23.9%       |                     |                 |              nan |      nan |                   0.59 |
| 2012-01 | CONTROL/k pool if ERP > 20y median else cash(0%)  | +10.9% | +11.7% | -26.3%   | +14.2%     | -23.9%       |                     |                 |              nan |      nan |                   0.59 |
| 1999-01 | a_ey_p20                                          | +12.7% | +17.4% | -43.5%   | +8.3%      | -50.8%       | +12.3%              |          380.26 |                0 |     2413 |                        |
| 1999-01 | a_ebitev_p20                                      | +13.0% | +17.9% | -44.5%   | +8.3%      | -50.8%       | +11.9%              |          351.18 |                0 |     2237 |                        |
| 1999-01 | b_dd52_30                                         | +12.4% | +19.2% | -47.5%   | +8.3%      | -50.8%       | +11.9%              |          311.57 |                0 |     2033 |                        |
| 1999-01 | c_panic_20                                        | +10.5% | +15.2% | -40.8%   | +8.3%      | -50.8%       | +12.6%              |           28.51 |               68 |      161 |                        |
| 1999-01 | d_value_08                                        | +13.1% | +17.2% | -44.5%   | +8.3%      | -50.8%       | +11.8%              |          364.08 |                0 |     2211 |                        |
| 1999-01 | e_ebitev_top10                                    | +14.6% | +20.3% | -49.3%   | +8.3%      | -50.8%       | +12.3%              |          166.03 |                0 |     1008 |                        |
| 1999-01 | f_down20_eps_up                                   | +12.0% | +18.6% | -47.1%   | +8.3%      | -50.8%       | +11.7%              |          257.13 |                0 |     1636 |                        |
| 1999-01 | g_drop10_1w                                       | +13.3% | +18.9% | -45.6%   | +8.3%      | -50.8%       | +12.3%              |          337.66 |                1 |     2173 |                        |
| 1999-01 | i_buyback_cheap                                   | +13.6% | +17.7% | -46.9%   | +8.3%      | -50.8%       | +11.0%              |          214.84 |                0 |     1348 |                        |
| 1999-01 | j_below_ma200_20                                  | +12.7% | +20.1% | -47.3%   | +8.3%      | -50.8%       | +12.4%              |          269.55 |                0 |     1732 |                        |
| 1999-01 | j_momentum                                        | +12.9% | +16.3% | -44.4%   | +8.3%      | -50.8%       | +13.2%              |          648.97 |                0 |     4067 |                        |
| 1999-01 | k_cape_cheap                                      | +9.9%  | +17.2% | -44.9%   | +8.3%      | -50.8%       | +13.0%              |          391.8  |              128 |     2181 |                        |
| 1999-01 | m_combo_top10                                     | +13.2% | +20.8% | -45.1%   | +8.3%      | -50.8%       | +9.1%               |           99.52 |                0 |      612 |                        |
| 1999-01 | any_abcd                                          | +13.0% | +17.3% | -44.9%   | +8.3%      | -50.8%       | +12.1%              |          563.21 |                0 |     3549 |                        |
| 1999-01 | g_drop10_1d                                       | +13.3% | +18.9% | -45.4%   | +8.3%      | -50.8%       | +12.3%              |          337.93 |                1 |     2175 |                        |
| 1999-01 | a_ey_p20 (exit: own P/E top 20%)                  | +13.1% | +18.1% | -44.6%   | +8.3%      | -50.8%       | +11.7%              |          308.9  |                0 |     2413 |                        |
| 1999-01 | b_dd52_30 (exit: own P/E top 20%)                 | +13.0% | +19.9% | -50.6%   | +8.3%      | -50.8%       | +11.3%              |          228.72 |                0 |     2033 |                        |
| 1999-01 | d_value_08 (exit: own P/E top 20%)                | +13.5% | +17.8% | -47.8%   | +8.3%      | -50.8%       | +11.6%              |          237.14 |                0 |     2211 |                        |
| 1999-01 | m_combo_top10 (exit: own P/E top 20%)             | +14.1% | +20.3% | -44.8%   | +8.3%      | -50.8%       | +8.8%               |           83.83 |                0 |      612 |                        |
| 1999-01 | any_abcd (exit: own P/E top 20%)                  | +13.2% | +17.9% | -47.7%   | +8.3%      | -50.8%       | +12.0%              |          398.54 |                0 |     3549 |                        |
| 1999-01 | CONTROL april30 pool, 5y hold                     | +12.9% | +16.4% | -44.9%   | +8.3%      | -50.8%       |                     |         1748.47 |              nan |    10992 |                        |
| 1999-01 | CONTROL april30 pool, exit: own P/E top 20%       | +13.3% | +17.4% | -46.6%   | +8.3%      | -50.8%       |                     |          997.01 |              nan |    10992 |                        |
| 1999-01 | CONTROL/k pool EW monthly                         | +12.7% | +16.2% | -44.2%   | +8.3%      | -50.8%       |                     |                 |              nan |      nan |                   1    |
| 1999-01 | CONTROL/k pool if CAPE < 20y median else SPY      | +9.8%  | +15.8% | -44.7%   | +8.3%      | -50.8%       |                     |                 |              nan |      nan |                   0.26 |
| 1999-01 | CONTROL/k pool if CAPE < 20y median else cash(0%) | +4.1%  | +9.9%  | -41.8%   | +8.3%      | -50.8%       |                     |                 |              nan |      nan |                   0.26 |
| 1999-01 | CONTROL/k pool if ERP > 20y median else SPY       | +12.7% | +16.1% | -44.2%   | +8.3%      | -50.8%       |                     |                 |              nan |      nan |                   0.71 |
| 1999-01 | CONTROL/k pool if ERP > 20y median else cash(0%)  | +10.4% | +13.9% | -44.2%   | +8.3%      | -50.8%       |                     |                 |              nan |      nan |                   0.71 |

## Sanity checks

No lookahead (asserted on every panel row): the statements used at month-end t were filed before t; the share count was filed before t; entry is the first close after t; own-history ranks use months t-120 ... t-1 only; cross-sectional deciles use month t only; CAPE is the previous month's; a drop event uses the pool row of the month-end before the drop. Quality and market cap at each 30 April match the screen backtest's panel (checked on AAPL, KO, MCHP, BBBY: identical quality, market cap within 0.01%).

Known cases: AAPL triggers the 52-week-drawdown rule in 2016-01 (20%) and the price-down / EPS-up and combined-score rules in 2016-04; Coca-Cola, 3M, Nike, Microsoft, IBM and PepsiCo trigger in 2008-10..2009-03.

| check                   | trigger         | symbol   | month   |          x5 |   n | symbols                                                  |       x5_mean |
|:------------------------|:----------------|:---------|:--------|------------:|----:|:---------------------------------------------------------|--------------:|
| AAPL                    | a_ey_p20        | AAPL.US  | 2011-10 |   0.0292764 | nan | nan                                                      | nan           |
| AAPL                    | a_ey_p20        | AAPL.US  | 2015-10 |   0.198495  | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | a_ey_p20        | nan      | nan     | nan         | 115 | ABT GGG PFE PEP MPX SHW SEIC NATI VFC NUS IDXX LNN       |   0.0701933   |
| events 2020-02..2020-04 | a_ey_p20        | nan      | nan     | nan         | 121 | NVEC PAYX CTXS AKAM POWI SHOO ALGN VFC TJX BRKR HI CW    |  -0.0552993   |
| AAPL                    | b_dd52_30       | AAPL.US  | 2013-01 |   0.0780393 | nan | nan                                                      | nan           |
| AAPL                    | b_dd52_30       | AAPL.US  | 2018-12 |   0.228476  | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | b_dd52_30       | nan      | nan     | nan         | 147 | KO MMM GGG NKE MSFT MPX BDX IBM AEO PEP BKE SWK          |   0.0512352   |
| events 2020-02..2020-04 | b_dd52_30       | nan      | nan     | nan         | 144 | HAS ATRI AEIS DORM CSCO CASS PAYX CRVL SHOO BRKR AYI CW  |  -0.0410987   |
| AAPL                    | b_dd52_20       | AAPL.US  | 2012-12 |   0.0389803 | nan | nan                                                      | nan           |
| AAPL                    | b_dd52_20       | AAPL.US  | 2016-01 |   0.266074  | nan | nan                                                      | nan           |
| AAPL                    | b_dd52_20       | AAPL.US  | 2019-01 |   0.216043  | nan | nan                                                      | nan           |
| AAPL                    | b_dd52_20       | AAPL.US  | 2022-06 | nan         | nan | nan                                                      | nan           |
| AAPL                    | b_dd52_20       | AAPL.US  | 2025-06 | nan         | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | b_dd52_20       | nan      | nan     | nan         | 104 | ADP UTMD NKE JNJ TPL CL MKC IBM PEP BKE ORCL ECL         |   0.0418891   |
| events 2020-02..2020-04 | b_dd52_20       | nan      | nan     | nan         | 153 | ADP MCO EW A INTU PAYX IEX NKE GNTX MA EL BRO            |  -0.0464499   |
| events 2008-10..2009-03 | c_panic_20      | nan      | nan     | nan         |  10 | KO PFE MPX GNTX MSFT NATI XOM WAT BDX WDFC               |   0.000625109 |
| events 2020-02..2020-04 | c_panic_20      | nan      | nan     | nan         |  20 | HAS SEIC FLIR CASS ROK CSCO DORM CTXS USNA GILD SSD HELE |  -0.0751979   |
| AAPL                    | d_value_08      | AAPL.US  | 2013-10 |   0.153175  | nan | nan                                                      | nan           |
| AAPL                    | d_value_08      | AAPL.US  | 2016-10 |   0.228157  | nan | nan                                                      | nan           |
| AAPL                    | d_value_08      | AAPL.US  | 2019-10 |   0.146353  | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | d_value_08      | nan      | nan     | nan         | 106 | KO SPGI PFE MSFT MXIM GNTX WAT BDX PEP SEIC SWK LLY      |   0.0554776   |
| events 2020-02..2020-04 | d_value_08      | nan      | nan     | nan         | 131 | AMAT FLIR INTC DHX DORM IEX PAYX NVR SSD MORN EXPD AMGN  |  -0.0778436   |
| AAPL                    | f_down20_eps_up | AAPL.US  | 2013-03 |   0.115035  | nan | nan                                                      | nan           |
| AAPL                    | f_down20_eps_up | AAPL.US  | 2016-04 |   0.261327  | nan | nan                                                      | nan           |
| AAPL                    | f_down20_eps_up | AAPL.US  | 2022-12 | nan         | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | f_down20_eps_up | nan      | nan     | nan         | 126 | KO ADP GGG PFE NKE MSFT WAT EBAY XOM BDX MKC CL          |   0.0487408   |
| events 2020-02..2020-04 | f_down20_eps_up | nan      | nan     | nan         |  89 | HAS TZOO CSCO CASS ATRI CRVL SHOO VFC COLM NUS CTB MPX   |  -0.0416938   |
| AAPL                    | m_combo_top10   | AAPL.US  | 2016-04 |   0.261327  | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | m_combo_top10   | nan      | nan     | nan         |  17 | WAT NDSN MOV ETD FOSL GD ADSK ROK LECO MAS ADBE WWD      |   0.114366    |
| events 2020-02..2020-04 | m_combo_top10   | nan      | nan     | nan         |  12 | CRVL CLB AEO MYGN VRA NSP PVH DDS MOV MIDD SPG TBI       |  -0.0288529   |
| AAPL                    | any_abcd        | AAPL.US  | 2011-10 |   0.0292764 | nan | nan                                                      | nan           |
| AAPL                    | any_abcd        | AAPL.US  | 2014-10 |   0.0923357 | nan | nan                                                      | nan           |
| AAPL                    | any_abcd        | AAPL.US  | 2017-10 |   0.207728  | nan | nan                                                      | nan           |
| events 2008-10..2009-03 | any_abcd        | nan      | nan     | nan         | 103 | PEP SPGI PFE GNTX TPL NKE BDX SHW AEO SEIC NATI DOV      |   0.0626196   |
| events 2020-02..2020-04 | any_abcd        | nan      | nan     | nan         | 149 | IEX PAYX NVEC FLIR ATRI MORN AKAM AMGN SHOO VFC HD BRKR  |  -0.0759663   |

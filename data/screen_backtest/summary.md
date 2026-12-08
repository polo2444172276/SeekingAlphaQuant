# Buffett screen backtest: every US stock, point in time

Does our Buffett scoring (`seekingalpha_quant/scoring/buffett.py`), the shortlist rule
(`scripts/buffett_shortlist.py`) or the management scorecard (`scripts/management_scores.py`)
pick stocks that beat SPY when applied point in time to all US companies, listed and delisted?
Script: `scripts/buffett_screen_backtest.py` (method and caveats in its docstring and below).
Numbers from the 2026-12-08 run (16,247 EODHD fundamentals files; ~6k more symbols still to come),
floor universe (market cap >= $100m in 2025 dollars) unless stated; excess = vs SPY total return,
annualised.

## Verdict

- **The quality score separates losers from the rest; it does not pick winners.** In 2012+ (the
  period where failed firms are in the data) the rank IC of quality vs 1-year excess return is
  +0.076 (t 3.1, positive in 10 of 14 years), +0.12 at 5 years. The median stock in the top quality
  quintile trails SPY by 2.9%/yr vs 9.8% for the bottom quintile (+6.9 points, t 2.4). But
  **equal-weighted means are flat at 1 year** (Q1 +0.7%, Q5 -0.6%): low-quality stocks have a fat
  right tail (a few huge winners) that pays for their many losers. Over 5 years the spread shows in
  means too and is monotonic across the six score buckets (0-3: -11.7%/yr ... 8-9: -3.9%/yr;
  overlapping windows). **No quality bucket beats SPY** after 2011.
- **The value score is the steadier signal**: IC positive in both halves (1999-2006 +0.058, 2012+
  +0.073; all years +0.062, t 4.7) and in banks/insurers too (+0.118, t 4.2). Quintile mean spread
  +3.3%/yr over all years (t 1.9), +1.4% in 2012+ (t 0.8).
- **The shortlist rule (quality >= 7, low volatility, $0.1-10m daily volume) does not beat SPY.**
  2012+: ~73 names a year, equal-weighted -3.7%/yr vs SPY (t -1.3), value-weighted -4.0%, beat SPY
  in 6 of 14 years; above the universe median in 11 of 14 years. Over 5 years: -4.5%/yr vs SPY but
  +2.6%/yr vs the rest of the universe (9 of 10 windows). The no-attention variant (any volume >=
  $0.1m, ~390 names): -3.0%/yr EW, -2.4% VW at 1 year; at 5 years +4.4%/yr vs the rest, 10 of 10
  windows. So the attention filter (small, unwatched stocks) adds nothing. The volatility filter
  empties the list right after crashes (1 name in 2009, 11 in 2020), so it missed both rebounds
  (2020: -26%).
- **Management criteria add little.** Ranked together with the total score (yearly Fama-MacBeth),
  the management score's slope is small and insignificant (2012+: t 1.2 at 1 year, 1.8 at 3, 0.7 at
  5) and negative before 2007. Inside quality >= 7, firms with no red flags beat firms with flags by
  ~2%/yr in 2012+ (t 2.5 at 1 year) but by -3.6% in 1999-2006: at most a weak tie-breaker. The skill
  measures (incremental ROIC, value per retained dollar, buyback timing) show nothing.
- **Banks and insurers: quality has no 1-year signal** (IC +0.027, t 1.2; 2012+ top-minus-bottom
  quintile median -1.2%), some at 3-5 years in 2012+ (IC ~0.09-0.10, t ~3, overlapping); value works.
  AIG scored quality 9.0 and value 1.0 in April 2008, then lost 61% vs SPY: the v2 rules without
  FDIC / underwriting data can't see that risk.
- **1999-2006 looks reversed** (low quality +18%/yr vs high +8.6%). Treat it as a survivorship
  artefact, not evidence (below).

So the pipeline is a **filter against blow-ups and a mild long-horizon quality tilt**, not a
market-beating stock picker. Its edge is relative to other small and mid caps (which as a group
trailed SPY by ~5%/yr after 2011), not relative to SPY.

## Data limitations (read before using any number)

1. **Survivorship before 2012.** The EODHD dump holds delisted firms only if they delisted from about
   2009 on (no delisting inside a 1-year window starting before 2010). The 1999-2009 universe is
   firms that survived to at least 2009: the losers, mostly low-quality and small, are missing, which
   flatters exactly what the screen rejects. ~540 firms (mostly delisted 2009-2018, e.g. McAfee) have
   no share count in their EODHD file; they get SEC XBRL counts, which small filers only report from
   mid-2011, so in 2010-11 about 300 scored firms a year still drop out. Use the `2012+` rows; `all`
   mixes both. Lehman, Enron and WaMu are not in the fundamentals dump at all.
2. **Raw vendor fundamentals.** EODHD statements as EODHD has them today (possibly restated, not as
   first reported), not cross-checked with SEC; the clean file covers only listed firms. Fixes
   applied: goodwill counted once when intangibles equal it, negative SBC set to 0. A sanity filter
   (close >= $1, market cap 1%-100x assets) dropped 2,610 of 54k stock-years with impossible market
   caps (vendor share counts after reverse splits).
3. **Market cap.** EODHD restates share counts for later splits (Apple 1985: 13.7bn shares) while
   `close` is unadjusted; the backtest divides the close by every later split the vendor restated.
   Spot checks: KO April 2000 $117bn, WMT $248bn, AAPL April 2020 $1.31tn, NVDA 2016 $20bn.
   `scripts/buffett_pit_scores.py` used raw close x restated shares until 2026-12-08 (KO end-1998
   $334bn, real ~$165bn); it now uses the same split rule (KO end-1998 $167bn; median value score
   at Berkshire's first buys 0.37 -> 0.48). Known residual: GE (1:8 reverse split 2021 plus
   spin-offs) still comes out ~40% low, because the spin-off price adjustments blur the split ratio.
4. **Delisting returns unknown.** A stock that stops trading is valued at its last close, proceeds
   into SPY. Over 5 years 10.1% of the 0-3 quality bucket delisted (174 of 901 below $1, 277
   after a fall of more than half, i.e. distress) vs 2.4% of the 8-9 bucket (9 of 121 below $1). Distress exits are worse than the last print,
   so the quality spread is if anything understated.
5. **Not point in time:** industry/sector (so the bank / insurance / cyclical branch) are EODHD's
   current labels; the US-address filter uses today's address; analyst counts have no history, so
   the shortlist's analyst filter is not applied. Bank/insurance scoring uses the v2 rules (no FDIC
   or SEC underwriting data); criterion 8 uses the goodwill proxy (no SEC acquisitions).
6. **History requirement.** Ten years of statements (as in today's screen); EODHD cash flows start
   in 1989, so the backtest starts in 1999 and young firms are never scored (universe ~2,000-2,400
   firms a year with the floor).
7. **Overlap.** 3- and 5-year windows start every year: their t-stats are overstated (~sqrt(3),
   sqrt(5)).
8. **Benchmark.** SPY is cap-weighted; after 2009 mega caps beat the typical stock by a wide margin
   (universe median about -5%/yr vs SPY in 2012+), which makes "beat SPY" a hard bar for an equal-weighted small /
   mid-cap list.

## Spot checks

- No leakage: for all 122k panel rows the newest fiscal year used was filed (EODHD filing date, or
  FYE + 90 days) before the 30 April rebalance date.
- KO: quality 8.4-9.0 every year, value 0.13-0.76. AAPL: cyclical branch with quality 4-5 until
  ~2010 (margins swung in the 2000s), 7.9 by 2015, 8.6 by 2020; value 0.98 in 2015.
- Failures: First Republic (labelled general by EODHD's current industry) quality 6.95 in April
  2022, then -100%; Hertz (old) quality 3.4 in 2020, delisted (last price -54%; shareholders later
  recovered); Bed Bath & Beyond quality 8.8 and value 1.0 in 2015 and 2017 (-34%, -65%: a value trap the statements did not show), 7.6 in 2021 (-46%) and 4.9 in 2022 (-100%); Frontier 2.7 in
  2018-19 (-78%, -90%). See spot_checks.csv.

# Tables (generated)

Built by `scripts/buffett_screen_backtest.py` on 2026-12-08. Rebalance every 30 April 1999-2026 (years with fewer than 200 scored firms left out: {1995: 9, 1996: 59, 1997: 68, 1998: 101}); statements filed before that date only; returns from the first close after it, EODHD dividend-adjusted closes, minus SPY total return. Excess returns are annualised and clipped at the pooled 0.5%/99.5% quantiles; tables average the equal-weighted yearly figures across years (t = mean / sd x sqrt(years)). `*_median` columns average the yearly medians instead of means.

10-year Treasury yield: US10Y.GBOND monthly. Sanity filter (raw close >= $1, market cap 1%-100x total assets, < $4.5tn) dropped 2,610 of 54,228 scored stock-years.

**Data are raw EODHD fundamentals** (not the SEC-cross-checked clean file, which covers only listed firms). Known vendor fixes applied inside the scorer: intangibles equal to goodwill counted once, negative stock-based compensation set to 0.

**Survivorship:** the EODHD dump holds delisted firms only if they delisted from about 2009 on (none inside a 1-year window before 2010). Before 2010 the universe is firms that survived to at least 2009: losers are missing, which flatters low-quality and small stocks the most. Firms without EODHD share counts (mostly delisted 2009-2018) use SEC XBRL counts, which small filers only report from mid-2011 (in 2010-11 about 300 scored firms a year still lack a market cap and drop out). `2012+` is the period where failures are in the data.

## Coverage

Panel rows (stock x year, priced, with any statements): 116,616. Scored universe (status ok, US address, USD statements, sane market cap): 51,930 stock-years, 3,935 stocks.

|   year |   priced_with_statements |   scored_ok |   insufficient_history |   universe |   universe_floor |   floor_usd_m |   with_1y_return |   delisted_within_1y |   banks_insurers |   median_quality |
|-------:|-------------------------:|------------:|-----------------------:|-----------:|-----------------:|--------------:|-----------------:|---------------------:|-----------------:|-----------------:|
|   1995 |                     1166 |          11 |                   1136 |          0 |                0 |          47.7 |                0 |                    0 |                0 |                  |
|   1998 |                     1601 |         111 |                   1456 |          0 |                0 |          51.3 |                0 |                    0 |                0 |                  |
|   2001 |                     2428 |         849 |                   1499 |        772 |              661 |          55.3 |              772 |                    0 |              111 |             5.78 |
|   2004 |                     2771 |        1196 |                   1463 |       1073 |              969 |          59.5 |             1073 |                    0 |              144 |             5.95 |
|   2007 |                     3348 |        1618 |                   1523 |       1402 |             1274 |          64.1 |             1402 |                    0 |              215 |             5.86 |
|   2010 |                     3699 |        2419 |                    974 |       1740 |             1519 |          69   |             1740 |                    1 |              251 |             5.4  |
|   2013 |                     4104 |        2741 |                    986 |       2203 |             1919 |          74.4 |             2203 |                   23 |              292 |             5.29 |
|   2016 |                     4819 |        2946 |                   1414 |       2328 |             2045 |          80.1 |             2328 |                   66 |              334 |             5.03 |
|   2019 |                     5193 |        3087 |                   1568 |       2409 |             2122 |          86.2 |             2409 |                   69 |              366 |             4.96 |
|   2022 |                     6637 |        3302 |                   2299 |       2606 |             2299 |          92.9 |             2606 |                   75 |              409 |             4.81 |
|   2025 |                     5725 |        3346 |                   1769 |       2652 |             2272 |         100   |             2652 |                  105 |              414 |             4.76 |

(every third year shown; all years in coverage_by_year.csv)

## 1. Do the scores predict excess returns?

### Quintiles, 1-year excess vs SPY, all scored firms (equal-weighted)

**Universe: no floor**

| score         | period    |   years | Q1    | Q2    | Q3    | Q4    | Q5    | Q5_minus_Q1   |   t_Q5_Q1 | Q1_median   | Q5_median   | Q5_minus_Q1_median   |   t_Q5_Q1_median |   n_per_year |
|:--------------|:----------|--------:|:------|:------|:------|:------|:------|:--------------|----------:|:------------|:------------|:---------------------|-----------------:|-------------:|
| total_score   | 1999-2006 |       8 | 21.8% | 16.6% | 16.0% | 14.1% | 9.8%  | -12.0%        |     -1.97 | 7.9%        | 5.9%        | -2.0%                |            -0.52 |       906.38 |
| total_score   | 2007+     |      19 | 2.3%  | 1.5%  | 1.5%  | 0.6%  | 0.4%  | -1.9%         |     -0.46 | -10.9%      | -1.8%       | 9.1%                 |             3.23 |      2208.26 |
| total_score   | 2012+     |      14 | 0.3%  | 0.1%  | 0.7%  | -0.2% | -0.7% | -0.9%         |     -0.22 | -13.5%      | -3.0%       | 10.4%                |             3.3  |      2423.79 |
| total_score   | all       |      27 | 8.1%  | 6.0%  | 5.8%  | 4.6%  | 3.2%  | -4.9%         |     -1.41 | -5.3%       | 0.5%        | 5.8%                 |             2.38 |      1822.52 |
| quality_score | 1999-2006 |       8 | 21.9% | 17.2% | 15.9% | 14.1% | 9.1%  | -12.9%        |     -2.13 | 8.0%        | 5.3%        | -2.7%                |            -0.73 |       906.38 |
| quality_score | 2007+     |      19 | 2.4%  | 1.4%  | 1.3%  | 0.3%  | 0.9%  | -1.5%         |     -0.37 | -10.3%      | -1.6%       | 8.6%                 |             3.19 |      2208.26 |
| quality_score | 2012+     |      14 | 0.3%  | 0.1%  | 0.6%  | -0.7% | -0.3% | -0.6%         |     -0.14 | -12.7%      | -2.9%       | 9.8%                 |             3.18 |      2423.79 |
| quality_score | all       |      27 | 8.2%  | 6.1%  | 5.6%  | 4.4%  | 3.3%  | -4.9%         |     -1.4  | -4.9%       | 0.4%        | 5.3%                 |             2.2  |      1822.52 |
| value_score   | 1999-2006 |       8 | 8.2%  | 17.9% | 19.6% | 15.5% | 17.1% | 8.9%          |      2.05 | 4.4%        | 11.0%       | 6.5%                 |             1.95 |       906.38 |
| value_score   | 2007+     |      19 | 0.6%  | 2.2%  | 1.1%  | -0.0% | 2.5%  | 2.0%          |      1.16 | -5.1%       | -1.3%       | 3.8%                 |             2.48 |      2208.26 |
| value_score   | 2012+     |      14 | -0.8% | 0.4%  | -0.6% | -0.7% | 1.7%  | 2.5%          |      1.17 | -6.6%       | -2.3%       | 4.4%                 |             2.22 |      2423.79 |
| value_score   | all       |      27 | 2.8%  | 6.8%  | 6.6%  | 4.6%  | 6.9%  | 4.0%          |      2.22 | -2.3%       | 2.3%        | 4.6%                 |             3.18 |      1822.52 |

**Universe: floor $100m real**

| score         | period    |   years | Q1    | Q2    | Q3    | Q4    | Q5    | Q5_minus_Q1   |   t_Q5_Q1 | Q1_median   | Q5_median   | Q5_minus_Q1_median   |   t_Q5_Q1_median |   n_per_year |
|:--------------|:----------|--------:|:------|:------|:------|:------|:------|:--------------|----------:|:------------|:------------|:---------------------|-----------------:|-------------:|
| total_score   | 1999-2006 |       8 | 17.4% | 15.0% | 13.3% | 12.9% | 9.3%  | -8.1%         |     -1.54 | 7.4%        | 6.0%        | -1.4%                |            -0.5  |       804.25 |
| total_score   | 2007+     |      19 | 1.2%  | 1.0%  | 0.8%  | 0.3%  | 0.5%  | -0.6%         |     -0.2  | -9.1%       | -1.5%       | 7.6%                 |             3.19 |      1934.84 |
| total_score   | 2012+     |      14 | 0.2%  | -0.0% | -0.4% | -0.6% | -0.6% | -0.9%         |     -0.23 | -10.6%      | -2.8%       | 7.7%                 |             2.76 |      2122.5  |
| total_score   | all       |      27 | 6.0%  | 5.2%  | 4.5%  | 4.0%  | 3.1%  | -2.9%         |     -1.02 | -4.2%       | 0.7%        | 4.9%                 |             2.47 |      1599.85 |
| quality_score | 1999-2006 |       8 | 18.0% | 14.8% | 13.9% | 12.5% | 8.6%  | -9.4%         |     -1.88 | 7.6%        | 4.9%        | -2.7%                |            -1.04 |       804.25 |
| quality_score | 2007+     |      19 | 1.6%  | 0.9%  | 0.5%  | 0.0%  | 0.8%  | -0.7%         |     -0.22 | -8.5%       | -1.5%       | 7.0%                 |             2.9  |      1934.84 |
| quality_score | 2012+     |      14 | 0.7%  | -0.5% | -0.2% | -0.8% | -0.6% | -1.3%         |     -0.33 | -9.8%       | -2.9%       | 6.9%                 |             2.39 |      2122.5  |
| quality_score | all       |      27 | 6.4%  | 5.0%  | 4.5%  | 3.7%  | 3.1%  | -3.3%         |     -1.16 | -3.8%       | 0.4%        | 4.2%                 |             2.05 |      1599.85 |
| value_score   | 1999-2006 |       8 | 7.6%  | 15.4% | 15.1% | 14.7% | 15.2% | 7.6%          |      1.8  | 4.1%        | 10.6%       | 6.5%                 |             1.9  |       804.25 |
| value_score   | 2007+     |      19 | 0.5%  | 0.5%  | 0.7%  | 0.1%  | 2.0%  | 1.5%          |      0.96 | -4.6%       | -1.2%       | 3.3%                 |             2.24 |      1934.84 |
| value_score   | 2012+     |      14 | -0.6% | -0.7% | -0.7% | -0.3% | 0.9%  | 1.4%          |      0.76 | -6.0%       | -2.2%       | 3.8%                 |             1.94 |      2122.5  |
| value_score   | all       |      27 | 2.6%  | 4.9%  | 5.0%  | 4.4%  | 5.9%  | 3.3%          |      1.94 | -2.0%       | 2.3%        | 4.3%                 |             2.95 |      1599.85 |

### Rank IC vs 1-year excess (Spearman per year; t across years)

| universe         | group            | score         | period    |   years |     ic |   ic_t | ic_positive_share   |
|:-----------------|:-----------------|:--------------|:----------|--------:|-------:|-------:|:--------------------|
| no floor         | all              | total_score   | 1999-2006 |       8 | -0.013 | -0.314 | 37.5%               |
| no floor         | all              | total_score   | 2007+     |      19 |  0.094 |  4.088 | 84.2%               |
| no floor         | all              | total_score   | 2012+     |      14 |  0.101 |  4.149 | 85.7%               |
| no floor         | all              | total_score   | all       |      27 |  0.062 |  2.815 | 70.4%               |
| no floor         | all              | quality_score | 1999-2006 |       8 | -0.024 | -0.575 | 37.5%               |
| no floor         | all              | quality_score | 2007+     |      19 |  0.091 |  3.807 | 78.9%               |
| no floor         | all              | quality_score | 2012+     |      14 |  0.096 |  3.763 | 78.6%               |
| no floor         | all              | quality_score | all       |      27 |  0.057 |  2.478 | 66.7%               |
| no floor         | all              | value_score   | 1999-2006 |       8 |  0.06  |  2.047 | 62.5%               |
| no floor         | all              | value_score   | 2007+     |      19 |  0.076 |  4.673 | 78.9%               |
| no floor         | all              | value_score   | 2012+     |      14 |  0.091 |  4.989 | 92.9%               |
| no floor         | all              | value_score   | all       |      27 |  0.071 |  5.046 | 74.1%               |
| no floor         | all              | mgmt_score    | 1999-2006 |       8 | -0.032 | -1.582 | 37.5%               |
| no floor         | all              | mgmt_score    | 2007+     |      19 |  0.05  |  3.096 | 78.9%               |
| no floor         | all              | mgmt_score    | 2012+     |      14 |  0.047 |  2.489 | 78.6%               |
| no floor         | all              | mgmt_score    | all       |      27 |  0.026 |  1.748 | 66.7%               |
| floor $100m real | all              | total_score   | 1999-2006 |       8 | -0.012 | -0.324 | 37.5%               |
| floor $100m real | all              | total_score   | 2007+     |      19 |  0.081 |  3.768 | 73.7%               |
| floor $100m real | all              | total_score   | 2012+     |      14 |  0.08  |  3.459 | 71.4%               |
| floor $100m real | all              | total_score   | all       |      27 |  0.054 |  2.675 | 63.0%               |
| floor $100m real | all              | quality_score | 1999-2006 |       8 | -0.023 | -0.627 | 37.5%               |
| floor $100m real | all              | quality_score | 2007+     |      19 |  0.079 |  3.45  | 73.7%               |
| floor $100m real | all              | quality_score | 2012+     |      14 |  0.076 |  3.067 | 71.4%               |
| floor $100m real | all              | quality_score | all       |      27 |  0.049 |  2.31  | 63.0%               |
| floor $100m real | all              | value_score   | 1999-2006 |       8 |  0.058 |  1.987 | 75.0%               |
| floor $100m real | all              | value_score   | 2007+     |      19 |  0.064 |  4.291 | 84.2%               |
| floor $100m real | all              | value_score   | 2012+     |      14 |  0.073 |  4.25  | 92.9%               |
| floor $100m real | all              | value_score   | all       |      27 |  0.062 |  4.684 | 81.5%               |
| floor $100m real | all              | mgmt_score    | 1999-2006 |       8 | -0.029 | -1.241 | 37.5%               |
| floor $100m real | all              | mgmt_score    | 2007+     |      19 |  0.044 |  2.728 | 73.7%               |
| floor $100m real | all              | mgmt_score    | 2012+     |      14 |  0.039 |  2.29  | 71.4%               |
| floor $100m real | all              | mgmt_score    | all       |      27 |  0.022 |  1.515 | 63.0%               |
| floor $100m real | general+cyclical | total_score   | 1999-2006 |       8 | -0.006 | -0.211 | 50.0%               |
| floor $100m real | general+cyclical | total_score   | 2007+     |      19 |  0.088 |  4.046 | 78.9%               |
| floor $100m real | general+cyclical | total_score   | 2012+     |      14 |  0.082 |  3.375 | 78.6%               |
| floor $100m real | general+cyclical | total_score   | all       |      27 |  0.06  |  3.174 | 70.4%               |
| floor $100m real | general+cyclical | quality_score | 1999-2006 |       8 | -0.014 | -0.498 | 50.0%               |
| floor $100m real | general+cyclical | quality_score | 2007+     |      19 |  0.087 |  3.825 | 78.9%               |
| floor $100m real | general+cyclical | quality_score | 2012+     |      14 |  0.081 |  3.157 | 78.6%               |
| floor $100m real | general+cyclical | quality_score | all       |      27 |  0.057 |  2.871 | 70.4%               |
| floor $100m real | general+cyclical | value_score   | 1999-2006 |       8 |  0.051 |  1.971 | 75.0%               |
| floor $100m real | general+cyclical | value_score   | 2007+     |      19 |  0.061 |  4.928 | 84.2%               |
| floor $100m real | general+cyclical | value_score   | 2012+     |      14 |  0.061 |  4.23  | 78.6%               |
| floor $100m real | general+cyclical | value_score   | all       |      27 |  0.058 |  5.107 | 81.5%               |
| floor $100m real | general+cyclical | mgmt_score    | 1999-2006 |       8 | -0.04  | -1.57  | 37.5%               |
| floor $100m real | general+cyclical | mgmt_score    | 2007+     |      19 |  0.047 |  2.815 | 78.9%               |
| floor $100m real | general+cyclical | mgmt_score    | 2012+     |      14 |  0.046 |  2.548 | 78.6%               |
| floor $100m real | general+cyclical | mgmt_score    | all       |      27 |  0.021 |  1.349 | 66.7%               |
| floor $100m real | bank+insurance   | total_score   | 1999-2006 |       8 |  0.037 |  1.155 | 50.0%               |
| floor $100m real | bank+insurance   | total_score   | 2007+     |      19 |  0.048 |  1.63  | 63.2%               |
| floor $100m real | bank+insurance   | total_score   | 2012+     |      14 |  0.034 |  1.13  | 64.3%               |
| floor $100m real | bank+insurance   | total_score   | all       |      27 |  0.045 |  1.988 | 59.3%               |
| floor $100m real | bank+insurance   | quality_score | 1999-2006 |       8 |  0.003 |  0.139 | 37.5%               |
| floor $100m real | bank+insurance   | quality_score | 2007+     |      19 |  0.038 |  1.209 | 57.9%               |
| floor $100m real | bank+insurance   | quality_score | 2012+     |      14 |  0.022 |  0.714 | 57.1%               |
| floor $100m real | bank+insurance   | quality_score | all       |      27 |  0.027 |  1.2   | 51.9%               |
| floor $100m real | bank+insurance   | value_score   | 1999-2006 |       8 |  0.18  |  3.364 | 87.5%               |
| floor $100m real | bank+insurance   | value_score   | 2007+     |      19 |  0.092 |  2.912 | 73.7%               |
| floor $100m real | bank+insurance   | value_score   | 2012+     |      14 |  0.102 |  2.839 | 78.6%               |
| floor $100m real | bank+insurance   | value_score   | all       |      27 |  0.118 |  4.236 | 77.8%               |
| floor $100m real | bank+insurance   | mgmt_score    | 1999-2006 |       8 |  0.086 |  2.291 | 75.0%               |
| floor $100m real | bank+insurance   | mgmt_score    | 2007+     |      19 | -0.002 | -0.062 | 52.6%               |
| floor $100m real | bank+insurance   | mgmt_score    | 2012+     |      14 | -0.008 | -0.246 | 50.0%               |
| floor $100m real | bank+insurance   | mgmt_score    | all       |      27 |  0.024 |  1.091 | 59.3%               |

### Rank IC at 3 and 5 years (overlapping windows: t-stats overstated)

| universe         | score         |   horizon | period    |   years |     ic |   ic_t |
|:-----------------|:--------------|----------:|:----------|--------:|-------:|-------:|
| floor $100m real | total_score   |         3 | 1999-2006 |       8 | -0.003 | -0.074 |
| floor $100m real | total_score   |         3 | 2007+     |      17 |  0.109 |  7.066 |
| floor $100m real | total_score   |         3 | 2012+     |      12 |  0.128 |  8.719 |
| floor $100m real | total_score   |         3 | all       |      25 |  0.073 |  3.776 |
| floor $100m real | total_score   |         5 | 1999-2006 |       8 | -0.024 | -1.025 |
| floor $100m real | total_score   |         5 | 2007+     |      15 |  0.114 |  7.462 |
| floor $100m real | total_score   |         5 | 2012+     |      10 |  0.129 |  8.923 |
| floor $100m real | total_score   |         5 | all       |      23 |  0.066 |  3.498 |
| floor $100m real | quality_score |         3 | 1999-2006 |       8 | -0.014 | -0.345 |
| floor $100m real | quality_score |         3 | 2007+     |      17 |  0.106 |  6.717 |
| floor $100m real | quality_score |         3 | 2012+     |      12 |  0.123 |  7.783 |
| floor $100m real | quality_score |         3 | all       |      25 |  0.067 |  3.382 |
| floor $100m real | quality_score |         5 | 1999-2006 |       8 | -0.036 | -1.528 |
| floor $100m real | quality_score |         5 | 2007+     |      15 |  0.11  |  7.185 |
| floor $100m real | quality_score |         5 | 2012+     |      10 |  0.124 |  8.389 |
| floor $100m real | quality_score |         5 | all       |      23 |  0.059 |  3.054 |
| floor $100m real | value_score   |         3 | 1999-2006 |       8 |  0.056 |  1.795 |
| floor $100m real | value_score   |         3 | 2007+     |      17 |  0.086 |  5.153 |
| floor $100m real | value_score   |         3 | 2012+     |      12 |  0.104 |  5.353 |
| floor $100m real | value_score   |         3 | all       |      25 |  0.076 |  5.092 |
| floor $100m real | value_score   |         5 | 1999-2006 |       8 |  0.05  |  2.066 |
| floor $100m real | value_score   |         5 | 2007+     |      15 |  0.091 |  5.578 |
| floor $100m real | value_score   |         5 | 2012+     |      10 |  0.102 |  5.09  |
| floor $100m real | value_score   |         5 | all       |      23 |  0.077 |  5.529 |
| floor $100m real | mgmt_score    |         3 | 1999-2006 |       8 | -0.018 | -0.672 |
| floor $100m real | mgmt_score    |         3 | 2007+     |      17 |  0.061 |  4.678 |
| floor $100m real | mgmt_score    |         3 | 2012+     |      12 |  0.059 |  4.195 |
| floor $100m real | mgmt_score    |         3 | all       |      25 |  0.036 |  2.554 |
| floor $100m real | mgmt_score    |         5 | 1999-2006 |       8 | -0.03  | -0.848 |
| floor $100m real | mgmt_score    |         5 | 2007+     |      15 |  0.041 |  3.44  |
| floor $100m real | mgmt_score    |         5 | 2012+     |      10 |  0.042 |  3.868 |
| floor $100m real | mgmt_score    |         5 | all       |      23 |  0.016 |  1.044 |

### Quality-score buckets (0-9), general + cyclical, floor universe

**1-year excess (annualised)**

| period    | bucket   |    n |   years | mean_excess_avg_of_years   |      t | median_excess_pooled   | beat_spy_share   | delisted_share   |
|:----------|:---------|-----:|--------:|:---------------------------|-------:|:-----------------------|:-----------------|:-----------------|
| 1999-2006 | 0-3      |  768 |       8 | 23.8%                      |  2.859 | 7.0%                   | 55.9%            | 0.0%             |
| 1999-2006 | 3-5      | 1277 |       8 | 14.4%                      |  2.935 | 8.0%                   | 59.6%            | 0.0%             |
| 1999-2006 | 5-6      |  866 |       8 | 16.0%                      |  3.113 | 10.2%                  | 63.6%            | 0.0%             |
| 1999-2006 | 6-7      |  980 |       8 | 14.0%                      |  2.714 | 7.0%                   | 61.2%            | 0.0%             |
| 1999-2006 | 7-8      |  910 |       8 | 13.1%                      |  3.055 | 5.1%                   | 58.6%            | 0.0%             |
| 1999-2006 | 8-9      |  655 |       8 | 8.9%                       |  1.623 | 2.3%                   | 53.9%            | 0.0%             |
| 2012+     | 0-3      | 6572 |      14 | 0.5%                       |  0.106 | -11.4%                 | 38.7%            | 3.1%             |
| 2012+     | 3-5      | 5488 |      14 | 0.1%                       |  0.02  | -5.6%                  | 41.6%            | 3.6%             |
| 2012+     | 5-6      | 2854 |      14 | 0.2%                       |  0.08  | -4.2%                  | 43.5%            | 4.1%             |
| 2012+     | 6-7      | 3322 |      14 | -0.4%                      | -0.134 | -4.2%                  | 43.4%            | 2.7%             |
| 2012+     | 7-8      | 3445 |      14 | -0.2%                      | -0.083 | -3.2%                  | 45.2%            | 1.8%             |
| 2012+     | 8-9      | 3509 |      14 | -1.1%                      | -0.651 | -2.4%                  | 45.1%            | 0.7%             |

**3-year excess (annualised)**

| period    | bucket   |    n |   years | mean_excess_avg_of_years   |      t | median_excess_pooled   | beat_spy_share   | delisted_share   |
|:----------|:---------|-----:|--------:|:---------------------------|-------:|:-----------------------|:-----------------|:-----------------|
| 1999-2006 | 0-3      |  768 |       8 | 6.3%                       |  1.762 | 2.0%                   | 54.2%            | 0.0%             |
| 1999-2006 | 3-5      | 1277 |       8 | 8.8%                       |  3.716 | 6.4%                   | 63.7%            | 0.0%             |
| 1999-2006 | 5-6      |  866 |       8 | 9.2%                       |  3.99  | 7.2%                   | 65.8%            | 0.0%             |
| 1999-2006 | 6-7      |  980 |       8 | 9.1%                       |  4.07  | 6.2%                   | 64.4%            | 0.0%             |
| 1999-2006 | 7-8      |  910 |       8 | 7.2%                       |  3.041 | 4.8%                   | 62.4%            | 0.0%             |
| 1999-2006 | 8-9      |  655 |       8 | 7.0%                       |  3.095 | 3.8%                   | 61.4%            | 0.0%             |
| 2012+     | 0-3      | 5404 |      12 | -11.4%                     | -7.332 | -10.5%                 | 32.1%            | 9.7%             |
| 2012+     | 3-5      | 4713 |      12 | -7.5%                      | -5.356 | -6.0%                  | 35.7%            | 12.1%            |
| 2012+     | 5-6      | 2486 |      12 | -5.4%                      | -4.517 | -4.0%                  | 39.9%            | 12.4%            |
| 2012+     | 6-7      | 2855 |      12 | -5.6%                      | -3.983 | -4.5%                  | 38.2%            | 9.2%             |
| 2012+     | 7-8      | 2961 |      12 | -3.9%                      | -3.482 | -3.3%                  | 40.8%            | 4.8%             |
| 2012+     | 8-9      | 2977 |      12 | -3.6%                      | -3.218 | -2.8%                  | 42.2%            | 2.5%             |

**5-year excess (annualised)**

| period    | bucket   |    n |   years | mean_excess_avg_of_years   |      t | median_excess_pooled   | beat_spy_share   | delisted_share   |
|:----------|:---------|-----:|--------:|:---------------------------|-------:|:-----------------------|:-----------------|:-----------------|
| 1999-2006 | 0-3      |  768 |       8 | 3.9%                       |  1.597 | 1.6%                   | 53.4%            | 0.0%             |
| 1999-2006 | 3-5      | 1277 |       8 | 6.8%                       |  3.689 | 5.1%                   | 66.6%            | 0.0%             |
| 1999-2006 | 5-6      |  866 |       8 | 6.3%                       |  3.695 | 5.2%                   | 64.8%            | 0.0%             |
| 1999-2006 | 6-7      |  980 |       8 | 6.0%                       |  3.711 | 4.6%                   | 64.6%            | 0.0%             |
| 1999-2006 | 7-8      |  910 |       8 | 5.3%                       |  3.523 | 4.0%                   | 65.2%            | 0.0%             |
| 1999-2006 | 8-9      |  655 |       8 | 5.2%                       |  3.504 | 3.7%                   | 65.2%            | 0.0%             |
| 2012+     | 0-3      | 4245 |      10 | -11.7%                     | -9.887 | -8.5%                  | 31.1%            | 15.4%            |
| 2012+     | 3-5      | 3928 |      10 | -7.7%                      | -8.587 | -5.2%                  | 34.7%            | 21.6%            |
| 2012+     | 5-6      | 2095 |      10 | -6.3%                      | -6.495 | -4.5%                  | 36.4%            | 19.7%            |
| 2012+     | 6-7      | 2398 |      10 | -5.6%                      | -6.11  | -4.3%                  | 36.9%            | 15.5%            |
| 2012+     | 7-8      | 2475 |      10 | -4.4%                      | -6.361 | -3.6%                  | 37.7%            | 8.6%             |
| 2012+     | 8-9      | 2446 |      10 | -3.9%                      | -4.303 | -2.9%                  | 39.3%            | 4.5%             |

### Banks and insurers separately (floor universe, 1-year)

| score         | period    |   years | Q1    | Q2    | Q3    | Q4    | Q5    | Q5_minus_Q1   |   t_Q5_Q1 | Q1_median   | Q5_median   | Q5_minus_Q1_median   |   t_Q5_Q1_median |   n_per_year |
|:--------------|:----------|--------:|:------|:------|:------|:------|:------|:--------------|----------:|:------------|:------------|:---------------------|-----------------:|-------------:|
| total_score   | 1999-2006 |       8 | 8.2%  | 3.6%  | 9.6%  | 6.6%  | 7.8%  | -0.4%         |     -0.16 | 4.3%        | 5.5%        | 1.2%                 |             0.41 |       122.25 |
| total_score   | 2007+     |      19 | -1.7% | 0.1%  | -2.5% | -1.6% | -1.1% | 0.6%          |      0.26 | -4.2%       | -2.1%       | 2.1%                 |             1.14 |       290.79 |
| total_score   | 2012+     |      14 | -0.7% | -0.2% | -1.4% | -0.8% | -0.6% | 0.1%          |      0.04 | -2.9%       | -2.3%       | 0.6%                 |             0.39 |       323.21 |
| total_score   | all       |      27 | 1.2%  | 1.1%  | 1.1%  | 0.8%  | 1.5%  | 0.3%          |      0.17 | -1.7%       | 0.1%        | 1.8%                 |             1.19 |       240.85 |
| quality_score | 1999-2006 |       8 | 9.1%  | 6.0%  | 7.8%  | 5.7%  | 7.3%  | -1.8%         |     -0.55 | 5.5%        | 6.6%        | 1.1%                 |             0.28 |       122.25 |
| quality_score | 2007+     |      19 | -0.8% | -1.6% | -1.2% | -1.9% | -1.5% | -0.7%         |     -0.28 | -3.1%       | -2.9%       | 0.2%                 |             0.1  |       290.79 |
| quality_score | 2012+     |      14 | 0.1%  | -1.3% | -0.8% | -0.3% | -1.4% | -1.5%         |     -0.57 | -1.9%       | -3.1%       | -1.2%                |            -0.59 |       323.21 |
| quality_score | all       |      27 | 2.1%  | 0.7%  | 1.5%  | 0.4%  | 1.1%  | -1.0%         |     -0.5  | -0.5%       | -0.1%       | 0.5%                 |             0.25 |       240.85 |
| value_score   | 1999-2006 |       8 | -0.3% | 8.7%  | 3.9%  | 10.7% | 13.3% | 13.6%         |      2.72 | 1.4%        | 11.4%       | 10.0%                |             2.15 |       122.25 |
| value_score   | 2007+     |      19 | -2.1% | -3.6% | -0.9% | 0.8%  | -1.2% | 0.9%          |      0.32 | -6.2%       | -3.0%       | 3.3%                 |             1.48 |       290.79 |
| value_score   | 2012+     |      14 | -2.3% | -1.7% | 0.0%  | 0.1%  | 0.1%  | 2.4%          |      0.75 | -6.0%       | -1.3%       | 4.8%                 |             1.77 |       323.21 |
| value_score   | all       |      27 | -1.5% | 0.1%  | 0.5%  | 3.7%  | 3.1%  | 4.6%          |      1.76 | -4.0%       | 1.3%        | 5.3%                 |             2.49 |       240.85 |

| bucket   |    n |   years | mean_excess_avg_of_years   |     t | median_excess_pooled   | beat_spy_share   | delisted_share   |
|:---------|-----:|--------:|:---------------------------|------:|:-----------------------|:-----------------|:-----------------|
| 0-3      |  742 |      27 | 0.2%                       | 0.065 | -3.5%                  | 43.9%            | 0.3%             |
| 3-5      | 1335 |      27 | 2.5%                       | 0.805 | -5.3%                  | 42.0%            | 0.6%             |
| 5-6      |  929 |      27 | 2.7%                       | 0.792 | -3.5%                  | 42.4%            | 0.8%             |
| 6-7      | 1172 |      27 | 0.9%                       | 0.295 | -2.3%                  | 44.3%            | 1.3%             |
| 7-8      | 1219 |      27 | 0.4%                       | 0.143 | -3.3%                  | 43.1%            | 0.5%             |
| 8-9      | 1106 |      27 | 1.3%                       | 0.443 | -2.1%                  | 46.2%            | 0.4%             |

### General + cyclical only (floor universe, 1-year)

| score         | period    |   years | Q1    | Q2    | Q3    | Q4    | Q5    | Q5_minus_Q1   |   t_Q5_Q1 | Q1_median   | Q5_median   | Q5_minus_Q1_median   |   t_Q5_Q1_median |   n_per_year |
|:--------------|:----------|--------:|:------|:------|:------|:------|:------|:--------------|----------:|:------------|:------------|:---------------------|-----------------:|-------------:|
| total_score   | 1999-2006 |       8 | 18.6% | 14.4% | 15.7% | 14.5% | 10.5% | -8.1%         |     -1.54 | 7.8%        | 6.1%        | -1.8%                |            -0.56 |       682    |
| total_score   | 2007+     |      19 | 1.5%  | 1.0%  | 1.4%  | 0.9%  | 1.0%  | -0.4%         |     -0.14 | -9.4%       | -1.6%       | 7.8%                 |             3.04 |      1644.05 |
| total_score   | 2012+     |      14 | 0.4%  | -0.2% | 0.2%  | -0.3% | -0.8% | -1.2%         |     -0.32 | -10.9%      | -3.5%       | 7.4%                 |             2.34 |      1799.29 |
| total_score   | all       |      27 | 6.5%  | 5.0%  | 5.7%  | 5.0%  | 3.8%  | -2.7%         |     -0.96 | -4.3%       | 0.7%        | 4.9%                 |             2.29 |      1359    |
| quality_score | 1999-2006 |       8 | 19.1% | 15.1% | 14.4% | 15.2% | 9.9%  | -9.2%         |     -1.75 | 8.2%        | 5.6%        | -2.6%                |            -0.88 |       682    |
| quality_score | 2007+     |      19 | 2.3%  | 0.5%  | 1.4%  | 0.4%  | 1.3%  | -1.0%         |     -0.29 | -8.7%       | -1.5%       | 7.3%                 |             2.73 |      1644.05 |
| quality_score | 2012+     |      14 | 1.3%  | -0.4% | -0.0% | -1.1% | -0.5% | -1.7%         |     -0.42 | -10.2%      | -3.2%       | 7.0%                 |             2.1  |      1799.29 |
| quality_score | all       |      27 | 7.3%  | 4.8%  | 5.2%  | 4.8%  | 3.8%  | -3.4%         |     -1.17 | -3.7%       | 0.6%        | 4.3%                 |             1.94 |      1359    |
| value_score   | 1999-2006 |       8 | 7.9%  | 16.5% | 16.4% | 17.9% | 15.1% | 7.2%          |      1.89 | 3.6%        | 9.3%        | 5.7%                 |             2.08 |       682    |
| value_score   | 2007+     |      19 | 0.7%  | 0.5%  | 0.2%  | 2.2%  | 2.1%  | 1.4%          |      0.95 | -4.5%       | -1.7%       | 2.7%                 |             1.95 |      1644.05 |
| value_score   | 2012+     |      14 | -0.6% | -0.3% | -1.6% | 1.3%  | 0.4%  | 1.1%          |      0.64 | -6.1%       | -3.2%       | 2.9%                 |             1.6  |      1799.29 |
| value_score   | all       |      27 | 2.9%  | 5.2%  | 5.0%  | 6.9%  | 6.0%  | 3.1%          |      1.98 | -2.1%       | 1.5%        | 3.6%                 |             2.83 |      1359    |

## 2. The shortlist rule

Quality >= 7, 1y volatility <= 40%, one share class, no banks; attention variant also needs median dollar volume $0.1-10m (2025 dollars), no-attention only >= $0.1m. The analyst filter is not applied (no history). `rest` = scored universe minus the shortlist; `hit` = share of years the shortlist's equal-weighted excess beat the benchmark.

| universe         | variant                     | period    |   years |   avg_n | ew_excess   |   t_ew | vw_excess   | median_excess   | universe_ew_excess   | universe_median_excess   | ew_minus_rest   |   t_minus_rest | hit_vs_spy   | hit_vs_universe_median   | hit_median_vs_universe_median   | hit_vs_rest   |   delisted_per_year |
|:-----------------|:----------------------------|:----------|--------:|--------:|:------------|-------:|:------------|:----------------|:---------------------|:-------------------------|:----------------|---------------:|:-------------|:-------------------------|:--------------------------------|:--------------|--------------------:|
| no floor         | attention (adv $0.1-10m)    | 1999-2006 |       8 |   51.88 | 14.0%       |   1.72 | 11.9%       | 9.9%            | 15.6%                | 7.3%                     | -1.8%           |          -0.4  | 75.0%        | 87.5%                    | 50.0%                           | 37.5%         |                0    |
| no floor         | attention (adv $0.1-10m)    | 2007+     |      19 |   68.11 | -2.5%       |  -1.01 | -2.5%       | -4.7%           | 1.3%                 | -4.2%                    | -3.7%           |          -0.87 | 52.6%        | 78.9%                    | 63.2%                           | 57.9%         |                0.26 |
| no floor         | attention (adv $0.1-10m)    | 2012+     |      14 |   74.36 | -3.7%       |  -1.36 | -4.0%       | -6.2%           | 0.0%                 | -5.4%                    | -3.7%           |          -0.75 | 42.9%        | 78.6%                    | 57.1%                           | 50.0%         |                0.36 |
| no floor         | attention (adv $0.1-10m)    | all       |      27 |   63.3  | 2.4%        |   0.73 | 1.8%        | -0.4%           | 5.5%                 | -0.8%                    | -3.2%           |          -0.97 | 59.3%        | 81.5%                    | 59.3%                           | 51.9%         |                0.19 |
| no floor         | no-attention (adv >= $0.1m) | 1999-2006 |       8 |  141.38 | 9.3%        |   1.41 | 2.7%        | 6.4%            | 15.6%                | 7.3%                     | -7.5%           |          -1.91 | 75.0%        | 75.0%                    | 50.0%                           | 25.0%         |                0    |
| no floor         | no-attention (adv >= $0.1m) | 2007+     |      19 |  347.58 | -1.8%       |  -1.06 | -1.3%       | -3.2%           | 1.3%                 | -4.2%                    | -2.9%           |          -0.76 | 52.6%        | 84.2%                    | 73.7%                           | 63.2%         |                2.26 |
| no floor         | no-attention (adv >= $0.1m) | 2012+     |      14 |  390    | -3.1%       |  -1.67 | -2.4%       | -4.5%           | 0.0%                 | -5.4%                    | -3.1%           |          -0.67 | 50.0%        | 85.7%                    | 71.4%                           | 57.1%         |                3    |
| no floor         | no-attention (adv >= $0.1m) | all       |      27 |  286.48 | 1.5%        |   0.63 | -0.1%       | -0.3%           | 5.5%                 | -0.8%                    | -4.3%           |          -1.47 | 59.3%        | 81.5%                    | 66.7%                           | 51.9%         |                1.59 |
| no floor         | quality >= 7 only           | 1999-2006 |       8 |  278.5  | 10.8%       |   2.07 | 0.8%        | 5.9%            | 15.6%                | 7.3%                     | -7.1%           |          -2.33 | 75.0%        | 62.5%                    | 25.0%                           | 25.0%         |                0    |
| no floor         | quality >= 7 only           | 2007+     |      19 |  578.47 | 0.5%        |   0.31 | 1.2%        | -2.0%           | 1.3%                 | -4.2%                    | -1.1%           |          -0.48 | 57.9%        | 94.7%                    | 73.7%                           | 63.2%         |                5.63 |
| no floor         | quality >= 7 only           | 2012+     |      14 |  614.64 | -0.5%       |  -0.27 | 0.9%        | -3.1%           | 0.0%                 | -5.4%                    | -0.8%           |          -0.31 | 50.0%        | 100.0%                   | 71.4%                           | 64.3%         |                7.57 |
| no floor         | quality >= 7 only           | all       |      27 |  489.59 | 3.5%        |   1.72 | 1.1%        | 0.3%            | 5.5%                 | -0.8%                    | -2.9%           |          -1.5  | 63.0%        | 85.2%                    | 59.3%                           | 51.9%         |                3.96 |
| floor $100m real | attention (adv $0.1-10m)    | 1999-2006 |       8 |   51.88 | 14.0%       |   1.72 | 11.9%       | 9.9%            | 13.6%                | 7.0%                     | 0.4%            |           0.09 | 75.0%        | 87.5%                    | 50.0%                           | 50.0%         |                0    |
| floor $100m real | attention (adv $0.1-10m)    | 2007+     |      19 |   66.89 | -2.5%       |  -0.99 | -2.5%       | -4.6%           | 0.8%                 | -3.7%                    | -3.2%           |          -0.81 | 52.6%        | 78.9%                    | 57.9%                           | 52.6%         |                0.26 |
| floor $100m real | attention (adv $0.1-10m)    | 2012+     |      14 |   72.71 | -3.7%       |  -1.33 | -4.0%       | -6.0%           | -0.3%                | -4.8%                    | -3.3%           |          -0.73 | 42.9%        | 78.6%                    | 50.0%                           | 42.9%         |                0.36 |
| floor $100m real | attention (adv $0.1-10m)    | all       |      27 |   62.44 | 2.4%        |   0.74 | 1.8%        | -0.3%           | 4.6%                 | -0.6%                    | -2.1%           |          -0.71 | 59.3%        | 81.5%                    | 55.6%                           | 51.9%         |                0.19 |
| floor $100m real | no-attention (adv >= $0.1m) | 1999-2006 |       8 |  141.38 | 9.3%        |   1.41 | 2.7%        | 6.4%            | 13.6%                | 7.0%                     | -5.2%           |          -1.61 | 75.0%        | 75.0%                    | 50.0%                           | 37.5%         |                0    |
| floor $100m real | no-attention (adv >= $0.1m) | 2007+     |      19 |  346.37 | -1.7%       |  -1.04 | -1.3%       | -3.1%           | 0.8%                 | -3.7%                    | -2.4%           |          -0.67 | 52.6%        | 78.9%                    | 73.7%                           | 57.9%         |                2.26 |
| floor $100m real | no-attention (adv >= $0.1m) | 2012+     |      14 |  388.36 | -3.0%       |  -1.64 | -2.4%       | -4.4%           | -0.3%                | -4.8%                    | -2.8%           |          -0.64 | 50.0%        | 78.6%                    | 71.4%                           | 50.0%         |                3    |
| floor $100m real | no-attention (adv >= $0.1m) | all       |      27 |  285.63 | 1.5%        |   0.63 | -0.1%       | -0.3%           | 4.6%                 | -0.6%                    | -3.2%           |          -1.22 | 59.3%        | 77.8%                    | 66.7%                           | 51.9%         |                1.59 |
| floor $100m real | quality >= 7 only           | 1999-2006 |       8 |  267.88 | 10.3%       |   2.03 | 0.8%        | 5.5%            | 13.6%                | 7.0%                     | -5.1%           |          -2.34 | 75.0%        | 75.0%                    | 25.0%                           | 12.5%         |                0    |
| floor $100m real | quality >= 7 only           | 2007+     |      19 |  560.74 | 0.5%        |   0.34 | 1.2%        | -1.9%           | 0.8%                 | -3.7%                    | -0.4%           |          -0.22 | 63.2%        | 100.0%                   | 73.7%                           | 63.2%         |                5.37 |
| floor $100m real | quality >= 7 only           | 2012+     |      14 |  597.57 | -0.6%       |  -0.29 | 0.9%        | -2.9%           | -0.3%                | -4.8%                    | -0.5%           |          -0.21 | 57.1%        | 100.0%                   | 71.4%                           | 64.3%         |                7.21 |
| floor $100m real | quality >= 7 only           | all       |      27 |  473.96 | 3.4%        |   1.71 | 1.1%        | 0.3%            | 4.6%                 | -0.6%                    | -1.8%           |          -1.15 | 66.7%        | 92.6%                    | 59.3%                           | 48.1%         |                3.78 |

**3- and 5-year (annualised, overlapping windows)**

| universe         | variant                     |   horizon |   years |   avg_n | ew_excess   | vw_excess   | universe_median_excess   | ew_minus_rest   | hit_vs_spy   | hit_vs_rest   |
|:-----------------|:----------------------------|----------:|--------:|--------:|:------------|:------------|:-------------------------|:----------------|:-------------|:--------------|
| no floor         | attention (adv $0.1-10m)    |         3 |      25 |   64.28 | 1.7%        | 1.6%        | -0.4%                    | 2.5%            | 64.0%        | 84.0%         |
| no floor         | attention (adv $0.1-10m)    |         5 |      23 |   64.17 | 0.9%        | 0.5%        | -0.5%                    | 2.6%            | 60.9%        | 78.3%         |
| no floor         | no-attention (adv >= $0.1m) |         3 |      25 |  276.36 | 1.2%        | 0.1%        | -0.4%                    | 2.3%            | 52.0%        | 68.0%         |
| no floor         | no-attention (adv >= $0.1m) |         5 |      23 |  266.09 | 0.5%        | -0.2%       | -0.5%                    | 2.5%            | 56.5%        | 78.3%         |
| no floor         | quality >= 7 only           |         3 |      25 |  475.52 | 0.7%        | -0.6%       | -0.4%                    | 1.8%            | 32.0%        | 72.0%         |
| no floor         | quality >= 7 only           |         5 |      23 |  459.87 | -0.2%       | -1.1%       | -0.5%                    | 1.8%            | 34.8%        | 65.2%         |
| floor $100m real | attention (adv $0.1-10m)    |         3 |      25 |   63.48 | 1.8%        | 1.6%        | -0.3%                    | 2.7%            | 64.0%        | 84.0%         |
| floor $100m real | attention (adv $0.1-10m)    |         5 |      23 |   63.39 | 1.0%        | 0.5%        | -0.5%                    | 2.8%            | 60.9%        | 87.0%         |
| floor $100m real | no-attention (adv >= $0.1m) |         3 |      25 |  275.56 | 1.2%        | 0.1%        | -0.3%                    | 2.5%            | 52.0%        | 68.0%         |
| floor $100m real | no-attention (adv >= $0.1m) |         5 |      23 |  265.3  | 0.5%        | -0.2%       | -0.5%                    | 2.7%            | 56.5%        | 78.3%         |
| floor $100m real | quality >= 7 only           |         3 |      25 |  459.68 | 0.6%        | -0.6%       | -0.3%                    | 1.9%            | 36.0%        | 72.0%         |
| floor $100m real | quality >= 7 only           |         5 |      23 |  444.17 | -0.3%       | -1.1%       | -0.5%                    | 1.8%            | 34.8%        | 65.2%         |

**By year, 1-year excess, floor universe**

|   year | ew_excess attention   | ew_excess no-attention   |   n attention |   n no-attention | universe_median   | quality>=7 all   |
|-------:|:----------------------|:-------------------------|--------------:|-----------------:|:------------------|:-----------------|
|   1999 | -18.6%                | -19.9%                   |            25 |               67 | -17.1%            | -3.4%            |
|   2000 | 42.8%                 | 34.5%                    |            34 |               62 | 25.7%             | 27.7%            |
|   2001 | 50.1%                 | 35.7%                    |            30 |               70 | 30.6%             | 34.3%            |
|   2002 | 6.3%                  | 4.2%                     |            44 |              116 | 3.7%              | 7.3%             |
|   2003 | 13.2%                 | 8.9%                     |            49 |              110 | 10.3%             | 11.3%            |
|   2004 | 7.6%                  | 4.1%                     |            83 |              210 | 3.1%              | 2.7%             |
|   2005 | 16.2%                 | 10.7%                    |            75 |              232 | 5.6%              | 9.2%             |
|   2006 | -5.9%                 | -4.0%                    |            75 |              264 | -5.9%             | -7.0%            |
|   2007 | 0.8%                  | -1.1%                    |            59 |              265 | -5.0%             | -1.2%            |
|   2008 | 14.0%                 | 10.7%                    |            25 |              214 | 2.6%              | 10.5%            |
|   2009 | -20.4%                | -9.3%                    |             1 |               23 | 3.4%              | 4.3%             |
|   2010 | 8.5%                  | 6.7%                     |            76 |              294 | -0.4%             | 3.2%             |
|   2011 | 1.2%                  | 2.5%                     |            92 |              348 | -4.5%             | 1.0%             |
|   2012 | 3.0%                  | 3.4%                     |            62 |              284 | 0.3%              | 1.0%             |
|   2013 | 4.0%                  | 3.0%                     |           124 |              423 | 0.3%              | 3.3%             |
|   2014 | 2.8%                  | 1.5%                     |           113 |              453 | -3.0%             | 0.2%             |
|   2015 | 5.3%                  | 0.9%                     |            88 |              443 | -1.4%             | 0.9%             |
|   2016 | 10.4%                 | 3.6%                     |            83 |              419 | 3.4%              | 4.8%             |
|   2017 | -0.7%                 | 0.7%                     |            93 |              451 | -4.7%             | 1.5%             |
|   2018 | -1.4%                 | -0.5%                    |            83 |              443 | -8.6%             | -1.9%            |
|   2019 | -12.3%                | -8.3%                    |            92 |              460 | -20.2%            | -11.7%           |
|   2020 | -26.0%                | -14.4%                   |            11 |              125 | 13.2%             | 18.6%            |
|   2021 | -6.9%                 | -3.1%                    |            41 |              326 | -7.8%             | -4.0%            |
|   2022 | 6.3%                  | 5.1%                     |            72 |              417 | -6.8%             | 0.0%             |
|   2023 | -16.8%                | -10.4%                   |            57 |              370 | -13.6%            | -8.4%            |
|   2024 | -13.3%                | -10.5%                   |            58 |              436 | -9.6%             | -7.6%            |
|   2025 | -5.7%                 | -13.9%                   |            41 |              387 | -8.6%             | -4.4%            |

## 3. Management criteria on top

Point-in-time management scorecard from statements only (incremental ROIC, value per retained dollar, buyback timing, minus 0.1 per red flag). General + cyclical. `fm_b_*`: Fama-MacBeth slope of the yearly excess-return rank on the total-score rank and the management-score rank together (rank units, centred); `q7_*`: inside quality >= 7, the top vs bottom half by management score, and firms without vs with red flags (equal-weighted excess).

| universe         |   horizon | period    |   years |   fm_b_total |   fm_t_total |   fm_b_mgmt |   fm_t_mgmt | q7_top_minus_bottom_mgmt   |   t_top_bottom | q7_no_flags_minus_flags   |   t_flags |   n_with_mgmt_per_year |
|:-----------------|----------:|:----------|--------:|-------------:|-------------:|------------:|------------:|:---------------------------|---------------:|:--------------------------|----------:|-----------------------:|
| no floor         |         1 | 1999-2006 |       8 |        0.002 |        0.048 |      -0.043 |      -1.477 | -2.8%                      |         -1.412 | -3.4%                     |    -0.955 |                758.25  |
| no floor         |         1 | 2007+     |      19 |        0.084 |        3.909 |       0.023 |       1.662 | 0.6%                       |          0.565 | 1.8%                      |     2.049 |               1785.79  |
| no floor         |         1 | 2012+     |      14 |        0.088 |        3.606 |       0.021 |       1.244 | 0.7%                       |          0.607 | 1.4%                      |     1.563 |               1955.21  |
| no floor         |         1 | all       |      27 |        0.06  |        3.01  |       0.004 |       0.274 | -0.4%                      |         -0.377 | 0.2%                      |     0.181 |               1481.33  |
| no floor         |         3 | 1999-2006 |       8 |        0.009 |        0.238 |      -0.042 |      -1.319 | -1.6%                      |         -1.229 | -1.0%                     |    -0.673 |                758.25  |
| no floor         |         3 | 2007+     |      17 |        0.116 |        8.298 |       0.024 |       2.366 | 1.0%                       |          1.986 | 1.7%                      |     4.548 |               1743.77  |
| no floor         |         3 | 2012+     |      12 |        0.124 |        8.387 |       0.026 |       2.137 | 1.3%                       |          2.188 | 1.4%                      |     2.786 |               1923.92  |
| no floor         |         3 | all       |      25 |        0.082 |        4.607 |       0.003 |       0.228 | 0.2%                       |          0.311 | 0.8%                      |     1.417 |               1428.4   |
| no floor         |         5 | 1999-2006 |       8 |        0.012 |        0.459 |      -0.062 |      -1.78  | -1.5%                      |         -1.743 | -0.9%                     |    -1.082 |                758.25  |
| no floor         |         5 | 2007+     |      15 |        0.132 |        9.348 |       0.002 |       0.138 | 0.6%                       |          1.122 | 1.9%                      |     6.085 |               1699.07  |
| no floor         |         5 | 2012+     |      10 |        0.129 |        7.918 |       0.011 |       0.706 | 0.9%                       |          1.553 | 1.5%                      |     3.894 |               1892.9   |
| no floor         |         5 | all       |      23 |        0.09  |        5.143 |      -0.02  |      -1.311 | -0.2%                      |         -0.313 | 0.9%                      |     2.077 |               1371.83  |
| floor $100m real |         1 | 1999-2006 |       8 |       -0.001 |       -0.032 |      -0.04  |      -1.319 | -1.9%                      |         -1.096 | -3.6%                     |    -0.946 |                670.375 |
| floor $100m real |         1 | 2007+     |      19 |        0.073 |        3.534 |       0.021 |       1.391 | 0.7%                       |          0.594 | 2.0%                      |     2.603 |               1577.21  |
| floor $100m real |         1 | 2012+     |      14 |        0.068 |        2.825 |       0.019 |       1.154 | 0.9%                       |          0.759 | 2.0%                      |     2.453 |               1723.93  |
| floor $100m real |         1 | all       |      27 |        0.051 |        2.822 |       0.003 |       0.177 | -0.1%                      |         -0.063 | 0.3%                      |     0.271 |               1308.52  |
| floor $100m real |         3 | 1999-2006 |       8 |        0.001 |        0.024 |      -0.027 |      -0.925 | -0.9%                      |         -0.813 | -0.8%                     |    -0.535 |                670.375 |
| floor $100m real |         3 | 2007+     |      17 |        0.106 |        7.612 |       0.023 |       1.95  | 0.9%                       |          1.761 | 1.9%                      |     5.224 |               1547.18  |
| floor $100m real |         3 | 2012+     |      12 |        0.109 |        6.869 |       0.027 |       1.842 | 1.3%                       |          2.003 | 1.6%                      |     3.395 |               1705.83  |
| floor $100m real |         3 | all       |      25 |        0.072 |        4.15  |       0.007 |       0.545 | 0.3%                       |          0.654 | 1.0%                      |     1.827 |               1266.6   |
| floor $100m real |         5 | 1999-2006 |       8 |        0.004 |        0.174 |      -0.044 |      -1.332 | -0.9%                      |         -1.334 | -0.7%                     |    -0.752 |                670.375 |
| floor $100m real |         5 | 2007+     |      15 |        0.122 |        8.156 |       0.001 |       0.072 | 0.5%                       |          0.953 | 2.0%                      |     6.69  |               1510.07  |
| floor $100m real |         5 | 2012+     |      10 |        0.117 |        6.546 |       0.013 |       0.738 | 0.9%                       |          1.487 | 1.7%                      |     4.506 |               1681.9   |
| floor $100m real |         5 | all       |      23 |        0.081 |        4.625 |      -0.015 |      -0.972 | 0.0%                       |          0.016 | 1.1%                      |     2.411 |               1218     |

Management score quintiles alone (general + cyclical, 1-year):

| universe         | period    |   years | Q1    | Q2    | Q3    | Q4    | Q5    | Q5_minus_Q1   |   t_Q5_Q1 |
|:-----------------|:----------|--------:|:------|:------|:------|:------|:------|:--------------|----------:|
| no floor         | 1999-2006 |       8 | 20.6% | 16.7% | 16.9% | 13.6% | 17.5% | -3.1%         |    -0.91  |
| no floor         | 2007+     |      19 | 1.1%  | 1.2%  | 2.3%  | 1.9%  | 2.8%  | 1.7%          |     1.003 |
| no floor         | 2012+     |      14 | -0.4% | -1.1% | 1.1%  | 0.5%  | 1.1%  | 1.4%          |     0.83  |
| no floor         | all       |      27 | 6.9%  | 5.8%  | 6.6%  | 5.4%  | 7.2%  | 0.3%          |     0.16  |
| floor $100m real | 1999-2006 |       8 | 17.8% | 14.8% | 13.9% | 13.0% | 14.7% | -3.1%         |    -0.978 |
| floor $100m real | 2007+     |      19 | 0.5%  | 0.6%  | 2.1%  | 1.3%  | 1.8%  | 1.3%          |     0.741 |
| floor $100m real | 2012+     |      14 | -0.9% | -1.0% | 1.1%  | -0.1% | 0.3%  | 1.2%          |     0.775 |
| floor $100m real | all       |      27 | 5.6%  | 4.8%  | 5.6%  | 4.7%  | 5.6%  | -0.0%         |    -0.013 |

## Delistings inside the window (no-floor universe, all firms)

A delisted stock is valued at its last close, proceeds into SPY. `below_1usd` and `fall_over_50pct` are likely distress exits whose true return is worse; `with_gain` are mostly takeovers.

|   horizon | bucket   |   n_scored |   n_delisted | delisted_share   |   delisted_below_1usd |   delisted_after_fall_over_50pct |   delisted_with_gain | median_ret_to_delist   |
|----------:|:---------|-----------:|-------------:|:-----------------|----------------------:|---------------------------------:|---------------------:|:-----------------------|
|         1 | 0-3      |      12298 |          310 | 2.5%             |                    38 |                               42 |                  213 | 10.5%                  |
|         1 | 3-5      |      10985 |          243 | 2.2%             |                     8 |                               14 |                  182 | 6.6%                   |
|         1 | 5-6      |       5961 |          141 | 2.4%             |                     1 |                                1 |                  114 | 11.7%                  |
|         1 | 6-7      |       6953 |          117 | 1.7%             |                     1 |                                3 |                  101 | 15.5%                  |
|         1 | 7-8      |       6741 |           70 | 1.0%             |                     1 |                                3 |                   55 | 8.2%                   |
|         1 | 8-9      |       6270 |           31 | 0.5%             |                     1 |                                0 |                   26 | 7.2%                   |
|         3 | 0-3      |      10519 |          750 | 7.1%             |                   141 |                              202 |                  412 | 4.2%                   |
|         3 | 3-5      |       9952 |          702 | 7.1%             |                    50 |                               88 |                  506 | 18.5%                  |
|         3 | 5-6      |       5417 |          374 | 6.9%             |                    11 |                               18 |                  290 | 25.7%                  |
|         3 | 6-7      |       6310 |          316 | 5.0%             |                     6 |                               15 |                  251 | 28.9%                  |
|         3 | 7-8      |       6106 |          161 | 2.6%             |                     4 |                                8 |                  114 | 13.9%                  |
|         3 | 8-9      |       5594 |           85 | 1.5%             |                     4 |                                3 |                   69 | 26.4%                  |
|         5 | 0-3      |       8881 |          901 | 10.1%            |                   174 |                              277 |                  471 | 2.8%                   |
|         5 | 3-5      |       8889 |         1028 | 11.6%            |                    90 |                              169 |                  711 | 22.1%                  |
|         5 | 5-6      |       4869 |          521 | 10.7%            |                    21 |                               38 |                  382 | 28.1%                  |
|         5 | 6-7      |       5649 |          446 | 7.9%             |                     9 |                               32 |                  338 | 35.5%                  |
|         5 | 7-8      |       5457 |          241 | 4.4%             |                     7 |                               20 |                  178 | 29.4%                  |
|         5 | 8-9      |       4940 |          121 | 2.4%             |                     9 |                               11 |                   91 | 28.7%                  |

## Spot checks

| symbol      |   year | status               | branch    | latest_fy   | latest_fy_avail_date   |   quality_score |   value_score |   market_cap |   exc_1 | delist_1   |
|:------------|-------:|:---------------------|:----------|:------------|:-----------------------|----------------:|--------------:|-------------:|--------:|:-----------|
| WMT.US      |   2000 | ok                   | general   | 2000-01-31  | 2000-04-17             |            6.74 |          0    |  2.47747e+11 |    0.03 | False      |
| WMT.US      |   2008 | ok                   | general   | 2008-01-31  | 2008-03-31             |            7.09 |          0.41 |  2.30006e+11 |    0.25 | False      |
| WMT.US      |   2015 | ok                   | general   | 2015-01-31  | 2015-04-01             |            7.53 |          0.88 |  2.53038e+11 |   -0.12 | False      |
| WMT.US      |   2017 | ok                   | general   | 2017-01-31  | 2017-03-31             |            7.84 |          1    |  2.31328e+11 |    0.08 | False      |
| WMT.US      |   2019 | ok                   | general   | 2019-01-31  | 2019-03-28             |            7.92 |          0.96 |  2.99675e+11 |    0.21 | False      |
| WMT.US      |   2020 | ok                   | general   | 2020-01-31  | 2020-03-20             |            7.5  |          0.78 |  3.47025e+11 |   -0.34 | False      |
| WMT.US      |   2022 | ok                   | general   | 2022-01-31  | 2022-02-17             |            8    |          0.49 |  4.25617e+11 |   -0.01 | False      |
| AAPL.US     |   2000 | ok                   | cyclical  | 1999-09-30  | 1999-12-22             |            5.4  |          0    |  2.21339e+10 |   -0.46 | False      |
| AAPL.US     |   2008 | ok                   | cyclical  | 2007-09-30  | 2007-11-15             |            4.79 |          0    |  1.56564e+11 |    0.06 | False      |
| AAPL.US     |   2015 | ok                   | general   | 2014-09-30  | 2014-10-27             |            7.88 |          0.98 |  7.30232e+11 |   -0.26 | False      |
| AAPL.US     |   2017 | ok                   | general   | 2016-09-30  | 2016-10-26             |            8.18 |          1    |  7.65366e+11 |    0.02 | False      |
| AAPL.US     |   2019 | ok                   | general   | 2018-09-30  | 2018-11-05             |            8.4  |          1    |  9.57848e+11 |    0.4  | False      |
| AAPL.US     |   2020 | ok                   | general   | 2019-09-30  | 2019-10-31             |            8.6  |          0.91 |  1.30876e+12 |    0.33 | False      |
| AAPL.US     |   2022 | ok                   | general   | 2021-09-30  | 2021-10-29             |            8.95 |          0.62 |  2.60427e+12 |    0.06 | False      |
| AIG.US      |   2000 | ok                   | insurance | 1999-12-31  | 2000-03-30             |            6.75 |          0    |  1.51518e+11 |    0.25 | False      |
| AIG.US      |   2008 | ok                   | insurance | 2007-12-31  | 2008-02-28             |            9    |          1    |  9.82191e+10 |   -0.61 | False      |
| AIG.US      |   2015 | ok                   | insurance | 2014-12-31  | 2015-02-20             |            0.83 |          1    |  7.80328e+10 |   -0.02 | False      |
| AIG.US      |   2017 | ok                   | insurance | 2016-12-31  | 2017-02-23             |            2.25 |          1    |  6.12337e+10 |   -0.2  | False      |
| AIG.US      |   2019 | ok                   | insurance | 2018-12-31  | 2019-02-15             |            2.25 |          0.5  |  4.17433e+10 |   -0.46 | False      |
| AIG.US      |   2020 | ok                   | insurance | 2019-12-31  | 2020-02-21             |            2.25 |          0.5  |  2.23496e+10 |    0.6  | False      |
| AIG.US      |   2022 | ok                   | insurance | 2021-12-31  | 2022-02-17             |            4.5  |          1    |  5.05538e+10 |   -0.1  | False      |
| FNMA.US     |   2008 | insufficient_history | bank      | nan         | 2008-03-30             |                 |               |              |         |            |
| FNMA.US     |   2015 | ok                   | bank      | 2014-12-31  | 2015-02-20             |            1.5  |          1    |  3.1384e+09  |   -0.4  | False      |
| FNMA.US     |   2017 | ok                   | bank      | 2016-12-31  | 2017-02-17             |            1.5  |          1    |  3.4453e+09  |   -0.62 | False      |
| FNMA.US     |   2019 | ok                   | bank      | 2018-12-31  | 2019-02-14             |            3    |          1    |  2.87206e+09 |   -0.32 | False      |
| FNMA.US     |   2020 | ok                   | bank      | 2019-12-31  | 2020-02-13             |            4.5  |          1    |  1.99191e+09 |   -0.09 | False      |
| FNMA.US     |   2022 | ok                   | bank      | 2021-12-31  | 2022-02-15             |            5.02 |          1    |  8.69724e+08 |   -0.45 | False      |
| KO.US       |   2000 | ok                   | general   | 1999-12-31  | 2000-03-09             |            8.88 |          0.24 |  1.16802e+11 |    0.14 | False      |
| KO.US       |   2008 | ok                   | general   | 2007-12-31  | 2008-02-28             |            9    |          0.76 |  1.38403e+11 |    0.12 | False      |
| KO.US       |   2015 | ok                   | general   | 2014-12-31  | 2015-02-25             |            8.97 |          0.63 |  1.79965e+11 |    0.13 | False      |
| KO.US       |   2017 | ok                   | general   | 2016-12-31  | 2017-02-24             |            8.64 |          0.47 |  1.87012e+11 |   -0.1  | False      |
| KO.US       |   2019 | ok                   | general   | 2018-12-31  | 2019-02-21             |            8.4  |          0.01 |  2.11252e+11 |   -0.04 | False      |
| KO.US       |   2020 | ok                   | general   | 2019-12-31  | 2020-02-24             |            8.36 |          0.24 |  1.98474e+11 |   -0.28 | False      |
| KO.US       |   2022 | ok                   | general   | 2021-12-31  | 2022-02-22             |            8.45 |          0.15 |  2.81506e+11 |    0.02 | False      |
| MSFT.US     |   2000 | ok                   | general   | 1999-06-30  | 1999-09-28             |            7.42 |          0.1  |  3.85036e+11 |    0.05 | False      |
| MSFT.US     |   2008 | ok                   | general   | 2007-06-30  | 2007-08-03             |            9    |          0.61 |  2.68887e+11 |    0.07 | False      |
| MSFT.US     |   2015 | ok                   | general   | 2014-06-30  | 2014-07-31             |            9    |          1    |  4.00648e+11 |    0.05 | False      |
| MSFT.US     |   2017 | ok                   | general   | 2016-06-30  | 2016-07-28             |            9    |          0.84 |  5.34878e+11 |    0.25 | False      |
| MSFT.US     |   2019 | ok                   | general   | 2018-06-30  | 2018-08-03             |            9    |          0.44 |  1.01137e+12 |    0.4  | False      |
| MSFT.US     |   2020 | ok                   | general   | 2019-06-30  | 2019-08-01             |            9    |          0.43 |  1.37544e+12 |   -0.04 | False      |
| MSFT.US     |   2022 | ok                   | general   | 2021-06-30  | 2021-07-29             |            9    |          0.48 |  2.09084e+12 |    0.07 | False      |
| BBBY_old.US |   2000 | insufficient_history | general   | nan         | 1999-05-29             |                 |               |  5.31885e+09 |         |            |
| BBBY_old.US |   2008 | ok                   | general   | 2007-02-28  | 2007-05-02             |            8.13 |          0.99 |  8.6127e+09  |    0.27 | False      |
| BBBY_old.US |   2015 | ok                   | general   | 2015-02-28  | 2015-04-28             |            8.78 |          1    |  1.25514e+10 |   -0.34 | False      |
| BBBY_old.US |   2017 | ok                   | general   | 2017-02-28  | 2017-04-25             |            8.79 |          1    |  5.65676e+09 |   -0.65 | False      |
| BBBY_old.US |   2019 | ok                   | general   | 2018-02-28  | 2018-05-02             |            8.83 |          1    |  2.23911e+09 |   -0.61 | False      |
| BBBY_old.US |   2020 | ok                   | cyclical  | 2020-02-29  | 2020-04-29             |            7.34 |          0.3  |  7.63518e+08 |    2.99 | False      |
| BBBY_old.US |   2022 | ok                   | cyclical  | 2022-02-28  | 2022-04-21             |            4.92 |          1    |  1.20698e+09 |   -1.01 | False      |
| FTR.US      |   2000 | insufficient_history | general   | nan         | 2000-03-30             |                 |               |  3.51852e+09 |         |            |
| FTR.US      |   2008 | ok                   | cyclical  | 2007-12-31  | 2008-03-30             |            2.7  |          0.16 |  3.52153e+09 |    0.07 | False      |
| FTR.US      |   2015 | ok                   | general   | 2014-12-31  | 2015-02-25             |            5.47 |          0    |  6.84741e+09 |   -0.12 | False      |
| FTR.US      |   2017 | ok                   | general   | 2016-12-31  | 2017-03-01             |            5.67 |          0    |  2.18832e+09 |   -0.79 | False      |
| FTR.US      |   2019 | ok                   | cyclical  | 2018-12-31  | 2019-03-01             |            2.7  |          0.69 |  2.55597e+08 |   -0.9  | False      |
| FRC.US      |   2015 | ok                   | general   | 2014-12-31  | 2015-03-31             |            3.77 |          0    |  8.32329e+09 |    0.21 | False      |
| FRC.US      |   2017 | ok                   | general   | 2016-12-31  | 2017-03-31             |            5.62 |          0.13 |  1.43324e+10 |   -0.14 | False      |
| FRC.US      |   2019 | ok                   | general   | 2018-12-31  | 2019-03-31             |            6.3  |          0.7  |  1.76504e+10 |   -0    | False      |
| FRC.US      |   2020 | ok                   | general   | 2019-12-31  | 2020-03-30             |            6.26 |          0.71 |  1.78164e+10 |    0.32 | False      |
| FRC.US      |   2022 | ok                   | general   | 2021-12-31  | 2022-03-31             |            6.95 |          0    |  2.7158e+10  |   -1    | False      |
| HTZ_old.US  |   2008 | insufficient_history | general   | nan         | 2008-03-30             |                 |               |  2.07671e+10 |         |            |
| HTZ_old.US  |   2015 | ok                   | general   | 2014-12-31  | 2015-03-31             |            4    |          0    |  1.09316e+10 |   -0.59 | False      |
| HTZ_old.US  |   2017 | ok                   | general   | 2016-12-31  | 2017-03-06             |            3.18 |          0    |  1.36867e+09 |    0.2  | False      |
| HTZ_old.US  |   2019 | ok                   | cyclical  | 2018-12-31  | 2019-03-31             |            3.58 |          0.3  |  1.52712e+09 |   -0.76 | False      |
| HTZ_old.US  |   2020 | ok                   | cyclical  | 2019-12-31  | 2020-03-30             |            3.42 |          1    |  4.7268e+08  |   -0.98 | True       |
| JCP.US      |   2008 | insufficient_history | general   | nan         | 2007-05-29             |                 |               |              |         |            |
| JCP.US      |   2015 | ok                   | general   | 2015-02-28  | 2015-03-23             |            1.75 |          0    |  2.5325e+09  |    0.1  | False      |
| JCP.US      |   2017 | ok                   | general   | 2017-02-28  | 2017-03-24             |            1.82 |          0    |  1.66037e+09 |   -0.59 | False      |
| JCP.US      |   2019 | ok                   | general   | 2019-02-28  | 2019-03-19             |            0.93 |          0    |  4.33402e+08 |   -0.82 | False      |
| JCP.US      |   2020 | ok                   | general   | 2019-02-28  | 2019-03-19             |            0.93 |          0    |  8.15293e+07 |   -0.41 | True       |

# Replica vs SA grades: fit log

- **Loss**: MSE in grade notches (A+ = 12 … F = 0), over the 5 factor grades × 10 stocks (`sa_grades_2026-12-24.csv`).
  - Run: `python scripts/sa_grade_fit.py <snapshot.csv> --detail`.
- **Snapshot**: as of 2026-12-24, rescored from cache with `FMP_CACHE_DATE=2026-12-24 SNAPSHOT_AS_OF=2026-12-24`.
  - Command: `python scripts/run_snapshot.py --wide-universe --tickers …`.
  - Core: S&P 500 plus RELY / rivals / ICHR, 507 names. Steps 13+ add about 3,700 EODHD peers, about 4,200 in total; SA uses 4,305.

| step | change (code-change item) | MSE | exact / ±1 | val | gro | prof | mom | rev |
|---|---|---|---|---|---|---|---|---|
| 0 | baseline: FMP sectors, S&P 500 | 13.24 | 8 / 20 | 9.6 | 15.6 | 28.2 | 2.2 | 10.6 |
| 1 | GICS sectors via EODHD (8) | 12.76 | 11 / 21 | 8.7 | 15.7 | 26.9 | 2.3 | 10.2 |
| 2 | NM / non-positive multiples left out (10) | 12.76 | 10 / 22 | 8.7 | 15.7 | 26.9 | 2.3 | 10.2 |
| 3 | SA profitability set (TTM), CFO-$ weight 10 (11) | 9.40 | 9 / 20 | 8.7 | 15.7 | 10.1 | 2.3 | 10.2 |
| 4 | revisions: FY1 up-share + 90-day FY1 EPS trend (6) | 8.38 | 10 / 22 | 8.7 | 15.7 | 10.1 | 2.3 | 5.1 |
| 5 | momentum: price return, 3/6/9/12M calendar (2) | 8.66 | 8 / 22 | 8.7 | 15.7 | 10.1 | 3.7 | 5.1 |
| 6 | growth: TTM YoY + FWD, EBITDA = EBIT + D&A (3, 4) | 6.40 | 6 / 20 | 8.7 | 4.4 | 10.1 | 3.7 | 5.1 |
| 7 | valuation: SA set, TTM + FWD multiples (5) | 6.44 | 7 / 19 | 8.9 | 4.4 | 10.1 | 3.7 | 5.1 |
| 8 | valuation vs own 5Y average, weight 4 (13) | 6.12 | 6 / 21 | 7.3 | 4.4 | 10.1 | 3.7 | 5.1 |
| 9 | sector sets: banks drop EV / margins, REITs on P/FFO (12) | 5.98 | 6 / 21 | 7.3 | 4.4 | 9.4 | 3.7 | 5.1 |
| 10 | re-rank factor score within sector (1) | 5.32 | 9 / 29 | 4.9 | 4.6 | 7.7 | 3.5 | 5.9 |
| 11 | wide universe, about 4,200 stocks (9) | 4.14 | 10 / 32 | 5.1 | 4.8 | 2.7 | 1.8 | 6.3 |
| 12 | re-tuned on wide universe: CFO weight 20, own-history weight 2 | 3.80 | 12 / 33 | 4.8 | 4.8 | 1.3 | 1.8 | 6.3 |
| 13 | revisions on the 90-day FY1 EPS trend only | **3.36** | 12 / 31 | 4.8 | 4.8 | 1.3 | 1.8 | 4.1 |
| 14 | sector_specific weight 0 (14); 1–5 quant score with weak-factor cap (7) | 3.36 | – | – | – | – | – | – |
| 15 | own-history weight 1 (equal; only the CFO weight stays fitted) | **3.54** | 11 / 30 | 5.7 | 4.8 | 1.3 | 1.8 | 4.1 |
| 16 | metrics scored as robust Z vs sector median (MAD, ±3), multiples on log scale | **3.20** | 17 / 30 | 6.3 | 3.7 | 1.3 | 0.6 | 4.1 |

- **Step 16** follows Steven Cress ("Quant Q&A"): every metric is a Z score against the sector average or median, within ±3.
  - A plain Z (std) scored 7.06: long tails dominate.
  - Robust Z with valuation on percentiles scored 3.08 (mixed methods); one method throughout was kept.
  - PEG weight 2 (Cress favours PEG) gave no gain (3.22).
- **Rating bands** from Guo & Jame (Univ. of Kentucky), citing SA: Strong Buy >= 4.5, Buy >= 3.5, Hold >= 2.5, Sell >= 1.5.

## Notes

- **Step 5** made the metric values exact: XOM and ICHR price returns match SA to 0.01 %.
  - The loss rose only because the averaged percentiles bunch near 50. Re-ranking in step 10 fixed that.
- **Step 10**, re-ranking, hurt before the growth and valuation metrics were fixed (9.40 vs 8.66), and helped after (5.32 vs 5.98).
- **Overfitting**:
  - Fitted on these same 50 cells: CFO weight, own-history weight, the revisions metric choice and the re-rank switch.
  - Everything else follows what SA's pages show.
  - A fair test needs new stocks (out of sample).
- **1–5 quant score** MAE vs SA is 0.35. The misses come from factor-grade misses:
  - XOM growth B+ vs SA C;
  - F profitability B+ vs SA A+;
  - NVDA momentum C- vs SA D+ (with D+ the cap would bind and give 3.49 vs SA 3.48).

## Largest remaining errors (step 13)

| stock / factor | ours | SA | likely cause |
|---|---|---|---|
| ICHR valuation | B- | A+ | GAAP P/E 303 and EV/EBITDA 20 drag; SA probably weights forward multiples / own history more |
| XOM growth | B+ | C | EODHD TTM revenue +19 % vs FY growth −4.5 %: different periods |
| F growth / profitability | C- / B+ | B- / A+ | Ford Credit makes statement data noisy |
| MU momentum | B | A | SA weights 9M / 1Y more for MU but not for ICHR; unexplained |
| NVDA valuation | C+ | B+ | own history (−61 %) underweighted? |
| KO / PLD revisions | B+ / A- | A+ / B- | no 90-day up/down counts; PLD needs FFO revisions |

## Out-of-sample test: batch 2 (30 stocks, SA cards of 2026-12-24)

Model frozen at step 16 (no re-tuning). Truth: `sa_grades_batch2_2026-12-24.csv`;
screenshots in Storage `docs/seekingalpha/articles/2026-12-24_quant_grades_batch2/` (60 images).

| set | MSE | exact | ±1 | val | growth | prof | mom | rev | score MAE |
|---|---|---|---|---|---|---|---|---|---|
| in-sample (10 stocks) | 3.20 | 17/50 | 30/50 | 6.3 | 3.7 | 1.3 | 0.6 | 4.1 | 0.36 |
| out-of-sample (30 stocks) | 5.05 | 38/150 | 91/150 | 8.4 | 10.2 | 3.3 | 0.8 | 2.6 | 0.45 |

Mean signed error (ours − SA), out of sample: valuation +1.5, growth +0.7, profitability −0.7,
momentum −0.1, revisions +0.1. Valuation is too lenient (in-sample it was −0.5): SA hands out F
to most expensive large caps (AAPL, GOOGL, META, LLY, LIN, COST, WMT, TSLA, BLK, EQIX).

Largest misses: BA growth (SA A+, ours D+: growth off a negative/low base, which we set to NM),
CRSP profitability (SA B-, ours F), SOFI valuation (SA A-, ours D+), AAPL/PGR/UNH/SOUN growth
(SA F/F/D/C, ours C+ to A-), TSLA growth (SA A-, ours C), VST revisions.

## Step 17: re-tune on all 40 stocks with 5-fold cross-validation

`scripts/sa_grade_cv.py SNAPSHOT.csv sa_grades_2026-12-24.csv sa_grades_batch2_2026-12-24.csv`
re-scores the wide snapshot offline under a grid per factor (valuation 60, growth 60,
profitability 12, momentum 3, revisions 10 settings). Per fold, the best setting per factor
is picked on 32 training stocks and scored on the 8 held-out ones; 20 random 5-fold splits.

| factor | current, all 40 | CV current | CV tuned | tuned, all 40 | chosen |
|---|---|---|---|---|---|
| valuation | 7.88 | 7.88 | 7.1–7.5 | 5.65 | sector percentiles, vs-own-5Y weight 2, grade shift +5 |
| growth | 8.57 | 8.57 | 6.3–6.5 | 5.22 | growth off abs(base), forward weight 2, shift +5 |
| profitability | 2.82 | 2.82 | 2.4 | 2.25 | CFO weight 40, shift −5 |
| momentum | 0.72 | 0.72 | 0.85 | 0.72 | unchanged (tuning hurts in CV) |
| revisions | 2.95 | 2.95 | 3.2–3.3 | 2.95 | unchanged (tuning hurts in CV) |
| **total** | **4.59** | **4.59** | **4.02–4.05** | **3.36** | |

The CV range comes from the split order. 3-year CAGRs did not help (rarely chosen). Expected MSE
on new stocks ≈ 4.0 (RMSE ≈ 2.0 notches); the 3.36 on the 40 is in-sample. Momentum and revisions
stay as they were because the CV says tuning them overfits.

After the change (pipeline run): 10 original stocks MSE 3.02, 30 batch-2 stocks 3.47 (both in-sample).

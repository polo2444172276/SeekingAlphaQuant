# Return-factor composite: backtest

Excess return vs SPY (annualised), mean across years of the equal-weighted quintile.

|   horizon | period    |   years |      Q1 |      Q2 |      Q3 |      Q4 |      Q5 |   Q5_minus_Q1 |   Q5_beats_Q1_years |   allpass |   allpass_n_per_year |     ic |   ic_t |
|----------:|:----------|--------:|--------:|--------:|--------:|--------:|--------:|--------------:|--------------------:|----------:|---------------------:|-------:|-------:|
|         1 | 1994-2006 |      13 |  0.0682 |  0.0616 |  0.0568 |  0.0872 |  0.1134 |        0.0452 |              0.6923 |    0.0821 |              65.3333 | 0.0422 | 1.6107 |
|         1 | 2007-     |      18 | -0.0083 |  0.004  |  0.0165 |  0.013  |  0.0254 |        0.0337 |              0.8333 |    0.0217 |              89.1875 | 0.0557 | 3.3705 |
|         1 | all       |      31 |  0.0238 |  0.0281 |  0.0334 |  0.0441 |  0.0623 |        0.0385 |              0.7742 |    0.0476 |              78.9643 | 0.05   | 3.4818 |
|         5 | 1994-2006 |      13 |  0.0373 |  0.0318 |  0.0344 |  0.0386 |  0.0482 |        0.0109 |              0.6923 |    0.0418 |              65.3333 | 0.0178 | 0.5589 |
|         5 | 2007-     |      14 | -0.0734 | -0.0513 | -0.0396 | -0.0291 | -0.0202 |        0.0532 |              0.9286 |   -0.0123 |              87.25   | 0.1247 | 7.5957 |
|         5 | all       |      27 | -0.0201 | -0.0113 | -0.004  |  0.0035 |  0.0127 |        0.0329 |              0.8148 |    0.0147 |              76.2917 | 0.0732 | 3.6412 |

## Single factors, IC vs 5y excess, by half

| factor        | period    |     ic |      t |   years |
|:--------------|:----------|-------:|-------:|--------:|
| cap_per_rev   | 1994-2006 |  0.03  |  1.776 |      13 |
| cap_per_rev   | 2007-2020 |  0.093 |  8.793 |      14 |
| fcf_ni        | 1994-2006 | -0.017 | -0.523 |      13 |
| fcf_ni        | 2007-2020 |  0.106 |  4.642 |      14 |
| recession_rev | 1994-2006 |  0.018 |  1.276 |      12 |
| recession_rev | 2007-2020 |  0.048 |  2.22  |      12 |
| infl_gm_chg   | 1994-2006 |  0.067 |  4.266 |       4 |
| infl_gm_chg   | 2007-2020 |  0.029 |  2.556 |      10 |
| roic_decay    | 1994-2006 |  0.011 |  0.532 |      13 |
| roic_decay    | 2007-2020 |  0.069 |  5.193 |      14 |

## Notes (2026-12-08)

- Returns start FYE + 120 days (statements public), EODHD adjusted closes for every US symbol
  (eodhd/eod/exchange=US, listed and delisted), vs SPY total return. 1-year rows = annual
  rebalance and are the honest test; 5-year windows overlap, so their t-stats are overstated.
- The earlier IC table (data/growth_signals/ic_extra.csv) priced only ~1,640 of 4,578 firms and
  started at the fiscal year end, which overstated the factors. With all firms priced:
  small size and low accruals flip sign after 2007 and were dropped.
- Gate: positive cumulative earnings over the window and median ROIC > 0; negative capital per
  added revenue (capital shrinking through losses) counts as 0. Without the gate the top of the
  ranking was loss-making biotech / EV names.
- Survivorship: the panel only holds companies listed today (clean_yearly). Rebuilding it with the
  delisted fundamentals the EODHD backfill has downloaded would remove that bias.
- The factors were picked on this same panel, so the in-sample spread is an upper bound.
- Known noise in today's ranking: brokers / exchanges (FUTU, TIGR, TW) pass as "general" firms
  although capital per revenue means little for them; fcf_ni explodes when NI is near 0 (UNFI);
  many young firms have no roic_decay (needs 10 years).

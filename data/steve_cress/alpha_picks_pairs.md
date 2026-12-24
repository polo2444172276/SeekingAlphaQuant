# Long each Alpha Pick, short its S&P 500 peers

Script: `scripts/alpha_picks_pairs.py` (`--hold sa|12m`, `--same-day`); chart: `scripts/alpha_picks_pairs_plot.py` -> `alpha_picks_pairs_pnl.png`.
Outputs: `alpha_picks_pairs_lots_{sa,12m}.csv` (one row per lot) and `alpha_picks_pairs_daily_{sa,12m}.csv`.
The sample is 122 lots, 2022-07 to 2026-11-13, where the sector price files end.

## No look-ahead
- **Entry:** the close of the trading day after SA's pick date. Using the pick-day close instead changes the annual return by about 1 point.
- **Exit:** the close of the day after SA's closed date (`sa`), or a fixed 12 months (`12m`).
- **Peers:** S&P 500 members on the entry date, from point-in-time `index_membership`.
  - Same `industry` when at least 3 such members exist (8 lots), else the same GICS sector (114 lots). The median basket has 54 names.
  - The basket is fixed at entry and held equal-weight. A peer that stops trading is closed at its last price.
- **Hedge ratio:** 1.0, or the pick's beta to its basket over the 252 days *before* entry (median 1.03).
- **Residual biases:**
  - Sector and industry labels are today's.
  - No trading costs or borrow fees.
  - No interest on short proceeds. That interest would add roughly the T-bill rate.

## Results (annualised; SPY over the same days: +18.5 %, vol 16 %, Sharpe 1.13, max drawdown −19 %)
| construction | hold | ann. return | vol | Sharpe | max DD | beta to SPY |
|---|---|---|---|---|---|---|
| buy-and-hold pair, 1:1 | SA exits | +25.7 % | 40 % | 0.77 | −56 % | **1.08** |
| daily-rebalanced, 1:1 | SA exits | +15.1 % | 14 % | 1.06 | −16 % | 0.31 |
| **daily-rebalanced, beta hedge** | SA exits | **+12.3 %** | 13.5 % | 0.93 | −15 % | **0.16** |
| daily-rebalanced, beta hedge | 12 months | +13.4 % | 15.6 % | 0.88 | −20 % | 0.18 |
| same, without APP, CLS, SMCI, POWL | SA exits | +5.7 % | 12.4 % | 0.51 | −14 % | 0.12 |

- **Buy-and-hold pairs are not hedged.** Winners like APP (+1,656 % held) grow the long side far beyond the short, so the
  portfolio drifts to a beta of about 1. The hedge must be reset regularly.
- **Hedged version** (beta-hedged, rebalanced daily):
  - Alpha after its remaining SPY beta is about +10 % a year, with a t-statistic of 1.9: borderline significant.
  - By year: 2022 −1 % (from July), 2023 +28 %, 2024 +19 %, 2025 +12 %, 2026 −2 % (to Nov 13, SPY +12 %).
- **The returns come from a few huge winners.** The median lot slightly trails its peers, and only about half the lots beat them.
  - APP, CLS, SMCI and POWL alone take the hedged return from +12 % to +6 % a year.
  - The edge is right-skewed: SA finds a few names that beat their sector by 5–8x. The typical pick does about as well as its peers.
- **2026 is negative.** Recent picks (FN, ICHR, CRDO and others) fell behind their peers during the AI-infrastructure selloff.

## Practical notes
- Shorting a 54-name basket and rebalancing it daily is costly. A sector ETF (XLK, XLI, ...) as the short leg,
  reset weekly or monthly, would be the realistic version.
- Each extra 1 % of yearly costs comes straight off a +12 % alpha. Weigh this against SPY's Sharpe of 1.13 over a strong 2022–26 market.

## After funding cost, and SPY + pairs (`scripts/alpha_picks_pairs_funding.py`, chart `alpha_picks_pairs_funded.png`)
- **What "1:1" means:** dollars, not shares. Each $1 long in the pick is matched by a $1 short, split equally across the peer basket.
  - Beta hedge: the short is $h per $1 long.
  - Buy-and-hold: the 1:1 holds only at entry, then the two legs drift apart.
  - Daily rebalanced: the short is reset to $1 (or $h) of the current long value every day.
- **Funding:** all capital is borrowed at the 13-week T-bill rate (^IRX, previous close; average 4.3 %, 20.8 % compounded over the sample).

| net of funding | ann. | vol | Sharpe | max DD |
|---|---|---|---|---|
| AP long-only | +33.9 % | 31 % | **1.09** | −36 % |
| SPY | +13.4 % | 16 % | 0.86 | −19 % |
| L/S daily rebal 1:1 | +10.2 % | 14 % | 0.75 | −18 % |
| L/S beta hedge | +7.6 % | 13.5 % | 0.61 | −16 % |
| L/S beta hedge, short proceeds earn T-bill − 0.5 % | +12.1 % | 13.5 % | 0.91 | −15 % |
| SPY + 0.5x L/S | +17.7 % | 19 % | 0.96 | −23 % |
| SPY + 1x L/S | +21.5 % | 23 % | 0.96 | −26 % |

- **Combining SPY with the pair only lifts the Sharpe from 0.86 to 0.96.**
  - The pair's Sharpe after funding is only 0.61, and its correlation with SPY is +0.19.
  - Even the in-sample best mix (look-ahead) reaches only 0.97.
  - Without APP, CLS, SMCI and POWL, adding the pair *lowers* the Sharpe (0.82 at 0.5x, 0.73 at 1x).
- **Long-only AP has the highest funded Sharpe (1.09).** Its edge comes together with beta (1.41 to SPY).
  Hedging the beta removes the market premium but not the picks' idiosyncratic risk.

## All SA picks: Annual Top 10 + H2 Top 10 + Alpha Picks (`--book all`)
- **Sample:** 212 lots (50 Annual Top 10, 40 H2 Top 10, 122 Alpha Picks), 2022-01-21 to 2026-11-13.
  Top 10 names are held until the next annual list is published, then exited the next day. The rules are the same as above.
- **Charts:** `alpha_picks_pairs_pnl_all.png` (gross) and `alpha_picks_pairs_funded_all.png` (net of T-bill funding).
  Combinations are in `alpha_picks_pairs_combo_all.csv`.
- **SPY over the same days:** +13.0 %/yr, vol 17 %, Sharpe 0.79, max drawdown −22 %. This sample includes the 2022 bear market.

| gross (no funding) | ann. | vol | Sharpe | max DD | beta to SPY |
|---|---|---|---|---|---|
| buy-and-hold pair 1:1 | +22.7 % | 35 % | 0.77 | −51 % | 0.77 |
| daily rebal 1:1 | +13.0 % | 14 % | 0.92 | −18 % | 0.30 |
| **daily rebal, beta hedge** | **+11.1 %** | 13.5 % | 0.85 | −16 % | 0.20 |
| same, 12-month hold | +9.2 % | 15 % | 0.67 | −23 % | 0.21 |
| same, without APP / CLS / SMCI / POWL | +5.1 % | 12 % | 0.47 | −15 % | 0.19 |
| Top 10 lists only, beta hedge | +14.6 % | 20 % | 0.79 | −24 % | 0.27 |

- **Beta-hedged pair:**
  - Alpha after SPY beta is +8.6 %/yr with a t-statistic of 1.45, so it is not significant.
  - By year: 2022 −3 %, 2023 +25 %, 2024 +22 %, 2025 +15 %, 2026 −4 %.
- **Per-lot hedged pair return by list:**

  | list | mean | median | lots beating their peers |
  |---|---|---|---|
  | Alpha Picks | +0.46 | 0.00 | 49 % |
  | Annual Top 10 | +0.25 | +0.06 | 54 % |
  | **H2 Top 10** | −0.07 | −0.16 | **33 %** |

  The H2 lists lose to their own peers, which matches the negative specific return in `attribution_12m.md`.
- **Net of funding** (average T-bill 4.0 %):

  | strategy | Sharpe |
  |---|---|
  | All SA long-only | **0.91** |
  | SPY | 0.56 |
  | L/S beta hedge | 0.55 |
  | L/S beta hedge, short proceeds earn T-bill − 0.5 % | 0.84 |
  | SPY + 0.5x L/S | 0.66 |
  | SPY + 1x L/S | 0.70 |
  | SPY + 1x L/S, without APP / CLS / SMCI / POWL | 0.48 |

  - The in-sample best fixed mix (look-ahead upper bound) reaches 0.70.
  - A risk-parity mix using trailing 63-day vols showed 0.87. That number is **not** a like-for-like win; see the next section.

## Correction: the risk-parity "0.87" (`scripts/alpha_picks_pairs_riskparity.py`, all SA picks)
- **The 0.87 vs 0.70 gap came mostly from different days.**
  - The risk-parity mix needs 63 days of history, so its first weight is on 2022-04-22.
  - The fixed mixes started on 2022-01-21, and Jan–Apr 2022 was a bad stretch for SPY.
- **On the same days the gap almost disappears:**

  | mix | Sharpe |
  |---|---|
  | risk parity (63-day vols) | 0.87 |
  | 50/50 | 0.82 |
  | best fixed weight, chosen in-sample | 0.83 |
  | static mix at risk parity's average weight (46 % SPY) | 0.82 |

  - Timing therefore adds about +0.05.
  - Block bootstrap (21-day blocks) of the gap to the best fixed mix: +0.04, 90 % interval [−0.12, +0.17]. It is ≤ 0 in 38 % of draws, so it is not significant.
- **Window sensitivity:** risk parity minus the static mix at its average weight.

  | window (days) | All SA picks | Alpha Picks only |
  |---|---|---|
  | 21 | +0.05 | −0.09 |
  | 42 | +0.01 | −0.08 |
  | 63 | +0.05 | −0.05 |
  | 126 | +0.02 | −0.01 |
  | 252 | +0.05 | +0.04 |

  There is no robust timing gain.
- **Where the small gain comes from:**
  - Vol-managing the L/S leg alone lifts its Sharpe from 0.69 to 0.82, but vol-managing SPY alone lowers it from 0.62 to 0.53.
  - In 2026 the L/S vol rose (17 % vs SPY 14 %), so risk parity moved toward SPY (55 %). Its 2026 Sharpe was 0.17, against −0.02 for the best fixed mix.
  - In 2022 it held 72 % L/S, but its Sharpe (−0.33) matched the best fixed mix (−0.32).
- **The main source of diversification is the roughly 50/50 weight, not the timing.** That weight follows from the two legs having similar vols.

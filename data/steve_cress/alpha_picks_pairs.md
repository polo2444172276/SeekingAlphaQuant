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

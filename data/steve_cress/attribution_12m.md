# 12-month return attribution of SA picks: market, sector, stock-specific

Script: `scripts/sa_picks_attribution.py` → `picks_attribution_12m.csv` (one row per pick).

**Model.** Over the 12 months after entry (first close on/after publication), daily log returns:
`r_stock = a + b_m · r_SPY + b_s · (r_sector − r_SPY) + e`.
- r_sector is the equal-weighted average of the S&P 500 members in the pick's GICS sector, excluding the pick.
- Betas are fitted on the same 12 months (ex-post attribution).
- Log returns add up: total = market (b_m · Σr_SPY) + sector (b_s · Σ(r_sector − r_SPY)) + stock-specific (the rest).
- All figures are log points; 0.10 ≈ +10.5 %.

**Caveats.**
- The sector peers are S&P 500 large caps. A small-cap pick's size effect lands in "specific".
  Small caps lagged in 2023–24, so specific is, if anything, understated for small names.
- GICS sectors from `securities` can differ from SA's labels (MOD is Industrials, HDSN Materials).
- Alpha Picks are often sold before 12 months; here every pick is held 12 months.
- Sector data end 2026-11-13, so 2026 windows are partial (marked `partial`).

## Results by list (mean log points)
| list | n | avg market beta | total | market | sector | specific | share specific > 0 |
|---|---|---|---|---|---|---|---|
| Top 10 2022 | 10 | 1.00 | −0.12 | −0.13 | +0.09 | −0.08 | 30 % |
| Top 10 2023 | 10 | 1.21 | +0.44 | +0.27 | −0.05 | **+0.22** | 90 % |
| Top 10 2024 | 10 | 1.64 | +0.56 | +0.37 | −0.03 | **+0.22** | 70 % |
| Top 10 2025 | 10 | 1.26 | +0.21 | +0.24 | +0.02 | −0.05 | 40 % |
| H2 2023 | 10 | 1.42 | +0.06 | +0.26 | −0.04 | −0.16 | 50 % |
| H2 2024 | 10 | 1.13 | −0.19 | +0.12 | −0.01 | −0.30 | 20 % |
| H2 2025 | 10 | 1.76 | +0.39 | +0.37 | +0.01 | +0.00 | 60 % |
| Alpha Picks 2022 | 16 | 1.05 | +0.24 | +0.16 | −0.00 | +0.09 | 56 % |
| Alpha Picks 2023 | 24 | 1.34 | +0.35 | +0.32 | −0.01 | +0.04 | 54 % |
| Alpha Picks 2024 | 24 | 1.28 | +0.26 | +0.20 | −0.04 | +0.11 | 62 % |
| Alpha Picks 2025 | 24 | 1.51 | +0.34 | +0.27 | −0.01 | +0.08 | 67 % |

**All 152 complete windows:**
- Total +0.25, of which market +0.23 (average beta 1.33), sector −0.01, stock-specific +0.03.
- The median specific return is +0.05. The mean specific return has a t-statistic of 0.8, which is not significant.

**Reading.**
1. Most of what the picks earned came from market exposure, amplified by a beta of about 1.3.
   SA's picks are high-beta stocks, which is how they "beat the market" in up years.
2. Sector tilts added nothing on average (−0.01). SA's sector calls were a wash.
3. The stock-specific part is small and noisy overall. It is strong in the 2023 and 2024 annual
   lists (+0.22 each) and in Alpha Picks 2024–25, and negative in the H2 lists (2023, 2024).
4. In 41 % of picks the specific part was larger than market and sector combined, so a
   single pick's outcome is mostly about the company.

## The 2022 and 2023 annual lists against SA's stated views
2022 (SPY −0.13 over the window):
| ticker | SA's view | market | sector | specific | verdict |
|---|---|---|---|---|---|
| CVX / XOM | energy as inflation hedge (sector call) | −0.10 / −0.10 | **+0.39 / +0.43** | +0.07 / +0.13 | sector call right, which drove most of the return |
| FNF / BAC / LYG | rising rates help financials (sector call) | −0.12 / −0.12 / −0.13 | +0.04 / +0.05 / +0.06 | −0.08 / −0.24 / −0.06 | sector slightly right; stock picks wrong |
| CI | steady earnings growth (stock call) | −0.09 | +0.07 | **+0.30** | stock call right |
| BNTX | vaccine earnings, cheap (stock call) | −0.17 | +0.11 | −0.07 | stock call wrong (peak earnings) |
| QCOM / AMD | chip shortage, share gains (sector + stock) | −0.14 / −0.20 | −0.08 / −0.08 | −0.14 / −0.35 | both wrong |
| F | EV and autos rebound (stock call) | −0.16 | −0.05 | −0.37 | wrong |

2023 (SPY +0.22; macro call was recession, which was wrong):
| ticker | SA's view | market | sector | specific | verdict |
|---|---|---|---|---|---|
| ASC / VLO | energy keeps benefiting (sector call) | +0.21 / +0.21 | **−0.12 / −0.18** | +0.10 / +0.01 | sector call wrong; stocks beat a falling sector |
| ENGIY | utilities pass costs through (defensive) | +0.11 (beta 0.47) | −0.06 | **+0.28** | the gain was company-specific |
| PDD / MNSO | China reopening (theme) | +0.35 / +0.32 | −0.00 / +0.00 | +0.08 / +0.29 | mostly market (beta ~1.5); MNSO also stock |
| MOD | EV parts, 80/20 turnaround (stock call) | +0.37 | −0.01 | **+0.68** | stock call right, for a different reason (AI cooling) |
| JXN | cheap annuity leader (stock call) | +0.31 | −0.11 | **+0.20** | right despite 2023 bank stress in the sector |
| VRNA | COPD drug catalyst (stock call) | +0.26 | −0.12 | −0.39 | wrong in the 12-month window |
| HDSN | refrigerant supply squeeze (stock call) | +0.28 | −0.14 | +0.16 | right for 2023, then reversed |
| SMCI | server share gains (stock call) | +0.32 | +0.24 | **+0.74** | stock call right, for a different reason (AI servers) |

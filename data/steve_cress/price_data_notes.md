# Price data: known source issues (checked 2026-12-19)

Three-way check of `prices_daily` (DB) against a fresh Yahoo fetch and the EODHD
full-market Parquet copy (`eodhd/eod/exchange=US/` in Storage), ~80 study tickers,
2022-01 → 2026-12. A day is flagged when two sources agree on the adjusted daily
return (< 0.3 % apart) and the third is > 1 % off. Script: scratchpad `cmp3.py`
(EODHD symbols are `TICKER.US`).

## What was wrong in our DB (fixed 2026-12-19 by `scripts/prices_resync_yahoo.py`)
- 2026-12-17 bars for ~20 tickers were intraday prices (written 14:29 New York by an
  insert-only top-up), e.g. MU 834.89 vs close 859.81.
- Insert-only top-ups left older rows on an out-of-date dividend/split basis, so
  adj_close jumped ~1 % at the seam (2026-11-16 for ASC/FNF/PEP/MTUM; SNDK 8x before).
- MTUM 2021-12-01 → 2026-11-13 came from FMP's dividend-adjusted series, which over-adjusted
  every quarterly dividend ~4x (total return 67 % vs 60 % on Yahoo). Replaced with Yahoo
  (other-source overwrite, approved by the data owner).
- IWM, RSP, SPHB also hold FMP rows for 2021-12 → 2026-11-13 and Yahoo after. RSP and SPHB
  match Yahoo; IWM has a 0.4 % adj_close step at 2026-11-16 (left as is).
- Fix: `alpha_picks_prices.resync()` refetches every stored date, rewrites changed rows
  of the same source only, and never writes a bar before 16:30 New York.

## Source-specific errors to remember (not fixed: no third source in the DB)
| ticker | source wrong | what |
|---|---|---|
| B (Barrick) | EODHD | 2022–2024 adjusted_close applies Barnes Group's $0.16 quarterly dividends (B was Barnes' ticker until 2025) to Barrick prices |
| FNF | EODHD (Yahoo also off) | 2022-12-01 F&G spin-off: EODHD implies a ~$3.03 distribution, Yahoo ~$1.6; F&G shares distributed were worth roughly $1.1 (our estimate) |
| MFC | Yahoo (DB) | 2025-08-20 dividend (~US$0.32) missing from Yahoo's dividend events; EODHD has it |
| SU | Yahoo (DB) | 2025-09-04 dividend (~US$0.41) missing from Yahoo; EODHD has it |

Yahoo is also missing some quarterly dividends for other Canadian cross-listings; check
EODHD when a Canadian name matters. EODHD's Parquet copy holds no ETFs.

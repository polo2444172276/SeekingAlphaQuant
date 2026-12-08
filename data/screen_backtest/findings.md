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

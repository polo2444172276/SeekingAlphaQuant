# Data audit: can our own Buffett screen be extended before 2009?

Checked 2026-12-08. EODHD credits used: about 94 (12 eod calls, 8 fundamentals calls at 10
credits, 2 BRK-A monthly calls). Raw responses are kept in the session scratchpad only, not in git.

## Short answer

No, not with the vendors we have. **Prices** for firms that delisted before 2009 exist on EODHD
from 1998 on, but **fundamentals** for those firms are missing on both EODHD and FMP, and SEC XBRL
starts in 2009. A point-in-time screen before 2009 needs Compustat (via WRDS) or Sharadar SF1 (from
1998). Until then, the survivorship-free long-history answers come from the academic portfolio
files in `data/long_history/summary.md`.

## 1. EODHD

**Delisted list** (`exchange-symbol-list/US?delisted=1`, cached copy from 2026-12-08 at
`$S/delisted_us.json`): 60,518 rows, of which 33,455 are `Common Stock` (also 19,082 funds,
3,646 mutual funds, 3,079 ETFs). The list has no delisting date. All the famous pre-2009 failures and
takeovers are in it: `ENRNQ` (Enron), `MCWEQ` (WorldCom), `LEH` (Lehman; `LEHMQ` returns nothing),
`BSC_old`, `CCTYQ`, `WAMUQ`, `KM` (Kmart), `CPQ` (Compaq), `G_old` (Gillette), `BUD_old`, `WB_old2`.
So "Lehman / Enron / WaMu are missing" was wrong for prices: they are on EODHD but were not in our
backfill universe.

**End-of-day prices** (1 credit each, daily from 1980):

| symbol | first date | last date | rows |
|---|---|---|---|
| ENRNQ | 1997-12-31 | 2004-11-17 | 1,731 |
| MCWEQ | 2001-06-08 | 2004-04-20 | 718 (tracking stock only) |
| LEH | 1997-12-31 | 2008-09-17 | 2,695 |
| BSC_old | 1999-01-04 | 2008-05-30 | 2,366 |
| CCTYQ | 1997-12-31 | 2011-09-26 | 3,457 |
| WAMUQ | 1997-12-31 | 2012-03-20 | 3,578 |
| KM | 1997-12-31 | 2002-12-18 | 1,249 |
| CPQ | 1999-01-04 | 2002-05-03 | 837 |
| G_old | 1997-12-31 | 2005-09-30 | 1,950 |
| BUD_old | 1997-12-31 | 2008-11-17 | 2,738 |
| WB_old2 | 1997-12-31 | 2001-08-31 | 926 (the old Wachovia, merged 2001) |

Every delisted name starts on 1997-12-31 or 1999-01-04, even firms listed for decades: **EODHD's
delisted price history begins in 1998.** Our local panel (`$S/eodus`, 22,568 symbols) agrees: only
1 symbol ends before 1998, while 4,000+ end in 1998-2008; and the first-date histogram jumps from
~150-180 symbols a year to 3,754 in 1997. Pre-1998 history exists only for survivors (e.g. 1962+).

**Fundamentals** (10 credits each; ENRNQ, LEH, BSC_old, CCTYQ, WAMUQ, CPQ, G_old, BUD_old): all
eight return a `General` block (name, CIK, delisting date) but **empty** income statement, balance
sheet and cash-flow (yearly and quarterly), no earnings history and no share counts. Lehman's CIK is
wrong (0001568495; the real one is 806085), like the `eodhd_cik_wrong` cases in
`data_quality_issues`.

**Local fundamentals dump** (`$S/fundus`, 16,247 EODHD fundamentals JSONs): 2,965 firms delisted
before 2009 are in it; **2,930 (99%) have no statements at all**, and the other 35 have a few years
that are mostly from a later re-use of the ticker. Firms delisted in 2009-2012 are 85-90% empty
too (2009: 15 of 150 with statements). Active firms have statements from 1985 (491 firms) and
grow through the 1990s. So EODHD fundamentals have the survivorship problem in its purest form:
long histories for survivors, nothing for the dead.

## 2. FMP (Starter plan)

- `stable/delisted-companies`: only `page=0` (100 most recent delistings, all 2026) is allowed;
  `page=1` returns "Premium Query Parameter ... page can only be 0". The full list needs a higher plan.
- `income-statement` for LEH, LEHMQ, ENRNQ, CCTYQ, WAMUQ, BSC, CPQ: empty. Prices
  (`historical-price-eod/light`) for LEH, LEHMQ, ENRNQ, WAMUQ, CCTYQ: empty. For a survivor (KO),
  income statements go back to 1985 (41 years). FMP therefore adds nothing for pre-2009 dead firms.

## 3. SEC EDGAR

- XBRL company facts and the Financial Statement Data Sets start in 2009 (large accelerated filers
  2009, all filers by mid-2011). Nothing structured before that.
- 1993-2001: filings carried **EX-27 Financial Data Schedules**, a short tagged exhibit with ~20-30
  balance-sheet and income items (total assets, revenue, net income, EPS, ...). They are free and
  machine-readable, and cover dead firms. The requirement was phased out in 2001 (I am not certain of
  the exact phase-in year; EDGAR filing itself became mandatory 1993-1996). They lack cash flow,
  capex, SBC and segment data, and have known filing errors, so they would support only a crude
  version of our score for roughly 1996-2000.
- 2001-2008: only HTML/text 10-K and 10-Q. Parsing financial statements from them at scale is a
  real project (table detection, units, restatements, fiscal-year alignment), error-prone, and would
  need its own cross-check. Realistic only for a small hand-picked sample, not for a full screen.
- No other free, firm-level, survivorship-free source for 1993-2008 is known to me. The free
  long-history data are portfolio-level (French library, AQR, Open Source Asset Pricing anomaly
  portfolios by Chen and Zimmermann), which is what Part A uses.

## 4. Paid options (not bought)

| source | what | history / delisted | rough price | unlocks |
|---|---|---|---|---|
| Sharadar SF1 (Core US Fundamentals) on Nasdaq Data Link | as-reported annual/quarterly statements, ~150 indicators, with filing dates | from 1998 (to my knowledge); delisted firms included; Sharadar SEP prices from 1998 incl. delisted | historically ~$50/month for individual non-professional use under Quandl; the current price is behind data.nasdaq.com, which this session could not reach. Professional use costs more. **Unverified.** | point-in-time rerun of our screen and timing tests for 1999-2026, adding the 2000-02 bust and 2008, with Enron/Lehman/WaMu |
| Compustat + CRSP via WRDS | the academic standard: fundamentals from 1950 (Compustat), prices and delisting returns from 1926 (CRSP) | full, survivorship-free | institutional only; WRDS accounts require current university or employer affiliation; institutional subscriptions run to tens of thousands of dollars a year (a 2016 library note: >$60k for a mid-size university). No individual retail plan found. | the full test: our exact 0-9 score from 1963 on |
| Norgate Data | daily prices incl. delisted, index constituents history | Platinum from 1990, Diamond from 1950 (US); delisted included in both | USD 630/yr (Platinum) or USD 787.50/yr (Diamond), per Norgate's packages page | survivorship-free price backtests (timing triggers, drawdowns) but no fundamentals; must be combined with a fundamentals source |

Sources: [Norgate stock market packages](https://norgatedata.com/stockmarketpackages.php),
[Norgate subscribe](https://norgatedata.com/subscribe), [QuantRocket Sharadar
listing](https://quantrocket.com/pricing/data/sharadar), [WatersTechnology on Sharadar via
Quandl](https://www.waterstechnology.com/management-strategy/2382777/quandl-adds-sharadar-fundamentals-to-financial-data-search-engine),
[WRDS eligibility (CRL)](https://edesiderata.crl.edu/resources/wharton-research-data-services-wrds),
[NYU WRDS FAQ](https://guides.nyu.edu/wrds/faqs). data.nasdaq.com and quantrocket.com were not
reachable from this session (network allowlist), so the Sharadar price and start year come from
search snippets and older articles: check them before buying.

## Recommendation

- Cheapest real extension: Sharadar SF1 + SEP (1998+, delisted included) would add 1999-2011 to our
  own point-in-time tests, i.e. the 2000-02 bust (where quality + value earned +23-27%/yr in the
  French data) and 2008. That is the period our 2012+ sample lacks.
- EODHD prices from 1998 for delisted names are already usable for price-only tests (drawdown
  triggers, SPY comparisons) if the screen's fundamentals came from elsewhere.
- For the "does the idea work over 60+ years" question, the French / AQR results in
  `data/long_history/summary.md` already answer it without any purchase.

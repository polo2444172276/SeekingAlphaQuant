"""Run both stock models on one non-US market once the EODHD backfill has finished it.

Models
  * Boom (景气度) model = the SA-Quant-style rating of scripts/sa_quant_replica.py: five sector-relative
    grades (value, growth, profitability, momentum, revisions) rebuilt monthly, point in time, an
    equal-weight quant score, a rating (Strong Buy top 5% ... Strong Sell bottom 5%) and the same
    strategies per size bucket (Strong Buy EW, top 20, the Alpha Picks imitation with and without the
    12-month limit, Strong Sell, bucket EW / cap-weighted). The panel, cleaning, ratings, portfolio
    engine and statistics are imported from that script; only the market-specific parts live here.
  * Buffett model = seekingalpha_quant/scoring/buffett.py scored once a year on point-in-time yearly
    statements (as scripts/buffett_screen_backtest.py), with the selection rules and weightings of
    scripts/screen_variants_backtest.py: the original screen S0 (quality >= 7, 1-year volatility
    <= 40%, median dollar volume $0.1m-$10m in 2025 dollars, one share class) and the loosened
    large-cap variant (the N largest firms, quality >= 7 and value >= 0.5, cap-weighted; also capped
    at 5% a name and equal weight; plus quality >= 7 only). Branches general + cyclical.

Usage
  python scripts/market_models.py --exchange LSE [--scratch DIR] [--workers 4] [--force]
  python scripts/market_models.py --list-complete [--pending | --due]
  --exchange    an EODHD backfill exchange code (LSE, TO, XETRA, PA, HK, SHG, SHE, KO, KQ, AU, ...).
                US is not run here: the US flow is scripts/sa_quant_replica.py (meta, fmp, panel,
                backtest, live) and scripts/buffett_screen_backtest.py + screen_variants_backtest.py.
  --scratch     data cache (default $SA_SCRATCH); the market's Parquet parts go to
                SCRATCH/markets/<EX>/{eod,fund}, EODHD extras (FX, benchmark, 10-year yield) to
                SCRATCH/markets/_eodhd, Ken French factors to SCRATCH/markets/_ff
  --list-complete  read eodhd/backfill/state.json from Storage and print the exchanges whose price and
                fundamentals jobs are all done (one per line); with --pending only those whose results
                in data/markets/<EX>/meta.json were built from different (or no) data
  --force       rerun even if data/markets/<EX>/meta.json was built from the same Storage parts
Exit codes: 0 ok (or nothing to do), 2 data incomplete / missing, 3 another error, 4 skipped: the backfill
is complete but fewer than MIN_UNIVERSE (50) common stocks pass the universe rules, fewer than MIN_RATED (30)
are rated a month on average in 2012+, or there are no parts
(2026-12: LS, NEO, LU, VFEX); data/markets/<EX>/meta.json then has status "skipped" and the Storage
fingerprint, so --pending leaves the market out until its Storage parts change.
  --due         (daily job, after scripts/eodhd_daily_update.py has added parts) like --pending, but a market
                whose parts changed is listed only if it was never modelled (no meta.json), on the first run
                of a new month (month-end rebalance), or on Mondays (weekly live ranking); see is_due().
Reads Storage only (bucket market-data); writes nothing to Supabase. EODHD use: about 1 credit per
currency, 1 for the benchmark, 1 for the 10-year yield, all cached (well under 100 credits a market).

Outputs (data/markets/<EX>/): summary_zh.md, live_ranking.csv (boom model, latest price date),
backtest.csv (every strategy x period, both models, plus leave-top-5-out rows), buffett_live.csv,
cleaning.csv, meta.json (run date, git sha, row counts, data date range, coverage, Storage
fingerprint); data/markets/README_zh.md is regenerated from every market's meta.json.

Market adaptations (no US-only data abroad)
  * Data: EODHD only. No SEC, FMP or FDIC: the revisions grade uses EODHD Earnings.History (SUE,
    beats in the last 4 quarters) and the earnings-announcement return; FMP analyst grades are
    missing, so their metrics are blank. The fundamentals are single-vendor and not cross-checked
    against filings (CLAUDE.md "Cross-check data sources" cannot be applied).
  * Point in time: EODHD's non-US filing_date is mostly the period end itself (2026-12 check: 80-95%
    of rows), so a statement counts from max(filing_date, period end + lag) with lags of 60 days
    (interim) and 120 days (annual) in Europe (EU Transparency Directive deadlines: 3 and 4 months),
    45 / 90 days in Toronto, 60 / 120 on the TSX Venture (NI 51-102 venture-issuer deadlines); emerging
    markets by their filing deadlines (Taiwan, Thailand, Brazil, Vietnam 45 / 90; Mexico 45 / 120;
    Philippines 45 / 105; Indonesia 60 / 90; Chile 60 / 90; Malaysia 60 / 120; Pakistan 45 / 120;
    Johannesburg 90 / 120, half-yearly reporters) and the US-style 45 / 90 elsewhere unless set in MARKETS.
  * Currency: statements may be in another currency than the listing (CurrencyCode vs statement
    currency_symbol); prices are converted to the statement currency for valuation ratios and to USD
    for market cap, size buckets, dollar volume and the price floor, with EODHD daily FX
    (1 / USDXXX.FOREX; XXXUSD.FOREX only as a fallback: it is rounded to 4 decimals, which made KRW
    jump +-12% and IDR flat at 0.0001, and VNDUSD is per 10,000 VND). GBX / GBp (pence) = GBP / 100, ZAc = ZAR / 100, ILA = ILS / 100. A statement
    currency of GBX is treated as GBP (EODHD labels some UK statements GBX). Argentina (fx_ccl): under
    capital controls the official ARS rate overstated the peso by up to ~3x (2012-15, 2019-24), so the
    USD conversion uses the CCL rate implied by GGAL.BA x 10 / GGAL.US. Returns are in local currency:
    Buenos Aires numbers are ARS returns with 25-200% inflation a year; compare them with the benchmark
    and the bucket equal weight, not in absolute terms.
  * Universe: common stocks with a primary listing here: ISIN country in the market's home set, or
    EODHD PrimaryTicker on this exchange with a non-US ISIN (US ISINs are depositary receipts), or,
    for lines without an ISIN (mostly delisted), a home-country address or no address with home-currency
    statements (on XETRA also a German legal form in the name). LSE international order-book lines
    (0xxx) and XETRA's foreign secondary listings drop out. No funds / investment trusts / VCTs / ETFs /
    SPACs (name rules of screen_variants_backtest.py R1b, ETF-family and trust names, and "Asset
    Management" with no employees, which is how EODHD shows investment trusts), no preferreds, warrants,
    rights or depositary receipts (ADR / GDR / CDR).
  * Cleaning, before the rules of sa_quant_replica.clean_panel: one line per ISIN and per normalised
    company name a month (renamed tickers and old lines repeat histories); LSE lines labelled GBP but
    quoted in pence (median price-to-book > 30 read as pounds) are treated as GBX; a symbol whose market
    cap on the last date is > 5x off EODHD's own Highlights.MarketCapitalization is dropped; at a split
    where the share-count basis jumps > 3x (vendor restated prices but not share counts), only the
    segment confirmed by Highlights (else the longest) is kept; market caps > $1.5tn are dropped; rows
    of $1bn+ stocks with turnover below a tenth of the month's $1bn+ median (overstated market cap)
    are dropped. Then clean_panel: price >= $0.05 (the US $1 floor would drop Lloyds, Vodafone, BT:
    UK prices are in pence), market cap 1%-100x total assets, R6 share-count / volume consistency, one
    line per issuer (LEI, else ISIN), and the holding-period rules R3-R5 and the delisting rule. Every
    rule's count is in cleaning.csv. Check: the cap-weighted universe tracks the local index ETF
    (2026-12 run: within ~1%/yr in TO, XETRA and PA; LSE's all-share CW trails the FTSE 100 ETF).
  * Costs: the size-bucket one-way costs (0.15% large ... 1.00% micro, by USD market cap) plus market
    frictions: UK stamp duty 0.5% on buys of UK-incorporated (GB ISIN) shares, not on AIM from
    2014-04-28; French FTT on buys of FR-ISIN shares with market cap > ~EUR 1bn (0.2% from 2012-08,
    0.3% from 2017, 0.4% from 2025-04); Spanish FTT 0.2% on buys of ES-ISIN shares > ~EUR 1bn from
    2021-01-16; Swiss transfer stamp 0.075% each way on CH / LI shares (0.15% on foreign ones); Belgian
    TOB both sides (0.17% ... 0.35% from 2018, as for a Belgian-resident investor); HK stamp duty both
    sides; A-share and Korean sell-side taxes; Greek sales tax on sells (0.15% / 0.2% from 2011 / 0.1%
    from 2024); Taiwan securities transaction tax 0.3% on sells; Indonesian 0.1% and Vietnamese 0.1% sales
    taxes; South African STT 0.25% on buys; Malaysian stamp duty both sides (0.1%, 0.15% 2022-01..
    2023-07-12, caps ignored); Philippine stock transaction tax on sells (0.5%, 0.6% from 2018, 0.1% from
    2025-07); Pakistani CVT 0.01% on buys to 2020-04-19. None in AS, CO, ST, VI, V, HE, OL, WAR, RO, MX,
    SA, SN, BA, BK (the Thai share-sale tax of 2022 was put on hold).
  * Benchmark: a local index ETF (dividend-adjusted EODHD close): ISF.LSE (FTSE 100), XIC.TO (S&P/TSX
    Composite), EXS1.XETRA (DAX), CAC.PA (CAC 40), IAEX.AS (AEX), BEL.BR (BEL 20 TR), SPIC25KL.CO
    (OMX C25), BBVAI.MC (IBEX 35), XACT-SVERIGE.ST (broad Sweden), CSSMI.SW (SMI), EXXX.XETRA (ATX, for
    VI), XIC.TO for the TSX Venture (no Venture ETF: a large-cap yardstick only), ...; where the ETF
    starts after 2004-09 a price index (bench_pre, no dividends) fills the earlier history (2005-2011,
    and 2012-01..08 in CO) and, where the ETF series stops early (FMETF.PSE), the months after it; emerging
    markets: STX40.JSE, 0050.TW, 006201.TWO, BOVA11.SA, NAFTRACISHRS.MX, TDEX.BK, 0820EA.KLSE,
    FMETF.PSE, CFMITNIPSA.SN, ETFBW20TR.WAR, TVBETETF.RO, E1VFVN30.VN, OBXD.OL, SLGOMXH25.HE, or a
    price index where no ETF has a usable history (ATG.INDX, JKSE.INDX, KSE100.INDX; MERV.INDX, capped
    by the vendor from 2023-12, then ARGT.US at the CCL rate). Months before the benchmark's first quote
    have no entry date and are left out (BK before 2007-09, RO before 2014-09, KLSE before 2005-07);
    also the size bucket's equal weight. Factor regressions use Ken French's
    regional daily 5 factors + momentum (Europe for LSE / XETRA / PA / AS / BR / CO / MC / ST / SW / VI,
    HE / OL, North America for TO / V, Asia Pacific ex Japan for HK / KO / KQ / AU, the monthly
    Emerging-markets set for AT / BK / JK / JSE / KLSE / MX / PSE / SA / SN / TW / TWO / WAR (no daily
    file exists; windows matched to calendar months); none for China and the frontier markets BA / KAR /
    RO / VN), with the
    portfolio's monthly local return converted to USD (the factors are in USD).
  * Survivorship: EODHD's non-US delisted coverage is thin before ~2017 (price series that end before
    2016 are rare), so 2012-2017 results flatter the long side; the report shows 2018-latest too.
"""
import argparse
import datetime as dt
import glob
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import time
import warnings
import zipfile
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import buffett_screen_backtest as sb  # noqa: E402
import sa_quant_replica as saq  # noqa: E402
import screen_variants_backtest as sv  # noqa: E402
from seekingalpha_quant.scoring import buffett as bf  # noqa: E402

warnings.filterwarnings("ignore")
OUT_ROOT = ROOT / "data" / "markets"
STATE = "eodhd/backfill/state.json"
EODHD = "https://eodhd.com/api/"
FF_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FIXED_TEN_YEAR = 0.045
MAX_MCAP_USD = 1.5e12    # larger market caps outside the US are vendor errors (TO 2005-08: $9tn lines)
MIN_CLOSE_USD = 0.05     # price floor (the US flow's $1 would drop Lloyds, Vodafone, BT: UK prices are in pence)
US_NOTE = ("US is not run by this script: the US boom model is scripts/sa_quant_replica.py "
           "(stages meta, fmp, panel, backtest, live -> data/sa_quant_replica/) and the US Buffett model is "
           "scripts/buffett_screen_backtest.py + scripts/screen_variants_backtest.py "
           "(-> data/screen_backtest/, data/screen_variants/), which use SEC / FMP data this script does not.")

# home: ISIN country codes of issuers whose primary market this is; cur: main listing currency;
# bench: candidate local index ETFs / indices (first that EODHD returns wins); bond: 10-year yield;
# ff: Ken French regional factor set (None: no factor regression); large_n: size of the "largest
# firms" universe for the loosened Buffett variant (about the main local index family);
# lag_q / lag_y: days after the period end before a statement counts (filing_date is unreliable)
MARKETS = {
    "LSE": dict(name="London", home={"GB", "JE", "GG", "IM"}, cur="GBP", bench=["ISF.LSE", "VUKE.LSE"],
                bench_name="iShares Core FTSE 100 (ISF.LSE)", bond="UK10Y.GBOND", ff="Europe", large_n=350,
                lag_q=60, lag_y=120),
    "TO": dict(name="Toronto", home={"CA"}, cur="CAD", bench=["XIC.TO", "XIU.TO"],
               bench_name="iShares Core S&P/TSX Capped Composite (XIC.TO)", bond="CA10Y.GBOND",
               ff="North_America", large_n=250, lag_q=45, lag_y=90, stmt_any_cur=True),
    "XETRA": dict(name="Germany (XETRA)", home={"DE"}, cur="EUR", bench=["EXS1.XETRA"],
                  bench_name="iShares Core DAX (EXS1.XETRA)", bond="DE10Y.GBOND", ff="Europe", large_n=160,
                  lag_q=60, lag_y=120),
    "PA": dict(name="Paris", home={"FR"}, cur="EUR", bench=["CAC.PA", "C40.PA"],
               bench_name="Amundi CAC 40 (CAC.PA)", bond="FR10Y.GBOND", ff="Europe", large_n=120,
               lag_q=60, lag_y=120),
    "HK": dict(name="Hong Kong", home={"HK", "KY", "BM", "CN"}, cur="HKD", bench=["2800.HK"],
               bench_name="Tracker Fund of Hong Kong (2800.HK)", bond="HK10Y.GBOND", ff="Asia_Pacific_ex_Japan",
               large_n=300, lag_q=60, lag_y=120),
    "SHG": dict(name="Shanghai", home={"CN"}, cur="CNY", bench=["510300.SHG", "000300.SHG"],
                bench_name="CSI 300 ETF (510300.SHG)", bond="CN10Y.GBOND", ff=None, large_n=300, lag_q=30,
                lag_y=120),
    "SHE": dict(name="Shenzhen", home={"CN"}, cur="CNY", bench=["159919.SHE", "510300.SHG"],
                bench_name="CSI 300 ETF (159919.SHE)", bond="CN10Y.GBOND", ff=None, large_n=300, lag_q=30,
                lag_y=120),
    "KO": dict(name="Korea (KOSPI)", home={"KR"}, cur="KRW", bench=["069500.KO"],
               bench_name="KODEX 200 (069500.KO)", bond="KR10Y.GBOND", ff="Asia_Pacific_ex_Japan", large_n=200,
               lag_q=45, lag_y=90),
    "KQ": dict(name="Korea (KOSDAQ)", home={"KR"}, cur="KRW", bench=["229200.KQ", "069500.KO"],
               bench_name="KODEX KOSDAQ 150 (229200.KQ)", bond="KR10Y.GBOND", ff="Asia_Pacific_ex_Japan",
               large_n=150, lag_q=45, lag_y=90),
    "AU": dict(name="Australia", home={"AU"}, cur="AUD", bench=["STW.AU", "IOZ.AU"],
               bench_name="SPDR S&P/ASX 200 (STW.AU)", bond="AU10Y.GBOND", ff="Asia_Pacific_ex_Japan",
               large_n=200, lag_q=60, lag_y=90),
    # 2026-12 additions. Benchmarks checked on EODHD (start date, no gaps > 10 days in 2012+); where the
    # ETF starts after the first panel month, bench_pre (a price index, no dividends) fills the earlier
    # history (2005-2011; in CO also 2012-01..08). large_n ~ the main local index family.
    "AS": dict(name="Amsterdam", home={"NL"}, cur="EUR", bench=["IAEX.AS", "TDT.AS"], bench_pre="AEX.INDX",
               bench_name="iShares AEX (IAEX.AS)", bond="NL10Y.GBOND", ff="Europe", large_n=75,
               lag_q=60, lag_y=120),
    "BR": dict(name="Brussels", home={"BE"}, cur="EUR", bench=["BEL.BR"], bench_pre="BFX.INDX",
               bench_name="Lyxor BEL 20 TR (BEL.BR)", bond="BE10Y.GBOND", ff="Europe", large_n=60,
               lag_q=60, lag_y=120),
    "CO": dict(name="Copenhagen", home={"DK", "FO", "GL"}, cur="DKK", bench=["SPIC25KL.CO"],
               bench_pre="OMXC20.INDX", bench_name="Sparindex OMX C25 KL (SPIC25KL.CO)",
               bond="DK10Y.GBOND", ff="Europe", large_n=50, lag_q=60, lag_y=120),
    "MC": dict(name="Madrid", home={"ES"}, cur="EUR", bench=["BBVAI.MC", "LYXIB.MC"], bench_pre="IBEX.INDX",
               bench_name="BBVA Accion IBEX 35 (BBVAI.MC)", bond="ES10Y.GBOND",
               ff="Europe", large_n=60, lag_q=60, lag_y=120),
    "ST": dict(name="Stockholm", home={"SE"}, cur="SEK", bench=["XACT-SVERIGE.ST", "XACT-OMXS30.ST"],
               bench_pre="OMXS30.INDX", bench_name="XACT Sverige (XACT-SVERIGE.ST)", bond="SE10Y.GBOND",
               ff="Europe", large_n=100, lag_q=60, lag_y=120),
    "SW": dict(name="Switzerland (SIX)", home={"CH", "LI"}, cur="CHF", bench=["CSSMI.SW", "CHSPI.SW"],
               bench_pre="SSMI.INDX", bench_name="iShares SMI (CSSMI.SW)", bond="CH10Y.GBOND", ff="Europe",
               large_n=100, lag_q=60, lag_y=120, stmt_any_cur=True),
    "VI": dict(name="Vienna", home={"AT"}, cur="EUR", bench=["EXXX.XETRA", "EX01.VI"], bench_pre="ATX.INDX",
               bench_name="iShares ATX (EXXX.XETRA)", bond="AT10Y.GBOND",
               ff="Europe", large_n=40, lag_q=60, lag_y=120),
    # TSX Venture: no Venture index ETF on EODHD with a usable history; the S&P/TSX Composite ETF is a
    # large-cap yardstick only (compare with the bucket equal weight). Venture issuers file interims
    # within 60 days and annuals within 120 (NI 51-102), longer than TSX issuers.
    "V": dict(name="TSX Venture", home={"CA"}, cur="CAD", bench=["XIC.TO", "XIU.TO"],
              bench_name="iShares Core S&P/TSX Capped Composite (XIC.TO; no Venture ETF)", bond="CA10Y.GBOND",
              ff="North_America", large_n=100, lag_q=60, lag_y=120, stmt_any_cur=True),
    # 2026-12 additions, emerging / frontier / Nordic markets. Benchmarks checked on EODHD the same way.
    # ff "Emerging" = Ken French's monthly Emerging-markets factors (no daily set; its 24 countries include
    # Greece, Brazil, Chile, Indonesia, Malaysia, Mexico, Philippines, Poland, South Africa, Taiwan,
    # Thailand); frontier markets outside that list (Argentina, Pakistan, Romania, Vietnam) get none.
    "AT": dict(name="Athens", home={"GR"}, cur="EUR", bench=["ATG.INDX"],
               bench_name="Athens General Composite (ATG.INDX, price index; AETF.AT has no quotes 2019-07..2023-04)",
               bond="GR10Y.GBOND", ff="Emerging", large_n=60, lag_q=60, lag_y=120, stmt_any_cur=True),
    # Argentina: no local index ETF; MERV.INDX is capped at 999999.9999 from 2023-12-12 (Merval passed 1m),
    # so it is cut there and continued with ARGT.US (Global X MSCI Argentina, USD) at the CCL rate. FX: CCL
    # from GGAL (10 shares per ADS), not the official rate. No ARS 10-year yield on EODHD: fixed 4.5%.
    "BA": dict(name="Buenos Aires", home={"AR"}, cur="ARS", bench=["MERV.INDX"], bench_cap=999999.0,
               bench_post_usd="ARGT.US", fx_ccl=("GGAL.BA", "GGAL.US", 10),
               bench_name="S&P Merval (MERV.INDX, price index) then ARGT.US at the CCL rate", bond=None, ff=None,
               large_n=30, lag_q=45, lag_y=90, stmt_any_cur=True),
    "BK": dict(name="Thailand (SET)", home={"TH"}, cur="THB", bench=["TDEX.BK"],
               bench_name="ThaiDEX SET50 ETF (TDEX.BK, from 2007-09)", bond="TH10Y.GBOND", ff="Emerging",
               large_n=100, lag_q=45, lag_y=90),
    "HE": dict(name="Helsinki", home={"FI"}, cur="EUR", bench=["SLGOMXH25.HE"], bench_pre="OMXH25.INDX",
               bench_name="Seligson OMX Helsinki 25 (SLGOMXH25.HE)", bond="FI10Y.GBOND", ff="Europe", large_n=50,
               lag_q=60, lag_y=120),
    "JK": dict(name="Indonesia (IDX)", home={"ID"}, cur="IDR", bench=["JKSE.INDX"],
               bench_name="Jakarta Composite (JKSE.INDX, price index; no IDX ETF with history on EODHD)",
               bond="ID10Y.GBOND", ff="Emerging", large_n=100, lag_q=60, lag_y=90),
    "JSE": dict(name="Johannesburg", home={"ZA"}, cur="ZAR", bench=["STX40.JSE", "ETFT40.JSE"],
                bench_name="Satrix 40 (STX40.JSE)", bond="ZA10Y.GBOND", ff="Emerging", large_n=100,
                lag_q=90, lag_y=120, stmt_any_cur=True),
    "KAR": dict(name="Pakistan (PSX)", home={"PK"}, cur="PKR", bench=["KSE100.INDX"],
                bench_name="KSE-100 (KSE100.INDX; PSX ETFs start 2022)", bond="PK10Y.GBOND", ff=None,
                large_n=100, lag_q=45, lag_y=120),
    "KLSE": dict(name="Malaysia (Bursa)", home={"MY"}, cur="MYR", bench=["0820EA.KLSE"], bench_pre="0800EA.KLSE",
                 bench_name="FTSE4Good Bursa Malaysia ETF (0820EA.KLSE; no KLCI ETF or index after 2020 on EODHD)",
                 bond="MY10Y.GBOND", ff="Emerging", large_n=100, lag_q=60, lag_y=120),
    "MX": dict(name="Mexico (BMV)", home={"MX"}, cur="MXN", bench=["NAFTRACISHRS.MX", "VMEX19.MX"],
               bench_name="iShares NAFTRAC (S&P/BMV IPC, NAFTRACISHRS.MX)", bond="MX10Y.GBOND", ff="Emerging",
               large_n=50, lag_q=45, lag_y=120, stmt_any_cur=True),
    "OL": dict(name="Oslo", home={"NO"}, cur="NOK", bench=["OBXD.OL"], bench_pre="OBX.INDX",
               bench_name="DNB OBX (OBXD.OL)", bond="NO10Y.GBOND", ff="Europe", large_n=60, lag_q=60, lag_y=120,
               stmt_any_cur=True),
    "PSE": dict(name="Philippines (PSE)", home={"PH"}, cur="PHP", bench=["FMETF.PSE"], bench_pre="PSEI.INDX",
                bench_name="First Metro Philippine Equity ETF (FMETF.PSE)", bond="PH10Y.GBOND", ff="Emerging",
                large_n=40, lag_q=45, lag_y=105),
    "RO": dict(name="Bucharest", home={"RO"}, cur="RON", bench=["TVBETETF.RO"], bench_pre="BETTR.INDX",
               bench_name="Tradeville BET ETF (TVBETETF.RO; BET-TR before 2015-06, nothing before 2014-09)",
               bond="RO10Y.GBOND", ff=None, large_n=25, lag_q=60, lag_y=120),
    "SA": dict(name="Brazil (B3)", home={"BR"}, cur="BRL", bench=["BOVA11.SA", "BRAX11.SA"], bench_pre="BVSP.INDX",
               bench_name="iShares Ibovespa (BOVA11.SA)", bond="BR10Y.GBOND", ff="Emerging", large_n=100,
               lag_q=45, lag_y=90),
    "SN": dict(name="Santiago", home={"CL"}, cur="CLP", bench=["CFMITNIPSA.SN"], bench_pre="SPIPSA.INDX",
               bench_name="It Now IPSA ETF (CFMITNIPSA.SN)", bond=None, ff="Emerging", large_n=40,
               lag_q=60, lag_y=90, stmt_any_cur=True),
    "TW": dict(name="Taiwan (TWSE)", home={"TW"}, cur="TWD", bench=["0050.TW", "006204.TW"],
               bench_name="Yuanta Taiwan Top 50 (0050.TW)", bond="TW10Y.GBOND", ff="Emerging", large_n=150,
               lag_q=45, lag_y=90),
    # no TPEx (OTC) index on EODHD: the TAIEX price index fills 2005-2010 before the GreTai 50 ETF
    "TWO": dict(name="Taiwan (TPEx)", home={"TW"}, cur="TWD", bench=["006201.TWO"], bench_pre="TWII.INDX",
                bench_name="Yuanta GreTai 50 (006201.TWO)", bond="TW10Y.GBOND", ff="Emerging", large_n=50,
                lag_q=45, lag_y=90),
    # Vietnam ETFs on EODHD only from 2025-04: the VN-Index price index before that
    "VN": dict(name="Vietnam (HOSE/HNX)", home={"VN"}, cur="VND", bench=["E1VFVN30.VN"], bench_pre="VNINDEX.INDX",
               bench_name="DCVFMVN30 ETF (E1VFVN30.VN; VN-Index price index before 2025-04)", bond="VN10Y.GBOND",
               ff=None, large_n=100, lag_q=45, lag_y=90),
    # WIG is a total-return index (dividends reinvested): it fills the history before the WIG20TR ETF
    "WAR": dict(name="Warsaw", home={"PL"}, cur="PLN", bench=["ETFBW20TR.WAR"], bench_pre="WIG.INDX",
                bench_name="Beta ETF WIG20TR (ETFBW20TR.WAR; WIG before 2019-01)", bond="PL10Y.GBOND",
                ff="Emerging", large_n=60, lag_q=60, lag_y=120),
}
DEFAULT_MARKET = dict(home=set(), cur=None, bench=[], bench_pre=None, bench_name="", bond=None, ff=None, large_n=200,
                      lag_q=60, lag_y=120, stmt_any_cur=False, bench_cap=None, bench_post_usd=None, fx_ccl=None)
MIN_UNIVERSE = 50          # fewer common stocks after the universe rules: the market is skipped (exit 4)
MIN_RATED = 30             # fewer rated stocks a month (2012+, >= $50m after cleaning): skipped too (RO: 24)
COUNTRY_NAMES = {"GB": {"United Kingdom", "UK", "England", "Scotland", "Wales", "Northern Ireland"},
                 "JE": {"Jersey"}, "GG": {"Guernsey"}, "IM": {"Isle of Man"}, "CA": {"Canada"},
                 "DE": {"Germany", "Deutschland"}, "FR": {"France"}, "HK": {"Hong Kong"}, "CN": {"China"},
                 "KY": {"Cayman Islands"}, "BM": {"Bermuda"}, "KR": {"South Korea", "Korea", "Korea, Republic of"},
                 "AU": {"Australia"}, "NL": {"Netherlands", "The Netherlands", "Nederland"},
                 "BE": {"Belgium", "Belgique", "België"}, "DK": {"Denmark", "Danmark"}, "FO": {"Faroe Islands"},
                 "GL": {"Greenland"}, "ES": {"Spain", "España"}, "SE": {"Sweden", "Sverige"},
                 "CH": {"Switzerland", "Schweiz", "Suisse"}, "LI": {"Liechtenstein"},
                 "AT": {"Austria", "Österreich"}, "GR": {"Greece", "Hellas"}, "AR": {"Argentina"},
                 "TH": {"Thailand"}, "FI": {"Finland", "Suomi"}, "ID": {"Indonesia"}, "ZA": {"South Africa"},
                 "PK": {"Pakistan"}, "MY": {"Malaysia"}, "MX": {"Mexico", "México"}, "NO": {"Norway", "Norge"},
                 "PH": {"Philippines"}, "RO": {"Romania", "România"}, "BR": {"Brazil", "Brasil"},
                 "CL": {"Chile"}, "TW": {"Taiwan", "Taiwan, Province of China", "Republic of China"},
                 "VN": {"Vietnam", "Viet Nam"}, "PL": {"Poland", "Polska"}}
LEGAL_FORMS = {"XETRA": re.compile(r"\b(?:AG|SE|KGaA|GmbH|Aktiengesellschaft)\b")}
SUB_UNITS = {"GBX": ("GBP", 100), "GBp": ("GBP", 100), "ZAC": ("ZAR", 100), "ZAc": ("ZAR", 100),
             "ILA": ("ILS", 100)}
PERIODS = [("MAIN 2012-latest", "2012-01", "2099"), ("2018-latest", "2018-01", "2099"),
           ("2012-2017", "2012-01", "2017-12"), ("2005-2011", "2005-01", "2011-12")]
BOOM_KINDS = ["EW", "CW", "SB", "top20", "AP", "APb", "SS"]
KIND_ZH = {"SB": "Strong Buy 等权", "top20": "前 20 名", "AP": "AP 仿制 (12 个月)", "APb": "AP 仿制 (不限期)",
           "SS": "Strong Sell", "EW": "同组等权", "CW": "同组市值加权"}
UNIV_ZH = {"micro": "微盘 $50m-$300m", "small": "小盘 $300m-$2bn", "mid": "中盘 $2bn-$10bn",
           "large": "大盘 >$10bn", "ap": "AP 池 (>= $500m)", "all": "全部 (>= $50m)"}
EXTRA_FUND_RE = re.compile(
    r"\binvestment trust\b|\binvestment company\b|\bVCT\b|venture capital trust|\bucits\b|\bsicav\b|"
    r"\bishares\b|\bxtrackers\b|\blyxor\b|\bamundi\b|\bvanguard\b|\bwisdomtree\b|\binvesco\b|\bspdr\b|"
    r"\bETC\b|\bETP\b|\bindex (?:fund|tracker)\b|\bfund\b|\bfonds\b|\bincome trust\b|\bsplit capital\b|"
    r"\bbeteiligungs\b|\bunit trust\b|\bclosed[- ]end\b", re.I)
SECURITY_RE = re.compile(
    r"\bpref\b|\bprefs?\b|\bpfd\b|preferred|\bprf\b|\bcum\.? |\d(?:\.\d+)?\s?%|\bwarrants?\b|\bwts?\b|"
    r"\brights?\b|\bADRs?\b|\bGDRs?\b|\bCDRs?\b|depositary|\bcertificates?\b|\bnotes?\b|\bbonds?\b|\bdebentures?\b|"
    r"\bsubscription receipts?\b|\bgenusschein|\bvorzug", re.I)


def mcfg(ex):
    return {**DEFAULT_MARKET, **MARKETS.get(ex, {}), "code": ex}


def git_sha():
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def db():
    from seekingalpha_quant.data import supabase_db
    return supabase_db


# ---------------------------------------------------------------- backfill state / completeness
def load_state():
    return json.loads(db().download(STATE))


def exchange_status(state):
    """{exchange: {n, eod_open, fund_open}}; a job counts as done when the backfill marked it (a date
    or "empty:<date>", the vendor returned nothing)."""
    st = {}
    for s, v in state.items():
        ex = s.rsplit(".", 1)[-1]
        x = st.setdefault(ex, {"n": 0, "eod_open": 0, "fund_open": 0})
        x["n"] += 1
        x["eod_open"] += not v.get("eod")
        x["fund_open"] += not v.get("fund")
    return st


def is_complete(x):
    """Every price and fundamentals job done, allowing a handful of symbols the backfill queued after
    the exchange finished (new listings are picked up later: LSE TRAF 2026-12-09)."""
    tol = max(3, int(0.002 * x["n"]))
    return x["n"] > 0 and x["eod_open"] <= tol and x["fund_open"] <= tol


def list_parts(ex):
    out = {}
    for kind, pre in (("eod", f"eodhd/eod/exchange={ex}/"), ("fund", f"eodhd/fundamentals/exchange={ex}/")):
        names, off = [], 0
        while True:
            r = db()._req("POST", "/storage/v1/object/list/market-data",
                          json={"prefix": pre, "limit": 1000, "offset": off}).json()
            names += [(x["name"], (x.get("metadata") or {}).get("size")) for x in r if x["name"].endswith(".parquet")]
            if len(r) < 1000:
                break
            off += 1000
        out[kind] = (pre, sorted(names))
    return out


def fingerprint(parts):
    h = hashlib.sha1()
    for kind in ("eod", "fund"):
        for n, size in parts[kind][1]:
            h.update(f"{kind}/{n}:{size}\n".encode())
    return h.hexdigest()[:16]


def stored_fingerprint(ex):
    p = OUT_ROOT / ex / "meta.json"
    if p.exists():
        try:
            return json.loads(p.read_text()).get("data_fingerprint")
        except ValueError:
            return None
    return None


def stored_run_date(ex):
    p = OUT_ROOT / ex / "meta.json"
    try:
        return dt.date.fromisoformat(json.loads(p.read_text())["run_date"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def is_due(ex, today=None):
    """Daily-job cadence (--due): rerun a market whose Storage parts changed only if it was never modelled
    (no meta.json), or this is the first run in a new month (portfolios rebalance at month end), or it is
    Monday and it has not run today (weekly live ranking)."""
    today = today or dt.date.today()
    last = stored_run_date(ex)
    if last is None:
        return True
    if (last.year, last.month) != (today.year, today.month):
        return True
    return today.weekday() == 0 and last < today


def cmd_list_complete(a):
    if a.due:
        a.pending = True
    st = exchange_status(load_state())
    done = [ex for ex, x in st.items() if is_complete(x)]
    order = ["US"] + list(MARKETS)
    done.sort(key=lambda e: (order.index(e) if e in order else len(order), e))
    for ex in done:
        if a.pending:
            if ex == "US":
                continue
            if a.due and not is_due(ex):        # cheap check first: no Storage listing needed
                continue
            if stored_fingerprint(ex) == fingerprint(list_parts(ex)):
                continue
        print(ex)
    for ex, x in sorted(st.items()):
        flag = "complete" if is_complete(x) else "open"
        print(f"  {ex}: {x['n']} symbols, {x['eod_open']} price and {x['fund_open']} fundamentals jobs open "
              f"({flag})", file=sys.stderr)


def download(parts, dest):
    for kind in ("eod", "fund"):
        pre, names = parts[kind]
        d = dest / kind
        d.mkdir(parents=True, exist_ok=True)
        todo = [n for n, size in names if not (d / n).exists() or (size and (d / n).stat().st_size != size)]

        def get(n):
            tmp = d / (n + ".tmp")
            tmp.write_bytes(db().download(pre + n))
            tmp.rename(d / n)
        with ThreadPoolExecutor(6) as e:
            list(e.map(get, todo))
        keep = {n for n, _ in names}
        for f in d.glob("*.parquet"):          # parts no longer in Storage are not read
            if f.name not in keep:
                f.rename(f.with_suffix(".stale"))
        print(f"  {kind}: {len(names)} parts in Storage, {len(todo)} downloaded", flush=True)


# ---------------------------------------------------------------- EODHD extras (cached)
class Eodhd:
    def __init__(self, cache):
        self.cache = cache
        self.cache.mkdir(parents=True, exist_ok=True)
        self.s = requests.Session()
        self.s.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
        self.credits = 0

    def eod(self, sym, max_age_days=3):
        """Daily series [{date, close, adjusted_close}], cached; refreshed when older than max_age_days."""
        p = self.cache / f"{sym}.json"
        if p.exists() and (time.time() - p.stat().st_mtime) < max_age_days * 86400:
            return json.loads(p.read_text()) or None        # [] = vendor has no such series (cached)
        for i in range(4):
            try:
                r = self.s.get(EODHD + f"eod/{sym}", params={"fmt": "json", "period": "d"}, timeout=120)
            except requests.RequestException:
                time.sleep(2 ** i)
                continue
            self.credits += 1
            if r.status_code == 200:
                x = r.json()
                if isinstance(x, list) and x:
                    p.write_text(json.dumps([{k: v.get(k) for k in ("date", "close", "adjusted_close")} for v in x]))
                    return json.loads(p.read_text())
                break
            if r.status_code == 404 and not p.exists():
                p.write_text("[]")
            if r.status_code in (402, 403, 404):
                break
            time.sleep(2 ** i)
        if p.exists():                      # stale cache beats nothing
            return json.loads(p.read_text()) or None
        return None


def series(rows, field="adjusted_close"):
    x = sorted((saq.day(r["date"]), float(r[field])) for r in rows if r.get(field) not in (None, 0))
    return np.array([a for a, _ in x], np.int64), np.array([b for _, b in x], float)


FX = {}           # currency -> (days, USD per unit)
# legacy euro-area currencies in old statements: fixed conversion rates to the euro (1999 / 2001)
LEGACY = {"FRF": 6.55957, "DEM": 1.95583, "NLG": 2.20371, "BEF": 40.3399, "ITL": 1936.27, "ESP": 166.386,
          "ATS": 13.7603, "FIM": 5.94573, "PTE": 200.482, "IEP": 0.787564, "LUF": 40.3399, "GRD": 340.75}


def usd_per(cur, days):
    days = np.asarray(days)
    if cur in SUB_UNITS:
        base, div = SUB_UNITS[cur]
        return usd_per(base, days) / div
    if cur == "USD":
        return np.ones(len(days))
    if cur in LEGACY:
        return usd_per("EUR", days) / LEGACY[cur]
    s = FX.get(cur)
    if s is None:
        return np.full(len(days), np.nan)
    k = np.searchsorted(s[0], days, side="right") - 1
    return np.where(k >= 0, s[1][np.maximum(k, 0)], np.nan)


def stmt_currency(c, listing):
    if not c:
        c = listing
    if c in SUB_UNITS:                     # statements labelled GBX are in pounds
        c = SUB_UNITS[c][0]
    return c


def fx_fn(g, curs, days):
    """(statement-currency units per listing unit, USD per listing unit) for each row."""
    lc = g.get("CurrencyCode") or CTX["cur"]
    u_l = usd_per(lc, days)
    k_st = np.full(len(days), np.nan)
    sc = np.array([stmt_currency(c, lc) for c in curs], object)
    for c in set(sc):
        m = sc == c
        k_st[m] = u_l[m] / usd_per(c, np.asarray(days)[m])
    return k_st, u_l


# ---------------------------------------------------------------- stage: meta / universe
CTX = {}          # market config, set before forking


def iter_fund(path):
    t = pq.read_table(path, columns=["symbol", "fetched_at", "json"])
    for s, w, js in zip(t.column("symbol").to_pylist(), t.column("fetched_at").to_pylist(),
                        t.column("json").to_pylist()):
        try:
            yield s, w, json.loads(js)
        except (TypeError, ValueError):
            continue


def address_country(g):
    c = (g.get("AddressData") or {}).get("Country")
    if c:
        return c.strip()
    parts = [x.strip() for x in (g.get("Address") or "").split(",") if x.strip()]
    while parts and re.search(r"\d", parts[-1]):        # trailing post code
        parts.pop()
    return parts[-1] if parts else ""


def norm_name(n):
    n = re.sub(r"[^a-z0-9 ]", " ", (n or "").lower())
    n = re.sub(r"\b(plc|ltd|limited|inc|corp|corporation|ag|se|sa|s a|nv|n v|kgaa|co|group|holdings?|the)\b", " ", n)
    return " ".join(n.split())


def meta_part(path):
    rows = []
    ex = CTX["code"]
    for sym, fetched, f in iter_fund(path):
        g = f.get("General") or {}
        fin = f.get("Financials") or {}
        inc = ((fin.get("Income_Statement") or {}).get("yearly") or {})
        incq = ((fin.get("Income_Statement") or {}).get("quarterly") or {})
        curs = set()
        for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow"):
            for per in ("yearly", "quarterly"):
                for e in ((fin.get(k) or {}).get(per) or {}).values():
                    if e and e.get("currency_symbol"):
                        curs.add(e["currency_symbol"])
        eh = ((f.get("Earnings") or {}).get("History") or {}).values()
        pt = g.get("PrimaryTicker") or ""
        rows.append({
            "symbol": sym, "fetched_at": fetched, "part": Path(path).name, "type": g.get("Type"),
            "name": g.get("Name") or "", "isin": g.get("ISIN") or "", "lei": g.get("LEI") or "",
            "primary": pt, "currency": g.get("CurrencyCode") or "", "market": g.get("ExchangeMarket") or "",
            "sector": saq.sector_of(g), "industry": g.get("Industry") or "", "employees": g.get("FullTimeEmployees"),
            "fye": g.get("FiscalYearEnd") or "", "is_delisted": bool(g.get("IsDelisted")),
            "hl_mcap": saq.fnum((f.get("Highlights") or {}).get("MarketCapitalization")),
            "n_years": len(inc), "n_quarters": len(incq), "stmt_curs": ",".join(sorted(curs)),
            "stmt_cur_latest": (inc[max(inc)].get("currency_symbol") or "") if inc else "",
            "addr_country": address_country(g),
            "n_eps_est": sum(1 for r in eh if r.get("epsActual") is not None and r.get("epsEstimate") is not None),
            "home_isin": (g.get("ISIN") or "")[:2] in CTX["home"],
            "primary_here": pt.rsplit(".", 1)[-1] == ex if pt else False})
    return rows


def universe_flags(m, ex):
    """Universe rules in order; returns the frame with a `rule` column (first rule that drops the row,
    "" if kept)."""
    code = m["symbol"].str.rsplit(".", n=1).str[0]
    no_id = (m["isin"] == "") & (m["primary"] == "")
    iob = code.str.match(r"^0[A-Z0-9]{3}$") if ex == "LSE" else pd.Series(False, index=m.index)
    home_cur = m["currency"].isin({CTX["cur"], "GBX", "GBp"} if ex == "LSE" else {CTX["cur"]})
    us_dr = (m["isin"].str[:2] == "US") & ~m["home_isin"]       # depositary receipts carry US ISINs (RIGD)
    # lines without an ISIN (mostly delisted; EODHD's PrimaryTicker is unreliable for them: Novo Nordisk
    # NOVA.XETRA): domestic if the address is in the home country, or with no address if the latest
    # statements are in the home currency (or unlabelled; any currency where stmt_any_cur is set:
    # Toronto / Venture miners and Swiss multinationals report in USD) and, on XETRA, the name has a German legal form (XETRA's old Vodafone / Capita / Michelin /
    # Acciona lines quote in EUR but are foreign)
    names = set().union(*[COUNTRY_NAMES.get(c, set()) for c in CTX["home"]])
    addr_home = m["addr_country"].isin(names)
    stmt_home = m["stmt_cur_latest"].map(lambda c: CTX["stmt_any_cur"] or not c
                                         or stmt_currency(c, CTX["cur"]) == CTX["cur"])
    form = m["name"].str.contains(LEGAL_FORMS[ex]) if ex in LEGAL_FORMS else pd.Series(True, index=m.index)
    no_isin_home = (m["isin"] == "") & home_cur & (addr_home | ((m["addr_country"] == "") & stmt_home & form))
    primary = (m["home_isin"] | (m["primary_here"] & ~us_dr & (m["isin"] != "")) | no_isin_home) & ~iob
    am_noemp = (m["industry"] == "Asset Management") & (pd.to_numeric(m["employees"], errors="coerce").fillna(0) <= 0)
    fund = np.array([saq.is_fund(n, i) for n, i in zip(m["name"], m["industry"])]) | \
        m["name"].str.contains(EXTRA_FUND_RE) | am_noemp | (m["industry"] == "Shell Companies")
    rules = [("not Common Stock", m["type"] != "Common Stock"),
             ("no yearly income statement", m["n_years"] == 0),
             ("not a primary listing (foreign issuer / secondary line)", ~primary),
             ("fund / investment trust / VCT / ETF / SPAC", fund),
             ("preferred / warrant / right / depositary receipt / note", m["name"].str.contains(SECURITY_RE))]
    m["rule"] = ""
    for lab, mask in rules:
        m.loc[(m["rule"] == "") & mask.values, "rule"] = lab
    return m


def stage_meta(a, parts_dir):
    files = sorted(glob.glob(str(parts_dir / "fund" / "*.parquet")))
    with Pool(a.workers) as p:
        rows = [r for part in p.imap_unordered(meta_part, files) for r in part]
    m = pd.DataFrame(rows).sort_values(["symbol", "fetched_at", "part"]).drop_duplicates("symbol", keep="last")
    return universe_flags(m.reset_index(drop=True), a.exchange)


# ---------------------------------------------------------------- stage: panel (+ Buffett rows)
def avail_conservative(entry, date, lag):
    """A statement counts from max(filing_date, period end + lag): non-US filing_date is mostly the
    period end itself, which would be a look-ahead."""
    t = sb.d_(date) + dt.timedelta(days=lag)
    f = entry.get("filing_date")
    if f:
        try:
            t = max(t, sb.d_(f))
        except ValueError:
            pass
    return t


def pit_view(fin, T, lag):
    return {k: {d: e for d, e in ((fin.get(k) or {}).get("yearly") or {}).items()
                if avail_conservative(e, d, lag) < T}
            for k in ("Income_Statement", "Balance_Sheet", "Cash_Flow")}


def ten_year(t):
    s = CTX.get("ten")
    if s is None or t < s[0][0]:
        return FIXED_TEN_YEAR, "fixed"
    k = np.searchsorted(s[0], t, side="right") - 1
    return s[1][k] / 100, "local"


def buffett_rows(sym, f, o):
    """Buffett score at each yearly rebalance month-end and at the live date (the last panel row)."""
    g = f.get("General") or {}
    fin = f.get("Financials") or {}
    dates, close, adj, vol = saq.PRICES[sym]
    me = o["me"].values
    want = set(CTX["rebal_days"]) | {int(CTX["live_day"])}
    rows = []
    lc = g.get("CurrencyCode") or CTX["cur"]
    for k in np.flatnonzero(np.isin(me, list(want))):
        t = int(me[k])
        T = dt.date(1970, 1, 1) + dt.timedelta(days=t)
        view = pit_view(fin, T, CTX["lag_y"])
        if len(view["Income_Statement"]) < 10:
            continue
        mcap_usd = float(o["mcap"].iloc[k])
        if not np.isfinite(mcap_usd) or mcap_usd <= 0:
            continue
        latest = max(view["Income_Statement"])
        cur = stmt_currency(view["Income_Statement"][latest].get("currency_symbol"), lc)
        mcap_st = mcap_usd / float(usd_per(cur, [t])[0])
        ty, ty_src = ten_year(t)
        try:
            res = bf.score({"General": g, "yearly": view, "MarketCapitalization": mcap_st}, ty, None, min_years=10,
                           any_currency=True)
        except (ZeroDivisionError, ValueError, TypeError, OverflowError, ArithmeticError) as e:
            res = {"status": f"error: {type(e).__name__}"}
        i = np.searchsorted(dates, t, side="right") - 1
        lo = max(i - 251, 0)
        aa = adj[lo:i + 1]
        vol1 = float(np.std(np.diff(np.log(aa)), ddof=1) * math.sqrt(252)) if len(aa) >= 120 else np.nan
        r = {"symbol": sym, "me": t, "year": T.year, "live": t == CTX["live_day"],
             "market_cap": mcap_usd, "adv_usd": float(o["adv"].iloc[k]), "vol_1y": vol1, "stmt_currency": cur,
             "ten_year_yield": ty, "ten_year_source": ty_src, "latest_fy": latest}
        for kk in ("branch", "status", "years_used", "quality_score", "value_score", "total_score", "quality_passed",
                   "expected_return", "owner_yield", "median_op_margin", "median_rotic"):
            r[kk] = res.get(kk)
        rows.append(r)
    return rows


def pence_quoted(sym, f):
    """LSE lines labelled GBP (mostly delisted ones: RBS, John Laing, Dowlais, NEX) are often quoted in
    pence like the GBX lines. Test: the median price-to-book over the yearly balance sheets, with the
    price read as pounds, is above 30 (as pence it would be 100x too high)."""
    dates, close, adj, vol = saq.PRICES[sym]
    pb = []
    bs = (f.get("Financials") or {}).get("Balance_Sheet") or {}
    items = {**(bs.get("quarterly") or {}), **(bs.get("yearly") or {})}
    for d, e in items.items():
        eq, sh = saq.fnum(e.get("totalStockholderEquity")), saq.fnum(e.get("commonStockSharesOutstanding"))
        if not (eq > 0 and sh > 0) or stmt_currency(e.get("currency_symbol"), "GBP") != "GBP":
            continue
        i = np.searchsorted(dates, saq.day(d), side="right") - 1
        if i >= 0 and saq.day(d) - dates[i] <= 10:
            pb.append(close[i] * sh / eq)
    return len(pb) >= 2 and float(np.median(pb)) > 30


def panel_part(path):
    out, brows = [], []
    for sym, _, f in iter_fund(path):
        if CTX["keep"].get(sym) != Path(path).name:
            continue
        g = f.get("General") or {}
        if CTX["code"] == "LSE" and (g.get("CurrencyCode") or "GBP") == "GBP" and sym in saq.PRICES \
                and pence_quoted(sym, f):
            f["General"] = g = {**g, "CurrencyCode": "GBX", "_pence_fix": True}
        try:
            o = saq.process(sym, f)
        except Exception as ex:  # noqa: BLE001
            print(f"  {sym}: {type(ex).__name__} {ex}", flush=True)
            o = None
        if o is None or not len(o):
            continue
        o["cik"] = g.get("LEI") or g.get("ISIN") or sym          # issuer key for "one line per issuer"
        o["pence_fix"] = bool(g.get("_pence_fix"))
        out.append(o)
        try:
            brows += buffett_rows(sym, f, o)
        except Exception as ex:  # noqa: BLE001
            print(f"  buffett {sym}: {type(ex).__name__} {ex}", flush=True)
    x = pd.concat(out, ignore_index=True) if out else None
    return x, brows


# ---------------------------------------------------------------- frictions
def frictions(P, ex, meta):
    """One-way extra costs on buys (c_buy) and sells (c_sell) per row: taxes and stamp duties."""
    d = pd.to_datetime(P["me"], unit="D")
    mm = meta.set_index("symbol")
    isin = P["symbol"].map(mm["isin"]).fillna("")
    mkt = P["symbol"].map(mm["market"]).fillna("")
    cb = np.zeros(len(P))
    cs = np.zeros(len(P))
    if ex == "LSE":
        aim = mkt.str.contains("AIM").values
        uk = isin.str.startswith("GB").values
        cb = np.where(uk & ~(aim & (d >= "2014-04-28").values), 0.005, 0.0)
    elif ex == "PA":
        fr = isin.str.startswith("FR").values & (P["mcap"].values >= 1.1e9)
        rate = np.select([d >= "2025-04-01", d >= "2017-01-01", d >= "2012-08-01"], [0.004, 0.003, 0.002], 0.0)
        cb = np.where(fr, rate, 0.0)
    elif ex == "MC":
        # Spanish FTT (Ley 5/2020) from 2021-01-16: 0.2% on buys of Spanish companies with market cap > EUR 1bn
        es = isin.str.startswith("ES").values & (P["mcap"].values >= 1.1e9)
        cb = np.where(es & (d >= "2021-01-16").values, 0.002, 0.0)
    elif ex == "SW":
        # Swiss securities transfer stamp (Umsatzabgabe), charged by a Swiss dealer per party: 0.075% each way
        # on Swiss (CH / LI ISIN) shares, 0.15% on foreign ones
        dom = isin.str[:2].isin(["CH", "LI"]).values
        cb = cs = np.where(dom, 0.00075, 0.0015)
    elif ex == "BR":
        # Belgian tax on stock-exchange transactions (TOB), both sides, for a Belgian-resident investor:
        # 0.17% to 2011, 0.22% 2012, 0.25% from 2012-08, 0.27% from 2016, 0.35% from 2018 (per-trade cap ignored)
        cb = cs = np.select([d >= "2018-01-01", d >= "2016-01-01", d >= "2012-08-01", d >= "2012-01-01"],
                            [0.0035, 0.0027, 0.0025, 0.0022], 0.0017)
    elif ex == "AT":
        # Greek sales tax on listed shares, seller: 0.15%, 0.2% (Law 3943/2011, from 2011-04 - month not
        # verified), 0.1% for sales settled from 2024-01-02 (Law 5073/2023)
        cs = np.select([d >= "2024-01-02", d >= "2011-04-01"], [0.001, 0.002], 0.0015)
    elif ex == "JK":
        cs = np.full(len(P), 0.001)            # Indonesian final tax on share sales 0.1% of proceeds
    elif ex == "JSE":
        cb = np.full(len(P), 0.0025)           # securities transfer tax 0.25% on buys (UST at the same rate to 2008-06)
    elif ex == "KAR":
        # capital value tax 0.01% on purchases of listed shares until 2020-04-19 (rate as in the PSX 2019 notice;
        # earlier rates not verified). The 0.01-0.02% advance tax to 2019-03 was creditable income tax: ignored.
        cb = np.where((d < "2020-04-19").values, 0.0001, 0.0)
    elif ex == "KLSE":
        # stamp duty on contract notes, each side: 0.1% (cap RM200), 0.15% 2022-01-01..2023-07-12, 0.1% from
        # 2023-07-13 (cap RM1000); caps ignored, so large trades are charged too much
        cb = cs = np.where(((d >= "2022-01-01") & (d < "2023-07-13")).values, 0.0015, 0.001)
    elif ex == "PSE":
        # stock transaction tax on sales: 0.5%, 0.6% from 2018-01-01 (TRAIN), 0.1% from 2025-07-01 (CMEPA)
        cs = np.select([d >= "2025-07-01", d >= "2018-01-01"], [0.001, 0.006], 0.005)
    elif ex in ("TW", "TWO"):
        cs = np.full(len(P), 0.003)            # securities transaction tax 0.3% on sells
    elif ex == "VN":
        cs = np.full(len(P), 0.001)            # 0.1% tax on the sale value (PIT for individuals, CIT for foreign funds)
    elif ex == "HK":
        rate = np.select([d >= "2023-11-17", d >= "2021-08-01"], [0.001, 0.0013], 0.001)
        cb = cs = rate
    elif ex in ("SHG", "SHE"):
        cs = np.select([d >= "2023-08-28", d >= "2008-09-19"], [0.0005, 0.001], 0.001)
    elif ex in ("KO", "KQ"):
        cs = np.select([d >= "2025-01-01", d >= "2024-01-01", d >= "2023-01-01", d >= "2021-01-01"],
                       [0.0015, 0.0018, 0.0020, 0.0023], 0.0025)
    return np.asarray(cb, float), np.asarray(cs, float)


FRICTION_ZH = {
    "LSE": "英国印花税:买入英国注册(GB ISIN)股票 0.5%,AIM 股票 2014-04-28 起免征",
    "PA": "法国金融交易税:买入市值约 10 亿欧元以上的法国公司 0.2%(2012-08 起)/0.3%(2017 起)/0.4%(2025-04 起)",
    "MC": "西班牙金融交易税:2021-01-16 起买入市值 10 亿欧元以上的西班牙公司(ES ISIN)0.2%",
    "SW": "瑞士证券转让印花税(Umsatzabgabe):瑞士券商代收,每边 0.075%(瑞士/列支敦士登 ISIN),外国股票每边 0.15%",
    "BR": "比利时交易所交易税(TOB,按比利时居民投资者计):买卖双边,2011 年前 0.17%、2012 年 0.22%、2012-08 起 0.25%、"
          "2016 起 0.27%、2018 起 0.35%(未计单笔上限)",
    "AS": "荷兰无交易印花税", "CO": "丹麦无交易印花税", "ST": "瑞典无交易印花税", "VI": "奥地利无交易印花税(2000 年已取消)",
    "V": "加拿大无交易印花税",
    "AT": "希腊上市股票出售税(卖方):0.15%,2011 年起 0.2%(Law 3943/2011,起始月份未核实,按 2011-04),2024-01-02 起 0.1%",
    "JK": "印尼股票出售终局税:卖出金额 0.1%",
    "JSE": "南非证券转让税 STT:买入 0.25%(2008-07 前为同税率的 UST)",
    "KAR": "巴基斯坦资本价值税 CVT:买入 0.01%(至 2020-04-19 取消;更早税率未核实);可抵扣所得税的预缴税未计",
    "KLSE": "马来西亚合约印花税:买卖双边 0.1%,2022-01-01 至 2023-07-12 为 0.15%(未计每张合约 RM200/RM1000 上限,大额交易多扣)",
    "PSE": "菲律宾股票交易税:卖出 0.5%,2018 起 0.6%(TRAIN),2025-07-01 起 0.1%(CMEPA)",
    "TW": "台湾证券交易税:卖出 0.3%", "TWO": "台湾证券交易税:卖出 0.3%",
    "VN": "越南股票转让税:卖出金额 0.1%",
    "BA": "阿根廷交易所股票交易无印花税/交易税(银行账户借贷税未计)", "BK": "泰国股票出售税 2022 年立法但无限期搁置,未计",
    "HE": "芬兰上市股票交易免转让税", "MX": "墨西哥无交易印花税", "OL": "挪威无交易印花税",
    "RO": "罗马尼亚无交易印花税(2023 起本国居民经券商预扣的资本利得税是所得税,未计)", "SA": "巴西股票交易无 IOF/印花税",
    "SN": "智利无交易印花税", "WAR": "波兰交易所交易免 PCC 民事交易税",
    "HK": "香港印花税:买卖双边各 0.1%(2021-08 至 2023-11 为 0.13%)",
    "SHG": "A 股印花税:卖出 0.1%(2023-08-28 起 0.05%)", "SHE": "A 股印花税:卖出 0.1%(2023-08-28 起 0.05%)",
    "KO": "韩国证券交易税:卖出约 0.15%-0.25%(按年份)", "KQ": "韩国证券交易税:卖出约 0.15%-0.25%(按年份)",
}


# ---------------------------------------------------------------- factors
MONTHLY_FF = {"Emerging"}   # Ken French publishes these regional factors monthly only (no _Daily files)


def load_monthly_factors(ff, cache, E):
    """Ken French monthly 5 factors + momentum (Emerging markets: no daily files). The window E[m] =
    (e0, e1] runs from the first trading day after month end m to the first one after the next month end,
    so it is matched to the calendar month after m (off by about a day at each end)."""
    frames = {}
    for kind in ("5_Factors", "MOM_Factor"):
        name = f"{ff}_{kind}"
        csv = cache / f"{name}.csv"
        if not csv.exists() or time.time() - csv.stat().st_mtime > 30 * 86400:
            try:
                r = requests.get(FF_URL + f"{name}_CSV.zip", timeout=120)
                if r.status_code == 200:
                    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
                        for n in zf.namelist():
                            (cache / Path(n).name).write_bytes(zf.read(n))
            except requests.RequestException:
                pass
        if not csv.exists():
            return None, f"could not download Ken French {name}"
        lines = csv.read_text(errors="ignore").splitlines()
        hdr = next(i for i, l_ in enumerate(lines) if l_.startswith(","))
        cols = [c.strip() for c in lines[hdr].split(",")]
        rows = []
        for l_ in lines[hdr + 1:]:
            if not re.match(r"^\s*\d{6}\s*,", l_):
                break                       # the annual block follows the monthly one
            rows.append([x.strip() for x in l_.split(",")])
        df = pd.DataFrame(rows, columns=["ym"] + cols[1:])
        for c in cols[1:]:
            df[c] = df[c].astype(float).where(lambda x: x > -99, np.nan) / 100
        frames[kind] = df
    f = frames["5_Factors"].merge(frames["MOM_Factor"], on="ym")
    mom = [c for c in frames["MOM_Factor"].columns if c != "ym"][0]
    f = f.rename(columns={mom: "MOM"}).set_index("ym")
    out = {}
    for m in E:
        d1 = dt.date(1970, 1, 1) + dt.timedelta(days=int(m) + 1)
        ym = f"{d1.year}{d1.month:02d}"
        if ym in f.index and f.loc[ym].notna().all():
            out[m] = {c: float(f.loc[ym, c]) for c in ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF", "MOM"]}
    return pd.DataFrame(out).T, f"Ken French {ff} 5 factors + momentum (monthly, USD; no daily set for {ff})"


def load_factors(ff, cache, E):
    """Ken French regional daily 5 factors + momentum compounded over the windows E[m] = (e0, e1]."""
    if not ff:
        return None, "no Ken French factor set for this market"
    cache.mkdir(parents=True, exist_ok=True)
    if ff in MONTHLY_FF:
        return load_monthly_factors(ff, cache, E)
    frames = {}
    for kind in ("5_Factors", "Mom_Factor"):
        name = f"{ff}_{kind}_Daily"
        csvs = list(cache.glob(f"{ff}_{kind.replace('Mom', 'MOM')}_Daily.csv")) + list(cache.glob(f"{name}.csv"))
        z = cache / f"{name}.zip"
        if not csvs or time.time() - csvs[0].stat().st_mtime > 30 * 86400:
            try:
                r = requests.get(FF_URL + f"{name}_CSV.zip", timeout=120)
                if r.status_code == 200:
                    z.write_bytes(r.content)
                    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
                        for n in zf.namelist():
                            (cache / Path(n).name).write_bytes(zf.read(n))
            except requests.RequestException:
                pass
            csvs = list(cache.glob(f"{ff}_{kind.replace('Mom', 'MOM')}_Daily.csv")) + list(cache.glob(f"{name}.csv"))
        if not csvs:
            return None, f"could not download Ken French {name}"
        lines = csvs[0].read_text(errors="ignore").splitlines()
        hdr = next(i for i, l_ in enumerate(lines) if l_.startswith(","))
        cols = [c.strip() for c in lines[hdr].split(",")]
        rows = [l_.split(",") for l_ in lines[hdr + 1:] if re.match(r"^\s*\d{8}", l_)]
        df = pd.DataFrame(rows, columns=["date"] + cols[1:])
        df["d"] = [saq.day(f"{x.strip()[:4]}-{x.strip()[4:6]}-{x.strip()[6:8]}") for x in df["date"]]
        for c in cols[1:]:
            df[c] = df[c].astype(float) / 100
        frames[kind] = df.drop(columns="date")
    f = frames["5_Factors"].merge(frames["Mom_Factor"], on="d")
    mom = [c for c in frames["Mom_Factor"].columns if c != "d"][0]
    f = f.rename(columns={mom: "MOM"}).sort_values("d")
    last = int(f["d"].max())
    d_ = f["d"].values
    out = {}
    for m, (e0, e1) in E.items():
        if e1 > last:
            continue
        lo, hi = np.searchsorted(d_, e0, side="right"), np.searchsorted(d_, e1, side="right")
        if hi > lo:
            x = f.iloc[lo:hi]
            out[m] = {c: float(np.prod(1 + x[c]) - 1) for c in ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF", "MOM"]}
    return pd.DataFrame(out).T, f"Ken French {ff} 5 factors + momentum (daily, USD)"


# ---------------------------------------------------------------- run
def prepare(P0, meta, bench, ex):
    """Cleaned panel (all sizes) with monthly returns, ratings on the >= $50m universe, buckets, costs."""
    me_all = np.array(sorted(P0["me"].unique()))
    true_me = me_all[[(dt.date(1970, 1, 1) + dt.timedelta(days=int(x) + 1)).day == 1 for x in me_all]]
    entry = {}
    for m in true_me:
        j = np.searchsorted(bench[0], m, side="right")
        entry[m] = bench[0][j] if 0 < j < len(bench[0]) else None     # none before the benchmark starts
    E = {m: (entry[m], entry[n]) for m, n in zip(true_me[:-1], true_me[1:])
         if entry[n] is not None and entry[m] is not None}
    # a renamed ticker can carry the same history under two symbols (Erytech ERYP / PHAXIAM PHXM), and
    # old lines without ISIN repeat listed companies (E.ON EOAA / EOAN.XETRA, BCE-PO / BCE.TO): one line
    # per ISIN and month, then per normalised company name and month (the most traded); share classes
    # are merged by issuer (LEI) in clean_panel
    mm0 = meta.set_index("symbol")
    isin = P0["symbol"].map(mm0["isin"]).fillna("")
    nn = P0["symbol"].map(mm0["name"]).fillna("").map(norm_name)
    P0 = P0.assign(_isin=isin, _nn=nn).sort_values(["adv", "symbol"], ascending=[False, True], kind="mergesort")
    dup = ((P0["_isin"] != "") & P0.duplicated(["me", "_isin"])) | ((P0["_nn"] != "") & P0.duplicated(["me", "_nn"]))
    pre = [{"rule": "same ISIN or company name under two symbols (renamed ticker, old line), less traded", "rows": int(dup.sum()),
            "rows_ge_50m": int((dup & (P0["mcap"] >= saq.MIN_MCAP)).sum()), "symbols": int(P0.loc[dup, "symbol"].nunique()),
            "examples": " ".join(P0.loc[dup, "symbol"].drop_duplicates().head(10))}]
    P0 = P0[~dup].drop(columns=["_isin", "_nn"]).sort_values(["me", "symbol"]).reset_index(drop=True)
    # share-count scale errors (KSB3.XETRA: 98x): the market cap on the last price date vs EODHD's own
    # Highlights.MarketCapitalization (listing currency, pence-quoted lines in pounds); a symbol off by
    # more than 5x is dropped entirely (it would sit in the wrong size bucket every month)
    mm_ = meta.set_index("symbol")
    last = P0.sort_values("me").groupby("symbol").tail(1)
    last = last[last["me"] >= P0["me"].max() - 10]
    cur = last["symbol"].map(mm_["currency"]).fillna(CTX["cur"])
    hl = last["symbol"].map(mm_["hl_mcap"]).astype(float)
    hl_usd = np.array([h * usd_per(SUB_UNITS.get(c, (c, 1))[0], [d])[0] for h, c, d in zip(hl, cur, last["me"])])
    ratio = last["mcap"].values / hl_usd
    bad = set(last["symbol"][(ratio > 5) | (ratio < 0.2)])
    m_bad = P0["symbol"].isin(bad)
    pre.append({"rule": "market cap > 5x off EODHD Highlights.MarketCapitalization on the last date (share-count "
                        "scale error), whole symbol", "rows": int(m_bad.sum()),
                "rows_ge_50m": int((m_bad & (P0["mcap"] >= saq.MIN_MCAP)).sum()), "symbols": len(bad),
                "examples": " ".join(sorted(bad, key=lambda s_: -float(np.nan_to_num(last.set_index("symbol")["mcap"].get(s_, 0))))[:10])})
    P0 = P0[~m_bad].reset_index(drop=True)
    # share-count basis breaks at splits: s = market cap / adjusted close is proportional to the share
    # count on today's basis, so it should not move at a split. Where the vendor restated prices but
    # not share counts (or the reverse: Canopy WEED.TO before its 2023 1:10 consolidation at ~9x), the
    # median s in the 12 months after a split month (close / adjusted close moves by > 1.5x) differs from
    # the 12 months before by > 3x: the history is cut there into segments, the segment confirmed by
    # Highlights on the last date (else the longest) is kept and the rows beyond the cuts are dropped.
    # Only split months can cut, so genuine share issuance (Lloyds 2009) is left alone.
    ok_last = set(last["symbol"][(ratio >= 0.5) & (ratio <= 2)])
    P0 = P0.sort_values(["symbol", "me"]).reset_index(drop=True)
    sh_ = (P0["mcap"] / P0["adj"]).values
    cr_ = (P0["close"] / P0["adj"]).values
    drop_idx = []
    for sym_, idx in P0.groupby("symbol").indices.items():
        x, c = sh_[idx], cr_[idx]
        if np.isfinite(x).sum() < 2:
            continue
        with np.errstate(all="ignore"):
            split = np.flatnonzero(np.abs(np.log(c[1:] / c[:-1])) > math.log(1.5)) + 1
        cut = []
        for t in split:
            b, a_ = np.nanmedian(x[max(t - 12, 0):t]), np.nanmedian(x[t:t + 12])
            if np.isfinite(a_ / b) and (a_ / b > 3 or a_ / b < 1 / 3):
                cut.append(t)
        if not cut:
            continue
        cut = np.array(sorted(set(cut)))
        seg = np.searchsorted(cut, np.arange(len(x)), side="right")
        anchor = seg.max() if sym_ in ok_last else int(np.argmax(np.bincount(seg)))
        drop_idx += list(idx[seg != anchor])
    m_seg = np.zeros(len(P0), bool)
    m_seg[drop_idx] = True
    pre.append({"rule": "share-count basis break at a split (> 3x): rows beyond it from the confirmed / longest segment",
                "rows": int(m_seg.sum()), "rows_ge_50m": int((m_seg & (P0["mcap"] >= saq.MIN_MCAP)).sum()),
                "symbols": int(P0.loc[m_seg, "symbol"].nunique()),
                "examples": " ".join(P0.loc[m_seg].sort_values("mcap", ascending=False)["symbol"].drop_duplicates().head(10))})
    m_big = ~m_seg & (P0["mcap"] > MAX_MCAP_USD)
    pre.append({"rule": f"market cap > ${MAX_MCAP_USD / 1e12:g}tn (no listing here is that large)", "rows": int(m_big.sum()),
                "rows_ge_50m": int(m_big.sum()), "symbols": int(P0.loc[m_big, "symbol"].nunique()),
                "examples": " ".join(P0.loc[m_big, "symbol"].drop_duplicates().head(10))})
    P0 = P0[~m_seg & ~m_big].reset_index(drop=True)
    # overstated market caps without a split (Capita CPI.LSE 2005-2018 at ~15x): turnover (dollar volume /
    # market cap) below a tenth of the month's median among stocks of $1bn+; rows of $1bn+ only
    turn = P0["adv"] / P0["mcap"]
    big = P0["mcap"] >= 1e9
    med_t = turn.where(big).groupby(P0["me"]).transform("median")
    m_turn = big & (turn < med_t / 10)
    pre.append({"rule": "turnover < 1/10 of the month's median among $1bn+ stocks (market cap likely overstated)",
                "rows": int(m_turn.sum()), "rows_ge_50m": int(m_turn.sum()), "symbols": int(P0.loc[m_turn, "symbol"].nunique()),
                "examples": " ".join(P0.loc[m_turn].sort_values("mcap", ascending=False)["symbol"].drop_duplicates().head(10))})
    P0 = P0[~m_turn].reset_index(drop=True)
    P, cl = saq.clean_panel(P0, meta, None, usd_only=False, min_close=MIN_CLOSE_USD)
    cl[0]["rule"] = "panel rows (universe stocks with statements and prices, 2004-09 on)"
    cl = cl[:1] + pre + cl[1:]
    e1 = P["me"].map({m: v[1] for m, v in E.items()})
    ended = P["end_day"] > 0
    rest = np.where(ended, saq.series_at(bench, e1.fillna(0)) / saq.series_at(bench, P["end_day"].clip(lower=0)), 1.0)
    P["ret"] = np.where(e1.notna(), P["g_stock"] * rest - 1, np.nan)
    P["ret_h"] = np.where(e1.notna(), P["g_stock"] * np.where(P["distress_end"], 0.7, 1.0) * rest - 1, np.nan)
    P = P.sort_values(["symbol", "me"])
    P["mcap3"] = P.groupby("symbol")["mcap"].transform(lambda x: x.rolling(3, min_periods=3).mean())
    P["bucket"] = saq.bucket_of(P["mcap"].values)
    P["c_rate"] = P["bucket"].map(saq.COST).fillna(saq.COST["micro"]).astype(float)
    P["c_buy"], P["c_sell"] = frictions(P, ex, meta)
    P = P.reset_index(drop=True)
    R = saq.build_ratings(P)
    R["score"], R["pct"], R["rating"] = saq.rate(R, saq.GN)
    R["liquid"] = R["adv"] >= R["bucket"].map(saq.LIQ).astype(float)
    for b in saq.BUCKETS:
        R[b] = (R["bucket"] == b) & R["liquid"]
    R["reit"] = R["industry"].fillna("").str.contains("REIT")
    R["ap"] = (R["mcap3"] >= 500e6) & R["liquid"] & ~R["reit"]
    R["all"] = R["liquid"]
    R["ym"] = pd.to_datetime(R["me"], unit="D").dt.strftime("%Y-%m")
    P["ym"] = pd.to_datetime(P["me"], unit="D").dt.strftime("%Y-%m")
    bm = {m: float(saq.series_at(bench, v[1]) / saq.series_at(bench, v[0]) - 1) for m, v in E.items()}
    return P, R, cl, E, bm


def to_usd(r, E, cur):
    """Monthly local returns -> USD returns over the same windows."""
    out = {}
    for m, v in r.items():
        if m in E:
            f0, f1 = usd_per(cur, [E[m][0]])[0], usd_per(cur, [E[m][1]])[0]
            out[m] = (1 + v) * f1 / f0 - 1
    return pd.Series(out)


def evaluate(out, ew_net, bm, F, mlist, cur, E):
    o = out.loc[[m for m in mlist if m in out.index]]
    if len(o) < 12:
        return {}
    bmv = np.array([bm[m] for m in o.index])
    s_net = saq.stats(o["net"].values, bmv, ew_net.reindex(o.index).values if ew_net is not None else None,
                      o["turnover"].values)
    s_gr = saq.stats(o["gross"].values, bmv)
    res = {"months": s_net["months"], "cagr_gross": s_gr["cagr"], "cagr_net": s_net["cagr"],
           "bench_cagr": s_net["spy_cagr"], "exc_bench": s_net["exc_spy"],
           "bucket_ew_cagr": s_net.get("bucket_ew_cagr"), "exc_bucket_ew": s_net.get("exc_bucket"),
           "vol": s_net["vol"], "mdd": s_net["mdd"], "beta": s_net["beta"], "hit_vs_bench": s_net["hit_vs_spy"],
           "turnover_yr": s_net.get("turnover_yr"), "avg_names": float(o["n"].mean())}
    if F is not None:
        res.update(saq.ff_reg(to_usd(o["net"], E, cur), F))
    return res


def period_months(months, lo, hi):
    return [m for m in months if lo <= saq.ym_of(m) <= hi]


def drift_weights(W0, eng, months, bm):
    """Hold the rebalance weights W0 {rebalance me: {sym: w}} buy-and-hold until the next rebalance:
    monthly weights drift with each stock's return (benchmark return where a stock has none)."""
    W, cur = {}, None
    for m in months:
        if m in W0:
            cur = dict(W0[m]) if W0[m] else None
        elif cur:
            d = eng.d.get(prev_m, {})
            rets = {}
            for s in cur:
                x = d.get(s)
                r = x[0] if x is not None and np.isfinite(x[0]) else bm[prev_m]
                rets[s] = r
            gross = sum(cur[s] * rets[s] for s in cur)
            cur = {s: cur[s] * (1 + rets[s]) / (1 + gross) for s in cur}
        W[m] = cur
        prev_m = m
    return W


def buffett_holdings(B, rule, uni, how, rebal, exclude=()):
    W0, n = {}, {}
    for m in rebal:
        g = B[(B["me"] == m) & B[uni]]
        if rule.startswith("BENCH"):
            s = g if not exclude else g[~g["symbol"].isin(exclude)]
        else:
            s = sv.select(g, uni, "gc", rule, exclude)
        if len(s):
            w = sv.weights(s, how)
            W0[m] = dict(zip(s["symbol"], w))
        else:
            W0[m] = None
        n[m] = len(s)
    return W0, n


def run_market(a):
    ex = a.exchange
    cfg = mcfg(ex)
    CTX.update(cfg)
    t0 = time.time()
    scr = Path(a.scratch)
    parts_dir = scr / "markets" / ex
    out_dir = OUT_ROOT / ex
    # ---- completeness + download
    st = exchange_status(load_state()).get(ex)
    if not st or not is_complete(st):
        raise DataIncomplete(f"{ex}: backfill not complete ({st or 'no symbols in state.json'})")
    parts = list_parts(ex)
    fp = fingerprint(parts)
    if not parts["eod"][1] or not parts["fund"][1]:
        raise MarketSkipped(ex, fp, "no price or fundamentals parts in Storage")
    if not a.force and stored_fingerprint(ex) == fp and (out_dir / "summary_zh.md").exists():
        print(f"{ex}: results in {out_dir} are already built from these Storage parts (use --force to rerun)")
        return
    print(f"{ex}: downloading parts to {parts_dir}", flush=True)
    download(parts, parts_dir)
    # ---- meta / universe
    meta = stage_meta(a, parts_dir)
    univ = meta[meta["rule"] == ""]
    print(f"meta: {len(meta)} symbols, {len(univ)} in the universe, {time.time() - t0:.0f}s", flush=True)
    if len(univ) < MIN_UNIVERSE:
        raise MarketSkipped(ex, fp, f"only {len(univ)} common stocks with statements after the universe rules "
                                    f"(minimum {MIN_UNIVERSE})", symbols_in_storage=int(len(meta)),
                            symbols_in_universe=int(len(univ)))
    # ---- EODHD extras
    api = Eodhd(scr / "markets" / "_eodhd")
    bench, bench_sym = None, None
    for b in cfg["bench"]:
        x = api.eod(b)
        if x and len(x) > (100 if cfg["bench_pre"] else 500):      # a short ETF series is fine with a splice
            bench, bench_sym = series(x), b
            if cfg["bench_cap"]:
                # the vendor caps the value (MERV.INDX sits at 999999.9999 from 2023-12-12): cut it there
                k = np.flatnonzero(bench[1] >= cfg["bench_cap"])
                if len(k):
                    bench = (bench[0][:k[0]], bench[1][:k[0]])
            break
    if bench is None:
        raise DataIncomplete(f"{ex}: no benchmark series from EODHD (tried {cfg['bench']})")
    bench_spliced = None
    if cfg["bench_pre"]:
        # a price index fills the history before a late-starting ETF and, if the ETF series stops (FMETF.PSE
        # ends 2026-10-09 on EODHD), the months after it
        x = api.eod(cfg["bench_pre"])
        if x:
            pd_, pv = series(x, "close")
            notes = []
            k = pd_ < bench[0][0]
            if bench[0][0] > saq.day("2004-09-30") and k.any():
                scale = bench[1][0] / float(saq.series_at((pd_, pv), bench[0][0]))
                bench = (np.r_[pd_[k], bench[0]], np.r_[pv[k] * scale, bench[1]])
                notes.append(f"before {saq.dstr(bench[0][k.sum()])}")
            k = pd_ > bench[0][-1]
            if pd_[-1] > bench[0][-1] + 10 and k.any():
                scale = bench[1][-1] / float(saq.series_at((pd_, pv), bench[0][-1]))
                notes.append(f"after {saq.dstr(bench[0][-1])}")
                bench = (np.r_[bench[0], pd_[k]], np.r_[bench[1], pv[k] * scale])
            if notes:
                bench_spliced = f"{cfg['bench_pre']} (price index) " + " and ".join(notes)
    ten = None
    if cfg["bond"]:
        x = api.eod(cfg["bond"])
        if x:
            ten = series(x, "close")
    CTX["ten"] = ten
    curs = set(univ["currency"]) | {c for s in univ["stmt_curs"] for c in s.split(",") if c} | {cfg["cur"]}
    curs = {SUB_UNITS.get(c, (c, 1))[0] for c in curs if c} - {"USD"}
    curs = {("EUR" if c in LEGACY else c) for c in curs}
    fx_missing = []
    for c in sorted(curs):
        # 1 / USDXXX first: EODHD's XXXUSD quotes are rounded to 4 decimals (IDRUSD 0.0001 flat to 2013,
        # KRWUSD jumping between 0.0008 and 0.0009) or scaled (VNDUSD is per 10,000 VND, THBUSD starts 2016)
        x = api.eod(f"USD{c}.FOREX", max_age_days=7)
        if x:
            d_, v_ = series(x, "close")
            FX[c] = (d_, 1.0 / v_)
            continue
        x = api.eod(f"{c}USD.FOREX", max_age_days=7)
        if x:
            FX[c] = series(x, "close")
        else:
            fx_missing.append(c)
    fx_note = None
    if cfg["fx_ccl"] and cfg["cur"] in FX:
        # capital controls (Argentina 2011-15, 2019-25): the official rate overstates what a peso is worth to a
        # foreign investor by up to ~3x; the implied "contado con liqui" rate from a local share and its ADR
        # (GGAL.BA x 10 / GGAL.US) is what the local share prices embed. 5-day median against stale quotes;
        # the official rate where the pair has no quote.
        loc, adr, ratio = cfg["fx_ccl"]
        xa, xb = api.eod(loc), api.eod(adr)
        if xa and xb:
            da, va = series(xa, "close")
            db, vb = series(xb, "close")
            d_ = np.intersect1d(da, db)
            ccl = pd.Series(va[np.searchsorted(da, d_)] * ratio / vb[np.searchsorted(db, d_)]).rolling(
                5, min_periods=1).median().values
            od, ov = FX[cfg["cur"]]
            k = (od < d_[0]) | (od > d_[-1])
            dd = np.r_[od[k], d_]
            vv = np.r_[ov[k], 1.0 / ccl]
            o = np.argsort(dd, kind="mergesort")
            FX[cfg["cur"]] = (dd[o], vv[o])
            fx_note = f"{cfg['cur']}: implied CCL rate {loc} x {ratio} / {adr} instead of the official rate"
    if cfg["bench_post_usd"] and bench[0][-1] < max(v[0][-1] for v in FX.values()) - 10:
        # the local index stops (MERV.INDX capped): continue with a USD-listed country ETF converted at the
        # (CCL) rate, scaled to the last local value
        x = api.eod(cfg["bench_post_usd"])
        if x:
            ud, uv = series(x)
            k = ud > bench[0][-1]
            if k.any():
                loc_v = uv / usd_per(cfg["cur"], ud)
                scale = bench[1][-1] / float(saq.series_at((ud, loc_v), bench[0][-1]))
                post = f"{cfg['bench_post_usd']} (USD, converted to {cfg['cur']}) after {saq.dstr(bench[0][-1])}"
                bench = (np.r_[bench[0], ud[k]], np.r_[bench[1], loc_v[k] * scale])
                bench_spliced = f"{bench_spliced}; {post}" if bench_spliced else post
    print(f"EODHD: benchmark {bench_sym}, 10y {cfg['bond'] if ten is not None else 'missing'}, FX {len(FX)} "
          f"currencies (missing {fx_missing}), {api.credits} credits", flush=True)
    # ---- panel
    keep = dict(zip(univ["symbol"], univ["part"]))
    saq.PRICES.clear()
    saq.PRICES.update(sb.load_prices(parts_dir / "eod", set(keep)))
    keep = {s: p for s, p in keep.items() if s in saq.PRICES}
    saq.SPY = bench
    last_px = int(max(v[0][-1] for v in saq.PRICES.values()))
    last_px = min(last_px, int(bench[0][-1]))
    me = saq.month_ends(last_px)
    if me[-1] < last_px:
        me = np.r_[me, last_px]
    j = np.searchsorted(bench[0], me, side="right")
    saq.CFG.update(me=me, entry=np.where((j > 0) & (j < len(bench[0])), bench[0][np.minimum(j, len(bench[0]) - 1)], 10 ** 7),
                   first_row=saq.day("2004-09-30"), scratch=scr / "markets" / "_nofmp", fx=fx_fn,
                   lag_q=cfg["lag_q"], lag_y=cfg["lag_y"])
    saq.AVAIL = avail_conservative
    # Buffett rebalance month: dominant fiscal year end + 4 months (December -> April)
    mon = {m: i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                           "September", "October", "November", "December"])}
    fye = univ["fye"].map(mon).dropna()
    dom = int(fye.mode().iloc[0]) if len(fye) else 12
    rb_month = (dom + 4 - 1) % 12 + 1
    CTX["rebal_month"] = rb_month
    CTX["rebal_days"] = [int(x) for x in me if (dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).month == rb_month
                         and (dt.date(1970, 1, 1) + dt.timedelta(days=int(x) + 1)).day == 1]
    CTX["live_day"] = int(me[-1])
    CTX["keep"] = keep
    files = sorted(glob.glob(str(parts_dir / "fund" / "*.parquet")))
    files = [f for f in files if Path(f).name in set(keep.values())]
    res, brows = [], []
    with Pool(a.workers) as p:
        for n_, (x, b) in enumerate(p.imap_unordered(panel_part, files), 1):
            if x is not None:
                res.append(x)
            brows += b
            if n_ % 10 == 0:
                print(f"  panel {n_}/{len(files)} parts, {sum(len(r) for r in res)} rows, {time.time() - t0:.0f}s",
                      flush=True)
    if not res:
        raise MarketSkipped(ex, fp, "empty panel (no universe stock has enough prices and statements)",
                            symbols_in_storage=int(len(meta)), symbols_in_universe=int(len(univ)))
    # imap_unordered returns the parts in a random order: sort, so that ties in the "most traded line"
    # rules below resolve the same way every run (CO 2026-12: SYDB / ALSYDB flipped between runs)
    P0 = pd.concat(res, ignore_index=True).sort_values(["symbol", "me"], kind="mergesort").reset_index(drop=True)
    B0 = pd.DataFrame(brows)
    if len(B0):
        B0 = B0.sort_values(["symbol", "me"], kind="mergesort").reset_index(drop=True)
    print(f"panel: {len(P0)} rows, {P0['symbol'].nunique()} symbols; Buffett rows {len(B0)}, {time.time() - t0:.0f}s",
          flush=True)
    # issuer share classes priced on each date (Buffett S0 "one share class")
    ncls = P0.groupby(["me", "cik"])["symbol"].transform("nunique")
    P0["n_classes"] = ncls
    meta_c = meta.rename(columns={"is_delisted": "is_delisted"})
    P, R, cl, E, bm = prepare(P0, meta_c, bench, ex)
    r12 = R[R["ym"] >= "2012-01"]
    rated12 = len(r12) / max(r12["me"].nunique(), 1)
    if rated12 < MIN_RATED:
        raise MarketSkipped(ex, fp, f"only {rated12:.1f} rated stocks a month in 2012+ (>= $50m after cleaning; "
                                    f"minimum {MIN_RATED}: Strong Buy / Strong Sell would hold 1-2 names)",
                            symbols_in_storage=int(len(meta)), symbols_in_universe=int(len(univ)),
                            rated_per_month_2012=round(rated12, 1))
    cl = [{"stage": "panel", **c} for c in cl]
    rule_counts = meta["rule"].replace("", "kept").value_counts()
    cl = [{"stage": "universe", "rule": k, "symbols": int(v)} for k, v in rule_counts.items()] + cl
    months = [m for m in sorted(E) if saq.ym_of(m) >= saq.RATE_START]
    eng = saq.Engine(P, bm, months)
    F, ff_note = load_factors(cfg["ff"], scr / "markets" / "_ff", E)
    print(f"prepared: {len(R)} rated rows, {len(months)} months, factors: {ff_note}, {time.time() - t0:.0f}s",
          flush=True)

    # ---- boom model strategies
    rows, runs, H = [], {}, {}
    for u in saq.UNIVS:
        for k in BOOM_KINDS:
            if k in ("AP", "APb"):
                W, _ = saq.holdings_ap(R, u, months, max_hold=12 if k == "AP" else None)
            else:
                W = saq.holdings_simple(R, u, k)
            H[(u, k)] = W
            runs[(u, k)] = eng.run(W)
    for (u, k), (out, _) in runs.items():
        out = out.set_index("me")
        ew_net = runs[(u, "EW")][0].set_index("me")["net"]
        for pn, lo, hi in PERIODS:
            s_ = evaluate(out, ew_net, bm, F, period_months(months, lo, hi), cfg["cur"], E)
            if s_:
                rows.append({"model": "boom", "universe": u, "strategy": k, "variant": "base", "period": pn, **s_})
    m12 = period_months(months, "2012-01", "2099")
    loo = []
    for u in saq.UNIVS:
        for k in ["SB", "top20", "AP"]:
            W = H[(u, k)]
            _, contrib = eng.run({m: W[m] for m in m12 if m in W})
            top = [s for s, _ in sorted(contrib.items(), key=lambda x: -x[1])[:5]]
            W2 = saq.holdings_ap(R, u, months, exclude=set(top))[0] if k == "AP" else \
                saq.holdings_simple(R, u, k, exclude=set(top))
            o2 = eng.run(W2)[0].set_index("me")
            ew_net = runs[(u, "EW")][0].set_index("me")["net"]
            s_ = evaluate(o2, ew_net, bm, F, m12, cfg["cur"], E)
            tot = sum(contrib.values())
            if s_:
                rows.append({"model": "boom", "universe": u, "strategy": k, "variant": "ex_top5", "period": PERIODS[0][0],
                             "top5": " ".join(top), "top5_share_of_excess": sum(contrib[s] for s in top) / tot
                             if tot > 0 else np.nan, **s_})
    print(f"boom backtest done, {time.time() - t0:.0f}s", flush=True)

    # ---- Buffett model
    keyset = set(zip(P["symbol"], P["me"]))
    brow_n = len(B0)
    B = B0[[(s, m) in keyset for s, m in zip(B0["symbol"], B0["me"])]].copy() if len(B0) else B0
    Bt = B[~B["live"]].copy() if len(B) else B
    rebal = [m for m in sorted(CTX["rebal_days"]) if m in E]
    buff_rows, bstat = [], {}
    if len(Bt):
        # universes from every cleaned stock at the rebalance date (scored or not)
        U = P[P["me"].isin(rebal)][["symbol", "me", "mcap", "adv", "n_classes", "sector", "industry", "name"]].copy()
        U = U.merge(Bt.drop(columns=["market_cap", "adv_usd"]), on=["symbol", "me"], how="left")
        U["market_cap"], U["adv_usd"] = U["mcap"], U["adv"]
        U["year"] = [(dt.date(1970, 1, 1) + dt.timedelta(days=int(x))).year for x in U["me"]]
        U["status"] = U["status"].fillna("not_scored")
        U["branch"] = U["branch"].fillna("")
        U["floor"] = U["mcap"] >= 100e6 / (1 + sb.DEFLATE) ** (2025 - U["year"])
        U["rk"] = U.groupby("me")["mcap"].rank(ascending=False, method="first")
        U["topn"] = U["rk"] <= cfg["large_n"]
        bvars = [("S0", "floor", "ew"), ("S3_q7_v0.5", "topn", "cw"), ("S3_q7_v0.5", "topn", "cw5"),
                 ("S3_q7_v0.5", "topn", "ew"), ("S5", "topn", "cw"), ("BENCH", "topn", "cw"),
                 ("BENCH", "topn", "ew"), ("BENCH", "floor", "ew")]
        ew_ref = {}
        for rule, uni, how in bvars:
            W0, nn = buffett_holdings(U, rule, uni, how, rebal)
            W = drift_weights(W0, eng, months, bm)
            out = eng.run(W)[0].set_index("me")
            key = f"{rule}|{uni}|{how}"
            bstat[key] = {"W0": W0, "n": nn, "out": out}
            if rule == "BENCH" and how == "ew":
                ew_ref[uni] = out["net"]
        for key, v in bstat.items():
            rule, uni, how = key.split("|")
            for pn, lo, hi in PERIODS:
                s_ = evaluate(v["out"], ew_ref.get(uni), bm, F, period_months(months, lo, hi), cfg["cur"], E)
                if s_:
                    ny = [v["n"][m] for m in rebal if lo <= saq.ym_of(m) <= hi]
                    s_["avg_names"] = float(np.mean(ny)) if ny else np.nan
                    buff_rows.append({"model": "buffett", "universe": uni, "strategy": rule, "variant": how,
                                      "period": pn, **s_})
        for rule, uni, how in [("S0", "floor", "ew"), ("S3_q7_v0.5", "topn", "cw"), ("S3_q7_v0.5", "topn", "cw5")]:
            v = bstat[f"{rule}|{uni}|{how}"]
            W = drift_weights(v["W0"], eng, months, bm)
            _, contrib = eng.run({m: W[m] for m in m12 if m in W and W[m]})
            top = [s for s, _ in sorted(contrib.items(), key=lambda x: -x[1])[:5]]
            W0b, _ = buffett_holdings(U, rule, uni, how, rebal, exclude=set(top))
            o2 = eng.run(drift_weights(W0b, eng, months, bm))[0].set_index("me")
            s_ = evaluate(o2, ew_ref.get(uni), bm, F, m12, cfg["cur"], E)
            tot = sum(contrib.values())
            if s_:
                buff_rows.append({"model": "buffett", "universe": uni, "strategy": rule, "variant": how + "|ex_top5",
                                  "period": PERIODS[0][0], "top5": " ".join(top),
                                  "top5_share_of_excess": sum(contrib[s] for s in top) / tot if tot > 0 else np.nan, **s_})
    print(f"Buffett backtest done, {time.time() - t0:.0f}s", flush=True)

    # ---- outputs
    out_dir.mkdir(parents=True, exist_ok=True)
    RES = pd.DataFrame(rows + buff_rows)
    RES.to_csv(out_dir / "backtest.csv", index=False, float_format="%.6g")
    pd.DataFrame(cl).to_csv(out_dir / "cleaning.csv", index=False)
    live = live_ranking(R, meta, parts_dir, a, keep)
    live.to_csv(out_dir / "live_ranking.csv", index=False, float_format="%.6g")
    bl = buffett_live(B, P, meta, cfg)
    bl.to_csv(out_dir / "buffett_live.csv", index=False, float_format="%.6g")
    R12 = R[R["ym"] >= "2012-01"]
    cov = {}
    for b in list(saq.BUCKETS) + ["all"]:
        x = R12[R12[b]]
        if len(x):
            cov[b] = {"stock_months": int(len(x)), "avg_names": round(len(x) / max(x["me"].nunique(), 1), 1),
                      **{g: round(float(x["has_" + g].mean()), 3) for g in saq.GN},
                      **{c: round(float(x[c].notna().mean()), 3) for c in ["r_sue", "r_beats", "r_ear"]}}
    px_first = dt.date(1970, 1, 1) + dt.timedelta(days=int(min(v[0][0] for v in saq.PRICES.values())))
    st_dates = [k for k in meta["fetched_at"].dropna()]
    n_sym_delisted_px = sum(1 for v in saq.PRICES.values() if v[0][-1] < last_px - 30)
    meta_out = {
        "exchange": ex, "market": cfg.get("name", ex), "run_date": dt.date.today().isoformat(), "git_sha": git_sha(),
        "script": "scripts/market_models.py", "data_fingerprint": fp,
        "storage_parts": {"eod": len(parts["eod"][1]), "fund": len(parts["fund"][1])},
        "symbols_in_storage": int(len(meta)), "symbols_in_universe": int(len(univ)),
        "symbols_priced_in_universe": int(len(keep)),
        "symbols_with_prices_ending_early": int(n_sym_delisted_px),
        "price_date_first": str(px_first), "price_date_last": saq.dstr(last_px),
        "fundamentals_fetched": [min(st_dates), max(st_dates)] if st_dates else None,
        "panel_rows": int(len(P0)), "clean_panel_rows": int(len(P)), "rated_rows": int(len(R)),
        "rating_months": len(months), "first_rating_month": saq.ym_of(months[0]) if months else None,
        "last_return_month": saq.ym_of(months[-1]) if months else None,
        "live_rating_date": saq.dstr(R["me"].max()), "live_rated": int((R["me"] == R["me"].max()).sum()),
        "rated_per_month_2012": round(len(R12) / max(R12["me"].nunique(), 1), 1),
        "buffett_rows": int(brow_n), "buffett_scored_ok_live": int((bl["status"] == "ok").sum()) if len(bl) else 0,
        "buffett_rebalance_month": rb_month, "buffett_large_n": cfg["large_n"],
        "benchmark": bench_sym, "benchmark_name": cfg["bench_name"], "benchmark_spliced": bench_spliced, "ten_year": cfg["bond"] if ten is not None else None,
        "ten_year_first": saq.dstr(ten[0][0]) if ten is not None else None,
        "fx_currencies": sorted(FX), "fx_missing": fx_missing, "fx_note": fx_note, "factors": ff_note,
        "lags_days": {"interim": cfg["lag_q"], "annual": cfg["lag_y"]}, "eodhd_credits_this_run": api.credits,
        "coverage_2012": cov, "n_variants": int(len([r for r in rows if r["period"] == PERIODS[0][0]
                                                    and r["variant"] == "base" and r["strategy"] not in ("EW", "CW")])
                                                + len([r for r in buff_rows if r["period"] == PERIODS[0][0]
                                                       and "ex_top5" not in r["variant"]
                                                       and r["strategy"] != "BENCH"])),
        "runtime_s": round(time.time() - t0),
    }
    write_summary(out_dir, meta_out, RES, live, bl, cl, cfg)
    (out_dir / "meta.json").write_text(json.dumps(meta_out, indent=1, ensure_ascii=False, default=str) + "\n")
    write_readme()
    print(f"{ex}: done in {time.time() - t0:.0f}s -> {out_dir}", flush=True)


def live_ranking(R, meta, parts_dir, a, keep):
    last = R["me"].max()
    L = R[R["me"] == last].copy()
    prev = sorted(R["me"].unique())[-3:-1]
    sb_prev = [set(R.loc[(R["me"] == m) & (R["rating"] == 4), "symbol"]) for m in prev]
    files = sorted(glob.glob(str(parts_dir / "fund" / "*.parquet")))
    want = set(L["symbol"])
    with Pool(a.workers) as p:
        T = pd.DataFrame([r for part in p.imap_unordered(saq.trend_part, [(x, want) for x in files]) for r in part])
    if len(T):
        T = T.drop_duplicates("symbol")
        L = L.merge(T, on="symbol", how="left")
    L["rating"] = [saq.RATINGS[int(x)] for x in L["rating"]]
    L["ap_eligible"] = L["ap"] & (L["rating"] == "Strong Buy") & L["symbol"].isin(sb_prev[0] if sb_prev else set()) \
        & L["symbol"].isin(sb_prev[1] if len(sb_prev) > 1 else set())
    for g in saq.GN:
        L[g[:4] + "_grade"] = [saq.letter(x) for x in L["G_" + g]]
    mm = meta.set_index("symbol")
    L["isin"] = L["symbol"].map(mm["isin"])
    L["listing_currency"] = L["symbol"].map(mm["currency"])
    L["segment"] = L["symbol"].map(mm["market"])
    L["rating_date"] = saq.dstr(last)
    L["mcap_usd"] = L["mcap"]
    L["close_usd"] = L["close"]
    L["adv_usd"] = L["adv"]
    cols = ["rating_date", "symbol", "name", "isin", "segment", "listing_currency", "sector", "industry", "bucket",
            "mcap_usd", "close_usd", "adv_usd", "liquid", "ap", "ap_eligible", "score", "pct", "rating"] \
        + [g[:4] + "_grade" for g in saq.GN] + ["G_" + g for g in saq.GN] + ["has_revisions"] \
        + [c for c in ["fy1_eps_est", "fy1_n_analysts", "fy1_up30", "fy1_down30", "fy1_chg30", "fy1_chg90"] if c in L]
    return L.sort_values("score", ascending=False)[cols]


def buffett_live(B, P, meta, cfg):
    if not len(B):
        return pd.DataFrame(columns=["symbol", "status"])
    L = B[B["live"]].copy()
    last = P["me"].max()
    x = P[P["me"] == last][["symbol", "mcap", "name", "sector", "industry", "n_classes"]]
    L = L.merge(x, on="symbol", how="inner")
    L["rank_mcap"] = L["mcap"].rank(ascending=False)
    allp = P[P["me"] == last]
    L["in_topn"] = L["mcap"] >= (allp["mcap"].nlargest(cfg["large_n"]).min() if len(allp) else np.inf)
    dfl = (1 + sb.DEFLATE) ** (2025 - L["year"])
    gc = L["branch"].isin(["general", "cyclical"]) & (L["status"] == "ok")
    q, v = L["quality_score"].astype(float), L["value_score"].astype(float)
    L["S0_pass"] = gc & (q >= 7) & (L["vol_1y"] <= 0.40) & (L["adv_usd"] >= 1e5 / dfl) & (L["adv_usd"] <= 10e6 / dfl) \
        & (L["n_classes"] == 1) & (L["market_cap"] >= 100e6 / dfl)
    L["large_q7_v05_pass"] = gc & L["in_topn"] & (q >= 7) & (v >= 0.5)
    L["isin"] = L["symbol"].map(meta.set_index("symbol")["isin"])
    L["rating_date"] = [saq.dstr(m) for m in L["me"]]
    cols = ["rating_date", "symbol", "name", "isin", "sector", "industry", "branch", "status", "market_cap",
            "adv_usd", "vol_1y", "quality_score", "value_score", "total_score", "quality_passed", "expected_return",
            "owner_yield", "median_op_margin", "median_rotic", "ten_year_yield", "stmt_currency", "latest_fy",
            "in_topn", "S0_pass", "large_q7_v05_pass"]
    return L.sort_values(["total_score", "market_cap"], ascending=False)[cols]


# ---------------------------------------------------------------- reports
def pc(x, nd=1, sign=False):
    if x is None or not isinstance(x, (int, float, np.floating)) or not np.isfinite(x):
        return ""
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def f2(x, nd=2):
    if x is None or not isinstance(x, (int, float, np.floating)) or not np.isfinite(x):
        return ""
    return f"{x:.{nd}f}"


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def boom_rows(RES, period):
    x = RES[(RES["model"] == "boom") & (RES["variant"] == "base") & (RES["period"] == period)]
    rows = []
    for u in saq.UNIVS:
        for k in ["SB", "top20", "AP", "APb", "SS", "EW", "CW"]:
            r = x[(x["universe"] == u) & (x["strategy"] == k)]
            if not len(r):
                continue
            r = r.iloc[0]
            rows.append([UNIV_ZH[u], KIND_ZH[k], f2(r["avg_names"], 0), pc(r["cagr_gross"]), pc(r["cagr_net"]),
                         pc(r["exc_bench"], sign=True), pc(r["exc_bucket_ew"], sign=True), pc(r.get("ff_alpha_yr"), sign=True),
                         f2(r.get("ff_alpha_t")), f2(r["beta"]), pc(r["mdd"], 0), f2(r["turnover_yr"], 1)])
    return rows


BUFF_ZH = {"S0|floor|ew": "原始筛选 S0(质量≥7、波动≤40%、成交额 $0.1m-$10m,等权)",
           "S3_q7_v0.5|topn|cw": "放宽大盘版:最大 N 家中质量≥7 且价值≥0.5,市值加权",
           "S3_q7_v0.5|topn|cw5": "放宽大盘版,单只上限 5%",
           "S3_q7_v0.5|topn|ew": "放宽大盘版,等权",
           "S5|topn|cw": "最大 N 家中质量≥7,市值加权",
           "BENCH|topn|cw": "基准:最大 N 家市值加权", "BENCH|topn|ew": "基准:最大 N 家等权",
           "BENCH|floor|ew": "基准:全部(≥$1 亿)等权"}


def buffett_table(RES, period):
    x = RES[(RES["model"] == "buffett") & (RES["period"] == period) & ~RES["variant"].str.contains("ex_top5")]
    rows = []
    for key, lab in BUFF_ZH.items():
        rule, uni, how = key.split("|")
        r = x[(x["strategy"] == rule) & (x["universe"] == uni) & (x["variant"] == how)]
        if not len(r):
            continue
        r = r.iloc[0]
        rows.append([lab, f2(r["avg_names"], 0), pc(r["cagr_net"]), pc(r["bench_cagr"]), pc(r["exc_bench"], sign=True),
                     pc(r["exc_bucket_ew"], sign=True), pc(r.get("ff_alpha_yr"), sign=True), f2(r.get("ff_alpha_t")),
                     f2(r["beta"]), pc(r["mdd"], 0), f2(r["turnover_yr"], 2)])
    return rows


def write_summary(out_dir, M, RES, live, bl, cl, cfg):
    ex = M["exchange"]
    L = [f"# {cfg.get('name', ex)}({ex}):景气度模型 + 巴菲特模型", ""]
    L.append(f"自动生成:`scripts/market_models.py --exchange {ex}`,运行日期 {M['run_date']},代码版本 "
             f"`{M['git_sha']}`。价格 {M['price_date_first']} 至 {M['price_date_last']};实时评级日 "
             f"{M['live_rating_date']}。基准 {M['benchmark_name'] or M['benchmark']}(含股息)。"
             "所有收益为本地货币总收益(因子回归换算成美元)。方法与假设见脚本文档字符串。")
    L.append("")
    # headline numbers
    x = RES[(RES["model"] == "boom") & (RES["variant"] == "base") & (RES["period"] == PERIODS[0][0])]

    def g(u, k, c):
        r = x[(x["universe"] == u) & (x["strategy"] == k)]
        return r.iloc[0][c] if len(r) else np.nan
    L.append("## 要点(2012 年至今,扣成本)")
    L.append("")
    lines = []
    for u in ["micro", "small", "mid", "large", "all"]:
        if np.isfinite(g(u, "SB", "cagr_net")):
            lines.append(f"- {UNIV_ZH[u]}:Strong Buy {pc(g(u, 'SB', 'cagr_net'))}、前 20 名 {pc(g(u, 'top20', 'cagr_net'))}、"
                         f"AP 仿制 {pc(g(u, 'AP', 'cagr_net'))}、Strong Sell {pc(g(u, 'SS', 'cagr_net'))};同组等权 "
                         f"{pc(g(u, 'EW', 'cagr_net'))},基准 {pc(g(u, 'SB', 'bench_cagr'))}。Strong Buy 相对同组 "
                         f"{pc(g(u, 'SB', 'exc_bucket_ew'), sign=True)}/年,Strong Sell 相对同组 "
                         f"{pc(g(u, 'SS', 'exc_bucket_ew'), sign=True)}/年。")
    L += lines
    xb = RES[(RES["model"] == "buffett") & (RES["period"] == PERIODS[0][0])]
    for key in ["S0|floor|ew", "S3_q7_v0.5|topn|cw", "S3_q7_v0.5|topn|cw5"]:
        rule, uni, how = key.split("|")
        r = xb[(xb["strategy"] == rule) & (xb["universe"] == uni) & (xb["variant"] == how)]
        if len(r):
            r = r.iloc[0]
            L.append(f"- 巴菲特 {BUFF_ZH[key]}:年化 {pc(r['cagr_net'])},相对基准 {pc(r['exc_bench'], sign=True)},"
                     f"平均 {f2(r['avg_names'], 0)} 只。")
    ts = RES[(RES["period"] == PERIODS[0][0]) & ~RES["variant"].astype(str).str.contains("ex_top5")
             & ~RES["strategy"].isin(["EW", "CW", "BENCH"])].get("ff_alpha_t", pd.Series(dtype=float)).dropna()
    if len(ts):
        L.append(f"- 因子回归({M['factors']}):{len(ts)} 个策略中 |t| > 2 的有 {int((ts.abs() > 2).sum())} 个,"
                 f"|t| > 3 的 {int((ts.abs() > 3).sum())} 个。")
    else:
        L.append(f"- 没有做因子回归:{M['factors']}。")
    L.append("")
    L.append("以上为自动汇总的数字,不是投资建议;读结论前请看第 7 节的数据局限。")
    L.append("")
    # 1 universe
    L.append("## 1. 股票池与覆盖")
    L.append("")
    L.append(f"Storage 中 {M['symbols_in_storage']} 个代码(EODHD 普通股,含退市),通过股票池规则 {M['symbols_in_universe']} 个,"
             f"其中有价格 {M['symbols_priced_in_universe']} 个;价格序列在最新日前结束(退市/停牌)的 {M['symbols_with_prices_ending_early']} 个。"
             f"评级股票池(清洗后、市值 >= 5000 万美元)2012 年后平均每月 {M['rated_per_month_2012']} 只,最新一期 {M['live_rated']} 只。")
    L.append("")
    L += md_table(["阶段", "规则", "代码数", "行数(股票-月)"],
                  [[c.get("stage", ""), c.get("rule", ""), c.get("symbols", ""), c.get("rows", "")] for c in cl])
    L.append("")
    L.append("各因子分数的覆盖率(2012 年后,有流动性的评级股票-月中能计算该分数的比例;缺失时记为中性 0.5):")
    L.append("")
    cov = M["coverage_2012"]
    L += md_table(["组", "月均股票数", "估值", "成长", "盈利", "动量", "修正", "SUE", "超预期次数", "财报日反应"],
                  [[UNIV_ZH.get(b, b), v["avg_names"], pc(v["valuation"], 0), pc(v["growth"], 0), pc(v["profitability"], 0),
                    pc(v["momentum"], 0), pc(v["revisions"], 0), pc(v["r_sue"], 0), pc(v["r_beats"], 0), pc(v["r_ear"], 0)]
                   for b, v in cov.items()])
    L.append("")
    # 2 boom
    L.append("## 2. 景气度模型(SA Quant 式五因子评级):2012 年至今,扣成本")
    L.append("")
    fr = FRICTION_ZH.get(ex, "")
    L.append("成本(单边,按美元市值分组):大盘 0.15%、中盘 0.25%、小盘 0.5%、微盘 1.0%" + (f";另加 {fr}" if fr else "")
             + "。超额 = 年化收益之差;alpha 为月度因子回归(Newey-West 3 阶 t)。月末评级,次一交易日收盘成交。")
    L.append("")
    head = ["股票池", "策略", "持股数", "年化(毛)", "年化(净)", "超额 vs 基准", "超额 vs 同组等权", "因子 alpha", "t", "贝塔",
            "最大回撤", "换手/年"]
    L += md_table(head, boom_rows(RES, PERIODS[0][0]))
    L.append("")
    L.append("### 2018 年至今(退市股覆盖较完整的时段)")
    L.append("")
    L += md_table(head, [r for r in boom_rows(RES, PERIODS[1][0]) if r[1] in (KIND_ZH["SB"], KIND_ZH["top20"], KIND_ZH["AP"],
                                                                               KIND_ZH["SS"], KIND_ZH["EW"])])
    L.append("")
    # 3 buffett
    L.append("## 3. 巴菲特模型")
    L.append("")
    L.append(f"每年 {M['buffett_rebalance_month']} 月末再平衡(主要财年结束月 + 4 个月),只用此前已公布的年报(期末 + "
             f"{M['lags_days']['annual']} 天后才算公开),至少 10 年年报;一般 + 周期分支。估值门槛用本地 10 年期国债收益率"
             f"({M['ten_year'] or '缺失'},{M['ten_year_first'] or ''} 之前用固定 4.5%)。最大 N 家 = {M['buffett_large_n']} 家。"
             "成本同上;持有期内按买入持有漂移。")
    L.append("")
    bh = ["组合", "平均持股", "年化(净)", "基准", "超额 vs 基准", "超额 vs 同池等权", "因子 alpha", "t", "贝塔", "最大回撤", "换手/年"]
    for pn in (PERIODS[0][0], PERIODS[1][0]):
        L.append(f"**{pn}**")
        L.append("")
        L += md_table(bh, buffett_table(RES, pn))
        L.append("")
    # 4 live
    L.append("## 4. 当前前 20 名")
    L.append("")
    L.append(f"景气度模型(评级日 {M['live_rating_date']},有流动性的股票,按 quant score;完整名单 `live_ranking.csv`):")
    L.append("")
    lv = live[live["liquid"]].head(20)
    L += md_table(["#", "代码", "名称", "行业", "组", "市值 $m", "评级", "估值", "成长", "盈利", "动量", "修正"],
                  [[i + 1, r["symbol"], str(r["name"])[:28], r["sector"], r["bucket"], f"{r['mcap_usd'] / 1e6:,.0f}",
                    r["rating"], r["valu_grade"], r["grow_grade"], r["prof_grade"], r["mome_grade"], r["revi_grade"]]
                   for i, (_, r) in enumerate(lv.iterrows())])
    L.append("")
    L.append("巴菲特模型(最新价格日的评分,一般 + 周期分支、市值 >= 1 亿美元,按总分;完整名单 `buffett_live.csv`;S0 = 通过原始筛选,"
             "大盘版 = 在最大 N 家里且质量≥7、价值≥0.5):")
    L.append("")
    if len(bl):
        b2 = bl[(bl["status"] == "ok") & bl["branch"].isin(["general", "cyclical"]) & (bl["market_cap"] >= 100e6)].head(20)
        L += md_table(["#", "代码", "名称", "分支", "市值 $m", "质量", "价值", "总分", "S0", "大盘版"],
                      [[i + 1, r["symbol"], str(r["name"])[:28], r["branch"], f"{r['market_cap'] / 1e6:,.0f}",
                        f2(r["quality_score"]), f2(r["value_score"]), f2(r["total_score"]), "是" if r["S0_pass"] else "",
                        "是" if r["large_q7_v05_pass"] else ""] for i, (_, r) in enumerate(b2.iterrows())])
    L.append("")
    # 5 LOO
    L.append("## 5. 去掉贡献最大的 5 只(2012 年至今)")
    L.append("")
    lo = RES[RES["variant"].astype(str).str.contains("ex_top5")]
    base = RES[(RES["period"] == PERIODS[0][0])]
    rows = []
    for _, r in lo.iterrows():
        if r["model"] == "boom":
            b = base[(base["model"] == "boom") & (base["universe"] == r["universe"]) & (base["strategy"] == r["strategy"])
                     & (base["variant"] == "base")]
            lab = f"景气度 {UNIV_ZH[r['universe']]} {KIND_ZH[r['strategy']]}"
        else:
            how = r["variant"].split("|")[0]
            b = base[(base["model"] == "buffett") & (base["universe"] == r["universe"]) & (base["strategy"] == r["strategy"])
                     & (base["variant"] == how)]
            lab = "巴菲特 " + BUFF_ZH.get(f"{r['strategy']}|{r['universe']}|{how}", r["strategy"])
        if not len(b):
            continue
        b = b.iloc[0]
        rows.append([lab, r.get("top5", ""), pc(r.get("top5_share_of_excess"), 0), pc(b["exc_bench"], sign=True),
                     pc(r["exc_bench"], sign=True), pc(b["exc_bucket_ew"], sign=True), pc(r["exc_bucket_ew"], sign=True)])
    L += md_table(["组合", "贡献最大的 5 只", "占超额", "超额 vs 基准", "去掉后", "超额 vs 同组", "去掉后"], rows)
    L.append("")
    # 6 multiple testing
    nv = M["n_variants"]
    L.append("## 6. 多重检验")
    L.append("")
    L.append(f"本报告在主时段报告了约 {nv} 个策略变体(6 个股票池 × 5 个景气度策略 + 巴菲特变体;不含基准),"
             "此外还有 4 个时段。即使没有任何真实 alpha,按 5% 显著性也会有约 "
             f"{max(1, round(nv * 0.05))} 个 |t| > 2;Bonferroni 校正后需要 |t| 约 "
             f"{f2(float(_bonf_t(nv)), 1)}。跨市场一起看(本流程会跑 10 个市场)变体数再乘以市场数。"
             "单个 t 在 2-3 之间的 alpha 不应当作证据;这些规则全部照搬美国版的设定(没有针对本市场调参),"
             "所以本市场的结果可以看作美国结论的样本外检验。")
    L.append("")
    # 7 caveats
    L.append("## 7. 数据局限")
    L.append("")
    L += [
        "- **单一数据源、未经核对**:财报只来自 EODHD。美国流程用 SEC XBRL 和 FMP 交叉核对(CLAUDE.md 的 cross-check 规则),"
        "这里没有 SEC 也没有 FMP(FMP 非美国数据被锁),所以财报数字、股本和市值都没有独立核对。",
        f"- **公布日期不可靠**:EODHD 非美国财报的 filing_date 大多就是期末日;这里一律按期末 + {M['lags_days']['interim']} 天"
        f"(中报/季报)和 + {M['lags_days']['annual']} 天(年报)才算公开(取与 filing_date 的较晚者)。",
        "- **EPS 修正分很弱**:没有 FMP 分析师评级和预期数据,只能用 EODHD Earnings.History 的 SUE、近 4 季超预期次数和财报日股价反应;"
        "覆盖率见第 1 节,缺失的股票修正分为中性 0.5。前瞻 FY1/FY2 估值和成长指标(SA 有)这里没有。",
        "- **幸存者偏差**:EODHD 的非美国退市股大多是 2017 年后退市的,2012-2017 年的结果会偏好(尤其小盘、微盘);"
        "所以单独列出 2018 年至今。",
        "- **汇率**:财报货币和报价货币不同时用 EODHD 日汇率换算;规模分组、成交额和价格下限(0.05 美元;美国版用 1 美元,但英国股价以便士计,很多大盘股低于 1 美元)按美元。"
        f"英镑便士(GBX)报价已除以 100。使用的汇率:{', '.join(M['fx_currencies'])}" + (f";缺失:{', '.join(M['fx_missing'])}"
                                                                         if M['fx_missing'] else "") + "。"
        + (f"资本管制期间官方汇率高估本币(阿根廷 2011-15、2019-25 年最多约 3 倍),美元换算改用 ADR 隐含的 CCL 汇率({M['fx_note']})。"
           if M.get("fx_note") else ""),
        "- **股票池**:只保留在本交易所主上市的普通股(ISIN 国家或 EODHD PrimaryTicker),剔除基金、投资信托、VCT、ETF、SPAC、优先股、"
        "权证和存托凭证(按名称和行业规则,可能有漏网或误删);行业是 EODHD 当前分类,不是点时。",
        f"- **基准**:{M['benchmark_name'] or M['benchmark']} 是大盘指数 ETF,和小盘、微盘组比较时请同时看同组等权。"
        + (f"ETF 上市前用 {M['benchmark_spliced']} 接上(价格指数不含股息,只影响该日期之前的月份)。"
           if M.get("benchmark_spliced") else ""),
        f"- **因子**:{M['factors']};因子是美元收益,组合收益已换算成美元后回归。",
        "- **市值数据修补**:EODHD 的股本有单位/拆股基准错误。这里按第 1 节表中的规则处理:标成英镑但实际以便士报价的伦敦退市股"
        "按便士处理;最新市值与 EODHD 自己的 Highlights 市值相差 5 倍以上的整只剔除;拆股前后股本基准跳变 3 倍以上的只保留"
        "被确认的一段;10 亿美元以上、换手率不到当月中位数十分之一的月份剔除(市值多半被高估)。这些规则会误删少数真实数据。"
        "检验:同池市值加权组合和本地指数 ETF 的差距见第 3 节「基准」行。",
        "- 成本是近似值(按美元市值分组的单边成本 + 印花税/交易税),没有做冲击成本测算;微盘的容量很小。",
    ]
    L.append("")
    (out_dir / "summary_zh.md").write_text("\n".join(L) + "\n")


def _bonf_t(n):
    """Two-sided normal critical value for 0.05 / n."""
    from statistics import NormalDist
    return NormalDist().inv_cdf(1 - 0.025 / max(n, 1))


def write_readme():
    rows, skipped = [], []
    for p in sorted(OUT_ROOT.glob("*/meta.json")):
        M = json.loads(p.read_text())
        ex = M["exchange"]
        if M.get("status") == "skipped":
            skipped.append(f"{ex}({M.get('market', ex)}:{M.get('reason', '')},{M.get('run_date', '')})")
            continue
        try:
            RES = pd.read_csv(p.parent / "backtest.csv")
        except (FileNotFoundError, pd.errors.EmptyDataError):
            continue
        x = RES[(RES["period"] == PERIODS[0][0])]

        def v(model, u, k, var, c):
            r = x[(x["model"] == model) & (x["universe"] == u) & (x["strategy"] == k) & (x["variant"] == var)]
            return r.iloc[0][c] if len(r) else np.nan
        rows.append([f"[{ex}]({ex}/summary_zh.md)", M.get("market", ""), M["price_date_last"],
                     M["rated_per_month_2012"], M["benchmark"], pc(v("boom", "all", "SB", "base", "bench_cagr")),
                     pc(v("boom", "all", "EW", "base", "cagr_net")),
                     pc(v("boom", "all", "SB", "base", "exc_bucket_ew"), sign=True),
                     pc(v("boom", "all", "top20", "base", "exc_bench"), sign=True),
                     pc(v("boom", "ap", "AP", "base", "exc_bench"), sign=True),
                     pc(v("boom", "all", "SS", "base", "exc_bucket_ew"), sign=True),
                     pc(v("buffett", "floor", "S0", "ew", "exc_bench"), sign=True),
                     pc(v("buffett", "topn", "S3_q7_v0.5", "cw", "exc_bench"), sign=True),
                     pc(M["coverage_2012"].get("all", {}).get("revisions"), 0), M["run_date"], M["git_sha"]])
    L = ["# 各市场模型结果对比(自动生成)", "",
         "由 `scripts/market_models.py` 在每次运行后重写,读取 `data/markets/*/meta.json` 和 `backtest.csv`。"
         "主时段 2012 年至今,扣成本,本地货币;基准为各市场的指数 ETF(含股息)。美国结果见 `data/sa_quant_replica/` 和 "
         "`data/screen_variants/`(用了 SEC/FMP 数据,口径不同)。", "",
         "列说明:SB = Strong Buy 等权(全部 >= $50m 有流动性的股票);top20 = 前 20 名;AP = Alpha Picks 仿制(AP 池);"
         "SS = Strong Sell;S0 = 巴菲特原始筛选;大盘版 = 最大 N 家中质量≥7、价值≥0.5、市值加权;修正覆盖 = 修正分可计算的比例。", ""]
    L += md_table(["市场", "名称", "最新价格", "月均评级股数", "基准", "基准年化", "全部等权年化", "SB vs 等权", "top20 vs 基准",
                   "AP 仿制 vs 基准", "SS vs 等权", "巴菲特 S0 vs 基准", "巴菲特大盘版 vs 基准", "修正覆盖", "运行日期", "版本"], rows)
    L += ["", "注意:每个市场约 40 个变体、多个市场一起看,单个 |t| 在 2-3 之间的结果很可能是运气;非美国数据只有 EODHD 一个来源,"
          "没有经过 SEC/FMP 核对,2017 年前退市股覆盖不全(幸存者偏差)。"]
    if skipped:
        L += ["", "跳过的市场(回填已完成,但通过股票池规则的普通股少于 50 只、2012 年后每月评级股票平均少于 30 只或没有数据;退出码 4,meta.json 记为 skipped,"
              "`--list-complete --pending` 在 Storage 数据变化前不再列出):" + ";".join(skipped) + "。"]
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "README_zh.md").write_text("\n".join(L) + "\n")


class DataIncomplete(Exception):
    pass


class MarketSkipped(Exception):
    """The backfill is complete but the market is too thin to model (or has no data). Recorded in
    data/markets/<EX>/meta.json with status "skipped" and the Storage fingerprint, so --pending does not
    list the market again until its Storage parts change. Exit code 4."""

    def __init__(self, ex, fp, reason, **extra):
        super().__init__(f"{ex}: {reason}")
        self.ex, self.fp, self.reason, self.extra = ex, fp, reason, extra

    def record(self):
        d = OUT_ROOT / self.ex
        d.mkdir(parents=True, exist_ok=True)
        for f in ("summary_zh.md", "backtest.csv", "buffett_live.csv", "cleaning.csv", "live_ranking.csv"):
            (d / f).unlink(missing_ok=True)        # results of an earlier run under looser rules
        M = {"exchange": self.ex, "market": mcfg(self.ex).get("name", self.ex), "status": "skipped",
             "reason": self.reason, "run_date": dt.date.today().isoformat(), "git_sha": git_sha(),
             "script": "scripts/market_models.py", "data_fingerprint": self.fp, **self.extra}
        (d / "meta.json").write_text(json.dumps(M, indent=1, ensure_ascii=False) + "\n")
        write_readme()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--exchange")
    ap.add_argument("--scratch", default=os.environ.get("SA_SCRATCH"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list-complete", action="store_true")
    ap.add_argument("--pending", action="store_true")
    ap.add_argument("--due", action="store_true", help="with --list-complete: --pending, and only markets due "
                    "under the daily cadence (never modelled, first run of a month, or Monday)")
    ap.add_argument("--readme-only", action="store_true", help="only regenerate data/markets/README_zh.md")
    a = ap.parse_args()
    try:
        if a.readme_only:
            write_readme()
            return 0
        if a.list_complete:
            cmd_list_complete(a)
            return 0
        if not a.exchange:
            ap.error("--exchange or --list-complete is required")
        a.exchange = a.exchange.upper()
        if a.exchange == "US":
            print(US_NOTE)
            return 0
        if not a.scratch:
            ap.error("no scratch dir: pass --scratch or set SA_SCRATCH")
        run_market(a)
        return 0
    except DataIncomplete as e:
        print(f"ERROR (data incomplete): {e}", file=sys.stderr)
        return 2
    except MarketSkipped as e:
        e.record()
        print(f"SKIPPED (too thin / no data, recorded in data/markets/{e.ex}/meta.json): {e}", file=sys.stderr)
        return 4
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())

# SeekingAlphaQuant — notes for Claude sessions

## Data first: use the shared Supabase database before the internet

All analysis and experiments should read market data from the shared
Supabase project first. Only go to the web (Yahoo, FMP, Eastmoney, web
search) for data the database does not have.

**Do not write fetched data back to Supabase by default.** The project is on the
free tier (500 MB database, 1 GB storage). Keep fetched data local (scratchpad /
git for small results) and store it in Supabase only when the user asks for it.

Order of preference:
1. **Supabase** — one data source with two access paths; pick by query size,
   not one after the other:
   - **Postgres (REST Data API)** for small / precise reads and all writes:
     reference data, picks, a handful of tickers' prices, fundamentals,
     analysis results. Also the catalogue: `data_files` lists every Parquet
     file, and `securities` / `index_membership` say what exists.
   - **Parquet in Storage bucket `market-data` + DuckDB** for bulk history
     (whole index, many years, backtests, cross-sectional scans). Look up the
     files in `data_files`, download, query locally.
2. **Live APIs** — only when Supabase lacks the data. **Use EODHD first**
   (`eodhd.com`, premium plan, 100k requests/day, global coverage incl. delisted
   names). The proxy injects the key as a header: do **not** add `api_token=`
   to the URL (a placeholder token there gets a 401). FMP is only a Starter
   plan (~300 req/min, some endpoints restricted): use it only for what
   EODHD lacks. Yahoo chart API and Eastmoney/Sina/Tencent for A-shares as before.
   EODHD credits: a fundamentals call costs 10 (the whole US list, ~5.9k
   stocks, is ~59k of the 100k daily credits); price and most other calls cost 1.
   Cache responses locally so a rerun costs nothing.
3. **Web search** — only for things no data source has (news, articles,
   corporate-action details).

## Access

- Client: `seekingalpha_quant/data/supabase_db.py`
  (`select`, `upsert`, `insert`, `delete`, `upload`, `download`, `security_ids`).
- In cloud sessions on the SeekingAlphaQuant environment the network proxy
  injects the secret key as the `apikey` header; the code sends a
  placeholder. Never print, log or commit a key. `SUPABASE_URL` is set on the
  environment. Outside the cloud, set `SUPABASE_SECRET_KEY` locally.
- Only HTTPS works from cloud sessions (no direct Postgres port / psql).
- PostgREST returns at most ~1000 rows per page; `select()` paginates. For
  more than ~100k rows, use the Parquet files instead of REST.
- Schema: `db/schema.sql`. Schema changes: write the SQL into that file (new ones also as
  `db/migrations/<date>_<name>.sql`), then run it through the Supabase Management API: the
  proxy injects an account-level token for `api.supabase.com` (send `Authorization: Bearer
  proxy-injected`), e.g. `POST https://api.supabase.com/v1/projects/rvqvhoypbqiyrnfatqna/database/query`
  with `{"query": sql}`. The token reaches every project on the account: touch only this one.
- **Deleting needs the user's explicit consent, every time.** Never drop or delete a database,
  schema, table, view or function, never `truncate`, never delete a Storage bucket or its files,
  and never delete rows in bulk without asking first and getting a yes in this conversation.
  Name exactly what would go and why. A yes for one deletion doesn't cover the next.

## Tables (public schema)

| table | contents |
|---|---|
| `securities` | one row per (market, symbol); market `US` or `CN`; Yahoo-style symbols (`BRK-B`) |
| `prices_daily` | daily OHLC, `adj_close` (dividend+split adjusted), volume, A-share `amount`/`adj_factor`, `source` |
| `index_membership` | index constituents over time (`SP500`, later `R2K`, ...) |
| `picks` | Steven Cress / SA Quant picks: `Annual Top 10`, `H2 Top 10`, `Alpha Picks` |
| `alpha_picks_positions` | Alpha Picks current + closed rows as shown on SA, per `snapshot_date` |
| `fundamentals` | statements as JSONB with `accepted_at` for point-in-time use |
| `data_files` | Parquet files in bucket `market-data` (path, market, kind, year, rows, dates, sha256) |
| `analysis_results` | saved analysis outputs (JSON) |
| `data_change_log` | audit trail: one row per write statement (session, script@git-ref, note, table, op, row count, key ranges) |

Parquet layout: `us/sp500/prices_daily/year=YYYY.parquet` (more markets to come).

## Audit trail (who changed what, when)

- Every write through `supabase_db.py` is logged automatically in
  `data_change_log` by DB triggers (`db/migrations/2026-11-17_data_change_log.sql`).
  The client sends `x-session-id` (`session_...` for Claude cloud sessions,
  `local:user@host` elsewhere, override with `SA_SESSION_ID`), `x-session-url`
  and `x-client` (script name + git short sha) on every request.
- Wrap writes in `with db.change_note("why"):` so the log says why.
- Storage (Parquet) uploads have no trigger; `upload()` logs them itself.
- Writes from the SQL Editor show up as `sql-editor:<role>`.
- Before touching data someone else loaded, check the log:
  `select("data_change_log", {"table_name": "eq.public.prices_daily", "order": "changed_at.desc"})`.
- Don't overwrite rows from another `source` silently; insert only missing dates,
  or say so in the note.

## Cross-check data sources

Never trust one vendor's fundamentals or market caps on their own. Before acting on a
result (a screen, a ranking, a stock write-up), compare EODHD with FMP and settle
disagreements with SEC XBRL (`data.sec.gov`, companyfacts / companyconcept; send a
User-Agent, <= 10 req/s). `scripts/crosscheck_fmp.py` does this and writes `data/crosscheck/`.
Known vendor errors (checked against SEC, 2026-12):
- EODHD `intangibleAssets` often already includes goodwill (Omega Flex, CompX, Cass): don't add them twice.
- EODHD `stockBasedCompensation` is sometimes negative or unrelated (Weis Markets -$225m, Gencor):
  treat negatives as 0, prefer FMP.
- FMP sometimes has an empty (all-zero) latest-year cash-flow statement (Ennis FY2026): keep EODHD.
- Market caps: FMP undercounts ADRs (Autohome, Xunlei by the ADS ratio) and some multi-class
  stocks (Movado); EODHD doubled Waters after its share issuance. Use `data/crosscheck/mcap_resolved.csv`.
- Analyst counts: both are low-quality for small caps (FMP's old estimate rows are junk).
- EODHD `cash_st` / short-term investments are sometimes missing a component (Gencor 2024: $25m vs SEC $115m).

### Which fundamentals to use (clean vs raw)

- **Use `us/fundamentals/clean_yearly.parquet`** (Storage, bucket `market-data`): one row per
  (symbol, fiscal_end), already cross-checked EODHD vs FMP vs SEC. Built by
  `scripts/build_clean_fundamentals.py`; `n_issues` > 0 marks rows where a vendor value was replaced.
  Its `to_eodhd_layout()` turns clean rows back into the layout the scoring code reads.
- **Every wrong vendor data point is logged** in `us/fundamentals/data_issues.parquet` and in the
  table `data_quality_issues` (symbol, cik, fiscal_end, field, eodhd/fmp/sec values, chosen value
  and source, `issue` code). Before you "discover" a vendor error, look it up there. Issue codes:
  `eodhd_differs_from_sec`, `fmp_differs_from_sec`, `both_vendors_differ_from_sec` (SEC value used),
  `eodhd_intangibles_include_goodwill`, `eodhd_intangibles_equal_goodwill`, `eodhd_sbc_negative`,
  `market_cap_vendors_disagree`, `eodhd_cik_wrong`, `fmp_zero_eodhd_nonzero` (FMP has 0, usually a
  missing item; EODHD kept), `unresolved_vendor_disagreement` (no SEC value; EODHD kept, treat
  the field as uncertain).
- `eodhd/fundamentals/...` and `eodhd/eod/...` parts are **raw vendor downloads** (input for the
  cleaner and for point-in-time quarterly work). Don't read fundamentals from them for a screen
  without running them through the cleaner. Raw prices there are fine to use.

## Conventions

- Entry prices for performance studies use the first price a reader could
  actually trade at after publication (not the pre-publication close).
- Identify securities by CUSIP / CIK, not ticker: tickers get renamed and recycled
  (on EODHD `ONE.US` was Bank One and is now OneSmart, `FB.US` is now an ETF,
  Meta's history sits under `META.US`; delisted names get suffixes like `TWX1.US`).
  EODHD `id-mapping?filter[cusip]=...` maps CUSIP to symbol + CIK.
- Buffett / Berkshire holdings 1977-2026: Parquet `us/buffett/holdings_quarterly.parquet`
  (built in repo PersonalityInvestment, `warren_buffett/scripts/build_quarterly_holdings.py`).
- Delisted names: FMP fallback; LTHM is spliced through the 2.406 Arcadium
  merger ratio (`scripts/steve_cress_prices.py`).
- Steven Cress analysis lives in `data/steve_cress/` and `scripts/steve_cress_*.py`.

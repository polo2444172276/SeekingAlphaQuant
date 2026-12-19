# SeekingAlphaQuant — notes for Claude sessions

## Data first: use the shared Supabase database before the internet

All analysis and experiments should read market data from the shared
Supabase project first. Only go to the web (Yahoo, FMP, Eastmoney, web
search) for data the database does not have — and when you do fetch it,
write it back to the database so the next session has it.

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
2. **Live APIs** — only when Supabase lacks the data: Yahoo chart API, FMP
   (`financialmodelingprep.com`, key is injected by the proxy),
   Eastmoney/Sina/Tencent for A-shares. Then upsert what you fetched into
   `prices_daily` / `securities` (or a Parquet file + `data_files` row for
   bulk history).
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
- Schema: `db/schema.sql`. Schema changes: write the SQL into that file and
  ask the user to run it in the Supabase SQL Editor (no management token is
  stored on purpose).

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

Parquet layout: `us/sp500/prices_daily/year=YYYY.parquet` (more markets to come);
`us/13f/holders_by_cusip/period=YYYYQn.parquet` (13F holder counts / new / exit per CUSIP,
from SEC Form 13F data sets, `scripts/load_13f_holders.py`) and `us/13f/cusip_map.parquet`
(ticker <-> CUSIP; match on the 6-char issuer prefix, CUSIPs change on splits).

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

## Conventions

- Entry prices for performance studies use the first price a reader could
  actually trade at after publication (not the pre-publication close).
- Price top-ups: use `alpha_picks_prices.resync()` (refetch every stored date, rewrite changed
  same-source rows, no bar before the 16:30 New York close). Never insert-only: it leaves
  adj_close on two dividend/split bases. Known source errors: `data/steve_cress/price_data_notes.md`.
- Delisted names: FMP fallback; LTHM is spliced through the 2.406 Arcadium
  merger ratio (`scripts/steve_cress_prices.py`).
- Steven Cress analysis lives in `data/steve_cress/` and `scripts/steve_cress_*.py`.
- Pick rationale (why SA picked a stock): our own notes in `data/steve_cress/thesis/`.
  The GitHub repo is public: never commit verbatim SA articles, transcripts or
  screenshots. Store those in Supabase Storage under `docs/seekingalpha/...`, with a
  `data_files` row (`kind = 'sa_transcript'` / `'sa_article'`).
  Article screenshots: `scripts/sa_upload_screenshots.py <date> <slug> IMG_nnnn=<file> ...` (stores
  `docs/seekingalpha/articles/<date>_<slug>/NN_IMG_nnnn.png` in scroll order, skips duplicates), then run `scripts/sa_ocr_article.py <folder>/ "<title>"` to store the OCR text as `text.md` beside them
  (read the text, not the images, when studying an article).

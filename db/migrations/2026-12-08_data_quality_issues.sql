-- Data-quality issues found when cross-checking vendors (EODHD, FMP) against SEC XBRL.
-- One row per (stock, fiscal year, field) where a vendor value was wrong or disputed, and
-- what the cleaned dataset (us/fundamentals/clean_yearly.parquet) uses instead.
-- Written by scripts/build_clean_fundamentals.py --db.
create table if not exists data_quality_issues (
  id            bigint generated always as identity primary key,
  symbol        text not null,              -- Yahoo-style US symbol (BRK-B)
  cik           text,
  fiscal_end    date,                       -- null for point-in-time fields (market_cap)
  field         text not null,              -- revenue, sbc, goodwill, intangibles, market_cap, ...
  eodhd_value   double precision,
  fmp_value     double precision,
  sec_value     double precision,           -- SEC 10-K XBRL value when it was used to decide
  chosen_value  double precision,           -- the value in the cleaned dataset
  chosen_source text,                       -- eodhd / fmp / sec / rule / eodhd(sec) / fmp(sec) ...
  issue         text not null,              -- eodhd_intangibles_include_goodwill, eodhd_sbc_negative,
                                            -- fmp_cashflow_year_empty, eodhd_differs_from_sec, ...
  detected_on   date not null default current_date,
  rule_doc      text
);
create index if not exists data_quality_issues_symbol on data_quality_issues (symbol, fiscal_end);
create index if not exists data_quality_issues_issue on data_quality_issues (issue);
alter table data_quality_issues enable row level security;

-- Audit log: who (which session / script) changed what, and when.
-- Run once in the Supabase SQL Editor. Safe to re-run.
-- The same DDL is kept in db/schema.sql.

create table if not exists data_change_log (
  id           bigint generated always as identity primary key,
  changed_at   timestamptz not null default now(),
  session_id   text,            -- e.g. session_015Wx... (Claude cloud), local:user@host, sql-editor:postgres
  session_url  text,            -- https://claude.ai/code/session_... when known
  client       text,            -- script + git ref, e.g. scripts/load_sp500_history.py@0397891
  note         text,            -- free text: why the change was made
  table_name   text not null,   -- public.<table>, or storage:market-data for Parquet uploads
  operation    text not null,   -- INSERT / UPDATE / DELETE / UPLOAD
  row_count    bigint not null,
  summary      jsonb            -- per key column: distinct count, min, max, up to 20 sample values
);
create index if not exists data_change_log_changed_at_idx on data_change_log (changed_at desc);
create index if not exists data_change_log_table_idx      on data_change_log (table_name, changed_at desc);
create index if not exists data_change_log_session_idx    on data_change_log (session_id);
alter table data_change_log enable row level security;
grant all on data_change_log to service_role;
grant all on all sequences in schema public to service_role;

-- Header values arrive JSON-escaped (ASCII-only), so non-ASCII notes survive HTTP.
create or replace function public._hdr(h json, k text) returns text
language sql immutable as $$
  select case when h->>k is null then null
              else ('"' || (h->>k) || '"')::json #>> '{}' end
$$;

-- Statement-level trigger: one log row per write statement, not per row.
create or replace function public.log_data_change() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  h     json;
  rws   jsonb;
  n     bigint;
  k     text;
  summ  jsonb := '{}'::jsonb;
  d     bigint; lo text; hi text; smp jsonb;
  sid   text;
begin
  if TG_OP = 'DELETE' then
    select coalesce(jsonb_agg(to_jsonb(o)), '[]'::jsonb) into rws from old_rows o;
  else
    select coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb) into rws from new_rows x;
  end if;
  n := jsonb_array_length(rws);
  if n = 0 then return null; end if;

  foreach k in array array['id','security_id','symbol','market','date','snapshot_date',
                           'published_date','source','index_code','path','kind','year',
                           'analysis','period','statement'] loop
    select count(distinct e->>k), min(e->>k), max(e->>k)
      into d, lo, hi
      from jsonb_array_elements(rws) e where e ? k;
    if d > 0 then
      select jsonb_agg(v) into smp
        from (select distinct e->>k v from jsonb_array_elements(rws) e
              where e ? k order by 1 limit 20) s;
      summ := summ || jsonb_build_object(k, jsonb_build_object('distinct', d, 'min', lo, 'max', hi, 'sample', smp));
    end if;
  end loop;

  begin
    h := nullif(current_setting('request.headers', true), '')::json;
  exception when others then h := null;
  end;
  sid := coalesce(_hdr(h, 'x-session-id'),
                  case when h is null then 'sql-editor:' || current_user else 'unknown-api-client' end);

  insert into data_change_log (session_id, session_url, client, note, table_name, operation, row_count, summary)
  values (sid, _hdr(h, 'x-session-url'), _hdr(h, 'x-client'), _hdr(h, 'x-change-note'),
          TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME, TG_OP, n, summ);
  return null;
end $$;

-- Attach to every data table (transition tables need one trigger per event).
do $$
declare t text;
begin
  foreach t in array array['securities','prices_daily','index_membership','picks',
                           'alpha_picks_positions','fundamentals','data_files','analysis_results',
                           'data_quality_issues'] loop
    execute format('drop trigger if exists %I on %I', t || '_log_ins', t);
    execute format('drop trigger if exists %I on %I', t || '_log_upd', t);
    execute format('drop trigger if exists %I on %I', t || '_log_del', t);
    execute format('create trigger %I after insert on %I referencing new table as new_rows for each statement execute function log_data_change()', t || '_log_ins', t);
    execute format('create trigger %I after update on %I referencing new table as new_rows for each statement execute function log_data_change()', t || '_log_upd', t);
    execute format('create trigger %I after delete on %I referencing old table as old_rows for each statement execute function log_data_change()', t || '_log_del', t);
  end loop;
end $$;

-- Backfill: writes made on 2026-11-17 by session_015WxbNh8Xiuo3YRZcEtSV1k (before this log existed).
insert into data_change_log (changed_at, session_id, session_url, client, note, table_name, operation, row_count, summary)
select * from (values
  ('2026-11-17T01:31:13Z'::timestamptz, 'session_015WxbNh8Xiuo3YRZcEtSV1k', 'https://claude.ai/code/session_015WxbNh8Xiuo3YRZcEtSV1k',
   'scratchpad/fetch_etfs.py', 'backfilled: new ETF securities for AP webinar fact-check', 'public.securities', 'INSERT', 8::bigint,
   '{"symbol":{"sample":["IUSG","JGRO","QQQ","SCHG","SOXX","TCHP","VLUE","VUG"]},"id":{"min":"2014","max":"2024"}}'::jsonb),
  ('2026-11-17T01:31:40Z'::timestamptz, 'session_015WxbNh8Xiuo3YRZcEtSV1k', 'https://claude.ai/code/session_015WxbNh8Xiuo3YRZcEtSV1k',
   'scratchpad/fetch_etfs.py', 'backfilled: Yahoo daily history; only dates missing in DB were inserted, existing rows untouched', 'public.prices_daily', 'INSERT', 50222::bigint,
   '{"source":{"sample":["yahoo"]},"security_id":{"sample":[113,2009,2010,2011,2014,2015,2016,2020,2021,2022,2023,2024]},"date":{"min":"2000-01-03","max":"2026-11-13"}}'::jsonb),
  ('2026-11-17T01:35:21Z'::timestamptz, 'session_015WxbNh8Xiuo3YRZcEtSV1k', 'https://claude.ai/code/session_015WxbNh8Xiuo3YRZcEtSV1k',
   'inline python', 'backfilled: AP webinar 2026-11-03 fact-check', 'public.analysis_results', 'INSERT', 1::bigint,
   '{"id":{"min":"2","max":"2"},"analysis":{"sample":["alpha_picks_webinar_2026_11_03_factcheck"]}}'::jsonb)
) v
where not exists (select 1 from data_change_log where note like 'backfilled:%' and session_id = 'session_015WxbNh8Xiuo3YRZcEtSV1k');

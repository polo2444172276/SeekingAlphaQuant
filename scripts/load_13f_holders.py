"""13F holder counts per CUSIP per quarter, from SEC Form 13F data sets.

Source: https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets
(one ZIP per filing window). For every window since 2021Q1 the ZIP is
downloaded to a work dir, reduced to (filer CIK, report period, filing date,
CUSIP, shares) for original 13F-HR filings (no amendments, no put/call rows,
share amounts only), and deleted.

Then per (CUSIP, report period):
  n_holders     distinct 13F filers holding it
  shares        total shares held by 13F filers
  n_new / n_exit / n_add / n_trim
                vs the previous quarter, among filers that filed both quarters
                (n_new: held now, not before; n_exit: held before, not now)
  first_filed / deadline_filed_share
                first filing date seen, and share of holders whose filing was
                in by quarter end + 45 days (point-in-time use: use a period
                only after its deadline)

Output: Parquet us/13f/holders_by_cusip/period=YYYYQn.parquet in bucket
market-data (+ data_files rows), and us/13f/cusip_map.parquet (ticker <-> CUSIP
from FMP profiles, for the tickers passed with --map).

    python scripts/load_13f_holders.py WORKDIR [--map TICKERS_FILE]
"""
import glob
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile

import duckdb
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

UA = {"User-Agent": "research-script/1.0 (contact: admin@example.com)"}
INDEX = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"


def get(url, path=None):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
                if path is None:
                    return r.read()
                with open(path, "wb") as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
                return path
        except Exception:  # noqa: BLE001
            if a == 4:
                raise
            time.sleep(5 * (a + 1))


def windows():
    html = get(INDEX).decode()
    links = sorted(set(re.findall(r'href="(/files/[^"]*form13f\.zip)"', html)))

    def key(u):
        m = re.search(r"(\d{4})q(\d)_form13f", u)
        if m:
            return f"{m[1]}{int(m[2]) * 3 - 2:02d}"
        m = re.search(r"\d{2}([a-z]{3})(\d{4})-", u)
        mon = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"].index(m[1]) + 1
        return f"{m[2]}{mon:02d}"
    return sorted((key(u), u) for u in links if key(u) >= "202101")


def reduce_zip(url, work):
    name = url.rsplit("/", 1)[1].replace(".zip", "")
    out = os.path.join(work, f"pairs_{name}.parquet")
    if os.path.exists(out):
        return out
    zp = os.path.join(work, name + ".zip")
    if not os.path.exists(zp):
        get("https://www.sec.gov" + url, zp)
    tmp = os.path.join(work, name)
    os.makedirs(tmp, exist_ok=True)
    with zipfile.ZipFile(zp) as z:
        for f in ["SUBMISSION.tsv", "INFOTABLE.tsv"]:
            member = next(n for n in z.namelist() if n.rsplit("/", 1)[-1].upper() == f.upper())
            with z.open(member) as src, open(os.path.join(tmp, f), "wb") as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
    os.remove(zp)
    opts = "delim='\t', header=true, all_varchar=true, quote='', escape='', ignore_errors=true"
    duckdb.sql(f"""
        copy (
          select s.CIK as cik,
                 strptime(s.PERIODOFREPORT, '%d-%b-%Y')::date as period,
                 strptime(s.FILING_DATE, '%d-%b-%Y')::date as filing_date,
                 s.ACCESSION_NUMBER as accession,
                 upper(i.CUSIP) as cusip,
                 any_value(i.NAMEOFISSUER) as issuer,
                 sum(try_cast(i.SSHPRNAMT as double)) as shares
          from read_csv('{tmp}/SUBMISSION.tsv', {opts}) s
          join read_csv('{tmp}/INFOTABLE.tsv', {opts}) i using (ACCESSION_NUMBER)
          where s.SUBMISSIONTYPE = '13F-HR' and coalesce(i.PUTCALL, '') = '' and i.SSHPRNAMTTYPE = 'SH'
          group by all
        ) to '{out}' (format parquet)""")
    for f in glob.glob(f"{tmp}/*"):
        os.remove(f)
    os.rmdir(tmp)
    return out


def aggregate(work):
    con = duckdb.connect()
    con.sql(f"""
      create table p as
      with a as (select * from read_parquet('{work}/pairs_*.parquet')),
      last as (select cik, period, max(accession) as accession from a group by all)
      select a.* from a join last using (cik, period, accession)""")
    con.sql("""
      create table q as
      select *, period + interval 45 day as deadline,
             dense_rank() over (order by period) as pn from p
      where extract(month from period + interval 1 day) in (1, 4, 7, 10)""")   # true quarter ends only
    con.sql("create table filers as select distinct cik, pn from q")
    return con.sql("""
      with cur as (select cusip, pn, period, cik, shares, filing_date, deadline, issuer from q),
      both_ as (select f1.cik, f1.pn from filers f1 join filers f0 on f0.cik = f1.cik and f0.pn = f1.pn - 1),
      prev as (select cusip, pn + 1 as pn, cik, shares as shares0 from q),
      j as (
        select coalesce(c.cusip, p.cusip) as cusip, coalesce(c.pn, p.pn) as pn, coalesce(c.cik, p.cik) as cik,
               c.shares, p.shares0, c.filing_date, c.deadline, c.period, c.issuer
        from cur c full join prev p on c.cusip = p.cusip and c.pn = p.pn and c.cik = p.cik
        where coalesce(c.pn, p.pn) <= (select max(pn) from q))
      select j.cusip, j.pn,
             max(j.period) as period, any_value(j.issuer) as issuer,
             count(j.shares) as n_holders, sum(j.shares) as shares,
             count(*) filter (where j.shares is not null and j.shares0 is null and b.cik is not null) as n_new,
             count(*) filter (where j.shares is null and j.shares0 is not null and b.cik is not null) as n_exit,
             count(*) filter (where j.shares > j.shares0 and b.cik is not null) as n_add,
             count(*) filter (where j.shares < j.shares0 and b.cik is not null) as n_trim,
             min(j.filing_date) as first_filed,
             avg(case when j.shares is not null then (j.filing_date <= j.deadline)::int end) as deadline_filed_share
      from j left join both_ b on b.cik = j.cik and b.pn = j.pn
      group by j.cusip, j.pn
      having count(j.shares) > 0""").df()


def cusip_map(tickers):
    rows = []
    for t in tickers:
        req = urllib.request.Request(f"https://financialmodelingprep.com/stable/profile?symbol={t}",
                                     headers={"apikey": "proxy-injected"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                js = json.load(r)
            if js and js[0].get("cusip"):
                rows.append({"symbol": t, "cusip": js[0]["cusip"].upper(), "name": js[0].get("companyName")})
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.05)
    return pd.DataFrame(rows)


def put(df, path, kind, period=None):
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    data = buf.getvalue()
    with db.change_note(f"13F holder counts from SEC Form 13F data sets: {path}"):
        db.upload(path, data)
        rec = {"path": path, "market": "US", "kind": kind, "rows": len(df),
               "sha256": hashlib.sha256(data).hexdigest()}
        if period is not None:
            rec.update({"year": period.year, "min_date": str(period.date()), "max_date": str(period.date())})
        db.upsert("data_files", [rec], on_conflict="path")


def main():
    work = sys.argv[1]
    os.makedirs(work, exist_ok=True)
    for k, u in windows():
        t0 = time.time()
        reduce_zip(u, work)
        print(f"  {k} {u.rsplit('/', 1)[1]} {time.time() - t0:.0f}s", file=sys.stderr)
    agg = aggregate(work)
    agg["period"] = pd.to_datetime(agg.period)
    agg = agg.drop(columns="pn")
    for per, g in agg.groupby("period"):
        q = (per.month - 1) // 3 + 1
        put(g.reset_index(drop=True), f"us/13f/holders_by_cusip/period={per.year}Q{q}.parquet", "13f_holders", per)
    agg.to_parquet(os.path.join(work, "holders_by_cusip.parquet"), index=False)
    if "--map" in sys.argv:
        tick = [t.strip() for t in open(sys.argv[sys.argv.index("--map") + 1]) if t.strip()]
        m = cusip_map(tick)
        m.to_parquet(os.path.join(work, "cusip_map.parquet"), index=False)
        put(m, "us/13f/cusip_map.parquet", "13f_cusip_map")
    print(agg.groupby("period").agg(cusips=("cusip", "size"), holders=("n_holders", "sum")).tail(25))


if __name__ == "__main__":
    main()

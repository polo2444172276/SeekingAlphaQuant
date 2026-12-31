"""Inputs for scripts/semis_index_backtest.py (SMH / MVIS US Listed Semiconductor 25 back-test).

Steps (python scripts/semis_index_data.py [store|universe|eod|sec|amv|all]):
  store     download EODHD raw parts (exchange=US prices + fundamentals) from Supabase Storage
  universe  semiconductor candidates (EODHD tags + delisted names) -> work/cands_info.csv, work/sec_need.csv
  eod       benchmarks / extras from EODHD (about 12 credits, cached)
  sec       shares outstanding from SEC 10-K/10-Q/20-F cover pages + dei:EntityCommonStockSharesOutstanding
            for names without an EODHD share history (data.sec.gov / www.sec.gov, generic User-Agent,
            <= 8 req/s, responses cached) -> work/sec_shares_raw.csv
  amv       'aggregate market value held by non-affiliates' from cached 10-K covers -> work/sec_amv.csv
Working directory: $SEMIS_WORK (default: the session scratchpad). Parsed SEC outputs are also committed in
data/semis_backtest/inputs/.
"""
import json, os, re, sys, time, html, threading
import pandas as pd, requests
B=os.environ.get('SEMIS_WORK','/tmp/claude-0/s/969588396201/scratchpad/semis/').rstrip('/')+'/'
C=B+'cache/sec/'; os.makedirs(C,exist_ok=True)
S=requests.Session(); S.headers['User-Agent']='semis-backtest research admin@example.com'
S.verify='/root/.ccr/ca-bundle.crt'
lock=threading.Lock(); last=[0.0]
def get(url, rng=None, cache=None):
    if cache and os.path.exists(cache): return open(cache,'rb').read()
    for a in range(5):
        with lock:
            w=0.12-(time.time()-last[0])
            if w>0: time.sleep(w)
            last[0]=time.time()
        try:
            r=S.get(url,headers={'Range':f'bytes=0-{rng}'} if rng else {},timeout=60)
        except Exception: time.sleep(2**a); continue
        if r.status_code in (200,206):
            if cache: open(cache,'wb').write(r.content)
            return r.content
        if r.status_code==404: return b''
        time.sleep(2**a)
    return b''
FORMS={'10-K','10-K405','10-Q','10-KT','20-F','40-F','10-K/A','10-QSB','10-KSB'}
NUM=re.compile(r'(?<![\$\d,.])(\d{1,3}(?:,\d{3}){2,}|\d{7,})(?![\d,]*\s*(?:\)|%))')
SHR=re.compile(r'(?<![\$\d,.])(\d{1,3}(?:,\d{3}){2,}|\d{7,}|\d+(?:\.\d+)?\s*million)\s+(?:issued and outstanding\s+)?(?:\w+\s+){0,3}?(?:shares|ordinary shares|common shares)',re.I)
def _val(s):
    s=s.lower().replace(',','')
    return int(float(s.replace('million','').strip())*1e6) if 'million' in s else int(s)
def parse(txt):
    t=html.unescape(re.sub(r'<[^>]+>',' ',txt)); t=re.sub(r'&#\d+;|&nbsp;',' ',t); t=re.sub(r'\s+',' ',t)
    t=t[:80000]
    for m in re.finditer(r'outstanding',t,re.I):
        if True:
            lo=max(0,m.start()-350); win=t[lo:m.start()+450]
            sh=[(n.start(),_val(n.group(1))) for n in SHR.finditer(win)]
            sh=[x for x in sh if x[1]>=1_000_000]
            if re.search(r'class b',win,re.I) and len(sh)>=2:
                return sh[0][1]+sh[1][1]
            if sh:
                k=m.start()-lo
                return sorted(sh,key=lambda x:abs(x[0]-k))[0][1]
            nums=[]
            for n in NUM.finditer(win):
                v=int(n.group(1).replace(',',''))
                if '$' in win[max(0,n.start()-3):n.start()] or 1900<=v<=2030 or v<1_000_000: continue
                nums.append((abs(n.start()-(m.start()-lo)),v))
            if nums:
                nums.sort(); return nums[0][1]
    return None
def one(cik):
    cik=int(cik); out=[]
    sub=json.loads(get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json',cache=C+f'sub_{cik}.json') or b'{}')
    if not sub: return out
    blocks=[sub['filings']['recent']]
    for f in sub['filings'].get('files',[]):
        blocks.append(json.loads(get('https://data.sec.gov/submissions/'+f['name'],cache=C+f['name']) or b'{}'))
    fil=[]
    for b in blocks:
        if not b: continue
        for i,form in enumerate(b['form']):
            if form in FORMS and '1998-06-01'<=b['filingDate'][i]<='2012-12-31':
                fil.append((b['filingDate'][i],form,b['accessionNumber'][i],b['primaryDocument'][i],b.get('reportDate',['']*len(b['form']))[i]))
    for fd,form,acc,doc,rd in fil:
        a=acc.replace('-','')
        url=f'https://www.sec.gov/Archives/edgar/data/{cik}/{a}/{doc}' if doc else f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc}.txt'
        raw=get(url,rng=120000,cache=C+f'doc_{cik}_{a}.bin')
        try: v=parse(raw.decode('latin1'))
        except Exception: v=None
        out.append(dict(cik=cik,filing_date=fd,form=form,report_date=rd,acc=acc,shares=v))
    # XBRL dei
    cf=get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/dei/EntityCommonStockSharesOutstanding.json',cache=C+f'dei_{cik}.json')
    if cf:
        try:
            d=json.loads(cf)
            for u,vals in d['units'].items():
                for x in vals: out.append(dict(cik=cik,filing_date=x.get('filed'),form='dei:'+x.get('form',''),report_date=x.get('end'),acc=x.get('accn'),shares=x.get('val')))
        except Exception: pass
    return out
def scrape():
    need=pd.read_csv(B+'work/sec_need.csv')
    ciks=sorted(set(int(c) for c in need.cik.dropna()))
    import concurrent.futures as cf
    rows=[]
    with cf.ThreadPoolExecutor(4) as ex:
        for i,r in enumerate(ex.map(one,ciks)):
            rows+=r
            if i%10==0: print(i,len(rows),flush=True)
    pd.DataFrame(rows).to_csv(B+'work/sec_shares_raw.csv',index=False)
    print('done',len(rows))

MON=r'(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan\.?|Feb\.?|Mar\.?|Apr\.?|Jun\.?|Jul\.?|Aug\.?|Sep\.?|Sept\.?|Oct\.?|Nov\.?|Dec\.?)\s+\d{1,2},?\s+\d{4}'
def parse_amv(txt):
    t=html.unescape(re.sub(r'<[^>]+>',' ',txt)); t=re.sub(r'&#\d+;|&nbsp;',' ',t); t=re.sub(r'\s+',' ',t)[:80000]
    m=re.search(r'aggregate market value',t,re.I)
    if not m: return None,None
    win=t[m.start():m.start()+700]
    v=re.search(r'\$\s*([\d,]+(?:\.\d+)?)\s*(billion|million|thousand)?',win,re.I)
    if not v: return None,None
    x=float(v.group(1).replace(',',''))
    mult={'billion':1e9,'million':1e6,'thousand':1e3}.get((v.group(2) or '').lower(),1)
    x*=mult
    dm=re.search(MON,win)
    d=None
    if dm:
        try: d=pd.Timestamp(dm.group(0).replace('.','').replace('Sept','Sep'))
        except Exception: d=None
    return x,d
def amv_all():
    raw=pd.read_csv(B+'work/sec_shares_raw.csv')
    rows=[]
    for r in raw[raw.form.isin(['10-K','10-K405','10-KT'])].itertuples():
        f=C+f"doc_{r.cik}_{str(r.acc).replace('-','')}.bin"
        if not os.path.exists(f): continue
        try: x,d=parse_amv(open(f,'rb').read().decode('latin1'))
        except Exception: continue
        if x and x>=1e7: rows.append(dict(cik=r.cik,filing_date=r.filing_date,amv=x,amv_date=d))
    pd.DataFrame(rows).to_csv(B+'work/sec_amv.csv',index=False); print(len(rows))


# ---------------- universe + price/fundamental inputs (run once before semis_index_backtest.py) ----------------
DELISTED_HITS = """ACTL_old AGR_old ALSC ALTR_old AMCC ANAD ASMI ASYT ATE ATHR_old ATMI ATML ATYT BRCM BRKS CAMD CATS1 CAVM
CHRT CMOS CNXT_old CODE CY CYMI DS1 DSPG EGLS ELNT ENTR1 ESST EXAR EZCH FCS FSL FSL_old GALT1 GNSS_old GSPN1 HITT ICST
ICST1 IDTI IKAN IRF ISIL IXYS LAVA LEVL1 LEXR LLTC LSI1 LTXC MCRL MMCN MSCC MSPD MTSN MXIM MYK NANO_old NETL_old NSM_old
NVLS1 OAKT OIIM ONNN PHTN PMCS PSEM PSMI QUAL1 RDA RFMD RMTR RTEC SEM1 SEMI_old SFUN1 SIGM SIRF SMI_old SMOD SMOD1
SNDK_old SPIL SSTI1 SUPX_old2 TLCM TMTA TQNT TRIDQ TSRA TWLL UTEK VLSI VLTR VRGY VRTA1 VSEA VTSS XICO XLNX ZILG ZRAN
BBRC_old SILI DPMI SNPS CDNS""".split()
EXTRA_EOD = ["SMH.US", "SOXX.US", "QQQ.US", "SPY.US", "SOX.INDX", "IFNNY.US", "ARM.LSE", "GBPUSD.FOREX",
             "ALSC.US", "SIGM.US", "TRIDQ.US", "IRX.INDX"]


def download_store():
    """EODHD raw parts for exchange=US (prices + fundamentals) from Supabase Storage -> B/raw/."""
    import concurrent.futures as cf
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    from seekingalpha_quant.data import supabase_db as db

    def ls(p):
        return db._req("POST", "/storage/v1/object/list/market-data", json={"prefix": p, "limit": 1000}).json()
    jobs = []
    for kind, p in (("eod", "eodhd/eod/exchange=US/"), ("fund", "eodhd/fundamentals/exchange=US/")):
        os.makedirs(B + "raw/" + kind, exist_ok=True)
        jobs += [(p + i["name"], B + f"raw/{kind}/" + i["name"]) for i in ls(p)]

    def get(j):
        if not os.path.exists(j[1]):
            open(j[1], "wb").write(db.download(j[0]))
    with cf.ThreadPoolExecutor(8) as ex:
        list(ex.map(get, jobs))


def build_universe():
    """Store fundamentals tagged semiconductors (GICS sub-industry / EODHD industry) + delisted names found by
    name in EODHD's delisted list -> B/work/cands_info.csv (symbol, price range, CIK, EODHD share history start)."""
    import duckdb
    c = duckdb.connect()
    rows = {}
    for sym, j in c.sql(f"select symbol, json from '{B}raw/fund/*.parquet'").fetchall():
        try:
            d = json.loads(j)
        except Exception:
            continue
        g = d.get("General") or {}
        ind, gs = g.get("Industry") or "", g.get("GicSubIndustry") or ""
        tagged = (gs in ("Semiconductors", "Semiconductor Materials & Equipment")
                  or ind in ("Semiconductors", "Semiconductor Equipment & Materials"))
        if (tagged and ind != "Solar") or sym in {s + ".US" for s in DELISTED_HITS}:
            q = (d.get("outstandingShares") or {}).get("quarterly") or {}
            qd = sorted(v["dateFormatted"] for v in q.values()) if isinstance(q, dict) else []
            rows[sym] = dict(symbol=sym, name=g.get("Name"), cik=g.get("CIK"), nq=len(qd), q0=qd[0] if qd else None)
    f = pd.DataFrame(rows.values())
    syms = ",".join(f"'{s}'" for s in f.symbol)
    px = c.sql(f"select symbol, min(date) d0, max(date) d1, avg(close*volume) adv from '{B}raw/eod/*.parquet' "
               f"where symbol in ({syms}) group by 1").df()
    m = px.merge(f, on="symbol", how="left")
    m = m[m.d1.astype(str) >= "1999-06-01"]
    os.makedirs(B + "work", exist_ok=True)
    m.to_csv(B + "work/cands_info.csv", index=False)
    need = m[(m.q0.isna() | (m.q0.astype(str) > m.d0.astype(str).clip(lower="1999-01-01"))) & m.cik.notna()]
    need[["symbol", "cik", "d0", "d1", "q0"]].to_csv(B + "work/sec_need.csv", index=False)


def fetch_extra_eod():
    """Benchmarks, SOX, T-bill, ARM (LSE) and a few names missing from the store: one EODHD credit each."""
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
    import eodhd_backfill as bf
    os.makedirs(B + "cache/eodhd", exist_ok=True)
    for s in EXTRA_EOD:
        f = B + f"cache/eodhd/eod_{s}.json"
        if not os.path.exists(f):
            json.dump(bf.api(f"eod/{s}", **{"from": "1990-01-01"}), open(f, "w"))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("store", download_store), ("universe", build_universe), ("eod", fetch_extra_eod),
                     ("sec", scrape), ("amv", amv_all)):
        if step in (name, "all"):
            fn()

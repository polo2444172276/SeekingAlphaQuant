import json, os, math, statistics as st
import pandas as pd
from math import erf, sqrt
D='/tmp/claude-0/s/112772868339/scratchpad/implied'
U=json.load(open(f'{D}/universe.json'))
RF=0.0498; ERP=0.05; FLOOR=0.07; GT=0.025; N=10; INFL=0.025
FX={}  # non-USD reporters handled by exclusion
def L(s,k):
    try: return json.load(open(f'{D}/raw/{s}_{k}.json'))
    except Exception: return None
def ncdf(x): return 0.5*(1+erf(x/sqrt(2)))
# Approximate base-rate distribution of 10y REAL sales CAGR by starting real sales (2015 $bn)
# calibrated to Base Rate Book anchors (see REPORT). (upper bound $bn, mean, sd)
BR=[(0.325,0.08,0.13),(1.5,0.06,0.10),(6,0.04,0.085),(13,0.03,0.075),(50,0.025,0.065),(1e9,0.02,0.05)]
CPI_2015_TO_NOW=1.36
def brpct(g,rev):
    real=(1+g)/(1+INFL)-1; r15=rev/1e9/CPI_2015_TO_NOW
    for ub,m,s in BR:
        if r15<ub: return 100*ncdf((real-m)/s)
def pv(revs,margins,r,gt=GT):
    v=0
    for t,(R,m) in enumerate(zip(revs,margins),1): v+=R*m/(1+r)**t
    tv=revs[-1]*margins[-1]*(1+gt)/(r-gt)
    return v+tv/(1+r)**len(revs)
def solve(f,lo,hi,target,it=100):
    flo,fhi=f(lo)-target,f(hi)-target
    if flo*fhi>0: return None
    for _ in range(it):
        mid=(lo+hi)/2; fm=f(mid)-target
        if flo*fm<=0: hi=mid
        else: lo,flo=mid,fm
    return (lo+hi)/2
BANKLIKE=('Banks','Insurance - Diversified','Insurance - Life','Insurance - Property','Insurance - Reinsurance',
 'Financial - Capital Markets','Investment - Banking','Financial - Mortgages','REIT')
KEEP_CREDIT={'V','MA','PYPL','FI','FIS','GPN','CPAY','JKHY'}
FORCE_FIN={'PFG','AMP','RJF','OPFI','SEZL','DAVE','EZPW','FINV','SNEX'}
rows=[];fin=[]
for s,meta in U.items():
    p=L(s,'profile'); ia=L(s,'inc_a'); ca=L(s,'cf_a'); iq=L(s,'inc_q'); cq=L(s,'cf_q'); bq=L(s,'bs_q'); es=L(s,'est')
    if not p or not ia or not ca: rows.append({'ticker':s,'note':'no data'}); continue
    p=p[0]; sector=p.get('sector'); ind=p.get('industry') or ''
    o={'ticker':s,'name':p.get('companyName'),'sector':sector,'industry':ind,'src':meta['src'].strip('|'),
       'mktcap':p.get('marketCap'),'price':p.get('price'),'beta':p.get('beta')}
    cur=ia[0].get('reportedCurrency')
    o['currency']=cur
    b=bq[0] if bq else {}
    debt=b.get('totalDebt') or 0; cash=b.get('cashAndShortTermInvestments') or 0
    # balance sheet currency check
    banklike=(s in FORCE_FIN) or any(ind.startswith(x) for x in BANKLIKE) or (ind=='Financial - Credit Services' and s not in KEEP_CREDIT)
    if banklike:
        eq=b.get('totalStockholdersEquity'); ni=sum(x.get('netIncome',0) for x in (iq or [])[:4]) if iq and len(iq)>=4 else ia[0].get('netIncome')
        if eq and eq>0: fin.append({'ticker':s,'industry':ind,'mktcap':o['mktcap'],'P/B':o['mktcap']/eq,'ROE_ttm':ni/eq,
            'cost_of_equity':max(FLOOR,RF+(o['beta'] or 1)*ERP)})
        o['note']='financial: P/B vs ROE'; rows.append(o); continue
    if cur!='USD': o['note']=f'non-USD reporter ({cur}) skipped'; rows.append(o); continue
    o['EV']=o['mktcap']+debt-cash; o['debt']=debt; o['cash']=cash
    # annual series (latest first)
    ca_d={x['date']:x for x in ca}
    ann=[]
    for x in ia:
        c=ca_d.get(x['date'])
        if c and x.get('revenue'): ann.append((x['date'],x['revenue'],c['operatingCashFlow']+c['capitalExpenditure'],c.get('stockBasedCompensation') or 0,c['operatingCashFlow']-min(-c['capitalExpenditure'],abs(c.get('depreciationAndAmortization') or 0))))
    if len(ann)<3: o['note']='short history'; rows.append(o); continue
    m5=[f/r for d,r,f,sb,ow in ann[:5]]; m5s=[(f-sb)/r for d,r,f,sb,ow in ann[:5]]; m5o=[ow/r for d,r,f,sb,ow in ann[:5]]
    o['owner_margin_norm']=st.median(m5o)
    o['fcf_margin_norm']=st.median(m5); o['fcf_sbc_margin_norm']=st.median(m5s)
    o['fcf_margin_min5']=min(m5); o['fcf_margin_max5']=max(m5)
    # TTM
    if iq and cq and len(iq)>=4 and len(cq)>=4:
        rq=sum(x['revenue'] for x in iq[:4]); fq=sum(x['operatingCashFlow']+x['capitalExpenditure'] for x in cq[:4])
        sbq=sum((x.get('stockBasedCompensation') or 0) for x in cq[:4])
        o['rev_ttm']=rq; o['fcf_margin_ttm']=fq/rq if rq else None; o['ttm_end']=iq[0]['date']
        o['capex_ttm']=-sum(x['capitalExpenditure'] for x in cq[:4]); o['sbc_ttm']=sbq
    else:
        o['rev_ttm']=ann[0][1]; o['fcf_margin_ttm']=ann[0][2]/ann[0][1]
    R0=o['rev_ttm']; o['rev_fy']=ann[0][1]; o['fy_end']=ann[0][0]
    # hist 5y CAGR
    if len(ann)>=6 and ann[5][1]>0: o['hist_g5']=(ann[0][1]/ann[5][1])**(1/5)-1
    else:
        k=len(ann)-1; o['hist_g5']=(ann[0][1]/ann[k][1])**(1/k)-1 if ann[k][1]>0 else None
    # rate
    beta=o['beta'] if o['beta'] is not None else 1.0
    r=max(FLOOR,RF+beta*ERP); o['wacc']=r
    # consensus
    fut=sorted([x for x in (es or []) if x['date']>ann[0][0] and x.get('revenueAvg')],key=lambda x:x['date'])
    cons=[x['revenueAvg'] for x in fut[:3]]
    o['cons_years']=len(cons); o['cons_n_analysts']=fut[0]['numAnalystsRevenue'] if fut else None
    if cons:
        o['cons_g']=(cons[-1]/ann[0][1])**(1/len(cons))-1
        o['cons_rev_last']=cons[-1]; o['cons_last_date']=fut[len(cons)-1]['date']
    m=o['fcf_margin_norm']; EV=o['EV']
    o['peak_margin_flag']= (o['fcf_margin_ttm'] is not None and m is not None and o['fcf_margin_ttm']-m>0.05 and o['fcf_margin_ttm']>1.5*max(m,0.01))
    if EV<=0: o['note']='EV<=0'; rows.append(o); continue
    def fA(g,mm): return pv([R0*(1+g)**t for t in range(1,N+1)],[mm]*N,r)
    if m>0:
        o['g_star']=solve(lambda g:fA(g,m),-0.6,1.5,EV)
    ttm_m=o['fcf_margin_ttm']
    if ttm_m and ttm_m>0: o['g_star_ttm_margin']=solve(lambda g:fA(g,ttm_m),-0.6,1.5,EV)
    if o['fcf_sbc_margin_norm']>0: o['g_star_sbc']=solve(lambda g:fA(g,o['fcf_sbc_margin_norm']),-0.6,1.5,EV)
    if o.get('g_star') is not None: o['br_pct']=brpct(o['g_star'],R0)
    if o['owner_margin_norm']>0:
        o['g_star_owner']=solve(lambda g:fA(g,o['owner_margin_norm']),-0.6,1.5,EV)
        if o['g_star_owner'] is not None: o['br_pct_owner']=brpct(o['g_star_owner'],R0)
    o['ev_fcf_ttm']=EV/(ttm_m*R0) if ttm_m and ttm_m>0 else None
    o['ev_sales']=EV/R0
    # Variant B
    if len(cons)>=2:
        k=len(cons)
        # B1: consensus revenue yrs1..k, then 2.5% growth; margin yrs1..k = norm; solve steady-state margin from k+1
        revs=cons+[cons[-1]*(1+GT)**j for j in range(1,N-k+1)]
        mB=solve(lambda mm:pv(revs,[m]*k+[mm]*(N-k),r),-1,3,EV)
        o['B_implied_ss_margin']=mB
        # B2: keep norm margin, solve revenue growth h from year k+1..10
        if m>0:
            hB=solve(lambda h:pv(cons+[cons[-1]*(1+h)**j for j in range(1,N-k+1)],[m]*N,r),-0.6,1.5,EV)
            o['B_implied_g_after']=hB
        # B3: TTM margin version (for cyclicals at peak — what market pays vs current earnings power)
        if ttm_m and ttm_m>0:
            o['B_implied_g_after_ttm_margin']=solve(lambda h:pv(cons+[cons[-1]*(1+h)**j for j in range(1,N-k+1)],[ttm_m]*N,r),-0.6,1.5,EV)
    if s=='CTVA': o['note']='2026 spin-off: price post-spin, financials pre-spin (artifact)'
    R10=0.10
    if m>0: o['g_star_r10']=solve(lambda g:pv([R0*(1+g)**t for t in range(1,N+1)],[m]*N,R10),-0.6,1.5,EV)
    if len(cons)>=2:
        k=len(cons)
        if m>0: o['B_g_after_r10']=solve(lambda h:pv(cons+[cons[-1]*(1+h)**j for j in range(1,N-k+1)],[m]*N,R10),-0.6,1.5,EV)
        if ttm_m and ttm_m>0: o['B_g_after_ttm_r10']=solve(lambda h:pv(cons+[cons[-1]*(1+h)**j for j in range(1,N-k+1)],[ttm_m]*N,R10),-0.6,1.5,EV)
        o['B_ss_margin_r10']=solve(lambda mm:pv(cons+[cons[-1]*(1+GT)**j for j in range(1,N-k+1)],[m]*k+[mm]*(N-k),R10),-1,3,EV)
    rows.append(o)
df=pd.DataFrame(rows)
g=df.get('g_star'); 
def flag(x):
    f=[]
    if pd.notna(x.get('g_star')):
        if x['br_pct']>=95 and (pd.isna(x.get('br_pct_owner')) or x['br_pct_owner']>=90) and (pd.isna(x.get('cons_g')) or x['g_star']>x['cons_g']): f.append('OPTIMISTIC')
        pess = x['g_star']<0 or (pd.notna(x.get('cons_g')) and pd.notna(x.get('hist_g5')) and x['g_star']<x['cons_g']-0.05 and x['g_star']<x['hist_g5']-0.05)
        if pess and not x['peak_margin_flag']: f.append('PESSIMISTIC')
        if pess and x['peak_margin_flag']: f.append('cheap_at_peak_margin')
    if pd.notna(x.get('g_star')) and x['br_pct']>=95 and pd.notna(x.get('br_pct_owner')) and x['br_pct_owner']<90: f.append('capex_artifact?')
    elif pd.notna(x.get('fcf_margin_norm')) and x['fcf_margin_norm']<=0: f.append('neg_norm_FCF')
    if x.get('peak_margin_flag')==True: f.append('PEAK_MARGIN')
    return '|'.join(f)
df['flags']=df.apply(flag,axis=1)
cols=['ticker','name','sector','industry','src','price','mktcap','EV','debt','cash','rev_fy','fy_end','rev_ttm','ttm_end','ev_sales','ev_fcf_ttm',
 'fcf_margin_norm','fcf_margin_ttm','fcf_sbc_margin_norm','owner_margin_norm','fcf_margin_min5','fcf_margin_max5','beta','wacc','g_star','g_star_ttm_margin','g_star_sbc','g_star_owner','br_pct_owner',
 'cons_g','cons_years','cons_n_analysts','hist_g5','br_pct','B_implied_ss_margin','B_implied_g_after','B_implied_g_after_ttm_margin','g_star_r10','B_g_after_r10','B_g_after_ttm_r10','B_ss_margin_r10','cons_last_date','peak_margin_flag','flags','note','currency']
df=df.reindex(columns=cols)
df.to_csv(f'{D}/implied_all.csv',index=False,float_format='%.4f')
pd.DataFrame(fin).to_csv(f'{D}/financials_pb_roe.csv',index=False,float_format='%.4f')
print(df['flags'].value_counts().head(20)); print(df['note'].value_counts())

"""Each Berkshire 13F holding episode: growth before/during the hold and return vs SPY.
Writes data/buffett_pit/holding_episodes.csv (case notes: data/buffett_pit/case_studies.md)."""
import pandas as pd,numpy as np,pyarrow.dataset as ds,glob
S='/tmp/claude-0/s/969588396201/scratchpad'
h=pd.read_parquet('/home/user/personalityinvestment/warren_buffett/data/holdings_quarterly.parquet')
h=h[h.eodhd_symbol.notna()&(h.put_call.fillna('').str.strip()=='')&h.cik.notna()].copy(); h['period']=pd.to_datetime(h.period)
h['sym']=h.eodhd_symbol.str.replace(r'\.US$','',regex=True)
h=h.sort_values(['cik','period'])
# split each holding into episodes: a gap of more than a year (13F has missing quarters around 1999-2000) starts a new one
gap=h.groupby('cik').period.diff().dt.days.fillna(0)>400
h['ep']=gap.groupby(h.cik).cumsum()
g=h.groupby(['cik','ep']).agg(sym=('sym','last'),name=('issuer','last'),first=('period','min'),last=('period','max'),maxw=('weight_pct','max'))
latest=h.period.max(); g['still']=g['last']==latest
g['yrs']=(g['last']-g['first']).dt.days/365.25
g=g[(g.maxw>=0.3)&(g.yrs>=2)]
t=ds.dataset(glob.glob(S+'/backfill/eod/*.parquet')).to_table(filter=ds.field('symbol').isin([s+'.US' for s in g.sym]+['SPY.US']),columns=['symbol','date','adjusted_close']).to_pandas()
t['date']=pd.to_datetime(t.date); P={s[:-3]:x.drop_duplicates('date').set_index('date').sort_index().adjusted_close for s,x in t.groupby('symbol')}
c=pd.read_parquet('data/clean/clean_yearly.parquet'); c['fe']=pd.to_datetime(c.fiscal_end)
C={s:x.set_index('fe').sort_index() for s,x in c.groupby('symbol')}
def px(s,d,tol=60):
    p=P.get(s); 
    if p is None: return np.nan
    a=p[:d]; return a.iloc[-1] if len(a) and (d-a.index[-1]).days<tol else np.nan
def cg(a,b,y): return (b/a)**(1/y)-1 if y and y>0.9 and a>0 and b>0 else np.nan
def avg(x,col,d,n=2,back=0):
    a=x[col][:d].dropna(); a=a[a!=0]
    if back: a=a.iloc[:-back] if len(a)>back else a.iloc[:0]
    return (a.iloc[-n:].mean(), a.index[-1]) if len(a)>=n else (np.nan,None)
rows=[]
for (cik,ep),r in g.iterrows():
    s=r.sym; x=C.get(s)
    f,l=r['first'],r['last']
    rec=dict(sym=s,name=r['name'][:28],buy=f.year,sold=('held' if r.still else l.year),yrs=round(r.yrs,1),maxw=r.maxw)
    rec['tsr']=cg(px(s,f),px(s,l),r.yrs); rec['spy']=cg(px('SPY',f),px('SPY',l),r.yrs); rec['excess']=rec['tsr']-rec['spy']
    if x is not None:
        x=x[~x.index.duplicated()]
        # before purchase: 5y revenue CAGR (fiscal years ending before the buy quarter)
        pre=x[x.index<=f]
        if len(pre)>=6:
            rec['rev_pre5']=cg(pre.revenue.iloc[-6],pre.revenue.iloc[-1],5)
            rec['rev_size_bn']=pre.revenue.iloc[-1]/1e9
            ni=pre.net_income.iloc[-3:].mean(); sh=pre.shares.iloc[-1]; p=px(s,f)
            # split-restated shares: use adjusted price ratio vs current close is unknown; P/E from mcap at fiscal-end using adjusted is biased by dividends; skip PE
        dur=x[(x.index>f-pd.Timedelta(days=365))&(x.index<=l)]
        if len(dur)>=3:
            y=(dur.index[-1]-dur.index[0]).days/365.25
            rec['rev_dur']=cg(dur.revenue.iloc[0],dur.revenue.iloc[-1],y)
            n0=dur.net_income.iloc[:2].mean()/dur.shares.iloc[:2].mean(); n1=dur.net_income.iloc[-2:].mean()/dur.shares.iloc[-2:].mean()
            rec['eps_dur']=cg(n0,n1,y-1)
    rows.append(rec)
o=pd.DataFrame(rows).sort_values('buy')
o.to_csv('data/buffett_pit/holding_episodes.csv',index=False)
pd.set_option('display.width',250); pd.set_option('display.max_rows',300)
print(len(o)); print(o.round(3).to_string(index=False))

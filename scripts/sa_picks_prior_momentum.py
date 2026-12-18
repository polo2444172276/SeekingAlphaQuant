"""Pre-pick momentum of SA picks: S&P 500 percentile of each pick's trailing 12-1 / 6 / 3 / 1-month return and distance from 52-week high, measured the day before entry. Universe = S&P 500 Parquet files (download to PQ first). Writes data/steve_cress/sa_picks_prior_momentum.csv."""
import sys, duckdb, pandas as pd, numpy as np
sys.path.insert(0,'scripts')
import alpha_picks_prices as app
PQ = sys.argv[1] + '/*.parquet'  # dir with us/sp500/prices_daily year files
u=duckdb.sql(f"select symbol,date,adj_close from '{PQ}'").df()
U=u.pivot(index='date',columns='symbol',values='adj_close').sort_index(); U.index=pd.to_datetime(U.index)
lots=pd.read_csv('data/steve_cress/sa_picks_12m_lots.csv')
px=app.load(sorted(set(lots.ticker)|{'SPY','SPMO'}),start='2020-12-01')
days=U.index
def tr(s,i,a,b):  # return from day i-a to i-b
    if i-a<0: return np.nan
    x0=s.iloc[i-a]; x1=s.iloc[i-b]; return x1/x0-1
rows=[]
for _,l in lots.iterrows():
    e=pd.Timestamp(l.picked)
    # signal date: day before entry (info available at publication)
    i=days.searchsorted(e)-1
    d=days[i]
    s=px[l.ticker].reindex(days).ffill()
    r={'src':l.src,'list':l.list,'ticker':l.ticker,'picked':l.picked,'ret_12m':l.ret_12m}
    for name,a,b in [('m12_1',252,21),('m6',126,0),('m3',63,0),('m1',21,0)]:
        x=tr(s,i,a,b)
        if i-a<0 or np.isnan(x): r[name]=np.nan; r[name+'_pct']=np.nan; continue
        cs=(U.iloc[i-b]/U.iloc[i-a]-1).dropna()
        r[name]=x; r[name+'_pct']=(cs<x).mean()
    w=s.iloc[max(0,i-251):i+1]; r['off_52w_high']=s.iloc[i]/w.max()-1
    wu=U.iloc[max(0,i-251):i+1]; cu=(U.iloc[i]/wu.max()-1).dropna(); r['off_high_pct']=(cu<r['off_52w_high']).mean()
    rows.append(r)
R=pd.DataFrame(rows)
R.to_csv('data/steve_cress/sa_picks_prior_momentum.csv',index=False,float_format='%.4f')
pd.set_option('display.width',200)
c=['m12_1_pct','m6_pct','m3_pct','m1_pct','off_high_pct']
print('mean S&P500 percentile of pre-pick return (50=median stock):')
print((R.groupby('src')[c].mean()*100).round(0))
print((R[c].mean()*100).round(0).to_dict())
print('share of picks in top 30% / bottom 30% by 12-1 momentum:')
print(R.groupby('src').m12_1_pct.agg(top30=lambda s:(s>=.7).mean(),bottom30=lambda s:(s<.3).mean(),n='count').round(2))
print('median off 52w high:',R.groupby('src').off_52w_high.median().round(3).to_dict(), ' within 10% of high:',R.groupby('src').off_52w_high.apply(lambda s:(s>-.1).mean()).round(2).to_dict())
print('median raw trailing returns:'); print(R.groupby('src')[['m12_1','m6','m3']].median().round(3))
print('by year (12-1 pct mean):'); print((R.groupby(R.picked.str[:4])[['m12_1_pct','m6_pct']].mean()*100).round(0))
d=R.dropna(subset=['ret_12m','m12_1_pct'])
d['q']=pd.qcut(d.m12_1_pct,3,labels=['low','mid','high'])
print('next-12m return by prior-momentum tercile among picks:'); print(d.groupby('q',observed=True).ret_12m.agg(['count','mean','median']).round(3))
print("spearman(prior 12-1 pct, next 12m ret)=", round(d.m12_1_pct.rank().corr(d.ret_12m.rank()), 3))

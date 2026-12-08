"""Letter-era (1977-1997) Berkshire holding episodes, joined to their 13F continuation."""
import json, numpy as np, pandas as pd, pyarrow.dataset as ds, glob
S='/tmp/claude-0/s/969588396201/scratchpad'
h=pd.read_parquet('/home/user/personalityinvestment/warren_buffett/data/holdings_quarterly.parquet')
h['period']=pd.to_datetime(h.period)
K={ # issuer -> key
'The Washington Post Company Class B':'WPO','The Washington Post Company':'WPO',
'Government Employees Insurance Company Common Stock':'GEICO','GEICO Corp. (Common Stock)':'GEICO','GEICO Corporation':'GEICO','GEICO Corp':'GEICO',
'Government Employees Insurance Company Convertible Preferred':None,
'The Interpublic Group of Companies, Inc':'IPG','Interpublic Group of Companies, Inc':'IPG',
'Knight-Ridder Newspapers, Inc':'KRN','Capital Cities Communications, Inc':'CCB77','Capital Cities/ABC, Inc':'CCB',
'Kaiser Aluminum& Chemical Corporation':'KLU','Kaiser Aluminum and Chemical Corporation':'KLU','Kaiser Aluminum & Chemical Corp':'KLU',
'Ogilvy & Mather International, Inc':'OGIL','Ogilvy & Mather International':'OGIL','Ogilvy & Mather Intl. Inc':'OGIL','Ogilvy & Mather International Inc':'OGIL',
'SAFECO Corporation':'SAFC','American Broadcasting Companies, Inc':'ABC','Handy & Harman':'HNH','Affiliated Publications, Inc':'AFP',
'General Foods, Inc':'GF','General Foods Corporation(a)':'GF','General Foods Corporation':'GF','Media General, Inc':'MEG','Media General':'MEG',
'F. W. Woolworth Company':'Z','E W Woolworth Company':'Z','Pinkertons, Inc':'PKT','Aluminum Company of America':'AA','Cleveland-Cliffs Iron Company':'CLF',
'R. J. Reynolds Industries':'RJR','R. J. Reynolds Industries, Inc':'RJR','R. J. Reynolds Industries, Inc.(a)':'RJR','Time, Inc':'TL',
'The Coca-Cola Company':'KO','The Coca-Cola Co':'KO','Federal Home Loan Mortgage Corp':'FRE','Federal Home Loan Mortgage Corp. ("Freddie Mac")':'FRE','Freddie Mac':'FRE',
'Federal Home Loan Mortgage Corporation Preferred*':'FRE','Wells Fargo & Company':'WFC','The Gillette Company':'G','General Dynamics Corp':'GD',
'American Express Company':'AXP','Gannett Co., Inc':'GCI','The Walt Disney Company':'DIS',"McDonald's Corporation":'MCD','PNC Bank Corporation':'PNC',
'Exxon Corporation':'XOM','Beatrice Companies, Inc':'BRY','Amerada Hess':'HES','Travelers Group Inc':'TRAV','Guinness PLC':'GUIN'}
NAME={'WPO':'华盛顿邮报','GEICO':'GEICO 保险','IPG':'Interpublic 广告','KRN':'Knight-Ridder 报业','CCB':'首都城市/ABC','KLU':'Kaiser 铝业','OGIL':'奥美广告',
'SAFC':'SAFECO 保险','ABC':'ABC 电视网','HNH':'Handy & Harman（贵金属加工）','AFP':'Affiliated Publications（波士顿环球报）','GF':'General Foods 食品','MEG':'Media General 报业',
'Z':'Woolworth 百货','PKT':'Pinkerton 保安','AA':'美国铝业','CLF':'Cleveland-Cliffs 铁矿','RJR':'雷诺烟草','TL':'时代公司','KO':'可口可乐','FRE':'房地美','WFC':'富国银行',
'G':'吉列','GD':'通用动力','AXP':'美国运通','GCI':'甘尼特报业','DIS':'迪士尼','MCD':'麦当劳','PNC':'PNC 银行','XOM':'埃克森','BRY':'Beatrice 食品','HES':'Amerada Hess','TRAV':'Travelers','GUIN':'健力士'}
EOD={'IPG':'IPG','KO':'KO','WFC':'WFC','GD':'GD','AXP':'AXP','DIS':'DIS','MCD':'MCD','PNC':'PNC','XOM':'XOM','AA':'AA','CLF':'CLF','HES':'HES'}
CONT={'WPO':'0000104889','KO':'0000021344','WFC':'0000072971','AXP':'0000004962','FRE':'FMCC','G':'G_old','GCI':'GCI_old','DIS':'DIS','GD':'0000040533'}
l=h[h.source=='letter'].copy(); l['key']=l.issuer.map(K); l=l[l.key.notna()]
l['y']=l.period.dt.year; l['px']=l.value_usd/l.shares
# Shiller monthly: TR index and price index; after 2023-06 chain SPY
sh=pd.read_csv(S+'/dl/dam/shiller_pd.csv'); sh['m']=(sh.Date*100).round().astype(int)
sh['tr']=(1+(sh.P.pct_change().fillna(0))+sh.D.shift(1).fillna(sh.D)/12/sh.P.shift(1).fillna(sh.P)).cumprod()
def bench(y, tr=True):
    r=sh[sh.m==y*100+12]; return float(r.tr.iloc[0] if tr else r.P.iloc[0]) if len(r) else np.nan
def eod(sym):
    d=pd.DataFrame(json.load(open(f'{S}/letter/eod/{sym}.json'))); d['date']=pd.to_datetime(d.date); return d.set_index('date').adjusted_close
def ye(series,y):
    a=series[:f'{y}-12-31']; return a.iloc[-1] if len(a) and a.index[-1].year==y else np.nan
spy=eod('SPY')
# 13F continuation: total return from 1997-12-31 to last 13F date (backfill / letter eod), vs SPY
bf=ds.dataset(glob.glob(S+'/backfill/eod/*.parquet'))
def px13(sym):
    t=bf.to_table(filter=ds.field('symbol')==sym+'.US',columns=['date','adjusted_close']).to_pandas()
    t['date']=pd.to_datetime(t.date); return t.drop_duplicates('date').set_index('date').sort_index().adjusted_close
rows=[]
for key,g in l.groupby('key'):
    ys=sorted(set(g.y)); 
    # episodes: gaps of more than 3 years split
    eps=[[ys[0]]]
    for y in ys[1:]:
        (eps[-1].append(y) if y-eps[-1][-1]<=3 else eps.append([y]))
    for e in eps:
        y0,y1=e[0],e[-1]
        gg=g[g.y.between(y0,y1)].groupby('y').agg(px=('px','mean'),sh=('shares','sum'),w=('weight_pct','max'))
        s_idx=1.0; b_idx=1.0; po=0
        ser=eod(EOD[key]) if key in EOD else None
        prev=None
        for y in range(y0+1,y1+1):
            if ser is not None and ye(ser,y-1)==ye(ser,y-1) and ye(ser,y)==ye(ser,y):
                s_idx*=ye(ser,y)/ye(ser,y-1); b_idx*=bench(y)/bench(y-1); continue
            if y in gg.index and (y-1) in gg.index:
                p0,p1=gg.px[y-1],gg.px[y]; r=gg.sh[y]/gg.sh[y-1]
                for k in (2,3,4,5,1.5,10):
                    if abs(r/k-1)<0.01 and 0.25<p1*k/p0<4 and p1/p0<0.75: p1*=k
                s_idx*=p1/p0; b_idx*=bench(y,False)/bench(y-1,False); po+=1
            elif y in gg.index or (y-1) in gg.index:
                # letter skipped a year: two-year step
                if y in gg.index and (y-2) in gg.index:
                    s_idx*=gg.px[y]/gg.px[y-2]; b_idx*=bench(y,False)/bench(y-2,False); po+=1
        end=str(y1); cont=None
        if y1>=1996 and key in CONT:
            c=CONT[key]
            ep13=h[(h.cik==c)|(h.eodhd_symbol==c+'.US')].sort_values('period') if c.startswith('0') else h[h.eodhd_symbol==c+'.US'].sort_values('period')
            if len(ep13):
                gap=ep13.period.diff().dt.days.fillna(0)>400; ep13=ep13[gap.cumsum()==0]
                last=ep13.period.max(); sym=ep13.eodhd_symbol.dropna().iloc[-1][:-3]
                p=px13(sym)
                a=p[:'1997-12-31']; b=p[:last]
                if len(a) and len(b) and (pd.Timestamp('1997-12-31')-a.index[-1]).days<20:
                    s_idx*=b.iloc[-1]/a.iloc[-1]; b_idx*=spy[:last].iloc[-1]/spy[:'1997-12-31'].iloc[-1]
                elif ser is not None:
                    s_idx*=ser[:last].iloc[-1]/ser[:'1997-12-31'].iloc[-1]; b_idx*=spy[:last].iloc[-1]/spy[:'1997-12-31'].iloc[-1]
                end=('至今' if last==h.period.max() else str(last.year)); cont=last
        yrs=((cont-pd.Timestamp(f'{y0}-12-31')).days/365.25) if cont is not None else y1-y0
        if yrs<2: continue
        rows.append(dict(key=key,name=NAME.get(key,key),buy=y0,sold=end,yrs=round(yrs,1),maxw=g[g.y.between(y0,y1)].weight_pct.max(),
            tsr=s_idx**(1/yrs)-1,bench=b_idx**(1/yrs)-1,price_only_years=po))
o=pd.DataFrame(rows); o['excess']=o.tsr-o.bench
o.to_csv('data/buffett_pit/letter_episodes.csv',index=False)
pd.set_option('display.width',200); print(o.round(3).sort_values('buy').to_string(index=False))

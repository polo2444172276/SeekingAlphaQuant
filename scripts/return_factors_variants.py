"""Variant test for scripts/return_factors_composite.py: single-factor ICs vs next-1y excess return
by half (1994-2006 / 2007-2023), all firms vs the biggest 40% by revenue, and quintile spreads for
several factor sets. Input: the panel with tradable returns that return_factors_composite.py saves
(EODDIR/../return_factors_panel.parquet; written before its profitability gate).
Usage: python scripts/return_factors_variants.py PANEL.parquet
Note: 5-year windows overlap, so the 5-year t-stats are overstated; trust the 1-year rows.
"""
import pandas as pd, numpy as np, sys
p=pd.read_parquet(sys.argv[1])
F={'cap_per_rev':-1,'fcf_ni':1,'recession_rev':1,'infl_gm_chg':1,'roic_decay':1,'accruals':-1,'log_rev':-1,
   'om_cv':-1,'loss_years':-1,'roic_med':1,'gm_med':1,'rev_g5':1,'lev':-1,'sbc_rev':-1,'share_chg5':1}
V={'all7':['cap_per_rev','fcf_ni','recession_rev','infl_gm_chg','roic_decay','accruals','log_rev'],
   'core5':['cap_per_rev','fcf_ni','recession_rev','infl_gm_chg','roic_decay'],
   'core5+quality':['cap_per_rev','fcf_ni','recession_rev','infl_gm_chg','roic_decay','roic_med','om_cv','loss_years'],
   'quality_only':['roic_med','om_cv','loss_years','gm_med']}
p['size_rank']=p.groupby('y').log_rev.rank(pct=True)
rows=[]
for f,sg in F.items():
    if f not in p: continue
    for uni,m in (('all',p.size_rank>0),('big40%',p.size_rank>0.6)):
        g=p[m&(p.y>=1994)&(p.y<=2023)]
        ic=g.groupby('y').apply(lambda d:(sg*d[f]).rank().corr(d.exc_1.rank()) if d[[f,'exc_1']].dropna().shape[0]>30 else np.nan).dropna()
        a=ic[ic.index<=2006]; b=ic[ic.index>2006]
        rows.append(dict(f=f,uni=uni,ic_94_06=a.mean(),t1=a.mean()/a.std()*len(a)**.5,ic_07_23=b.mean(),t2=b.mean()/b.std()*len(b)**.5))
print('single factors, IC vs next-1y excess (signed):');print(pd.DataFrame(rows).round(3).to_string())
out=[]
for name,fs in V.items():
    R=[]
    for f in fs: p['r_'+f]=(F[f]*p[f]).groupby(p.y).rank(pct=True); R.append('r_'+f)
    comp=p[R].mean(axis=1).where(p[R].notna().sum(axis=1)>=max(3,len(fs)//2+1))
    for uni,m in (('all',p.size_rank>0),('big40%',p.size_rank>0.6)):
        g=p[m&comp.notna()&(p.y>=1994)].assign(c=comp)
        g['q']=g.groupby('y').c.transform(lambda v:pd.qcut(v.rank(method='first'),5,labels=False)+1)
        for h,last in ((1,2024),(5,2020)):
            gg=g[g[f'exc_{h}'].notna()&(g.y<=last)]
            yq=gg.groupby(['y','q'])[f'exc_{h}'].mean().unstack()
            for lab,sub in (('94-06',yq.index<=2006),('07-',yq.index>2006)):
                d=yq[sub]; sp=d[5]-d[1]
                out.append(dict(v=name,uni=uni,h=h,per=lab,Q1=d[1].mean(),Q3=d[3].mean(),Q5=d[5].mean(),spread=sp.mean(),t=sp.mean()/sp.std()*len(sp)**.5,hit=(sp>0).mean()))
print(pd.DataFrame(out).round(3).to_string())

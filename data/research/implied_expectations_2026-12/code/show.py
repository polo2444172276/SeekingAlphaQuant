import pandas as pd,sys
pd.set_option('display.width',280); pd.set_option('display.max_rows',300); pd.set_option('display.max_columns',30)
df=pd.read_csv('implied_all.csv')
c=['ticker','industry','mktcap','rev_ttm','fcf_margin_norm','fcf_margin_ttm','fcf_sbc_margin_norm','wacc','g_star','g_star_ttm_margin','cons_g','hist_g5','br_pct','B_implied_g_after','B_implied_ss_margin','flags']
d=df[c].copy(); d['mktcap']=d.mktcap/1e9; d['rev_ttm']=d.rev_ttm/1e9
d['industry']=d['industry'].str[:20]; d['flags']=d['flags'].fillna('')
q=sys.argv[1]
if q=='opt': print(d[d['flags'].str.contains('OPTIMISTIC')].sort_values('br_pct',ascending=False).round(3).to_string())
elif q=='pess': print(d[d['flags'].str.contains('PESSIMISTIC|cheap_at')].sort_values('g_star').round(3).to_string())
else: print(d[d.ticker.isin(q.split(','))].round(3).to_string())

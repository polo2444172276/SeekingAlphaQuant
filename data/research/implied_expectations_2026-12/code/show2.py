import pandas as pd,sys
pd.set_option('display.width',300); pd.set_option('display.max_rows',300); pd.set_option('display.max_columns',40)
df=pd.read_csv('/tmp/claude-0/s/112772868339/scratchpad/implied/implied_all.csv'); df['flags']=df['flags'].fillna('')
c=['ticker','mktcap','rev_ttm','ev_fcf_ttm','fcf_margin_norm','owner_margin_norm','fcf_margin_ttm','wacc','g_star','g_star_owner','g_star_ttm_margin','cons_g','hist_g5','br_pct','br_pct_owner','B_implied_g_after','B_implied_g_after_ttm_margin','B_implied_ss_margin','g_star_r10','B_g_after_r10','B_g_after_ttm_r10','flags']
d=df[c].copy(); d['mktcap']/=1e9; d['rev_ttm']/=1e9
q=sys.argv[1]
if q=='opt': d=d[d['flags'].str.contains('OPTIMISTIC')].sort_values('br_pct_owner',ascending=False)
else: d=d[d.ticker.isin(q.split(','))]
print(d.round(3).to_string())

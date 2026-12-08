"""Test growth_signals panel: does each signal (known at t) predict growth t..t+5?
Yearly Spearman rank correlation (information coefficient) averaged over years, its t-stat across years,
and the median outcome in the top vs bottom quintile. Non-financial firms (general, cyclical branches)."""
import numpy as np, pandas as pd
p = pd.read_parquet('data/growth_signals/panel.parquet')
p = p[p.branch.isin(['general', 'cyclical']) & p.eps_f5.notna()]
for col in ['eps_f5', 'rev_f5']:
    p[col] = p[col].clip(p[col].quantile(0.01), p[col].quantile(0.99))
SIG = ['gm_med', 'gm_std', 'gm_min', 'infl_gm_chg', 'recession_rev', 'gm_vs_ind', 'om_med', 'om_vs_ind',
       'roic_med', 'roic_hi', 'ind_hhi', 'ind_roic', 'ind_g5', 'share', 'share_chg5', 'rel_size', 'log_rev',
       'rev_g5', 'rev_g10', 'rev_pos', 'decel', 'eps_g5_past', 'reinv_rate', 'sust_g', 'capex_rev', 'capex_dna',
       'cap_per_rev', 'accruals', 'lev', 'acq_share']
p = p[(p.y >= 1994) & (p.y <= 2020)]
res = []
for s in SIG:
    for out in ['eps_f5', 'rev_f5']:
        ics = []
        for y, g in p.groupby('y'):
            z = g[[s, out]].dropna()
            if len(z) >= 50: ics.append(z[s].rank().corr(z[out].rank()))
        z = p[[s, out]].dropna()
        q = z.groupby(pd.qcut(z[s].rank(method='first'), 5, labels=False))[out].median()
        res.append(dict(signal=s, outcome=out, n=len(z), years=len(ics), ic=np.mean(ics),
                        t=np.mean(ics) / (np.std(ics, ddof=1) / np.sqrt(len(ics))) if len(ics) > 2 else np.nan,
                        q1=q.iloc[0], q5=q.iloc[-1]))
r = pd.DataFrame(res)
r.to_csv('data/growth_signals/ic.csv', index=False)
pd.set_option('display.width', 200)
w = r.pivot(index='signal', columns='outcome', values=['ic', 't', 'q1', 'q5'])
w.columns = [f'{a}_{b}' for a, b in w.columns]
print(len(p), 'firm-years', p.symbol.nunique(), 'firms', p.y.min(), '-', p.y.max())
print(w[['ic_eps_f5', 't_eps_f5', 'q1_eps_f5', 'q5_eps_f5', 'ic_rev_f5', 't_rev_f5', 'q1_rev_f5', 'q5_rev_f5']]
      .sort_values('ic_eps_f5').round(3).to_string())

# same test inside subsets closer to a Buffett-style candidate list
def ic_table(d, label):
    out = []
    for s in SIG:
        ics = []
        for y, g in d.groupby('y'):
            z = g[[s, 'eps_f5']].dropna()
            if len(z) >= 30: ics.append(z[s].rank().corr(z.eps_f5.rank()))
        if len(ics) > 3:
            out.append(dict(signal=s, ic=np.mean(ics), t=np.mean(ics) / (np.std(ics, ddof=1) / np.sqrt(len(ics)))))
    return pd.DataFrame(out).set_index('signal').add_prefix(label + '_')
big = p[p.groupby('y').log_rev.rank(pct=True) >= 0.67]
qual = p[(p.roic_hi >= 0.7) & (p.gm_med > 0)]
t = pd.concat([ic_table(big, 'large'), ic_table(qual, 'quality')], axis=1)
print('\nlarge firms (top third by revenue):', len(big), '| high quality (ROIC>15% in 70%+ of years):', len(qual))
print(t.sort_values('quality_ic').round(3).to_string())

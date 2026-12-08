"""Buffett holding episodes placed in the all-US growth-signal panel: each signal's percentile among
non-financial US firms in the fiscal year before the entry, and its link to the stock's later growth/excess."""
import numpy as np, pandas as pd
p = pd.read_parquet('data/growth_signals/panel.parquet')
cases = pd.read_csv('data/buffett_pit/all_cases.csv')
cases = cases[~((cases.buy == 1998) & ~cases.sym.str.startswith('L:'))]
SYM = {'L:KO': 'KO', 'L:AXP': 'AXP', 'L:WFC': 'WFC', 'L:DIS': 'DIS', 'L:WPO': 'GHC'}
cases['tick'] = cases.sym.map(lambda s: SYM.get(s, s))
SIG = ['rev_g10', 'rev_g5', 'rev_pos', 'share_chg5', 'sust_g', 'reinv_rate', 'recession_rev', 'roic_med', 'gm_med',
       'accruals', 'cap_per_rev', 'om_med', 'ind_g5', 'share', 'log_rev']
nf = p[p.branch.isin(['general', 'cyclical'])]
pct = nf.groupby('y')[SIG].rank(pct=True); pct[['symbol', 'y']] = nf[['symbol', 'y']]
rows = []
for r in cases.itertuples():
    z = pct[(pct.symbol == r.tick) & (pct.y == r.buy - 1)]
    if not len(z): z = pct[(pct.symbol == r.tick) & (pct.y == r.buy - 2)]
    if not len(z): continue
    d = z.iloc[0][SIG].to_dict(); d.update(sym=r.sym, buy=r.buy, kind=r.类型, excess=r.excess)
    rows.append(d)
o = pd.DataFrame(rows)
o.to_csv('data/buffett_pit/cases_signal_percentiles.csv', index=False)
print(len(o), 'non-financial episodes found in the panel')
print('median percentile at entry (50 = typical US firm):')
print((o[SIG].median() * 100).round(0).to_string())
print('\nwinners (excess > 0) vs losers, median percentile:')
print(pd.DataFrame({'win': o[o.excess > 0][SIG].median() * 100, 'lose': o[o.excess <= 0][SIG].median() * 100}).round(0).to_string())
print(o.groupby(o.excess > 0).size())

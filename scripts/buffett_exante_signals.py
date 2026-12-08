"""What could be seen BEFORE Berkshire bought, and what happened WHILE it held.

For each holding episode (data/buffett_pit/all_cases.csv) with fundamentals in clean_yearly:
  before (fiscal years reported before the entry, up to 10):
    gm_med / gm_std / gm_min      gross margin level and stability
    infl_gm_chg                   gross margin change in inflation-shock years (CPI >= 4% or a commodity
                                  spike: 1989-91, 2008, 2011, 2021-22) vs the 3 years before; worst one
    recession_rev                 worst revenue change in 1991, 2001-02, 2009, 2020
    om_med, roic_med, roic_hi     operating margin; after-tax return on (equity + debt - cash); share of
                                  years with ROIC > 15%
    rev_g5, rev_g10, rev_pos      revenue growth (5y, 10y CAGR), share of years revenue grew
    decel                         revenue CAGR of the last 3 years minus that of the 5 before
    capex_rev, cap_per_rev        capex / revenue; added invested capital per added dollar of revenue
    ind_g5, share, share_chg5     revenue growth of the company's industry (same-firm chained sums of
                                  everyone in clean_yearly with that EODHD industry), the company's share
                                  of industry revenue and its 5-year change
  during the hold: rev_g, gm_chg, om_chg, share_cagr, eps_g (per-share net income), and returns.
Writes data/buffett_pit/exante_signals.csv and prints rank correlations with growth during the hold.
"""
import numpy as np, pandas as pd
cases = pd.read_csv('data/buffett_pit/all_cases.csv')
SYM = {'L:KO': 'KO', 'L:AXP': 'AXP', 'L:WFC': 'WFC', 'L:DIS': 'DIS', 'L:WPO': 'GHC'}
cases['tick'] = cases.sym.map(lambda s: SYM.get(s, s))
cases = cases[~((cases.buy == 1998) & ~cases.sym.str.startswith('L:'))]   # 1998 = start of 13F data, not an entry
pe = pd.read_csv('data/buffett_pit/entry_pe.csv')[['sym', 'buy', 'when']]
cases = cases.merge(pe, on=['sym', 'buy'], how='left')
c = pd.read_parquet('data/clean/clean_yearly.parquet'); c['fe'] = pd.to_datetime(c.fiscal_end)
c = c.drop_duplicates(['symbol', 'fe']).sort_values(['symbol', 'fe'])
ind = pd.read_csv('data/buffett_screen/results.csv', low_memory=False, usecols=['symbol', 'industry']).dropna()
ind = dict(zip(ind.symbol, ind.industry))
c['industry'] = c.symbol.map(ind); c['y'] = c.fe.dt.year
# industry revenue index: chain growth of firms present in both years
iv = c.dropna(subset=['industry']).query('revenue > 0')[['symbol', 'industry', 'y', 'revenue']].drop_duplicates(['symbol', 'y'])
idx, tot = {}, {}
for name, g in iv.groupby('industry'):
    p = g.pivot(index='y', columns='symbol', values='revenue').sort_index()
    lvl, out = 1.0, {}
    for y in p.index:
        if y - 1 in p.index:
            both = p.loc[[y - 1, y]].dropna(axis=1)
            if both.shape[1] >= 3 and both.loc[y - 1].sum() > 0:
                lvl *= both.loc[y].sum() / both.loc[y - 1].sum()
        out[y] = lvl
    idx[name] = pd.Series(out); tot[name] = p.sum(axis=1)
SHOCK = [1989, 1990, 1991, 2008, 2011, 2021, 2022]
RECESS = [1991, 2001, 2002, 2009, 2020]
def cagr(a, b, n): return (b / a) ** (1 / n) - 1 if n > 0 and a > 0 and b > 0 else np.nan
rows = []
for r in cases.itertuples():
    x = c[c.symbol == r.tick].set_index('y')
    if not len(x): continue
    when = pd.Timestamp(r.when) if isinstance(r.when, str) else pd.Timestamp(f'{r.buy}-12-31')
    pre = x[x.fe <= when - pd.Timedelta(days=60)].tail(10)
    end = pd.Timestamp('2026-12-31') if str(r.sold) in ('held', '至今') else pd.Timestamp(f'{int(float(r.sold))}-12-31')
    dur = x[(x.fe > when - pd.Timedelta(days=60)) & (x.fe <= end)]
    d = dict(sym=r.sym, buy=r.buy, kind=r.类型, excess=r.excess, tsr=r.tsr, n_pre=len(pre), industry=ind.get(r.tick))
    if len(pre) >= 4:
        rev = pre.revenue.where(pre.revenue > 0)
        gm = (pre.gross_profit / rev).where(pre.gross_profit.notna() & (pre.gross_profit != 0))
        om = pre.operating_income / rev
        ic = pre.equity + pre.total_debt.fillna(0) - pre.cash_st.fillna(0)
        roic = (pre.operating_income * 0.79 / ic).where(ic > 0)
        g = rev.pct_change()
        d.update(gm_med=gm.median(), gm_std=gm.std(), gm_min=gm.min(), om_med=om.median(),
                 roic_med=roic.median(), roic_hi=(roic > 0.15).mean() if roic.notna().any() else np.nan,
                 rev_pos=(g.dropna() > 0).mean(), capex_rev=(pre.capex.abs() / rev).median())
        n = len(rev.dropna())
        d['rev_g5'] = cagr(rev.iloc[-6], rev.iloc[-1], 5) if n >= 6 else np.nan
        d['rev_g10'] = cagr(rev.iloc[0], rev.iloc[-1], len(rev) - 1)
        if n >= 8: d['decel'] = cagr(rev.iloc[-4], rev.iloc[-1], 3) - cagr(rev.iloc[-9], rev.iloc[-4], 5)
        dr = rev.iloc[-1] - rev.iloc[0]
        if dr > 0: d['cap_per_rev'] = (ic.iloc[-1] - ic.iloc[0]) / dr
        ch = [gm.get(y) - gm.loc[[y - 3, y - 2, y - 1]].mean() for y in SHOCK
              if y in gm.index and all(k in gm.index for k in (y - 3, y - 2, y - 1))]
        ch = [v for v in ch if v == v]
        if ch: d['infl_gm_chg'] = min(ch)
        rc = [g.get(y) for y in RECESS if y in g.index and g.get(y) == g.get(y)]
        if rc: d['recession_rev'] = min(rc)
        nm = ind.get(r.tick)
        if nm in idx:
            s = idx[nm]; y1 = pre.index[-1]
            if y1 in s.index and y1 - 5 in s.index: d['ind_g5'] = cagr(s[y1 - 5], s[y1], 5)
            t = tot[nm]
            if y1 in t.index: d['share'] = rev.iloc[-1] / t[y1]
            if y1 - 5 in t.index and n >= 6: d['share_chg5'] = d['share'] - rev.iloc[-6] / t[y1 - 5]
    if len(dur) >= 3:
        n = (dur.fe.iloc[-1] - dur.fe.iloc[0]).days / 365.25
        a, b = dur.iloc[:2], dur.iloc[-2:]
        rev0, rev1 = a.revenue.mean(), b.revenue.mean()
        d['rev_g'] = cagr(rev0, rev1, n - 1)
        d['gm_chg'] = (b.gross_profit.sum() / b.revenue.sum()) - (a.gross_profit.sum() / a.revenue.sum()) if a.gross_profit.notna().all() and b.gross_profit.notna().all() else np.nan
        d['om_chg'] = b.operating_income.sum() / b.revenue.sum() - a.operating_income.sum() / a.revenue.sum()
        d['share_cagr'] = cagr(a.shares.mean(), b.shares.mean(), n - 1)
        e0, e1 = a.net_income.mean() / a.shares.mean(), b.net_income.mean() / b.shares.mean()
        d['eps_g'] = cagr(e0, e1, n - 1)
        d['nm_g'] = cagr(a.net_income.sum() / a.revenue.sum(), b.net_income.sum() / b.revenue.sum(), n - 1)
        if d.get('industry') in idx:
            s = idx[d['industry']]; y0, y1 = dur.index[0], dur.index[-1]
            if y0 in s.index and y1 in s.index: d['ind_g_dur'] = cagr(s[y0], s[y1], y1 - y0)
    rows.append(d)
o = pd.DataFrame(rows)
o.to_csv('data/buffett_pit/exante_signals.csv', index=False)
pre_cols = ['gm_med', 'gm_std', 'gm_min', 'infl_gm_chg', 'recession_rev', 'om_med', 'roic_med', 'roic_hi',
            'rev_g5', 'rev_g10', 'rev_pos', 'decel', 'capex_rev', 'cap_per_rev', 'ind_g5', 'share', 'share_chg5']
pd.set_option('display.width', 220)
print('episodes', len(o), 'with pre data', o.rev_g10.notna().sum(), 'with eps_g', o.eps_g.notna().sum())
res = []
for col in pre_cols:
    z = o[[col, 'eps_g', 'rev_g', 'excess']].dropna(subset=[col])
    res.append(dict(signal=col, n=len(z), rho_eps=z[col].corr(z.eps_g, method='spearman'),
                    rho_rev=z[col].corr(z.rev_g, method='spearman'), rho_excess=z[col].corr(z.excess, method='spearman'),
                    win_med=z[z.excess > 0][col].median(), lose_med=z[z.excess <= 0][col].median()))
print(pd.DataFrame(res).round(3).to_string(index=False))

"""Which signals, visible at the time, predict a company's growth over the next 5 years?

Panel: every (symbol, fiscal year t) in clean_yearly with >= 6 years of history up to t.
Signals use years t-9..t only. Outcomes use t..t+5 (2-year averages at both ends).

Economic logic behind the signals (earnings = volume x price x margin, per share):
  pricing power   gm_med, gm_std, gm_min (gross margin level / stability); infl_gm_chg (gross margin
                  change in cost-shock years 1989-91, 2008, 2011, 2021-22 vs the 3 years before);
                  recession_rev (worst revenue change in 1991, 2001-02, 2009, 2020); sga_rev (selling +
                  admin spend / revenue, a proxy for brand and distribution spending); gm_vs_ind (gross
                  margin minus the industry median)
  moat / competition  roic_med, roic_hi (share of years ROIC > 15%); om_vs_ind (operating margin minus
                  industry median); ind_hhi (revenue concentration of the industry: few players = oligopoly);
                  ind_roic (industry median ROIC: very high returns invite entry)
  volume runway   ind_g5 (industry revenue growth, same-firm chained sums); share, share_chg5 (company
                  share of industry revenue); rel_size (revenue / median firm in the industry)
  growth history  rev_g5, rev_g10, rev_pos (share of years revenue grew), decel (last 3y CAGR minus the
                  5y before), eps_g5_past
  reinvestment    reinv_rate (1 - (dividends + buybacks) / net income, approx via equity change),
                  sust_g (roic_med x reinv_rate), capex_rev, capex_dna (capex / depreciation: > 1 = growth
                  capex), cap_per_rev (added invested capital per added revenue dollar)
  quality / risk  accruals ((net income - operating cash flow) / assets), lev (debt / equity), acq_share
                  (goodwill growth / asset growth: bought growth)
  size            log_rev
Outcomes: rev_f5, eps_f5 (per-share net income CAGR, t-1..t vs t+4..t+5), om_f5 (change in operating margin).
Writes data/growth_signals/panel.parquet.
"""
import numpy as np, pandas as pd
from pathlib import Path
OUT = Path('data/growth_signals'); OUT.mkdir(parents=True, exist_ok=True)
c = pd.read_parquet('data/clean/clean_yearly.parquet'); c['fe'] = pd.to_datetime(c.fiscal_end)
c = c.sort_values(['symbol', 'fe']).drop_duplicates(['symbol', 'fe'], keep='last')
c['y'] = c.fe.dt.year; c = c.drop_duplicates(['symbol', 'y'], keep='last')
ind = pd.read_csv('data/buffett_screen/results.csv', low_memory=False, usecols=['symbol', 'industry', 'branch']).dropna(subset=['industry'])
c = c.merge(ind, on='symbol', how='left')
c['rev'] = c.revenue.where(c.revenue > 0)
c['gm'] = (c.gross_profit / c.rev).where(c.gross_profit.notna() & (c.gross_profit != 0))
c['om'] = c.operating_income / c.rev
c['ic'] = c.equity + c.total_debt.fillna(0) - c.cash_st.fillna(0)
c['roic'] = (c.operating_income * 0.79 / c.ic).where(c.ic > 0)
c['eps'] = c.net_income / c.shares.where(c.shares > 0)
# industry-year aggregates
g = c.dropna(subset=['industry', 'rev'])
iy = g.groupby(['industry', 'y']).agg(ind_rev=('rev', 'sum'), ind_n=('rev', 'size'), ind_gm=('gm', 'median'),
                                       ind_om=('om', 'median'), ind_roic=('roic', 'median'), ind_med_rev=('rev', 'median'))
iy['ind_hhi'] = g.assign(s=g.rev / g.groupby(['industry', 'y']).rev.transform('sum')).groupby(['industry', 'y']).s.apply(lambda s: (s ** 2).sum())
idx = {}
for name, gg in g.groupby('industry'):
    p = gg.pivot(index='y', columns='symbol', values='rev').sort_index(); lvl, out = 1.0, {}
    for y in p.index:
        if y - 1 in p.index:
            both = p.loc[[y - 1, y]].dropna(axis=1)
            if both.shape[1] >= 3: lvl *= both.loc[y].sum() / both.loc[y - 1].sum()
        out[y] = lvl
    idx[name] = out
c = c.merge(iy.reset_index(), on=['industry', 'y'], how='left')
SHOCK = [1989, 1990, 1991, 2008, 2011, 2021, 2022]; RECESS = [1991, 2001, 2002, 2009, 2020]
def cagr(a, b, n):
    return (b / a) ** (1 / n) - 1 if n > 0 and a == a and b == b and a > 0 and b > 0 else np.nan
rows = []
for sym, x in c.groupby('symbol'):
    x = x.set_index('y').sort_index()
    ys = list(x.index)
    for i, t in enumerate(ys):
        pre = x.loc[[y for y in ys if t - 9 <= y <= t]]
        if len(pre) < 6 or x.rev.get(t) != x.rev.get(t): continue
        rev = pre.rev; gm = pre.gm; d = {'symbol': sym, 'y': t, 'industry': x.industry.iloc[0], 'branch': x.branch.iloc[0]}
        d.update(gm_med=gm.median(), gm_std=gm.std(), gm_min=gm.min(), om_med=pre.om.median(),
                 roic_med=pre.roic.median(), roic_hi=(pre.roic > 0.15).mean() if pre.roic.notna().sum() >= 4 else np.nan,
                 sga_rev=np.nan, capex_rev=(pre.capex.abs() / rev).median(),
                 capex_dna=(pre.capex.abs().sum() / pre.dna.abs().sum()) if pre.dna.abs().sum() > 0 else np.nan,
                 log_rev=np.log(x.rev[t]), lev=(x.total_debt.get(t) or 0) / x.equity[t] if x.equity[t] and x.equity[t] > 0 else np.nan,
                 accruals=(x.net_income[t] - x.operating_cf[t]) / x.total_assets[t] if x.total_assets[t] else np.nan,
                 gm_vs_ind=x.gm[t] - x.ind_gm[t], om_vs_ind=x.om[t] - x.ind_om[t], ind_hhi=x.ind_hhi[t], ind_roic=x.ind_roic[t],
                 ind_n=x.ind_n[t], share=x.rev[t] / x.ind_rev[t] if x.ind_rev[t] else np.nan,
                 rel_size=x.rev[t] / x.ind_med_rev[t] if x.ind_med_rev[t] else np.nan)
        gr = rev.pct_change(); d['rev_pos'] = (gr.dropna() > 0).mean()
        if t - 5 in x.index:
            d['rev_g5'] = cagr(x.rev[t - 5], x.rev[t], 5); d['eps_g5_past'] = cagr(x.eps[t - 5], x.eps[t], 5)
            if x.ind_rev.get(t - 5) == x.ind_rev.get(t - 5) and x.ind_rev.get(t - 5):
                d['share_chg5'] = d['share'] / (x.rev[t - 5] / x.ind_rev[t - 5]) - 1 if x.rev[t - 5] else np.nan
            ge = x.goodwill.fillna(0); ta = x.total_assets
            if ta[t] - ta[t - 5] > 0: d['acq_share'] = (ge[t] - ge[t - 5]) / (ta[t] - ta[t - 5])
            dr = x.rev[t] - x.rev[t - 5]
            if dr > 0 and x.ic[t] == x.ic[t] and x.ic[t - 5] == x.ic[t - 5]: d['cap_per_rev'] = (x.ic[t] - x.ic[t - 5]) / dr
            ni5 = x.net_income.loc[t - 4:t].sum(); de = x.equity[t] - x.equity[t - 5]
            if ni5 > 0: d['reinv_rate'] = min(max(de / ni5, -1), 1.5)
        if t - 9 in x.index: d['rev_g10'] = cagr(x.rev[t - 9], x.rev[t], 9)
        if all(k in x.index for k in (t - 7, t - 3, t)):
            d['decel'] = cagr(x.rev[t - 3], x.rev[t], 3) - cagr(x.rev[t - 7], x.rev[t - 3], 4)
        if 'reinv_rate' in d and d['roic_med'] == d['roic_med']:
            d['sust_g'] = d['roic_med'] * d['reinv_rate']
        ch = [gm.get(y) - gm.loc[[y - 3, y - 2, y - 1]].mean() for y in SHOCK
              if y in gm.index and all(k in gm.index for k in (y - 3, y - 2, y - 1))]
        ch = [v for v in ch if v == v]
        if ch: d['infl_gm_chg'] = min(ch)
        rc = [gr.get(y) for y in RECESS if y in gr.index and gr.get(y) == gr.get(y)]
        if rc: d['recession_rev'] = min(rc)
        nm = d['industry']
        if nm in idx and t in idx[nm] and t - 5 in idx[nm]: d['ind_g5'] = cagr(idx[nm][t - 5], idx[nm][t], 5)
        # outcomes
        if t + 5 in x.index and t - 1 in x.index and t + 4 in x.index:
            a = x.loc[[t - 1, t]]; b = x.loc[[t + 4, t + 5]]
            d['rev_f5'] = cagr(a.rev.mean(), b.rev.mean(), 5)
            d['eps_f5'] = cagr(a.net_income.mean() / a.shares.mean(), b.net_income.mean() / b.shares.mean(), 5)
            d['om_f5'] = b.operating_income.sum() / b.rev.sum() - a.operating_income.sum() / a.rev.sum()
            if nm in idx and t + 5 in idx[nm]: d['ind_f5'] = cagr(idx[nm][t], idx[nm][t + 5], 5)
        rows.append(d)
p = pd.DataFrame(rows)
p.to_parquet(OUT / 'panel.parquet', index=False)
print(len(p), 'firm-years;', p.symbol.nunique(), 'firms;', p.eps_f5.notna().sum(), 'with 5y outcome')

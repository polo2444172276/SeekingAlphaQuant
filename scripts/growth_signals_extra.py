"""Extra Buffett/Munger signals for the growth panel (see data/buffett_pit/buffett_munger_criteria.md),
plus forward 5-year total return vs SPY, then the same IC test on growth and on returns.

Signals (fiscal years t-9..t):
  om_cv        std / mean of operating margin            ("if it's not predictable, forget it")
  rev_r2       R^2 of log revenue on a time trend          (predictability)
  roic_decay   ROIC(t) / median ROIC(t-9..t-5)             (moat durability: does high ROIC fade?)
  loss_years   years with a net loss; worst_ni = worst net income / median
  fcf_ni       sum of free cash flow / sum of net income   (Munger: profit you can take out of the yard)
  sbc_rev      stock compensation / revenue               (owner earnings: SBC is a cost)
  ndebt_ebit   (debt - cash) / operating income           (little or no debt)
  roe_roa      ROE / ROA                                   (ROE from leverage rather than the business)
  lead_turn    share of the industry's top-5 (by revenue) at t-5 no longer top-5 at t ("too hard" pile)
Outcome added: tsr_f5 / exc_f5 = 5-year total return from the fiscal year-end vs SPY.
Usage: python scripts/growth_signals_extra.py SCRATCH"""
import glob, json, sys, numpy as np, pandas as pd, pyarrow.dataset as ds
from pathlib import Path
S = Path(sys.argv[1])
p = pd.read_parquet('data/growth_signals/panel.parquet')
c = pd.read_parquet('data/clean/clean_yearly.parquet'); c['fe'] = pd.to_datetime(c.fiscal_end); c['y'] = c.fe.dt.year
c = c.sort_values(['symbol', 'fe']).drop_duplicates(['symbol', 'y'], keep='last')
c = c.merge(p[['symbol', 'industry']].drop_duplicates('symbol'), on='symbol', how='left')
c['rev'] = c.revenue.where(c.revenue > 0); c['om'] = c.operating_income / c.rev
c['ic'] = c.equity + c.total_debt.fillna(0) - c.cash_st.fillna(0)
c['roic'] = (c.operating_income * 0.79 / c.ic).where(c.ic > 0)
c['fcf'] = c.operating_cf - c.capex.abs()
# industry top-5 turnover
top5 = c.dropna(subset=['industry', 'rev']).sort_values('rev', ascending=False).groupby(['industry', 'y']).symbol.apply(lambda s: set(s.head(5)))
def turn(ind, y):
    try:
        a, b = top5[(ind, y - 5)], top5[(ind, y)]
        return 1 - len(a & b) / len(a) if len(a) >= 5 else np.nan
    except KeyError: return np.nan
rows = []
for sym, x in c.groupby('symbol'):
    x = x.set_index('y')
    for t in x.index:
        pre = x.loc[t - 9:t]
        if len(pre) < 6: continue
        d = {'symbol': sym, 'y': t}
        om = pre.om.dropna()
        if len(om) >= 6 and om.mean() > 0: d['om_cv'] = om.std() / om.mean()
        r = pre.rev.dropna()
        if len(r) >= 6:
            yy = np.log(r.values); xx = np.arange(len(yy)); k = np.polyfit(xx, yy, 1)
            d['rev_r2'] = 1 - ((yy - np.polyval(k, xx)) ** 2).sum() / max(((yy - yy.mean()) ** 2).sum(), 1e-12)
        early = pre.roic.loc[t - 9:t - 5].median()
        if early == early and early > 0 and x.roic.get(t) == x.roic.get(t): d['roic_decay'] = x.roic[t] / early
        ni = pre.net_income.dropna()
        d['loss_years'] = (ni < 0).sum()
        if ni.median() > 0: d['worst_ni'] = ni.min() / ni.median()
        if ni.sum() > 0 and pre.fcf.notna().sum() >= 6: d['fcf_ni'] = pre.fcf.sum() / ni.sum()
        if x.rev.get(t): d['sbc_rev'] = max(x.sbc.get(t) or 0, 0) / x.rev[t]
        oi = x.operating_income.get(t)
        if oi and oi > 0: d['ndebt_ebit'] = ((x.total_debt.get(t) or 0) - (x.cash_st.get(t) or 0)) / oi
        if x.total_assets.get(t) and x.equity.get(t) and x.equity[t] > 0: d['roe_roa'] = x.total_assets[t] / x.equity[t]
        d['lead_turn'] = turn(x.industry.iloc[0], t) if x.industry.iloc[0] == x.industry.iloc[0] else np.nan
        rows.append(d)
e = pd.DataFrame(rows)
# forward 5y total return from the fiscal year end
dset = ds.dataset(glob.glob(str(S / 'backfill' / 'eod' / '*.parquet')))
t = dset.to_table(columns=['symbol', 'date', 'adjusted_close']).to_pandas()
t['symbol'] = t.symbol.str[:-3]; t['date'] = pd.to_datetime(t.date)
spy = pd.DataFrame(json.loads((S / 'letter' / 'eod' / 'SPY.json').read_text())); spy['date'] = pd.to_datetime(spy.date)
spy = spy.set_index('date').adjusted_close
fe = c.set_index(['symbol', 'y']).fe
tr = []
for sym, x in t.groupby('symbol'):
    s = x.drop_duplicates('date').set_index('date').sort_index().adjusted_close
    for (ss, y), d0 in fe.loc[[sym]].items() if sym in fe.index.get_level_values(0) else []:
        a = s[:d0]; b = s[:d0 + pd.DateOffset(years=5)]
        if len(a) and (d0 - a.index[-1]).days < 10 and len(b) and b.index[-1] > d0 + pd.DateOffset(years=5) - pd.Timedelta(days=10):
            r = (b.iloc[-1] / a.iloc[-1]) ** 0.2 - 1
            sa, sb = spy[:d0], spy[:d0 + pd.DateOffset(years=5)]
            rs = (sb.iloc[-1] / sa.iloc[-1]) ** 0.2 - 1 if len(sa) else np.nan
            tr.append(dict(symbol=sym, y=y, tsr_f5=r, exc_f5=r - rs))
e = e.merge(pd.DataFrame(tr), on=['symbol', 'y'], how='left')
p = p.merge(e, on=['symbol', 'y'], how='left')
p.to_parquet('data/growth_signals/panel.parquet', index=False)
q = p[p.branch.isin(['general', 'cyclical']) & (p.y >= 1994) & (p.y <= 2020)].copy()
for col in ['eps_f5', 'exc_f5']: q[col] = q[col].clip(q[col].quantile(0.01), q[col].quantile(0.99))
SIG = ['om_cv', 'rev_r2', 'roic_decay', 'loss_years', 'worst_ni', 'fcf_ni', 'sbc_rev', 'ndebt_ebit', 'roe_roa', 'lead_turn',
       'roic_med', 'roic_hi', 'gm_med', 'rev_g10', 'rev_pos', 'share_chg5', 'sust_g', 'recession_rev', 'accruals',
       'cap_per_rev', 'infl_gm_chg', 'om_vs_ind', 'log_rev']
def ic(d, s, out):
    v = []
    for y, g in d.groupby('y'):
        z = g[[s, out]].dropna()
        if len(z) >= 30: v.append(z[s].rank().corr(z[out].rank()))
    return (np.mean(v), np.mean(v) / (np.std(v, ddof=1) / np.sqrt(len(v)))) if len(v) > 3 else (np.nan, np.nan)
qual = q[(q.roic_hi >= 0.7) & (q.gm_med > 0)]
res = []
for s in SIG:
    r = dict(signal=s)
    for lab, d in (('all', q), ('qual', qual)):
        for out in ('eps_f5', 'exc_f5'):
            r[f'{lab}_{out}_ic'], r[f'{lab}_{out}_t'] = ic(d, s, out)
    res.append(r)
r = pd.DataFrame(res).set_index('signal')
r.to_csv('data/growth_signals/ic_extra.csv')
print('firm-years', len(q), 'with 5y return', q.exc_f5.notna().sum(), '| quality subset', len(qual), 'with return', qual.exc_f5.notna().sum())
pd.set_option('display.width', 220)
print(r.round(3).sort_values('qual_exc_f5_ic').to_string())

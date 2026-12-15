"""Composite of the signals that predicted 5-year excess returns in the all-US panel,
backtested on tradable dates, then applied to every US stock today.

Factors (sign = direction that was good for returns in data/growth_signals/ic*.csv):
  cap_per_rev   -  capital (PP&E + working capital + acquisitions) per $ of added revenue
  fcf_ni        +  free cash flow / net income (earnings are cash)
  recession_rev +  revenue in the worst recession year vs the year before
  infl_gm_chg   +  gross-margin change in the 2021-22 / 2008 / 2000s inflation years (pricing power)
  roic_decay    +  ROIC now / ROIC 5-9 years ago (moat not fading)
(accruals and small size were dropped: with tradable dates and all firms priced they flip sign
after 2007; see the variant test in the commit that added this script.)
Universe: general + cyclical firms with positive cumulative earnings and median ROIC > 0.\nComposite = mean of yearly percentile ranks (signed) over the factors present; at least 3.
"All-pass" = every present factor (>= 4) better than the year median (Munger's lollapalooza).

Returns are measured from FYE + 120 days (statements are public by then) on EODHD
dividend-adjusted closes, against SPY total return: 1-year (annual rebalance) and 5-year.
Caveat: the panel holds only firms with clean fundamentals, i.e. companies listed today, so
there is survivorship bias in the levels; the spread between quintiles is less affected.

Usage: python scripts/return_factors_composite.py EODDIR   (EODDIR = local copy of
       eodhd/eod/exchange=US/*.parquet, SPY.json in SCRATCH/letter/eod)
Writes data/return_factors/{backtest.csv, ic_by_half.csv, current_scores.csv, summary.md}
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

EOD = Path(sys.argv[1])
SPYF = Path(sys.argv[2]) if len(sys.argv) > 2 else EOD.parent / 'letter' / 'eod' / 'SPY.json'
OUT = Path('data/return_factors'); OUT.mkdir(parents=True, exist_ok=True)
F = {'cap_per_rev': -1, 'fcf_ni': 1, 'recession_rev': 1, 'infl_gm_chg': 1, 'roic_decay': 1}
LAG = pd.Timedelta(days=120)

p = pd.read_parquet('data/growth_signals/panel.parquet')
p = p[p.branch.isin(['general', 'cyclical'])].copy()
res = pd.read_csv('data/buffett_screen/results.csv', usecols=['symbol', 'name', 'sector', 'industry', 'market_cap',
                                                               'total_score', 'quality_score', 'value_score', 'latest_fy'])

# fiscal year ends: from the clean fundamentals (same file the panel builder reads)
fe = pd.read_parquet('data/clean/clean_yearly.parquet', columns=['symbol', 'fiscal_end'])
fe['fiscal_end'] = pd.to_datetime(fe.fiscal_end); fe['y'] = fe.fiscal_end.dt.year
fe = fe.drop_duplicates(['symbol', 'y'], keep='last')
p = p.merge(fe, on=['symbol', 'y'], how='left')
p['fiscal_end'] = p.fiscal_end.fillna(pd.to_datetime(p.y.astype(str) + '-12-31'))

# ---- composite -------------------------------------------------------------------------
# Gate: the factors describe profitable businesses. Loss-makers shrink invested capital through
# losses and then look "capital-light", so score only firms with positive cumulative earnings
# over the window (fcf_ni defined) and positive median ROIC; negative capital per added revenue
# (capital released) counts as 0.
p['gate'] = p.fcf_ni.notna() & (p.roic_med > 0)
p['cap_per_rev'] = p.cap_per_rev.clip(lower=0)
p = p[p.gate].copy()
for f, s in F.items():
    p['r_' + f] = (s * p[f]).groupby(p.y).rank(pct=True)
R = ['r_' + f for f in F]
p['n_f'] = p[R].notna().sum(axis=1)
p['composite'] = p[R].mean(axis=1).where(p.n_f >= 3)
p['allpass'] = (p.n_f >= 4) & (p[R] > 0.5).where(p[R].notna(), True).all(axis=1)

# ---- tradable forward returns ----------------------------------------------------------
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seekingalpha_quant.data.eodhd_parts import read_eod  # noqa: E402  newest part wins per (symbol, date)
t = read_eod(EOD, ['adjusted_close']); t['symbol'] = t.symbol.astype(str)
t['symbol'] = t.symbol.str[:-3]; t['date'] = pd.to_datetime(t.date)
t = t[t.symbol.isin(set(p.symbol))].drop_duplicates(['symbol', 'date']).sort_values(['symbol', 'date'])
spy = pd.DataFrame(json.loads(SPYF.read_text())); spy['date'] = pd.to_datetime(spy.date)
spy = spy.set_index('date').adjusted_close.sort_index()


def px(s, d, tol=10):
    i = s.index.searchsorted(d)
    return s.iloc[i] if i < len(s) and (s.index[i] - d).days <= tol else np.nan


def px_last(s, d):  # last price on/before d (keeps a stock that stopped trading at its last print)
    i = s.index.searchsorted(d, side='right') - 1
    return s.iloc[i] if i >= 0 else np.nan


rows = []
end = t.date.max()
for sym, x in t.groupby('symbol', sort=False):
    s = x.set_index('date').adjusted_close
    for y, d in p.loc[p.symbol == sym, ['y', 'fiscal_end']].itertuples(index=False):
        d0 = d + LAG; a = px(s, d0)
        if not a == a or a <= 0: continue
        r = dict(symbol=sym, y=y)
        for h in (1, 5):
            d1 = d0 + pd.DateOffset(years=h)
            if d1 > end: continue
            b = px_last(s, d1); sa, sb = px(spy, d0), px_last(spy, d1)
            r[f'tsr_{h}'] = (b / a) ** (1 / h) - 1; r[f'exc_{h}'] = r[f'tsr_{h}'] - ((sb / sa) ** (1 / h) - 1)
        rows.append(r)
fr = pd.DataFrame(rows)
p = p.merge(fr, on=['symbol', 'y'], how='left')
for c in ('exc_1', 'exc_5'):
    p[c] = p[c].clip(p[c].quantile(0.005), p[c].quantile(0.995))

p.to_parquet(EOD.parent / 'return_factors_panel.parquet', index=False)

# ---- backtest --------------------------------------------------------------------------
b = p[(p.y >= 1994) & p.composite.notna()].copy()
b['q'] = b.groupby('y').composite.transform(lambda v: pd.qcut(v.rank(method='first'), 5, labels=False) + 1)
out = []
for h in (1, 5):
    c = f'exc_{h}'; bb = b[b[c].notna() & (b.y <= (2024 if h == 1 else 2020))]
    yq = bb.groupby(['y', 'q'])[c].mean().unstack()
    ap = bb[bb.allpass].groupby('y')[c].agg(['mean', 'size'])
    ic = bb.groupby('y').apply(lambda g: g.composite.rank().corr(g[c].rank()))
    for lab, sub in (('1994-2006', yq.index <= 2006), ('2007-', yq.index > 2006), ('all', yq.index > 0)):
        m = yq[sub].mean(); icm = ic[ic.index.isin(yq.index[sub])]
        out.append(dict(horizon=h, period=lab, years=int(sub.sum()), **{f'Q{i}': m[i] for i in range(1, 6)},
                        Q5_minus_Q1=(yq[5] - yq[1])[sub].mean(),
                        Q5_beats_Q1_years=float(((yq[5] - yq[1])[sub] > 0).mean()),
                        allpass=ap['mean'][ap.index.isin(yq.index[sub])].mean(),
                        allpass_n_per_year=ap['size'][ap.index.isin(yq.index[sub])].mean(),
                        ic=icm.mean(), ic_t=icm.mean() / icm.std() * np.sqrt(len(icm))))
bt = pd.DataFrame(out); bt.to_csv(OUT / 'backtest.csv', index=False)
yq1 = b[b.exc_1.notna()].groupby(['y', 'q']).exc_1.mean().unstack()
yq1.to_csv(OUT / 'q_by_year_1y.csv')

# single-factor ICs, split in halves (factors were chosen on the full period: check stability)
ics = []
for f in F:
    for lab, lo, hi in (('1994-2006', 1994, 2006), ('2007-2020', 2007, 2020)):
        g = p[(p.y >= lo) & (p.y <= hi)]
        v = g.groupby('y').apply(lambda d: (d['r_' + f]).rank().corr(d.exc_5.rank()) if d.exc_5.notna().sum() > 30 else np.nan).dropna()
        ics.append(dict(factor=f, period=lab, ic=v.mean(), t=v.mean() / v.std() * np.sqrt(len(v)), years=len(v)))
pd.DataFrame(ics).to_csv(OUT / 'ic_by_half.csv', index=False)

# ---- today -----------------------------------------------------------------------------
cur = p[p.y >= 2024].sort_values('y').drop_duplicates('symbol', keep='last').copy()
for f, s in F.items():  # re-rank within today's cross-section (mixed fiscal years)
    cur['r_' + f] = (s * cur[f]).rank(pct=True)
cur['n_f'] = cur[R].notna().sum(axis=1)
cur['composite'] = cur[R].mean(axis=1).where(cur.n_f >= 3)
cur['allpass'] = (cur.n_f >= 4) & (cur[R] > 0.5).where(cur[R].notna(), True).all(axis=1)
cur = cur.drop(columns=['industry']).merge(res, on='symbol', how='left')
cur['rank'] = cur.composite.rank(ascending=False, method='min')
cols = ['rank', 'symbol', 'name', 'sector', 'industry', 'branch', 'y', 'market_cap', 'composite', 'allpass', 'n_f'] + R + \
       list(F) + ['rev_g5', 'roic_med', 'total_score', 'quality_score', 'value_score']
cur.sort_values('composite', ascending=False)[cols].to_csv(OUT / 'current_scores.csv', index=False)

with open(OUT / 'summary.md', 'w') as fh:
    fh.write('# Return-factor composite: backtest\n\n')
    fh.write('Excess return vs SPY (annualised), mean across years of the equal-weighted quintile.\n\n')
    fh.write(bt.round(4).to_markdown(index=False) + '\n\n')
    fh.write('## Single factors, IC vs 5y excess, by half\n\n')
    fh.write(pd.DataFrame(ics).round(3).to_markdown(index=False) + '\n')
print(bt.round(4).to_string())
print(pd.DataFrame(ics).round(3).to_string())
print('scored today:', cur.composite.notna().sum(), 'all-pass:', int(cur.allpass.sum()))

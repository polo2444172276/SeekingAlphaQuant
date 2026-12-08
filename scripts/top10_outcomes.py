"""Growth and returns of each year's point-in-time top 10 (data/top10/top10_by_year.csv) over the next
5 and 10 years, vs the same years before entry and vs SPY (total return).
Usage: python scripts/top10_outcomes.py SCRATCH"""
import glob, json, sys, numpy as np, pandas as pd, pyarrow.dataset as ds
from pathlib import Path
S = Path(sys.argv[1])
top = pd.read_csv('data/top10/top10_by_year.csv')
top = top[top.symbol != 'TWX']          # AOL Time Warner market caps are unreliable (spin-offs read as splits)
c = pd.read_parquet('data/clean/clean_yearly.parquet'); c['y'] = pd.to_datetime(c.fiscal_end).dt.year
c = c.drop_duplicates(['symbol', 'y'], keep='last').set_index(['symbol', 'y'])
d = ds.dataset(glob.glob(str(S / 'backfill' / 'eod' / '*.parquet')))
t = d.to_table(filter=ds.field('symbol').isin([s + '.US' for s in top.symbol.unique()]),
               columns=['symbol', 'date', 'adjusted_close']).to_pandas()
t['date'] = pd.to_datetime(t.date); t['symbol'] = t.symbol.str[:-3]
P = {s: x.drop_duplicates('date').set_index('date').sort_index().adjusted_close for s, x in t.groupby('symbol')}
spy = pd.DataFrame(json.loads((S / 'letter' / 'eod' / 'SPY.json').read_text())); spy['date'] = pd.to_datetime(spy.date)
spy = spy.set_index('date').adjusted_close
def px(p, y):
    a = p[:f'{y}-12-31']; return a.iloc[-1] if len(a) and a.index[-1].year == y else np.nan
def cagr(a, b, n): return (b / a) ** (1 / n) - 1 if a == a and b == b and a > 0 and b > 0 else np.nan
def fv(sym, y, col):
    try: return c.loc[(sym, y), col]
    except KeyError: return np.nan
def eps(sym, y):
    n, s = fv(sym, y, 'net_income'), fv(sym, y, 'shares')
    return n / s if s and s == s and s > 0 else np.nan
rows = []
for r in top.itertuples():
    d = dict(y=r.y, symbol=r.symbol, mcap_bn=r.mcap / 1e9)
    d['rev_past5'] = cagr(fv(r.symbol, r.y - 5, 'revenue'), fv(r.symbol, r.y, 'revenue'), 5)
    for h in (5, 10):
        d[f'rev_f{h}'] = cagr(fv(r.symbol, r.y, 'revenue'), fv(r.symbol, r.y + h, 'revenue'), h)
        d[f'eps_f{h}'] = cagr(eps(r.symbol, r.y), eps(r.symbol, r.y + h), h)
        p = P.get(r.symbol)
        if p is not None and r.y + h <= 2025:
            d[f'tsr_f{h}'] = cagr(px(p, r.y), px(p, r.y + h), h)
            d[f'spy_f{h}'] = cagr(px(spy, r.y), px(spy, r.y + h), h) if r.y >= 1993 else np.nan
            # a company that left the data (acquired / delisted) before y+h keeps tsr NaN
    rows.append(d)
o = pd.DataFrame(rows)
o['exc_f5'] = o.tsr_f5 - o.spy_f5; o['exc_f10'] = o.tsr_f10 - o.spy_f10
o.to_csv('data/top10/top10_outcomes.csv', index=False)
pd.set_option('display.width', 220)
agg = o.groupby('y').agg(rev_past5=('rev_past5', 'median'), rev_f5=('rev_f5', 'median'), eps_f5=('eps_f5', 'median'),
                         rev_f10=('rev_f10', 'median'), tsr_f5=('tsr_f5', 'median'), spy_f5=('spy_f5', 'first'),
                         beat5=('exc_f5', lambda e: (e.dropna() > 0).mean()), tsr_f10=('tsr_f10', 'median'),
                         spy_f10=('spy_f10', 'first'), beat10=('exc_f10', lambda e: (e.dropna() > 0).mean()))
print(agg.round(3).to_string())
z = o[(o.y >= 1993) & (o.y <= 2020)]
print('\nall years 1993-2020, per stock: median rev past5', round(z.rev_past5.median(), 3), 'rev f5', round(z.rev_f5.median(), 3),
      'eps f5', round(z.eps_f5.median(), 3), '| median 5y excess vs SPY', round(z.exc_f5.median(), 3),
      'beat share', round((z.exc_f5.dropna() > 0).mean(), 2), 'n', z.exc_f5.notna().sum())
z = o[(o.y >= 1993) & (o.y <= 2015)]
print('10y: median excess', round(z.exc_f10.median(), 3), 'beat', round((z.exc_f10.dropna() > 0).mean(), 2), 'n', z.exc_f10.notna().sum())
# persistence: of the top 10 in y, how many still top 10 in y+5 / y+10
tops = top.groupby('y').symbol.apply(set)
for h in (5, 10):
    s = [len(tops[y] & tops[y + h]) / 10 for y in tops.index if y + h in tops.index]
    print(f'still top 10 after {h} years: {np.mean(s):.0%}')

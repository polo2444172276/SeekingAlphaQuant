"""Largest 10 US companies by market cap at each year-end, chosen with what was known then, and what
happened to their growth and returns over the next 5 / 10 years.

Market cap = split-adjusted close (splits only, not dividends) x shares outstanding (EODHD
outstandingShares, restated for later splits). Universe: the stocks in the EODHD backfill (current
large/mid caps with history) plus delisted former giants fetched separately (AOL / Time Warner,
Yahoo, Dell, ...). Share classes of one company (GOOG/GOOGL, BRK-A/B) count once.
Not covered: Lucent (top 10 in 1998-2000; no price history in EODHD or FMP).
Usage: python scripts/top10_point_in_time.py SCRATCH  -> data/top10/top10_by_year.csv
"""
import glob, gzip, json, sys, numpy as np, pandas as pd, pyarrow.dataset as ds
from pathlib import Path
S = Path(sys.argv[1]); OUT = Path('data/top10'); OUT.mkdir(parents=True, exist_ok=True)
def load_fund(p):
    b = p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix == '.gz' else b)
funds = {}
for p in list((S / 'backfill' / 'fund').glob('*.json.gz')) + list((S / 'top10' / 'fund').glob('*.json')):
    sym = p.name.split('.US')[0] if '.US' in p.name else p.stem
    try: funds[sym] = load_fund(p)
    except Exception: pass
d = ds.dataset(glob.glob(str(S / 'backfill' / 'eod' / '*.parquet')))
t = d.to_table(columns=['symbol', 'date', 'close', 'adjusted_close']).to_pandas()
t['symbol'] = t.symbol.str[:-3]
extra = []
for p in (S / 'top10' / 'eod').glob('*.json'):
    try:
        e = pd.DataFrame(json.loads(p.read_text()))
        if len(e): e['symbol'] = p.stem; extra.append(e[['symbol', 'date', 'close', 'adjusted_close']])
    except Exception: pass
t = pd.concat([t] + extra); t['date'] = pd.to_datetime(t.date)
t = t.drop_duplicates(['symbol', 'date']).sort_values(['symbol', 'date'])
YEARS = range(1990, 2026)
rows = []
for sym, x in t.groupby('symbol'):
    f = funds.get(sym)
    if not f: continue
    sh = pd.DataFrame((f.get('outstandingShares') or {}).get('quarterly', {}).values())
    if not len(sh): sh = pd.DataFrame((f.get('outstandingShares') or {}).get('annual', {}).values())
    if not len(sh): continue
    sh['d'] = pd.to_datetime(sh.dateFormatted); sh = sh.set_index('d').sort_index().shares.astype(float)
    x = x.set_index('date')
    fac = (x.close / x.adjusted_close).replace([np.inf, -np.inf], np.nan).ffill(); st = fac / fac.shift(1)
    j = st.where((st > 1.2) | (st < 1 / 1.2), 1.0).fillna(1.0)
    sp = x.close * j[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)
    g = f.get('General', {})
    for y in YEARS:
        e = pd.Timestamp(f'{y}-12-31'); pp = sp[:e]; ss = sh[:e]
        if not len(pp) or (e - pp.index[-1]).days > 10 or not len(ss) or (e - ss.index[-1]).days > 400: continue
        if sym == 'TWX' and y < 2001: continue      # pre-merger AOL prices x post-merger AOL Time Warner shares
        inc = (f.get('Financials') or {}).get('Income_Statement', {}).get('yearly', {})
        rv = [float(v.get('totalRevenue') or 0) for k, v in sorted(inc.items()) if k <= f'{y}-12-31']
        rows.append(dict(y=y, symbol=sym, name=g.get('Name'), cik=g.get('CIK'),
                         country=(g.get('AddressData') or {}).get('Country') or g.get('CountryName'),
                         mcap=pp.iloc[-1] * ss.iloc[-1], revenue=rv[-1] if rv else np.nan))
m = pd.DataFrame(rows)
m = m[m.country.isin(['United States', 'USA'])]     # ADRs and foreign listings out
# share-count glitches (reverse splits in tiny companies) produce trillion-dollar micro caps: a top-10
# company has real revenue and a market cap below 60x it
m = m[(m.revenue.isna() | ((m.revenue >= 1e9) & (m.mcap <= 60 * m.revenue)))]
m['co'] = m.cik.fillna(m.symbol).astype(str)
m = m.sort_values('mcap', ascending=False).drop_duplicates(['y', 'co'])
m.to_parquet(OUT / 'mcap_yearend.parquet', index=False)
top = m.groupby('y').head(10).sort_values(['y', 'mcap'], ascending=[True, False])
top.to_csv(OUT / 'top10_by_year.csv', index=False)
for y in (1995, 1999, 2000, 2007, 2009, 2015, 2019, 2025):
    z = top[top.y == y]
    print(y, ', '.join(f"{s}:{v / 1e9:.0f}" for s, v in zip(z.symbol, z.mcap)))

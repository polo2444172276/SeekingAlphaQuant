"""P/E at Berkshire's entry for each holding episode, vs the stock's own prior 10-year P/E range and
the market's P/E (Shiller S&P 500 price / trailing 12-month earnings).

P/E = market cap / net income of the last fiscal year that ended before the entry date.
Market cap = split-adjusted close x split-restated shares (shares in clean_yearly are restated for
later splits, so the price must be too; dividends are not taken out).
Writes data/buffett_pit/entry_pe.csv."""
import glob, numpy as np, pandas as pd, pyarrow.dataset as ds, sys
S = sys.argv[1]
cases = pd.read_csv('data/buffett_pit/all_cases.csv')
SYM = {'L:KO': 'KO', 'L:AXP': 'AXP', 'L:WFC': 'WFC', 'L:DIS': 'DIS', 'L:WPO': 'GHC', 'L:IPG': 'IPG'}
cases['tick'] = cases.sym.map(lambda s: SYM.get(s, s))
c = pd.read_parquet('data/clean/clean_yearly.parquet'); c['fe'] = pd.to_datetime(c.fiscal_end)
C = {s: x.drop_duplicates('fe').set_index('fe').sort_index() for s, x in c.groupby('symbol')}
d = ds.dataset(glob.glob(f'{S}/backfill/eod/*.parquet'))
t = d.to_table(filter=ds.field('symbol').isin([s + '.US' for s in cases.tick]),
               columns=['symbol', 'date', 'close', 'adjusted_close']).to_pandas()
t['date'] = pd.to_datetime(t.date)
P = {}
for s, x in t.groupby('symbol'):
    x = x.drop_duplicates('date').set_index('date').sort_index()
    f = (x.close / x.adjusted_close).replace([np.inf, -np.inf], np.nan).ffill(); st = f / f.shift(1)
    j = st.where((st > 1.2) | (st < 1 / 1.2), 1.0).fillna(1.0)
    P[s[:-3]] = x.close * j[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)
sh = pd.read_excel(f'{S}/dl/dam/ie_data.xls', sheet_name='Data', header=7)[['Date', 'P', 'E']]
sh = sh[pd.to_numeric(sh.Date, errors='coerce').notna()]; sh['Date'] = sh.Date.astype(float)
sh['d'] = pd.to_datetime(sh.Date.map(lambda v: f'{int(v)}-{int(round((v % 1) * 100)):02d}-01'))
sh['P'] = pd.to_numeric(sh.P, errors='coerce'); sh['E'] = pd.to_numeric(sh.E, errors='coerce')
mkt = (sh.set_index('d').P / sh.set_index('d').E).dropna()

def pe_at(s, when):
    x, p = C.get(s), P.get(s)
    if x is None or p is None: return np.nan
    fy = x[x.index <= when - pd.Timedelta(days=60)]          # annual report out ~2 months after FY end
    pp = p[:when]
    if not len(fy) or not len(pp) or (when - pp.index[-1]).days > 30: return np.nan
    ni, shr = fy.net_income.iloc[-1], fy.shares.iloc[-1]
    return pp.iloc[-1] * shr / ni if ni and ni > 0 and shr and shr > 0 else np.nan

rows = []
for r in cases.itertuples():
    when = pd.Timestamp(f'{r.buy}-12-31') if str(r.sym).startswith('L:') else None
    if when is None:   # 13F: first quarter-end of the episode
        h = pd.read_parquet('/home/user/personalityinvestment/warren_buffett/data/holdings_quarterly.parquet',
                            columns=['period', 'eodhd_symbol']) if 'H' not in globals() else H
        globals()['H'] = h
        q = pd.to_datetime(h[(h.eodhd_symbol == r.sym + '.US')].period)
        q = q[q.dt.year == r.buy]
        when = q.min() if len(q) else pd.Timestamp(f'{r.buy}-12-31')
    pe = pe_at(r.tick, when)
    hist = [pe_at(r.tick, when - pd.DateOffset(years=k)) for k in range(1, 11)]
    hist = [v for v in hist if v == v and 0 < v < 200]
    m = mkt[:when]
    rows.append(dict(sym=r.sym, buy=r.buy, when=when.date(), pe=pe,
                     own_median_10y=np.median(hist) if len(hist) >= 5 else np.nan,
                     own_pctile=(np.mean([pe > v for v in hist]) if len(hist) >= 5 and pe == pe else np.nan),
                     mkt_pe=m.iloc[-1] if len(m) else np.nan, tsr=r.tsr, excess=r.excess, kind=r.类型))
o = pd.DataFrame(rows)
o['vs_own'] = o.pe / o.own_median_10y; o['vs_mkt'] = o.pe / o.mkt_pe
o.to_csv('data/buffett_pit/entry_pe.csv', index=False)
x = o.dropna(subset=['pe'])
print(len(o), 'with P/E', len(x))
print('median entry P/E', round(x.pe.median(), 1), '| vs own 10y median', round(x.vs_own.median(), 2),
      '| vs market', round(x.vs_mkt.median(), 2), '| own percentile', round(x.own_pctile.median(), 2))
print('share bought below own 10y median', round((x.vs_own < 1).mean(), 2), 'below market P/E', round((x.vs_mkt < 1).mean(), 2))
x['cheap'] = np.where(x.vs_own < 0.8, '比自身10年中位数低20%+', np.where(x.vs_own <= 1.2, '接近自身中位数', '比自身中位数高20%+'))
print(x.groupby('cheap').agg(n=('sym', 'size'), excess=('excess', 'median'), beat=('excess', lambda e: (e > 0).mean())).round(3))
pd.set_option('display.width', 220); pd.set_option('display.max_rows', 200)
print(x.sort_values('buy')[['sym', 'when', 'pe', 'own_median_10y', 'own_pctile', 'mkt_pe', 'excess', 'kind']].round(2).to_string(index=False))

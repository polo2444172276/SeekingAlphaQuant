import json, os, time, requests, sys
from concurrent.futures import ThreadPoolExecutor
D='/tmp/claude-0/s/112772868339/scratchpad/implied/raw'
U=json.load(open('/tmp/claude-0/s/112772868339/scratchpad/implied/universe.json'))
B='https://financialmodelingprep.com/stable/'
EP={'profile':'profile?symbol={s}',
 'inc_a':'income-statement?symbol={s}&period=annual&limit=7',
 'cf_a':'cash-flow-statement?symbol={s}&period=annual&limit=7',
 'inc_q':'income-statement?symbol={s}&period=quarter&limit=5',
 'cf_q':'cash-flow-statement?symbol={s}&period=quarter&limit=5',
 'bs_q':'balance-sheet-statement?symbol={s}&period=quarter&limit=1',
 'est':'analyst-estimates?symbol={s}&period=annual&limit=10'}
S=requests.Session()
def get(sym,k):
    fn=f'{D}/{sym}_{k}.json'
    if os.path.exists(fn) and os.path.getsize(fn)>2: return
    url=B+EP[k].format(s=sym.replace('-','-'))
    for a in range(6):
        try:
            r=S.get(url,timeout=30)
            if r.status_code==429: time.sleep(5*(a+1)); continue
            txt=r.text
            if 'Limit Reach' in txt or r.status_code>=500: time.sleep(5*(a+1)); continue
            open(fn,'w').write(txt); return
        except Exception as e: time.sleep(3)
    print('FAIL',sym,k,flush=True)
jobs=[(s,k) for s in U for k in EP]
with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j:get(*j),jobs))
print('done')

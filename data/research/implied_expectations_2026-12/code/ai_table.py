import json,pandas as pd,sys
sys.path.insert(0,'/tmp/claude-0/s/112772868339/scratchpad/implied/code')
D='/tmp/claude-0/s/112772868339/scratchpad/implied'
df=pd.read_csv(f'{D}/implied_all.csv').set_index('ticker')
GT=0.025;N=10
def pv(revs,ms,r):
    v=sum(R*m/(1+r)**t for t,(R,m) in enumerate(zip(revs,ms),1)); return v+revs[-1]*ms[-1]*(1+GT)/(r-GT)/(1+r)**len(revs)
def solve(f,lo,hi,tgt):
    a,b=f(lo)-tgt,f(hi)-tgt
    if a*b>0: return None
    for _ in range(80):
        m=(lo+hi)/2; c=f(m)-tgt
        if a*c<=0: hi=m
        else: lo,a=m,c
    return (lo+hi)/2
AI='NVDA AVGO AMD MRVL MU SNDK WDC STX CRDO ALAB LITE COHR CIEN ANET FN CLS GLW APH VRT ETN GEV PWR EME FIX STRL DY POWL MOD HUBB CEG VST TLN NRG KLAC LRCX AMAT TER DELL SMCI HPE ORCL MSFT GOOGL AMZN META'.split()
out=[]
for s in AI:
    if s not in df.index: continue
    x=df.loc[s]; fy=x['fy_end']
    e=json.load(open(f'{D}/raw/{s}_est.json')); fut=sorted([y for y in e if y['date']>fy and y.get('revenueAvg')],key=lambda y:y['date'])
    if len(fut)<2: continue
    cons=[y['revenueAvg'] for y in fut[:2]]; EV=x['EV']
    row={'ticker':s,'cons_y2':fut[1]['date'][:4],'cons_rev_y2_bn':cons[1]/1e9,'ttm_m':x['fcf_margin_ttm'],'norm_m':x['fcf_margin_norm'],'wacc':x['wacc']}
    for lab,m in (('ttm',x['fcf_margin_ttm']),('norm',x['fcf_margin_norm'])):
        for rl,r in (('w',x['wacc']),('10',0.10)):
            if pd.notna(m) and m>0:
                row[f'd_{lab}_{rl}']=solve(lambda h:pv(cons+[cons[-1]*(1+h)**j for j in range(1,N-1)],[m]*N,r),-0.9,1.5,EV)
    out.append(row)
o=pd.DataFrame(out); o.to_csv(f'{D}/ai_capex_implied.csv',index=False,float_format='%.4f')
pd.set_option('display.width',200); print(o.round(3).to_string())

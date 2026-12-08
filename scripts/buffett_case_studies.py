"""Write data/buffett_pit/case_studies.md from holding_episodes.csv and letter_episodes.csv.
Run after scripts/buffett_holding_episodes.py and scripts/buffett_letter_episodes.py."""
import pandas as pd, numpy as np
o=pd.read_csv('data/buffett_pit/holding_episodes.csv'); o=o[o.excess.notna()].copy()
o=o[~((o.buy==1998)&o.sym.isin(['AXP','KO','G_old','GHC','WFC','FMCC','DIS']))]   # continuations of letter-era holdings
o['era']='13F'
Lt=pd.read_csv('data/buffett_pit/letter_episodes.csv').rename(columns={'key':'sym','bench':'spy'})
Lt['sym']='L:'+Lt.sym; Lt['era']='股东信'
Lt['rev_pre5']=np.nan; Lt['rev_size_bn']=np.nan
o=pd.concat([Lt,o],ignore_index=True)
N={'KATE':'服装（Liz Claiborne）','JNY':'服装（Jones Apparel）','L:GEICO':'1976 年濒临破产时买入；低成本直销车险，市场份额持续扩大；1996 年全资收购','L:OGIL':'广告公司，1989 年被 WPP 收购','L:IPG':'广告公司，轻资产','L:KLU':'铝业，周期性','L:WPO':'1973 年约四分之一内在价值买入；报纸 + 电视台黄金年代，互联网后衰退；2014 年换股退出大部分','L:SAFC':'财产险','L:HNH':'贵金属加工，周期性；巴菲特后来称之为错误','L:AFP':'波士顿环球报母公司','L:GF':'食品，1985 年被菲利普莫里斯收购','L:MEG':'地方报业 + 电视台','L:RJR':'烟草，1985 年与纳贝斯克合并','L:TL':'时代杂志 + HBO','L:CCB':'1986 年为其收购 ABC 出资；电视网在有线电视冲击下增长放缓；1996 年与迪士尼合并','L:KO':'1988 年股灾后约 15 倍市盈率买入，海外扩张中段；1998 年市盈率升至约 50 倍后回落，此后跑平大盘','L:FRE':'房地美；担心会计和风险，2000 年清仓（2008 年被接管）','L:WFC':'1990 年储贷危机中买入；之后成为全美最赚钱的大银行之一，2016 年丑闻后清仓','L:GUIN':'英国酒业（健力士）','L:G':'1989 年买可转换优先股，1991 年转股；剃须刀全球寡头；2005 年并入宝洁','L:AXP':'1991 年优先股、1994 年起买普通股；持有至今','L:DIS':'首都城市/ABC 并入迪士尼后换得的股票',
'GD':'1992 年 Anders 重组后买入；国防订单稳定，大量回购','WFC':'1990 年储贷危机后买入；2016 年虚假账户丑闻、2018 年被限制资产规模，2020–22 年清仓',
'COST':'会员制零售，靠开新店和会员费持续扩张；2020 年卖出','FMCC':'房地美，2000 年因担心风险卖出',
'DIS':'1996 年首都城市/ABC 并入迪士尼后换得的股票，很快卖出','GAP':'服装零售，买在品牌下滑期','GATX':'铁路车辆租赁，周期性，亏损',
'KO':'1988 年约 15 倍市盈率买入；此段从 2000 年算，当时市盈率约 40 倍以上，之后增长放缓、估值回落','G_old':'1989 年买可转换优先股；2005 年被宝洁收购',
'WSC1':'芒格管理的子公司，2011 年并入伯克希尔','GHC':'华盛顿邮报，1973 年买入；报纸被互联网冲击，收入停滞，2014 年换股退出大部分',
'GLK_old':'特种化学品，周期性','MLI':'铜管制造商，小公司','USG_old':'石膏板，曾因石棉诉讼破产；2019 年被 Knauf 收购','MTB':'管理优秀的地区银行（Wilmers），靠并购扩张',
'AXP':'1991/94 年买入；高端客户与闭环网络，长期持有','GL':'寿险公司（Torchmark），增长慢但持续回购','SJR':'加拿大有线电视','SEE':'包装材料，当时受石棉诉讼拖累',
'STI_old':'地区银行，2008 年危机受重创','NKE':'品牌 + 全球扩张','HRB':'报税服务，高回报率、大量回购','MCO':'2000 年从邓白氏分拆；评级寡头，需求随债券市场扩大',
'TT':'American Standard（空调、卫浴），重组后利润大增','IRM':'档案存储，靠并购扩张','DOV':'工业多元化，买在 2001 年衰退期','CMCSA':'有线电视，资本开支重，自由现金流低',
'PIR':'家居零售，被竞争淘汰','BUD_old':'百威，2008 年被英博收购','PG':'2005 年吉列并入宝洁后持有；品类成熟，增长约 2–3%',
'HD':'买在 2005 年房地产高点前后','LOW':'同上，房地产泡沫破裂','WMT':'已是全球最大零售商，增长放缓，2018 年清仓','AMP':'美国运通分拆出的资产管理公司',
'COP':'2008 年油价高点附近大量买入，巴菲特在 2008 年股东信里承认是重大错误','USB':'地区银行，2023 年前后基本清仓','GE':'业务过度多元、金融业务爆雷，每股利润大幅下降',
'UNH':'医疗保险，此段 2006–09 年','NSC':'铁路，最终收购 BNSF 之前的试水','BNI':'BNSF 铁路，2010 年被伯克希尔全资收购','JNJ':'制药 + 器械 + 消费品；专利悬崖，2023 年前后清仓',
'UNP':'铁路，同期少量持有','BAC':'2007–10 年普通股，金融危机中大跌','KMX':'二手车零售，小仓位','BK':'托管银行，低增长',
'DTV_old':'卫星电视，2015 年被 AT&T 收购','MA':'支付网络，现金转向刷卡的长期趋势','V':'同上，寡头 + 按交易额抽成','DVA':'透析服务，双寡头，靠回购提升每股利润',
'IBM':'2011 年买入时看起来稳健，之后收入持续下降；巴菲特 2017 年承认看错并清仓','DE':'农机，周期性','PCP':'航空零部件，2016 年被伯克希尔全资收购','VRSN':'.com 域名注册的独家运营者，收入增长慢但利润率极高',
'MDLZ':'零食，品类成熟','NOV':'油服设备，油价暴跌前买入','GM':'汽车，重资产、周期性，每股利润几乎不增长','WBC':'卡车制动系统，被 ZF 收购',
'VIAB':'有线电视节目，被流媒体冲击','PSX':'炼油，2014 年部分换成 Lubrizol 的添加剂业务','CBI':'工程承包，项目亏损，股价暴跌','GS':'2008 年危机中买优先股 + 认股权证，此段是认股权证换成的普通股',
'SU':'加拿大油砂，油价下跌','LBTYK':'欧洲有线电视，杠杆高，增长停滞','VZ':'电信，已经很大，增长停滞','QSR':'汉堡王 + Tim Hortons 合并，伯克希尔提供优先股融资',
'AXTA':'汽车涂料，增长弱','KHC':'2015 年和 3G 合并卡夫与亨氏；品牌老化、削减投入，2019 年计提巨额减值；巴菲特承认买贵了',
'UAL':'航空，2020 年新冠期间清仓','LUV':'同上','DAL':'同上','AAL':'同上','CHTR':'有线宽带，被光纤和 5G 竞争，用户见顶',
'AAPL':'约 10–12 倍市盈率买入；生态系统 + 服务收入扩张，市盈率之后升到 30 倍以上','SIRI':'卫星广播，用户增长见顶','TEVA':'仿制药，负债高、价格战',
'STOR':'房地产信托','SYF':'信用卡发卡行','PNC':'地区银行，2020 年疫情初期清仓','JPM':'同上','STNE':'巴西支付，竞争激烈','AMZN':'电商 + 云计算，收入高速增长',
'RH':'高端家居，利润率大幅提升','KR':'超市，规模大、增长慢','CVX':'石油，2022 年油价上涨受益','TMUS':'美国电信第三名，合并 Sprint 后抢份额',
'SNOW':'IPO 买入，估值极高','AON':'保险经纪，双寡头之一','OXY':'石油；2019 年为其收购 Anadarko 提供优先股融资，2022 年起大量买普通股','ALLY':'汽车贷款，利率上升受压',
'PARA_old2':'电视和电影，被流媒体冲击','NU':'巴西数字银行，用户高速增长','C':'大银行，估值低但盈利能力弱','CB':'财产险，承保纪律好','LEN-B':'住宅建筑，周期性','COF':'信用卡银行'}
cyc={'L:KLU','L:HNH','COP','XOM','OXY','CVX','PSX','SU','NOV','AAL','DAL','LUV','UAL','GM','DE','NRG','CE','NUE','LEN-B','GATX','GLK_old','TT','DOV','HD','LOW','CBI','AXTA','MLI','USG_old','BNI','NSC','UNP'}
fin={'L:GEICO','L:SAFC','L:FRE','L:WFC','L:AXP','AXP','MTB','WFC','C','USB','PNC','BAC','BK','GS','JPM','SYF','ALLY','COF','TRV','CB','GL','AON','FMCC','STI_old','AMP','NU','STNE','WSC1'}
def kind(r):
    if r.sym in cyc: return '周期/商品'
    if r.sym in fin: return '金融'
    if r.eps_dur==r.eps_dur:
        return '增长型' if r.eps_dur>=0.07 else '低增长'
    return '其他/无数据'
o['类型']=[kind(r) for r in o.itertuples()]
o['note']=o.sym.map(N).fillna('')
f=lambda v,p=1: '' if v!=v else f'{v*100:.{p}f}%'
L=['# 巴菲特 / 伯克希尔持仓案例（1977–2026）','',
'带 * 的是 1977–1997 股东信时代的持仓（股东信只列出大额持仓）：有 EODHD 价格的用含分红收益、基准用 Shiller 标普 500 含分红指数；已退市的用股东信里年末市值 / 股数推算价格（不含分红，基准也用不含分红的标普 500），持有期跨到 1998 年后的接 13F 数据。','',
'数据：伯克希尔 13F 持仓（经 PersonalityInvestment 整理），每段连续持有（中断超过一年算新的一段），权重峰值至少 0.3%、持有至少 2 年。',
'收益为持有期间含分红的年化收益；SPY 超额 = 同期减去标普 500 ETF。收入和每股利润增长来自清洗后的财务数据。',
'局限：13F 从 1998 年开始，1998 年前买入的（可口可乐、美国运通、富国银行等）从 13F 第一段算起；2010 年后部分小仓位由 Todd Combs / Ted Weschler 管理；“持有至今”算到最新 13F。','',
'| 股票 | 买入 | 卖出 | 年数 | 峰值权重 | 年化收益 | 超额 | 买入前5年收入增长 | 买入时收入(十亿$) | 持有期收入增长 | 持有期每股利润增长 | 类型 | 说明 |','|---|---|---|---|---|---|---|---|---|---|---|---|---|']
for r in o.sort_values('excess',ascending=False).itertuples():
    L.append(f"| {r.sym.replace('L:','')}{'*' if r.era=='股东信' else ''} | {r.buy} | {'至今' if r.sold=='held' else r.sold} | {r.yrs} | {r.maxw:.1f}% | {f(r.tsr)} | {f(r.excess)} | {f(r.rev_pre5,0)} | {'' if r.rev_size_bn!=r.rev_size_bn else round(r.rev_size_bn)} | {f(r.rev_dur)} | {f(r.eps_dur)} | {r.类型} | {r.note} |")
open('data/buffett_pit/case_studies.md','w').write('\n'.join(L)+'\n')
x=o[o.yrs>=3]
print(len(o), len(x))
print(x.groupby('类型').agg(n=('sym','size'),ret=('tsr','median'),exc=('excess','median'),beat=('excess',lambda e:(e>0).mean())).round(3))
print(o[o.note==''].sym.tolist())
x['decade']=(x.buy//10*10).astype(str)+'s'
print(x.groupby('decade').agg(n=('sym','size'),ret=('tsr','median'),exc=('excess','median'),beat=('excess',lambda e:(e>0).mean())).round(3))
print(x.groupby('era').agg(n=('sym','size'),ret=('tsr','median'),exc=('excess','median'),beat=('excess',lambda e:(e>0).mean())).round(3))
o.to_csv('data/buffett_pit/all_cases.csv',index=False)

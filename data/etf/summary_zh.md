# 全球 ETF 长期平均对数收益排名(数据截至 2026-12-18)

脚本:`scripts/etf_fetch.py`(抓数据)、`scripts/etf_rank.py`(清洗 + 排名)。原始数据在 Supabase Storage `market-data`
桶 `eodhd/etf/`(listings.parquet、eod/exchange=EX/part-*.parquet、forex.parquet、fundamentals/、stats.parquet)。

> **2026-12-31 更正**：之前版本里非美元 ETF 的美元年化收益算错了（汇率起点没对齐）：英镑/欧元/瑞郎产品被高估 1–3 个百分点/年，港币/韩元/台币产品被低估。`scripts/etf_rank.py` 已修正，下面的排名表 CSV（`ranking_*.csv`）已按修正后口径重算；正文里的旧数字以 CSV 为准。
> 前 20 名的对数收益曲线、统计表（年化、累计、最大回撤、夏普、β、α）和主动/被动标注见 `data/etf/plots/top_etf_log_pnl.html`（数据截至 2026-12-30）和 `top_etf_stats.csv`。

## 1. 口径

- **平均对数收益** = 日对数收益(复权价 adjusted_close)的年化均值 = (ln P_末 − ln P_初) / 年数 = **ln(1 + CAGR)**。
  例如 14.0% 的对数收益 ≈ 15.0% 的年复合收益。
- 同时给出本币和美元口径(汇率用 EODHD `USDXXX.FOREX` 取倒数;GBX/ZAC 按 1/100)。**排名按美元口径**,这样不同货币的上市可比。
- 同一产品在多个交易所/币种上市(UCITS ETF 常见)按 **ISIN 合并**,每个 ISIN 只留一个主上市:历史最长,其次最近一年成交额最大。
  拉美的美国 ETF 二次上市(MX/SN/BA/LIM/SA,常无 ISIN)并到美国上市。
- 分开排名:≥10 / ≥15 / ≥20 年历史;另外按固定窗口 2006-01-01、2011-01-01、2016-01-01 至今(只含仍在市且窗口开始前已上市的),
  避免"刚好在牛市起点上市"的 ETF 占便宜。
- 超额收益:对 SPY(美元)、ACWI(美元,2008 年起)和本地宽基 ETF(本币;US=SPY, LSE=ISF, XETRA=EXS1, TO=XIU, SW=CSSMI,
  PA=CAC, AS=IAEX, KO=069500, SHG=510050, SHE=159901, AU=STW, HK=2800, JSE=STX40, MX=NAFTRACISHRS, SA=BOVA11, TW/TWO=0050),
  均在该 ETF 自己的起止日期上比较。
- 杠杆/反向 ETF(名称规则 + 基本面描述)、ETN/ETC(含比特币 tracker 证书)、疑似封闭式基金或被 EODHD 错标为 ETF 的个股,
  不进主排名;杠杆/反向单独排名。
- 风险:年化波动、最大回撤、对数收益/波动(类 Sharpe,无无风险利率)、最差完整自然年。

## 2. 数据量

- EODHD 上 Type=ETF 的上市共 **29,925** 个(在市 21,551,退市 8,374;43 个交易所;未含德国地方交易所
  F/STU/MU/DU/HM/HA/BE,它们只是重复挂牌;EODHD 没有日本、印度)。有价格历史的 **28,255** 个,
  按 ISIN 合并后 **22,788** 个产品。每个交易所的数量见 `listings_summary.csv`。
- 基本面(费率、规模、成立日、指数、注册地等)只抓了排名靠前的 645 个候选(每个 10 额度)。
- 可排名(非杠杆、数据干净):≥10 年 3,641 个,≥15 年 1,795 个,≥20 年 539 个;
  杠杆/反向 ≥10 年 425 个。

## 3. 主要结论

1. **最高的长期平均对数收益几乎全是美国科技 / 纳斯达克 100 / 半导体**,其次是美国成长风格和航空国防。
   ≥15 年前 50 名:科技/纳指 19 个,宽基(基本都是 S&P 500 / MSCI USA 的欧洲 UCITS 版本)
   21 个,成长/风格 6 个。
   ≥20 年前 50 名:科技 17,宽基 11,
   风格 10,医疗/生物科技 7。
   没有一个主动管理、非美国股票、债券或商品 ETF 进入 ≥15/≥20 年前 20。
2. **能长期跑赢 SPY 的 ETF 很少**:≥10 年里只有 4.9% 跑赢 SPY(美元,同期),≥15 年 6.1%,
   ≥20 年 13.9%。固定窗口:2006 年至今 SPY 年化对数收益 10.2%,
   仍在市的 345 只里 9.9% 跑赢;2011 年至今 SPY 12.7%,
   3.9% 跑赢;2016 年至今 SPY 13.2%,6.5% 跑赢。
   中位数 ETF 的美元对数收益只有约 4.5%/年(≥10 年)到 6.4%/年(≥20 年)。
3. **≥15 年排名有"起点偏差"**:前几名很多是 2009-2011 年(金融危机底部)才上市的欧洲 UCITS 纳指/科技/S&P 500 产品,
   它们高是因为起点低,不是因为产品更好。看固定窗口更公平:2006 年至今第一是 SOXX(15.6%),然后 PSI、VGT、IGM、XLK、IYW、QQQ
   (14.1%);2011 年至今仍是半导体(SOXX 20.9%)和美国科技。
4. **高收益伴随高风险**:半导体 ETF 波动 33-34%、最大回撤 63-70%;QQQ/XLK 从 2000 年起最大回撤 82-83%。
   类 Sharpe(对数收益/波动)最高的反而是 S&P 500 / MSCI USA 宽基和大盘成长(约 0.7-0.9),半导体只有约 0.45。
5. **杠杆 ETF**:≥15 年里 TECL(34.1%)、TQQQ(33.1%)、UPRO(26.8%)、SOXL(25.8%)排在最前,但最大回撤 77-91%,
   而且它们是例外:≥10 年历史的 425 个杠杆/反向产品里,做多杠杆的中位数是 -5.4%/年(244 个),反向的中位数 -23.7%/年(181 个);
   一年以上历史的全部杠杆/反向产品中,做多中位数 -12.0%/年,反向 -35.1%/年。杠杆 ETF 的高收益只属于"标的本身长期大涨且波动可控"的少数。
6. **比特币**:GBTC(信托,2024 年转 ETF)11.6 年 36.8%/年,波动 79%、最大回撤 90%;XBT Provider 的比特币 tracker 是 ETN,未进主排名。

## 4. 幸存者偏差

- 一年以上历史、非杠杆、数据干净的产品里,仍在市的中位数美元对数收益 3.6%/年,
  已退市的只有 1.3%/年(退市产品的中位寿命 4.6 年;在市 12,588 / 退市 3,120)。
- ≥10 年组中 12.3% 已退市;如果忽略退市产品,中位数从 4.5% 升到 4.7%。
  ≥15 年组 5.6% 已退市(中位数 4.7% → 4.9%),
  ≥20 年组 3.3%。前 50 名里退市的:≥10 年 6 个、≥15 年 1 个、≥20 年 0 个
  (多是被合并的 ComStage/Lyxor 产品,收益并不差)。所以**排名顶部几乎不受幸存者偏差影响,但"平均 ETF 能赚多少"会被高估**。
- 按上市年份(首个价格日)的存活率见 `survivorship_by_launch_year.csv`:2010-2015 年上市的只有约 50-60% 还在,2006-2009 年约 57-73%。
  注意 EODHD 对 2010 年前退市 ETF 的覆盖不全(例如 2001 年上市的存活率 98% 不可信),真实死亡率更高。

## 5. 数据问题与清洗(每一处都记在 `cleaning.csv`)

- `spike_revert`: 38,966
- `large_move_kept`: 3,931
- `truncated_after_gap`: 2,646
- `split_unadjusted`: 734
- `truncated_at_break`: 609
- `first_print_dropped`: 138
- `truncated_before_inception`: 71
- `unit_change_x100`: 57
- 另外 3,385 个上市被标记为 stale(零收益日 > 40%、缺口 > 60 天、每年观测 < 120)、noisy(价格来回跳的坏数据)
  或 adj_suspect(复权价和收盘价每年差 > 15% 或一次除息 > 25%,即 EODHD 的分红复权因子坏了,例如 ZLC.TO、EPS.MX 显示 40-50%/年),
  不进排名。
- 典型问题:回收再用的代码(老证券的价格接在新 ETF 前面,例如 CRUZ.US、WPAY.US、FRDM.US;按 >60 天缺口截断,
  有基本面的再按成立日截断);上市首日 999999.99 之类的坏价;未复权的拆股/合股(杠杆 ETF 最多,1:4、1:10、1:20 合股);
  LSE 的便士/英镑(GBX/GBP)单位切换(×100);EODHD 错把公司股票标为 ETF(Ablynx NV、ARM ADR 等,手工排除)。
- 交叉验证(`crosscheck.csv`):各排名前 50 共 136 个与 Yahoo 复权价比较(同一清洗规则),**123 个全期一致(差 ≤ 1 个百分点/年),
  5 个近 10 年一致**(早期是 Yahoo 自己没复权 100:1 / 200:1 拆股:CL2.PA、LQQ.PA;或 Yahoo 欧洲分红型份额不含分红:EXXT、UBU9、UBU3),
  1 个不一致(NADQ.SW,差 1.2 个百分点/年,分红型份额,Yahoo 疑似不含分红),7 个 Yahoo 没有数据(已退市或改名)。

## 6. 注意事项

- 对数收益是几何收益,与算术平均日收益 ×252 不同;波动越大两者差越多(杠杆 ETF 尤其)。
- 美元口径的欧洲/加拿大上市受汇率影响:同一指数的 EUR 份额和 USD 份额美元口径一致,本币口径不同;对冲份额(如 ZQQ.TO)本币收益高于美元收益。
- 费率:美国基金用 NetExpenseRatio,UCITS 等用 Ongoing_Charge(百分数),EODHD 缺失时为空。主动/被动的判断来自名称和描述,
  EODHD 的 Index_Name 经常为空(例如 QQQ),所以 `active` 只是近似。
- 基本面只覆盖候选;其他 ETF 的杠杆判断只靠名称,少数杠杆产品可能混在 ≥10 年的长尾里(不影响前列)。
- 起点:EODHD 对 2000 年前的非美国 ETF 历史覆盖有限;XETRA/LSE 很多产品的首个价格晚于真实成立日。

## 7. 排名表(美元口径排序;maxdd = 最大回撤;excess_spy_usd = 同期减 SPY)

完整前 300 名见 `ranking_unlev_{10,15,20}y.csv`,杠杆见 `ranking_lev_*.csv`,固定窗口见 `ranking_window_*.csv`。

### ≥15 年(非杠杆)

| rank | symbol | isin | name | type | expense_ratio | years | ann_log_local | ann_log_usd | excess_spy_usd | vol_usd | maxdd_usd | worst_year_usd | alive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | LYPG.XETRA | LU0533033667 | Amundi MSCI World Information Technology UCITS ETF EUR Acc | tech/Nasdaq/innovation | 0.3% | 16.2 | 17.8% | 18.2% | 5.1% | 20.8% | 36.2% | -32.2% | True |
| 2 | XLKS.LSE | IE00B3VSSL01 | Invesco Technology S&P US Select Sector UCITS ETF | tech/Nasdaq/innovation | 0.1% | 16.9 | 17.3% | 17.3% | 4.6% | 20.6% | 34.3% | -29.1% | True |
| 3 | CSNDX.SW | IE00B53SZB19 | iShares NASDAQ 100 UCITS ETF USD (Acc) | tech/Nasdaq/innovation | 0.3% | 16.9 | 16.8% | 16.8% | 3.8% | 19.4% | 35.1% | -34.1% | True |
| 4 | LYTNOW.SW | LU0533033741 | Lyxor MSCI World Information Technology TR UCITS ETF - C-USD | tech/Nasdaq/innovation | 0.3% | 16.1 | 16.1% | 16.1% | 3.1% | 21.5% | 35.8% | -32.7% | True |
| 5 | XAR.US | US78464A6313 | SPDR® S&P Aerospace & Defense ETF | other sector/thematic | 0.4% | 15.2 | 15.8% | 15.8% | 2.0% | 22.8% | 46.4% | -5.0% | True |
| 6 | EL4Z.XETRA | DE000ETFL268 | Deka MSCI USA UCITS ETF | broad equity/other | 0.3% | 17.4 | 14.6% | 15.0% | 1.3% | 16.3% | 34.7% | -20.9% | True |
| 7 | PSI.US | US46137V6478 | Invesco Dynamic Semiconductors ETF | tech/Nasdaq/innovation | 0.6% | 21.5 | 14.9% | 14.9% | 4.7% | 33.5% | 63.0% | -46.2% | True |
| 8 | IWY.US | US4642894384 | iShares Russell Top 200 Growth ETF | factor/size/style | 0.2% | 17.2 | 14.9% | 14.9% | 2.0% | 19.2% | 32.7% | -29.9% | True |
| 9 | VOOG.US | US9219325050 | Vanguard S&P 500 Growth Index Fund ETF Shares | factor/size/style | 0.1% | 16.3 | 14.8% | 14.8% | 1.4% | 19.1% | 32.7% | -29.5% | True |
| 10 | EXXT.XETRA | DE000A0F5UF5 | iShares NASDAQ-100® UCITS ETF (DE) EUR | tech/Nasdaq/innovation | 0.3% | 20.7 | 14.3% | 14.7% | 4.5% | 20.9% | 53.4% | -44.1% | True |
| 11 | SCHG.US | US8085243009 | Schwab U.S. Large-Cap Growth ETF | factor/size/style | 0.0% | 17.0 | 14.7% | 14.7% | 1.8% | 19.9% | 34.6% | -31.8% | True |
| 12 | SC0H.XETRA | IE00B60SX170 | Invesco MSCI USA UCITS ETF EUR | broad equity/other | 0.1% | 17.2 | 14.2% | 14.7% | 1.8% | 16.2% | 34.7% | -20.2% | True |
| 13 | XSW.US | US78464A5992 | SPDR® S&P Software & Services ETF | tech/Nasdaq/innovation | 0.4% | 15.2 | 14.6% | 14.6% | 0.8% | 24.3% | 45.4% | -34.2% | True |
| 14 | VONG.US | US92206C6802 | Vanguard Russell 1000 Growth Index Fund ETF Shares | factor/size/style | 0.1% | 16.2 | 14.5% | 14.5% | 1.4% | 19.4% | 32.7% | -29.2% | True |
| 15 | 500.PA | LU1681048804 | Amundi Index Solutions - Amundi S&P 500 UCITS ETF C EUR | broad equity/other | 0.1% | 16.5 | 13.8% | 14.2% | 1.0% | 16.0% | 34.2% | -19.1% | True |
| 16 | XSD.US | US78464A8624 | SPDR® S&P Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 20.9 | 14.1% | 14.1% | 3.9% | 33.5% | 64.6% | -47.7% | True |
| 17 | LYPS.XETRA | LU0496786574 | Multi Units Luxembourg - Lyxor S&P 500 UCITS ETF | broad equity/other | 0.1% | 16.7 | 13.7% | 14.1% | 1.4% | 16.1% | 34.3% | -18.8% | True |
| 18 | VRGWX.US | US92206C6729 | Vanguard Russell 1000 Growth Index Fund Institutional Shares | factor/size/style | 0.1% | 16.0 | 14.0% | 14.0% | 1.3% | 19.7% | 32.7% | -29.2% | True |
| 19 | ZQQ.TO | CA05571N1078 | BMO NASDAQ 100 Equity (CAD Hedged) | tech/Nasdaq/innovation |  | 16.9 | 16.0% | 13.8% | 0.9% | 24.9% | 42.1% | -38.2% | True |
| 20 | QQC-F.TO | CA46090T1003 | CI Invesco NASDAQ 100 Index ETF | tech/Nasdaq/innovation | 0.2% | 15.5 | 16.2% | 13.8% | 0.8% | 24.6% | 41.7% | -37.9% | True |

### ≥20 年(非杠杆)

| rank | symbol | isin | name | type | expense_ratio | years | ann_log_local | ann_log_usd | excess_spy_usd | vol_usd | maxdd_usd | worst_year_usd | alive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | PSI.US | US46137V6478 | Invesco Dynamic Semiconductors ETF | tech/Nasdaq/innovation | 0.6% | 21.5 | 14.9% | 14.9% | 4.7% | 33.5% | 63.0% | -46.2% | True |
| 2 | EXXT.XETRA | DE000A0F5UF5 | iShares NASDAQ-100® UCITS ETF (DE) EUR | tech/Nasdaq/innovation | 0.3% | 20.7 | 14.3% | 14.7% | 4.5% | 20.9% | 53.4% | -44.1% | True |
| 3 | XSD.US | US78464A8624 | SPDR® S&P Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 20.9 | 14.1% | 14.1% | 3.9% | 33.5% | 64.6% | -47.7% | True |
| 4 | EQQQ.SW | IE0032077012 | Invesco EQQQ NASDAQ-100 UCITS ETF | tech/Nasdaq/innovation | 0.3% | 22.3 | 13.6% | 13.6% | 3.4% | 20.8% | 53.1% | -44.5% | True |
| 5 | VGT.US | US92204A7028 | Vanguard Information Technology Index Fund ETF Shares | tech/Nasdaq/innovation | 0.1% | 22.9 | 13.4% | 13.4% | 3.5% | 23.0% | 54.6% | -42.8% | True |
| 6 | QTEC.US | US3373451026 | First Trust NASDAQ-100-Technology Sector Index Fund | tech/Nasdaq/innovation | 0.6% | 20.6 | 13.4% | 13.4% | 3.3% | 26.5% | 58.9% | -45.1% | True |
| 7 | RSPT.US | US46137V2824 | Invesco S&P 500 Equal Weight Technology ETF | tech/Nasdaq/innovation | 0.4% | 20.1 | 13.3% | 13.3% | 3.3% | 23.7% | 58.9% | -45.7% | True |
| 8 | FBT.US | US33733E2037 | First Trust NYSE Arca Biotechnology Index Fund | healthcare/biotech | 0.6% | 20.5 | 13.2% | 13.2% | 2.7% | 25.4% | 40.5% | -19.6% | True |
| 9 | IGPT.US | US46137V6395 | Invesco AI and Next Gen Software ETF | tech/Nasdaq/innovation | 0.6% | 21.5 | 13.1% | 13.1% | 2.9% | 25.2% | 50.1% | -33.6% | True |
| 10 | FDN.US | US33733E3027 | First Trust Dow Jones Internet Index Fund | tech/Nasdaq/innovation | 0.5% | 20.5 | 12.8% | 12.8% | 2.3% | 25.6% | 61.5% | -45.5% | True |
| 11 | SOXX.US | US4642875235 | iShares Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 25.4 | 12.3% | 12.3% | 3.5% | 34.2% | 70.2% | -51.7% | True |
| 12 | PTF.US | US46137V8110 | Invesco DWA Technology Momentum ETF | tech/Nasdaq/innovation | 0.6% | 20.2 | 12.3% | 12.3% | 2.2% | 30.1% | 55.4% | -41.1% | True |
| 13 | PPA.US | US46137V1008 | Invesco Aerospace & Defense ETF | other sector/thematic | 0.6% | 21.1 | 12.3% | 12.3% | 1.9% | 20.8% | 57.4% | -37.4% | True |
| 14 | KNCT.US | US46137V6882 | Invesco Next Gen Connectivity ETF | tech/Nasdaq/innovation | 0.4% | 21.5 | 12.2% | 12.2% | 2.0% | 25.1% | 57.2% | -38.4% | True |
| 15 | ONEQ.US | US3159128087 | Fidelity® Nasdaq Composite Index® ETF | tech/Nasdaq/innovation | 0.2% | 23.2 | 12.1% | 12.1% | 1.8% | 21.0% | 55.1% | -39.8% | True |
| 16 | ITA.US | US4642887602 | iShares U.S. Aerospace & Defense ETF | other sector/thematic | 0.4% | 20.6 | 11.4% | 11.4% | 1.3% | 22.8% | 59.7% | -38.6% | True |
| 17 | IGM.US | US4642875490 | iShares Expanded Tech Sector ETF | tech/Nasdaq/innovation | 0.4% | 25.7 | 11.4% | 11.4% | 2.5% | 25.2% | 65.6% | -43.5% | True |
| 18 | PJP.US | US46137V6627 | Invesco Dynamic Pharmaceuticals ETF | healthcare/biotech | 0.6% | 21.5 | 11.2% | 11.2% | 1.0% | 19.0% | 37.1% | -19.2% | True |
| 19 | VUG.US | US9229087369 | Vanguard Growth Index Fund ETF Shares | factor/size/style | 0.0% | 22.9 | 11.2% | 11.2% | 1.2% | 20.2% | 50.7% | -38.0% | True |
| 20 | XBI.US | US78464A8707 | SPDR® S&P Biotech ETF | healthcare/biotech | 0.4% | 20.9 | 11.1% | 11.1% | 0.9% | 30.6% | 63.9% | -25.9% | True |

### ≥10 年(非杠杆)

| rank | symbol | isin | name | type | expense_ratio | years | ann_log_local | ann_log_usd | excess_spy_usd | vol_usd | maxdd_usd | worst_year_usd | alive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | GBTC.US | US3896371099 | Grayscale Bitcoin Trust (BTC) | crypto | 1.5% | 11.6 | 36.8% | 36.8% | 24.4% | 79.2% | 89.9% | -82.1% | True |
| 2 | SMH.US | US92189F6768 | VanEck Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 15.0 | 25.0% | 25.0% | 11.5% | 30.8% | 45.3% | -33.5% | True |
| 3 | FTXL.US | US33738R8117 | First Trust Nasdaq Semiconductor ETF | tech/Nasdaq/innovation | 0.6% | 10.2 | 23.1% | 23.1% | 9.6% | 36.6% | 43.9% | -33.9% | True |
| 4 | XDWT.XETRA | IE00BM67HT60 | Xtrackers MSCI World Information Technology UCITS ETF 1C | tech/Nasdaq/innovation | 0.2% | 10.7 | 19.6% | 20.2% | 6.8% | 22.5% | 36.0% | -32.0% | True |
| 5 | WTEC.LSE | IE00BYTRRD19 | SSgA SPDR ETFs Europe II Public Limited Company - SPDR MSCI  | tech/Nasdaq/innovation | 0.3% | 10.6 | 19.7% | 19.7% | 6.2% | 22.5% | 36.0% | -31.5% | True |
| 6 | C011.XETRA | LU0378449770 | ComStage - Nasdaq-100 UCITS ETF | tech/Nasdaq/innovation | 0.2% | 12.0 | 18.2% | 19.7% | 9.2% | 26.4% | 39.5% | -1.4% | False |
| 7 | ZPDT.XETRA | IE00BWBXM948 | SPDR® S&P® U.S. Technology Select Sector UCITS ETF EUR | tech/Nasdaq/innovation | 0.1% | 11.4 | 18.9% | 19.5% | 6.8% | 22.3% | 33.7% | -29.6% | True |
| 8 | PUST.PA | FR0011871110 | Amundi PEA Nasdaq-100 UCITS ETF Acc | tech/Nasdaq/innovation | 0.3% | 12.5 | 18.3% | 18.8% | 6.6% | 20.2% | 35.2% | -33.9% | True |
| 9 | FTEC.US | US3160928087 | Fidelity® MSCI Information Technology Index ETF | tech/Nasdaq/innovation | 0.1% | 13.1 | 18.7% | 18.7% | 6.2% | 23.8% | 35.0% | -29.6% | True |
| 10 | LYPG.XETRA | LU0533033667 | Amundi MSCI World Information Technology UCITS ETF EUR Acc | tech/Nasdaq/innovation | 0.3% | 16.2 | 17.8% | 18.2% | 5.1% | 20.8% | 36.2% | -32.2% | True |
| 11 | ARKW.US | US00214Q4010 | ARK Next Generation Internet ETF | tech/Nasdaq/innovation | 0.9% | 12.2 | 18.1% | 18.1% | 5.8% | 36.0% | 80.0% | -67.5% | True |
| 12 | 9834.HK | HK0000297678 | iShares NASDAQ 100 USD | tech/Nasdaq/innovation | 0.3% | 10.5 | 17.8% | 17.8% | 4.2% | 21.6% | 35.1% | -26.1% | True |
| 13 | XLKS.LSE | IE00B3VSSL01 | Invesco Technology S&P US Select Sector UCITS ETF | tech/Nasdaq/innovation | 0.1% | 16.9 | 17.3% | 17.3% | 4.6% | 20.6% | 34.3% | -29.1% | True |
| 14 | 9074.HK | HK0000297793 | iShares CORE MSCI Taiwan USD | single country/EM | 0.3% | 10.5 | 17.1% | 17.1% | 3.6% | 24.9% | 40.2% | -29.1% | True |
| 15 | NADQ.SW | LU2197908721 | Lyxor Nasdaq 100 ETF Dis | tech/Nasdaq/innovation |  | 14.3 | 16.0% | 17.0% | 4.1% | 21.2% | 36.1% | -33.7% | True |
| 16 | TLV.US |  | Invesco S&P/TSX Composite Low Vol ETF | broad equity/other |  | 10.4 | 16.9% | 16.9% | 3.8% | 33.1% | 54.7% | -37.2% | False |
| 17 | CSNDX.SW | IE00B53SZB19 | iShares NASDAQ 100 UCITS ETF USD (Acc) | tech/Nasdaq/innovation | 0.3% | 16.9 | 16.8% | 16.8% | 3.8% | 19.4% | 35.1% | -34.1% | True |
| 18 | USPY.LSE | IE00BYPLS672 | L&G Cyber Security UCITS ETF | tech/Nasdaq/innovation | 0.7% | 11.2 | 16.6% | 16.6% | 2.9% | 24.8% | 39.4% | -32.6% | True |
| 19 | VUSA.LSE | IE00B3XXRP09 | Vanguard S&P 500 UCITS ETF | broad equity/other | 0.1% | 14.6 | 14.7% | 16.4% | 2.9% | 15.4% | 33.5% | -18.7% | True |
| 20 | C012.XETRA | LU0488316133 | ComStage - S&P 500 UCITS ETF | broad equity/other | 0.1% | 10.3 | 14.6% | 16.3% | 3.5% | 19.2% | 29.8% | -5.5% | False |

### 杠杆/反向 ≥15 年

| rank | symbol | isin | name | type | expense_ratio | years | ann_log_local | ann_log_usd | excess_spy_usd | vol_usd | maxdd_usd | worst_year_usd | alive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | TECL.US | US25459W1027 | Direxion Daily Technology Bull 3X Shares | leveraged/inverse | 0.9% | 18.0 | 34.1% | 34.1% | 20.7% | 67.1% | 78.0% | -74.3% | True |
| 2 | TQQQ.US | US74347X8314 | ProShares UltraPro QQQ | leveraged/inverse | 0.9% | 16.8 | 33.1% | 33.1% | 20.0% | 61.7% | 81.7% | -79.1% | True |
| 3 | UPRO.US | US74347X8645 | ProShares UltraPro S&P500 | leveraged/inverse | 0.9% | 17.5 | 26.8% | 26.8% | 13.2% | 51.9% | 76.8% | -56.8% | True |
| 4 | SOXL.US | US25459W4583 | Direxion Daily Semiconductor Bull 3X Shares | leveraged/inverse | 0.8% | 16.8 | 25.8% | 25.8% | 13.0% | 93.8% | 90.5% | -85.7% | True |
| 5 | CL2.PA | FR0010755611 | Amundi ETF Leveraged MSCI USA Daily UCITS ETF | leveraged/inverse | 0.5% | 17.4 | 25.2% | 25.6% | 11.9% | 31.3% | 59.9% | -37.0% | True |
| 6 | LQQ.PA | FR0010342592 | Amundi Nasdaq-100 Daily (2x) Leveraged UCITS ETF Acc | leveraged/inverse | 0.6% | 20.4 | 23.3% | 23.6% | 13.3% | 41.1% | 78.9% | -68.2% | True |
| 7 | SPXL.US | US25459W8626 | Direxion Daily S&P500® Bull 3X Shares | leveraged/inverse | 0.9% | 18.1 | 23.5% | 23.5% | 10.5% | 55.5% | 76.9% | -56.6% | True |
| 8 | CURE.US | US25459Y8764 | Direxion Daily Healthcare Bull 3X Shares | leveraged/inverse | 1.0% | 15.5 | 22.5% | 22.5% | 9.5% | 48.6% | 69.2% | -20.5% | True |
| 9 | USD.US | US74347R6696 | ProShares Ultra Semiconductors | leveraged/inverse | 0.9% | 19.9 | 21.8% | 21.8% | 11.9% | 63.9% | 88.6% | -79.8% | True |
| 10 | UDOW.US | US74347X8231 | ProShares UltraPro Dow30 | leveraged/inverse | 0.9% | 16.8 | 21.6% | 21.6% | 8.5% | 49.3% | 80.3% | -32.4% | True |
| 11 | QLD.US | US74347R2067 | ProShares Ultra QQQ | leveraged/inverse | 0.9% | 20.5 | 21.4% | 21.4% | 11.0% | 44.0% | 83.1% | -72.9% | True |
| 12 | DBPG.XETRA | LU0411078552 | Xtrackers S&P 500 2x Leveraged Daily Swap UCITS ETF 1C EUR | leveraged/inverse | 0.6% | 16.7 | 20.2% | 20.7% | 8.2% | 31.7% | 59.6% | -39.8% | True |
| 13 | ROM.US | US74347R6936 | ProShares Ultra Technology | leveraged/inverse | 0.9% | 19.9 | 20.0% | 20.0% | 10.1% | 47.7% | 83.4% | -73.4% | True |
| 14 | QQU.TO | CA08662F1080 | BetaPro NASDAQ-100 2x Daily Bull ETF | leveraged/inverse | 1.3% | 18.5 | 19.9% | 17.9% | 6.9% | 49.0% | 83.2% | -64.3% | True |
| 15 | MIDU.US | US25459W7305 | Direxion Daily Mid Cap Bull 3X Shares | leveraged/inverse | 1.0% | 17.9 | 17.7% | 17.7% | 4.3% | 62.8% | 86.3% | -49.3% | True |
| 16 | BIB.US | US74347R2141 | ProShares Ultra Nasdaq Biotechnology | leveraged/inverse | 0.9% | 16.7 | 17.0% | 17.0% | 4.3% | 48.0% | 67.2% | -44.2% | True |
| 17 | UMDD.US | US74347X8157 | ProShares UltraPro MidCap400 | leveraged/inverse | 0.9% | 16.8 | 15.7% | 15.7% | 2.6% | 60.3% | 86.1% | -49.6% | True |
| 18 | RXL.US | US74347R7355 | ProShares Ultra Health Care | leveraged/inverse | 0.9% | 19.9 | 14.2% | 14.2% | 4.2% | 34.6% | 67.7% | -47.8% | True |
| 19 | SSO.US | US74347R1077 | ProShares Ultra S&P500 | leveraged/inverse | 0.9% | 20.5 | 13.8% | 13.8% | 3.4% | 37.4% | 84.7% | -67.9% | True |
| 20 | SNGA.LSE | JE00B24DKH53 | WisdomTree Natural Gas 1x Daily Short | leveraged/inverse | 1.0% | 18.8 | 13.8% | 13.8% | 3.0% | 44.8% | 88.7% | -56.7% | True |

### 杠杆/反向 ≥10 年

| rank | symbol | isin | name | type | expense_ratio | years | ann_log_local | ann_log_usd | excess_spy_usd | vol_usd | maxdd_usd | worst_year_usd | alive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | TECL.US | US25459W1027 | Direxion Daily Technology Bull 3X Shares | leveraged/inverse | 0.9% | 18.0 | 34.1% | 34.1% | 20.7% | 67.1% | 78.0% | -74.3% | True |
| 2 | TQQQ.US | US74347X8314 | ProShares UltraPro QQQ | leveraged/inverse | 0.9% | 16.8 | 33.1% | 33.1% | 20.0% | 61.7% | 81.7% | -79.1% | True |
| 3 | QQQ3.LSE | IE00BLRPRL42 | WisdomTree NASDAQ 100 3x Daily Leveraged | leveraged/inverse | 0.8% | 14.0 | 32.8% | 32.8% | 19.4% | 58.3% | 81.3% | -79.6% | True |
| 4 | UPRO.US | US74347X8645 | ProShares UltraPro S&P500 | leveraged/inverse | 0.9% | 17.5 | 26.8% | 26.8% | 13.2% | 51.9% | 76.8% | -56.8% | True |
| 5 | SOXL.US | US25459W4583 | Direxion Daily Semiconductor Bull 3X Shares | leveraged/inverse | 0.8% | 16.8 | 25.8% | 25.8% | 13.0% | 93.8% | 90.5% | -85.7% | True |
| 6 | CL2.PA | FR0010755611 | Amundi ETF Leveraged MSCI USA Daily UCITS ETF | leveraged/inverse | 0.5% | 17.4 | 25.2% | 25.6% | 11.9% | 31.3% | 59.9% | -37.0% | True |
| 7 | LQQ.PA | FR0010342592 | Amundi Nasdaq-100 Daily (2x) Leveraged UCITS ETF Acc | leveraged/inverse | 0.6% | 20.4 | 23.3% | 23.6% | 13.3% | 41.1% | 78.9% | -68.2% | True |
| 8 | SPXL.US | US25459W8626 | Direxion Daily S&P500® Bull 3X Shares | leveraged/inverse | 0.9% | 18.1 | 23.5% | 23.5% | 10.5% | 55.5% | 76.9% | -56.6% | True |
| 9 | CURE.US | US25459Y8764 | Direxion Daily Healthcare Bull 3X Shares | leveraged/inverse | 1.0% | 15.5 | 22.5% | 22.5% | 9.5% | 48.6% | 69.2% | -20.5% | True |
| 10 | 3USL.LSE | IE00B7Y34M31 | WisdomTree S&P 500 3x Daily Leveraged | leveraged/inverse | 0.8% | 13.6 | 22.0% | 22.0% | 9.3% | 47.1% | 76.7% | -57.3% | True |
| 11 | USD.US | US74347R6696 | ProShares Ultra Semiconductors | leveraged/inverse | 0.9% | 19.9 | 21.8% | 21.8% | 11.9% | 63.9% | 88.6% | -79.8% | True |
| 12 | UDOW.US | US74347X8231 | ProShares UltraPro Dow30 | leveraged/inverse | 0.9% | 16.8 | 21.6% | 21.6% | 8.5% | 49.3% | 80.3% | -32.4% | True |
| 13 | QLD.US | US74347R2067 | ProShares Ultra QQQ | leveraged/inverse | 0.9% | 20.5 | 21.4% | 21.4% | 11.0% | 44.0% | 83.1% | -72.9% | True |
| 14 | DBPG.XETRA | LU0411078552 | Xtrackers S&P 500 2x Leveraged Daily Swap UCITS ETF 1C EUR | leveraged/inverse | 0.6% | 16.7 | 20.2% | 20.7% | 8.2% | 31.7% | 59.6% | -39.8% | True |
| 15 | ROM.US | US74347R6936 | ProShares Ultra Technology | leveraged/inverse | 0.9% | 19.9 | 20.0% | 20.0% | 10.1% | 47.7% | 83.4% | -73.4% | True |
| 16 | SPUU.US | US25459Y1652 | Direxion Daily S&P 500® Bull 2X Shares | leveraged/inverse | 0.6% | 12.6 | 18.2% | 18.2% | 5.8% | 34.0% | 59.3% | -38.7% | True |
| 17 | QQU.TO | CA08662F1080 | BetaPro NASDAQ-100 2x Daily Bull ETF | leveraged/inverse | 1.3% | 18.5 | 19.9% | 17.9% | 6.9% | 49.0% | 83.2% | -64.3% | True |
| 18 | MIDU.US | US25459W7305 | Direxion Daily Mid Cap Bull 3X Shares | leveraged/inverse | 1.0% | 17.9 | 17.7% | 17.7% | 4.3% | 62.8% | 86.3% | -49.3% | True |
| 19 | BIB.US | US74347R2141 | ProShares Ultra Nasdaq Biotechnology | leveraged/inverse | 0.9% | 16.7 | 17.0% | 17.0% | 4.3% | 48.0% | 67.2% | -44.2% | True |
| 20 | BTPL.PA | FR0011023639 | Multi Units France - Lyxor BTP Daily (2x) Leveraged UCITS ET | leveraged/inverse | 0.4% | 10.1 | 13.8% | 15.8% | 2.7% | 22.1% | 35.9% | -7.3% | False |

### 固定窗口 2006-01-01 至今(仍在市,非杠杆)

| rank | symbol | name | type | expense_ratio | w2006_local | w2006_usd | w2006_excess_spy_usd | vol_usd | maxdd_usd |
|---|---|---|---|---|---|---|---|---|---|
| 1 | SOXX.US | iShares Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 15.6% | 15.6% | 5.4% | 34.2% | 70.2% |
| 2 | PSI.US | Invesco Dynamic Semiconductors ETF | tech/Nasdaq/innovation | 0.6% | 14.7% | 14.7% | 4.5% | 33.5% | 63.0% |
| 3 | VGT.US | Vanguard Information Technology Index Fund ETF Shares | tech/Nasdaq/innovation | 0.1% | 14.6% | 14.6% | 4.3% | 23.0% | 54.6% |
| 4 | IGM.US | iShares Expanded Tech Sector ETF | tech/Nasdaq/innovation | 0.4% | 14.4% | 14.4% | 4.2% | 25.2% | 65.6% |
| 5 | XLK.US | Technology Select Sector SPDR® Fund | tech/Nasdaq/innovation | 0.1% | 14.4% | 14.4% | 4.2% | 26.1% | 82.0% |
| 6 | IYW.US | iShares U.S. Technology ETF | tech/Nasdaq/innovation | 0.4% | 14.4% | 14.4% | 4.1% | 27.2% | 81.9% |
| 7 | QQQ.US | Invesco QQQ Trust | tech/Nasdaq/innovation | 0.2% | 14.1% | 14.1% | 3.9% | 27.0% | 83.0% |
| 8 | QQQ.MX | Invesco QQQ Trust Series 1 | tech/Nasdaq/innovation | 0.2% | 17.1% | 14.1% | 3.8% | 22.3% | 53.0% |
| 9 | XNTK.US | SPDR Morgan Stanley Technology | tech/Nasdaq/innovation | 0.4% | 13.8% | 13.8% | 3.6% | 27.9% | 76.3% |
| 10 | EQQQ.SW | Invesco EQQQ NASDAQ-100 UCITS ETF | tech/Nasdaq/innovation | 0.3% | 13.8% | 13.8% | 3.6% | 20.8% | 53.1% |
| 11 | IXN.US | iShares Global Tech ETF | tech/Nasdaq/innovation | 0.4% | 13.3% | 13.3% | 3.0% | 24.2% | 55.7% |
| 12 | IGPT.US | Invesco AI and Next Gen Software ETF | tech/Nasdaq/innovation | 0.6% | 12.8% | 12.8% | 2.5% | 25.2% | 50.1% |
| 13 | 0050.TW | Yuanta/P-shares Taiwan Top 50 | single country/EM | 0.3% | 12.7% | 12.7% | 2.4% | 22.6% | 57.1% |
| 14 | ONEQ.US | Fidelity® Nasdaq Composite Index® ETF | tech/Nasdaq/innovation | 0.2% | 12.4% | 12.4% | 2.1% | 21.0% | 55.1% |
| 15 | IGV.US | iShares Expanded Tech-Software Sector ETF | tech/Nasdaq/innovation | 0.4% | 12.3% | 12.3% | 2.1% | 26.6% | 62.2% |

### 固定窗口 2011-01-01 至今(仍在市,非杠杆)

| rank | symbol | name | type | expense_ratio | w2011_local | w2011_usd | w2011_excess_spy_usd | vol_usd | maxdd_usd |
|---|---|---|---|---|---|---|---|---|---|
| 1 | SOXX.US | iShares Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 20.9% | 20.9% | 8.2% | 34.2% | 70.2% |
| 2 | PSI.US | Invesco Dynamic Semiconductors ETF | tech/Nasdaq/innovation | 0.6% | 19.4% | 19.4% | 6.7% | 33.5% | 63.0% |
| 3 | XSD.US | SPDR® S&P Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 18.1% | 18.1% | 5.3% | 33.5% | 64.6% |
| 4 | XLKS.LSE | Invesco Technology S&P US Select Sector UCITS ETF | tech/Nasdaq/innovation | 0.1% | 17.7% | 17.7% | 5.0% | 20.6% | 34.3% |
| 5 | VGT.US | Vanguard Information Technology Index Fund ETF Shares | tech/Nasdaq/innovation | 0.1% | 17.5% | 17.5% | 4.8% | 23.0% | 54.6% |
| 6 | XLK.US | Technology Select Sector SPDR® Fund | tech/Nasdaq/innovation | 0.1% | 17.5% | 17.5% | 4.7% | 26.1% | 82.0% |
| 7 | IGM.US | iShares Expanded Tech Sector ETF | tech/Nasdaq/innovation | 0.4% | 17.4% | 17.4% | 4.6% | 25.2% | 65.6% |
| 8 | IYW.US | iShares U.S. Technology ETF | tech/Nasdaq/innovation | 0.4% | 17.2% | 17.2% | 4.4% | 27.2% | 81.9% |
| 9 | XNTK.US | SPDR Morgan Stanley Technology | tech/Nasdaq/innovation | 0.4% | 16.6% | 16.6% | 3.9% | 27.9% | 76.3% |
| 10 | QQQ.US | Invesco QQQ Trust | tech/Nasdaq/innovation | 0.2% | 16.6% | 16.6% | 3.8% | 27.0% | 83.0% |
| 11 | QQQ.MX | Invesco QQQ Trust Series 1 | tech/Nasdaq/innovation | 0.2% | 19.6% | 16.5% | 3.8% | 22.3% | 53.0% |
| 12 | IXN.US | iShares Global Tech ETF | tech/Nasdaq/innovation | 0.4% | 16.5% | 16.5% | 3.7% | 24.2% | 55.7% |
| 13 | CSNDX.SW | iShares NASDAQ 100 UCITS ETF USD (Acc) | tech/Nasdaq/innovation | 0.3% | 16.2% | 16.2% | 3.5% | 19.4% | 35.1% |
| 14 | EQQQ.SW | Invesco EQQQ NASDAQ-100 UCITS ETF | tech/Nasdaq/innovation | 0.3% | 16.2% | 16.2% | 3.4% | 20.8% | 53.1% |
| 15 | RSPT.US | Invesco S&P 500 Equal Weight Technology ETF | tech/Nasdaq/innovation | 0.4% | 16.1% | 16.1% | 3.3% | 23.7% | 58.9% |

### 固定窗口 2016-01-01 至今(仍在市,非杠杆)

| rank | symbol | name | type | expense_ratio | w2016_local | w2016_usd | w2016_excess_spy_usd | vol_usd | maxdd_usd |
|---|---|---|---|---|---|---|---|---|---|
| 1 | GBTC.US | Grayscale Bitcoin Trust (BTC) | crypto | 1.5% | 36.7% | 36.7% | 23.5% | 79.2% | 89.9% |
| 2 | SMH.US | VanEck Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 27.5% | 27.5% | 14.3% | 30.8% | 45.3% |
| 3 | SOXX.US | iShares Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 25.7% | 25.7% | 12.5% | 34.2% | 70.2% |
| 4 | PSI.US | Invesco Dynamic Semiconductors ETF | tech/Nasdaq/innovation | 0.6% | 24.3% | 24.3% | 11.0% | 33.5% | 63.0% |
| 5 | XSD.US | SPDR® S&P Semiconductor ETF | tech/Nasdaq/innovation | 0.4% | 22.0% | 22.0% | 8.8% | 33.5% | 64.6% |
| 6 | XLKS.LSE | Invesco Technology S&P US Select Sector UCITS ETF | tech/Nasdaq/innovation | 0.1% | 20.7% | 20.7% | 7.5% | 20.6% | 34.3% |
| 7 | IITU.LSE | iShares S&P 500 USD Information Technology Sector UCITS | tech/Nasdaq/innovation | 0.1% | 21.8% | 20.5% | 7.3% | 22.3% | 34.2% |
| 8 | IYW.US | iShares U.S. Technology ETF | tech/Nasdaq/innovation | 0.4% | 20.2% | 20.2% | 7.0% | 27.2% | 81.9% |
| 9 | VGT.US | Vanguard Information Technology Index Fund ETF Shares | tech/Nasdaq/innovation | 0.1% | 20.1% | 20.1% | 6.9% | 23.0% | 54.6% |
| 10 | XLK.US | Technology Select Sector SPDR® Fund | tech/Nasdaq/innovation | 0.1% | 20.0% | 20.0% | 6.8% | 26.1% | 82.0% |
| 11 | FTEC.US | Fidelity® MSCI Information Technology Index ETF | tech/Nasdaq/innovation | 0.1% | 19.9% | 19.9% | 6.7% | 23.8% | 35.0% |
| 12 | ZGD.TO | BMO Equal Weight Global Gold Index ETF | commodity/gold/miners |  | 20.1% | 19.8% | 6.6% | 41.8% | 71.4% |
| 13 | IGM.US | iShares Expanded Tech Sector ETF | tech/Nasdaq/innovation | 0.4% | 19.7% | 19.7% | 6.5% | 25.2% | 65.6% |
| 14 | XNTK.US | SPDR Morgan Stanley Technology | tech/Nasdaq/innovation | 0.4% | 19.6% | 19.6% | 6.4% | 27.9% | 76.3% |
| 15 | 006208.TW | Fubon FTSE TWSE Taiwan 50 | single country/EM | 0.3% | 19.6% | 19.6% | 6.4% | 20.4% | 43.5% |

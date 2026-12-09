# 选股逐年复盘:巴菲特式 alpha 失效了,还是我们做错了?

脚本 `scripts/picks_postmortem.py`(2026-12-09 运行;方法与口径见脚本 docstring)。数据:回测
`scripts/buffett_screen_backtest.py` 的逐年时点面板(每年 4 月 30 日,所有美国股票含退市),EODHD 价格与财报,
Shiller 标普500 盈利/市盈率,`data_issues.parquet`(清洗程序发现的供应商错误),伯克希尔 13F 首次建仓
(`data/buffett_pit/first_buys.csv`)。没有调用任何付费 API(EODHD 额度 0)。

**"我们的选股"** = 回测里的短名单规则(质量 ≥ 7、1 年波动 ≤ 40%、日成交额 $10 万-$1000 万、单一股类、非银行);
短名单不足 15 只的年份(2009 年 1 只、2020 年 11 只,都是崩盘后波动过滤把名单清空)改用质量 ≥ 7 中总分前 30。
2012-2021 年入场看 5 年结果;2022-2025 只有 1-4 年;2005-2011 有幸存者偏差(2009 年前退市的公司不在数据里),只作对照。

## 结论(先说答案)

**两者都有,但我们的大部分落后是自己设计出来的,不是"巴菲特失灵"。** 按证据从强到弱:

1. **落后 SPY 的幅度本身被回测口径放大了。** 回测报告的"短名单 5 年落后 SPY 约 4.5%/年"是各股年化超额的平均。
   个股年化收益的平均天然低于组合收益(波动拖累)。把每年的入选股当成等权买入持有组合来算,2012-2021
   年入场的 5 年年化超额只有 **-0.9%/年**(t -0.75,不显著;同口径各股平均是 -3.9%)。1 年再平衡口径
   2012-2025 为 -1.5%/年(回测的 -3.7% 里约 2 个百分点来自 2020 年那份只有 11 只、跌 26% 的名单)。
2. **归因(表7):差距主要来自"等权 + 小盘",不是选股。** 5 年买入持有,2012+:覆盖 +0.1%,等权 vs 市值加权
   -1.1%,规模倾斜 -0.4%,行业倾斜 +0.4%,价值风格 -0.5%,**选股 +0.6%**(噪声 ±1.6%,t 0.8)。1 年口径:
   等权 +1.1%,规模 -1.2%,行业 -0.7%,价值 -0.1%,选股 -0.7%(噪声 ±3.7%/年,t -0.3)。也就是说,
   和同规模、同行业、同便宜程度的股票比,我们选出来的股票不差;输给 SPY 是因为我们刻意只在小盘股里挑
   (中位市值约 $8 亿),而这 14 年是巨型股的时代。逐年表也显示:入选组合在 2012-2021 每一年都跑赢了
   同宇宙的等权平均(表2"宇宙等权超额"一列)。
3. **错过的大赢家主要是被"关注度过滤"(日成交额 ≤ $1000 万)挡掉的,而不是被估值公式挡掉。**
   2012-2021 每年市值 ≥ $50 亿涨幅前 30 的 300 只次里:47% 质量 ≥ 7,43% 价值分 ≥ 0.5;**37% 唯一被挡的
   原因就是成交额太大**;首道关卡是质量 < 7 的占 42%(多为周期股/亏损成长股:TSLA、AMD、MU 等,
   最常不及格的是股本增长、盈利稳定、低成本、现金转化率),历史不足 10 年 10%,波动 > 40% 8%。
   5% 增长上限只在 22% 的赢家上起作用。巨型复利股里,AAPL、MSFT、GOOGL、MA、V、UNH、HD、COST
   的中位质量分 7.7-9.0、中位价值分 0.54-0.84(LLY 例外,价值分 0),最常见的拦截原因都是成交额过大,
   14 年里一次也没入选。META 前 6 年历史不足,NVDA 被波动过滤挡住,AMZN/AVGO 质量分不到 7。
4. **估值公式并没有把标普的收益拒之门外(表4)。** 每年最大 500 家里,价值分 ≥ 0.5 的股票平均占 53% 权重,
   贡献了 58% 的指数收益(组内市值加权 16.3%/年,价值分 0 的只有 10.3%);价值分在 2012-2025 从未
   达到 0.5 的股票只贡献约 4.5%,不可评分(历史 < 10 年等)的约 3.8%。在大盘股里"便宜"这一条 2012 年后
   并没有失效。
5. **预先设定的三个估值变体都没有改进(表5)。** 同一池子(质量 ≥ 7、一般分支、不加关注度过滤)取前 50:
   原公式 V0、多给增长 V1(全额历史增长,上限 10%)、用最新一年自由现金流 V2,2012-2025 一年 EW 超额
   -4.0%/-4.4%/-4.0%,VW -1.2%/-0.9%/-1.5%;只看质量不看估值(Q)EW -2.6%、VW -1.8%。
   5 年口径下 V0 的 VW 是 +5.1%/年(t 3.9,但窗口重叠、由少数大股票驱动,V1 +4.3%、V2 +1.0% 也没有更好)。
   **所以"增长上限太紧"不是主要问题,放松它不会让结果变好。** 事后诊断(不是预设变体,有拟合风险):
   最大 500 家里质量 ≥ 7 且价值分 ≥ 0.5,市值加权 1 年超额 +1.3%/年(t 1.7),等权 -0.9%。
6. **亏损股是怎么亏的(表1,2012-2021 入场,428 只次亏损,占 53%)**:估值没跟上市场 33%(盈利在增长,
   但市场给巨型股的估值涨得更多)、价值陷阱 18%、长期衰退 13%、盈利增长慢于标普 13%、周期顶部 11%、
   小盘个股 5%、数据错误 3%、其他 4%。入选股中位每股盈利增速 4.6%/年,标普 8.4%/年;估值变化两者
   几乎一样(+2.7% vs +2.6%/年)。**我们的问题是选到的公司增长慢,而不是买贵了或被杀估值。**
   2022-2025 更明显:入选股中位每股盈利 -2.7%/年,标普每年 +6% 到 +14%(AI 相关巨型股盈利暴增)。
7. **数据错误不是主因。** 被标记的数据问题(供应商数值与 SEC 不符且朝美化评分的方向、封闭式基金被当成公司评分
   (LEO、ECF、NXDT)、价格序列断裂)每年 0-3 只,对选股项的拖累约 0.1-0.2%/年。Knoll(KNL,2018)
   显示 -61%/年,实际是 2021 年 7 月被 Herman Miller 以 $11 现金 + 0.32 股收购,之后 EODHD 的 KNL 价格属于
   别的证券(网上核实)。这种退市后代码重用会把收益算错,需要修。
8. **巴菲特自己 2011-2025 的新建仓也一样难(表6)。** 2011-2021 年的 75 笔美国新建仓,从季末起算的年化
   超额平均 -7.2%/年(按权重 -11.9%),只有 31% 跑赢 SPY:IBM(长期衰退)、航空股(周期顶部,2020 疫情)、
   卡夫亨氏(盈利下滑)、Teva、Liberty 系、石油公司。我们的打分当时给高分(质量 ≥ 7 且价值 ≥ 0.5)的
   20 笔平均 -2.9%/年,其余 55 笔 -8.7%/年;AAPL 2016(质量 7.9、价值 1.0,P/E 9.7)是最大的赢家,
   5 年超额 +20.7%/年,其中估值重估 +31.9%/年。这与长期数据一致:伯克希尔六因子 alpha 2012 年后约 -0.5%/年,
   "质量 + 便宜"2012-2026 是 1963 年以来最差的一段(data/long_history/summary.md)。

**回答用户的问题:** 巴菲特式的"好公司 + 合理价格"在 2012 年后确实处于逆风期——伯克希尔自己的新买入和学术上的
质量+价值组合都落后;但这个逆风只解释了我们落后的一小部分(价值风格项约 -0.1% 到 -0.5%/年)。
我们落后 SPY 的主要原因是**设计选择**:关注度过滤把我们锁在小盘股里、等权、波动过滤在崩盘后清空名单;
在同类股票里比,我们的选股是中性略正的。最有价值的大盘复利股(AAPL、MSFT、GOOGL、MA、V、UNH)
我们的打分其实是认可的,只是规则不让买。

## 改进建议(每条都是要检验的假设,不是拟合出来的结论)

- **H1 去掉成交额上限,把大盘股放回来。** 假设:质量 ≥ 7 且价值分 ≥ 0.5 的大盘股能跟上或小幅跑赢 SPY。检验:
  以 1999-2011 为样本外(注意幸存者偏差)、2012+ 为主样本,固定规则不再调参;看上面那个事后诊断能否在
  1999-2011 和逐年稳定性上站住(目前 1999-2011 VW +1.8%/年,t 0.7)。
- **H2 用买入持有/年度再平衡组合收益报告结果**,不再用各股年化收益平均(后者系统性放大落后幅度约 3 个百分点/年)。
- **H3 波动过滤改为排序或仓位上限,而不是硬门槛。** 假设:崩盘后(2009、2020)不清空名单能拿到反弹。
  只能检验 2 个事件,证据会很弱,先把它当风险控制问题而非 alpha 来源。
- **H4 价值陷阱/长期衰退的预警**:亏损股里 (a)+(c) 占 31-42%。假设:入场前 5 年每股收入下滑、或最新利润率
  显著高于 10 年均值(周期股)的公司应降权。检验时阈值事先写死(例如每股收入 5 年增速 < 0),
  在 1999-2011 和 2012+ 分别报告。
- **H5 数据卫生**:排除名称为基金的证券(封闭式基金被当公司评分),检测退市后代码重用的价格断裂,
  对 `data_quality_issues` 里朝美化方向的错误用 SEC 值替换。预期影响小(约 0.1-0.2%/年),但没有成本。
- **不建议**:放宽 5% 增长上限或改用最新一年现金流(V1、V2 都没有改进);单纯"只看质量"也没有改进。
  2012 年后的样本只有约 14 个独立年份、2-3 个独立的 5 年窗口,任何在这段时间里调出来的参数都要怀疑。

## 网上核实过的个案

- Knoll(KNL):2021-07-19 被 Herman Miller 以每股 $11 现金 + 0.32 股收购(SEC 8-K / Herman Miller 新闻稿)。
  我们的价格数据在收购后接上了别的证券,-61%/年是数据错误。
- Harte Hanks(HHS,2014/2015 入选):2015 年收入 $4.44 亿(2014 年 $4.99 亿),客户削减直邮量,
  2015 年商誉减值 $2.1 亿,2016 年收入再降 9%(10-K)。分类为 (a) 长期衰退 正确。
- Helen of Troy(HELE,2020 入选,-46%/年):2025 年关税冲击、多次下调指引、CEO 更换(新闻)。
  机械分类为 (c) 价值陷阱;更准确地说是"便宜的消费品公司盈利下滑",与分类一致。
- 其余名字的原因是按规则从数字判定的,没有逐一核实;规则是机械的,个别会分错(例如周期性和长期衰退的边界)。

## 表1 亏损股(年化超额 < -3%)按原因分类

| 时期 | 入选股次 | 亏损股次 | 亏损占比 | (a) 长期衰退/被颠覆 | (b) 周期顶部 | (c) 价值陷阱(便宜,之后盈利下滑) | (d) 盈利没问题,估值没跟上市场 | (e) 数据错误 | (f) 小盘/流动性差,个股因素 | (g1) 其他:盈利在增长,但慢于标普500 | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2005-2011(幸存者偏差) | 432 | 125 | 29% | 6% | 24% | 25% | 25% | 0% | 5% | 10% | 6% |
| 2012-2021(5年) | 809 | 428 | 53% | 13% | 11% | 18% | 33% | 3% | 5% | 13% | 4% |
| 2022-2025(1-4年) | 228 | 158 | 69% | 12% | 16% | 30% | 27% | 1% | 4% | 6% | 4% |


## 表2 逐年概况(入选组合 vs 标普500)

等权超额为各股年化超额的平均(与回测口径一致);EPS增速、估值变化为中位数;标普500数据来自 Shiller。

| 年份 | 持有年数 | 只数 | 规则 | 等权超额/年 | 中位超额 | 宇宙等权超额 | 亏损占比 | 中位市值$m | 入选P/E | 标普P/E | 入选EPS增速 | 标普EPS增速 | 入选P/E变化/年 | 标普P/E变化/年 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2005 | 5 | 75 | 短名单 | +3.4% | +3.7% | +1.1% | 25% | 482 | 19.8 | 19.0 | -4.8% | +0.6% | +1.1% | -0.0% |
| 2006 | 5 | 75 | 短名单 | +1.2% | +1.6% | -1.5% | 29% | 575 | 19.7 | 17.8 | +0.7% | +2.3% | -0.3% | -1.8% |
| 2007 | 5 | 59 | 短名单 | +3.4% | +3.3% | -1.9% | 22% | 608 | 20.4 | 17.5 | +6.7% | +1.1% | -3.7% | -2.1% |
| 2008 | 5 | 25 | 短名单 | +6.7% | +5.6% | +0.2% | 16% | 533 | 16.8 | 23.9 | +6.3% | +9.1% | +3.7% | -5.8% |
| 2009 | 5 | 30 | 质量≥7前30 | +1.3% | +0.9% | +0.2% | 27% | 4281 | 12.0 | 119.9 | +9.0% | +70.4% | +9.1% | -31.3% |
| 2010 | 5 | 76 | 短名单 | +1.5% | +1.9% | -2.6% | 39% | 822 | 21.8 | 19.0 | +10.2% | +9.2% | +4.1% | +2.4% |
| 2011 | 5 | 92 | 短名单 | +1.6% | +0.4% | -3.7% | 32% | 926 | 20.1 | 16.2 | +7.0% | +1.1% | +4.2% | +8.1% |
| 2012 | 5 | 62 | 短名单 | +2.0% | +3.0% | -1.8% | 32% | 813 | 16.9 | 15.7 | +3.2% | +2.8% | +9.5% | +8.2% |
| 2013 | 5 | 124 | 短名单 | +1.0% | +0.9% | -2.6% | 35% | 753 | 18.8 | 17.7 | +4.0% | +5.8% | +9.0% | +5.0% |
| 2014 | 5 | 113 | 短名单 | -0.3% | -0.4% | -5.2% | 38% | 721 | 22.0 | 18.3 | +5.9% | +5.8% | +3.6% | +3.3% |
| 2015 | 5 | 88 | 短名单 | -4.2% | -3.4% | -8.7% | 53% | 648 | 22.6 | 21.4 | +6.0% | +2.5% | -1.8% | +3.1% |
| 2016 | 5 | 83 | 短名单 | -2.3% | -3.5% | -5.6% | 51% | 843 | 20.9 | 24.0 | +6.2% | +9.8% | +7.3% | +4.5% |
| 2017 | 5 | 93 | 短名单 | -6.9% | -7.4% | -8.3% | 68% | 821 | 25.4 | 23.2 | +4.7% | +14.1% | -0.5% | -0.7% |
| 2018 | 5 | 83 | 短名单 | -6.8% | -7.0% | -9.2% | 67% | 936 | 26.8 | 22.5 | +4.6% | +8.5% | -2.2% | +0.6% |
| 2019 | 5 | 92 | 短名单 | -7.2% | -8.6% | -9.5% | 72% | 886 | 19.7 | 21.6 | +1.5% | +7.5% | -1.2% | +4.2% |
| 2020 | 5 | 30 | 质量≥7前30 | -6.0% | -5.7% | -6.6% | 60% | 8791 | 17.1 | 25.0 | +6.3% | +14.6% | +3.2% | -0.3% |
| 2021 | 5 | 41 | 短名单 | -8.0% | -9.3% | -11.3% | 73% | 1173 | 25.9 | 29.9 | +3.1% | +12.4% | +0.4% | -1.3% |
| 2022 | 4 | 72 | 短名单 | -6.9% | -11.1% | -11.0% | 65% | 951 | 18.7 | 22.4 | -3.1% | +6.1% | +5.8% | +5.7% |
| 2023 | 3 | 57 | 短名单 | -13.4% | -13.4% | -11.1% | 75% | 950 | 17.6 | 23.3 | +0.5% | +12.0% | +4.6% | +6.3% |
| 2024 | 2 | 58 | 短名单 | -15.8% | -19.4% | -9.4% | 74% | 829 | 17.5 | 26.5 | -2.7% | +13.5% | +3.8% | +2.8% |
| 2025 | 1 | 41 | 短名单 | -6.1% | -12.3% | -1.0% | 61% | 729 | 17.7 | 24.6 | -4.8% | +13.8% | +26.6% | +13.9% |


行业偏离(入选等权 vs 最大500家市值加权;行业为 EODHD 当前分类):

- 2005: 超配 Industrials +23%, Consumer Cyclical +8%, Basic Materials +4%;低配 Financial Services -16%, Energy -7%, Healthcare -4%
- 2006: 超配 Industrials +25%, Consumer Cyclical +15%, Basic Materials +1%;低配 Financial Services -12%, Energy -8%, Technology -7%
- 2007: 超配 Industrials +22%, Consumer Cyclical +6%, Basic Materials +2%;低配 Financial Services -10%, Energy -8%, Utilities -3%
- 2008: 超配 Consumer Cyclical +10%, Healthcare +6%, Consumer Defensive +6%;低配 Energy -13%, Other -6%, Financial Services -5%
- 2009: 超配 Consumer Cyclical +9%, Financial Services +9%, Healthcare +8%;低配 Consumer Defensive -9%, Energy -9%, Communication Services -7%
- 2010: 超配 Industrials +22%, Basic Materials +4%, Consumer Cyclical +1%;低配 Energy -9%, Financial Services -7%, Other -4%
- 2011: 超配 Industrials +22%, Basic Materials +4%, Healthcare +1%;低配 Energy -11%, Financial Services -8%, Utilities -3%
- 2012: 超配 Industrials +10%, Consumer Cyclical +7%, Other +3%;低配 Energy -10%, Communication Services -5%, Utilities -3%
- 2013: 超配 Industrials +18%, Technology +6%, Basic Materials +4%;低配 Energy -9%, Communication Services -6%, Healthcare -4%
- 2014: 超配 Industrials +19%, Technology +5%, Consumer Cyclical +4%;低配 Energy -9%, Financial Services -6%, Communication Services -6%
- 2015: 超配 Industrials +16%, Basic Materials +5%, Technology +4%;低配 Energy -8%, Communication Services -8%, Financial Services -6%
- 2016: 超配 Industrials +25%, Technology +6%, Basic Materials +6%;低配 Consumer Defensive -7%, Communication Services -7%, Energy -7%
- 2017: 超配 Industrials +23%, Basic Materials +6%, Other +2%;低配 Communication Services -10%, Energy -6%, Technology -4%
- 2018: 超配 Industrials +20%, Basic Materials +8%;低配 Communication Services -9%, Energy -6%, Consumer Defensive -4%
- 2019: 超配 Industrials +19%, Basic Materials +7%, Financial Services +2%;低配 Communication Services -9%, Technology -5%, Healthcare -4%
- 2020: 超配 Financial Services +16%, Industrials +7%, Consumer Cyclical +2%;低配 Communication Services -12%, Healthcare -5%, Energy -3%
- 2021: 超配 Industrials +24%, Basic Materials +11%, Real Estate +0%;低配 Communication Services -12%, Technology -10%, Consumer Defensive -4%
- 2022: 超配 Industrials +22%, Basic Materials +6%, Consumer Cyclical +2%;低配 Technology -13%, Communication Services -8%, Energy -4%
- 2023: 超配 Industrials +14%, Consumer Cyclical +7%, Consumer Defensive +3%;低配 Communication Services -9%, Technology -7%, Energy -5%
- 2024: 超配 Industrials +17%, Consumer Defensive +6%, Healthcare +4%;低配 Technology -23%, Communication Services -8%, Energy -3%
- 2025: 超配 Industrials +17%, Consumer Cyclical +11%, Real Estate +5%;低配 Technology -21%, Communication Services -8%, Energy -4%


## 逐年复盘

### 2005 (幸存者偏差,仅作对照)

75 只(短名单),等权年化超额 +3.4%,亏损 19 只((a)2, (b)6, (c)8, (d)1, (f)1, (g2)1);入选中位EPS增速 -4.8% vs 标普 +0.6%。

主要亏损股:

- LEE Lee Enterprises Incorporated(Publishing,市值 $1,869m,P/E 22,价值分 1.00):年化超额 -38.4%;每股盈利 -100.0%/年,收入 +4.3%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- BSET Bassett Furniture Industries(Furnishings, Fixtures & Appliances,市值 $232m,P/E 28,价值分 0.30):年化超额 -18.7%;每股盈利 -100.0%/年,收入 -5.9%/年,估值 -/年 → (a) 长期衰退/被颠覆
- DSGR Distribution Solutions Group Inc(Industrial Distribution,市值 $1,423m,P/E 66,价值分 0.35):年化超额 -18.4%;每股盈利 -100.0%/年,收入 -2.0%/年,估值 -/年 → (g2) 其他:盈利下滑(不便宜、非周期、非小盘)
- IHC Independence Holding Company( Insurance - Life,市值 $254m,P/E 11,价值分 0.79):年化超额 -17.1%;每股盈利 -100.0%/年,收入 +9.6%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- STRT Strattec Security Corporation(Auto Parts,市值 $197m,P/E 11,价值分 0.90):年化超额 -13.9%;每股盈利 -100.0%/年,收入 -8.4%/年,估值 -/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- AAPL Apple Inc.:年化 +48.3%;质量 4.1,价值 0.33;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 7 share count 0.00; 9 pricing / turnover 0.09
- SCCO Southern Copper Corporation:年化 +38.3%;未评分;卡在:历史<10年
- ESRX Express Scripts Holding Co:年化 +34.8%;质量 5.0,价值 0.93;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:2 op margin 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.19; 1 stable profits 0.32; 8 acquisitions 0.44; 9 pricing / turnover 0.50; 7 share count 0.53
- AMZN Amazon.com Inc:年化 +32.9%;未评分;卡在:历史<10年
- MOS The Mosaic Company:年化 +32.8%;质量 6.3,价值 0.30;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C4 survive trough 0.00; C5 capital discipline 0.50

### 2006 (幸存者偏差,仅作对照)

75 只(短名单),等权年化超额 +1.2%,亏损 22 只((a)2, (b)8, (c)5, (d)3, (g2)4);入选中位EPS增速 +0.7% vs 标普 +2.3%。

主要亏损股:

- KFS Kingsway Financial Services Inc(Asset Management,市值 $1,232m,P/E 9,价值分 1.00):年化超额 -47.3%;每股盈利 -100.0%/年,收入 -33.6%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- CNTY Century Casinos Inc(Resorts & Casinos,市值 $144m,P/E 32,价值分 0.30):年化超额 -24.7%;每股盈利 -32.9%/年,收入 +10.1%/年,估值 +16.7%/年 → (b) 周期顶部
- DSPG DSP Group Inc(Semiconductors,市值 $802m,P/E 27,价值分 0.00):年化超额 -24.0%;每股盈利 -100.0%/年,收入 +3.8%/年,估值 -/年 → (g2) 其他:盈利下滑(不便宜、非周期、非小盘)
- FSS Federal Signal Corporation(Farm & Heavy Construction Machinery,市值 $905m,P/E -,价值分 0.43):年化超额 -19.1%;每股盈利 -31.3%/年,收入 -8.9%/年,估值 +19.0%/年 → (b) 周期顶部
- PAMT PAMT CORP(Trucking,市值 $287m,P/E 22,价值分 0.30):年化超额 -18.7%;每股盈利 -100.0%/年,收入 -1.7%/年,估值 -/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- AMZN Amazon.com Inc:年化 +41.5%;质量 3.5,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 7 share count 0.00; 9 pricing / turnover 0.45
- MOS The Mosaic Company:年化 +39.3%;质量 5.5,价值 0.30;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C4 survive trough 0.00; C5 capital discipline 0.50; C2 cycle ROIC 0.56
- AAPL Apple Inc.:年化 +38.2%;质量 5.1,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 7 share count 0.00; 9 pricing / turnover 0.09
- CMI Cummins Inc:年化 +36.7%;质量 5.5,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C4 survive trough 0.49; C1 cycle profitability 0.50; C5 capital discipline 0.50; C2 cycle ROIC 0.73
- SCCO Southern Copper Corporation:年化 +25.1%;质量 8.0,价值 0.00;卡在:关注度过滤(日成交>$1000万)

### 2007 (幸存者偏差,仅作对照)

59 只(短名单),等权年化超额 +3.4%,亏损 13 只((a)1, (b)2, (c)3, (d)4, (f)3);入选中位EPS增速 +6.7% vs 标普 +1.1%。

主要亏损股:

- KFS Kingsway Financial Services Inc(Asset Management,市值 $1,161m,P/E 9,价值分 0.39):年化超额 -49.2%;每股盈利 -100.0%/年,收入 -34.6%/年,估值 -/年 → (f) 小盘/流动性差,个股因素
- SKY Champion Homes, Inc.(Residential Construction,市值 $1,378m,P/E 96,价值分 0.24):年化超额 -29.0%;每股盈利 -100.0%/年,收入 -20.4%/年,估值 -/年 → (b) 周期顶部
- DSPG DSP Group Inc(Semiconductors,市值 $504m,P/E 23,价值分 0.29):年化超额 -19.5%;每股盈利 -100.0%/年,收入 -2.2%/年,估值 -/年 → (f) 小盘/流动性差,个股因素
- CRAI CRA International Inc(Consulting Services,市值 $633m,P/E 23,价值分 0.78):年化超额 -17.6%;每股盈利 -6.4%/年,收入 -2.7%/年,估值 -11.1%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- VALU Value Line Inc(Financial Data & Stock Exchanges,市值 $471m,P/E 20,价值分 0.71):年化超额 -17.4%;每股盈利 +11.1%/年,收入 -10.6%/年,估值 -30.8%/年 → (a) 长期衰退/被颠覆

错过的大赢家(入场市值≥$50亿中涨幅前5):

- AAPL Apple Inc.:年化 +42.5%;质量 4.0,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C5 capital discipline 0.00; C1 cycle profitability 0.25
- MA Mastercard Inc:年化 +31.9%;未评分;卡在:历史<10年
- CRM Salesforce Inc:年化 +30.5%;未评分;卡在:历史<10年
- AMZN Amazon.com Inc:年化 +30.2%;质量 3.5,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 7 share count 0.00; 9 pricing / turnover 0.47
- TJX The TJX Companies Inc:年化 +26.0%;质量 8.2,价值 0.85;卡在:关注度过滤(日成交>$1000万)

### 2008 (幸存者偏差,仅作对照)

25 只(短名单),等权年化超额 +6.7%,亏损 4 只((d)1, (g1)3);入选中位EPS增速 +6.3% vs 标普 +9.1%。

主要亏损股:

- PAMT PAMT CORP(Trucking,市值 $143m,P/E 54,价值分 0.30):年化超额 -7.7%;每股盈利 -1.5%/年,收入 -1.4%/年,估值 -5.0%/年 → (g1) 其他:盈利在增长,但慢于标普500
- TECH Bio-Techne Corp(Biotechnology,市值 $2,864m,P/E 34,价值分 0.58):年化超额 -6.0%;每股盈利 +6.9%/年,收入 +7.1%/年,估值 -8.9%/年 → (d) 盈利没问题,估值没跟上市场
- NHC National HealthCare Corporation(Medical Care Facilities,市值 $640m,P/E 14,价值分 0.02):年化超额 -3.8%;每股盈利 +2.9%/年,收入 +4.9%/年,估值 -4.8%/年 → (g1) 其他:盈利在增长,但慢于标普500
- STRT Strattec Security Corporation(Auto Parts,市值 $130m,P/E 16,价值分 1.00):年化超额 -3.3%;每股盈利 +2.2%/年,收入 +10.7%/年,估值 -2.6%/年 → (g1) 其他:盈利在增长,但慢于标普500

错过的大赢家(入场市值≥$50亿中涨幅前5):

- BKNG Booking Holdings Inc:年化 +40.3%;质量 3.9,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 7 share count 0.00; 9 pricing / turnover 0.24; 8 acquisitions 0.67
- BBWI Bath & Body Works Inc.:年化 +32.8%;质量 8.2,价值 0.31;卡在:波动>40% | 关注度过滤(日成交>$1000万) | 多类股
- SBUX Starbucks Corporation:年化 +30.8%;质量 6.9,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:4 cash conversion (FCF-SBC / EBIT) 0.06; 9 pricing / turnover 0.24; 1 stable profits 0.64
- SHW Sherwin-Williams Co:年化 +28.7%;质量 8.9,价值 1.00;卡在:关注度过滤(日成交>$1000万)
- BIIB Biogen Inc:年化 +28.6%;质量 6.9,价值 0.37;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 8 acquisitions 0.38; 9 pricing / turnover 0.50

### 2009 (幸存者偏差,仅作对照)

30 只(短名单不足15只,改用质量≥7中总分前30),等权年化超额 +1.3%,亏损 8 只((b)1, (c)3, (g1)4);入选中位EPS增速 +9.0% vs 标普 +70.4%。

主要亏损股:

- TRMK Trustmark Corporation(Banks - Regional,市值 $1,247m,P/E 13,价值分 0.88):年化超额 -13.4%;每股盈利 +1.9%/年,收入 -4.3%/年,估值 -0.6%/年 → (g1) 其他:盈利在增长,但慢于标普500
- HFWA Heritage Financial Corporation(Banks - Regional,市值 $75m,P/E 12,价值分 1.00):年化超额 -8.0%;每股盈利 -7.8%/年,收入 +4.2%/年,估值 +17.3%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- SMTC Semtech Corporation(Semiconductors,市值 $874m,P/E 23,价值分 1.00):年化超额 -7.8%;每股盈利 -100.0%/年,收入 +15.1%/年,估值 +8.1%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- XOM ExxonMobil Holdings Corporation(Oil & Gas Integrated,市值 $330,617m,P/E 7,价值分 1.00):年化超额 -7.6%;每股盈利 -4.3%/年,收入 -2.0%/年,估值 +13.5%/年 → (b) 周期顶部
- MPX Marine Products Corporation(Recreational Vehicles,市值 $164m,P/E 22,价值分 1.00):年化超额 -5.8%;每股盈利 +0.5%/年,收入 -0.9%/年,估值 +9.5%/年 → (g1) 其他:盈利在增长,但慢于标普500

错过的大赢家(入场市值≥$50亿中涨幅前5):

- ASRT Assertio Therapeutics Inc:年化 +47.6%;质量 2.5,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 6 per-share growth 0.00; 7 share count 0.00; 9 pricing / turnover 0.50
- BIIB Biogen Inc:年化 +44.1%;质量 7.5,价值 0.94;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- LCI Lannett Company Inc:年化 +43.4%;质量 4.5,价值 0.00;卡在:质量<7 | 波动>40%;弱项:1 stable profits 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 5 leverage 0.00; 7 share count 0.00; 9 pricing / turnover 0.50
- DAL Delta Air Lines Inc:年化 +42.1%;质量 0.3,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.00; C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.19
- SBUX Starbucks Corporation:年化 +40.3%;质量 7.2,价值 0.67;卡在:波动>40% | 关注度过滤(日成交>$1000万)

### 2010 (幸存者偏差,仅作对照)

76 只(短名单),等权年化超额 +1.5%,亏损 30 只((a)1, (b)6, (c)5, (d)10, (f)1, (g1)6, (g2)1);入选中位EPS增速 +10.2% vs 标普 +9.2%。

主要亏损股:

- UTI Universal Technical Institute Inc(Education & Training Services,市值 $579m,P/E 49,价值分 0.00):年化超额 -30.5%;每股盈利 -30.5%/年,收入 +0.6%/年,估值 +16.0%/年 → (f) 小盘/流动性差,个股因素
- AEGN Aegion Corporation(Engineering & Construction,市值 $936m,P/E 36,价值分 0.19):年化超额 -19.2%;每股盈利 -100.0%/年,收入 +12.9%/年,估值 -0.8%/年 → (b) 周期顶部
- NPK National Presto Industries Inc(Aerospace & Defense,市值 $767m,P/E 12,价值分 0.00):年化超额 -19.0%;每股盈利 -16.4%/年,收入 -2.9%/年,估值 +6.0%/年 → (b) 周期顶部
- BRC Brady Corporation(Security & Protection Services,市值 $1,824m,P/E 26,价值分 1.00):年化超额 -16.6%;每股盈利 -100.0%/年,收入 +0.3%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- AVX_old AVX Corporation(Electronic Components,市值 $2,626m,P/E 32,价值分 0.97):年化超额 -14.0%;每股盈利 +9.6%/年,收入 +0.8%/年,估值 -11.0%/年 → (d) 盈利没问题,估值没跟上市场

错过的大赢家(入场市值≥$50亿中涨幅前5):

- BIIB Biogen Inc:年化 +47.6%;质量 7.5,价值 0.99;卡在:关注度过滤(日成交>$1000万)
- AVGO Broadcom Inc:年化 +43.0%;未评分;卡在:历史<10年
- NFLX Netflix Inc:年化 +40.5%;质量 3.8,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C5 capital discipline 0.00; C1 cycle profitability 0.25
- GILD Gilead Sciences Inc:年化 +38.4%;质量 7.9,价值 0.10;卡在:关注度过滤(日成交>$1000万)
- ET Energy Transfer LP:年化 +37.3%;未评分;卡在:excluded (excluded_trust_mlp)

### 2011 (幸存者偏差,仅作对照)

92 只(短名单),等权年化超额 +1.6%,亏损 29 只((a)1, (b)7, (c)7, (d)12, (f)1, (g2)1);入选中位EPS增速 +7.0% vs 标普 +1.1%。

主要亏损股:

- JCS Communications Systems Inc(Communication Equipment,市值 $532m,P/E 55,价值分 0.00):年化超额 -27.1%;每股盈利 -100.0%/年,收入 -2.2%/年,估值 -/年 → (a) 长期衰退/被颠覆
- FSTR LB Foster Company(Railroads,市值 $445m,P/E 22,价值分 0.00):年化超额 -23.4%;每股盈利 -100.0%/年,收入 +5.6%/年,估值 -12.8%/年 → (b) 周期顶部
- TPC Tutor Perini Corporation(Engineering & Construction,市值 $1,276m,P/E 12,价值分 0.13):年化超额 -20.6%;每股盈利 -15.6%/年,收入 +9.0%/年,估值 +7.0%/年 → (b) 周期顶部
- PLPC Preformed Line Products Company(Electrical Equipment & Parts,市值 $379m,P/E 16,价值分 0.00):年化超额 -19.3%;每股盈利 -21.6%/年,收入 +0.9%/年,估值 +15.2%/年 → (f) 小盘/流动性差,个股因素
- FRD Friedman Industries Inc. Common Stock(Steel,市值 $72m,P/E 111,价值分 1.00):年化超额 -18.2%;每股盈利 -10.5%/年,收入 +10.7%/年,估值 -0.1%/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- AVGO Broadcom Inc:年化 +36.7%;未评分;卡在:历史<10年
- MNST Monster Beverage Corp:年化 +34.7%;质量 7.7,价值 0.62;卡在:关注度过滤(日成交>$1000万)
- ORLY O’Reilly Automotive Inc:年化 +34.6%;质量 7.4,价值 0.19;卡在:关注度过滤(日成交>$1000万)
- GILD Gilead Sciences Inc:年化 +34.6%;质量 8.0,价值 0.36;卡在:关注度过滤(日成交>$1000万)
- DAL Delta Air Lines Inc:年化 +32.6%;质量 0.3,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.00; C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.19

### 2012 

62 只(短名单),等权年化超额 +2.0%,亏损 20 只((a)2, (b)2, (c)4, (d)6, (e)1, (f)1, (g1)3, (g2)1);入选中位EPS增速 +3.2% vs 标普 +2.8%。

主要亏损股:

- UTI Universal Technical Institute Inc(Education & Training Services,市值 $298m,P/E 11,价值分 0.38):年化超额 -32.6%;每股盈利 -100.0%/年,收入 -5.1%/年,估值 -/年 → (f) 小盘/流动性差,个股因素
- RELL Richardson Electronics Ltd(Electronic Components,市值 $215m,P/E 2,价值分 0.30):年化超额 -24.6%;每股盈利 -100.0%/年,收入 -2.2%/年,估值 -/年 → (a) 长期衰退/被颠覆
- CMTL Comtech Telecommunications Corp(Communication Equipment,市值 $806m,P/E 12,价值分 1.00):年化超额 -24.0%;每股盈利 -100.0%/年,收入 -7.7%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- ASEI American Science & Engineering Inc(Other,市值 $582m,P/E 14,价值分 0.60):年化超额 -18.8%;每股盈利 -100.0%/年,收入 -18.0%/年,估值 -/年 → (b) 周期顶部
- MTSC MTS Systems Corporation(Scientific & Technical Instruments,市值 $759m,P/E 15,价值分 0.00):年化超额 -11.8%;每股盈利 -14.7%/年,收入 +6.8%/年,估值 +16.7%/年 → (g2) 其他:盈利下滑(不便宜、非周期、非小盘)

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +53.4%;质量 6.8,价值 0.70;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.41; C5 capital discipline 0.50
- LUV Southwest Airlines Company:年化 +47.8%;质量 7.8,价值 0.30;卡在:关注度过滤(日成交>$1000万)
- AVGO Broadcom Inc:年化 +47.5%;未评分;卡在:历史<10年
- EA Electronic Arts Inc:年化 +43.6%;质量 5.5,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 6 per-share growth 0.00; 7 share count 0.49
- CHTR Charter Communications Inc:年化 +41.5%;质量 2.7,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C1 cycle profitability 0.50

### 2013 

124 只(短名单),等权年化超额 +1.0%,亏损 43 只((a)7, (b)4, (c)8, (d)13, (e)1, (f)4, (g1)5, (g2)1);入选中位EPS增速 +4.0% vs 标普 +5.8%。

主要亏损股:

- ESND Essendant Inc(Other,市值 $1,331m,P/E 12,价值分 0.96):年化超额 -36.2%;每股盈利 -100.0%/年,收入 -0.2%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- JCS Communications Systems Inc(Communication Equipment,市值 $333m,P/E 149,价值分 0.04):年化超额 -30.8%;每股盈利 -100.0%/年,收入 -4.6%/年,估值 -/年 → (a) 长期衰退/被颠覆
- CTG Computer Task Group Incorporated(Information Technology Services,市值 $350m,P/E 22,价值分 0.08):年化超额 -29.1%;每股盈利 -43.4%/年,收入 -6.6%/年,估值 +45.4%/年 → (f) 小盘/流动性差,个股因素
- LWAY Lifeway Foods Inc(Packaged Foods,市值 $207m,P/E 37,价值分 0.02):年化超额 -28.4%;每股盈利 -100.0%/年,收入 +7.9%/年,估值 -/年 → (f) 小盘/流动性差,个股因素
- CSS CSS Industries Inc(Other,市值 $287m,P/E 18,价值分 1.00):年化超额 -20.0%;每股盈利 +15.7%/年,收入 -3.5%/年,估值 -21.7%/年 → (a) 长期衰退/被颠覆

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +77.4%;质量 6.9,价值 0.70;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.41; C5 capital discipline 0.50
- NFLX Netflix Inc:年化 +59.4%;质量 8.4,价值 0.30;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- AVGO Broadcom Inc:年化 +51.5%;未评分;卡在:历史<10年
- EA Electronic Arts Inc:年化 +46.8%;质量 2.4,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 6 per-share growth 0.00; 8 acquisitions 0.00; 7 share count 0.40
- AMZN Amazon.com Inc:年化 +44.6%;质量 6.7,价值 0.55;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:2 op margin 0.00; 7 share count 0.32; 9 pricing / turnover 0.52

### 2014 

113 只(短名单),等权年化超额 -0.3%,亏损 43 只((a)10, (b)8, (c)3, (d)16, (e)1, (f)3, (g1)1, (g2)1);入选中位EPS增速 +5.9% vs 标普 +5.8%。

主要亏损股:

- HHS Harte Hanks Inc(Conglomerates,市值 $505m,P/E 38,价值分 1.00):年化超额 -57.0%;每股盈利 +5.7%/年,收入 -12.6%/年,估值 -49.8%/年 → (a) 长期衰退/被颠覆
- AP Ampco-Pittsburgh Corporation(Metal Fabrication,市值 $208m,P/E 17,价值分 0.81):年化超额 -40.7%;每股盈利 -100.0%/年,收入 +8.3%/年,估值 -/年 → (b) 周期顶部
- BBQ BBQ Holdings Inc(nan,市值 $220m,P/E 46,价值分 0.05):年化超额 -39.4%;每股盈利 -0.4%/年,收入 -18.8%/年,估值 -27.7%/年 → (a) 长期衰退/被颠覆
- JCS Communications Systems Inc(Communication Equipment,市值 $413m,P/E -,价值分 0.00):年化超额 -36.4%;每股盈利 -100.0%/年,收入 -12.9%/年,估值 -/年 → (a) 长期衰退/被颠覆
- MIND Mind Technology Inc(Scientific & Technical Instruments,市值 $727m,P/E 152,价值分 0.30):年化超额 -33.8%;每股盈利 -100.0%/年,收入 -14.2%/年,估值 -/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +59.2%;质量 7.0,价值 0.88;卡在:关注度过滤(日成交>$1000万)
- NFLX Netflix Inc:年化 +50.5%;质量 8.5,价值 0.30;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- BLUE Bluebird bio Inc:年化 +48.1%;未评分;卡在:历史<10年
- AMZN Amazon.com Inc:年化 +44.3%;质量 6.7,价值 0.15;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:2 op margin 0.00; 7 share count 0.24; 9 pricing / turnover 0.50
- AVGO Broadcom Inc:年化 +40.8%;未评分;卡在:历史<10年

### 2015 

88 只(短名单),等权年化超额 -4.2%,亏损 47 只((a)7, (b)3, (c)6, (d)24, (f)3, (g1)3, (g2)1);入选中位EPS增速 +6.0% vs 标普 +2.5%。

主要亏损股:

- HHS Harte Hanks Inc(Conglomerates,市值 $422m,P/E 18,价值分 1.00):年化超额 -57.7%;每股盈利 -100.0%/年,收入 -17.0%/年,估值 -/年 → (a) 长期衰退/被颠覆
- GPX GP Strategies Corporation(Education & Training Services,市值 $565m,P/E 21,价值分 0.52):年化超额 -33.4%;每股盈利 -10.5%/年,收入 +3.1%/年,估值 -15.8%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- AP Ampco-Pittsburgh Corporation(Metal Fabrication,市值 $166m,P/E -,价值分 1.00):年化超额 -32.8%;每股盈利 -100.0%/年,收入 +7.8%/年,估值 -/年 → (b) 周期顶部
- NGS Natural Gas Services Group Inc(Oil & Gas Equipment & Services,市值 $317m,P/E 22,价值分 0.30):年化超额 -32.6%;每股盈利 -100.0%/年,收入 -4.2%/年,估值 -/年 → (b) 周期顶部
- HWCC Houston Wire & Cable Company(Industrial Distribution,市值 $163m,P/E 11,价值分 0.63):年化超额 -32.4%;每股盈利 -29.0%/年,收入 -2.8%/年,估值 +6.2%/年 → (c) 价值陷阱(便宜,之后盈利下滑)

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +67.8%;质量 7.7,价值 0.72;卡在:关注度过滤(日成交>$1000万)
- AMZN Amazon.com Inc:年化 +42.4%;质量 7.1,价值 0.30;卡在:关注度过滤(日成交>$1000万)
- MSCI MSCI Inc:年化 +41.0%;质量 7.7,价值 0.75;卡在:关注度过滤(日成交>$1000万)
- NFLX Netflix Inc:年化 +39.5%;质量 8.5,价值 0.30;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- DXCM DexCom Inc:年化 +37.9%;质量 1.4,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 6 per-share growth 0.00; 7 share count 0.00; 8 acquisitions 0.00; 9 pricing / turnover 0.43

### 2016 

83 只(短名单),等权年化超额 -2.3%,亏损 42 只((a)9, (b)2, (c)7, (d)10, (e)1, (f)4, (g1)7, (g2)2);入选中位EPS增速 +6.2% vs 标普 +9.8%。

主要亏损股:

- AP Ampco-Pittsburgh Corporation(Metal Fabrication,市值 $199m,P/E 145,价值分 1.00):年化超额 -33.5%;每股盈利 +33.2%/年,收入 +6.6%/年,估值 -37.5%/年 → (d) 盈利没问题,估值没跟上市场
- CATO Cato Corporation(Apparel Retail,市值 $1,023m,P/E 16,价值分 1.00):年化超额 -30.6%;每股盈利 -100.0%/年,收入 -10.7%/年,估值 -/年 → (a) 长期衰退/被颠覆
- CSS CSS Industries Inc(Other,市值 $252m,P/E 15,价值分 1.00):年化超额 -28.8%;每股盈利 -100.0%/年,收入 +5.1%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- GPX GP Strategies Corporation(Education & Training Services,市值 $393m,P/E 21,价值分 0.61):年化超额 -25.4%;每股盈利 -18.6%/年,收入 -0.7%/年,估值 +12.8%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- SPOK Spok Holdings Inc(Health Information Services,市值 $354m,P/E 4,价值分 1.00):年化超额 -23.4%;每股盈利 -38.3%/年,收入 -4.8%/年,估值 +46.1%/年 → (a) 长期衰退/被颠覆

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +76.3%;质量 7.9,价值 0.10;卡在:关注度过滤(日成交>$1000万)
- TSLA Tesla Inc:年化 +71.2%;质量 0.9,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.00; C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.50
- LRCX Lam Research Corp:年化 +54.6%;质量 6.1,价值 0.57;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C5 capital discipline 0.40
- MU Micron Technology Inc:年化 +52.0%;质量 4.2,价值 0.53;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 3 ROTIC 0.00; 7 share count 0.00; 9 pricing / turnover 0.00; 2 op margin 0.16
- ALGN Align Technology Inc:年化 +51.4%;质量 7.6,价值 0.05;卡在:关注度过滤(日成交>$1000万)

### 2017 

93 只(短名单),等权年化超额 -6.9%,亏损 63 只((a)10, (b)2, (c)14, (d)12, (e)3, (f)1, (g1)17, (g2)4);入选中位EPS增速 +4.7% vs 标普 +14.1%。

主要亏损股:

- GHM Graham Corporation(Specialty Industrial Machinery,市值 $215m,P/E 35,价值分 0.20):年化超额 -31.7%;每股盈利 -18.8%/年,收入 +1.6%/年,估值 -1.4%/年 → (f) 小盘/流动性差,个股因素
- WHG Westwood Holdings Group Inc(Asset Management,市值 $464m,P/E 20,价值分 0.98):年化超额 -30.0%;每股盈利 -14.5%/年,收入 -9.9%/年,估值 -8.5%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- KBAL Kimball International Inc(Furnishings, Fixtures & Appliances,市值 $667m,P/E 32,价值分 0.00):年化超额 -27.1%;每股盈利 -18.8%/年,收入 -2.2%/年,估值 +3.8%/年 → (a) 长期衰退/被颠覆
- SPOK Spok Holdings Inc(Health Information Services,市值 $370m,P/E 26,价值分 0.89):年化超额 -26.9%;每股盈利 -100.0%/年,收入 -4.6%/年,估值 -/年 → (a) 长期衰退/被颠覆
- CSS CSS Industries Inc(Other,市值 $237m,P/E 14,价值分 0.74):年化超额 -24.6%;每股盈利 -100.0%/年,收入 +6.4%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)

错过的大赢家(入场市值≥$50亿中涨幅前5):

- TSLA Tesla Inc:年化 +68.3%;质量 1.1,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.00; C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.60
- FTNT Fortinet Inc:年化 +49.2%;质量 5.6,价值 0.30;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C5 capital discipline 0.29
- NVDA NVIDIA Corporation:年化 +47.8%;质量 7.3,价值 0.00;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- AMD Advanced Micro Devices Inc:年化 +44.4%;质量 0.4,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 5 leverage 0.00; 6 per-share growth 0.00; 7 share count 0.00; 8 acquisitions 0.00; 9 pricing / turnover 0.42
- XYZ Block, Inc:年化 +39.9%;未评分;卡在:历史<10年

### 2018 

83 只(短名单),等权年化超额 -6.8%,亏损 56 只((a)4, (b)9, (c)10, (d)22, (e)2, (f)3, (g1)5, (g2)1);入选中位EPS增速 +4.6% vs 标普 +8.5%。

主要亏损股:

- KNL Knoll Inc(Professional & Commercial Services,市值 $936m,P/E 12,价值分 0.00):年化超额 -61.1%;每股盈利 -54.2%/年,收入 +3.0%/年,估值 -/年 → (e) 数据错误;price series break (ticker reused / bad prices)
- WHG Westwood Holdings Group Inc(Asset Management,市值 $495m,P/E 25,价值分 1.00):年化超额 -32.9%;每股盈利 -100.0%/年,收入 -12.5%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- HNNA Hennessy Ad(Asset Management,市值 $155m,P/E 10,价值分 1.00):年化超额 -24.6%;每股盈利 -15.5%/年,收入 -10.9%/年,估值 -2.4%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- UVE Universal Insurance Holdings Inc(Insurance - Property & Casualty,市值 $1,157m,P/E 11,价值分 0.50):年化超额 -22.5%;每股盈利 -100.0%/年,收入 +10.2%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- ANIK Anika Therapeutics Inc(Drug Manufacturers - Specialty & Generic,市值 $663m,P/E 21,价值分 0.26):年化超额 -22.0%;每股盈利 -100.0%/年,收入 +6.6%/年,估值 -/年 → (f) 小盘/流动性差,个股因素

错过的大赢家(入场市值≥$50亿中涨幅前5):

- TSLA Tesla Inc:年化 +52.4%;质量 0.7,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.00; C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.39
- AMD Advanced Micro Devices Inc:年化 +51.7%;质量 2.4,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 6 per-share growth 0.00; 7 share count 0.00; 9 pricing / turnover 0.36
- DXCM DexCom Inc:年化 +45.9%;质量 2.5,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 6 per-share growth 0.00; 7 share count 0.00; 9 pricing / turnover 0.50
- FTNT Fortinet Inc:年化 +41.4%;质量 7.3,价值 0.30;卡在:关注度过滤(日成交>$1000万)
- LLY Eli Lilly and Company:年化 +40.6%;质量 8.0,价值 0.00;卡在:关注度过滤(日成交>$1000万)

### 2019 

92 只(短名单),等权年化超额 -7.2%,亏损 66 只((a)2, (b)12, (c)12, (d)28, (e)2, (f)2, (g1)5, (g2)3);入选中位EPS增速 +1.5% vs 标普 +7.5%。

主要亏损股:

- CULP Culp, Inc. Common Stock(Textile Manufacturing,市值 $256m,P/E 12,价值分 0.83):年化超额 -37.7%;每股盈利 -100.0%/年,收入 -8.5%/年,估值 -/年 → (b) 周期顶部
- FORR Forrester Research Inc(Consulting Services,市值 $935m,P/E 61,价值分 0.43):年化超额 -31.6%;每股盈利 -28.1%/年,收入 +6.1%/年,估值 +13.6%/年 → (g2) 其他:盈利下滑(不便宜、非周期、非小盘)
- DENN Dennys Corp(Restaurants,市值 $1,197m,P/E 27,价值分 0.75):年化超额 -29.2%;每股盈利 -11.9%/年,收入 -5.9%/年,估值 -4.6%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- TBI TrueBlue Inc(Staffing & Employment Services,市值 $960m,P/E 15,价值分 1.00):年化超额 -29.0%;每股盈利 -100.0%/年,收入 -5.3%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- APEI American Public Education Inc(Education & Training Services,市值 $532m,P/E 21,价值分 1.00):年化超额 -29.0%;每股盈利 -100.0%/年,收入 +15.1%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +80.7%;质量 6.3,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C5 capital discipline 0.10; C3 low cost 0.41
- TSLA Tesla Inc:年化 +63.7%;质量 0.7,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.00; C2 cycle ROIC 0.00; C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.39
- IMMU Immunomedics Inc:年化 +55.2%;质量 2.0,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 6 per-share growth 0.00; 7 share count 0.00; 9 pricing / turnover 0.00
- LLY Eli Lilly and Company:年化 +48.2%;质量 8.4,价值 0.00;卡在:关注度过滤(日成交>$1000万)
- PWR Quanta Services Inc:年化 +45.4%;质量 6.4,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:4 cash conversion (FCF-SBC / EBIT) 0.00; 2 op margin 0.20; 9 pricing / turnover 0.36

### 2020 

30 只(短名单不足15只,改用质量≥7中总分前30),等权年化超额 -6.0%,亏损 18 只((a)1, (c)7, (d)3, (g1)7);入选中位EPS增速 +6.3% vs 标普 +14.6%。

主要亏损股:

- HELE Helen of Troy Ltd(Household & Personal Products,市值 $4,136m,P/E 27,价值分 0.90):年化超额 -46.2%;每股盈利 -2.6%/年,收入 +2.2%/年,估值 -28.3%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- HLF Herbalife Nutrition Ltd(Packaged Foods,市值 $5,259m,P/E 17,价值分 1.00):年化超额 -43.2%;每股盈利 +3.9%/年,收入 +0.5%/年,估值 -29.8%/年 → (d) 盈利没问题,估值没跟上市场
- USNA USANA Health Sciences Inc(Packaged Foods,市值 $1,941m,P/E 19,价值分 1.00):年化超额 -35.9%;每股盈利 -12.9%/年,收入 -4.2%/年,估值 -7.9%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- SHOO Steven Madden Ltd(Footwear & Accessories,市值 $1,977m,P/E 14,价值分 1.00):年化超额 -17.0%;每股盈利 +6.5%/年,收入 +5.0%/年,估值 -8.6%/年 → (g1) 其他:盈利在增长,但慢于标普500
- HAS Hasbro Inc(Leisure,市值 $9,279m,P/E 18,价值分 0.98):年化超额 -14.4%;每股盈利 -6.5%/年,收入 -2.6%/年,估值 +4.7%/年 → (a) 长期衰退/被颠覆

错过的大赢家(入场市值≥$50亿中涨幅前5):

- NVDA NVIDIA Corporation:年化 +73.0%;质量 7.4,价值 0.60;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- HWM Howmet Aerospace Inc:年化 +62.1%;质量 3.5,价值 0.70;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C4 survive trough 0.00; C2 cycle ROIC 0.40; C1 cycle profitability 0.57
- PWR Quanta Services Inc:年化 +53.3%;质量 6.1,价值 0.18;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:4 cash conversion (FCF-SBC / EBIT) 0.00; 2 op margin 0.01; 9 pricing / turnover 0.51; 5 leverage 0.72
- AVGO Broadcom Inc:年化 +53.2%;质量 5.2,价值 0.80;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 5 leverage 0.00; 7 share count 0.00; 8 acquisitions 0.21
- CLR Continental Resources Inc:年化 +50.5%;质量 3.4,价值 0.99;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.01

### 2021 

41 只(短名单),等权年化超额 -8.0%,亏损 30 只((a)5, (b)6, (c)7, (d)6, (e)1, (g1)3, (g2)2);入选中位EPS增速 +3.1% vs 标普 +12.4%。

主要亏损股:

- NRC NRC Health(Health Information Services,市值 $1,318m,P/E 35,价值分 0.00):年化超额 -31.4%;每股盈利 -18.3%/年,收入 +0.6%/年,估值 -2.6%/年 → (g2) 其他:盈利下滑(不便宜、非周期、非小盘)
- RGP Resources Connection Inc(Consulting Services,市值 $461m,P/E 16,价值分 0.98):年化超额 -31.2%;每股盈利 -100.0%/年,收入 -5.4%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- SCL Stepan Company(Specialty Chemicals,市值 $3,039m,P/E 24,价值分 0.81):年化超额 -29.4%;每股盈利 -18.2%/年,收入 +4.5%/年,估值 +0.4%/年 → (b) 周期顶部
- JOUT Johnson Outdoors Inc(Leisure,市值 $1,431m,P/E 26,价值分 0.73):年化超额 -29.0%;每股盈利 -100.0%/年,收入 -0.1%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- KRO Kronos Worldwide Inc(Specialty Chemicals,市值 $1,964m,P/E 31,价值分 0.74):年化超额 -24.1%;每股盈利 -100.0%/年,收入 +2.6%/年,估值 -/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- VRT Vertiv Holdings Co:年化 +70.8%;未评分;卡在:历史<10年
- NVDA NVIDIA Corporation:年化 +68.4%;质量 7.7,价值 0.49;卡在:波动>40% | 关注度过滤(日成交>$1000万)
- LITE Lumentum Holdings Inc:年化 +61.0%;未评分;卡在:历史<10年
- VST Vistra Corp.:年化 +59.8%;质量 2.2,价值 0.52;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:1 stable profits 0.00; 2 op margin 0.00; 3 ROTIC 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.00; 5 leverage 0.00; 7 share count 0.00; 9 pricing / turnover 0.16
- CIEN Ciena Corp:年化 +59.5%;质量 3.4,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C2 cycle ROIC 0.12; C1 cycle profitability 0.25; C5 capital discipline 0.50

### 2022 (只有 4 年结果)

72 只(短名单),等权年化超额 -6.9%,亏损 47 只((a)2, (b)8, (c)17, (d)10, (e)1, (f)4, (g1)3, (g2)2);入选中位EPS增速 -3.1% vs 标普 +6.1%。

主要亏损股:

- MEI Methode Electronics Inc(Electronic Components,市值 $1,672m,P/E 14,价值分 1.00):年化超额 -48.9%;每股盈利 -100.0%/年,收入 -0.9%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- USNA USANA Health Sciences Inc(Packaged Foods,市值 $1,508m,P/E 13,价值分 1.00):年化超额 -45.8%;每股盈利 -43.9%/年,收入 -6.0%/年,估值 +25.8%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- RGP Resources Connection Inc(Consulting Services,市值 $574m,P/E 23,价值分 1.00):年化超额 -42.3%;每股盈利 -100.0%/年,收入 -3.8%/年,估值 -/年 → (a) 长期衰退/被颠覆
- OFLX Omega Flex Inc(Specialty Industrial Machinery,市值 $1,120m,P/E 43,价值分 0.32):年化超额 -41.7%;每股盈利 -13.5%/年,收入 -6.8%/年,估值 -15.9%/年 → (g2) 其他:盈利下滑(不便宜、非周期、非小盘)
- CMCO Columbus McKinnon Corporation(Farm & Heavy Construction Machinery,市值 $1,022m,P/E 112,价值分 0.53):年化超额 -34.6%;每股盈利 -100.0%/年,收入 +10.3%/年,估值 -23.7%/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- PLTR Palantir Technologies Inc.:年化 +89.9%;未评分;卡在:历史<10年
- APP Applovin Corp:年化 +83.4%;未评分;卡在:历史<10年
- LITE Lumentum Holdings Inc:年化 +81.7%;质量 4.5,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C1 cycle profitability 0.25; C2 cycle ROIC 0.34; C3 low cost 0.44; C5 capital discipline 0.50
- WDC Western Digital Corporation:年化 +81.0%;质量 6.1,价值 1.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C4 survive trough 0.00; C5 capital discipline 0.50
- NVDA NVIDIA Corporation:年化 +79.0%;质量 8.4,价值 0.40;卡在:波动>40% | 关注度过滤(日成交>$1000万)

### 2023 (只有 3 年结果)

57 只(短名单),等权年化超额 -13.4%,亏损 43 只((a)6, (b)4, (c)14, (d)12, (e)1, (f)1, (g1)4, (g2)1);入选中位EPS增速 +0.5% vs 标普 +12.0%。

主要亏损股:

- MEI Methode Electronics Inc(Electronic Components,市值 $1,499m,P/E 15,价值分 1.00):年化超额 -61.3%;每股盈利 -100.0%/年,收入 -3.4%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- USNA USANA Health Sciences Inc(Packaged Foods,市值 $1,278m,P/E 18,价值分 1.00):年化超额 -55.8%;每股盈利 -45.5%/年,收入 -2.5%/年,估值 +20.7%/年 → (a) 长期衰退/被颠覆
- RGP Resources Connection Inc(Consulting Services,市值 $498m,P/E 7,价值分 1.00):年化超额 -51.7%;每股盈利 -100.0%/年,收入 -14.5%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- NRC NRC Health(Health Information Services,市值 $1,078m,P/E 34,价值分 0.57):年化超额 -47.5%;每股盈利 -26.0%/年,收入 -3.2%/年,估值 -3.0%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- MBUU Malibu Boats Inc(Recreational Vehicles,市值 $1,164m,P/E 7,价值分 0.28):年化超额 -44.9%;每股盈利 -53.4%/年,收入 -12.7%/年,估值 +64.6%/年 → (b) 周期顶部

错过的大赢家(入场市值≥$50亿中涨幅前5):

- APP Applovin Corp:年化 +198.2%;未评分;卡在:历史<10年
- VRT Vertiv Holdings Co:年化 +181.4%;未评分;卡在:历史<10年
- PLTR Palantir Technologies Inc.:年化 +161.7%;未评分;卡在:历史<10年
- WDC Western Digital Corporation:年化 +157.0%;质量 6.0,价值 0.70;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C4 survive trough 0.00; C5 capital discipline 0.50
- FIX Comfort Systems USA Inc:年化 +132.9%;质量 7.9,价值 0.70;卡在:关注度过滤(日成交>$1000万)

### 2024 (只有 2 年结果)

58 只(短名单),等权年化超额 -15.8%,亏损 43 只((a)5, (b)9, (c)13, (d)10, (f)2, (g1)2, (g2)2);入选中位EPS增速 -2.7% vs 标普 +13.5%。

主要亏损股:

- FORR Forrester Research Inc(Consulting Services,市值 $350m,P/E 115,价值分 1.00):年化超额 -61.6%;每股盈利 -100.0%/年,收入 -9.1%/年,估值 +8.9%/年 → (b) 周期顶部
- USNA USANA Health Sciences Inc(Packaged Foods,市值 $799m,P/E 13,价值分 1.00):年化超额 -56.7%;每股盈利 -59.9%/年,收入 +0.2%/年,估值 +61.0%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- RGP Resources Connection Inc(Consulting Services,市值 $373m,P/E 7,价值分 1.00):年化超额 -55.8%;每股盈利 -100.0%/年,收入 -21.4%/年,估值 -/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- NRC NRC Health(Health Information Services,市值 $841m,P/E 27,价值分 0.24):年化超额 -50.4%;每股盈利 -35.5%/年,收入 -3.8%/年,估值 +6.8%/年 → (f) 小盘/流动性差,个股因素
- OFLX Omega Flex Inc(Specialty Industrial Machinery,市值 $669m,P/E 32,价值分 0.20):年化超额 -50.3%;每股盈利 -16.0%/年,收入 -6.1%/年,估值 -18.4%/年 → (a) 长期衰退/被颠覆

错过的大赢家(入场市值≥$50亿中涨幅前5):

- CIEN Ciena Corp:年化 +237.2%;质量 5.8,价值 0.00;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:6 per-share growth 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.29; 1 stable profits 0.38; 2 op margin 0.51; 7 share count 0.61
- UI Ubiquiti Networks Inc:年化 +206.7%;质量 8.8,价值 0.78;卡在:波动>40%
- WDC Western Digital Corporation:年化 +186.8%;质量 3.6,价值 0.53;卡在:质量<7 | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C4 survive trough 0.00; C5 capital discipline 0.50; C1 cycle profitability 0.68
- GEV GE Vernova LLC:年化 +168.3%;未评分;卡在:历史<10年
- APP Applovin Corp:年化 +153.5%;未评分;卡在:历史<10年

### 2025 (只有 1 年结果)

41 只(短名单),等权年化超额 -6.1%,亏损 25 只((a)6, (b)4, (c)4, (d)10, (g2)1);入选中位EPS增速 -4.8% vs 标普 +13.8%。

主要亏损股:

- HCKT The Hackett Group Inc(Information Technology Services,市值 $717m,P/E 24,价值分 0.82):年化超额 -78.8%;每股盈利 -54.5%/年,收入 -2.6%/年,估值 +10.2%/年 → (a) 长期衰退/被颠覆
- HSTM HealthStream Inc(Health Information Services,市值 $1,027m,P/E 51,价值分 0.70):年化超额 -67.9%;每股盈利 -5.1%/年,收入 +4.3%/年,估值 -34.6%/年 → (c) 价值陷阱(便宜,之后盈利下滑)
- ETD Ethan Allen Interiors Inc(Furnishings, Fixtures & Appliances,市值 $729m,P/E 11,价值分 1.00):年化超额 -51.6%;每股盈利 -20.9%/年,收入 -4.9%/年,估值 -7.2%/年 → (a) 长期衰退/被颠覆
- FIZZ National Beverage Corp(Beverages - Non-Alcoholic,市值 $4,160m,P/E 24,价值分 0.77):年化超额 -51.2%;每股盈利 +8.7%/年,收入 +0.8%/年,估值 -27.2%/年 → (d) 盈利没问题,估值没跟上市场
- IIIN Insteel Industries Inc(Metal Fabrication,市值 $662m,P/E 34,价值分 0.91):年化超额 -50.1%;每股盈利 +113.3%/年,收入 +22.4%/年,估值 -63.7%/年 → (d) 盈利没问题,估值没跟上市场

错过的大赢家(入场市值≥$50亿中涨幅前5):

- WDC Western Digital Corporation:年化 +900.8%;质量 2.3,价值 0.34;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C4 survive trough 0.00; C2 cycle ROIC 0.28; C1 cycle profitability 0.50; C5 capital discipline 0.50
- CIEN Ciena Corp:年化 +643.7%;质量 6.8,价值 0.00;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:6 per-share growth 0.00; 4 cash conversion (FCF-SBC / EBIT) 0.49; 2 op margin 0.51
- MU Micron Technology Inc:年化 +570.9%;质量 6.8,价值 0.30;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00
- ECHO EchoStar Corporation:年化 +438.0%;质量 5.2,价值 0.30;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C4 survive trough 0.00; C5 capital discipline 0.50; C3 low cost 0.62
- INTC Intel Corporation:年化 +375.4%;质量 6.3,价值 0.31;卡在:质量<7 | 波动>40% | 关注度过滤(日成交>$1000万);弱项:C3 low cost 0.00; C4 survive trough 0.50


## 表3 错过的赢家:被哪道关卡挡住(每年市值≥$50亿中涨幅前30)

| 时期 | 只次 | 首道关卡:历史<10年 | 首道关卡:质量<7 | 首道关卡:波动>40% | 首道关卡:关注度过滤(日成交>$1000万) | 首道关卡:银行(单独名单) | 只被关注度过滤挡住 | 质量≥7 | 价值分≥0.5 | 价值分=0 | 5%增长上限起作用 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2012-2021 | 300 | 10% | 42% | 8% | 39% | 2% | 37% | 47% | 43% | 23% | 22% |
| 2022-2025 | 120 | 18% | 52% | 17% | 12% | 2% | 12% | 29% | 19% | 27% | 18% |


巨型复利股 2012-2025(每年入场):

| symbol | 年数 | 质量中位 | 价值分中位 | 年化超额中位 | 最常见首道关卡 | 入选次数 |
|---|---|---|---|---|---|---|
| AAPL.US | 14 | 8.31 | 0.8 | +9.1% | 关注度过滤(日成交>$1000万) | 0 |
| AMZN.US | 14 | 6.7 | 0.26 | +8.5% | 质量<7 | 0 |
| AVGO.US | 14 | 5.19 | 0.12 | +35.6% | 质量<7 | 0 |
| COST.US | 14 | 7.7 | 0.54 | +7.5% | 关注度过滤(日成交>$1000万) | 0 |
| GOOGL.US | 14 | 8.47 | 0.61 | +10.3% | 关注度过滤(日成交>$1000万) | 0 |
| HD.US | 14 | 8.88 | 0.78 | +1.0% | 关注度过滤(日成交>$1000万) | 0 |
| LLY.US | 14 | 8.62 | 0.0 | +10.9% | 关注度过滤(日成交>$1000万) | 0 |
| MA.US | 14 | 8.0 | 0.62 | +2.7% | 关注度过滤(日成交>$1000万) | 0 |
| META.US | 13 | 8.01 | 0.58 | +5.2% | 历史<10年 | 0 |
| MSFT.US | 14 | 9.0 | 0.54 | +9.6% | 关注度过滤(日成交>$1000万) | 0 |
| NVDA.US | 14 | 7.55 | 0.36 | +56.2% | 波动>40% | 0 |
| UNH.US | 14 | 7.84 | 0.84 | +5.2% | 关注度过滤(日成交>$1000万) | 0 |
| V.US | 14 | 8.45 | 0.62 | +0.7% | 关注度过滤(日成交>$1000万) | 0 |


## 表4 最大500家的收益来自哪里(市值加权,1年,2012-2025 平均)

| 组别 | 平均权重 | 组内市值加权收益/年 | 对指数收益的贡献/年 | 占指数收益 |
|---|---|---|---|---|
| never value>=0.5 in 2012-25 | 11% | +6.8% | +0.7% | 4% |
| not scorable (<10y history etc.) | 5% | +13.1% | +0.6% | 4% |
| value 0 | 17% | +10.3% | +1.7% | 11% |
| value 0-0.5 | 24% | +16.0% | +4.0% | 26% |
| value >= 0.5 | 53% | +16.3% | +8.8% | 58% |
| value>=0.5 at least once | 89% | +16.2% | +14.5% | 96% |


## 表5 预先设定的估值变体(一般分支,质量≥7,不加关注度过滤,各取前50)

口径同回测:各股年化超额的平均(EW)或市值加权(VW);5年窗口重叠,t值偏高约√5倍。

| 变体 | 时期 | 期限 | 年数 | 平均只数 | EW超额 | t(EW) | VW超额 | t(VW) | 中位市值$m | 每年抓到的前30赢家 |
|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 1999-2011 (survivor-biased) | 1 year | 13 | 48.0 | +6.6% | 1.73 | +2.8% | 0.85 | 3640.0 | 1.9 |
| V0 | 2012-2025 | 1 year | 14 | 50.0 | -4.0% | -1.67 | -1.2% | -0.33 | 4462.0 | 1.1 |
| V0 | 1999-2011 (survivor-biased) | 5 years | 13 | 48.0 | +4.0% | 3.21 | +1.8% | 1.63 | 3640.0 | 1.9 |
| V0 | 2012-2021 | 5 years | 10 | 50.0 | -3.7% | -2.73 | +5.1% | 3.85 | 4971.0 | 1.5 |
| V1 | 1999-2011 (survivor-biased) | 1 year | 13 | 48.0 | +6.7% | 1.75 | +2.3% | 0.67 | 3640.0 | 1.9 |
| V1 | 2012-2025 | 1 year | 14 | 50.0 | -4.4% | -1.98 | -0.9% | -0.25 | 5102.0 | 1.2 |
| V1 | 1999-2011 (survivor-biased) | 5 years | 13 | 48.0 | +4.0% | 3.24 | +1.3% | 1.17 | 3640.0 | 1.9 |
| V1 | 2012-2021 | 5 years | 10 | 50.0 | -3.8% | -2.84 | +4.3% | 2.69 | 5102.0 | 1.5 |
| V2 | 1999-2011 (survivor-biased) | 1 year | 13 | 48.0 | +6.6% | 1.7 | +3.2% | 0.92 | 3881.0 | 1.7 |
| V2 | 2012-2025 | 1 year | 14 | 50.0 | -4.0% | -1.72 | -1.5% | -0.57 | 4336.0 | 1.1 |
| V2 | 1999-2011 (survivor-biased) | 5 years | 13 | 48.0 | +4.4% | 3.98 | +1.4% | 1.3 | 3881.0 | 1.7 |
| V2 | 2012-2021 | 5 years | 10 | 50.0 | -3.7% | -2.66 | +1.0% | 0.69 | 3577.0 | 1.4 |
| Q (all quality>=7, no value) | 1999-2011 (survivor-biased) | 1 year | 13 | 132.0 | +6.2% | 1.6 | +1.7% | 0.5 | 3868.0 | 5.3 |
| Q (all quality>=7, no value) | 2012-2025 | 1 year | 14 | 316.0 | -2.6% | -1.33 | -1.8% | -0.71 | 8076.0 | 6.8 |
| Q (all quality>=7, no value) | 1999-2011 (survivor-biased) | 5 years | 13 | 132.0 | +3.7% | 3.09 | +0.8% | 0.85 | 3868.0 | 5.3 |
| Q (all quality>=7, no value) | 2012-2021 | 5 years | 10 | 310.0 | -3.0% | -3.01 | -0.8% | -1.05 | 6865.0 | 8.5 |
| our shortlist | 1999-2011 (survivor-biased) | 1 year | 13 | 51.0 | +8.9% | 1.59 | +8.0% | 1.35 | 608.0 | 0.0 |
| our shortlist | 2012-2025 | 1 year | 14 | 73.0 | -3.7% | -1.32 | -4.0% | -1.15 | 836.0 | 0.0 |
| our shortlist | 1999-2011 (survivor-biased) | 5 years | 13 | 51.0 | +5.3% | 2.54 | +3.5% | 1.61 | 608.0 | 0.0 |
| our shortlist | 2012-2021 | 5 years | 10 | 79.0 | -4.5% | -3.14 | -3.3% | -1.94 | 832.0 | 0.0 |
| shortlist without attention filter | 1999-2011 (survivor-biased) | 1 year | 13 | 175.0 | +6.4% | 1.51 | +2.3% | 0.75 | 3985.0 | 7.2 |
| shortlist without attention filter | 2012-2025 | 1 year | 14 | 388.0 | -3.0% | -1.63 | -2.4% | -1.06 | 7254.0 | 9.0 |
| shortlist without attention filter | 1999-2011 (survivor-biased) | 5 years | 13 | 175.0 | +3.5% | 2.47 | +0.9% | 1.15 | 3985.0 | 7.2 |
| shortlist without attention filter | 2012-2021 | 5 years | 10 | 383.0 | -3.5% | -3.99 | -1.5% | -2.44 | 6402.0 | 11.2 |
| diagnostic: 500 largest, quality>=7 & value>=0.5 (post hoc) | 1999-2011 (survivor-biased) | 1 year | 13 | 80.0 | +6.7% | 1.9 | +1.8% | 0.72 | 7626.0 | 6.1 |
| diagnostic: 500 largest, quality>=7 & value>=0.5 (post hoc) | 2012-2025 | 1 year | 14 | 137.0 | -0.9% | -0.64 | +1.3% | 1.67 | 26147.0 | 5.2 |


## 表6 伯克希尔 2011-2025 新建仓(美国股票,13F 季末起算,最长5年)

| 季末 | 代码 | 公司 | 权重% | 分支 | 质量 | 价值分 | 我们打高分 | 年数 | 年化超额 | 入场P/E | 每股盈利/年 | 估值变化/年 | 原因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2011-03-31 | IBM | INTERNATIONAL BUSINESS MACHS | 1.36 | general | 9.0 | 1.0 | 是 | 5.0 | -10.7% | 14.3 | +2.5% | -5.6% | (a) 长期衰退/被颠覆 |
| 2011-03-31 | MA | MASTERCARD INCORPORATED | 0.1 | general | 8.0 | 0.66 | 是 | 5.0 | +19.3% | 19.4 | +19.3% | +7.8% |  |
| 2011-06-30 | DG | Dollar General | 0.09 | general | 6.25 | 0.27 |  | 5.0 | +11.3% | 21.3 | +15.0% | -5.4% |  |
| 2011-06-30 | VRSK | VERISK ANALYTICS INC | 0.13 | general | 9.0 | 0.66 | 是 | 5.0 | +6.7% | 29.7 | +16.4% | -4.3% |  |
| 2011-09-30 | CVS | CVS Caremark | 0.32 | general | 4.79 | 0.08 |  | 5.0 | +6.9% | 16.7 | +13.3% | -0.2% |  |
| 2011-09-30 | DTV_old | DIRE | 0.3 | general |  |  |  | 5.0 | +2.8% |  | - | - |  |
| 2011-09-30 | INTC | Intel Corp | 0.34 | general | 8.47 | 1.0 | 是 | 5.0 | -0.2% | 11.5 | -3.4% | +8.2% |  |
| 2011-09-30 | V | VISA INC | 0.33 | general | 5.07 | 0.49 |  | 5.0 | +15.6% | 23.2 | +13.5% | +9.5% |  |
| 2011-12-31 | DVA | DAVITA INC | 0.31 | general | 7.41 | 0.73 | 是 | 5.0 | -3.5% | 17.4 | +11.6% | -2.3% | (d) 盈利没问题,估值没跟上市场 |
| 2012-03-31 | GM | GENERAL MTRS CO | 0.34 | cyclical | 3.27 | 0.0 |  | 5.0 | -4.4% | 3.9 | +0.8% | +7.4% | (g1) 其他:盈利在增长,但慢于标普500 |
| 2012-03-31 | LEE | LEE ENTERPRISES INC | 0.0 | cyclical | 2.15 | 0.7 |  | 5.0 | +2.8% |  | - | - |  |
| 2012-03-31 | VIAB | VIACOM INC NEW | 0.1 | general | 6.43 | 0.3 |  | 5.0 | -11.0% | 12.1 | -1.3% | -0.5% | (d) 盈利没问题,估值没跟上市场 |
| 2012-06-30 | NOV | NATIONAL OILWELL VARCO INC | 0.25 | cyclical | 8.1 | 0.64 | 是 | 5.0 | -23.4% | 11.2 | -100.0% | - | (b) 周期顶部 |
| 2012-06-30 | PSX | PHILLIPS 66 | 1.22 | general | 5.61 | 0.0 |  | 5.0 | +8.2% | 9.4 | +10.4% | +2.6% |  |
| 2012-09-30 | DE | DEERE & CO | 0.44 | cyclical | 6.9 | 0.22 |  | 5.0 | -2.5% | 11.5 | -2.7% | +12.1% |  |
| 2012-09-30 | DTV_old | DIRECTV | 2.06 | general |  |  |  | 5.0 | +3.8% |  | - | - |  |
| 2012-09-30 | PCP | PRECISION CASTPARTS CORP | 0.27 | general | 5.63 |  |  | 5.0 | -0.1% | 22.9 | -100.0% | - |  |
| 2012-12-31 | ADM | ARCHER DANIELS | 0.22 | general | 3.45 | 0.0 |  | 5.0 | -5.4% | 18.3 | +9.1% | -2.6% | (d) 盈利没问题,估值没跟上市场 |
| 2012-12-31 | KRFT | KRAFT FOODS GROUP INC | 0.1 | general |  |  |  | 5.0 | +6.1% |  | -100.0% | - |  |
| 2012-12-31 | MDLZ | MONDELEZ INTL INC | 0.43 | general | 5.95 | 0.3 |  | 5.0 | -3.2% | 18.3 | +1.7% | +2.9% | (a) 长期衰退/被颠覆 |
| 2012-12-31 | VRSN | VERISIGN INC | 0.19 | cyclical | 3.15 | 0.59 |  | 5.0 | +8.4% | 23.2 | +13.2% | +6.4% |  |
| 2013-03-31 | CBI | CHICAGO BRIDGE & IRON CO N V | 0.48 | general | 4.45 |  |  | 5.0 | -69.5% | 18.9 | -100.0% | - | (e) 数据错误 |
| 2013-03-31 | FWONA | LIBERTY MEDIA CORP DELAWARE | 0.74 | general |  |  |  | 5.0 | -5.9% | 2.6 | -32.2% | +55.0% | (a) 长期衰退/被颠覆 |
| 2013-03-31 | STRZA | STARZ | 0.15 | cyclical | 6.37 |  |  | 5.0 | +1.5% |  | -100.0% | - |  |
| 2013-06-30 | DISH | DISH NETWORK CORP | 0.02 | general | 7.14 | 0.98 | 是 | 5.0 | -18.0% | 32.4 | +12.5% | -20.2% | (d) 盈利没问题,估值没跟上市场 |
| 2013-06-30 | SU | SUNCOR ENERGY INC NEW | 0.57 | cyclical | 7.55 |  |  | 5.0 | -3.4% | 14.7 | -4.9% | +1.8% | (b) 周期顶部 |
| 2013-12-31 | GS | GOLDMAN SACHS GROUP INC | 2.14 | bank | 6.08 | 0.98 |  | 5.0 | -8.4% | 9.7 | +10.5% | -4.9% | (d) 盈利没问题,估值没跟上市场 |
| 2013-12-31 | GHC | GRAHAM HLDGS CO | 1.09 | general | 8.56 | 1.0 | 是 | 5.0 | +2.8% | 12.6 | +9.4% | +3.0% |  |
| 2013-12-31 | LBTYA | LIBERTY GLOBAL PLC | 0.25 | cyclical | 3.47 | 0.0 |  | 5.0 | -19.2% |  | -13.3% | +6.1% | (b) 周期顶部 |
| 2014-03-31 | VZ | VERIZON COMMUNICATIONS INC | 0.5 | general | 8.49 | 1.0 | 是 | 5.0 | -1.4% | 13.9 | +2.1% | +1.8% |  |
| 2014-03-31 | LBTYK | LIBERTY GLOBAL PLC | 0.28 | cyclical | 1.8 | 0.0 |  | 5.0 | -16.5% |  | -13.1% | +6.2% | (b) 周期顶部 |
| 2014-06-30 | DNOW | NOW INC | 0.06 | general |  |  |  | 5.0 | -26.8% | 22.3 | -100.0% | - | (a) 长期衰退/被颠覆 |
| 2014-09-30 | ESRX | EXPRESS SCRIPTS HLDG CO | 0.03 | general | 4.61 | 0.89 |  | 5.0 | -1.0% | 31.8 | +43.0% | - |  |
| 2014-09-30 | LMCK | LIBERTY MEDIA CORP DELAWARE | 0.35 | general |  |  |  | 5.0 | -7.9% |  | - | - |  |
| 2014-12-31 | QSR | RESTAURANT BRANDS INTL INC | 0.3 | cyclical | 6.3 | 0.0 |  | 5.0 | +1.4% | 90.5 | +24.6% | -16.9% |  |
| 2015-06-30 | AXTA | AXALTA COATING SYS LTD | 0.6 | general | 5.39 | 0.58 |  | 5.0 | -17.6% | 75.7 | +6.2% | -4.0% | (a) 长期衰退/被颠覆 |
| 2015-09-30 | T | AT&T INC | 1.52 | general | 7.84 | 0.52 | 是 | 5.0 | -9.1% | 16.2 | -100.0% | +1.3% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2015-09-30 | KHC | KRAFT HEINZ CO | 18.04 | general | 5.52 | 0.13 |  | 5.0 | -26.2% | 96.8 | -18.8% | +8.0% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2015-09-30 | LBTYA | LIBERTY GLOBAL PLC | 0.01 | general | 4.28 | 0.58 |  | 5.0 | -25.3% |  | +6.8% | -12.8% | (d) 盈利没问题,估值没跟上市场 |
| 2015-09-30 | LILAK | LIBERTY GLOBAL PLC | 0.01 | general |  |  |  | 5.0 | -38.1% | 29.1 | -100.0% | +29.6% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2015-12-31 | KMI | KINDER MORGAN INC DEL | 0.3 | cyclical | 2.45 | 0.0 |  | 5.0 | -13.4% | 117.5 | -11.9% | +12.8% | (e) 数据错误 |
| 2016-03-31 | AAPL | APPLE INC | 0.83 | general | 7.89 | 1.0 | 是 | 5.0 | +20.7% | 9.7 | +7.1% | +31.9% |  |
| 2016-06-30 | CHTR | CHARTER COMMUNICATIONS INC N | 1.65 | general | 6.59 | 0.0 |  | 5.0 | +8.0% | 23.0 | +12.3% | -6.9% |  |
| 2016-06-30 | FWONK | LIBERTY MEDIA CORP DEL | 0.07 | general | 3.21 | 0.0 |  | 5.0 | +2.9% | 8.9 | -100.0% | +122.7% |  |
| 2016-06-30 | FWONA | LIBERTY MEDIA CORP DELAWARE | 0.04 | general |  |  |  | 5.0 | -0.3% | 8.6 | -100.0% | +120.4% |  |
| 2016-09-30 | AAL | AMERICAN AIRLS GROUP INC | 0.62 | cyclical | 1.57 | 0.0 |  | 5.0 | -27.7% | 8.4 | -100.0% | - | (b) 周期顶部 |
| 2016-09-30 | DAL | DELTA AIR LINES INC | 0.19 | cyclical | 7.15 | 0.0 |  | 5.0 | -13.9% | 7.9 | -40.2% | +65.4% | (b) 周期顶部 |
| 2016-09-30 | UAL | UNITED CONTL HLDGS INC | 0.18 | cyclical | 1.79 | 0.0 |  | 5.0 | -19.1% | 9.8 | -100.0% | - | (b) 周期顶部 |
| 2016-12-31 | MON_old | MOSANTO CO NEW | 0.57 | general | 8.68 | 0.48 |  | 5.0 | -0.9% | 38.6 | +70.5% | - |  |
| 2016-12-31 | SIRI | SIRIUS XM HOLDINGS INC | 0.5 | cyclical | 1.35 | 0.0 |  | 5.0 | -9.9% | 31.7 | +15.9% | -10.4% | (d) 盈利没问题,估值没跟上市场 |
| 2016-12-31 | LUV | SOUTHWEST AIRLS CO | 1.46 | cyclical | 8.11 | 0.0 |  | 5.0 | -20.5% | 15.6 | -14.8% | +13.1% | (b) 周期顶部 |
| 2017-06-30 | STOR | STORE CAP CORP | 0.26 | general | 2.23 | 0.0 |  | 5.0 | -3.6% | 27.8 | +5.0% | - | (d) 盈利没问题,估值没跟上市场 |
| 2017-06-30 | SYF | SYNCHRONY FINL | 0.32 | general | 9.0 | 0.65 | 是 | 5.0 | -10.4% | 13.2 | +23.0% | -20.5% | (d) 盈利没问题,估值没跟上市场 |
| 2017-12-31 | TEVA | TEVA PHARMACEUTICAL INDS LTD | 0.19 | general | 6.23 | 1.0 |  | 5.0 | -22.9% |  | - | - | (a) 长期衰退/被颠覆 |
| 2018-03-31 | LILA | LIBERTY LATIN AMERICA LTD | 0.03 | general | 2.78 | 0.0 |  | 5.0 | -26.5% |  | - | - | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2018-03-31 | LILAK | LIBERTY LATIN AMERICA LTD | 0.01 | general | 2.78 | 0.0 |  | 5.0 | -26.3% |  | - | - | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2018-09-30 | JPM | JPMORGAN CHASE & CO | 1.82 | bank | 7.27 | 0.72 | 是 | 5.0 | -1.5% | 12.0 | +12.0% | -1.1% |  |
| 2018-09-30 | ORCL | ORACLE CORP | 0.97 | general | 9.0 | 0.92 | 是 | 5.0 | +7.5% | 55.8 | +25.1% | -7.5% |  |
| 2018-12-31 | RHT | RED HAT INC | 0.4 | general | 8.75 | 0.6 | 是 | 5.0 | -2.4% | 78.2 | - | - |  |
| 2018-12-31 | STNE | STONECO LTD | 0.14 | general | 5.23 |  |  | 5.0 | -16.7% | 21.9 | +37.5% | -34.8% | (d) 盈利没问题,估值没跟上市场 |
| 2019-03-31 | AMZN | AMAZON COM INC | 0.43 | cyclical | 7.2 | 0.0 |  | 5.0 | +0.1% | 96.0 | +23.8% | -8.9% |  |
| 2019-09-30 | GL | GLOBE LIFE INC | 0.28 | insurance | 9.0 | 0.5 | 是 | 5.0 | -12.9% | 12.0 | +13.6% | -4.0% | (d) 盈利没问题,估值没跟上市场 |
| 2019-09-30 | OXY | OCCIDENTAL PETE CORP | 0.16 | cyclical | 6.67 | 0.3 |  | 5.0 | -11.0% |  | +27.9% | -5.5% | (d) 盈利没问题,估值没跟上市场 |
| 2019-09-30 | RH | RH | 0.1 | cyclical | 2.58 | 0.0 |  | 5.0 | -1.7% | 15.9 | -16.0% | +26.2% |  |
| 2019-12-31 | BIIB | BIOGEN INC | 0.08 | general | 8.77 | 1.0 | 是 | 5.0 | -26.5% | 8.7 | -19.8% | +4.4% | (c) 价值陷阱(便宜,之后盈利下滑) |
| 2019-12-31 | KR | KROGER CO | 0.23 | general | 5.98 | 0.14 |  | 5.0 | +4.7% | 15.3 | +12.9% | +4.2% |  |
| 2020-09-30 | ABBV | ABBVIE INC | 0.79 | general | 8.95 | 1.0 | 是 | 5.0 | +10.4% | 40.4 | -3.4% | +17.1% |  |
| 2020-09-30 | BMY | BRISTOL-MYERS SQUIBB CO | 0.77 | general | 6.56 | 0.3 |  | 5.0 | -18.2% |  | +47.2% | -32.7% | (d) 盈利没问题,估值没跟上市场 |
| 2020-09-30 | CVX | CHEVRON CORPORATION | 1.35 | cyclical | 6.17 | 0.35 |  | 5.0 | +6.1% |  | - | - |  |
| 2020-09-30 | MMC | MARSH & MCLENNAN COS INC | 0.16 | general | 7.73 | 0.7 | 是 | 5.0 | -2.5% | 34.6 | +20.1% | - |  |
| 2020-09-30 | MRK | MERCK & CO. INC | 0.79 | general | 8.68 | 0.28 |  | 5.0 | -11.5% | 26.8 | +21.0% | -11.1% | (d) 盈利没问题,估值没跟上市场 |
| 2020-09-30 | PFE | PFIZER INC | 0.06 | general | 6.97 | 0.99 |  | 5.0 | -17.6% | 23.8 | -4.0% | -3.9% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2020-09-30 | SNOW | SNOWFLAKE INC | 0.65 | general | 2.5 | 0.0 |  | 5.0 | -17.7% |  | - | - | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2020-09-30 | TMUS | T-MOBILE US INC | 0.12 | cyclical | 5.33 | 0.75 |  | 5.0 | +0.1% | 49.8 | +30.5% | -17.0% |  |
| 2021-03-31 | AON | AON PLC | 0.35 | general | 8.61 | 0.66 | 是 | 5.0 | -4.0% | 29.5 | +14.8% | -9.2% | (d) 盈利没问题,估值没跟上市场 |
| 2021-06-30 | OGN | ORGANON & CO | 0.02 | general |  |  |  | 5.0 | -24.8% | 6.1 | -39.3% | +32.1% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2021-09-30 | FND | FLOOR & DECOR HLDGS INC | 0.03 | general | 5.31 | 0.0 |  | 5.0 | -30.8% | 30.2 | -8.8% | -4.5% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2021-09-30 | RPRX | ROYALTY PHARMA PLC | 0.16 | general | 5.76 | 0.0 |  | 5.0 | -0.8% | 28.5 | -1.9% | +6.3% |  |
| 2021-12-31 | ATVI | ACTIVISION BLIZZARD INC | 0.3 | general | 8.47 | 0.85 | 是 | 4.9 | +9.9% | 21.9 | -44.3% | - |  |
| 2022-03-31 | ALLY | ALLY FINL INC | 0.11 | bank | 5.31 | 1.0 |  | 4.7 | -12.1% | 4.6 | -25.8% | +37.8% | (c) 价值陷阱(便宜,之后盈利下滑) |
| 2022-03-31 | CE | CELANESE CORP DEL | 0.31 | cyclical | 7.2 | 0.1 |  | 4.7 | -31.8% | 8.5 | -100.0% | +4.1% | (b) 周期顶部 |
| 2022-03-31 | C | CITIGROUP INC | 0.81 | bank | 5.14 | 1.0 |  | 4.7 | +10.9% | 4.4 | -8.8% | +39.6% |  |
| 2022-03-31 | HPQ | HP INC | 1.04 | cyclical | 6.23 | 0.7 |  | 4.7 | -10.7% | 6.1 | -5.9% | -8.0% | (b) 周期顶部 |
| 2022-03-31 | MKL | MARKEL CORP | 0.17 | insurance | 4.5 | 0.61 |  | 4.7 | -6.4% | 7.6 | -1.5% | +8.7% | (e) 数据错误 |
| 2022-03-31 | MCK | MCKESSON CORP | 0.25 | general | 8.0 | 1.0 | 是 | 4.7 | +19.4% |  | +11.4% | +14.6% |  |
| 2022-03-31 | PARA_old2 | PARAMOUNT GLOBAL | 0.72 | general | 4.55 | 0.0 |  | 4.7 | -31.0% | 4.1 | -100.0% | - | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2022-09-30 | JEF | JEFFERIES FINANCIAL GROUP IN | 0.0 | bank | 5.52 | 1.0 |  | 4.2 | -6.3% | 10.1 | +0.5% | +14.3% | (g1) 其他:盈利在增长,但慢于标普500 |
| 2022-09-30 | LPX | LOUISIANA PAC CORP | 0.1 | cyclical | 6.54 | 0.7 |  | 4.2 | -6.6% | 4.0 | -48.2% | +106.1% | (b) 周期顶部 |
| 2022-09-30 | TSM | TAIWAN SEMICONDUCTOR MFG LTD | 1.39 | general | 8.67 |  |  | 4.2 | +31.3% | 0.4 | +19.7% | +40.1% |  |
| 2022-12-31 | NU | NU HLDGS LTD | 0.15 | bank |  |  |  | 3.9 | +17.2% |  | - | - |  |
| 2023-03-31 | COF | CAPITAL ONE FINL CORP | 0.29 | bank | 8.4 | 1.0 | 是 | 3.7 | +2.1% | 5.1 | -37.3% | +102.7% |  |
| 2023-03-31 | DEO | DIAGEO PLC | 0.01 | general | 8.62 |  |  | 3.7 | -29.2% | 29.9 | -12.0% | -13.9% | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2023-03-31 | VTS | VITESSE ENERGY INC | 0.0 | general |  |  |  | 3.7 | -19.4% | 4.4 | +33.1% | - | (d) 盈利没问题,估值没跟上市场 |
| 2023-06-30 | DHI | D R HORTON INC | 0.21 | cyclical | 8.71 | 0.0 |  | 3.4 | -8.8% | 10.0 | -6.7% | +11.4% | (b) 周期顶部 |
| 2023-06-30 | LEN-B | LENNAR CORP | 0.0 | cyclical | 8.1 | 0.11 |  | 3.4 | -24.4% | 9.4 | -23.1% | +5.3% | (b) 周期顶部 |
| 2023-06-30 | NVR | NVR INC | 0.02 | cyclical | 9.0 | 0.04 |  | 3.4 | -19.5% | 15.8 | -2.7% | -5.4% | (b) 周期顶部 |
| 2023-09-30 | BATRK | ATLANTA BRAVES HLDGS INC | 0.0 | general | 2.04 | 0.0 |  | 3.2 | -6.1% |  | - | - | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2023-09-30 | LSXMK | LIBERTY MEDIA CORP DEL | 0.35 | general | 6.85 | 0.97 |  | 3.2 | -13.7% | 9.5 | -5.6% | - | (c) 价值陷阱(便宜,之后盈利下滑) |
| 2023-09-30 | LSXMA | LIBERTY MEDIA CORP DEL | 0.16 | general | 6.85 | 0.97 |  | 3.2 | -13.6% | 9.5 | - | - | (g2) 其他:盈利下滑(不便宜、非周期、非小盘) |
| 2023-09-30 | CB | CHUBB LIMITED | 0.54 | insurance | 8.02 | 0.5 | 是 | 3.2 | +3.1% | 11.3 | +8.6% | +5.3% |  |
| 2024-06-30 | HEI-A | HEICO CORP NEW | 0.07 | general | 7.56 | 0.37 |  | 2.4 | +5.5% | 54.9 | +31.0% | -22.3% |  |
| 2024-06-30 | ULTA | ULTA BEAUTY INC | 0.1 | general | 8.67 | 0.89 | 是 | 2.4 | +12.6% | 15.3 | -0.1% | +37.1% |  |
| 2024-09-30 | DPZ | DOMINOS PIZZA INC | 0.21 | general | 7.78 | 0.55 | 是 | 2.2 | -19.3% | 29.1 | +7.6% | -34.5% | (d) 盈利没问题,估值没跟上市场 |
| 2024-09-30 | POOL | POOL CORP | 0.06 | general | 8.88 | 0.63 | 是 | 2.2 | -32.8% | 25.4 | -4.4% | -24.8% | (c) 价值陷阱(便宜,之后盈利下滑) |
| 2024-12-31 | STZ | CONSTELLATION BRANDS INC | 0.46 | general | 7.6 | 0.67 | 是 | 1.9 | -29.6% |  | -17.2% | +1.9% | (c) 价值陷阱(便宜,之后盈利下滑) |
| 2025-03-31 | LEN | LENNAR CORP | 0.08 | cyclical | 8.1 | 1.0 | 是 | 1.7 | -34.9% | 7.3 | -43.1% | +46.6% | (b) 周期顶部 |
| 2025-03-31 | NUE | NUCOR CORP | 0.27 | cyclical | 8.7 | 1.0 | 是 | 1.7 | +48.3% | 13.8 | -12.5% | +115.5% |  |
| 2025-06-30 | LAMR | LAMAR ADVERTISING CO NEW | 0.06 | general | 7.78 | 0.51 | 是 | 1.4 | +10.1% |  | - | - |  |
| 2025-06-30 | ALLE | ALLEGION PLC | 0.04 | general | 8.95 | 0.67 | 是 | 1.4 | +9.3% |  | - | - |  |


## 表7 归因:入选组合相对 SPY 的差距(买入持有,年化)

每一步是相邻两个基准的差;基准由 floor 宇宙中与每只入选股同规模五分位/同行业/同价值三分位的股票等权构成;各项相加等于入选组合超额。选股项再按亏损原因拆分;噪声 = 个股选股残差标准差/√n。

| 项目 | 1 year / 1999-2011 (survivor-biased) | 1 year / 2012+ | 5 years (hold) / 1999-2011 (survivor-biased) | 5 years (hold) / 2012+ |
|---|---|---|---|---|
| 年数 | 13 | 14 | 13 | 10 |
| 平均只数 | 54 | 74 | 54 | 81 |
| 入选组合超额(买入持有) | +10.9% | -1.5% | +8.4% | -0.9% |
| 对照:各股年化超额的平均(回测口径) | +10.9% | -1.5% | +6.0% | -3.9% |
| 1a 覆盖:宇宙市值加权 - SPY | +1.8% | +0.0% | +1.1% | +0.1% |
| 1b 等权 vs 市值加权 | +9.1% | +1.1% | +5.5% | -1.1% |
| 1c 规模倾斜 | +1.7% | -1.2% | +0.8% | -0.4% |
| 2 行业倾斜 | +1.0% | -0.7% | +0.7% | +0.4% |
| 3 价值风格(便宜 vs 贵) | +0.5% | -0.1% | +0.2% | -0.5% |
| 4+5 选股(评分缺陷 + 运气) | -3.1% | -0.7% | +0.0% | +0.6% |
|   选股噪声(1个标准误) | +5.0% | +3.7% | +1.7% | +1.6% |
|   选股 t 值(跨年) | -1.27 | -0.27 | 0.00 | 0.82 |
|   其中:(a) 长期衰退/被颠覆 | -0.2% | -1.2% | -0.2% | -0.6% |
|   其中:(b) 周期顶部 | -1.6% | -0.3% | -0.4% | -0.4% |
|   其中:(c) 价值陷阱(便宜,之后盈利下滑) | -0.5% | -1.9% | -0.4% | -1.1% |
|   其中:(d) 盈利没问题,估值没跟上市场 | -0.3% | -1.0% | -0.3% | -0.8% |
|   其中:(e) 数据错误 | -0.1% | -0.2% | -0.0% | -0.1% |
|   其中:(f) 小盘/流动性差,个股因素 | -0.7% | -0.3% | -0.2% | -0.3% |
|   其中:(g1) 其他:盈利在增长,但慢于标普500 | -0.6% | -0.3% | -0.4% | -0.5% |
|   其中:(g2) 其他:盈利下滑(不便宜、非周期、非小盘) | -0.2% | -0.1% | -0.1% | -0.2% |
|   其中:非亏损股贡献 | +1.2% | +4.6% | +2.1% | +4.6% |
| 参考:宇宙最小五分位 - 最大五分位 | +14.6% | +7.8% | +7.2% | +2.3% |
| 参考:宇宙最便宜三分位 - 最贵三分位 | +2.8% | -2.7% | +1.2% | -0.5% |


文件:picks_decomposition.csv(每只入选股的拆解与原因)、misses.csv(错过的赢家与关卡)、berkshire_buys.csv、variants*.csv、attribution*.csv、top500_contribution*.csv、picks_by_year.csv。脚本:scripts/picks_postmortem.py。

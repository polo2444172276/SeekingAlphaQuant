# 日本：TSE 治理改革 / 回购 / 交叉持股解除 / 再通胀 + BOJ 正常化与日元套息（slug: japan）
数据截至 2026-12-18 收盘。价格与波动率是我用 Yahoo 周线和月线 adjclose 自己算的，其余数字都附来源。

## 1. 一句话结论 + 标的
治理改革是真正结构性的（ROE 和股东回报在多年里慢慢抬升），但日本指数未来 12 个月的涨跌主要取决于两件周期性的事：全球 AI 资本开支，以及日元。中枢预期约 +10%/年，σ 约 21%，和 SPY 差不多，算不上很好的“结构性动量”故事。
- 主标的：**DXJ**（WisdomTree 日本对冲，偏出口和高股息）。它能拿到约 2.8% 的对冲 carry，也是“改革 + 弱日元”的最纯表达。
- 备选：**EWJ**（MSCI Japan，不对冲），以及 **FXY**（日元多头）。FXY 本身算不上收益来源，更适合当风险对冲工具。

## 2. 现状（2026-12）
| 标的 | 价格 | 1y | 3y | 12-1 动量 | 距 1 年高点 | σ（3 年周线） |
|---|---|---|---|---|---|---|
| EWJ | 88.63 | +10.5% | +49% | +10.6% | -10% | 20.8% |
| DXJ | 58.20 | +22.4% | +110% | +21.4% | -5% | 21.7% |
| FXY | 56.60 | -3.6% | -14% | -2.2% | -6% | 9.4% |
| 日经 225 | 60,482 | +19% | +81% | +16% | -16% | 23% |
| SPY（对照） | | +6.5% | +59% | | | 15.5% |
- **指数**：日经 6 月创出纪录 72,832，12 月 AI 和芯片股遭抛售（Advantest、SoftBank、Kioxia 领跌），跌幅一度超过 20%，进入技术性熊市（[IBTimes](https://www.ibtimes.com.au/japan-nikkei-bear-market-ai-stock-selloff-1878028)、[IBTimes 2027 展望](https://www.ibtimes.com.au/japanese-stocks-nikkei-bear-market-2027-outlook-1880631)）。2026 年 Q2 GDP 环比 -0.2%。TOPIX 我用 1306.T 推算约为 3,850（没有拿到官方收盘数）。
- **估值**：10 月底 TOPIX 远期 P/E 约 16x，MSCI Japan 约 15.6x，历史均值约 15x，属于“略贵”（[The Star/Eastspring](https://www.thestar.com.my/business/business-news/2026/10/31/finding-value-in-japan)）。此后指数又跌了约 10%，现在应该回到均值附近，这一点我没有拿到新数据核实。相对 S&P，折价约 30%。
- **BOJ**：12-18 以 7:2 加息至 **1.5%**（31 年新高），并表示还会继续加息。11 月核心 CPI 2.6%。加息后日元几乎没涨，美元兑日元仍在 161 附近（[stockanalysis/Reuters](https://stockanalysis.com/news/boj-raises-rates-december-2026/)、[SmartScope](https://smartscope.blog/en/blog/bank-japan-raises-policy-rate-around-1-5-2026/)、[investingLive](https://investinglive.com/news/investinglive-asia-pacific-market-news-wrap-japan-raises-rates-to-a-31-year-high/)）。
- **日元**：美元兑日元现在 161.8，过去 5 年日元贬值约 29%。今年夏天日本花了约 970 亿美元干预，7 月底还有 2011 年以来首次美日联合干预，但效果只维持了约 6 周（[investingLive](https://investinglive.com/forex/joint-us-japan-intervention-loses-grip-as-usd-jpy-climbs-back-above-159/)、[BabyPips](https://www.babypips.com/news/headline-japan-us-send-warning-usd-jpy-nears-160-2026-12-04)）。美国 3 个月国库券收益率 4.29%，政策利差仍约 2.8%，套息交易还在。
- **资金流**：截至 11 月底，外资年内净买入 9.99 万亿日元，高于上年同期，但 11 月以后连续几周净卖出（[The Edge](https://theedgemalaysia.com/node/827598)、[Newsquawk](https://www.newsquawk.com/headlines/japanese-stock-investment-by-foreigners-nov28--4684b-prev--5707b)）。EWJ 自身的资金流没有查到。

## 3. 是不是结构性的？
**支持结构性的理由**
- 治理改革在制度上一步步加码。2023 年起 TSE 要求企业“重视资本成本和股价”；2026-07-21 FSA/TSE 定稿新版公司治理准则，把交叉持股相关条款从补充原则升级为原则，并要求董事会按资本成本制定资本政策（[FSA](https://www.fsa.go.jp/en/news/2026/20260721-2.html)、[Harvard CorpGov](https://corpgov.law.harvard.edu/2026/09/29/the-2026-revision-of-japans-corporate-governance-code-toward-sustainable-growth-and-medium-to-long-term-corporate-value-enhancement/)）。
- 回购处在纪录水平：FY2025 预计约 20 万亿日元。2026 年 Sony、Hitachi 各宣布最多 5,000 亿日元回购（[Professional Pensions](https://www.professionalpensions.com/news/4526433/japan-pushes-end-corporate-cash-hoarding-bid-increase-investment)、[fnnews/Yonhap](https://en.fnnews.com/news/202606230930430026)）。交叉持股仍占市值约 10%，FY2024 净解除 6.8 万亿日元，大型金融机构计划到 2030 年继续卖（[JPM AM](https://am.jpmorgan.com/sg/en/asset-management/institutional/investment-strategies/sustainable-investing/sustainable-insights/governance-revolution-in-japan-why-japans-shareholder-return-shift-matters/)）。这部分供给会被回购吸收，相当于每年约 1-2% 的净回购收益率。
- 通缩结束：工资和价格进入正循环，名义 GDP 增长让企业重新有了定价权。

**反方（我认为同样有力）**
- 2026 年日本涨得多，主要靠 AI 和半导体链（Advantest、TEL、SoftBank、电线电缆）。它们其实是美国 AI 资本开支的贝塔，12 月一转向，日本就先进入熊市。Goldman 也说这一判断“取决于全球 AI 支出”。
- 再通胀和 BOJ 受益者（银行、保险）属于典型周期股，按读者自己的经验，一年内大概率均值回归。
- 治理改革带来的是 ROE 从约 8% 慢慢爬向 10%，速度慢，而且大部分已经反映在估值里（P/E 从 12-13x 抬到 15-16x）。它不像 GLP-1 那样带来盈利预期的阶跃式上修。
- 新准则对交叉持股没有给出减持目标和时间表，NBIM 公开批评过这一点（[NBIM](https://www.nbim.no/en/news-and-insights/consultations/2026/japan-fsa-consultation-on-corporate-governance-code/)）。
- 结论：改革提供了一个大约 +1~2%/年的结构性底座，但不足以抵消 AI 和汇率这两个周期因素的波动。

## 4. 未来 12 个月催化剂
- **2027 年 1 月 BOJ 会议**（及之后约每 6-8 周一次，具体日期以 BOJ 日程为准，我没有核实）。BOJ 声明表示会继续加息，下一步（1.75%）的时点我没有找到可靠的市场定价来源，节奏取决于春斗结果。
- **2027 年 3 月中旬 春斗首轮结果**（Rengo）。连续第四年 5%+ 会支持加息和日元。
- **2027 年 5 月上中旬 FY2026 财报季**：回购宣布最集中的窗口（2024 年和 2025 年都在这时创纪录）。
- **2027 年 6 月下旬 股东大会季**：新准则下第一个完整 AGM 季，看交叉持股披露和激进投资者提案。
- **AI 情绪节点**：Nvidia 财报（约 2 月底、5 月底）和美国云厂商资本开支指引，直接影响日本半导体权重股。
- **汇率**：美元兑日元一旦突破 160-162，就有财务省（或美日联合）干预风险，随时可能发生。Fed 降息会压缩利差，可能引发套息平仓（参照 2024 年 8 月）。

## 5. 风险
1. **AI 资本开支降温**，日本半导体链继续下跌：这是熊市情景的主因。
2. **套息交易平仓**：日元短期急升 8-10%（参照 2024 年 8 月套息平仓，幅度凭记忆，未核实）。对冲的 DXJ 受伤最重，EWJ 被日元升值部分抵消。
3. **日元和日本国债危机**：财政扩张加上 BOJ 落后于通胀曲线，日元贬到 170+、JGB 收益率飙升。这对 DXJ 和出口股影响中性甚至偏利好，对 EWJ（美元计价）不利，对 FXY 是重创。
4. **经济本身走弱**：Q2 GDP 已经负增长，加息过快可能压制内需。

## 6. 景气度信号
| 信号 | 频率 | 来源 |
|---|---|---|
| TOPIX 远期 EPS 修正、远期 P/E | 周 | Nomura / I/B/E/S、JPX |
| 回购宣布金额（累计、同比） | 月；5 月和 11 月是高峰 | JPX 适时披露、Nikkei |
| 交叉持股减持（银行和保险） | 半年 | 各公司决算资料 |
| 外资净买卖 | 周四 | MOF/JPX「投資部門別売買状況」 |
| 美元兑日元、美日 2 年利差、CFTC 日元投机净头寸 | 日 / 周 | Yahoo、FRED、CFTC COT |
| BOJ 利率和 OIS 隐含路径、核心 CPI | 会议 / 月 | BOJ、总务省 |
| 春斗涨薪率 | 3-7 月 | Rengo |
| 半导体设备订单（SEAJ） | 月 | SEAJ |

## 7. 数字（统一方法）
**σ**（3 年周对数收益年化）：EWJ 20.8%，DXJ 21.7%，FXY 9.4%。3 年周收益相关系数：EWJ-FXY +0.21，**DXJ-FXY -0.45**，EWJ-DXJ 0.74。

**本地（日元计价）股票总回报的拆解**
- (a) 卖方目标（TOPIX 以 3,850 估）：Goldman 4,500（+17%，[investingLive](https://investinglive.com/stocks/goldman-sees-topix-up-20-to-4-500-and-names-five-themes-for-japanese-stocks-in-2027/)）；MS 4,800（+25%，MS 自己给的总回报是 24.4%，[Tiger](https://www.itiger.com/news/1131889146)）；Nomura 2027 年末 4,400（+14%，[Tiger](https://www.itiger.com/news/1108761893)，这家的版本前后不一致）；Reuters 11 月调查日经 2027 年末中位数 67,500（+12%，搜索摘要转引，原文 URL 未取得）。四家平均价格涨幅 +17%，加约 2.3% 股息约为 +19%。卖方目标历史上普遍偏乐观，我减去约 6pp，得到 **≈13%**。
- (b) carry + 估值：股息约 2.3%，净回购约 1.5%，EPS 增长约 5%（Goldman 预测 FY27 +9%，我打了折），P/E 假设不变，得到 **≈9%**。
- (c) 历史基准率：EWJ 自 2013 年起美元年化对数收益 7.5%，期间日元年均贬值约 4.6%，折成本地口径约 12%；1996 年起 EWJ 在 12-1 动量 >8% 后，未来 12 个月美元回报均值只有 3.7%（n=140，34% 为负）；DXJ 同条件下 12.9%（22% 为负）。综合取 **≈9%**。
- 三种方法平均：**本地股票总回报约 10%**，方法间离散度约 2.3pp。

**汇率**：机构对 2027 年末美元兑日元的预测为 ING 152、Westpac 154、JPM 164（这个预测较旧），平均隐含日元升值约 3.4%。再与随机游走（0%）和 2013 年以来日元年均贬值 4.6% 的经验混合，取**日元兑美元 +2%**，SE 约 4%。

**汇率怎么影响三只 ETF**
- EWJ 回报 ≈ 本地回报 + 日元兑美元变化 - 费用。DXJ 回报 ≈ 本地回报 + 美日短端利差（约 2.8%）- 费用。所以两者之差 ≈ 日元实际涨幅 - 2.8%。
- 只要日元一年内涨不到 2.8%，对冲就更划算。这正是远期汇率已经计入的升值幅度。
- 但日元是避险货币：风险事件里日元升、股票跌。所以过去 3 年 EWJ 的 σ 反而比 DXJ 低（20.8% 对 21.7%）。对冲多拿约 2.8% carry，代价是放弃这个崩盘保险，同时 DXJ 偏出口股，对日元升值的敏感度更高（对 FXY 的贝塔约 -1）。
- FXY 只持有日元存款，几乎不拿利息，所以相对美元现金每年约亏 2.8% carry。它只有在日元升值明显超过远期隐含的约 2.8% 时才跑赢现金。

| | EWJ（不对冲） | DXJ（对冲，主标的） | FXY（日元） |
|---|---|---|---|
| E[R] 12m | **+10.5%**（10 + 2 - 0.5） | **+10%**（10 + 2.8 - 0.5，再因出口偏向对日元升值约 -2） | **+1.5~2%**（日元 +2%，减 0.4% 费用；相对美元现金约 -2.5%） |
| SE of E[R] | 约 5.5%（方法离散度 2.3、汇率 4、长期均值 SE 3.7 合成） | 约 5%（长期均值 SE 4.3，方法离散度 2.3） | 约 4%（机构预测离散度；长期均值 SE 2.2–2.4%） |
| σ | 20.8% | 21.7% | 9.4% |
| P(R<0)（正态近似） | 约 31% | 约 32% | 约 43% |
| E[R]/σ | **0.50** | **0.46** | **0.18** |

**情景表**
| 情景 | 概率 | EWJ | DXJ | FXY |
|---|---|---|---|---|
| 牛：AI 资本开支再加速，回购和改革超预期，美元兑日元约 150 | 25% | +30% | +28% | +5% |
| 基准：TOPIX 本地 +8~10%，美元兑日元 155-162 | 45% | +13% | +12% | 0% |
| 熊 A：AI 退潮或衰退，套息平仓，美元兑日元约 145 | 20% | -12% | -20% | +9% |
| 熊 B：日元和 JGB 危机，美元兑日元 170+ | 10% | -10% | +5% | -8% |
| 加权 | | ≈ +10% | ≈ +9% | ≈ +2% |

**怎么解读**
- 日本的 E[R]/σ 约 0.5，和 SPY 的长期水平差不多。改革带来的那 1~2pp 结构性 alpha，和 AI、汇率带来的约 21% 波动相比偏小。
- 想做“改革”主题，与其买整个指数，不如挑回购和 ROE 改善明显的个股，或者用 DXJ 先拿到 carry。
- 想对冲 AI 或套息平仓的尾部风险，用 EWJ（或 EWJ 加少量 FXY）会好一些，因为日元在崩盘时是天然的保险。

**无法确认的数字**：TOPIX 精确收盘（我用 1306.T 推算）；当前 TOPIX 远期 P/E（只有 10 月的约 16x）；2027 年 BOJ 会议的具体日期；EWJ 和 DXJ 的资金流；Nomura 最新目标（各来源说法不一）。

# 美国电力与电网升级（slug: power_grid）— 截至 2026-12-19

## 1. 一句话结论 + 标的
需求端（公用事业资本开支、变压器和燃气轮机的订单积压）大概率比 AI capex 周期更持久。但 **GRID 的股价并没有和 AI 脱钩**：过去 52 周 GRID 与 VRT 的周收益相关系数是 0.72，与 SPY 是 0.79。所以这是一个"中性偏好、和大盘差不多"的故事，不是 AI/GLP-1 那种强结构性 alpha。**12 个月 E[R] ≈ +10%，SE ≈ 5%，σ ≈ 20%。**
- 主标的：**GRID**（First Trust 智能电网 ETF，规模约 107 亿美元，费率 0.56%）
- 防御版：**XLU**（受监管公用事业，与 AI 情绪的相关性低）
- 用来观察行情的个股：GEV（燃气轮机）、ETN、PWR、VRT（VRT 是纯数据中心标的，用来对照）

## 2. 现状（周线复权价，截至 2026-12-18，自己计算）
| | 1年 | 3年 | 12-1 动量 | 距52周高点 | 3年σ |
|---|---|---|---|---|---|
| GRID | +3.6% | +56.5% | -0.1% | -18.7% | 20.4% |
| XLU | +2.5% | +47.0% | +4.4% | -8.1% | 15.5% |
| GEV | +23.5% | n/a | +11.1% | -28.8% | 47.5% |
| ETN | +5.3% | +44.4% | +2.3% | -25.5% | 31.7% |
| PWR | +52.2% | +205.8% | +34.3% | -14.5% | 38.2% |
| VRT | +14.6% | +300.9% | +6.8% | -48.2% | 62.4% |
| STRL / POWL | +0.1% / +47.1% | — | — | -64.1% / -46.0% | ~68% |
| SPY | +6.5% | +58.6% | +6.3% | -6.3% | 15.5% |

- 自 2026 年 9 月以来的最大回撤：GRID -12.9%，VRT -25.3%，XLU 只有 -3.2%，SPY -6.3%。GRID 受到了 AI capex 抛售的波及，但跌幅只有纯数据中心标的的一半左右。
- 回归（近 52 周周收益）：GRID = 0.85×SPY + 0.16×VRT，R² 0.76；XLU 对 SPY 的系数 -0.08、对 VRT 0.12，R² 0.15。**结论：从股价看，GRID 本质上是高 beta 的工业股，XLU 才是和 AI 脱钩的工具。**
- 估值：GRID 的 P/E 26.8、P/B 4.07（First Trust，截至 2026-10-30）。没找到它的历史 P/E 序列，只能定性地说偏贵。前五大持仓：PWR 9.1%、JCI 8.8%、ABB 7.5%、ETN 7.2%、Schneider 6.6%（12/15）。[ftportfolios](https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=GRID)
- 9 月以后的触发事件：12/4 OpenAI 发出收入增长警告，加上 Nvidia CEO 在参议院的证词，VRT 当天跌 6.8%、一周跌 12%；BMO 和 Jefferies 下调了 VRT 目标价。DWS 的 Bianco 认为 capex 会在 2027 年继续增长，可能延续到 2028 年，"之后进入平台期"。[TIKR](https://www.tikr.com/blog/vertiv-sinks-12-in-a-week-on-ai-spending-fears-is-a-capex-plateau-already-in-the-price)，[Trefis](https://www.trefis.com/articles/631850/what-triggered-the-move-in-vertiv-stock/2026-12-07)
- 无法确认：2026 年下半年 GRID 的资金流数据；EEI 的 2027 年资本开支数字。

## 3. 为什么是结构性的（正反两面）
**支持结构性的论据**
- 公用事业资本开支是受监管的、进入费率基数（rate base）的多年计划，不按季度变动。EEI 口径：2025 年 2041 亿美元，2026 年约 2388 亿美元（创纪录）。S&P RRA 预计 2026 年 2591 亿、2027 年 2756 亿、2028 年 2769 亿美元，2026-30 年合计 1.295 万亿美元。[UtilityDive](https://www.utilitydive.com/news/investor-owned-utilities-spending-more-than-ever-eei/802315/)，[S&P](https://www.spglobal.com/market-intelligence/en/news-insights/research/2026/04/surging-energy-demand-puts-us-utility-capex-forecast-near-1-3t-in-2026-30)。Morningstar 预计行业资本开支 2026 年 +17%、2027 年 +10%。[Morningstar](https://www.morningstar.com/business/insights/blog/us-utilities-sector-outlook-the-next-tech-boom)
- 需求驱动不只有 AI：电网老化需要更换、制造业回流、电气化都在推高需求。EIA 预测 2027 年工业用电销售 +3.4%（过去二十年基本持平）。[InvestmentNews](https://investmentnews.com/equities/electricity-in-2027/269444)
- 供给瓶颈是硬约束：变压器交期最长约 3 年（五年前是 4-6 周），扩产要到 2027 年以后才落地。这让订单积压和定价权能延续多年。[Foley 2026/09](https://www.foley.com/insights/publications/2026/09/the-grids-bottleneck-isnt-just-money-its-materials/)，[IEEE Spectrum](https://spectrum.ieee.org/transformer-shortage)
- 燃气轮机：GEV 的燃气设备订单积压加产能预留协议在 Q3 从 116 GW 增至 122 GW，CEO 预计 2027 年底至少 150 GW、总订单积压至少 2500 亿美元（这是二手报道，不是公司正式指引）。[FourWeekMBA](https://fourweekmba.com/ai-ge-vernova-ceo-sees-backlog-of-at-least-250b-in-2027-27/)
- PJM 2028/29 年容量拍卖第三次以价格上限 325 美元/MW-日出清，比可靠性要求少约 6.8 GW，说明供给确实短缺。[PJM](https://insidelines.pjm.com/pjm-capacity-auction-procures-138318-mw-of-generation-resources-as-work-continues-to-address-growing-electricity-demand/)

**反对的论据（GRID 作为股票并不纯）**
- 增量负荷预测的大头仍然来自数据中心。如果 2027 年后 hyperscaler 和 neocloud 的 capex 进入平台期，发电、输电项目和 ETN/VRT 的数据中心订单都会被下修。股价已经证明会被一起抛售（β_VRT 0.16，β_SPY 0.85）。
- 产能预留协议可以推迟，订单积压不等于收入。
- 可负担性和监管阻力：电价上涨，监管要求大负荷用户承担成本，可能压缩公用事业的资本开支计划（RBC 2027 年展望也提到了这一点）。[RBC](https://www.rbccm.com/en/insights/2026/12/2027-outlook-global-power-utilities-and-infrastructure)
- 估值已经计入多年的增长（P/E 约 27），而 12-1 动量为零：按读者自己的框架，现在没有动量信号。

**判断**：需求本身是结构性的，大约 60-70% 可以和 AI capex 分开（电网更换、配电、受监管的 T&D 投资）。但 GRID 的定价是"工业股 + AI 情绪"。想要真正分开的敞口应该用 XLU 或 T&D 比重高的受监管公用事业，代价是更低的预期收益。

## 4. 未来 12 个月催化剂
- 已过：12/15 PJM 2029/30 年容量拍卖投标截止，结果预计在 12 月底或 1 月公布（未确认具体日期）。
- 2027 年 1 月下旬到 2 月：GEV、ETN、PWR、VRT 公布 Q4 业绩和 2027 年指引（VRT 在 2 月）；**hyperscaler 的 2027 年 capex 指引**（1 月底到 2 月初），这是最大的单一变量。
- 2027 年 2-3 月：EEI 年度资本开支调查；各家公用事业在 Q4 电话会上更新五年资本开支计划（通常是上调）。
- FERC 大负荷并网改革：RTO 已在 2026-08-17 提交对 show-cause 命令的回应，后续的规则制定或命令时间未定。[FERC](https://ferc.gov/news-events/news/ferc-act-large-load-interconnection-docket-june-2026)
- 2027 年夏季：PJM 下一轮拍卖、夏季负荷高峰和可靠性事件；Siemens Energy 等新增的美国变压器产能在 2027 年投产，这是供给端的利空。
- 宏观：利率路径，公用事业对利率敏感。

## 5. 风险 / 什么会打破故事
1) 2027 年 hyperscaler capex 指引持平或下调，或者 neocloud 融资链断裂（CoreWeave 一类），GRID 可能再跌 15-25%。2) 监管对电价的反弹导致资本开支计划被削减或 ROE 被下调。3) 变压器和燃气轮机产能放量后定价权回落（2028 年以后的风险，2027 年就会开始被定价）。4) 长端利率上行。5) 关税和铜价推高成本、压缩利润率。

## 6. 景气度信号
| 信号 | 频率 | 来源 |
|---|---|---|
| hyperscaler capex 合计（MSFT/GOOGL/AMZN/META/ORCL） | 季度 | 10-Q 和业绩会 |
| GEV 燃气订单积压 + 产能预留（GW）、ETN/HUBB 订单与 book-to-bill | 季度 | 公司 IR |
| EEI / S&P RRA 公用事业资本开支预测 | 年度 / 半年 | eei.org，S&P |
| 美国变压器 PPI（WPU117408）、开关设备 PPI | 月度 | FRED / BLS |
| EIA STEO 用电量预测、商业 + 工业零售电量 | 月度 | eia.gov |
| PJM 容量价格、ERCOT 大负荷并网排队 | 年度 / 月度 | pjm.com，ercot.com |
| 各州 PUC 费率案和授予的 ROE | 不定期 | RRA，州 PUC |

## 7. 数字（统一方法）
- **σ（GRID，近 3 年周对数收益年化）= 20.4%**（XLU 15.5%）
- **E[R] 12m 各分量**
  - (a) 分析师：FMP 一致目标价相对现价的上行空间：PWR +20%、JCI +25%、ETN +49%、GEV +41%、HUBB +29%、NVT +68%、VRT +83%；按 GRID 前几大持仓加权约 +30%。目标价在 12 月抛售后明显滞后（ABB 的数据已失效），而且历史上卖方目标价普遍高估约一半，**打折后取 +15%**。
  - (b) carry + 估值：股息率约 1%，加持仓 EPS 增速约 12%，减去 P/E 27 的轻度估值回落约 4%，**≈ +9%**。
  - (c) 历史基准率：GRID 2009 年至今年化 CAGR 11.0%（对数均值 10.4%）。12-1 动量处于 ±10% 区间时，未来 12 个月均值 15.8%、中位数 18.1%、上涨概率 76%（n=51 个重叠月份，自相关严重）。**保守取 +11%**。
  - **中枢 E[R] ≈ (15 + 9 + 11)/3 ≈ +11%，取 +10%**（因为 GRID 对 AI 情绪的 beta 偏高，向下微调）。
- **SE of E[R] ≈ 5%**：取以下两者中较大的。三种方法离散度的标准差 3.0%，除以 √3 约为 1.8%；长期均值标准误 = σ/√17年 = 20.2%/4.1 ≈ 4.9%。
- **P(R<0)** ≈ Φ(-10/√(20.4²+5²)) = Φ(-0.48) ≈ **32%**
- **E[R]/σ ≈ 0.49**（XLU 对照：E[R] 约 7-8%，σ 15.5%，比值约 0.5，相近）

| 情景 | 概率 | GRID 12m | 描述 |
|---|---|---|---|
| 牛 | 25% | +30% | hyperscaler 2027 capex 继续上调，公用事业五年计划再次上修，GEV/ETN 订单超预期 |
| 基准 | 50% | +10% | capex 增速放缓但不下降，电网和 T&D 投资稳定，估值不变 |
| 熊 | 25% | -15% | AI capex 平台期或下调，加上监管和电价反弹，股价按工业股 beta 下杀 |
| 加权 | | ≈ +9% | |

**给量化读者的一句话**：需求端的"结构性"是真的（资本开支已经锁定到 2028-30 年，供给瓶颈持续到 2027 年以后），但 GRID 的价格对 AI 情绪的敏感度不低，当前动量为零、估值不便宜。它更像一个 E[R]/σ ≈ 0.5、和 SPY 相当的 beta 敞口，**不属于读者偏好的"结构性动量"模式**。如果 2027 年 1-2 月 hyperscaler 指引稳住、GRID 重新出现正的 12-1 动量，可以再上调判断。

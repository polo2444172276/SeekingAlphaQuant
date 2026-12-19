# 反向 DCF：市场价格里有哪些“离谱假设”？（数据截至 2026-12-19）

## 1. 方法与注意事项

- **样本**：当前 S&P 500 成分股（Supabase `index_membership`，503 只），加上 2025–2026 年的 SA Alpha Picks / Steven Cress Top 10，共 551 只。其中 80 只银行、保险、券商、REIT 和放贷类公司不做 FCF-DCF，另外放进 `financials_pb_roe.csv` 看 P/B 和 ROE；3 只 EV≤0；CTVA 刚完成分拆，价格是分拆后的、财报还是分拆前的，按伪信号剔除。最后 421 只能解出 g\*。
- **数据**：FMP `/stable/` 接口，包括 profile（市值、beta、价格）、近 7 年年度利润表和现金流、近 5 个季度报表（算 TTM）、最新资产负债表、analyst-estimates（未来 2–3 个财年的收入一致预期）。原始响应缓存在 `implied/raw/`。10 年期美债 4.98%（FMP treasury-rates，2026-12-18）。
- **模型**：
  - EV = 市值 + 总债务 − 现金及短投。
  - FCF 率 = (CFO − capex)/收入。“正常化”取近 5 年中位数，另报 TTM。
  - 折现率 = 4.98% + β×5%，下限 7%。永续增长 2.5%，显式期 10 年。
  - **A 法**：解出让 PV = EV 的 10 年恒定收入 CAGR g\*。
  - **B 法**：前 3 年收入取一致预期，再解出之后的隐含增速，或隐含稳态利润率。
  - **稳健性检验**：①统一用 10% 折现率（`g_star_r10`，`B_g_after_r10`）；②“owner FCF”：用 min(capex, D&A) 当维持性 capex（`g_star_owner`）；③扣除 SBC 后的 FCF（`g_star_sbc`）。
- **基准率**：网络环境拿不到 Mauboussin《Base Rate Book》的 PDF 原表（josephnoko.com、arxiv.org 等域名被拦，需要在会话网络设置里放行）。我用二手引用里的几个锚点，按规模分组拟合了一个正态近似，用的是 10 年实际收入 CAGR：
  - 全样本 10 年 CAGR 中位数约 4.7%，约 4% 的公司做到年化 ≥20%；
  - 起始收入 <3.25 亿美元的公司中，18.1% 做到 >20%；
  - 起始收入 500 亿美元以上的公司，没有一家做到 20%；
  - 1000 亿美元以上的公司，没有一家能连续 10 年保持十几个百分点的增速；
  - 特斯拉体量的参照组均值 <3%，标准差 <8%。

  我先把 g\* 扣掉 2.5% 通胀换成实际增速，再算百分位。**这是近似，只能看量级，不能当精确百分位。**
- **主要缺陷**：
  1. β 法折现率对高 β 股惩罚很重（MU 17.3%，SNDK 33%）。用公司自己的 WACC，高 β 股的 g\* 会被抬高，这也是 10% 统一折现率那一栏存在的原因。
  2. 处在重资本扩张期的公司（AMZN、公用事业、电力、邮轮、航空），正常化 FCF 被压低，g\* 会虚高。
  3. 重 SBC 的软件公司 FCF 被高估。
  4. 预收款会抬高 FCF，例如 GEV 的燃机订金。
  5. 健康险（CNC、UNH）的现金流里含浮存金，不可靠。

  所以模型的**机械旗标**只用来初筛。粗筛结果：OPTIMISTIC 76 只，PESSIMISTIC 68 只。下面只列人工核查后还站得住的。

## 2. 结论表

### 2a. 做多候选（价格隐含的悲观假设过头）

| 代码 | 价格隐含的假设（白话） | 对照 | 是否离谱 | 12 个月催化剂 | 信心 |
|---|---|---|---|---|---|
| **ADBE** | 38% FCF 率不变时，**10 年收入每年 −2.3%**（统一 10% 折现率下 −5.3%）；或者 FY2029 之后每年 −7%（10% 折现率下 −12%）。EV/TTM FCF 7.9 倍 | 公司指引 FY27 收入 279–281 亿美元，剔除第 53 周后增长约 3%；ARR 增长约 3%；远期 P/E 7.8 倍，5 年均值 22.6 倍 [1] | **部分离谱**。增长确实放缓到个位数，freemium 转型也在拖累，但“永久性负增长”还要叠加回购；扣 SBC 后的 g\* 也只有 +1.2% | FY27 前两个季度 ARR 是否企稳；AI-first 收入能否过 8.5 亿美元 [1] | 中 |
| **INTU** | **10 年收入每年 −1.2%**（10% 折现率下 −1.0%）；FY2029 之后每年 −6% | 一致预期 +7.6%/年，过去 5 年 +17%/年；股价较高点 −63%，下跌源于 AI agent 颠覆恐慌，但财报暂时没有受损 [2] | **偏离谱**。报税和中小企业财务有监管和数据护城河；不过 TurboTax 指引下调、裁员 17%，说明风险是真的 [2] | 2027 报税季（2–4 月）的 TurboTax 数据 | 中 |
| **EXPE** | 10 年收入每年 −2.3%（10% 折现率下 −5.4%）；EV/FCF 7.1 倍 | 一致预期 +8%，过去 5 年 +23% | 中性偏悲观。AI 绕开 OTA 直接订票是真实的长期风险 [2] | 与 AI 平台的分销合作数据、B2B 增速 | 中低 |
| **PYPL** | 10 年收入每年 −3.4%（10% 折现率下 −5.6%） | 一致预期 +4%；但品牌结账支付量 Q3 只增长 1% [3] | **不太离谱**，价值陷阱风险高 | 新 CEO Lores 的中期目标能否兑现、Venmo 变现 [3] | 中低 |
| **NVDA**（AI 核心） | 用公司 WACC 16.6% 看很合理；**用 10% 折现率，在 FY2028 一致预期 7270 亿美元之后，收入基本零增长**（TTM 利润率下 +0.2%/年，正常化利润率下 −1.2%/年） | 一致预期 FY27/28/29 分别为 4235 亿、7268 亿、9306 亿美元（FMP）；超大云厂商 2027 年 capex 约 +30%（Morningstar 估约 1.2 万亿美元），JPM 估 1.4 万亿美元 [4][5] | **不算离谱**。一致预期 FY28 +72%，明显快于云厂商 capex 的 +30%，一致预期本身就偏乐观。另外有治理折价：董事会在调查 Huang，10-Q 延迟提交，并披露了内控重大缺陷 [6] | 延迟的 10-Q 和调查结论；2027 年 1–2 月云厂商的 capex 指引 | 中低 |
| **MU**（周期性高点） | 按 TTM 62.7% 的 FCF 率，**FY2028 之后收入每年 −10%（公司 WACC）到 −22%（10% 折现率）**，相当于 AI 内存繁荣完全退潮；按 40% 的利润率，10 年收入零增长 | 毛利率约 86%；Q1 FY27 指引 615 亿美元 [7]；P/E <4 倍，为 2005 年以来最低 [8] | **不离谱，正是我们之前发现的“看起来便宜的周期高点”陷阱**（LPG/GCT/PSIX/ANF 就是这样）。2023 年 MU 收入一年下降约 50%（FMP）。不过隐含的跌幅持续时间比历次下行周期都长，有逆向价值 | DRAM/NAND 合约价拐点（市场预计 NAND 约 6 个月、DRAM 约 12 个月见顶 [8]）；HBM 2027 年合约已锁定涨价 [7] | 低（仓位要小） |

站不住的“伪便宜”：
- **TTD**：扣 SBC 后的 g\* 是 +24%，不便宜。
- **CNC/UNH/CI/ELV**：健康险的现金流里含浮存金，2027 年 MA 费率最终上调 2.48% [9]。
- **CF/APA/OXY/EOG**：资源股的 g\*<0 本来就符合资源枯竭的特点，加上折现率被压在 7% 下限。
- **LULU**：美洲区同店 −19%，CEO 说 2027 年是“重置年” [10]，品牌衰退可能真实存在。
- **SNDK**：β=5.6，折现率失真；按 10% 折现率，2028 年后要每年 −37%，这是纯周期定价，不适合基本面做多。

### 2b. 做空/回避候选（价格隐含的乐观假设离谱）

| 代码 | 价格隐含的假设（白话） | 基准率 | 是否离谱 | 催化剂 | 信心 |
|---|---|---|---|---|---|
| **TSLA** | 按历史 FCF 率 6.6%，**10 年收入每年 +51%**（10% 折现率下 +42%）；即使给 20% 的 FCF 率，也要在 10 年内从 1036 亿美元涨到 1.0–1.9 万亿美元（10–18 倍）。EV/TTM FCF 462 倍 | 起始规模 >1000 亿美元的公司里，从没有人连续 10 年保持十几个百分点的增速，近似百分位约 100% | **离谱**。汽车业务仍占收入 70% 以上，交付量连续三年下滑；Morningstar 合理价 300 美元 [11] | Robotaxi 扩张进度、Optimus 量产、2027 年交付量 | 高（判断离谱）/ 中低（时点） |
| **PLTR** | 按 45% 的 FCF 率，**10 年收入 CAGR 35–43%**，要从 73 亿美元涨到 1440–2520 亿美元（20–35 倍）。B 法：即使前 3 年兑现 +63%/年的一致预期，之后 7 年仍要每年 +41–53%。扣 SBC 后的 g\* 为 67% | 约 100% 百分位 | **离谱**。2026 年指引增长 82%，确实强劲 [12]，但 10 年复利要求远超基准率 | 2027 年 2 月的全年指引；美国商业业务增速放缓 | 中高 |
| **MRNA** | EV 964 亿美元，FCF 为负。要靠第 10 年约 **120–130 亿美元的 FCF**（从 −15 亿美元线性爬升）才能撑起来 | Morningstar 把 intismeran 2035 年**总**销售额上调到 168 亿美元，与 Merck **50/50** 分成，Moderna 合理价 163 美元；Guggenheim 认为黑色素瘤适应症约 20 亿美元以上 [13]。现价 240.76 美元 | **离谱**，典型的“一次三期成功外推成又一个 Keytruda”。需要牛市情景之外再加上多个适应症全部成功 | 2027 年上半年监管申报/上市进度、详细 HR 数据、肺癌等适应症 [13] | 中高 |
| **CRWD** | 30% FCF 率下 10 年 CAGR 36–38%（收入从 57 亿涨到 1220–1430 亿美元）；扣 SBC 后的 FCF 率只有 6.6%，g\*_sbc 为 62% | 约 100% | **离谱**。ARR 增长 24% [14]；Morningstar 给 2 星，认为高估 [14] | 净新增 ARR 增速；网络安全支出整合 | 中 |
| **PANW** | 38% FCF 率下 10 年 CAGR 27%；扣 SBC 后 g\* 为 34%；EV/FCF 94 倍 | 99.7% | 偏离谱（收购 CyberArk 让 TTM 数据失真，需要复核） | 整合进度、平台化带来的账单增速 | 中低 |
| **WMT / COST** | WMT：按 2% FCF 率，在 7.5% 折现率下 10 年 CAGR 18%（owner FCF 口径 11%）；COST：18%（owner 口径 15%）。对照一致预期 4.8%/8%，历史 5%/9% | 99.6% | **偏离谱**。WMT 静态 P/E 51 倍，13 年中位数 32 倍 [15]，靠防御属性和 AI 叙事撑估值。但 capex 偏重会压低 FCF，owner 口径下没那么极端 | 没有硬催化剂；估值回归的速度取决于大盘风格 | 中低 |

站不住的“伪昂贵”：
- **AMZN、VST、NRG、CEG、公用事业**：都处在资本开支高峰。CEG 还刚并入 Calpine。给到 20% 的 FCF 率后，VST/CEG 只隐含 5–8% 的增长。
- **GEV**：正常化口径隐含 49%，TTM 口径下却**是负的**。原因是燃机订单的 20–25% 订金和营运资本流入把 FCF 抬高了（2026 年 FCF 指引 115–125 亿美元）[16]，两头都是伪信号。
- **LLY**：在 7.2% 折现率、30% 利润率下只要 13% CAGR，不离谱。
- **AXON**：25% 利润率下要 18–24%，低于一致预期的 28%。

## 3. AI 资本开支链：价格隐含 capex 回落吗？

完整结果见 `ai_capex_implied.csv`。口径：收入取一致预期到约 2028 年，之后解出隐含的恒定增速 d；利润率用 TTM；括号内是公司自身 WACC 下的结果。

| 板块 | 2028 年后隐含的年增速 d（10% 折现率） | 解读 |
|---|---|---|
| 内存：MU / SNDK | **−22% / −37%**（−10% / −2%） | 定价为**繁荣全面逆转**，是唯一按“capex 断崖”定价的板块 |
| NVDA / AVGO | **0% / +6%**（+14% / +12%） | 按“2028 年后增长停滞”定价，但不是崩塌 |
| 存储硬盘：WDC / STX | +6% / +7%（+21%） | 温和 |
| 光模块、网络、定制芯片：LITE / CRDO / CIEN / ANET / MRVL / AMD | **+7% ~ +31%**，AMD +29%，LITE +31% | **仍按高增长定价** |
| 电气、建筑：VRT / ETN / PWR / FIX / STRL / POWL | VRT +6%，ETN +20%，PWR +15%，FIX +1%，STRL +6%，POWL −6% | 分化。POWL、FIX 的 TTM 利润率处在高点 |
| 云厂商（正常化 FCF）：MSFT / GOOGL / META | +15% / +14% / +9% | 合理 |

**结论**：在 2026 年末这轮 AI 基建下跌之后，市场**没有**整体按“2028 年 capex 归零”定价。它在区别对待：
- **重罚**有周期史的内存（毛利率 86%，再叠加 NAND 供给每年增长 30% 以上的担忧 [8]），以及有治理问题的 NVDA；
- **仍在给**光模块、网络、AMD 和部分电气设备定 20–30%/年的长期增长。

云厂商自己的口径是：Amazon 说 2027 年“明显更多”，Alphabet 说“显著增加”，Meta 还在编制预算；Morningstar 预计 2027 年 capex 约 +30%，而 2025 年是 +82%、2026 年是 +87% [4][5]。**增速放缓已经几乎确定，但离“回落”还远。**

真正的不对称：
- 如果 2027 年 capex 只是减速：内存和 NVDA 价格里的悲观就过头了。
- 如果 2028 年 capex 真的下降：最脆弱的是仍按 +20–30% 定价的光模块、网络（LITE、CRDO、AMD），而不是已经被打折的 MU、NVDA。

## 4. 总体评价

- 模型旗标中真正“离谱”的不多。最可靠的空头信号是**大体量且要求 10 年 30%+ 复利**的公司：TSLA、PLTR、CRWD，以及 MRNA 这类单一事件定价。最可靠的多头信号是**利润率稳定、没有处在周期高点，但价格隐含永久负增长**的 AI 颠覆恐慌股：ADBE、INTU。EXPE、PYPL 次之。
- 内存是“便宜在峰值”的教科书案例，需要警惕，不宜当作价值股做多。
- 所有结论都对折现率很敏感。10% 统一折现率与 β 法的差异见 CSV 中的 `g_star_r10` / `B_g_after_r10`。

## 来源

- [1] Adobe FY27 指引与估值：https://stockanalysis.com/news/adbe-q4-fy2026-earnings-weak-outlook/ ；https://www.morningstar.com/stocks/adobe-earnings-lowering-fair-value-estimate-freemium-transition-takes-toll-2027-guidance ；https://fourweekmba.com/ai-adobe-guides-fy27-arr-growth-to-3-down-from-9-5-in-fy26/
- [2] Intuit、OTA 的 AI 恐慌：https://www.nasdaq.com/articles/intuit-drops-63-are-software-stocks-deep-value-or-trap ；https://www.aol.com/finance/intuit-stock-crushed-much-further-051800428.html ；https://finviz.com/news/319070/ai-hits-online-travel-stocks-but-wall-street-still-sees-50-upside
- [3] PayPal：https://www.tikr.com/blog/we-dont-need-branded-checkout-to-go-back-to-the-growth-that-we-have-says-paypals-ceo
- [4] 云厂商 2027 年 capex：https://www.morningstar.com/markets/ai-investment-nearly-doubled-this-year-investors-are-bracing-slowdown-2027 ；https://finance.yahoo.com/technology/ai/articles/amzn-googl-nvda-mu-focus-085729992.html
- [5] JPM 1.4 万亿美元：https://finance.yahoo.com/markets/stocks/articles/opinion-hyperscaler-capex-reach-1-155342431.html
- [6] NVDA 10-Q 延迟与内控缺陷：https://thenextweb.com/news/nvidia-material-weaknesses-10-q-delay-puri-board-investigation ；https://stockanalysis.com/news/nvidia-delays-10-q-material-weaknesses
- [7] Micron 指引、HBM：https://cryptobriefing.com/micron-guides-61-5-billion-q1-revenue/ ；https://finviz.com/news/397277/micron-technology-inc-reports-record-fiscal-fourth-quarter-and-full-year-2026-results
- [8] 内存板块下跌原因、P/E、NAND 供给：https://technologies.org/why-memory-stocks-are-falling-december-7-2026/ ；https://www.advisorperspectives.com/articles/2026/12/01/memory-selloff-investors-markets-high-flyers ；https://tradingkey.com/analysis/stocks/us-stocks/262354465-stock-ai-micron-skhy-sndk-stx-wdc-nand-hbm-tradingkey
- [9] MA 2027 年费率：https://www.nasdaq.com/articles/unitedhealth-jumps-cms-ma-rate-boost-how-position-now
- [10] Lululemon：https://www.tikr.com/blog/lululemon-is-down-54-in-2026-is-it-time-to-sell-or-load-up ；https://www.kotakneo.com/news/stocks/lululemon-stock-price-crashes-7-as-ceo-warns-2027-will-be-a-reset-year-amid-sales-slump-and-major-business-restructuring/
- [11] Tesla：https://www.morningstar.com/stocks/tesla-stock-is-riding-robotaxi-optimism-is-it-overvalued ；https://www.fool.com/investing/2026/10/29/should-you-buy-tesla-stock-right-answer-surprise/
- [12] Palantir：https://www.fool.com/investing/2026/07/02/is-palantirs-valuation-finally-catching-up-to-its/
- [13] Moderna/intismeran：https://www.morningstar.com/stocks/moderna-merck-intismerans-positive-phase-3-readout-confirms-mrna-potential-oncology ；https://www.biopharmadive.com/news/moderna-merck-intismeran-melanoma-vaccine-stock-reaction/828332/ ；https://axios.com/2026/08/19/moderna-merck-mrna-cancer-vaccine
- [14] CrowdStrike：https://ir.crowdstrike.com/news-releases/news-release-details/crowdstrike-reports-first-quarter-fiscal-year-2027-financial ；https://www.morningstar.com/stocks/crowdstrike-earnings-impressive-results-lifted-by-ai-vendor-consolidation
- [15] Walmart 估值：https://247wallst.com/investing/2026/11/28/walmart-is-now-a-1-trillion-stock-at-51-times-earnings-time-to-take-profits/
- [16] GE Vernova 订金与 FCF：https://www.gevernova.com/news/ge-vernova-reports-strong-third-quarter-2026-financial-performance ；https://gevernova.com/news/press-releases/ge-vernova-reports-second-quarter-2026-financial-results-raises-2026-financial ；https://www.gevernova.com/sites/default/files/ge-vernova-bofa-global-industrials-conference-2026.pdf
- 基准率锚点：https://www.thegoodinvestors.sg/a-new-world-of-accelerating-growth/ ；https://www.safalniveshak.com/overpaying-for-greatness-base-rate-check/ ；https://moiglobal.com/a-world-of-accelerating-growth-202201/ ；https://hedgefundalpha.com/education/michael-mauboussin-the-base-rate-book/
- 10 年美债、财报、一致预期、价格：FMP `/stable/`（profile、income-statement、cash-flow-statement、balance-sheet-statement、analyst-estimates、treasury-rates），2026-12-19 抓取，缓存在 `implied/raw/`。

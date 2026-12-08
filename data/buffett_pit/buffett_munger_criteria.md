# 巴菲特和芒格在股东信以外说过的选股标准，以及如何用数据衡量

本文补充 `buffett_reasons.md`。那份报告按个案梳理了致股东信里的买入理由，本文不再重复那些内容，只收集信件以外的出处：股东大会问答、芒格的演讲、合伙基金信、《所有者手册》，以及年报里的"收购标准"。

## 资料来源与可达性

**实际读到并引用的来源**(下文简称在方括号里):

| 简称 | 内容 | 读取地址 | 性质 |
|---|---|---|---|
| [AM 年份] | 伯克希尔股东大会问答逐字稿，1994–2025 | https://github.com/whwhwhwhwh56/buffett-library (index.html 内嵌 JSON；文字应转录自 CNBC Buffett Archive，buffett.cnbc.com 本身被网络拦截) | **二手转录**，文字有口语和转录误差 |
| [WW1994] | Munger, "A Lesson on Elementary, Worldly Wisdom…", USC Business School, 1994 | https://github.com/daheitian/poor-charlies-almanack/blob/main/p/talk-two.html (Stripe Press 版《Poor Charlie's Almanack》的中英对照镜像；原站 stripe.press 被拦截) | **二手镜像**，英文为书中原文 |
| [WW1996] | 同题 "Revisited"，Stanford Law，1996 | 同上 `p/talk-three.html` | 二手镜像 |
| [PT1996] | Munger, "Practical Thought about Practical Thought?", 1996 | 同上 `p/talk-four.html` | 二手镜像 |
| [AE2003] | Munger, "Academic Economics: Strengths and Faults…", UCSB, 2003 | 同上 `p/talk-nine.html` | 二手镜像 |
| [PHM2005] | Munger, "The Psychology of Human Misjudgment"(1995 讲稿，2005 修订版) | 同上 `p/talk-eleven.html` | 二手镜像 |
| [BPL 年份] | 巴菲特合伙基金信，1957–1969 | https://github.com/csperera/buffetts_brain 里 `knowledge_base/vector_db/chroma.sqlite3` 存的 PDF 文本块 | **二手**(第三方 PDF 的切块)，只引用了能完整读到的句子 |
| [OM] | Buffett, "An Owner's Manual"(1996 年首发，之后年年更新) | https://www.berkshirehathaway.com/ownman.pdf ；2024 年报 https://www.berkshirehathaway.com/2024ar/2024ar.pdf 里有更新版 | 一手 |
| [AC] | 伯克希尔"收购标准" | 2014 年报第 22 页 https://www.berkshirehathaway.com/2014ar/2014ar.pdf | 一手。2019、2022、2024 年报里已经找不到这一页 |

**没能读到的来源**(在这次会话的网络里被拦截，DNS 解析失败或返回 403):
- fs.blog、jamesclear.com、tilsonfunds.com：芒格演讲原文。用 GitHub 镜像代替了。
- buffett.cnbc.com、cnbc.com(403)：股东大会原始档案。用 GitHub 转录代替了。
- Columbia Business School："The Superinvestors of Graham-and-Doddsville"(1984)。**未读到**。
- archive.fortune.com、fortune.com：1977 年的 "How Inflation Swindles the Equity Investor"、1999 年的 "Mr. Buffett on the Stock Market"、2001 年的续篇。**都未读到**。下文提到 1977 年那篇时，用的是巴菲特在 1999 年股东大会上对它的转述。
- 1998 年佛罗里达大学演讲、Daily Journal 股东会(2014–2023)：没找到可达的副本。**未读到**。
- archive.org、Wikipedia、scribd、gurufocus、valuewalk、rbcpa.com、csinvesting.org、dailyjournal.com、youtube：全部被拦截。
- Wesco：从 SEC EDGAR 下载了 1994–2011 年的全部 10-K。芒格写给 Wesco 股东的信不在 10-K 正文里(在纸质 ARS 中)，EDGAR 上的 ARS 只有封面，所以**没有可用的芒格 Wesco 信原文**。
- WebSearch 可以用，但只返回搜索摘要，不算"读过原文"，所以没有用它作为引文来源。

**引文规则**：英文引文全部是从上面这些文本里逐字复制的，用 "…" 表示删节。股东大会稿是口语转录，个别词可能听错(例如 2002 年那句 "circle of confidence" 原稿如此)。网上流传、但我在可读文本里找不到的说法，标为"未找到原文"，不作为引文使用。

**数据可得性标记**：
- **已有数据**：年度财报 1985–2026、日线价格、EODHD 行业、近 3 年 Form 4、伯克希尔持仓。
- **可从SEC/10-K获取**：XBRL 标签、分部、DEF 14A 薪酬、8-K 等，需要额外抓取。
- **需要LLM读文本**：10-K、委托书、财报电话会文本。
- **无法量化**。

---

## 汇总表

| # | 标准 | 原话出处 | 经济逻辑 | 可量化代理变量 | 数据可得性 |
|---|---|---|---|---|---|
| 1 | 能力圈：简单、看得懂 | WW1994；BPL 1967；AC(5)；AM 2002 | 看不懂就无法估计长期现金流，失误概率高；对手在他的领域里有优势 | 行业排除名单(软件、半导体、生物科技)；R&D/收入；XBRL 分部数；10-K 业务描述的复杂度 | 已有数据(行业、R&D)；可从SEC/10-K获取(分部)；需要LLM读文本(业务描述) |
| 2 | 可预测性第一，不可预测就放弃 | AM 1998；AM 1999 | 内在价值是对 10–20 年现金流的估计，预测误差决定估值误差 | 10 年营业利润率的变异系数；收入和利润的回归 R²；ROIC 的年度自相关 | 已有数据 |
| 3 | "太难"那一堆 | AM 2006(巴菲特、芒格) | 投资没有难度加分，跳过难题不损失收益 | 把上面 1、2、4 的分数做成"太难"标签，不计分，直接排除 | 已有数据(组合指标) |
| 4 | 回避快速变化的行业 | AM 1999；AM 2001；AC(5) | 变化让护城河无法评估，"变化是威胁而不是机会" | 行业内市场份额排名的周转率；行业毛利率波动；R&D 强度；10-K 风险因素里"technological change"出现的频率 | 已有数据；需要LLM读文本 |
| 5 | 技术进步的好处会不会流到客户手里(芒格织布机) | WW1994 | 商品化行业的生产率提升会全部让给买家，股东只能多投钱 | 行业资本开支/收入上升时，毛利率和 ROIC 有没有跟着上升(行业层面的弹性) | 已有数据 |
| 6 | 长期资本回报率决定股东回报(6% 对 18%) | WW1994 | 持有期越长，股票回报越接近企业的 ROIC，买入折价的作用越小 | 10–20 年有形资本回报率的中位数；ROIC 持续性 | 已有数据(筛选第 3 条已有) |
| 7 | 护城河加城堡加诚实的城主，以及护城河的类型 | AM 1995；AM 2000 | 资本主义里超额利润会招来竞争，只有护城河能让高 ROIC 持续 | 分类型衡量：低成本、品牌、规模、特许经营、技术，见下文第 7 至 11 条 | 混合 |
| 8 | 护城河的耐久性("城堡 5、10、20 年后还在不在") | AM 1995 | 估值要靠很长的现金流尾部，护城河衰减速度决定价值 | ROIC 和毛利率的均值回归速度(AR(1) 系数)；行业领先者在 10 年里的留存率 | 已有数据 |
| 9 | 规模优势、低代理成本(芒格对护城河的经济学翻译) | WW1994；AM 1995 芒格 | 规模摊薄固定成本(采购、广告、经验曲线)，小对手学不来 | 行业内收入份额排名；SG&A/收入低于同业中位数；份额变化 | 已有数据(按 EODHD 行业分组) |
| 10 | 商品化行业只买低成本生产者 | AM 1997；AM 2000 | 商品价格由边际成本决定，只有最低成本者能长期赚钱 | 周期行业内营业利润率在全周期里的分位数；下行年份利润率相对同业的位置 | 已有数据 |
| 11 | 品牌的心智份额 | AM 1996 | 心智份额先于市场份额，带来溢价和低营销成本 | 毛利率相对同业的溢价；广告费/收入(XBRL `AdvertisingExpense`)；毛利率的稳定性 | 已有数据(毛利)；可从SEC/10-K获取(广告费) |
| 12 | 未被使用的定价权 | AM 2005；WW1994；AM 2010 芒格 | 提价不丢量，利润几乎全部落到股东手里；芒格称其为 "ultimate no-brainer" | 毛利率水平和波动；成本冲击年份(2021–23)的毛利率变化；收入增长减去销量增长(分部披露里有销量时) | 已有数据；部分可从SEC/10-K获取 |
| 13 | 抗通胀：能随通胀提价，且不需要相应追加投资 | AM 2011；1977 Fortune 文章(只有巴菲特 1999 年的转述) | 通胀时名义资产需要追加资本，重资产企业的实际回报被侵蚀 | 通胀期(1988–90、2021–23)的实际 owner earnings 增长；(固定资产 + 营运资本)/收入；通胀期增量资本/增量收入 | 已有数据 |
| 14 | 增长要不要资本 | AM 1994；AM 1996 | 同样的增长，不需要资本的那种价值高得多；分析师普遍忽视这一点 | 增量 ROIC = ΔNOPAT/Δ投入资本；再投资率；(资本开支 − 折旧 + Δ营运资本)/Δ收入 | 已有数据(`management_scores.py` 已有 incr_roic) |
| 15 | 芒格的两种 12% 生意：一种的利润是现金，另一种的利润"堆在场院里" | AM 2003 芒格；AM 2008 芒格；AM 1997 芒格 | 账面利润一样，能拿出来再配置的现金才是股东的 | 长期累计自由现金流/累计净利润；资本开支/折旧；维持性资本开支占比 | 已有数据(筛选第 4 条已有) |
| 16 | 所有者收益，拒绝 EBITDA；股权激励是成本 | AM 1998 芒格；AM 1997；AM 2002 芒格 | 折旧是真实的维持性支出，期权是真实的薪酬 | owner earnings = 净利润 + 折旧摊销 − 维持性资本开支 − Δ营运资本 − 股权激励；EBITDA 与 owner earnings 的差距 | 已有数据 |
| 17 | 高 ROE 要在低负债下取得 | AC(3)；AM 2001 芒格 | ROE 能靠杠杆和回购压低权益来"做"出来，看不出生意质量 | 无杠杆 ROIC；ROE/ROA 比；剔除回购影响的 ROE；净负债/营业利润 | 已有数据 |
| 18 | 少用负债 | OM 第 7 条；AM 1994 | 先要不出局；杠杆加无知会出事 | 净负债/EBIT；利息保障倍数；最差年份的偿债能力 | 已有数据(筛选第 5 条已有) |
| 19 | 已被证明的稳定盈利能力，不要预测，不要困境反转 | AC(2) | 历史是对能力的检验，预测和反转的失败率高 | 10 年亏损年数；最差年/中位数；连续盈利年数 | 已有数据(筛选第 1 条已有) |
| 20 | 好生意不需要好管理("傻瓜都能经营") | AM 1996；AM 2016 芒格；AM 2007 芒格 | 依赖天才经理的生意，在经理换人后就会出事 | CEO 更替前后 ROIC 和利润率的变化(8-K Item 5.02 和 DEF 14A 给出更替日期) | 可从SEC/10-K获取 |
| 21 | 诚实、坦率的管理层，低代理成本，管理层在位 | AM 1995(巴菲特、芒格)；AM 1996；AC(4) | 管理层拿走的(薪酬、帝国建设、粉饰)是股东的损失 | 内部人持股；Form 4 净买入；重述(8-K 4.02)；审计师更换；非 GAAP 与 GAAP 的差距；CEO 任期；致股东信是否承认错误 | 已有数据(持股、Form 4)；可从SEC/10-K获取；需要LLM读文本 |
| 22 | 激励机制("激励是超能力") | PHM2005；AE2003；AM 2003 芒格；AM 1997 | 行为跟着激励走；按 EPS 或调整后 EBITDA 发奖金，会诱导坏的资本配置 | DEF 14A 薪酬指标(是否含 ROIC 或资本回报，还是只有 EPS、收入、EBITDA)；期权占薪酬比；SBC/收入 | 可从SEC/10-K获取；需要LLM读文本(薪酬讨论分析，CD&A) |
| 23 | 资本配置：低于内在价值才回购；每留存 1 美元要创造至少 1 美元市值 | AM 1996；OM 第 9、10 条 | 高价回购和低价增发都在转移老股东的财富 | 回购时机(回购均价/区间均价)；每留存 1 美元创造的市值；股本复合增长率；商誉减值/并购支出 | 已有数据(`management_scores.py`) |
| 24 | 会计质量 | WW1994；AM 2003 | 会计只是近似；玩会计游戏的人通常也加了杠杆 | 应计项(净利润 − 经营现金流)/资产；非 GAAP 调整幅度；重述；资本化比例的变化 | 已有数据；可从SEC/10-K获取 |
| 25 | 以合理价格买优秀企业，而不是以优秀价格买平庸企业 | AM 2003；BPL 1964/65(早期的格雷厄姆框架作对照) | 优秀企业的价值随时间增长，时间是朋友；平庸企业要尽快卖 | 先用质量门槛筛选，再要求 owner earnings 收益率 ≥ 国债利率 + 溢价 | 已有数据(筛选第 10 条已有) |
| 26 | 内在价值 = 剩余寿命内可取出现金的折现值 | OM | 账面价值和市盈率都只是粗略替代 | 用 owner earnings 做 DCF(加情景)；反推市场隐含的增长率 | 已有数据 |
| 27 | 安全边际 | AM 2007 芒格；BPL 1961 | 估值有误差，价格要给误差留余地 | 价格/保守估值；隐含增长率低于历史增长率的幅度 | 已有数据 |
| 28 | 机会成本和集中下注 | AM 1997 芒格；AE2003；WW1994 | 新机会必须好过手头最好的那一个；好机会少，出现时要下重注 | 组合层面：候选股预期回报必须高于现有最佳持仓才替换；按把握度加权(类似凯利公式) | 已有数据(组合构建，不是个股指标) |
| 29 | Lollapalooza：多种因素同向叠加 | PT1996；PHM2005 | 大效应来自多因素组合，单一指标靠不住 | 门槛制而不是加总打分；检验因子之间的交互项 | 已有数据(模型设计) |
| 30 | 定性的"高概率洞见" | BPL 1967；BPL 1964/65 | 真正的大钱来自定性判断，定量只是底线 | 无直接代理变量；可以用 LLM 读 10-K 和电话会来总结护城河来源 | 需要LLM读文本 / 基本无法量化 |
| 31 | 费雪的影响(scuttlebutt，"闲聊法") | AM 1995(巴菲特、芒格) | 从客户、对手、供应商那里了解企业；芒格提醒费雪选的很多好企业没能持续 | 电话会文本里关于客户和竞争的内容；员工和客户评价(没有数据) | 需要LLM读文本；部分无法量化 |
| 32 | 规模大("Large purchases") | AC(1) | 这是伯克希尔自身规模带来的约束，不是质量标准 | 税前利润 ≥ 某个阈值 | 已有数据(只作为过滤，不作为信号) |

---

## 逐条说明

### 1. 能力圈：简单、看得懂
- 芒格："Every person is going to have a circle of competence. And it's going to be very hard to enlarge that circle." …"you've got to play within your own circle of competence."(WW1994，二手镜像)
- 巴菲特："We will not go into businesses where technology which is away over my head is crucial to the investment decision."(BPL 1967，二手)
- 收购标准(5)："Simple businesses (if there's lots of technology, we won't understand it)"(AC，2014 年报第 22 页)
- 巴菲特："if you have doubts about something being in your circle of confidence, it isn't"(AM 2002，转录原文如此)
- **经济逻辑**：能力圈不是行业偏好，是预测误差管理。看不懂的生意无法估计 10–20 年的现金流，估值区间太宽，安全边际也就失去意义。另外，在别人有优势的领域下注，期望收益为负(芒格："If you play games where other people have the aptitudes and you don't, you're going to lose.")。
- **代理变量**：(a) 行业排除：EODHD 行业里的 Software、Semiconductors、Biotechnology 等，已有数据；(b) R&D/收入越高，越依赖技术判断，已有数据；(c) XBRL 分部数，分部越多越难懂，可从SEC/10-K获取；(d) 10-K 第 1 项的业务描述能不能用一句话说清，需要LLM读文本。注意：这条标准因人而异，对量化系统来说，它等于"我们的模型能否可靠预测这家公司"。可以用第 2 条的可预测性指标间接衡量。

### 2. 可预测性第一
- "evaluating how predictable they were first, because that is the first step. If something is not very predictable, forget it."(AM 1998)
- "trying to find businesses that are predictable in a general way as to where they'll be in 10 or 15 or 20 years."(AM 1999)
- **经济逻辑**：内在价值是远期现金流的折现，远期现金流越不确定，估值误差越大。可预测性本身就是价值的一部分。
- **代理变量**：10 年营业利润率的标准差或变异系数；收入对时间回归的 R²；ROIC 的年度自相关。全部已有数据。现有筛选第 1、9 条(盈利稳定性、毛利率波动)已部分覆盖。

### 3. "太难"那一堆
- 巴菲特："Charlie says, you know, we've got three boxes at the company: in, out, and too hard."(AM 2006)
- 芒格："We have this too hard pile."(AM 2006)
- 巴菲特："there's no degree-of-difficulty factor"(AM 2005)
- **经济逻辑**：投资回报不因题目难而加分，跳过难题没有机会成本之外的损失。宁可把可投资范围定窄一点。
- **代理变量**：这不是单独的因子，而是排除规则。第 1、2、4 条里任何一项不合格，就标为"太难"、直接排除，不给部分分。已有数据。

### 4. 回避快速变化的行业
- "We view change as more of a threat into the investment process than an opportunity."(AM 1999)
- "there are many businesses, industries, where it's very hard to evaluate moats. Those are the businesses of rapid change."(AM 2001)
- **经济逻辑**：护城河的价值在于持续时间。行业变化快，就无法判断 10 年后谁还在，竞争格局本身不稳定。上一份报告里报纸、IBM 的失败都属于这一类。
- **代理变量**：(a) 行业内前 5 名(按收入)在 10 年里的留存率，已有数据(要注意幸存者偏差：我们只有约 5,600 只当前在市的股票，退市公司不全，得用 EODHD 的退市数据补)；(b) 行业毛利率中位数的波动；(c) 行业 R&D 强度；(d) 10-K 风险因素里 "rapid technological change"、"disrupt" 的出现频率，需要LLM读文本，也可以先做关键词计数。

### 5. 技术进步的好处会不会流到客户手里
- 芒格："The great lesson in microeconomics is to discriminate between when technology is going to help you and when it's going to kill you."(WW1994)
- 关于伯克希尔纺织厂的新织机，芒格说生产率提升 "would all go to the benefit of the buyers of the textiles. Nothing was going to stick to our ribs as owners."(WW1994)
- **经济逻辑**：在没有定价权的行业里，所有对手都会买新设备，成本下降会通过竞争全部变成降价。股东只得到"多投资本的机会"。
- **代理变量**：行业层面，资本开支/收入上升的年份之后 3 年，毛利率和 ROIC 有没有上升。如果多年弹性接近 0 或为负，说明是"技术杀死你"型行业。个股层面，资本开支/折旧持续 > 1.5，但 ROIC 不升。已有数据。

### 6. 长期资本回报率决定股东回报
- 芒格："If the business earns 6 percent on capital over 40 years and you hold it for that 40 years, you're not going to make much different than a 6 percent return, even if you originally buy it at a huge discount."(WW1994)
- "Conversely, if a business earns 18 percent on capital over 20 or 30 years, even if you pay an expensive-looking price, you'll end up with one hell of a result."(WW1994)
- "We've really made the money out of high-quality businesses."(WW1994)
- **经济逻辑**：持有期越长，买入折价在年化回报里的权重越小，企业自身的再投资回报率越重要。这是从格雷厄姆转向"优质企业"的理论依据。
- **代理变量**：10–20 年有形资本回报率中位数(营业利润/(有形净资产 + 有息负债 − 现金))，已有数据，就是现有筛选第 3 条。可以加一项"ROIC 是否能在高水平上再投资"，与第 14 条合用。

### 7. 护城河、城堡和城主，以及护城河的类型
- "we're trying to find a business with a wide and long-lasting moat around it, surrounded and protecting a terrific economic castle, with an honest lord in charge of the castle."(AM 1995)
- 类型："it can be because it's the low-cost producer in some area, it can be because it has a natural franchise…, it could be because of its position in the consumer's mind, it can be because of a technological advantage"(AM 1995)
- "castles are subject to marauders"(AM 2000)
- **经济逻辑**：资本会追逐超额回报，没有护城河的高 ROIC 会被均值回归吃掉。护城河是"高 ROIC 能持续"的原因。
- **代理变量**：护城河本身不可直接观测，只能看它的结果(高且稳定的 ROIC 和毛利率，见第 6、8 条)和它的来源(低成本：第 9、10 条；心智份额：第 11 条；定价权：第 12 条；特许经营和监管：EODHD 行业标签加 LLM，比如公用事业、评级机构、交易所、铁路；技术优势：R&D 加专利，专利数据没有)。来源分类需要LLM读文本。

### 8. 护城河的耐久性
- "why is that castle still standing, and what's going to keep it standing or cause it not to be standing 5, 10, 20 years from now?"(AM 1995)
- "How much do they depend on the genius of the lord in the castle?"(AM 1995)
- **经济逻辑**：价值的大部分在远期，护城河衰减的速度直接决定估值倍数。
- **代理变量**：ROIC 的均值回归速度，按公司做 AR(1)：ROIC_t = a + b·ROIC_{t−1}，b 越接近 1 越持久；也可以看 ROIC 在 10 年里一直排在行业前 1/3 的比例。已有数据。

### 9. 规模优势，以及芒格对护城河的经济学翻译
- 芒格："advantages of scale are ungodly important"(WW1994)
- 芒格："The honest lord is low agency costs… by and large you're talking scale advantages and low agency costs."(AM 1995)
- 芒格讲电视广告时代的大品牌："the branded companies that were already big got a huge tailwind."(WW1994)
- **经济逻辑**：固定成本(广告、研发、分销、采购)在大规模上摊薄，小对手的单位成本永远更高。还有信息优势和经验曲线。
- **代理变量**：同一 EODHD 行业内的收入份额和排名；SG&A/收入、广告费/收入低于同业中位数；份额连续上升的年数。已有数据(行业分组)。广告费来自 XBRL，可从SEC/10-K获取。

### 10. 商品化行业只买低成本生产者
- "commodity businesses have risk unless you're the low-cost producer, because the low-cost producer can put you out of business."(AM 1997)
- "The low-cost producer in a huge industry is going to do very well over time."(AM 2000，讲 GEICO)
- **经济逻辑**：商品价格由边际产能的成本决定，最低成本者在行业下行期仍能赚钱，而且能扩张份额。上一份报告也得出过类似结论："低成本者抢份额"是最可靠的增长信号。
- **代理变量**：在周期行业(能源、材料、航空、汽车、保险)里，营业利润率在全周期里的同业分位数，特别是行业下行年份的分位数；份额变化。已有数据。真正的单位成本(每桶、每吨)需要LLM从 10-K 里提取。

### 11. 品牌的心智份额
- "it's a share of mind, it's not, you know, they call it share of market, but it starts with share of mind"(AM 1996，讲迪士尼)
- **经济逻辑**：心智份额让消费者愿意付溢价、不比价，市场份额只是结果。
- **代理变量**：毛利率比同业中位数高出的部分，以及这个溢价的稳定性；广告费/收入(XBRL `AdvertisingExpense`，不是所有公司都披露)。已有数据，部分可从SEC/10-K获取。品牌排名数据没有。

### 12. 未被使用的定价权
- 巴菲特："we like buying businesses where we feel that there's some untapped pricing power."(AM 2005，讲喜诗)
- 芒格："they have huge untapped pricing power that they're not using. That is the ultimate no-brainer."(WW1994，讲迪士尼)
- 芒格："If you name some business that has incredible pricing power, you're talking about a business that's a monopoly or a nearby monopoly."(AM 2010)
- **经济逻辑**：提价的增量收入几乎全部是利润，又不需要资本。"未被使用"的定价权是最便宜的期权。
- **代理变量**：(a) 毛利率水平和稳定性，现有筛选第 9 条；(b) 成本冲击年份(2021–2023)毛利率是保住了还是被压缩，最直接；(c) 收入增长减去销量增长，只有在分部或 10-K 披露销量时才能算(可从SEC/10-K获取或需要LLM读文本)。"未被使用"本身很难观测，可以找相对同业价格低但毛利率高的公司，但我们没有价格数据。

### 13. 抗通胀
- "any business that… has enough freedom to price to offset inflation and doesn't require commensurate invest, or a huge investment to support it, will do well."(AM 2011，讲喜诗)
- 1977 年 Fortune 文章 "How Inflation Swindles the Equity Investor"：**原文未读到**。巴菲特在 AM 1999 上回忆："I wrote an article for Fortune and talked about this, more or less this figure of 12% or 13% that the return on equity kept coming back to"(AM 1999，转述)。
- **经济逻辑**：通胀时，存货、应收账款、厂房设备的重置成本都要涨，重资产企业必须追加资本才能维持实物规模。如果 ROE 被困在 12% 左右，名义回报扣掉通胀和税之后所剩无几。只有轻资产加定价权的企业能在通胀中保持实际回报。
- **代理变量**：(a) 资本强度 = (固定资产净额 + 营运资本)/收入，越低越好；(b) 在通胀期(1988–1990、2021–2023)，实际 owner earnings 的增长，以及增量资本/增量收入；(c) 通胀期毛利率变化(与第 12 条合用)。已有数据(1985 年起，可覆盖 1988–90 和 2021–23 两段)。

### 14. 增长要不要资本
- "There's a huge difference in the business that grows and requires a lot of capital to do so and the business that grows and doesn't require capital… it's amazing how little attention is paid to that."(AM 1994)
- "we are interested in businesses that provide cash rather than use up cash… we've got this bias toward things that throw off cash."(AM 1996)
- **经济逻辑**：增长的价值 = 增长 × (1 − 增长率/增量回报率)。增量回报率低于资本成本时，增长反而毁灭价值。
- **代理变量**：增量 ROIC = ΔNOPAT/Δ投入资本(5 年或 10 年窗口)；再投资率 = (资本开支 − 折旧 + Δ营运资本 + 并购)/NOPAT；增量资本/增量收入。已有数据，`management_scores.py` 里已有 incr_roic。

### 15. 芒格的两种 12% 生意
- 芒格："One is the business where the whole reported profit just sits there in surplus cash at the end of the year…"(AM 2003)
- "The second business is one that reports the 12% on capital, but there's never any cash."(AM 2003)
- 芒格引用朋友的话："there's your profit sitting in the yard."(AM 2008)
- 芒格："We tend to prefer the business which drowns in cash."(AM 2008)
- 芒格："we have tried to avoid places where there was a lot of compulsory reinvestment just in order to stand still."(AM 1997)
- **经济逻辑**：会计利润相同，但第二种生意的利润只是维持规模的强制再投资，股东永远拿不到，也就不能拿去做更好的配置。这是对"利润质量"最直白的说法。
- **代理变量**：10 年累计自由现金流/累计净利润(现金转化率，现有筛选第 4 条)；资本开支/折旧长期 ≈ 1 而收入不增长，说明是强制再投资；营运资本/收入的上升趋势。已有数据。

### 16. 所有者收益，拒绝 EBITDA；股权激励是成本
- 芒格："the one figure we regard as utter nonsense is the so-called EBITDA."(AM 1998)
- 芒格继续说："the idea of looking at a figure before the cash requirements of merely staying in the same place"(AM 1998)
- 巴菲特："the number of times we're going to buy into a company… where people are talking about EBITDA, is going to be about zero."(AM 2002)
- 芒格："the system of using stock options on the theory they really don't cost anything has contributed to a lot of gross excess"(AM 2002)
- **经济逻辑**：折旧是维持竞争地位必须付出的现金，股权激励是付给员工的薪酬，两者都是股东的真实成本。管理层主推 EBITDA，往往就是想掩盖这些。
- **代理变量**：owner earnings = 净利润 + 折旧摊销 − 维持性资本开支(用 min(资本开支, 折旧) 近似，或用 Greenwald 法) − Δ营运资本 − SBC；红旗指标：管理层在 10-K 或电话会里主推 "Adjusted EBITDA"(需要LLM读文本，或做关键词计数)；SBC/收入。已有数据(数值部分)。

### 17. 高 ROE 要在低负债下取得
- 收购标准(3)："Businesses earning good returns on equity while employing little or no debt"(AC)
- 芒格："you could make it almost any number you want if we just used enough leverage."(AM 2001)
- 芒格说别的公司 "deliberately pound down the net worth as much as they can"(AM 2001)
- **经济逻辑**：杠杆和高价回购都能把 ROE 推高，但生意本身没有变好。要看无杠杆的资本回报。
- **代理变量**：ROIC(无杠杆)；ROE/ROA 的比值，偏高说明 ROE 靠杠杆；剔除累计回购后的 ROE；负权益公司单独处理。已有数据。

### 18. 少用负债
- "We use debt sparingly. We will reject interesting opportunities rather than over-leverage our balance sheet."(OM 第 7 条)
- "anytime you combine ignorance and borrowed money, you can get some pretty interesting consequences"(AM 1994，讲衍生品)
- **经济逻辑**：杠杆把小概率事件变成永久损失，"To finish first, you must first finish"(OM 引用)。
- **代理变量**：净负债/营业利润(现有筛选第 5 条)；利息保障倍数；最差年份的 EBIT/利息。已有数据。

### 19. 已被证明的稳定盈利能力
- 收购标准(2)："Demonstrated consistent earning power (future projections are of no interest to us, nor are 'turnaround' situations)"(AC)
- **经济逻辑**：用过去验证能力，不为预测付钱；困境反转很少真的反转(OM 里也说 "major additional investment in a terrible industry usually is about as rewarding as struggling in quicksand")。
- **代理变量**：10 年亏损年数为 0；最差年/中位数 ≥ 50%(现有筛选第 1 条)；排除最近 3 年里利润大幅下滑后又被"指引"回升的公司。已有数据。

### 20. 好生意不需要好管理
- 巴菲特："The really great business is one that doesn't require good management… the poor business is one that can only succeed or even survive with great management."(AM 1996)
- 芒格回忆巴菲特早年的话："we buy a business that an idiot could manage, because sooner or later an idiot will."(AM 2016)
- 芒格："if the business is good enough, it will carry a lousy manager."(AM 2007)
- **经济逻辑**：管理层会换人，护城河不会。依赖天才经理的业绩不可持续，也不可预测。
- **代理变量**：CEO 更替前后 3 年，ROIC 和利润率的变化。变化小，说明生意本身在赚钱。更替日期可从 8-K Item 5.02 和 DEF 14A 获取(可从SEC/10-K获取)。也可以用行业层面的利润率离散度：同一行业里利润率差别越小，越说明是行业结构在决定盈利而不是管理层。

### 21. 诚实、坦率的管理层，低代理成本，管理层在位
- 巴菲特："we like people who are candid. We can usually tell when somebody's dancing around something"(AM 1995)
- 巴菲特："we look for people that know their businesses, love their businesses, love their shareholders, want to treat them as partners."(AM 1996)
- 芒格："The honest lord is low agency costs."(AM 1995)
- 收购标准(4)："Management in place (we can't supply it)"(AC)
- **经济逻辑**：代理成本(过高薪酬、为扩张而并购、粉饰报表)是股东的直接损失。坦率的管理层也让外部投资者的估计更准。
- **代理变量**：内部人持股比例、Form 4 公开市场净买入(已有数据，`management_scores.py` 已有)；财务重述(8-K Item 4.02)、审计师更换、SEC 问询函(可从SEC/10-K获取)；非 GAAP 与 GAAP 的利润差距；CEO 任期(DEF 14A)；致股东信和电话会里是否承认错误、是否用一致的口径(需要LLM读文本)。

### 22. 激励机制
- 芒格："Never a year passes but I get some surprise that pushes a little further my appreciation of incentive superpower."(PHM2005)
- 芒格："Opportunity cost is a superpower… Also, incentives are superpowers."(AE2003)
- 芒格："more than 99% of corporate compensation systems are more than a little crazy in America."(AM 2003)
- 巴菲特："we believe in tying incentive comp to performance for which you have responsibility"(AM 1997)
- 网上流传的 "Show me the incentive and I will show you the outcome" 在我能读到的文本里**未找到原文**，不作为引文。
- **经济逻辑**：管理层会优化他被考核的指标。以 EPS、收入或调整后 EBITDA 为考核指标，会诱导加杠杆回购、高价并购和资本浪费；以资本回报为考核指标才和股东一致。
- **代理变量**：DEF 14A 薪酬讨论分析(CD&A)里年度和长期奖金的考核指标(是否包含 ROIC、ROE、FCF/股；是否只有 EPS、收入、EBITDA)；期权和限制性股票占总薪酬比例；SBC/收入(已有数据)。考核指标需要LLM读文本，委托书可从SEC/10-K获取。

### 23. 资本配置：回购与留存
- "If you're repurchasing shares above a rationally calculated intrinsic value, you are harming your shareholders, just as if you issue shares beneath that figure"(AM 1996)
- "We test the wisdom of retaining earnings by assessing whether retention, over time, delivers shareholders at least $1 of market value for each $1 retained."(OM 第 9 条)
- "We will issue common stock only when we receive as much in business value as we give."(OM 第 10 条)
- **经济逻辑**：回购和增发本身不好不坏，价格相对内在价值的高低决定财富在新老股东之间怎么转移。
- **代理变量**：回购时机、每留存 1 美元创造的市值、股本复合增长率、SBC 抵消、举债回购、商誉减值/并购支出。已有数据，`management_scores.py` 已全部实现。

### 24. 会计质量
- 芒格："although accounting is the starting place, it's only a crude approximation."(WW1994)
- 巴菲特说金融玩家持有的企业："they've leveraged it up, they played games with the accounting"(AM 2003)
- **经济逻辑**：会计数字可以被管理，激进的会计往往是其他问题的前兆。
- **代理变量**：应计比率 (净利润 − 经营现金流)/平均总资产；资本化的软件和研发成本占比的变化；非 GAAP 调整幅度；重述、内部控制重大缺陷。已有数据，部分可从SEC/10-K获取。

### 25. 以合理价格买优秀企业
- "it makes more sense, as we pointed out, to buy a wonderful business at a fair price than a fair business at a wonderful price."(AM 2003)
- 作为对照，早期格雷厄姆框架："while the quantitative comes first and is essential, the qualitative is important. We like good management - we like a decent industry… But we demand value."(BPL 1964、1965，二手)
- **经济逻辑**：见第 6 条，长期持有时质量比折价重要。但价格仍然要"合理"。
- **代理变量**：先过质量门槛，再要求 owner earnings/企业价值 ≥ 10 年期国债利率 + 2%(现有筛选第 10 条)。已有数据。

### 26. 内在价值的定义
- "It is the discounted value of the cash that can be taken out of a business during its remaining life."(OM)
- **经济逻辑**：所有估值指标(PE、PB)都只是这个定义的粗略替代。OM 还专门说明了账面价值与内在价值的偏离。
- **代理变量**：用 owner earnings 做两阶段 DCF(高、中、低三种情景)；或者反推当前价格隐含的 10 年增长率，再与历史的每股 owner earnings 增长率对比。已有数据。

### 27. 安全边际
- 芒格："that margin of safety concept boils down to getting more value than you're paying"(AM 2007)
- 巴菲特："This substantial excess of value creates a comfortable margin of safety"(BPL 1961，二手)
- **代理变量**：价格/保守情景内在价值；隐含增长率低于历史增长率的幅度。已有数据。

### 28. 机会成本和集中下注
- 芒格："opportunity cost is a huge filter in life."(AM 1997)
- 芒格："With this attitude you get a concentrated portfolio, which we don't mind."(AM 1997)
- 芒格："the wise ones bet heavily when the world offers them that opportunity. They bet big when they have the odds."(WW1994)
- 巴菲特："You have to make a few good decisions in your lifetime."(AM 1998)
- **经济逻辑**：新标的的门槛不是"好不好"，而是"比现有最好的机会更好吗"。好机会稀缺，所以出现时要重仓。
- **代理变量**：这是组合层面的规则，不是个股指标。回测里可以这样实现：(a) 新候选的预期回报(owner earnings 收益率 + 增长)必须高于持仓中最低的那只才替换；(b) 持仓 5–15 只，按把握度加权。已有数据。

### 29. Lollapalooza：多因素叠加
- 芒格："really big effects, lollapalooza effects, will often come only from large combinations of factors."(PT1996)
- 芒格定义："the tendency to get extreme consequences from confluences of psychological tendencies acting in favor of a particular outcome"(PHM2005)
- **经济逻辑**：在选股上，这意味着最好的投资是多个有利因素同时成立(护城河加定价权加轻资本加好管理加低价)，单一因素不够。反过来，多个风险同向叠加时也会出现极端损失。
- **代理变量**：模型设计上用"门槛制"(所有条件同时满足)，而不是线性加总(现有筛选已经这样做)；回测时检验交互项，例如"高 ROIC × 低再投资需求 × 低估值"的组合收益是否超过各因子单独收益之和。已有数据。

### 30. 定性的"高概率洞见"
- "the really sensational ideas I have had over the years have been heavily weighted toward the qualitative side where I have had a 'high-probability insight'."(BPL 1967，二手)
- 同一段："no insight is required on the quantitative side - the figures should hit you over the head with a baseball bat."(BPL 1967)
- **经济逻辑**：定量筛选只能找出"便宜"，真正的大机会来自对生意前景的定性判断(美国运通、可口可乐)。
- **代理变量**：基本无法量化。能做的是用 LLM 读 10-K 和电话会文本，回答一组固定问题(护城河来源、10 年后的格局、最大风险)，作为人工复核的输入。需要LLM读文本。另外，"数字应该像棒球棒一样打在头上"这句话支持用很高的定量门槛：边际合格的就不要。

### 31. 费雪的影响(scuttlebutt)
- 巴菲特："I was very influenced by Phil Fisher when I first read his two books back around 1960"(AM 1995)
- 芒格的提醒："What was interesting to me about the Phil Fisher businesses is that a very great many of them didn't last as wonderful businesses."(AM 1995)
- "scuttlebutt" 这个词在我能读到的股东大会稿和合伙基金信里**都没有出现**。
- **经济逻辑**：从客户、竞争对手、供应商那里获得的一手信息，比财报更早反映竞争地位的变化。芒格的补充是：费雪式的优秀企业也会衰退，所以要配合第 8 条一起看。
- **代理变量**：电话会文本里分析师提问的焦点、管理层对竞争的表述(需要LLM读文本，我们只有部分来自 fool.com 的电话会)；客户和员工评价、渠道调研数据我们没有(无法量化)。

### 32. 规模大
- "Large purchases (at least $75 million of pre-tax earnings unless the business will fit into one of our existing units)"(AC，2014)
- **说明**：这是伯克希尔资金规模带来的约束，不是对生意质量的判断。对我们的筛选，只能作为流动性过滤(例如日均成交额)，不应作为加分项。巴菲特在股东大会上多次说过规模是业绩的拖累。

---

## 与现有筛选(`docs/buffett_criteria.md`)的对照

已被现有 10 条覆盖的：第 6(有形资本回报)、15(现金转化)、18(负债)、19(盈利稳定)、12(毛利率作为定价权的近似)、25(估值)，以及 `management_scores.py` 里的第 14、21、23 条。

**建议新增的、数据已有的指标**(按信息量从高到低排列):
1. **成本冲击年份的毛利率韧性**(第 12、13 条)：2021–2023 年毛利率变化，以及 1988–1990 年的同一指标。它比"毛利率稳定"更直接地检验定价权。
2. **ROIC 持续性**(第 8 条)：按公司做 AR(1) 系数，或"10 年里一直在行业前 1/3"的比例。
3. **资本强度和增量资本/增量收入**(第 13、14 条)：区分芒格说的两种 12% 生意。
4. **行业格局稳定性**(第 4 条)：行业内前 5 名的留存率和份额周转率。用来自动生成"太难"标签。
5. **ROE/ROA 比值和剔除回购的 ROE**(第 17 条)：防止被杠杆和回购美化的 ROE 混进来。
6. **行业层面的技术弹性**(第 5 条)：资本开支上升之后，利润率有没有跟着上升。

**需要先抓 SEC 数据的**：CEO 更替和更替前后的业绩(第 20 条)，DEF 14A 薪酬考核指标(第 22 条)，重述和审计师更换(第 21、24 条)，广告费(第 11 条)。

**只能用 LLM 或人工的**：护城河来源分类(第 7 条)、高概率洞见(第 30 条)、管理层坦率程度(第 21 条)、scuttlebutt(第 31 条)。

**数据局限**：样本只有约 5,600 只当前在市的美股，做行业留存率和"太难"标签这类研究时会有幸存者偏差。需要用 EODHD 的退市数据补全，否则行业看起来比实际更稳定。

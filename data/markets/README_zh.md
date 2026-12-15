# 各市场模型结果对比(自动生成)

由 `scripts/market_models.py` 在每次运行后重写,读取 `data/markets/*/meta.json` 和 `backtest.csv`。主时段 2012 年至今,扣成本,本地货币;基准为各市场的指数 ETF(含股息)。美国结果见 `data/sa_quant_replica/` 和 `data/screen_variants/`(用了 SEC/FMP 数据,口径不同)。

列说明:SB = Strong Buy 等权(全部 >= $50m 有流动性的股票);top20 = 前 20 名;AP = Alpha Picks 仿制(AP 池);SS = Strong Sell;S0 = 巴菲特原始筛选;大盘版 = 最大 N 家中质量≥7、价值≥0.5、市值加权;修正覆盖 = 修正分可计算的比例。

| 市场 | 名称 | 最新价格 | 月均评级股数 | 基准 | 基准年化 | 全部等权年化 | SB vs 等权 | top20 vs 基准 | AP 仿制 vs 基准 | SS vs 等权 | 巴菲特 S0 vs 基准 | 巴菲特大盘版 vs 基准 | 修正覆盖 | 运行日期 | 版本 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [AS](AS/summary_zh.md) | Amsterdam | 2026-12-11 | 65.3 | IAEX.AS | 10.9% | 11.6% | +5.7% | +1.6% | +2.4% | -26.4% | -0.8% | +2.0% | 74% | 2026-12-13 | 6c6a114 |
| [AU](AU/summary_zh.md) | Australia | 2026-12-11 | 554.7 | STW.AU | 9.4% | 6.2% | +6.9% | +4.1% | +0.4% | -23.5% | +5.8% | +5.0% | 42% | 2026-12-15 | 76ee4fd |
| [BR](BR/summary_zh.md) | Brussels | 2026-12-11 | 79.6 | BEL.BR | 9.0% | 6.4% | +4.5% | -1.8% | +6.0% | -23.8% | +0.7% | +1.2% | 62% | 2026-12-13 | 6c6a114 |
| [CO](CO/summary_zh.md) | Copenhagen | 2026-12-11 | 79.4 | SPIC25KL.CO | 12.5% | 15.4% | +2.0% | +3.4% | +4.4% | -12.0% | +2.1% | -4.5% | 90% | 2026-12-13 | 6c6a114 |
| [HK](HK/summary_zh.md) | Hong Kong | 2026-12-10 | 1166.6 | 2800.HK | 4.2% | -0.1% | +9.2% | +7.1% | +6.1% | -19.3% | +1.3% | +2.3% | 32% | 2026-12-13 | c8aeb19 |
| [KO](KO/summary_zh.md) | Korea (KOSPI) | 2026-12-11 | 448.5 | 069500.KO | 10.1% | 2.3% | -2.2% | -9.7% | -5.0% | -15.4% | -9.3% | +2.1% | 44% | 2026-12-13 | c8aeb19 |
| [KQ](KQ/summary_zh.md) | Korea (KOSDAQ) | 2026-12-11 | 607.6 | 069500.KO | 10.1% | -7.5% | -6.5% | -14.0% | -9.6% | -3.2% | -3.1% | -11.5% | 13% | 2026-12-13 | c8aeb19 |
| [LSE](LSE/summary_zh.md) | London | 2026-12-11 | 678.6 | ISF.LSE | 8.1% | 5.7% | +6.7% | +3.9% | +4.8% | -7.2% | +1.6% | -1.0% | 35% | 2026-12-15 | 76ee4fd |
| [MC](MC/summary_zh.md) | Madrid | 2026-12-11 | 109.0 | BBVAI.MC | 9.0% | 9.8% | -3.5% | +3.9% | +1.2% | -9.0% | +3.9% | +1.3% | 63% | 2026-12-13 | 6c6a114 |
| [PA](PA/summary_zh.md) | Paris | 2026-12-09 | 343.3 | CAC.PA | 9.4% | 5.8% | +4.5% | -3.8% | +1.6% | -26.6% | +2.0% | -0.4% | 56% | 2026-12-13 | c8aeb19 |
| [SHE](SHE/summary_zh.md) | Shenzhen | 2026-12-10 | 2089.8 | 159919.SHE | 5.0% | 9.7% | +3.0% | +10.8% | +5.7% | -5.2% | +6.1% | +5.2% | 12% | 2026-12-13 | c8aeb19 |
| [SHG](SHG/summary_zh.md) | Shanghai | 2026-12-10 | 1550.6 | 510300.SHG | 4.4% | 6.8% | +5.8% | +6.6% | +9.3% | -3.7% | +2.6% | +8.0% | 15% | 2026-12-13 | c8aeb19 |
| [ST](ST/summary_zh.md) | Stockholm | 2026-12-11 | 308.0 | XACT-SVERIGE.ST | 11.6% | 9.4% | +7.9% | +0.2% | +3.0% | -27.6% | +5.7% | +0.6% | 81% | 2026-12-13 | 6c6a114 |
| [SW](SW/summary_zh.md) | Switzerland (SIX) | 2026-12-11 | 172.3 | CSSMI.SW | 9.3% | 9.2% | +5.1% | +4.3% | +3.1% | -27.6% | +1.5% | +0.4% | 48% | 2026-12-13 | 6c6a114 |
| [TO](TO/summary_zh.md) | Toronto | 2026-12-09 | 499.8 | XIC.TO | 10.2% | 9.5% | +2.6% | +2.9% | +4.5% | -15.7% | -1.9% | -0.6% | 93% | 2026-12-15 | 76ee4fd |
| [V](V/summary_zh.md) | TSX Venture | 2026-12-11 | 138.7 | XIC.TO | 10.2% | -23.7% | -6.0% | -34.3% | -2.8% | +0.0% | -8.8% | -12.0% | 36% | 2026-12-13 | 6c6a114 |
| [VI](VI/summary_zh.md) | Vienna | 2026-12-11 | 40.3 | EXXX.XETRA | 10.5% | 10.3% | -2.1% | -0.0% | -3.4% | -9.0% | -2.2% | -4.6% | 74% | 2026-12-13 | 6c6a114 |
| [XETRA](XETRA/summary_zh.md) | Germany (XETRA) | 2026-12-09 | 308.2 | EXS1.XETRA | 9.0% | 8.2% | -1.2% | +0.7% | +1.1% | -15.7% | +2.0% | +0.9% | 80% | 2026-12-13 | c8aeb19 |

注意:每个市场约 40 个变体、多个市场一起看,单个 |t| 在 2-3 之间的结果很可能是运气;非美国数据只有 EODHD 一个来源,没有经过 SEC/FMP 核对,2017 年前退市股覆盖不全(幸存者偏差)。

跳过的市场(回填已完成,但通过股票池规则的普通股少于 50 只或没有数据;退出码 4,meta.json 记为 skipped,`--list-complete --pending` 在 Storage 数据变化前不再列出):BC(BC:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);BUD(BUD:only 15 common stocks with statements after the universe rules (minimum 50),2026-12-14);CM(CM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-15);DSE(DSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);EGX(EGX:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);GSE(GSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);IR(IR:only 37 common stocks with statements after the universe rules (minimum 50),2026-12-14);LIM(LIM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-15);LS(LS:only 46 common stocks with statements after the universe rules (minimum 50),2026-12-13);LU(LU:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-13);LUSE(LUSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);MSE(MSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);NEO(NEO:only 33 common stocks with statements after the universe rules (minimum 50),2026-12-13);PR(PR:only 20 common stocks with statements after the universe rules (minimum 50),2026-12-14);RSE(RSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);SEM(SEM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);USE(USE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);VFEX(VFEX:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);XBOT(XBOT:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);XNAI(XNAI:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);XNSA(XNSA:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);XZIM(XZIM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);ZSE(ZSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-15)。

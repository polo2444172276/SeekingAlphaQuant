# 各市场模型结果对比(自动生成)

由 `scripts/market_models.py` 在每次运行后重写,读取 `data/markets/*/meta.json` 和 `backtest.csv`。主时段 2012 年至今,扣成本,本地货币;基准为各市场的指数 ETF(含股息)。美国结果见 `data/sa_quant_replica/` 和 `data/screen_variants/`(用了 SEC/FMP 数据,口径不同)。

列说明:SB = Strong Buy 等权(全部 >= $50m 有流动性的股票);top20 = 前 20 名;AP = Alpha Picks 仿制(AP 池);SS = Strong Sell;S0 = 巴菲特原始筛选;大盘版 = 最大 N 家中质量≥7、价值≥0.5、市值加权;修正覆盖 = 修正分可计算的比例。

| 市场 | 名称 | 最新价格 | 月均评级股数 | 基准 | 基准年化 | 全部等权年化 | SB vs 等权 | top20 vs 基准 | AP 仿制 vs 基准 | SS vs 等权 | 巴菲特 S0 vs 基准 | 巴菲特大盘版 vs 基准 | 修正覆盖 | 运行日期 | 版本 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [AS](AS/summary_zh.md) | Amsterdam | 2026-12-24 | 65.3 | IAEX.AS | 10.9% | 11.6% | +5.3% | +1.6% | +2.2% | -26.6% | -0.8% | +2.0% | 74% | 2026-12-28 | c79fd06 |
| [AT](AT/summary_zh.md) | Athens | 2026-12-23 | 47.0 | ATG.INDX | 8.2% | 15.6% | +1.4% | +7.9% | +5.1% | -18.2% | -0.2% | +7.7% | 45% | 2026-12-28 | c79fd06 |
| [AU](AU/summary_zh.md) | Australia | 2026-12-24 | 554.9 | STW.AU | 9.4% | 6.1% | +7.0% | +4.5% | -0.1% | -23.2% | +5.7% | +5.0% | 42% | 2026-12-28 | c79fd06 |
| [BA](BA/summary_zh.md) | Buenos Aires | 2026-12-24 | 35.3 | MERV.INDX | 58.4% | 44.7% | +3.8% | -13.7% | -6.1% | +13.0% | +0.0% | -0.1% | 67% | 2026-12-28 | c79fd06 |
| [BK](BK/summary_zh.md) | Thailand (SET) | 2026-12-25 | 376.5 | TDEX.BK | 4.7% | 2.5% | +7.4% | +5.4% | +3.6% | -15.3% | -0.3% | +1.9% | 57% | 2026-12-28 | c79fd06 |
| [BR](BR/summary_zh.md) | Brussels | 2026-12-24 | 79.6 | BEL.BR | 9.0% | 6.4% | +4.5% | -1.9% | +6.0% | -23.6% | +0.7% | +1.2% | 62% | 2026-12-28 | c79fd06 |
| [CO](CO/summary_zh.md) | Copenhagen | 2026-12-23 | 79.4 | SPIC25KL.CO | 12.5% | 15.4% | +1.9% | +3.3% | +4.4% | -12.1% | +2.1% | -4.5% | 90% | 2026-12-28 | c79fd06 |
| [HE](HE/summary_zh.md) | Helsinki | 2026-12-23 | 102.5 | SLGOMXH25.HE | 11.7% | 8.6% | +4.2% | -1.6% | -2.0% | -16.1% | -0.9% | +1.8% | 95% | 2026-12-28 | c79fd06 |
| [HK](HK/summary_zh.md) | Hong Kong | 2026-12-24 | 1168.0 | 2800.HK | 4.2% | -0.1% | +10.0% | +7.6% | +5.7% | -18.6% | +1.2% | +2.4% | 32% | 2026-12-28 | c79fd06 |
| [JK](JK/summary_zh.md) | Indonesia (IDX) | 2026-12-28 | 167.1 | JKSE.INDX | 2.2% | 1.4% | +14.8% | +3.6% | +6.2% | -17.5% | -2.5% | +1.0% | 52% | 2026-12-30 | a0f0dd9 |
| [JSE](JSE/summary_zh.md) | Johannesburg | 2026-12-28 | 137.7 | STX40.JSE | 11.5% | 9.7% | +7.3% | -1.7% | +9.0% | -17.0% | -3.9% | -0.9% | 5% | 2026-12-30 | a0f0dd9 |
| [KAR](KAR/summary_zh.md) | Pakistan (PSX) | 2026-12-24 | 73.4 | KSE100.INDX | 15.6% | 4.4% | -8.0% | -9.9% | -5.9% | -20.6% | -0.9% | -0.3% | 47% | 2026-12-28 | c79fd06 |
| [KLSE](KLSE/summary_zh.md) | Malaysia (Bursa) | 2026-12-24 | 335.6 | 0820EA.KLSE | 3.0% | 1.3% | +9.9% | +5.5% | -5.7% | -25.6% | +4.0% | +1.4% | 22% | 2026-12-28 | c79fd06 |
| [KO](KO/summary_zh.md) | Korea (KOSPI) | 2026-12-28 | 448.6 | 069500.KO | 10.1% | 2.7% | -3.4% | -10.0% | -5.4% | -14.9% | -9.2% | +2.2% | 43% | 2026-12-30 | a0f0dd9 |
| [KQ](KQ/summary_zh.md) | Korea (KOSDAQ) | 2026-12-28 | 611.6 | 069500.KO | 10.1% | -7.3% | -6.3% | -13.1% | -11.4% | -5.2% | -2.8% | -11.5% | 13% | 2026-12-30 | a0f0dd9 |
| [LSE](LSE/summary_zh.md) | London | 2026-12-24 | 678.9 | ISF.LSE | 8.1% | 5.7% | +6.1% | +4.0% | +3.5% | -7.7% | +1.5% | -1.1% | 35% | 2026-12-28 | c79fd06 |
| [MC](MC/summary_zh.md) | Madrid | 2026-12-24 | 107.3 | BBVAI.MC | 9.0% | 10.5% | -1.7% | +3.9% | +3.1% | -10.6% | +3.9% | +1.3% | 65% | 2026-12-28 | c79fd06 |
| [MX](MX/summary_zh.md) | Mexico (BMV) | 2026-12-24 | 61.0 | NAFTRACISHRS.MX | 4.9% | 13.5% | -2.9% | +7.8% | +5.7% | -8.1% | -0.8% | +3.8% | 94% | 2026-12-28 | c79fd06 |
| [OL](OL/summary_zh.md) | Oslo | 2026-12-23 | 146.1 | OBXD.OL | 11.7% | 12.4% | +4.8% | +4.4% | +7.3% | -44.5% | +9.5% | +1.4% | 86% | 2026-12-28 | c79fd06 |
| [PA](PA/summary_zh.md) | Paris | 2026-12-24 | 343.1 | CAC.PA | 9.4% | 5.6% | +4.6% | -3.1% | +1.5% | -27.6% | +2.1% | -0.4% | 56% | 2026-12-28 | c79fd06 |
| [PSE](PSE/summary_zh.md) | Philippines (PSE) | 2026-12-23 | 89.8 | FMETF.PSE | -0.1% | -2.3% | -4.1% | -3.4% | +4.7% | +5.1% | +1.0% | -0.7% | 0% | 2026-12-28 | c79fd06 |
| [SA](SA/summary_zh.md) | Brazil (B3) | 2026-12-23 | 178.6 | BOVA11.SA | 6.9% | 7.0% | +10.8% | +10.5% | +4.6% | -22.9% | +3.1% | +3.7% | 78% | 2026-12-28 | c79fd06 |
| [SHE](SHE/summary_zh.md) | Shenzhen | 2026-12-25 | 2091.2 | 159919.SHE | 5.0% | 9.7% | +3.1% | +12.0% | +5.3% | -5.7% | +5.5% | +6.0% | 12% | 2026-12-28 | c79fd06 |
| [SHG](SHG/summary_zh.md) | Shanghai | 2026-12-25 | 1550.7 | 510300.SHG | 4.4% | 6.9% | +5.9% | +8.3% | +8.4% | -3.7% | +2.2% | +8.3% | 15% | 2026-12-28 | c79fd06 |
| [SN](SN/summary_zh.md) | Santiago | 2026-12-24 | 38.9 | CFMITNIPSA.SN | 4.8% | 5.7% | +3.2% | +1.2% | -2.3% | -7.9% | -2.5% | +0.5% | 85% | 2026-12-28 | c79fd06 |
| [ST](ST/summary_zh.md) | Stockholm | 2026-12-23 | 308.1 | XACT-SVERIGE.ST | 11.6% | 9.4% | +8.2% | +0.2% | +2.7% | -26.8% | +5.7% | +0.6% | 81% | 2026-12-28 | c79fd06 |
| [SW](SW/summary_zh.md) | Switzerland (SIX) | 2026-12-23 | 172.3 | CSSMI.SW | 9.3% | 9.2% | +5.0% | +4.4% | +3.1% | -27.6% | +1.5% | +0.4% | 48% | 2026-12-28 | c79fd06 |
| [TO](TO/summary_zh.md) | Toronto | 2026-12-24 | 500.4 | XIC.TO | 10.2% | 9.6% | +2.8% | +3.1% | +5.3% | -15.5% | -1.9% | +0.2% | 93% | 2026-12-28 | c79fd06 |
| [TW](TW/summary_zh.md) | Taiwan (TWSE) | 2026-12-24 | 834.0 | 0050.TW | 18.0% | 9.2% | +3.9% | -2.0% | -7.8% | -15.5% | -6.5% | +2.2% | 61% | 2026-12-28 | c79fd06 |
| [TWO](TWO/summary_zh.md) | Taiwan (TPEx) | 2026-12-24 | 370.5 | 006201.TWO | 10.7% | 10.3% | -0.7% | -0.2% | +1.6% | -19.6% | +5.0% | +3.4% | 39% | 2026-12-28 | c79fd06 |
| [V](V/summary_zh.md) | TSX Venture | 2026-12-24 | 139.3 | XIC.TO | 10.2% | -23.7% | -5.9% | -34.2% | -1.3% | +1.2% | -8.8% | -12.0% | 36% | 2026-12-28 | c79fd06 |
| [VI](VI/summary_zh.md) | Vienna | 2026-12-23 | 40.3 | EXXX.XETRA | 10.5% | 10.3% | -2.1% | -0.0% | -3.4% | -9.5% | -2.2% | -4.6% | 74% | 2026-12-28 | c79fd06 |
| [VN](VN/summary_zh.md) | Vietnam (HOSE/HNX) | 2026-12-25 | 144.1 | E1VFVN30.VN | 10.4% | 11.3% | -1.3% | +2.2% | +0.9% | -3.3% | +0.0% | +0.0% | 12% | 2026-12-28 | c79fd06 |
| [WAR](WAR/summary_zh.md) | Warsaw | 2026-12-23 | 154.3 | ETFBW20TR.WAR | 8.2% | 6.3% | +8.6% | +4.2% | -5.8% | -12.0% | +2.0% | +1.4% | 43% | 2026-12-28 | c79fd06 |
| [XETRA](XETRA/summary_zh.md) | Germany (XETRA) | 2026-12-23 | 309.7 | EXS1.XETRA | 9.0% | 8.2% | -0.2% | +0.9% | +0.4% | -12.3% | +1.9% | +1.0% | 80% | 2026-12-28 | c79fd06 |

注意:每个市场约 40 个变体、多个市场一起看,单个 |t| 在 2-3 之间的结果很可能是运气;非美国数据只有 EODHD 一个来源,没有经过 SEC/FMP 核对,2017 年前退市股覆盖不全(幸存者偏差)。

跳过的市场(回填已完成,但通过股票池规则的普通股少于 50 只、2012 年后每月评级股票平均少于 30 只或没有数据;退出码 4,meta.json 记为 skipped,`--list-complete --pending` 在 Storage 数据变化前不再列出):BC(BC:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);BUD(BUD:only 15 common stocks with statements after the universe rules (minimum 50),2026-12-28);CM(CM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-15);DSE(DSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);EGX(EGX:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);GSE(GSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);IR(IR:only 37 common stocks with statements after the universe rules (minimum 50),2026-12-28);LIM(LIM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);LS(LS:only 46 common stocks with statements after the universe rules (minimum 50),2026-12-28);LU(LU:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);LUSE(LUSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);MSE(MSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);NEO(NEO:only 33 common stocks with statements after the universe rules (minimum 50),2026-12-28);PR(PR:only 20 common stocks with statements after the universe rules (minimum 50),2026-12-28);RO(Bucharest:only 25.1 rated stocks a month in 2012+ (>= $50m after cleaning; minimum 30: Strong Buy / Strong Sell would hold 1-2 names),2026-12-28);RSE(RSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);SEM(SEM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);USE(USE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);VFEX(VFEX:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-14);XBOT(XBOT:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);XNAI(XNAI:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);XNSA(XNSA:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28);XZIM(XZIM:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-21);ZSE(ZSE:only 0 common stocks with statements after the universe rules (minimum 50),2026-12-28)。

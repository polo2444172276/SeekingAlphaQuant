# EODHD 每日增量更新(scripts/eodhd_daily_update.py)

一次性回填(`scripts/eodhd_backfill.py`)完成后,定时任务改跑每日增量更新,让模型和实盘清单保持最新。
回填脚本保留,只在补漏时手动运行。

## 每天做什么

| 步骤 | 内容 | EODHD 额度 |
|---|---|---|
| 1 上市列表 | 每个交易所 `exchange-symbol-list`:当前在市的普通股;不在股票池里的代码排进新股队列 | 每所 1 |
| 2 价格 | 从该交易所上次更新日的次日起补齐。大交易所用 bulk 模式:先用 5 只参考股确定交易日,再按日调用 `eod-bulk-last-day/{EX}?date=`(价格、拆股、分红各 100);小交易所(3 × 在市股数 < 300 × 天数)或缺口超过 10 个交易日时逐只调用 `eod?from=`、`div?from=`、`splits?from=`(每只 3) | 大所每交易日 300 |
| 3 公司行动 | 新交易日里有拆股或分红的股票,重新抓完整历史(复权价整体变了) | 每只 1 |
| 4 新股 | 完整价格 + 基本面,每次最多 500 只 | 每只 11 |
| 5 财报后基本面 | `calendar/earnings` 取近 30 天的财报日;报告日 + 3 天后(EODHD 要几天才把报表补齐)仍未刷新的,重抓基本面 | 1 + 每只 10 |
| 6 轮换 | 其余在市股票按基本面最旧优先,每天最多 2000 只(`--rotation-max`),只用预留 3000 以上的余额 | 每只 10 |

## Storage 文件和读取规则

- 新价格日:`eodhd/eod/exchange=EX/part-<run>-b0001.parquet`(只有新日期,"partial")
- 重抓的完整历史:`eodhd/eod/exchange=EX/part-<run>-f<n>.parquet`
- 基本面:`eodhd/fundamentals/exchange=EX/part-<run>-e<n>`(财报)/ `-r<n>`(轮换)/ `-n<n>`(新股)
- 状态:`eodhd/daily/state.json`(每所最后更新日、参考股、新股队列、基本面刷新日、待重抓队列、最近 60 次运行报告)

文件名按运行时间排序(回填 `part-<run>-0001` < 同一次运行的 `-b` < `-f`)。所有读取方都走
`seekingalpha_quant/data/eodhd_parts.py`:

- 价格:每只股票取最新的完整历史文件 F,F 覆盖的日期只用 F(旧文件的复权价基准已过时),F 最后一天之后取最新的
  `-b` 行。这样拆股/分红重抓后不会出现人为跳空(`tests/test_eodhd_parts.py`)。
- 基本面:每只股票取 `fetched_at` 最新的一份,同一天取文件名靠后的。

已改用该规则的脚本:`buffett_screen_backtest.load_prices`(market_models、sa_quant_replica、long_short_backtest
都经由它)、`screen_variants_backtest`、`picks_postmortem`、`alpha_picks_verify`、`return_factors_composite`、
`sa_quant_replica` 的 meta / panel / live(只读每只股票最新的基本面)。

## 定时任务

```
# 1) 增量更新(00:13 UTC 后额度重置;退出码 5 = 额度还没重置或不够,30-60 分钟后重试,最多重试到 06:00 UTC)
python scripts/eodhd_daily_update.py --reserve 3000
# 2) 只重跑到期的市场模型:从没建过模、月末后的第一次运行、或周一(周度实盘排名)
for ex in $(python scripts/market_models.py --list-complete --due); do
    python scripts/market_models.py --exchange $ex --scratch $SA_SCRATCH
done
```

`--list-complete --pending` 的含义不变(Storage 文件变了就列出);每日更新后每个市场的文件每天都在变,所以定时任务改用
`--due`。

## 额度和存储估算

- 额度(稳定状态):约 40 个 bulk 交易所 × 300 ≈ 1.2 万,小交易所逐只约 2 千,公司行动重抓约 0.5-2 千,
  财报季基本面 2 千-2 万,轮换 2 万:合计约 3.5-5.5 万 / 天(上限 10 万)。
- 存储(2026-12-15 第一次实跑实测:9629 额度,补了 8 个大所 3-6 个交易日 + 2 个小所,重抓 387 只,上传 34.2 MB,
  其中 bulk 日文件 1.85 MB ≈ 60 KB/交易所/交易日,重抓 32.4 MB ≈ 84 KB/只):稳定状态每天约
  bulk/逐只 3.5 MB + 公司行动重抓约 120 只 × 84 KB ≈ 10 MB + 财报后基本面约 300 只 × 13 KB ≈ 4 MB
  + 轮换 2000 只 × 13 KB ≈ 26 MB,合计约 45 MB/天、约 16 GB/年;`--rotation-max 500` 时约 25 MB/天、9 GB/年。
- 被取代的旧文件不会删除,会一直累积。压缩(把同一交易所的文件合并成一份、删掉旧文件)需要用户明确同意后才能做,
  本脚本不删除任何东西。降低增长最直接的办法是调小 `--rotation-max`。

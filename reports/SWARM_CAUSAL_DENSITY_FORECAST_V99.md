# V99 Swarm-A 时间因果密度预测

## 结果

两日期均完成密度预测冻结与独立评分。历史数据的短期信号在有空间支持的区域可测。Persistence 首小时在 3 月 24 日覆盖 113/120、相对 RMS 7.70%，1 月 4 日覆盖 114/120、相对 RMS 10.28%。六小时覆盖分别为 177/720 和 176/720，条件相对 RMS 为 7.19% 和 10.65%。后两项只覆盖早段，不能解释为完整六小时准确度。两种空间匹配外推的共同样本为零，保留 NA。几何门禁未通过，三种新方法均未开展轨道传播。

| 日期 | Persistence 1 / 3 / 6h 覆盖 | Persistence 条件 1 / 3 / 6h 相对 RMS | 早一圈匹配有效数 |
|---|---|---|---:|
| 03-24 | 94.17% / 49.17% / 24.58% | 7.70% / 7.19% / 7.19% | 0 |
| 01-04 | 95.00% / 48.89% / 24.44% | 10.28% / 10.65% / 10.65% | 0 |

分条件原始误差、绝对 RMSE、MAE、Bias 与对数 RMSE 见 [密度表](../results/swarm_causal_density_forecast_v99/density_metrics.csv)。预测覆盖分母为窗口内名义探针，评分覆盖分母为合格未来标签，两日均有 720 个合格未来样本。所有共同有效掩码均为空。

## 历史隔离与可用性

沿用 V98 两条冻结 TLE 和共同历元 06:59:52 UTC。预测前屏蔽未来 DNSAPOD 密度与 SP3。30 秒 UTC 历史数据均为 04:00:00–06:59:30，360/360 通过质量筛选。复用 V57 的 CDF 精确字节范围读取内核，只读取 density 记录 [480,840)，未读取 density_orbitmean。未来查询位置由冻结原始 TLE 计算，采用与 V98 一致的完整 TEME 状态变换。增加密度评分所需 30 秒探针，不重跑 V98 的六小时 SGP4 评价输出或 RK45。两日期预测及匹配记录 SHA256 均已冻结，之后独立程序验证全 CDF SHA 并读取 [840,1560) 的密度标签。历史密度和元数据哈希另附。

[DNSAPOD 官方目录](https://swarm-disc.github.io/product-catalogue-tools/SW_DNSxPOD_2_.html)给出约 21 天延迟，实际历史可用性无证据，标为 AVAILABILITY_UNVERIFIED。这里验证的是按观测时间隔离的条件性回顾流程。真实试验还需要能够证明 t0 时已发布且覆盖所需时段的密度代理产品、TLE 和驱动。

## 空间支持与纯时间诊断

按 TLE 平均周期回推到最近一圈与较早一圈的历史同相位，使用实际匹配间隔计算外推。每个历史目标时刻仅在连续相邻 30 秒记录间插值，记录源索引、质量标志、时间差及匹配距离。历史 GRS80 大地坐标转到共同 WGS84 大地坐标，查询地方时用 UTC 加经度的平均太阳时近似。经纬度、高度、地方时允许差分别为 5°、30°、15 km 和 1 h。这些为事先选定的工程诊断门槛，未获得物理相关长度验证。第二圈在两日期分别有 659 和 658 个空间拒绝样本，全部涉及经度门槛，其余第二圈样本超出历史窗。轨道相位重复无法消除地球自转造成的经度迁移。接口支持任意积分时刻检查，有限探针已暴露缺口，没有证明在连续状态域内可用。

在主诊断发现覆盖阻塞后，另按用户给定公式做**探索性纯时间对照**。用最后两条历史密度（间隔 30 秒）为输入，先生成并封存独立预测文件，再由评分步骤读取标签。这项对照不使用空间匹配，结果只说明短间隔斜率跨小时延伸的行为，不能进入轨道传播。两日及三个累计窗口均有 100% 共同有效密度值。

| 日期 | 方法 | 1h Log RMSE | 3h Log RMSE | 6h Log RMSE | 6h Relative RMS |
|---|---|---:|---:|---:|---:|
| 03-24 | Persistence | 0.239 | 0.224 | 0.196 | 17.97% |
| 03-24 | TwoFrameLinear | 0.128 | 0.585 | 1.050 | 222.28% |
| 03-24 | LogLinear | 0.201 | 1.047 | 2.312 | 1924.29% |
| 01-04 | Persistence | 0.669 | 0.668 | 0.680 | 44.21% |
| 01-04 | TwoFrameLinear | 0.255 | 0.630 | 0.980 | 207.60% |
| 01-04 | LogLinear | 0.140 | 1.430 | 3.216 | 9067.22% |

首小时对数误差最优方法随日变化。Persistence 两日六小时的 RMSE、相对 RMS、对数 RMSE均较低。该排序只适用于纯时间对照，不适用于无共同有效点的空间匹配。见 [诊断指标](../results/swarm_causal_density_forecast_v99/temporal_only_diagnostic_metrics.csv) 和 [误差曲线](../results/swarm_causal_density_forecast_v99/temporal_only_diagnostic_errors.png)。

## 轨道和成本

C、D、E 均为 BLOCKED_SPATIAL_COVERAGE。A、B、Oracle 只引用 V98 原结果。B 使用历史事后 GFZ 驱动，不纳入因果排名；V99 未发起新的经验密度传播，因而没有把未来 GFZ 数据当作冻结驱动。两日期每组 722 个探针的生成耗时约 0.14–0.18 s，查询循环约 0.105 s，均为本轮密度生成成本。V98 SGP4 约 0.18 s，V98 RK45 约 572–607 s。V99 新积分和 RHS 均为零，无法量化轨道收益、密度误差与轨道误差的一致性或新增传播成本是否值得。见 [轨道状态](../results/swarm_causal_density_forecast_v99/orbit_comparison_status.csv) 和 [实测密度成本](../results/swarm_causal_density_forecast_v99/forecast_resource_usage.csv)。

## 后续准入与复现

结果有工程价值，主要在于明确了预测隔离和连续空间覆盖的验收条件。建议下一轮使用能在已知历史发布日期和驱动条件下冻结的三维背景场，先验收整个传播查询域，再接入 RK45。TIE-GCM 应使用对应的原生 ZG；AI 应提供自身可追溯的几何高度表示。正式外部 ZG 门禁保持，条件性应用仅通过显式工程坐标桥，不能使用未来真实 ZG 补足预测。先以冻结过去驱动的 NRLMSISE-00、SGP4 和背景场自身的持续/趋势基线作共同参考，再比较物理与 AI 的 +1/+3/+6h 密度和轨道结果。保留 ENGINEERING_EXPLORATION、CONDITIONAL_HINDCAST、SYNTHETIC_AERODYNAMIC_PARAMETERS、FORCE_MODEL_INCOMPLETE；正式测试封存保持。

在独立副本复现，原收据为排他写入，保留。
```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -Bu scripts/run_swarm_causal_density_forecast_v99.py
python -Bu scripts/analyze_swarm_causal_density_forecast_v99.py
python -Bu scripts/diagnose_swarm_temporal_density_v99.py freeze
python -Bu scripts/diagnose_swarm_temporal_density_v99.py evaluate
python -Bm unittest discover -s tests -p test_swarm_causal_density_forecast_v99.py
```

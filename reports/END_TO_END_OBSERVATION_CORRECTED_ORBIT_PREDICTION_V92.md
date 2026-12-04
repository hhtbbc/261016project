# V92 第二日期真实观测校正与六小时轨道端到端复验

V92 在预定的 2023-03-24 复用 V91 的五组受控矩阵，检验历史密度校正在第二个窗口的方向和收益。两日都曾用于历史开发。本轮结果属于 `ENGINEERING_REPLICATION`、`CONDITIONAL_HINDCAST`、`EXPOSED_HISTORICAL_DEVELOPMENT_DATE` 和 `PROVISIONAL_SP3_REFERENCED_ORBIT_RESIDUAL`。

## 方法与时间隔离

- 0203 SP3-d/V，IGS20，GPS，L47，8,640 个 10 秒原生历元。冻结时表转换首历元与 HDR UTC 独立吻合。选取 07:00 前最后一个 P/V，即 **06:59:52 UTC**，共同传播至 **12:59:52 UTC**，每 60 秒输出。原生起点转换为 GCRS；以后 SP3 位置和速度只用于计算残差。IGS20 按 V91 的条件假设接入 ITRS。
- 五组共用 H6（EGM2008 40×40 与冻结日月第三体）、RK45 Tight（rtol 1e−12、位置 atol 1e−5 m、速度 atol 1e−8 m/s、max step 15 s），400 kg、Cd 2.2、面积 1 m² 和零 ITRS 风。阻力在每组自身预测状态上实时查询。条件气动参数不代表实物。
- B 使用冻结 GFZ 数据。前日 observed F10.7 为 151.0 sfu，中心 81 日均值 158.67654 sfu，日 Ap 为 73，06、09、12 UTC 桶及其历史支撑完整。C/D 使用作者 DEN 与原生 ZG；E/F 重用 01 UTC 启动的 12 步 Direct 开环预测，继承作者 TLBC 辅助条件，并使用预测状态重建的几何高度。未替换为未来参考 ZG。
- 沿用 Map A 的工程近似。根据 0301 的 GRS80 观测坐标得到地固 XYZ，并用 WGS84 地理纬度及椭球高作为原生字段查询的近似。正式高度门禁保持。密度比较是在相同真实观测点进行，传播期间查询的是各组当前预测卫星位置。
- 只使用 01:00:00–06:59:30 的历史记录（120–839）拟合。两种背景分别估计等权 `b = median(log(rho_obs) − log(rho_bg))`，固定乘数 `exp(0.5*b)`。冻结收据写入以后才能读未来 07:00:00–12:59:30（840–1559）。传播后读取未来观测，分 1/3/6 h 累积窗和 0–1/1–3/3–6 h 区间计算自身和共同掩码指标。 [预注册](../experiments/end_to_end_orbit_prediction_v92/experiment_config.json) · [输入身份](../experiments/end_to_end_orbit_prediction_v92/source_asset_manifest.csv) · [校正收据](../experiments/end_to_end_orbit_prediction_v92/frozen_calibration_parameters.json)

## 实测结果

B–F 各完成一次六小时传播。每条轨迹有 361 个精确参考历元。历史拟合两组各用 720 条合格观测，冻结的 TIE-GCM 乘数为 **1.1007577843**，Direct 为 **1.1257872248**。未来 720 条共同样本上五组均达到 100% 覆盖。A 未运行，本地最新 TLE 历元为 3 月 22 日 20:58:44.398 UTC，本轮按事先规定只接受 3 月 24 日起点前的合法 TLE。

| 方法 | 密度 RMSE（10⁻¹³ kg/m³） | 密度相对 RMS | +1h（m） | +3h（m） | +6h（m） | 轨道 RMS（m） | 纯积分（s） |
|---|---:|---:|---:|---:|---:|---:|---:|
| A SGP4 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| B NRLMSIS 2.1 | 2.141 | 9.08% | 1.527 | 43.657 | 172.615 | 79.312 | 593.75 |
| C TIE-GCM | 2.873 | 12.67% | 1.665 | 47.865 | 178.172 | 82.807 | 583.77 |
| D TIE-GCM＋历史校正 | 3.290 | 15.35% | 1.451 | 41.406 | 152.585 | 71.306 | 584.09 |
| E FourCastDEN Direct | 4.382 | 18.02% | 2.031 | 55.212 | 211.577 | 97.120 | 584.27 |
| F Direct＋历史校正 | 2.552 | 10.61% | 1.661 | 48.072 | 183.835 | 84.561 | 585.97 |

原始 TIE-GCM 的轨道全窗 RMS 大于 NRLMSIS，三个时效的三维残差也均较大。校正 TIE-GCM 在三个时效和全窗轨道 RMS 上均最低，但在全窗密度 RMSE 上排第四。Direct 自身的几何高度方案支持全窗传播。校正后其轨道 RMS 仍高于 B、C、D，全窗密度 RMSE 则低于 C、D。 [密度分窗指标](../results/end_to_end_orbit_prediction_v92/density_comparison_metrics.csv) · [轨道及速度](../results/end_to_end_orbit_prediction_v92/orbit_error_metrics.csv) · [RAC](../results/end_to_end_orbit_prediction_v92/rac_error_metrics.csv)

| 3 月 24 日校正效应 | C→D | E→F |
|---|---:|---:|
| 密度 RMSE 降幅 | −14.51% | +41.75% |
| 密度相对 RMS 降幅 | −21.18% | +41.12% |
| 密度 log RMS 降幅 | −5.76% | +44.33% |
| 全窗轨道 RMS 降幅 | +13.89% | +12.93% |
| 终点轨道残差变化 | −25.59 m | −27.74 m |
| 沿轨 RMS 变化 | −11.47 m | −12.53 m |
| 平均采样阻力幅值变化 | +10.08% | +12.58% |
| 纯积分墙钟变化 | +0.32 s | +1.70 s |

TIE-GCM 校正令前 1 h、前 3 h 的密度 RMSE 从 4.433、3.267 降至 3.791、2.980，六小时却从 2.873 升至 3.290（均以 10⁻¹³ kg/m³ 计）。六小时平均误差从 −0.794 变为 +1.496，同一固定乘数在后段造成过校正。Direct 校正降低三个累计窗的密度 RMSE，且对应轨道残差均减小。密度评价发生在 DNSAPOD 观测位置，沿轨动力学积累取决于各自的轨迹和受力，气动及遗漏受力的误差补偿也可能改变排名。 [成对效应](../results/end_to_end_orbit_prediction_v92/paired_calibration_effects.csv)

## V91 / V92 跨日期对照

| 方法 | 1 月 4 日密度 RMSE（10⁻¹³ kg/m³） | 3 月 24 日密度 RMSE | 1 月 4 日轨道 RMS（m） | 3 月 24 日轨道 RMS（m） |
|---|---:|---:|---:|---:|
| B NRLMSIS | 1.678 | 2.141 | 23.205 | 79.312 |
| C TIE-GCM | 2.267 | 2.873 | 33.417 | 82.807 |
| D TIE-GCM＋历史校正 | 2.359 | 3.290 | 34.026 | 71.306 |
| E Direct | 2.588 | 4.382 | 35.466 | 97.120 |
| F Direct＋历史校正 | 2.651 | 2.552 | 35.831 | 84.561 |

- 两日原始 TIE-GCM 的全窗轨道 RMS 都高于 NRLMSIS。1 月 4 日 +1h 的原始 TIE-GCM 和 Direct 优势未复现。3 月 24 日校正 TIE-GCM 在 +1/+3/+6h 均最低。
- 1 月 4 日两种固定校正均使密度与轨道的全窗 RMS 恶化。3 月 24 日两种校正都改善轨道，只有 Direct 同时改善密度。全窗密度 RMSE 排名从 B–C–D–E–F 变为 B–F–C–D–E，轨道排名从 B–C–D–E–F 变为 D–B–C–F–E。
- 五个共享输入的方法之间，绝对密度 RMSE 与轨道 RMS 的 Pearson 描述值从 **0.974** 变为 **0.579**，Spearman 从 **1.00** 变为 **0.30**。两个暴露窗口不能用于推断全年泛化、显著性或地磁因果关系。 [跨日期同口径表](../results/end_to_end_orbit_prediction_v92/cross_date_comparison.csv) · [中文对照图](../results/end_to_end_orbit_prediction_v92/figures/03_cross_date.svg) · [时效图](../results/end_to_end_orbit_prediction_v92/figures/04_horizons.svg)

## 运行成本和复核

- 主流程 **2,983.7 s**，峰值 RSS **330.4 MiB**。每组 8,666 次 RHS 和在线密度查询。B 的单次在线查询均值约 1.922 ms、P95 2.024 ms；C–F 约 0.920–0.927 ms、P95 0.959–0.963 ms。两组历史校正合计 1.385 s。作者场读准备和接口初始化分别为 0.236 s、0.013 s。Direct 读、解码、重建和初始化合计 0.403 s。
- 历史 Direct GPU 实测加载 1.296 s、读与预处理 0.221 s（不含读取 0.054 s）、12 次 forward 合计 0.353 s。本次 CPU 复用缓存，没有新增 forward。双方缺少同机同任务的场生成测试，因此端到端加速比未测量。 [查询耗时](../results/end_to_end_orbit_prediction_v92/density_query_performance.csv) · [准备成本](../experiments/end_to_end_orbit_prediction_v92/preparation_costs.json)
- 7 项定向自动测试通过。独立复核 36 份受保护 V91 产物、两个 CDF 切片、三个 GFZ 上游文件、冻结乘数、60 行密度指标及五组初态和整窗 SP3、速度、RAC。复算最大 RAC 分量差 1.42×10⁻¹⁴ m 是归约差异。积分器数值路径沿用 V91，V92 未重复 RK45/DOP853 短窗或全窗收敛试验，这项复核不能给出本窗积分误差上界。 [独立复核](../experiments/end_to_end_orbit_prediction_v92/independent_verification.json) · [运行入口](../experiments/end_to_end_orbit_prediction_v92/reproduction.md)

## 里程碑及后续

M1 原型已具备，M2 已完成第二日期条件复验，M4 新增两日期同口径数表、中文图和复现入口。M3 的同机同任务生成效率对比仍待。M5 正式验证仍受外部高度、真实气动、受力完整性、独立参考和封存测试准入约束。V37、V83 和正式 ZG 门禁维持。

下一项优先验证起点前偏差对于不同预报时效是否稳定。预先登记更多合法事件和物理一致的强传统密度/高度基线，同时比较预训练 Direct 与传统基线的同任务成本。当前证据支持保留固定历史校正为候选，并分别验收密度与轨道目标。

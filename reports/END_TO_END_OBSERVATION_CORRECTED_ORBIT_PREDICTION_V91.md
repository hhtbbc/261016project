# V91 真实历史观测校正的 LEO 轨道端到端工程对照

**工程范围：ENGINEERING_EXPLORATION / CONDITIONAL_HINDCAST / PROVISIONAL_SP3_REFERENCED_ORBIT_RESIDUAL。** 对比属于已暴露历史窗下的条件性技术结果。对公式、统一设置与完整表见 [配置](../experiments/end_to_end_orbit_prediction_v91/experiment_config.json)、[准入快照](../experiments/end_to_end_orbit_prediction_v91/formal_gate_snapshot.json)。

## 同一真实日期和共同设置

- 2023-01-04 06:59:52 UTC 至 12:59:52 UTC，六小时，60 秒输出。起点为 07:00 前最后一个 0203 原生 P/V，避免使用未来插值状态并在已有 13:00 大气场之前结束。冻结 GPS/UTC、EOP 和完整 ITRS→GCRS 转换。SP3 用于支撑预检及评价。
- 相同 H6、EGM2008 40×40、日月第三体和 RK45 Tight。所有受控方法同初态、同合成质量 400 kg、Cd 2.2、面积 1 m²、零 ITRS 风。0601 窗内质量为 400.712–400.815 kg，未替换任何方法的共同质量。缺失实际气动和推力、潮汐、SRP、相对论。IGS20 按 ITRS 条件处理。
- 阻力在线取各方法自己的预测位置、速度和时间，使用完整地固相对速度。GRS80 观测坐标先转 XYZ，Map A 显式借用 WGS84 大地纬度和椭球高。保留原生 ZG 守卫和正式外部拒绝。C/D 原生作者高度，E/F 的几何由已保存预测的 TN、DEN、位势 Z 及作者 TLBC 重建；没有未来参考 ZG 替换。
- B 使用 GFZ 前日 observed F10.7 148.5 sfu、中心 81 日均 162.345679 sfu 和 definitive 七项 Ap 组合。作者 TIE-GCM 不重积分。Direct 是 01:00 真实作者状态开始的预训练开环序列。原网络输入为 177 通道和 4 个条件标量，171 通道物理状态在后续步自回归，按作者辅助条件；实际复用约 +6 到 +12 小时段。第 6/12 小时时刻前 8 秒各用相邻小时场内插。 [GFZ 官方数据](https://kp.gfz.de/en/data) · [Direct 历史验证](FOURCASTDEN_TWELVE_HOUR_JAN4_VALIDATION.md)

## 校正隔离

两组独立使用 01:00:00–06:59:30 的 720 条合格 0301 记录。沿用 V35/V36 等权 log 中位数及有效性规则，乘数为 exp(0.5 × median(log 观测 − log 背景))。TIE-GCM 值为 **0.9893969391**，Direct 为 **0.9934046244**。两乘数在未来密度读取前冻结，在整个传播窗固定。对应的空气成分、垂向几何和动力学参数始终固定。未来观测只在传播之后按各方法共有样本和各自掩码评分。 [冻结收据](../experiments/end_to_end_orbit_prediction_v91/frozen_calibration_parameters.json) · [数据访问](../experiments/end_to_end_orbit_prediction_v91/data_access_ledger.csv)

## 实测结果

密度使用未来 720 条共同合格 DNSAPOD 记录，B–F 的自身及共同覆盖均为 100%。轨道使用 361 个同期 SP3 原生时刻，包含初始点。耗时为 RK45 纯积分。

| 方法 | 密度 RMSE kg/m³ | 相对 RMS | log RMS | 1h 轨道 m | 3h m | 6h m | 轨道 RMS m | 耗时 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A SGP4 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| B NRLMSIS 2.1 | 1.678e−13 | 14.70% | 0.13212 | 2.358 | 7.013 | 51.109 | 23.205 | 600.41 |
| C TIE-GCM | 2.267e−13 | 16.61% | 0.17466 | 2.021 | 12.312 | 72.893 | 33.417 | 587.89 |
| D TIE-GCM + 历史观测 | 2.359e−13 | 16.91% | 0.18015 | 2.000 | 12.640 | 74.236 | 34.026 | 591.02 |
| E FourCastDEN Direct | 2.588e−13 | 17.62% | 0.19113 | 1.904 | 13.461 | 77.570 | 35.466 | 591.26 |
| F Direct + 历史观测 | 2.651e−13 | 17.92% | 0.19553 | 1.891 | 13.658 | 78.375 | 35.831 | 595.38 |

A 的本地档案无同期可用 TLE，ETH 有界查询也返回空记录。未用异日、未来或 SP3 拟合 TLE。表中所有完成组均到达同终点，数值组从精确同一个 SP3 历元开始，SGP4 缺席不影响 B–F 同条件比较。 [方法清单](../experiments/end_to_end_orbit_prediction_v91/method_matrix.csv) · [密度指标](../results/end_to_end_orbit_prediction_v91/density_comparison_metrics.csv) · [轨道指标](../results/end_to_end_orbit_prediction_v91/orbit_error_metrics.csv)

NRLMSIS 的全窗密度 RMSE、相对 RMS、log RMS 和轨道 RMS 最小，原始 TIE-GCM 在 +1h 残差更小，且其绝对相对误差 P95 为 28.79%，低于 NRLMSIS 的 32.78%。Direct 可用其自身几何驱动全窗，较 C 的密度 RMSE 高约 14.15%，轨道 RMS 高约 6.13%。这一差异包含密度和几何表示两项，无法单独归因于 DEN。

| 历史校正 | 密度 RMSE 变化 | 轨道 RMS 变化 | 沿轨 RMS 变化 | 平均阻力幅值变化 | 纯积分耗时变化 |
|---|---:|---:|---:|---:|---:|
| C→D | +4.07% | +0.608 m（+1.82%） | +0.607 m | −1.060% | +3.14 s |
| E→F | +2.46% | +0.365 m（+1.03%） | +0.365 m | −0.660% | +4.12 s |

两组历史估计都使密度略降，未来时段原始两组的均值却已偏低。误差变大与轨道残差变大的方向一致，因此未观测到校正收益。+1h 残差的微小下降无法代表全程。沿轨误差占全窗 RMS 的主要部分。工程假设下可能存在密度、气动和遗漏受力的补偿，单一窗口不足以检验未来偏差为何转变或校正是否稳定。 [成对效应](../results/end_to_end_orbit_prediction_v91/paired_calibration_effects.csv) · [RAC 指标](../results/end_to_end_orbit_prediction_v91/rac_error_metrics.csv)

## 数值、资源和复核

- B–F 每组均完成 8,666 次 RHS 和在线密度查询。积分共 2,966.0 s，整次主流程 **3,083.4 s**，峰值单进程 RSS **332.2 MiB**。查询均值为 B 1.927 ms，C/D/E/F 0.909–0.931 ms。查询 P95 和完整耗时另列。耗时来自一次串行运行，3–4 秒校正组耗时差含运行波动。
- 作者场读准备 0.236 s、接口初始化 0.012 s，Direct 读、反归一化、重建与初始化合计 0.417 s，两组历史查询和拟合合计 1.320 s。历史 Direct 真正 12 次 GPU forward 合计 0.358 s，历史模型加载 1.287 s。当前新增推理为零。同日同任务 TIE-GCM 生成成本未测，端到端加速比维持 **END_TO_END_SPEEDUP_NOT_YET_MEASURED**。本轮在线轨道成本受共同力模型主导，无法用缓存读取耗时推断预测加速比。全球场的多卫星分摊属于另一个成本口径。
- C 的新 600 s RK45 Tight 对 DOP853 最大位置差约 8.43 µm，短窗 RK45 与六小时轨迹前缀最大差约 2.76 µm。既有 12h C 类物理场独立高阶对照最大差约 8.4 mm，但本轮没有对每个配对进行六小时双算法复跑。当前数值证据支持分析全窗米级趋势，未给出每个全窗效应的严格误差界。
- 独立复算从已存轨迹和 SP3 重新算位置、速度、RAC，轨道 RMS 最大复算差 7.11×10⁻¹⁵ m。密度 RMS 和两个乘数分别独立复算。时间读口校验历史记录 120–839 与未来记录 840–1559 严格分离。保护日期读取、模型积分、AI 新推理和训练均为零。 [数值验证](../results/end_to_end_orbit_prediction_v91/numerical_validation.json) · [资源](../results/end_to_end_orbit_prediction_v91/propagation_resource_usage.csv) · [独立复核](../experiments/end_to_end_orbit_prediction_v91/independent_verification.json)

## 公司阶段性交付与后续

M1 在单个暴露日期完成经验、物理、AI、历史校正和在线传播原型验证，SGP4 缺失单列。M4 已形成执行入口、真实结果、十张对照图、复现说明和口头汇报稿。M2、M3、M5 仍待。建议下次经授权预先冻结 Mar 24 共窗，复测校正稳定性和一小时优势是否延续到全程。同时设计同机同任务的预训练 Direct 与强传统密度基线成本对照，先给传统预测配备合法的几何高度表示。当前证据优先支持复用已有权重并改进高度与校正稳定性，暂无新增训练的技术依据。

正式 ZG、真实气动、驱动可用性及冻结标签门禁保持。SLR 等外部证据，VAL4 与粒子输运延后。原始 CDF、SP3、点级密度和全状态轨迹本地保留。 [公司汇报](../docs/V91_COMPANY_PROGRESS_REPORT.md) · [图表](../results/end_to_end_orbit_prediction_v91/figures/) · [复现命令](../experiments/end_to_end_orbit_prediction_v91/reproduction.md)

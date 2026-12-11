# V113 Swarm 历史密度校正与 FAST MOD 初态增量

## 共用条件与校正冻结

复用 V112 的 2026-06-21 04:33:02–10:33:02 UTC 历史窗、TLE 初态、definitive GFZ 驱动、编译 40 阶 EGM2008、日月第三体、RK45 Tight 和 361 个输出历元。B0、B3 原始轨迹、配置和共同初态均按 SHA 核对，未重跑。B4 使用同初态和动力学，仅在线密度乘以固定倍率。

ESA 同日 DNSAPOD 0301 原件通过 ZIP CRC、HDR 产品身份和 CDF 字段检查。密度为 GPS 精密定轨反演的瞬时风阻密度，单位 kg/m³，时间为 UTC，坐标由产品 GRS80 椭球地理位置转换至 WGS84。没有使用 orbitmean 字段。HDR 创建时间为 2026-07-27 07:44:19 UTC，晚于实验起点。本次归档版本不具备起点时的实际可用性证据。共同背景是在过去的实际观测位置回查 t0 冻结 MSIS，保留 ENGINEERING_EXPLORATION / CONDITIONAL_HINDCAST / PROVISIONAL_ORBIT_COMPARISON / AVAILABILITY_UNVERIFIED。力学限制继续标记 SYNTHETIC_AERODYNAMIC_PARAMETERS / FORCE_MODEL_INCOMPLETE / PROVISIONAL_EPHEMERIS。 [ESA 产品定义](https://swarm-disc.github.io/product-catalogue-tools/SW_DNSxPOD_2_.html) · [VirES 坐标和数据服务](https://disc.vires.services/hapi/)

固定历史窗口 01:33:02–04:33:02 UTC，右端排除。预登记至少 80% 配对覆盖和至少 6,000 s 有效跨度。实际通过 **360/360** 配对，跨度 **10,770 s**。对观测与背景对数比值取中位数，乘固定收缩系数 0.5 后，得到对数校正 −0.05302425、密度乘数 **0.94835702**。校正参数和共同样本保留 SHA，B4 的每次阻力查询使用自身状态。历史字节读取严格限定在记录 [187, 547)。合成毒化测试覆盖校正窗外数据及截止边界。独立评分入口先核对冻结乘数、轨迹和输入哈希，再读未来原始瞬时密度。 [冻结收据](../experiments/swarm_density_initial_increment_v113/calibration_freeze.json)

## FAST MOD

以同窗实物 SP3/HDR 为准。SP3 记有 IGS08、NAPEOS BAHN、IGS08_1663、ORB:CoN。HDR 命名 GPSANAV_0_、AUXAGPS、AUXACONSC、AUXABUS、AUXASTR、AUXAL1BPC 和 STRANOM_0_。在已归档来源中没有找到足以闭合产品输出物理点的具体证据。ESA 通用 MOD 说明给出 ITRF 概述，缺 FAST 0602 输出 CoM/APC 处理、产品级框架与完整速度桥。B2 维持 BLOCKED_FRAME_REFERENCE_POINT，未执行转换和 1,541 秒接续，B1 亦未执行。英文 ESOC 咨询稿已保存，未发送。 [ESA MOD 说明](https://swarm-disc.github.io/product-catalogue-tools/SW_MODx_SC_1B.html) · [咨询稿](SWARM_FAST_MOD_V113_ESOC_QUERY_DRAFT.md)

## 历史对照

V98 的 2023-01-04、2023-03-24 同 TLE RK45 累计及终点均劣于 SGP4。V102/V103 同窗更新方法沿用对应 SGP4 基准，不能重复计为独立样本。V100 的 2023-03-22 同 TLE 工程对照中，部分 RK45 方法累计与末点均较低。V106 的 SP3 oracle 初态属于不同初态质量诊断，和 SGP4 的数值不能作为同初态优越性证据。V112 的同窗累计与末点排序相反。历史不同密度、初态、物理或计时口径未合并统计胜率。 [只读汇总](../results/swarm_density_initial_increment_v113/historical_comparisons.csv)

## 实际评分

B4 新增一次六小时正式传播，B0/B3 只读复算。评分使用 V112 最终 SP3COM、同一框架与 361 个精确参考历元。复算的 B0/B3 累计 RMS 与历史发布值相差约微米量级。共同起点位置残差 499.52 m，速度残差 0.59319 m/s。

| 方法 | +1 h 累计 RMS m | +3 h 累计 RMS m | +6 h 累计 RMS m | 六小时终点 m |
|---|---:|---:|---:|---:|
| B0 原 MSIS + RK45 | 383.07 | 562.56 | 684.50 | 1116.45 |
| B3 同 TLE + SGP4 | 449.35 | 793.96 | 773.55 | 404.66 |
| B4 校正 MSIS + RK45 | 383.05 | 562.01 | 681.92 | 1109.51 |

B4 相对 B0 在 +1/+3/+6 h 的累计 RMS 分别改善 0.0051%、0.0976%、0.3760%，相对 B3 分别改善 14.75%、29.21%、11.84%。六小时累计误差比 B0 小 2.57 m，终点小 6.94 m，比 SGP4 终点仍大 704.85 m。B4 的六小时 R/A/C RMS 为 80.41/629.80/248.81 m，速度 RMS 为 0.75440 m/s。B0 的 R/A/C 为 80.44/632.58/248.80 m，B3 为 60.99/746.48/193.45 m。 [轨道指标](../results/swarm_density_initial_increment_v113/orbit_metrics.csv)

在 720 个独立留出观测点上，配对覆盖 100%。原 MSIS 到校正 MSIS 的密度 RMSE 从 1.65195×10⁻¹³ 降至 1.43348×10⁻¹³ kg/m³，下降 13.22%；MAE 从 1.38378×10⁻¹³ 降至 1.24176×10⁻¹³ kg/m³，相对 RMS 从 19.99% 降至 15.89%，log RMSE 从 0.17377 降至 0.14252。正偏差从 1.06646×10⁻¹³ 降至 3.79867×10⁻¹⁴ kg/m³。留出观测按时间与校正样本分离；DNSAPOD 与 SP3 可能共享定轨信息。上述密度误差来自相同观测位置，实际轨迹密度在各方法各自位置查询。 [密度评分](../results/swarm_density_initial_increment_v113/density_metrics.csv)

## 沿轨解释与计算成本

起点位置 R/A/C 残差为 +59.21/+484.41/+106.58 m，速度 R/A/C 残差为 −0.45547/−0.07572/−0.37242 m/s。瞬时密切半长轴差 −16.89 m，比轨道能量差 −72.86 m²/s²。能量差提示可能存在相位漂移，两个传播模型之间还有其他力和参数差异。B0/B3 三维误差曲线约在 4 小时 8 分、5 小时 23 分、5 小时 24 分翻转，解释累计与终点排序不同。

相对 B0，B4 在线密度和阻力幅值的输出均值均下降约 5.16%，六小时末点沿轨位置差 −7.24 m。B4 的终点有符号沿轨误差仍为 +1062.39 m，校正产生的轨迹增量远小于现存沿轨偏差。这个同初态单因素对照支持该窗密度改进向轨道的有限转化。对初态缺口、其他动力学误差及跨窗效果仍需独立实测。 [RAC 和初态复算](../experiments/swarm_density_initial_increment_v113/scoring_verification.json)

历史观测读取及配准 0.0118 s，单独倍率计算 0.000245 s，校正阶段总计 0.110 s。B4 无新的初态转换或接续。日志含于核心积分计时，积分 484.16 s，积分后的诊断和输出约 10.30 s，工作进程 494.59 s，峰值 RSS 164.55 MiB。正式传播 8,666 RHS 和密度查询，另有 361 输出密度查询及一次接口预检。V112 B0 进程 486.40 s，包含短窗数值预检；B3 进程 0.284 s。跨次耗时差只能作为工程观察，不能归结为乘法开销。12 项定向和回归测试通过。 [资源](../results/swarm_density_initial_increment_v113/resources.csv)

[位置曲线](../results/swarm_density_initial_increment_v113/position_error.png) · [时效 RMS](../results/swarm_density_initial_increment_v113/horizon_rms.png) · [累计与终点](../results/swarm_density_initial_increment_v113/rms_and_terminal.png) · [有符号 RAC](../results/swarm_density_initial_increment_v113/signed_rac.png) · [留出密度](../results/swarm_density_initial_increment_v113/density_holdout.png) · [精度与成本](../results/swarm_density_initial_increment_v113/accuracy_cost.png)

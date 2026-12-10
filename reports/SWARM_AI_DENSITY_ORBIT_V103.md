# V103 FourCastDEN 与历史 Swarm 校正的第二日期复验

## 比较设计

固定已暴露开发窗口 2023-01-04 06:59:52–12:59:52 UTC。卫星为 Swarm-A（NORAD 39452 / SP3 L47）。A 复用 V98 的 SatChecker/Space-Track 历史 TLE（01-03 13:50:07.695 UTC）直接传播的轨迹。B–E 共用 A 派生的瞬时 GCRS 初态，每组只执行一次 21,600 秒 RK45。SP3 仅用于覆盖检查及评价，使用 361 个精确匹配的 60 秒历元。

B 使用 NRLMSISE-00（pymsis version=0）并固定 1 月 4 日起点的 V91 GFZ 归档向量。中心 81 日均值、起点当日 Ap 和未结束的 06–09 UTC Ap 桶限制业务可用性。C 冻结 06:00 的作者 TIE-GCM DEN/ZG，未读取未来真实 DEN 或 ZG 作为补丁。D 复用 01:00–13:00 已登记的 Direct 开环预测与其 TN、DEN、位势 Z、作者 TLBC 重建几何高度。E 仅对 D 的密度乘以由起点前 720 条合格 DNSAPOD 数据计算的乘数 **0.9934046244395989**，保留 D 的几何高度，固定权重 0.5。校正与 V91 历史收据一致。预测与校正冻结后，评分程序才解码未来观测。C/D 的 2,161 个参考探针通过；本轮复用 V102 通过的局部数值验证，无额外短弧积分。

全部 RK45 沿用 H6、EGM2008 40×40、ERFA 日月第三体、RK45 Tight、400 kg、Cd 2.2、1 m² 和零地固中性风。坐标 A 为条件性映射。历史 GPU 运行的 Direct 使用目标小时辅助输入和条件标量，未反馈未来真实物理状态。历史 TLE、归档驱动及 DNSAPOD 的起点发布时间未证实，保留 RETROSPECTIVE_AUXILIARY_INPUTS、CONDITIONAL_HINDCAST、AVAILABILITY_UNVERIFIED。正式高度、气动和独立验证门禁保持。

[实验资产与初态](../experiments/swarm_ai_density_orbit_v103/asset_receipt.json) · [输入资料审计](../experiments/swarm_ai_density_orbit_v103/input_availability.json) · [校正冻结](../experiments/swarm_ai_density_orbit_v103/calibration_freeze_receipt.json) · [复现命令](../experiments/swarm_ai_density_orbit_v103/README.md)

## 1 月 4 日结果

轨道 RMS 从共同起点累计，密度 RMSE 采用六小时共同掩码，720 个 DNSAPOD 点对 B–E 均有效。

| 组 | +1h 轨道 RMS m | +3h 轨道 RMS m | +6h 轨道 RMS m | +6h 终点 m | 密度 RMSE kg/m³ | 密度 Relative RMS |
|---|---:|---:|---:|---:|---:|---:|
| A SGP4 | 793.32 | 737.67 | 673.87 | 570.59 | — | — |
| B 冻结 NRLMSISE-00 | 995.02 | 1312.84 | 1499.91 | 2230.45 | 3.197e−13 | 26.46% |
| C 作者 TIE-GCM Persistence | 995.16 | 1316.14 | 1514.97 | 2270.62 | 3.934e−13 | 23.45% |
| D Direct | 995.21 | 1316.72 | 1516.93 | 2275.72 | 2.588e−13 | 17.62% |
| E Direct + 历史 Swarm | 995.21 | 1316.79 | 1517.23 | 2276.52 | 2.651e−13 | 17.92% |

SGP4 为六小时轨道最佳。四个 RK45 中冻结 NRLMSISE-00 最佳，Direct 为六小时密度绝对及相对 RMS 最佳。各 RK45 完成 8,666 次 RHS 和 361 次输出诊断查询。三维组逐条查询记录均有效。三项定向测试通过，包含错误日期在密度数组读取前被拒绝、日期绑定和交叉项验算。 [完整轨道指标](../results/swarm_ai_density_orbit_v103/orbit_horizon_metrics.csv) · [密度指标](../results/swarm_ai_density_orbit_v103/density_horizon_metrics.csv) · [密度曲线](../results/swarm_ai_density_orbit_v103/density_comparison.png) · [三维与 RAC](../results/swarm_ai_density_orbit_v103/orbit_3d_RAC.png)

## 跨日期稳定性

下表为候选减基线的六小时 RMS 变化，括号内为改善率，正号表示改善。密度变化单位为 (10^{-13}) kg/m³，轨道变化单位为 m。

| 对照 | 3 月 24 日密度 | 1 月 4 日密度 | 3 月 24 日轨道 | 1 月 4 日轨道 |
|---|---:|---:|---:|---:|
| C/B | +3.603（−94.94%） | +0.737（−23.04%） | −17.25（+0.77%） | +15.06（−1.00%） |
| D/C | −3.015（+40.76%） | −1.346（+34.22%） | −8.32（+0.38%） | +1.96（−0.13%） |
| D/B | +0.587（−15.48%） | −0.610（+19.07%） | −25.58（+1.15%） | +17.03（−1.14%） |
| E/D | −1.829（+41.75%） | +0.064（−2.46%） | +10.56（−0.48%） | +0.30（−0.02%） |
| E/B | −1.242（+32.73%） | −0.546（+17.08%） | −15.02（+0.67%） | +17.33（−1.16%） |
| D/A | — | — | +444.01（−25.20%） | +843.06（−125.11%） |
| E/A | — | — | +454.57（−25.80%） | +843.36（−125.15%） |

Direct 相对物理冻结场的密度改善复现，轨道改善未复现。Direct 相对经验模型的轨道比较反转。历史校正密度改善仅出现在 3 月，两个 TLE 初态窗口的轨道 RMS 均上升。SGP4 两日均有最低六小时 RMS。1 月 D 对 B 的轨道 RMS 增加 17.03 m，其中沿轨 RMS 增加 17.14 m。3 月 D 对 B 的轨道改善也由沿轨主导。两个日期不支持显著性或普遍泛化。 [全时效对照表](../results/swarm_ai_density_orbit_v103/cross_date_comparison.csv) · [改善率图](../results/swarm_ai_density_orbit_v103/cross_date_gains.png)

## 初态及有符号误差

同日 SP3 初态与 TLE 初态使用同一 Direct 缓存、同一校正系数、相同的 H6 配置、气动、容差、几何重建和坐标 A 插值。历史代码和封装不同，V102/V103 的计算进程加载序列化的准备场，轴向插值和评价核相同。1 月、3 月 TLE 相对 SP3 初态的位置差分别为 1,104.57、1,632.48 m，速度差分别为 1.2256、1.7204 m/s。

| 日期/版本/初态 | 原始→校正六小时 RMS m | 终点有符号沿轨 原始→校正 m | 校正轨迹终点位移 m | 平均交叉项 m² | 平均位移平方 m² |
|---|---:|---:|---:|---:|---:|
| 01-04 V91 SP3 | 35.466 → 35.831 | −77.326 → −78.129 | 0.805 | +25.902 | 0.135 |
| 01-04 V103 TLE | 1516.933 → 1517.234 | −2272.704 → −2273.506 | 0.804 | +911.728 | 0.135 |
| 03-24 V92 SP3 | 97.120 → 84.561 | −211.308 → −183.612 | 27.744 | −2439.710 | 157.851 |
| 03-24 V102 TLE | 2205.888 → 2216.448 | +2938.127 → +2965.837 | 27.758 | +46538.529 | 158.021 |

3 月校正推动沿轨增量约 +27.7 m。SP3 初态原误差为负，发生抵消；TLE 初态原误差为正，同向叠加。1 月约 −0.8 m 的校正沿轨增量在两种初态下均与负误差同向。三种时效的矢量分解均闭合，沿轨交叉项主导。现有结果支持优先核查初态、动力学和校正位移的相对方向，无法唯一分离真实气动和遗漏力的贡献。 [初态对照](../results/swarm_ai_density_orbit_v103/initial_state_comparison.csv) · [误差分解](../results/swarm_ai_density_orbit_v103/correction_error_decomposition.csv) · [沿轨曲线](../results/swarm_ai_density_orbit_v103/signed_along_initial_comparison.png)

## 成本与决策

A 复用 V98 实测 0.179 s。B/C/D/E 本轮传播含审计写盘分别为 663.78 / 674.34 / 667.40 / 666.19 s。D 在线平均查询 1.031 ms，P95 1.350 ms，worker 峰值 188.54 MiB。D 的缓存读取/解压约 0.131 s、反归一化 0.053 s、重建 0.034 s，from_saved 实测 0.333 s，校正 0.989 s。传播日志与结果合并计时，分析输出另有实测收据。旧 GPU 收据为加载 1.287 s、12 次 forward 合计 0.358 s。本轮新增 forward 和 TIE-GCM 积分均为零，保留 END_TO_END_SPEEDUP_NOT_YET_MEASURED。 [实测资源](../results/swarm_ai_density_orbit_v103/resource_usage.csv)

保留 SGP4 为工程基线，将 Direct 保留为密度研究候选。下一轮应优先预注册最小的同一历元初态／数值动力学一致性对照，冻结气动并对主要未建模力建立独立量级预算，再判断是否值得投入新的模型训练或同机成本测试。两个窗口的 RK45 六小时绝对残差均大于 SGP4，继续压低密度 RMSE 的优先级有限。

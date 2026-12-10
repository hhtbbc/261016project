# V102 FourCastDEN 与历史 Swarm 校正的同一 TLE 初态联合对照

## 设计和数据隔离

窗口为 2023-03-24 06:59:52–12:59:52 UTC，361 个 60 秒历元。使用已暴露开发日期。A 复用 V98 的 SGP4/WGS72 轨迹并重新核验初态、轨迹 SHA、精确 SP3 历元及历史 RMS。原 TLE 为 ETH 342264，历元 04:15:18.177 UTC，历史发布时间未核实。B–E 使用同一 TLE 完整 TEME→GCRS 瞬时状态。SP3 L47 的 GPS/IGS20/d/0203 已核验。B–E 采用同一 H6、RK45 Tight、400 kg、Cd 2.2、1 m²、零 ITRS 风。SP3 不参与初态或校正拟合。

B 采用 NRLMSISE-00（pymsis `version=0`），固定起点的 GFZ 向量。V98 的 B 随时刻更新向量，因此本轮新传播。C 只读取作者 TIE-GCM 的 06:00 DEN 和 ZG，快照年龄 3,592 秒，使用原生接口层上的垂直对数和水平双线性插值。C 使用作者 TIE-GCM 场资产，V100/V101 使用不同的自有 S7 场。D 使用 SHA 核实的 Direct 01:00–13:00 缓存，通过既有反归一化和 ZG 重建，使用预测 TN、DEN、Z 与作者 TLBC。在传播与评价中从不读取未来真实 DEN/ZG 数组作输入。D 的每次查询需要两预测小时、每小时四列皆有效。未来真实 ZG 与 DEN 毒化测试通过。

E 只读取起点前的 CDF 记录 [120,840)，取 720 个有效配对的中位 log 偏差 0.23696509260663667，固定 `exp(0.5*b) = 1.12578722478176`，独立复现 V92。它仅缩放 D 的密度，保持 D 的预测 ZG。独立评价程序核验冻结收据后，读取未来 CDF 记录 [840,1560)。两段均保存实际字节范围。密度评价同一时间、同一 DNSAPOD 位置；传播沿各组自身轨迹查询。

历史 Direct 为真模型 12 次开环 forward。首帧为 01:00 物理状态；02:00–13:00 使用上一预测作为物理输入。有目标时刻作者 TLBC/ULBC/VLBC、F10.7、F10.7A、Kp 及历法/地磁辅助输入，没有未来真实物理状态反馈。小时来源及标量值逐行留存。B 的中心均值和 Ap 含起点尚未结束的归档依赖，E 的 DNSAPOD 历史观测在起点发布未证实。全部属于 CONDITIONAL_HINDCAST，AI 保留 RETROSPECTIVE_AUXILIARY_INPUTS 和 AVAILABILITY_UNVERIFIED。正式 ZG 基准、真实气动及独立科学门禁保持。

C 和 D 的 2,161 个 SP3 探针与 361 个60秒子集均通过。D 的 120 秒 RK45/DOP853 最大位置差 2.616 µm，达到 0.02 m 局部门槛。预检与正式传播用相同密度查询规则；E 用固定正倍率。 [资产收据](../experiments/swarm_ai_density_orbit_v102/asset_receipt.json) · [起点资料审计](../experiments/swarm_ai_density_orbit_v102/input_availability.json) · [校正冻结](../experiments/swarm_ai_density_orbit_v102/calibration_freeze_receipt.json)

## 密度与轨道结果

同历元的观测位置密度评分共有 720 个有效点，全部方法和自身掩码均 100% 覆盖。下表轨道 RMS 是含 t0 的累计 RMS，密度列用六小时共同掩码。

| 方法 | +1h 轨道 RMS m | +3h 轨道 RMS m | +6h 轨道 RMS m | 六小时终点 m | 密度 RMSE kg/m³ | 密度 Relative RMS | 密度 Log RMS |
|---|---:|---:|---:|---:|---:|---:|---:|
| A SGP4 | 1649.16 | 1648.07 | 1761.88 | 2052.74 | — | — | — |
| B 冻结 NRLMSISE-00 | 1551.22 | 1856.83 | 2231.47 | 3010.60 | 3.794e−13 | 18.34% | 0.1620 |
| C 作者 TIE-GCM Persistence | 1550.98 | 1852.55 | 2214.21 | 2969.35 | 7.397e−13 | 33.79% | 0.3418 |
| D Direct | 1550.93 | 1851.13 | 2205.89 | 2939.56 | 4.382e−13 | 18.02% | 0.2042 |
| E Direct + 历史 Swarm | 1551.03 | 1853.60 | 2216.45 | 2967.30 | 2.552e−13 | 10.61% | 0.1137 |

C 相对 B 的六小时轨道 RMS 改善 0.77%，但密度 RMSE 增加 94.94%。D 相较 C 同时降低密度 RMSE 40.76% 和轨道 RMS 8.32 m（0.38%）。D 相较 B 的轨道 RMS 降 25.58 m（1.15%），但密度绝对和对数 RMSE 分别高 15.48% 和 26.07%，相对 RMS 略低。E 相较 D 的密度 RMSE 降 41.75%，轨道 RMS 却增加 10.56 m（0.48%），终点误差增加 27.75 m。E 仍较 B 的密度 RMSE 低 32.73%、轨道 RMS 低 0.67%。两组 AI 的首小时 RMS 均比 SGP4 低约 5.95%，六小时却分别高 25.20%（D）和 25.80%（E）。最终 SGP4 的六小时残差最小。

D 对 B 的六小时沿轨 RMS 下降 25.60 m，E 对 D 增加 10.57 m，沿轨主导两组变化。两组 AI 相较 SGP4 的六小时沿轨 RMS 分别高 449.49 m 和 460.06 m。不同密度方案之间的轨道差距是数十米，而共同 TLE 初态距 SP3 约 1.63 km。相同初态使 B–E 内的相对变化可归于各密度输入方案。A 与 B–E 的动力学不同，当前实验无法把其绝对差距分解成密度、初态和未建模力的各自贡献。密度是在观测轨迹评分，积分阻力取当前预测状态；合成气动、零风和力模型缺项可能与密度误差补偿，尚未隔离其贡献。DNSAPOD 与 SP3 存在 POD 处理依赖。

[密度指标](../results/swarm_ai_density_orbit_v102/density_horizon_metrics.csv) · [轨道指标](../results/swarm_ai_density_orbit_v102/orbit_horizon_metrics.csv) · [全时效配对表](../results/swarm_ai_density_orbit_v102/paired_comparison.csv)

## 成本与原型交付

四个 RK45 各完成 8,666 次 RHS 和 361 次输出诊断查询，均有效。三个三维组的完整时空审计逐条通过。A 历史实测 0.175 s 含坐标变换。B/C/D/E 本轮传播含审计写盘分别为 669.48 / 674.97 / 659.90 / 666.00 s，在线查询平均分别为 1.086 / 0.552 / 1.036 / 1.049 ms，P95 为 1.436 / 0.722 / 1.365 / 1.394 ms。并行进程资源条件和求解开销影响墙钟，不能把几个百分点差异归为密度查询本身。正式传播写盘和积分时间合并计时，各组保存的字节数另记。D worker 峰值 RSS 188.11 MiB，准备 D 含短示例过程峰值 274.84 MiB。

本轮 Direct 的 from_saved 端到端 0.408 s。其中剖析记录 NPZ 成员读取/解压 0.133 s、反归一化 0.048 s、ZG 重建 0.042 s；封存 prepared 场后正式 D worker 初始化 0.051 s。历史校正耗时 0.941 s。旧 GPU 收据中模型加载 1.296 s、输入预处理 0.221 s、12 次 forward 合计 0.353 s，推理峰值显存 allocated 331 MB、reserved 1.208 GB。本轮新增 forward 和 TIE-GCM 积分均为零，完整物理与 AI 场生成成本未同机同任务测量，保留 END_TO_END_SPEEDUP_NOT_YET_MEASURED。

可以交付可运行、可复现的五路条件性技术原型、四张结果图及控制初态下的量化精度和实际使用成本。现有证据支持保留未校正 Direct 作为 RK45 候选，也支持保留 SGP4 作为快速基线。后续优先在预定窗口复核密度校正对沿轨的影响，独立核实可用驱动和主要气动/受力项；同机评测独立于本轮在线成本。独立样本、实时可用性与业务优越性仍待验证。

[实测资源](../results/swarm_ai_density_orbit_v102/resource_usage.csv) · [观测密度曲线](../results/swarm_ai_density_orbit_v102/density_comparison.png) · [3D 残差曲线](../results/swarm_ai_density_orbit_v102/orbit_position.png) · [RAC 图](../results/swarm_ai_density_orbit_v102/orbit_RAC.png) · [精度与成本](../results/swarm_ai_density_orbit_v102/accuracy_and_cost.png) · [复现命令](../experiments/swarm_ai_density_orbit_v102/README.md)

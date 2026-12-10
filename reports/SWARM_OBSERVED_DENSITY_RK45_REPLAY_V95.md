# V95 Swarm-A DNSAPOD 沿轨密度回放与 RK45 轨道传播

工程标签：ALONG_TRACK_OBSERVATION_REPLAY、HINDCAST、PROVISIONAL、SYNTHETIC_AERODYNAMIC_PARAMETERS、FORCE_MODEL_INCOMPLETE、PROVISIONAL_EPHEMERIS。

## 数据与对照设计

2023-03-24 06:59:52 UTC 采用 Swarm-A 0203 的原生 P/V 初始化，GPS→UTC 按冻结时间表且与 HDR 首历元对照。转换后的同一 GCRS 初态逐字节 SHA 与 V92 一致。计划运行至 12:59:52 UTC，间隔 60 秒。0301 质量审核通过主窗 720 条，另两条邻接观测（06:59:30、13:00:00）仅提供端点线性插值支撑。共 722 条 flag=0、密度正且有限。GRS80 坐标转地固 XYZ，与同 UTC 的 IGS20 SP3 插值位置相差 4.42 m RMS、8.66 m P95，最高 10.48 m。SP3 插值仅用于产品一致性审计。 [输入质量](../experiments/swarm_density_orbit_replay_v95/data_quality.json)

| 组别 | 密度输入 |
|---|---|
| E0 | 无阻力 |
| E1 | NRLMSISE-00 实时查询各自传播位置 |
| E1R | 在同一 0301 实测位置及时间计算 NRLMSISE-00，按邻接观测时刻线性回放 |
| E3 | 同一时间节点的 DNSAPOD 观测密度线性回放 |

E1/E1R 共用 pymsis 的 `version="0"`、冻结 GFZ F10.7、中心 81 日均量和 definitive Ap；V92 用的是 NRLMSIS 2.1，故其误差仅作为历史背景。E1R 用 0301 坐标经地固 XYZ 转到 MSISE 所需的 WGS84 经纬高，E1 在预测 GCRS 状态变换后的地固位置查询。E1R/E3 的密度输入随时间，阻力方向和速度大小沿各自预测轨迹计算。严格拒绝外推、无效节点、跨空档和静默填充。现有 TLE 未发现同日合格记录，SGP4 不可用。

公共动力学为 H6、EGM2008 40×40、ERFA 日月、冻结 EOP 与完整 GCRS/ITRS P/V，RK45 Tight（rtol 1e−12，位置 atol 1e−5 m，速度 atol 1e−8 m/s，max step 15 s）。合成气动为 400 kg、Cd 2.2、面积 1 m² 和零 ITRS 风。600 秒数值对照使用同一动力学和输入，沿用既有 2 cm 单轨差与 1% 配对响应差门槛。

## 600 秒实测与六小时准入

四组各完成一次 600 秒 RK45 和一次 DOP853，均输出 11 个精确 SP3 历元。RK45 各 44 个接受步和 266 次 RHS，有阻力的三组均 266 次有效 RHS 密度查询。积分及输出诊断共约 **232.24 秒**，峰值 RSS **159.83 MiB**。独立复核了八条轨迹 SHA、逐点 SP3 残差、RAC 投影、阻力公式、原始节点权重和数值门槛。6 项测试通过。

**六小时矩阵 BLOCKED。** 单轨 RK45/DOP853 最大位置差均不超过 8.40 µm，通过 2 cm 门槛。六个配对中五个通过。E1–E1R 的 DOP853 最大配对响应只有 **1.166 µm**，变更求解器引起的配对差 **0.437 µm**，占 **37.49%**，超出冻结的 1%。同密度模型的在线与回放路径在短窗几乎重合，该差量没有达到预设相对数值分辨条件。E3–E1R 的配对相应为 1.696 mm，求解器敏感性 0.023 µm，虽通过，其余门禁仍须独立满足。未调容差或重试，+1/+3/+6 h 均为 N/A。 [门槛实测](../experiments/swarm_density_orbit_replay_v95/numerical_validation.json) · [复核](../experiments/swarm_density_orbit_replay_v95/independent_verification.json)

| 组别 | 600 s 三维 RMS（m） | P95（m） | 终点（m） | R/A/C RMS（m） |
|---|---:|---:|---:|---|
| E0 | 0.07883555 | 0.150060 | 0.166881 | 0.04169 / 0.05512 / 0.03794 |
| E1 | 0.07102190 | 0.135546 | 0.151110 | 0.05303 / 0.02872 / 0.03752 |
| E1R | 0.07102173 | 0.135546 | 0.151110 | 0.05303 / 0.02872 / 0.03752 |
| E3 | 0.07103484 | 0.135543 | 0.151082 | 0.05261 / 0.02949 / 0.03752 |

短窗 E3 相较 E1R 三维 RMS 增加 **0.01846%**，相较 E1 增加 **0.01822%**。尽管终点残差略降，沿轨 RMS 比 E1R 高约 0.78 mm，抵消径向 RMS 约 0.42 mm 的改善。E1 相较 E0 的 RMS 下降 **9.91%**，主要来自沿轨残差减少。E3 的短窗平均密度和阻力幅值均较 E1R 低约 1.6%，11 个输出点的密度与阻力幅值同向变化。短窗差异不能代表六小时精度，也不能排除气动参数或受力误差的补偿。 [误差](../results/swarm_density_orbit_replay_v95/orbit_metrics.csv) · [改善率](../results/swarm_density_orbit_replay_v95/orbit_improvement.csv) · [RAC 曲线](../results/swarm_density_orbit_replay_v95/rac_error.png)

## 密度评价与解释边界

在计划六小时窗可用的 720 个独立时间节点上，E1R 对 DNSAPOD 的密度 RMSE 为 **1.972×10⁻¹³ kg/m³**，相对 RMS **9.25%**，P95 绝对相对误差 **19.02%**。这是节点密度对照。E3 在节点重现观测值属于回放构造结果。该模式不提供偏离参考轨迹后的三维密度，使用了预报起点后的观测，也不能证明真实未来预测能力。DNSAPOD 为 POD 反演产品，与 SP3 可能共享处理信息。合成气动、遗漏受力、单日期和未闭合的正式高度准入均限制结论。 [密度指标](../results/swarm_density_orbit_replay_v95/density_node_metrics.json) · [短弧密度与阻力图](../results/swarm_density_orbit_replay_v95/density_and_drag.png)

## 复现与恢复条件

本次一次性执行锁和失败记录保留。正式运行命令已执行一次，分析仅重读已保存轨迹。原始 CDF、SP3、密度节点、完整轨迹及逐次查询日志保存在项目本地。报告、代码、摘要和小图提交。数值失败后下一轮应先另行授权并预注册如何处理在线与回放的微米级弱响应，再独立验收。现有门槛保持，V95 未启动下一阶段。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
timeout --signal=INT 10800 python -Bu scripts/run_swarm_density_orbit_replay_v95.py
python -Bu scripts/analyze_swarm_density_orbit_replay_v95.py
python -B tests/test_swarm_density_orbit_replay_v95.py
```

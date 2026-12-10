# V96 Swarm-A 观测密度回放六小时轨道对照

沿用 ALONG_TRACK_OBSERVATION_REPLAY、HINDCAST、PROVISIONAL、SYNTHETIC_AERODYNAMIC_PARAMETERS、FORCE_MODEL_INCOMPLETE 和 PROVISIONAL_EPHEMERIS。DNSAPOD 提供沿参考轨道的密度序列，实验回放了起点后的观测。产品处理血缘、合成气动、受力漏项及已暴露历史日期限制结论，正式科学门禁保持。

## 范围与冻结数值依据

3 月 24 日主比较为 E3 对 E1R 和 E3 对 E1。E3 使用实测 DNSAPOD 密度。E1R 在相同 0301 位置和时间节点计算 NRLMSISE-00，沿时间回放。E1 在积分状态的地固位置在线查询 NRLMSISE-00。回放只在原始相邻的两个有效 30 秒节点间线性插值。各自预测轨迹决定阻力相对速度。相同初态、H6、RK45 Tight、零 ITRS 中性风及 400 kg、Cd 2.2、面积 1 m² 保持不变。

V95 的 E3–E1R、E3–E1 短弧数值准入通过，V96 复用证据，未重跑短弧。V95 全矩阵失败的历史状态保持。E1–E1R 的短弧敏感性 **37.49%**，标为 `SECONDARY_NUMERICALLY_UNRESOLVED`，本轮不作该配对的精度主张。1% 配对响应与 2 cm 单轨门槛原样保留。E0 仅有 V95 的 600 秒结果，V96 未增加六小时 E0。 [准入与配置](../experiments/swarm_density_orbit_replay_v96/experiment_config.json)

两个计划窗口均取各日 06:59:52 UTC SP3 原生 P/V 至 12:59:52 UTC，60 秒输出，361 个精确历元。3 月 24 日直接使用 V95 已通过的 722 个节点，包括两端插值支撑。1 月 4 日使用本地 V91 的 0301/0203 及冻结 GFZ 驱动，日期不同且同为已暴露历史数据。3 月 24 日短弧数值证据没有假定可代替 1 月 4 日当日的独立求解器验收。

## 3 月 24 日主要结果

| 累计时效 | E1 三维 RMS（m） | E1R 三维 RMS（m） | E3 三维 RMS（m） | E3 相对 E1R 改善率 |
|---|---:|---:|---:|---:|
| +1h | 1.160786 | 1.160804 | 1.157759 | +0.262% |
| +3h | 17.081276 | 17.082753 | 17.855214 | −4.522% |
| +6h | 72.032790 | 72.042031 | 74.692383 | −3.679% |

E3 在首小时的 RMS 略低，终点残差却比 E1R 高约 0.022 m。至六小时，E3 比 E1R 的整体 RMS 高 2.650 m，沿轨 RMS 高 2.644 m，终点残差高 6.664 m。E3 相对在线 E1 的六小时 RMS 增加约 3.69%。E3 的 361 点平均密度比 E1R 低约 1.01%，按 60 秒输出做梯形积分的阻力幅值累计量分别为 0.00811364 与 0.00819696 m/s。这个量描述阻力大小的时间累计，轨道方向响应还取决于各瞬时力方向和轨迹。

[逐时效全指标](../results/swarm_density_orbit_replay_v96/orbit_horizon_metrics.csv) · [改善率](../results/swarm_density_orbit_replay_v96/orbit_improvement.csv) · [轨道与 RAC 曲线](../results/swarm_density_orbit_replay_v96/2023-03-24_orbit.png) · [密度与阻力曲线](../results/swarm_density_orbit_replay_v96/2023-03-24_density_drag.png)

## 1 月 4 日第二日期复验

本地原始 0301、0203/HDR 与 V91 资产清单 SHA 相符。观测按 30 秒连续读取，含 720 个主窗点和两端的包围支撑点，722 条均通过质量和正值筛选。两组使用原始 SP3 的 GCRS 初态，初态向量 SHA 与 V91 一致。NRLMSISE-00 使用 V91 既有冻结 GFZ 支撑，本轮没有下载。 [1 月 4 日运行身份](../experiments/swarm_density_orbit_replay_v96/2023-01-04_inputs.json)

| 累计时效 | E1R 三维 RMS（m） | E3 三维 RMS（m） | E3 相对 E1R 改善率 |
|---|---:|---:|---:|
| +1h | 1.019190 | 0.755843 | +25.839% |
| +3h | 2.238846 | 4.603537 | −105.621% |
| +6h | 15.372682 | 29.198034 | −89.935% |

六小时沿轨 RMS 从 15.237 m 升至 29.069 m，终点误差从 33.605 m 升至 63.025 m。三个时效的改善方向与 3 月 24 日相同，但首小时收益和后段代价均更大。E3 相比 E1R 的平均密度约低 15.6%，按输出采样的阻力幅值积累由 0.00540737 降到 0.00456336 m/s。计划窗 720 个观测节点上，E1R 密度相对 RMS 为 25.04%。E3 回放在观测节点的差为零是构造结果。

观察到的共同点是两日 E3 的平均密度与累计阻力幅值低于 E1R，而后期沿轨残差更大。这提示轨道得分受到阻力误差与其他动力学误差的累积和补偿。该对照固定了气动系数和力模型，无法分离姿态、真实迎风面积、Cd、产品反演误差或遗漏受力的贡献。两日结果支持沿轨回放工程可行性，但未显示 E3 相对 NRLMSISE-00 的六小时改善。 [1 月 4 日 RAC](../results/swarm_density_orbit_replay_v96/2023-01-04_orbit.png) · [密度与阻力](../results/swarm_density_orbit_replay_v96/2023-01-04_density_drag.png)

## 六小时高阶数值复核

3 月 24 日 E3 与 E1R 各完成一条同条件六小时 DOP853。与 RK45 对应轨迹的最大三维位置差分别为 **2.041 mm** 和 **2.036 mm**。DOP853 的 E3–E1R 最大配对响应为 **6.665 m**，更换求解器引起的配对向量差最大为 **5.040 µm**，占 **0.0000756%**。该配对按原 2 cm 和 1% 门槛通过。DOP853 的六小时 RMS 为 E1R 72.041145 m、E3 74.691494 m，改善率 **−3.67894%**，与 RK45 的 **−3.67890%** 一致。此复核仅覆盖 3 月 24 日 E3/E1R，未提升 E1–E1R 次要诊断或验证 1 月 4 日长弧的求解器敏感性。 [高阶数值收据](../experiments/swarm_density_orbit_replay_v96/march_long_dop853.json)

## 实施、独立复核与复现

共运行 **五条六小时 RK45 和两条六小时 DOP853**。RK45 每条 1,444 个接受步、8,666 次 RHS 密度查询，DOP853 每条 1,444 步、21,662 次 RHS 密度查询。全部成功，另保留了输出历元查询及逐次插值、阻力和相对速度日志。主执行墙钟 **6,001.24 s**，峰值 RSS **157.47 MiB**。每条轨迹的完整 P/V、内部步长和查询日志留在本地。

独立复核七条轨迹的 SHA、原生 UTC、初态、SP3 RAC、阻力公式及回放插值，输出 21 行累计时效指标。五项 V96 定向测试通过。没有复跑 V95 短弧。V95 的失败锁与历史结果保留。 [查询复核](../results/swarm_density_orbit_replay_v96/density_query_audit.csv) · [资源记录](../results/swarm_density_orbit_replay_v96/propagation_resource_usage.csv) · [独立核验](../experiments/swarm_density_orbit_replay_v96/independent_verification.json)

实际命令如下。在已完成的本地实验目录中，独占锁会拒绝重跑。复现须在另获授权的独立实例准备相同的本地资产和三个新目录。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
timeout --signal=INT 10800 python -Bu scripts/run_swarm_density_orbit_replay_v96.py --long-dop853
python -Bu scripts/analyze_swarm_density_orbit_replay_v96.py
python -B tests/test_swarm_density_orbit_replay_v96.py
```

本轮结论限定为两日期条件回溯。在相同动力学和气动假设下，观测密度能够完整驱动六小时传播；相较同轨 NRLMSISE-00，两日首小时有改善，全六小时均恶化。未启动后续实验。

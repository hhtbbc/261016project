# V105 EGM2008 静态重力截断阶次验证

## 实验设计与准入

在 2023-03-24 和 2023-01-04 两个开发窗口复用已冻结的 V98 TLE 与 V102/V103 的原始瞬时 GCRS 状态。三组均在 06:59:52 UTC 起步、60 秒输出、六小时共 361 个精确 SP3 评价点。SGP4 和 40 阶 RK45 使用既有轨迹。90 阶组使用同一 H6 公共力模型并显式注入唯一的静态地球重力分量。NRLMSISE-00、起点冻结驱动、ERFA 第三体、400 kg/Cd 2.2/1 m²、零 ITRS 中性风及 RK45 Tight 均沿用原协议。未来 SP3 仅在传播结束后供分析读取。

ICGEM 官方前缀请求通过 HTTP 206 返回字节范围 0–450559，程序读至 (90,90) 完整行后即关闭响应，应用读取并保留 440,120 字节、4,184 条官方系数。源头部为 EGM2008、GM 3.986004415e14 m³/s²、参考半径 6,378,136.3 m、fully_normalized、tide_free。0–40 阶与旧模型逐项一致，1 阶按官方地心约定置零。[来源收据](../experiments/swarm_high_degree_gravity_v105/gravity_source_receipt.json)

新内核直接递推归一化 Cartesian solid harmonics，同时求解析笛卡尔梯度。完整算入 C00，从 ITRS 旋回 GCRS。高阶归一化在递推中计算，不需要构造阶乘或除以极点经度因子。40 阶回归最大势差 7.45e−9 m²/s²、最大加速度差 3.77e−15 m/s²。90 阶在 21 个非极点状态与独立 SHTOOLS 的最大向量差 7.83e−14 m/s²，精确两极用 Legendre 端点解析式核验，最大差 5.33e−15 m/s²。固定轨迹微基准的高阶加速度差信号约 2.78e−6 m/s²。120 秒 RK45/DOP853 的最大位置差 2.76 µm，通过预先固定的 0.02 m 门槛。4 项定向测试通过。

冻结预算为单弧 1800 s 和 4096 MiB RSS。完整 RHS 预估 434.53 s/弧，读取未来 SP3 前已冻结采用 90 阶。最初验证命令缺少演示气动对象所需的 provenance 参数，修正后通过预检，失败日志保留，尚未执行任何传播时发生。 [冻结配置](../experiments/swarm_high_degree_gravity_v105/experiment_config.json) · [数值核验](../experiments/swarm_high_degree_gravity_v105/gravity_validation.json) · [复现入口](../experiments/swarm_high_degree_gravity_v105/README.md)

## 同期气动和机动证据

从 ESA 获取 3 月 24 日 Swarm-A SC_ADYN、STRAATT 各一个 0601 产品，共 6,416,263 ZIP 字节。成员 CRC32、SHA256、CDF 版本及时间字段已核验。六小时半开区间内各有 21,600 条记录。SC_ADYN 质量为 **400.345–400.447 kg**。按质量单因素缩放演示阻力约降低 0.086%–0.112%，区间不是质量测量不确定度。STRAATT 的 21,600 条四元数均有限，Maneuver_Id 原码 4 共 2,325 条。同期 SC_ADYN 的 dt_thr 和名义 f_thr 非零行数均为 0。1 月复用记录中，361 个最新过去样本的质量为 400.717–400.808 kg，六小时内 dt_thr 非零有 49 条，名义 f_thr 非零为 0。

原码和开启时间不构成实际净推力证据。仍缺少 0601 适用的姿态分量及质量码说明、经验证的机动字典、有效面积和配套 Cd/参考面积。面积向量未被用作实际迎风面积。以上资料不进入本轮传播。 [3 月 24 日 SC_ADYN](https://swarm-diss.eo.esa.int/?do=download&file=swarm%2FLevel1b%2FLatest_baselines%2FSC_xDYN%2FSat_A%2FSW_OPER_SC_ADYN_1B_20230324T000000_20230324T235959_0601.CDF.ZIP) · [3 月 24 日 STRAATT](https://swarm-diss.eo.esa.int/?do=download&file=swarm%2FLevel1b%2FLatest_baselines%2FSTRxATT%2FSat_A%2FSW_OPER_STRAATT_1B_20230324T000000_20230324T235959_0601.CDF.ZIP) · [产品证据收据](../experiments/swarm_high_degree_gravity_v105/aerodynamic_evidence_status.json)

构建记录。第一次 GCC 调用先于环境激活，未显式限定编译器临时目录。随后在项目内 TMPDIR 重编译并确认二进制逐字节相同，原传播二进制未替换。

## 轨道精度与单因素响应

下表每格为 +1 / +3 / +6 小时累计三维位置 RMS，单位 m。

| 日期 | SGP4 | B40 | B90 |
|---|---:|---:|---:|
| 2023-03-24 | 1649.16 / 1648.07 / 1761.88 | 1551.22 / 1856.83 / 2231.47 | 1550.48 / 1857.08 / 2233.55 |
| 2023-01-04 | 793.32 / 737.67 / 673.87 | 995.02 / 1312.84 / 1499.91 | 995.26 / 1315.56 / 1504.55 |

3 月 90 阶在首小时比 40 阶改善 0.74 m，三小时起反转，六小时累计恶化 2.08 m（0.093%），终点残差增加 4.05 m。1 月三个时效均恶化，六小时累计恶化 4.64 m（0.309%），终点增加 12.62 m。沿轨 RMS 分别增加 2.09 m 和 4.60 m。相对于 SGP4，两个日期六小时 RMS 分别多 471.67 m 和 830.67 m。

| 日期 | 固定状态 90−40 阶加速度差 RMS / P95 / 最大 (m/s²) | B90−B40 轨迹位置差 RMS / 最大 (m) | 终点沿轨差实际 / Hill (m) |
|---|---:|---:|---:|
| 2023-03-24 | 3.56e−6 / 6.63e−6 / 1.44e−5 | 3.14 / 7.24 | +4.09 / +6.08 |
| 2023-01-04 | 3.39e−6 / 6.68e−6 / 1.59e−5 | 5.13 / 12.82 | −12.64 / −12.91 |

固定状态加速度差的径向 RMS 最大，实际 SP3 残差增量主要体现在沿轨。两日沿轨新增加速度的最强 FFT 网格周期约 2.33 和 2.06 分钟，接近 60 秒采样的 Nyquist 极限，可能存在混叠，不能据此识别物理周期。Hill 响应使用固定 B40 轨迹、60 秒力样本和常 n 近圆轨道，复现两日终点沿轨差的符号和量级。差值不是相对于无限阶真值的误差，也不能证明重力截断收敛。90 阶包含更多已登记引力系数，SP3 残差仍可能因初态、气动或遗漏力的补偿关系而增大，本轮无法单独识别这一补偿。

作为量级对照，V102/V103 在原始初态切换至 Direct 对经验模型的六小时 RMS 影响约为 25.58 m 改善和 17.03 m 恶化。V104 对 Direct 的初态适配影响约 131.90 m 改善和 1844.77 m 恶化。高阶静态重力的两日 RMS 影响小于这两类改动，也不足以解释与 SGP4 的差距。

[分时效与 RAC 指标](../results/swarm_high_degree_gravity_v105/orbit_horizon_metrics.csv) · [配对改善](../results/swarm_high_degree_gravity_v105/paired_comparison.csv) · [加速度差图](../results/swarm_high_degree_gravity_v105/acceleration_increment.png) · [三维误差图](../results/swarm_high_degree_gravity_v105/position_residual.png) · [沿轨图](../results/swarm_high_degree_gravity_v105/signed_along_track.png)

## 效率、验证和技术决策

同状态微基准的引力内核均值为旧 40 阶 17.43 ms、归一化编译 40 阶 54.10 µs、归一化编译 90 阶 106.74 µs。固定状态下同内核增加阶次约为 1.97 倍开销，编译实现带来的加速和阶次增加必须区分。独立测量的源文件读取、SHA 与完整系数解析均值为 12.68 ms，实际工作进程输入检查和初始化约 0.064 s。正式传播每条 8,666 次 RHS，重力查询含地固转换均值 24.17–24.56 ms、P95 为 25.15–25.30 ms，密度查询均值 0.99–1.01 ms、P95 为 1.05–1.09 ms。两组传播加写盘为 449.00 s 和 455.61 s，最大 RSS 164.64 MiB。端到端工作进程分别为 449.08 s、455.69 s。启动时系统 1 分钟负载约 3.04，两进程并行，结束约 5.65–5.68。旧 40 阶的 664–670 s 和 SGP4 的 0.175–0.179 s 为不同运行条件下的历史计时。保留 END_TO_END_SPEEDUP_NOT_YET_MEASURED。

两组各 361 个原生 SP3 评价历元、初态 SHA、轨迹 SHA、全部正有限 RHS 查询及独立标量 RMS 复算均通过。保留高阶内核作为工程敏感性工具，当前两窗没有将 90 阶升为公共基线的精度依据。下一阶段优先取得有明确发布时间和协方差的独立起点轨道信息，在相同传播器下预先冻结初态对照，避免把后处理 SP3 的事后结果当预测输入。并行闭合同期姿态、Cd/面积及机动定义，已验证的固体潮可另作单因素核验。不要以本轮米级影响作为继续盲目加阶的理由。

本轮结论限 ENGINEERING_EXPLORATION、CONDITIONAL_HINDCAST、SYNTHETIC_AERODYNAMIC_PARAMETERS、FORCE_MODEL_INCOMPLETE 和 AVAILABILITY_UNVERIFIED。正式业务验证仍待准入。 [计算资源](../results/swarm_high_degree_gravity_v105/resource_usage.csv) · [精度与耗时](../results/swarm_high_degree_gravity_v105/accuracy_cost.png) · [验收收据](../experiments/swarm_high_degree_gravity_v105/verification.json)

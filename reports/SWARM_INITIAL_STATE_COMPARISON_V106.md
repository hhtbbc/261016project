# V106 Swarm-A 初始轨道状态单因素对照

## 起点信息和准入

课题使用两个既有窗口，2023-03-24 和 2023-01-04 的 06:59:52 UTC，均传播 21,600 秒、60 秒取样、361 个精确 SP3 评价历元。I0 完整复用原始 TLE 派生瞬时状态。I2 只从评价 SP3 取原生起点 P/V 并转换到 GCRS，不做插值、平滑或用未来轨段拟合。I2 是同一后处理产品提供起点和未来评分的 ORACLE_INITIALIZATION_DIAGNOSTIC，部署可用性和评估独立性均不成立。

只从 ESA 下载两日期 MODA_SC 0601 日文件，合计 8,667,745 ZIP 字节，逐成员 CRC 和 SHA256 核验通过。两份为 Swarm-A L47、ESOC NAPEOS BAHN、SP3-c PV、GPS 时间、IGS08、1 Hz，均含精确 t0 历元。3 月文件 HDR 2025-07-08T13:25:56 创建，1 月文件 2025-07-10T01:24:35 创建。这是处理时间而非实际发布日志，且两者已晚于预测日。两个评价 SP3ACOM 0203 的实物 HDR 都逐字列出同日对应 MOD 文件名以及 GPSA_RO 输入。因此不同定轨产品不构成独立信息或独立真值，文件头的 ORB:CoN 不能用作航天器质心证明。没有可验证的该批次航天器参考点、IGS08 到当前 IGS20 质心协议登记或历元协方差。原生 P/V 存档，I1 不准入，不传播 B1/D1。

ESA 的公开 Fast 说明证实有低延迟处理链。对公开 Fast MODx_SC 的 Swarm-A 目录有限查询得到 585 项，未命中两个日期，也未取得起点前的文件发布收据。没有下载 GNSS 原始观测批次或建立新的定轨流程。项目缺口是具有该历元独立信息与历史可用性证据的状态向量。 [MOD 产品](https://doi.org/10.57780/esa-5966e05) · [SP3xCOM 产品](https://doi.org/10.57780/esa-8579355) · [ESA Fast 说明](https://lps25.esa.int/lps25-presentations/poster/Swarm%20as%20Space%20Weather%20mission%20L1%20and%20L2%20Fast%20data%20processing.pdf) · [IGS 头部约定](https://www.ngs.noaa.gov/igsacc/procedures/) · [两日期实物审计](../experiments/swarm_initial_state_comparison_v106/initial_state_availability.json)

## 运行协议和编译内核

A、B0、D0 复用 V98/V102/V103。两条 B2 均用冻结 NRLMSISE-00（pymsis version=0），不复用 V91/V92 的 NRLMSIS 2.1。V91/V92 中 Direct 的历史结果虽用相同缓存及坐标 A，但原始轨迹 SHA 未在当时锚定，场构造和 V102/V103 的 SI 序列化路径不同，严格相同的预处理数组身份未获证明。两条 D2 因此从各自 V102/V103 冻结预处理文件补跑，重建高度、掩码、插值和尺度与 D0 保持一致。

V105 编译内核设为 40×40，系数完全一致，GCRS 全公共力的代表点最大差 1.78e−15 m/s²。唯一 120 秒回归比较中，两个内核在 0、60、120 秒输出位置和速度逐元素一致。沿用 H6/ERFA 第三体、RK45 Tight、400 kg、Cd 2.2、面积 1 m²、无地固风。4 条新增正式 RK45 各一次。坐标、气动、起点驱动和 AI 未来辅助输入依旧保留各自的条件性与可用性限制。

[初态收据](../experiments/swarm_initial_state_comparison_v106/initial_state_receipts.json) · [内核回归](../experiments/swarm_initial_state_comparison_v106/kernel_regression.json) · [复现命令](../experiments/swarm_initial_state_comparison_v106/README.md)

## 起点误差结构

| 日期 | TLE 三维位置差 (m) | TLE 三维速度差 (m/s) | 位置 RAC (m) | 速度 RAC (m/s) | 密切半长轴差 (m) | 二体比能差 (m²/s²) |
|---|---:|---:|---|---|---:|---:|
| 2023-03-24 | 1632.48 | 1.720 | −19.40 / +1625.18 / +153.02 | −1.716 / −0.003 / +0.128 | −42.88 | −183.52 |
| 2023-01-04 | 1104.57 | 1.226 | −213.63 / −1081.39 / +70.99 | +1.199 / +0.250 / −0.053 | +19.21 | +81.68 |

两个 TLE 的位置误差均主要沿轨，速度误差幅度主要径向。径向位移、沿轨速度和能量的耦合决定长期相位变化，不能从速度向量中最大的分量直接判断主要的相位成因。I2 的位置和速度差为零是同一起点记录带来的构造结果。半长轴为统一 GM 下瞬时密切量。

## 同期气动证据

复用 V105 的两日期 0601 实物与原码结果。3 月 SC_ADYN 质量 400.345–400.447 kg，开启时长非零行数 0；1 月最新过去匹配质量 400.717–400.808 kg，开启时长非零行数 49。两窗的 STRAATT 原码 4 分别为 2325 和 14265 行，不解释为已发生的机动。名义力与通道开启时长不足以确定实际净推力。0601 适用的四元数顺序、主动被动旋转与 Flags_q/SyncStatus 解释未闭合，面积需有姿态、速度方向、可见性和与 Cd 匹配的参考面积。实际质量、面积、姿态或推力都未写入力模型。 [同期证据表](../experiments/swarm_initial_state_comparison_v106/aerodynamic_evidence_status.json)

## 六小时单因素结果

| 日期 | 初态类型 | NRLMSISE-00 六小时 RMS (m) | Direct 六小时 RMS (m) | Direct 改善率 |
|---|---|---:|---:|---:|
| 2023-03-24 | I0 原始 TLE | 2231.47 | 2205.89 | +1.15% |
| 2023-03-24 | I2 SP3 理想 | 66.43 | 97.12 | −46.21% |
| 2023-01-04 | I0 原始 TLE | 1499.91 | 1516.93 | −1.14% |
| 2023-01-04 | I2 SP3 理想 | 14.82 | 35.47 | −139.24% |

3 月只换初态，B2 相对 B0 六小时降低 2165.04 m（97.02%），D2 相对 D0 降低 2108.77 m（95.60%）。1 月分别降低 1485.08 m（99.01%）和 1481.47 m（97.66%）。数值收益远大于 V105 的 2.08–4.64 m 重力阶次影响或 I0 切换密度的 17.03–25.58 m。I2 下 Direct 在首小时分别为 1.08 m、0.74 m，相对 B2 的 1.16 m、1.02 m 小幅改善。三小时变为 24.15 m、5.48 m，均高于 B2 的 16.97 m、2.24 m。六小时 Direct 绝对恶化 30.69 m 和 20.64 m，主要来自沿轨 RMS 增加 30.61 m 和 20.63 m。I2 的较小分母使百分比显得更大，须与绝对差同时解释。两条新 D2 与历史 V91/V92 的六小时 Direct RMS 均在 0.5 µm 内吻合，属于事后复现证据。

SGP4 在同 TLE 信息等级下的六小时 RMS 仍为 1761.88 m 和 673.87 m，两日均优于 I0 的两条 RK45 路线。Oracle 的数值明显较低，但它使用了后处理初态，不能作为公平的业务方法胜出证据。V106 没有新增 Swarm 回放或 TIE-GCM 传播，结果不外推至这两种密度路线。 [全时效和 RAC](../results/swarm_initial_state_comparison_v106/orbit_horizon_metrics.csv) · [配对结果](../results/swarm_initial_state_comparison_v106/paired_comparison.csv) · [轨道残差](../results/swarm_initial_state_comparison_v106/orbit_residuals.png) · [密度收益](../results/swarm_initial_state_comparison_v106/direct_gain.png)

## 误差传播灵敏度

沿 B2 使用均值半径估计常 n，并建立圆轨道 Hill 位置与速度状态转移矩阵。输入、输出速度均为惯性速度差的局部 RAC 投影，使用旋转导数与惯性速度之间的叉乘项转换。18 个分量/幅值组合各取正负，输出 +1/+3/+6 h。没有实测初态协方差，因此未给出概率区间。

两日相近的工程情景中，固定其他惯性分量，仅增加 10 m 径向位置，六小时 Hill 沿轨响应约 −740 m；仅增加 0.01 m/s 沿轨速度，响应约 −678 至 −679 m。相同幅值的径向速度扰动对应约 −8 至 −9 m 沿轨响应。负向扰动在线性模型内符号反转。这表明径向速度虽然是 TLE 速度误差的最大分量，轨道相位仍强烈依赖径向位置与切向速度的能量耦合。

使用实际 I0−I2 初态差，六小时 Hill 沿轨响应分别为 +3175.18 m、−2234.94 m，完整 B0−B2 传播分别为 +3149.46 m、−2195.41 m。三维重建偏差为 27.28 m 和 39.60 m。Hill 能说明千米级初态影响，却达不到分离几十米密度影响所需的精度。 [初态 RAC](../results/swarm_initial_state_comparison_v106/initial_state_errors.csv) · [灵敏度](../results/swarm_initial_state_comparison_v106/initial_state_sensitivity.csv) · [状态转移矩阵](../results/swarm_initial_state_comparison_v106/initial_state_transition_matrix.csv) · [实际轨迹差核验](../results/swarm_initial_state_comparison_v106/hill_vs_observed_trajectory_delta.csv)

## 效率、验收与决定

项目内 CPU 4 进程并行。I2 读取和抽取 0.277–0.298 s、坐标转换 0.025–0.026 s，无较早历元传播。Direct 缓存加载初始化 0.053–0.093 s。每条传播 443.0–449.5 s，工作进程总耗时 443.1–449.6 s，最大 RSS 192.73 MiB。每条 8,666 RHS、全部正有限密度，共 34,664 次。引力内核实际均值约 95–108 µs，重力坐标变换均值约 23.8–24.1 ms，密度查询均值约 0.93–1.02 ms。历史 40 阶传播约 660–670 s，起点和计时条件不同，本轮保留 END_TO_END_SPEEDUP_NOT_YET_MEASURED。编译 40 阶通过同状态和短弧回归，适合作为后续工程计算的统一候选实现，轮次仍需锁定内核身份和设置。

完成三项 Hill 定向测试，独立核对轨迹 SHA、查询正性和累计 RMS。最优先缺口仍是具备可用时间、航天器参考点、坐标实现、误差或协方差依据的独立起点状态。保留 SGP4 业务基线。取得可用初态后，以冻结经验大气为首个对照，逐项闭合气动、机动证据和固体潮影响，再评估不同密度路线。理想初态下 Direct 的六小时结果仍落后于经验模型，当前证据不支持通过增加 AI 复杂度来优先解决轨道误差问题。正式门禁保持。

[运行资源](../results/swarm_initial_state_comparison_v106/resource_usage.csv) · [核验](../experiments/swarm_initial_state_comparison_v106/verification.json)

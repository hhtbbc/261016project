# 当前状态

> 最新（V120）：原始数据复算 07-21 初态残差 14.042 km，沿轨 +13.807 km、地心半径差 −2.542 km。原生时间与转换复核通过，物理归因未知。现有候选无正式事前六维初态，新对照未运行。见 reports/SWARM_MAINLINE_RECOVERY_V120.md。

> 历史（V119）：Swarm DISS 53 个公开分支与 Native STAC 定向查证结束。0732 未列出，AD05 编码 2、正式执行事件与实际 Δv 仍未知，独立合格六维状态 0 个。重建 BLOCKED，等待 ESA/ESOC 外部证据。见 reports/SWARM_MANEUVER_EXTERNAL_EVIDENCE_V119.md。

> 历史（V118）：取得 07-21 SP3KIN/VAL 0203。2,100 个共同历元的 COM–KIN 位置差 RMS 2.41 cm，起点差 2.79 cm，两轨共享四项处理输入。VAL 的独立 SLR 观测未显示主要推力窗覆盖。AUXAORBMAN 0732 未在所查询的公开目录列出，正式事件、实际冲量和机动后初态重建尚未准入。FAST/正式前瞻门禁维持，见 reports/SWARM_MANEUVER_EVIDENCE_AND_REFERENCE_LINEAGE_V118.md。

> 历史（V117）：官方 Swarm-A 平台遥测与 07-21 起点前的轨道相位分离同窗，支持冻结 TLE 未反映轨道变化；事件类型和净冲量未确认。共享坐标缓存第二窗口完整耗时降 46.23%，轨迹和 RHS 日志 SHA 与 V116 B0 一致。FAST 双产品询证稿未发送，正式前瞻继续暂停。见 reports/SWARM_INITIAL_STATE_DIAGNOSIS_AND_FRAME_CACHE_V117.md。

> 历史（V116）：完成两个非相邻窗口的五条科学轨迹及两条六小时性能轨迹。7 月 7 日原 RK45 六小时 RMS 较 SGP4 降 51.89%，7 月 21 日增 1.47%。7 月 7 日密度校正使密度 RMSE 降 37.17%，轨道 RMS 增 1.72 m。共享坐标变换使同轨迹完整计时下降 46.29%，准入后续默认候选。FAST 和正式前瞻继续等待外部证据。见 reports/SWARM_NONADJACENT_DENSITY_ORBIT_V116.md。

> 历史（V115）：同窗 15/60 s 步长对照最大位置差 2.406 mm，完整耗时下降 12.85%，保留 15 s 上限。7 月 7 日和 21 日当时仅预登记。见 reports/SWARM_INITIAL_EFFICIENCY_V115.md。

> 历史（V114）：6 月 22/23 日六条新增轨迹全部完成。密度校正在两个新窗口均降低留出 RMSE 和轨道 RMS；相对 SGP4 的六小时累计轨道优势仅复现一窗。正式前瞻仍暂停。见 reports/SWARM_MULTIDAY_DENSITY_ORBIT_V114.md。

> 最新（V113）：同窗历史 DNSAPOD 360 对、倍率 0.948357，B4 六小时累计 RMS 681.92 m，较 B0 下降 0.376%，留出密度 RMSE 下降 13.22%；FAST MOD 六维仍阻塞。见 reports/SWARM_DENSITY_INITIAL_INCREMENT_V113.md。

> 最新（V112）：历史工程路线与正式前瞻路线独立。冻结 2026-06-21 历史窗口，B0/B3 同 TLE 实跑六小时，累计 RMS 684.50/773.55 m，终点 1116.45/404.66 m。两个 FAST 产品六维准入仍阻塞。正式前瞻路线等待外部证据。结果见 reports/SWARM_HISTORICAL_FAST_ORBIT_V112.md。

> 最新（V111）：修复 Chrony 真实 CSV 格式，交付逐件可信接收事务与手册，31 项通过。现为 WAITING_FOR_AUTHORIZED_HOST，无可信接收、t0 或传播。见 reports/SWARM_OPERATIONAL_ORBIT_V111.md。

> 最新（V110）：加入只读授时预检及接收上界、完整预报桶门禁；NOAA 45 天文本与 JSON 逐日一致。时钟、FAST 六维、因果天气、EOP 正式准入及最终 SP3 仍阻塞。无 t0 和正式传播。见 reports/SWARM_OPERATIONAL_ORBIT_V110.md。

> 最新（V109）：24 个 NOAA Kp 预报桶已完成官方 ap 换算；IERS EOP 数值覆盖诊断区间。UTC、FAST 产品坐标与参考点、完整因果天气及最终 SP3 未闭合。未冻结 t0，B0–B3 传播 0 次。见 reports/SWARM_OPERATIONAL_ORBIT_V109.md。

> 最新（V108）：完成 12 月 11 日最新 FAST GPSxNAV/MOD 实际接收，原件共 11,375,317 字节。机器时钟 TIME_ERROR，正式接收截止未登记。因果天气、坐标参考点、EOP 和最终 SP3 仍阻塞。新增冻结协议及9项通过的合成测试，正式传播0次。见 reports/SWARM_OPERATIONAL_INITIAL_STATE_V108.md。

> 最新（V107）：两日 ESA FAST GPSxNAV/MOD 实物均已核验，发布时间、参考点/框架和 GFZ 驱动未闭合，未开始业务导航轨道传播。新六小时合成质量实验使既有窗口 RMS 降低 0.11 m。保留 SGP4 和正式门禁。见 reports/SWARM_OPERATIONAL_INITIAL_STATE_V107.md。

> 最新（V106）：两日期四条六小时理想初态传播完成。仅换 SP3 起点后，六小时 RMS 降低 95.60%–99.01%。Direct 在两日期同理想初态下都落后冻结 NRLMSISE-00。MOD 0601 两份已取得但未准入 I1，保留 SGP4 为业务基线。见 reports/SWARM_INITIAL_STATE_COMPARISON_V106.md。

> 最新（V105）：两日期 EGM2008 90 阶六小时传播完成。相对 40 阶累计 RMS 分别增加 2.08 m（3 月）和 4.64 m（1 月），SGP4 两日仍最低。保留 40 阶冻结对照和 90 阶敏感性工具。3 月同期 0601 气动证据已补齐原件，正式门禁保持。见 reports/SWARM_HIGH_DEGREE_GRAVITY_V105.md。

> 最新（V104）：两日期四条六小时适配传播完成。Direct 适配在 3 月改善 5.98%，1 月恶化 121.61%；SGP4 两日仍为最低。保留原始初态，优先核验更高阶引力及同期气动证据。见 reports/SWARM_ORBIT_INITIAL_ADAPTATION_V104.md。

> 最新（V103）：1 月同 TLE 五组六小时完成。Direct 密度相对物理冻结场改善 34.22%，轨道 RMS 增 1.96 m；历史校正使轨道 RMS 再增 0.30 m。SGP4 两日六小时最低。离线初态分解完成，正式门禁保持。见 reports/SWARM_AI_DENSITY_ORBIT_V103.md。

> 最新（V102）：2023-03-24 同一 TLE 初态五组六小时对照完成。Direct 的 RK45 六小时 RMS 最低（2205.89 m），SGP4 总体最低（1761.88 m）。Swarm 校正使 Direct 密度 RMSE 下降 41.75%，轨道 RMS 上升 10.56 m。正式门禁保持。见 reports/SWARM_AI_DENSITY_ORBIT_V102.md。

> 最新（V101）：2023-03-21 三组六小时复验完成。S7 对冻结 NRLMSISE-00 的六小时 RMS 改善方向复现（1.31%，21.98 m），相对 SGP4 的优势反转。两套驱动均为 RETROSPECTIVE_ONLY / HINDCAST，正式门禁保持。见 reports/SWARM_3D_DENSITY_ORBIT_V101.md。

> 最新（V100）：2023-03-22 同一 TLE 初态六组六小时完成。S7 三维 Persistence 六小时 RMS 611.84 m，低于冻结 NRLMSISE-00 的 629.26 m 和 SGP4 的 709.39 m；SGP4 前一、三小时领先。四组三维查询 36,108/36,108 有效，正式门禁保持。见 reports/SWARM_3D_DENSITY_ORBIT_V100.md。

> 最新（V99）：两日期完成时间因果密度冻结和独立评分。空间匹配 Persistence 六小时覆盖约 24.5%，两点外推共同样本为零，RK45 阻塞。纯时间诊断 Persistence 两日六小时相对 RMS 最低，业务可用性未核实。见 reports/SWARM_CAUSAL_DENSITY_FORECAST_V99.md。

> 最新（2026-12-10，V98）：同一历史 TLE 初态下完成两日期各三组六小时传播，SGP4 两日六小时 RMS 最低。Swarm 回放相对 NRLMSISE-00 的 RK45 RMS 在 3 月改善 2.34 m、1 月恶化 11.75 m。回放为事后诊断，正式门禁保持。见 reports/SWARM_RK45_VS_SGP4_COMPARISON_V98.md。

> 最新（2026-12-10，V97）：V97 离线复算 V96 两日期轨迹及 722 个共同 SP3 状态。密度交换的近圆轨道线性响应复现实际六小时沿轨差：1 月 −29.50 对 −29.40 m，3 月 −6.65 对 −6.65 m。首小时抵消共同偏差，后段同向叠加；真实气动及遗漏力对绝对误差的贡献仍不可识别。无新增传播。报告 reports/SWARM_ORBIT_ERROR_ATTRIBUTION_V97.md。

> 最新（2026-12-10，V96）：V96 完成 3 月 24 日 E1/E1R/E3 与 1 月 4 日 E1R/E3 五条六小时 RK45，另完成 3 月 24 日两条 DOP853。E3 相比 E1R 的六小时 RMS 分别增 3.68% 和 89.93%，两日首小时有改善。V95 次要未分辨记录保留，正式门禁保持。见 reports/SWARM_OBSERVED_DENSITY_RK45_REPLAY_V96.md。

> 最新（2026-12-10，V95）：V95 已建立 DNSAPOD 沿轨回放与 NRLMSISE-00 同轨回放，722 条观测节点有效，四组各完成 RK45/DOP853 600 秒预检。E1–E1R 微米级配对敏感性为 37.49%，超过冻结 1% 门槛，六小时未启动。短窗 E3 较 E1R 轨道 RMS 增 0.01846%，不可外推。见 reports/SWARM_OBSERVED_DENSITY_RK45_REPLAY_V95.md。

> 最新（2026-12-04，V94-GPU-R2）：V94-GPU-R2 已实现 Direct 十步正式续推入口。两套 CPU 模拟各 10 步，未来物理毒化结果逐元素一致，104 项测试通过。实际 GPU forward、观测读取和轨道传播均为零，正式锁未签发。第三日期仍等待授权 RTX 4090D。参见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94_GPU_R2.md。

> 最新（2026-12-04，V94-GPU-R1）：V94-GPU-R1 复核：容器 CUDA 设备仍为 0，无已授权 4090D 通道。作者预处理、前缀及十个目标小时 CPU 输入毒化通过，4 项测试通过。正式推理、校正及 B–F 未启动，正式一次性锁未签发。见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94_GPU_R1.md。

> 最新（2026-12-04，V94）：V94 已获取并验收 2023-03-23 04–13 UTC 十个作者小时场，34 次 HTTP 206，共读取 20.73 MiB。Direct 原权重和前缀 SHA 已核验，当前会话 CUDA 设备数为 0，续推、校正和 B–F 均未启动，M2 第三日期未完成。参见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94.md。

> 最新（2026-12-04，V93）：V93 在 V91/V92 已保存轨迹与暴露结果上完成时效复算，120 行密度、60 行轨道，5 个测试通过。冻结三份 2023-03-21/22/23 候选，因匹配作者场和 Direct 时域缺口，完整准入 0/3。03-23 优先补齐 04–13 UTC 后经授权复验。M3 统计口径已登记，正式科学门禁维持。详见 reports/END_TO_END_CALIBRATION_HORIZON_STABILITY_V93.md。

> 最新（2026-12-04，V92 第二日期端到端复验）：3 月 24 日 06:59:52–12:59:52 UTC 五组六小时均完成。NRLMSIS/原始 TIE-GCM/校正 TIE-GCM/Direct/校正 Direct 轨道 RMS 为 79.31/82.81/71.31/97.12/84.56 m。TIE 校正密度 RMSE 增 14.51%、轨道 RMS 降 13.89%；Direct 校正两者分别降 41.75%、12.93%。M2 第二日期复验完成，正式科学门禁保持。见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V92.md。

> 最新（2026-12-03，V91 核心主线）：Jan 4 同一 SP3 初态五组六小时真实传播完成。NRLMSIS/TIE-GCM/Direct 的轨道 RMS 分别为 23.21/33.42/35.47 m；历史校正两组密度与轨道 RMS 均变差。SGP4 同期 TLE 缺失。V37/ZG/封存保持，SLR 等待证据，VAL4 和粒子输运延后。见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V91.md。

> 最新（2026-12-03，V90 主线工程）：登记 V51 94 卷和 72 个整点目标×时效组合，六基线与 +1/+3/+6h 合成评价通过 14 项测试。目标密度读取 0，ZG 拒绝有效，2021 GFZ 仍缺，V37 阻塞、V83 冻结。SLR PAUSED_PENDING_EXTERNAL_EVIDENCE。见 reports/THERMOSPHERE_MAINLINE_ENGINEERING_VALIDATION_V90.md。

> 最新（2026-12-03，V89 ILRS 历史参考点）：官方 UNE 匹配 8 站两日 16 条；8 站获得 SLRF2020 静态光轴交点，272 点几何证据改善。瞬时 IGb14 未验收，正式 O−C 为 0，V37/ZG/V83 与密度封存门禁保持。报告 reports/THERMOSPHERE_ILRS_STATION_REFERENCE_REASSESSMENT_V89.md。

> 最新（2026-12-03，V88 SLR 参考链）：交付 HDR 指明两日 MOD/姿态/动力学等 0402 精确输入名；所查公开窗口仅有 0601。ESA 四元数约定已确认，版本/质心、历史系统参考点、本地 UTC 链及 Swarm 光学改正仍待证。SLR 留出未知，准入 0/272，正式 O−C 为 0，V37/ZG/密度门禁保持。报告 reports/THERMOSPHERE_SLR_REFERENCE_CHAIN_CLOSURE_V88.md。

> 最新（2026-12-03，V87 SLR 双程测距）：CRD v1 解码通过 28/244 点；8 站有历史坐标候选，最终系统参考点未验收。两日 0601 姿态/动力学取得，0402 血缘和 Swarm 按站光学改正未闭合。交付 COM O−C 两年均 0，条件参考保持。V37 BLOCKED，V83 冻结，密度封存，ZG 独立控制点仍为 0。报告 reports/THERMOSPHERE_SLR_PHYSICAL_RANGE_VALIDATION_V87.md。

> 最新（2026-12-03，V86 SLR 与 ZG）：取得两个目标日 EDC CRD v1 正常点 28/244 条。SP3AVAL 的 SLR 所用轨道文件与独立留出状态未证，交付 COM 测距复算仍受阻。完成 0201 原生轨道时间留点测试；实际分数历元无真值。ZG 独立控制点 0，EXTERNAL_DATUM_UNVERIFIED。V37 BLOCKED，V83 冻结，密度封存。报告 reports/THERMOSPHERE_SLR_TO_COM_TRACEABILITY_AND_ZG_DATUM_V86.md。

> 最新（2026-12-03，V85 轨道参考质量与 ZG）：六个目标资产实收 1,921,086 字节，0201 COM 两日均通过完整性，IGb14/GPS/L47/CoM，8,640 个 10 s P/V。SP3AVAL 有当日 SLR，但其统计非全日三维真值。COM 与 0301 30 s 网格无精确共同 UTC。DNSAVAL 仅提供产品链路诊断，密度继续封存。DNSAACC 无目标日配对，0504 输出点与 ZG 外部登记未证，V37 BLOCKED，2022 仅工程设计。报告 reports/THERMOSPHERE_SWARM_REFERENCE_QUALITY_AND_ZG_REGISTRATION_V85.md。

> 最新（2026-12-03，V84 Swarm-A 产品血缘）：DNSAPOD 0301 继续封存并保留为主参考。两日有公开 SP3ACOM/SP3AVAL 0201 与 DNSAVAL 0301 目录项，所查 Swarm-A 目录无 DNSAACC/TDAAVAL 同日记录。五份 2023 0203 质心轨道头和 SHA 已核验，逐日质量报告待取。0504 输出点待证。EXTERNAL_DATUM_UNVERIFIED / V37_FORMAL_VALIDATION_BLOCKED。2021 GFZ 缺测保持，2022 仅驱动通过。报告 reports/THERMOSPHERE_SWARM_DENSITY_REFERENCE_INDEPENDENCE_AND_PRODUCT_LINEAGE_V84.md。

> 最新（2026-12-03，V83 ESA 0504 与预测协议）：根目录两份 0504 已取得，SP3-c/V、IGS08、GPS、L47。冻结时间表转换后各日与 0301 共 2,880 个精确 UTC；参考点及 0301 精确地固实现待证，未作空间配准。PDF 是 11 月请求记录，12 月交付为用户转述。+1/+3/+6h 协议已冻结，**EXTERNAL_DATUM_UNVERIFIED / V37 BLOCKED**，密度继续封存。报告 reports/THERMOSPHERE_ESA_0504_SP3_DELIVERY_AND_MAINLINE_PROTOCOL_V83.md。

> 主线目标：以 TIE-GCM 提供背景，使用独立 Swarm-A 观测验证 +1/+3/+6h 密度预测，与 Persistence、线性外推和原生 TIE-GCM 公平比较。外部高度基准、Restart、DART 和真实轨道门禁仍保持。VAL4 为物理可信度子任务。

## 历史状态摘要

> 最新（2026-12-03，V82 Swarm-A 主线）：两夏季 0301 候选各 2,880 条非密度元数据通过，八日 16 个开发截点复用既有历史系数。2022 官方驱动完整，2021 两个原始 Fobs 仍缺。0504 SP3、可信来源及独立 ZG 控制点缺失，**EXTERNAL_DATUM_UNVERIFIED / V37 BLOCKED**。维持密度封存，无新积分或评分。报告 reports/THERMOSPHERE_MAINLINE_SWARM_READINESS_V82.md。

> 最新（2026-12-03，VAL4 V81 FAST UTC 配对）：**BLOCKED_NO_INDEPENDENT_PHYSICAL_TOLERANCE**。轨道 1843 的粒子 CDF 内部 Epoch 覆盖 20:52:34 UTC，磁场及轨道共时。1859 备用有时间空档和姿态相位标志。两事件均未证明完整损失锥及顶部映射，0 次 AURORA，C/D 未准入。报告 reports/THERMOSPHERE_VAL4_FAST_EVENT_AURORA_PILOT_V81.md。

> 最新（2026-12-03，VAL4 V80 AURORA 多流审查）：**BLOCKED_NO_INDEPENDENT_PHYSICAL_TOLERANCE**。指定提交和逐文件 SHA 核验通过。800 km 请求网格最高 797.083 km，目标高度与全谱物理支持未验证。FAST 有历史角分辨候选，合格事件 0。Julia、输运、C/D 对照均未启动。报告 reports/THERMOSPHERE_VAL4_AURORA_MULTISTREAM_PILOT_V80.md。

> 最新（2026-12-02，VAL4 V79 独立粒子沉降与输运审查）：**BLOCKED_NO_INDEPENDENT_PHYSICAL_TOLERANCE**。核实 F18 四个静稳/扰动候选日的目录文件，完整匹配 0 例。GLOW 可作受限谱驱动参照，角分辨输运及共址组分缺失，七项物理容差仍空缺。源码确认 qtef 是氮解离生产率，电子加热单列且能量预算未闭合。0 次模型/MPI、0 字节科学样例、0 次 DEN 标签读取。报告 reports/THERMOSPHERE_VAL4_INDEPENDENT_TRANSPORT_REFERENCE_V79.md。

> 最新（2026-12-02，VAL4 V78 独立物理依据审查）：**BLOCKED_NO_INDEPENDENT_PHYSICAL_TOLERANCE**。V77 的 20,541 步离线结果和工程门槛有效。V78 经 2.0/3.0 源码与论文审查，确认电离生产源项硬下限为 0，七项物理误差容差均待独立依据，配对积分未准入。优先离线检验对数候选 C，D 保留为数值对照。生产源码、ELF 与既有门禁保持，0 次模型/MPI、无 DEN 标签读取。报告 reports/THERMOSPHERE_VAL4_PHYSICAL_BASIS_AUDIT_V78.md。

> 最新（2026-11-18，历史残差代表性/坐标数值诊断V1）：RESIDUAL_REPRESENTATIVENESS_DIAGNOSTIC=COMPLETE（只表示诊断执行完成）。四日期×06/18Z×B14/A7/B7共24背景，203保护SHA核实，复用20160旧配对值、仅缺窗重建5760查询全有效。45CPU测试；384统计/288中位数差/3744误差贡献/54旧联合/596坐标行独立复核，126历史指标保持。B14全域Δb −0.133064至+0.120258、3/24符号翻转；历史中位数近似稳定仍可有relativeRMS恶化，高密度绝对权重与低密度相对损失共同解释部分现象。2021低纬晚窗历史/未来.206033/.072549，2022高纬.126380/.009900。数值往返通过预冻结1e−5m/5e−10deg，实际卫星GRS80/WGS84高差最大.104568mm，大地/地心纬差最大.180224deg；不证明ZG零面。唯一监督exit0/PASS30.828s、worker峰330.895MiB；服务器在主任务完成后中断，恢复仅整理、不重跑。报告reports/THERMOSPHERE_RESIDUAL_REPRESENTATIVENESS_V1.md；无新参数/预测/下载/TIE/GPU/DART/轨道/外部联系，科学训练False/外部高度未验证/RestartFAIL/DART未准入/真实轨道BLOCKED及A14历史资格不改。下一步建议独立日期同方法复现，仅方案未执行。

> 最新（2026-11-16，ZG咨询包V2.1）：TIEGCM_ZG_EXTERNAL_REGISTRATION_V2_1=ATTACHMENTS_SANITIZED_CONTACT_ROUTE_UNVERIFIED。V2所有原件保留；四份外部白名单附件13001字节、全文/JSON递归/CSV逐字段扫描0问题，15项脱敏测试与独立技术核验通过，V2.1技术正文逐字不变。指定Mailman页浏览工具/HTTPS GET均404，不能把用户提供的tgcmgroup@mailman.ucar.edu及管理员批准要求冒充本轮官方原文；按要求作为条件性To和人工流程。Contact旧页显示tgcmgroup@ucar.edu/建议moderated list及字面HTTP锚点已核实，但不证明实际发帖地址/封闭列表/成员限定/当前可投递。附件SANITIZED_ATTACHMENTS_READY，manual_sending_ready=False，不标记完整EXTERNAL_SHARE_READY。未发送/订阅/表单/外部联系，无模型/观测下载/GPU/DART/轨道。报告reports/TIEGCM_ZG_EXTERNAL_REGISTRATION_PACKAGE_V2_1.md；外部高度未验证/科学训练False/RestartFAIL/DART未准入/真实轨道BLOCKED保持。完成即停，待用户核实渠道与人工处理。

> 最新（2026-11-16，ZG外部高度登记准备V2）：TIEGCM_ZG_EXTERNAL_REGISTRATION_V2=PACKAGE_READY_UNSENT。有限源码/实际apex覆盖与两B14配置、原卷元数据SHA复核通过；两年ibgrddata0、GSWM迁移日/半日1/1、默认zbound96.372290km，DEN/ZG均ilev与g/cm3/cm。7项问题5项部分证实、2项未验证，仍无可靠ZG外部零面/总误差界。官方2016版Contact页列示tgcmgroup渠道，当前投递/负责人未验证；ESA目录页406保留，无绕过。V2英文邮件从旧稿扩展四组问题，姓名单位邮箱占位，未发送/订阅/提交表单。7类回复验收与五项后续验证预注册，88文件SHA/独立包核验通过；实测两进程CPU合计2.557s，峰RSS794.992MiB。无新数据/模型/GPU/查询/拟合/同化/轨道，旧稿/源码/正式和临时接口不改。报告reports/TIEGCM_ZG_EXTERNAL_REGISTRATION_PACKAGE_V2.md；EXTERNAL_DATUM_UNVERIFIED、科学训练False、RestartFAIL、DART未准入、真实轨道BLOCKED及A14历史资格保持。完成即停，待用户处理邮件发送和官方回复。

> 最新（2026-11-16，v13-B纬度分区因果校正）：CAUSAL_DENSITY_LATITUDE=COMPLETE（执行完成，非科学收益PASS）。03-23两年B14早窗720/720、六背景晚窗6480/6480八列查询与SHA通过，先冻结协议/26系数再未来评分及毒化验证。65项CPU测试；独立复算26系数/560指标/98联合行、205旧资产逐字不变。B14局地未来1/3/6h RMSE收益2021=52.598/26.049/26.460%，2022=8.479/7.516/10.288%；relativeRMS收益2021=13.599/−39.513/−36.349%，2022=−25.872/−25.334/−18.570%。局地B14联合0/6、A7/B7联合0/12；低纬2021过校正加重、2022Bias缓解但中高纬仍有恶化。正式监督exit0/PASS15.440s、worker峰RSS318.047MiB；核验器字段名错误一次已修正并保留日志，正式实验无重跑。无下载/新TIE/GPU/DART/轨道，历史目录不改。报告reports/CAUSAL_DENSITY_LATITUDE_CORRECTION_V1.md；科学训练False/外部高度未验证/RestartFAIL/DART未准入/真实轨道BLOCKED/A14历史身份保持。任务完成即停。

> 最新（2026-11-16，v13-A独立日期数据获取）：CAUSAL_DENSITY_LATITUDE_ACQUISITION=COMPLETE；CAUSAL_DENSITY_LATITUDE=READY_FOR_V13_PROTOCOL_FREEZE。指定2021/2022-03-23 A0301 ZIP已实际HTTP200取得140271/139397字节，总279668<1MiB，解压388878<2MiB；ZIP CRC/SHA、CDF/HDR身份/UTC2880×30秒/单位与质量通过，两日flag0各2880、异常/未知/无效0。历史低/中/高纬2021=123/122/115，2022=119/117/124。两年B14/A7/B7实际15—次日00十帧与6480 Map-A八列查询全通过；52测试、5760CDF/6480缓存/18列重建独立核验通过。HDR CRC误用ZIP算法及监督器负面日志ERROR误报均保留，校正为POSIX/ZIP分开核验后只读续检、最终监督审计PASS，无新网络请求/原件修改。原v13阻碍审计目录SHA不改。没有b、未来误差/联合评价或算法实验；须下一轮明确授权后冻结v13协议，03-23 Stale06仍未建立。报告reports/CAUSAL_DENSITY_LATITUDE_ACQUISITION_V1.md；科学训练False/高度未验证/RestartFAIL/DART未准入/真实轨道BLOCKED/A14历史资格不改。

> 最新（2026-11-16，纬度分区独立日期v13）：CAUSAL_DENSITY_LATITUDE=BLOCKED_MISSING_HOLDOUT_OBSERVATION。全工作区97487文件扫描及独立rg复核均未找到2021/2022-03-23目标A0301 ZIP/CDF/HDR。已验旧listing SHA，分别列示140271/139397字节ZIP、合计279668字节，但未联网复核当前可用性、未下载。未取得CDF不能验证实际2880/flag/UTC/单位；不使用03-24替代。按用户2.2数据门禁停止：无协议执行冻结、系数、模型查询、拟合、未来指标或图，目标日模型15—24Z/八列验收也未运行，不追认PASS。获取申请experiments/causal_density_latitude_v1/data_acquisition_request.md；下一步须另授权两日A原件，且03-23 Stale06不能借03-24系数。报告reports/CAUSAL_DENSITY_LATITUDE_VALIDATION_V1.md为阻碍审计，非实验完成。科学训练False、外部高度未验证、RestartFAIL、DART未准入、真实轨道BLOCKED及两年A14资格保持。

> 最新（2026-11-16，晚时段因果校正v12）：CAUSAL_DENSITY_LATE_DAY_VALIDATION=COMPLETE（执行完成、全面收益未成立）。两年B14/A7/B7原卷SHA/15—24Z及次日00边界通过，6480Map-A查询全有效；53CPU测试、2160CDF直读、18插值探针、112指标/80箱划分/70联合行独立检查通过。B14晚间b2021=.1174983681（×1.1246797946）、b2022=.1233119240（×1.1312372259）；Stale06原值不重拟合、双向只迁B14。2021首小时全部修正两RMS均恶化；6h Adaptive RMSE改善26.636%、relativeRMS恶化9.296%；2022六小时改善12.385%、relativeRMS恶化37.300%。高密度箱贡献绝对收益、低密度箱放大相对损失，低纬过校正重复，2022中高纬也恶化。未来四旗标JOINT_NO_REGRET=0/30（无N/A），不宣布全面改善。无新下载/TIE/GPU/DART/轨道/局地拟合；A14两年均排除，2021PASS仅敏感性/2022PARTIAL历史保持。报告reports/CAUSAL_DENSITY_LATE_DAY_VALIDATION_V1.md；下一轮只建议另授权一个空间因素的受控局地对照，不自动执行。高度未验证、RestartFAIL、DART未准入、科学训练False、真实轨道BLOCKED不改。

> 最新（2026-11-16，跨年份因果密度校正v11）：CROSS_YEAR_CAUSAL_DENSITY_VALIDATION=COMPLETE（执行完成，非全指标泛化PASS）。复用2021 A0301及inputs.json8卷SHA，4320次Map-A查询全有效；48CPU测试、1080CDF直接匹配、12插值重建、54指标行独立复核通过。B14历史360点b2021=0.0939907670，乘数1.0985496030；Transfer固定b2022=0.1261252775。2021未来1/3/6h Adaptive RMSE改善27.6119/20.4714/20.4004%，Transfer34.7921/24.9096/25.9526%；但relative RMS三个累计窗口两法均恶化，6h Raw24.0041%、Adaptive25.0208%、Transfer26.2255%。低纬过校正重复，Adaptive470改善/250恶化，Transfer455/265。2021 A14工程PASS但仅敏感性，不能套用2022 A14 PARTIAL；O1/O2/N2科学FAIL保留。无新下载/拟合高度/新TIE/GPU/DART/轨道，v10及旧产物保持。绝对收益复现、相对收益跨年不稳定；优先固定更多截点的联合误差评价，不直接部署DART。报告reports/CROSS_YEAR_CAUSAL_DENSITY_VALIDATION_V1.md；科学训练False/高度未验证/RestartFAIL/真实轨道BLOCKED保持。

> 最新（2026-11-16，因果密度输出校正v1）：CAUSAL_DENSITY_CORRECTION=PILOT_COMPLETE（条件单日实验完成，非科学PASS）。四背景7200次Map-A原生查询全部有效，52CPU测试/9CDF/24真实插值探针及显式原始填值扫描通过。主B14仅过去A[03,06)360点中位log偏差b0.1261252775、乘数1.1344242772；A未来1/3/6h RMSE下降43.9779/41.7904/39.6393%，C下降40.3839/39.6317/38.7484%。六小时相对RMS A19.1526→14.6187%、C19.6946→15.0158%；仍有A206/C200个点恶化、低纬过校正，Pearson不变，非全局或完全独立真值验证。A7/B7对照、A14仅PARTIAL敏感性，不择优换模型。恒定中位数按本轮明确公式冻结，未混入v9待定局地核；C不拟合、B未读，无新观测下载/TIE/GPU/DART/轨道。零面仍无新官方证据，DART八项未准入。报告reports/CAUSAL_DENSITY_CORRECTION_PILOT_V1.md；下一轮仅建议新日期/截点复现并平行高度登记，不自动执行。科学训练False/真实轨道BLOCKED/A14PARTIAL保留。

> 最新（2026-11-16，观测约束物理优先路线v9）：RESEARCH_PRIORITY=OBSERVATION_CONSTRAINED_PHYSICS_FIRST；FourCastDEN后续训练暂停，v3—v8全部保留。初始场追溯到官方2002 smin/smax，34项完整primary与合法新背景不等于严格无损Restart；既有运行时重启数值不一致未解除。官方DART固定源码/2024论文已审查，示例变量、含He密度算子、状态写回及集合约束仍需适配，不可直接部署同化。新增2022-03-24 Swarm C DNSCPOD0301真实单日：2880/2880有效、30秒、425.245—454.801km；复用2021/2022 A各2880条，共8640条，B仅查元数据、未读密度。9产品目录、568变量清单、4张真实图、14项CPU测试、9个CDF独立探针及690旧资产SHA通过；全部原始和资料下载合计3588547字节，CPU分析23.893秒/峰值570.086MiB。没有校正拟合、同化、GPU、模型积分或轨道传播。下一轮仅建议过去A观测输出校正与C开发诊断，坐标官方登记并行；DART待Restart/算子/误差模型闭合。报告入口reports/LEADERSHIP_TECHNICAL_FEASIBILITY_BRIEF_V1.md。SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、A14工程PARTIAL均保留。

> 最新（2026-11-13，DEN72对累计720步v8）：可信v7 step200 SHA82483f89...严格恢复model/AdamW/scheduler/RNG与原eval模式，DEN探针逐元素一致/最大差0后切train；原config max_train_steps200不改，独立预算200+520=720。65CPU测试、638旧资产SHA及120对只读/毒化通过。唯一GPU任务完成520新更新、642forward、全部72对各累计10次，最终训练72/开发48各一次；监督exit0/PASS131.596228秒，纯更新61.846914秒，GPU进程采样2.259766GiB、CPU树2.458340GiB。训练全层/upper/top相对RMS2.276034/2.597529/3.485630%（原3.804484/4.347241/5.609567%），开发6.725325/8.435358/10.315506%（原10.082082/12.401138/13.167300%）；全层分别改善40.174961%/33.294283%，仍高于P1.722953%/1.992488%。训练0/72对胜P、两年0/29层胜P；所有训练/开发时刻及29层均较v7改善，最终非正0/非有限0。第10遍历loss均值0.175885较第9遍历低8.423658%，72/72同样本访问loss下降，尚未证明平台。step720完整checkpoint恢复171输出精确一致，SHA04a4d9fc...；不声称等价一次性无中断720。报告reports/FOURCASTDEN_DEN_MULTISAMPLE_CONTINUATION_V8.md；建议下一轮仅独立DEN残差参数化对照，未执行。工程PASS、Persistence优势FAIL，科学训练False/外部高度未验证/真实轨道BLOCKED/A14PARTIAL及历史FAIL不改。

> 最新（2026-11-13，DEN72对多样本v7）：复用DEN v3的2021 B14 73帧/72对与2022 B14 49帧/48对，统计不重拟合，120对只读/未来真值毒化及586旧资产SHA保持；57 CPU测试通过。从seed20261113新随机AFNONet初始化SHA b3c177d2...与v5一致，不加载v6/官方权重。唯一GPU任务按index%72完成200更新，曝光56对×3/16对×2，最终72训练+48开发评价+恢复探针共321forward，真实exit0/PASS、监督79.098605秒；200步纯更新24.545047秒，进程GPU采样2.261719GiB、CPU树2.385857GiB。训练全层/upper/top相对RMS3.804484/4.347241/5.609567%，P1.722953/1.793025/2.451758%；开发10.082082/12.401138/13.167300%，P1.992488/2.242242/2.909416%。训练72对0对胜P、两年逐层0/29胜P；全部预测非正0/非有限0，均100%有效。开发较v6的19.711886%下降48.852777%，首对却由v6的1.419518%变为3.757451%，不可混淆局部记忆和多样本能力。完整step200恢复模型/AdamW/scheduler/RNG/模式及171输出精确一致，checkpoint仅本地SHA82483f89...。工程PASS、预测优势FAIL，科学训练False/外部高度未验证/真实轨道BLOCKED/A14PARTIAL/旧FAIL不改。报告reports/FOURCASTDEN_DEN_MULTISAMPLE_V7.md；下一步仅建议同方法训练长度单因素累计720更新（未执行），不自动改loss/网络或继续训练。

> 最新（2026-11-13，DEN接续累计200步v6）：v5可信step100源SHA e5183727...精确恢复model/AdamW/scheduler/Python-NumPy-Torch-CUDA RNG/模式，DEN数组逐元素相同、loss与指标差0；原config max_train_steps100不改，独立预算只授权新增100次至累计200。48CPU测试、532旧资产SHA通过。唯一GPU任务101—200完成/152forward/最终48对2022仅一次，监督exit0/PASS65.084秒。固定全层relativeRMS100/150/200=2.084117/1.859141/1.419518%，Persistence1.673781%；upper200=1.547587%、top200=2.048351%，三个聚合均胜P，但仅28/29单层胜P，level24略差。后100loss下降54.4173%、relativeRMS下降31.8888%，44/99次相邻loss上升，仍改善、未证实明确平台；固定三点非正0。2022全层200=19.711886%（100为20.706686%），P1.992488%，13非正均顶层，仍非泛化成功。step200完整恢复通过，原v3/v4/v5/统计不改；科学训练False/高度未验证/真实轨道BLOCKED/A14PARTIAL保持。报告reports/FOURCASTDEN_DEN_CONTINUATION_V6.md；下一轮可保持架构/损失进入72对200步受限工程研究，未执行。

> 最新（2026-11-13，DEN单样本100步v5）：新tag唯一GPU任务完成100次原AFNONet更新，同一2021 B14 03-23 00→01样本缓存/条件全程不变，随机初始SHA与v4一致；0/10/50/100固定评价、最终唯一48对2022验证及step100恢复通过。42CPU测试、449旧资产/数据/统计/v4 checkpoint SHA通过。固定全层相对RMS59.6783→14.0461→3.1533→2.0841%，Persistence1.6738%；normalized loss162.235962→0.199936，非正3312→9→0→0。仅1/29层胜过Persistence，末段震荡、99相邻变化29次loss上升，不能称充分过拟合。最终2022全层/upper/top20.7067/25.2058/27.5301%，Persistence1.9925/2.2422/2.9094%，18非正全部顶层；历史v4较差但协议不同不能纯归因步数。监督exit0/PASS59.236秒、峰值allocated1.521GiB/进程GPU采样2.266GiB/CPU树2089.473MiB，checkpoint与数组约0.752GiB，153forward/无重试。工程学习链路PASS，科学训练False/高度未验证/真实轨道BLOCKED/A14PARTIAL/旧FAIL保持。主报告reports/FOURCASTDEN_DEN_OVERFIT_V5.md；优先有界固定样本收敛对照后再72对，不自动执行。

> 最新（2026-11-13，DEN真实GPU v4）：继承GPU分配、不改CUDA_VISIBLE_DEVICES，CuBLAS首次torch导入前配置；37项CPU测试与120对只读契约/毒化通过，v3数据/统计及412资产SHA保持。新tag唯一真实AFNONet任务完成10次DEN-only更新、62forward（含48对2022验证）、step5真实GPU checkpoint精确恢复，监督exit0/PASS、38.743秒、峰值allocated1.535GiB/进程GPU采样2.260GiB。固定训练对loss162.235962→14.358800；2022全层/upper20—28/top28相对RMS31.8512/38.2216/37.4637%，Persistence1.9925/2.2422/2.9094%，全部29层AI更差。1316非正预测/3608064（正值率99.963526%），不裁剪，普通指标全保留，log仅披露共同正值子域。工程更新/恢复/验证PASS，预测优势/正值资格FAIL，科学训练False、外部高度未验证/真实轨道BLOCKED、A14工程PARTIAL与旧v3FAIL不改。报告reports/FOURCASTDEN_DEN_GPU_SMOKE_V4.md，下一轮仅建议固定2021样本100步/300秒工程过拟合，未执行。

> 最新（2026-11-13，DEN工程v3）：2021/2022 B14只读提取73/49帧、72/48单步对，DEN142:171/177输入+4条件契约明确；2021独立174通道统计（float64两法）通过，120对作者拼接/未来物理真值毒化通过。Persistence全层相对RMS1.722953%/1.992488%，上层20—28为1.793025%/2.242242%，覆盖100%。25项CPU前置+1项修复回归通过，246保护资产SHA不变、4张真实数据图。唯一GPU训练任务真实rc1、2.928秒、0forward/0更新/无checkpoint：导入Persistence模块清空CUDA_VISIBLE_DEVICES，已移至独立main并通过子进程隔离测试，本轮不重试。真实AFNONet梯度训练、AI验证与GPU恢复尚未完成；不得宣称正式训练PASS。数据241MiB独立保存、不替换旧122帧/官方static。SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、2022A14工程PARTIAL保持。报告reports/FOURCASTDEN_DEN_ENGINEERING_V3.md，下一步新tag另授权同配置≤10步预检。成果本地提交541a6d9，唯一push认证失败，远端仍6ba60c9d；未重试/强推。

> 最新（2026-11-03，真实Swarm受力输入）：实际取得Jan4 SC_ADYN/STRAATT0601各一日，原ZIP6332638字节/全部保存响应9329038字节，CRC及原CDF逐字节SHA通过。目标窗质量43200条400.712—400.815kg（均值400.755221713kg），姿态43201条全有限；四元数范数接近1不等于质量或约定通过。发现82条dt_thr正值/9个连续记录段，名义f_thr全0；Maneuver_Id4共14274条、平台码16共296条，均保留待版本解释，不认定无推力或净机动。SwarmForceInputProvider研究模式返回原始参数/质量码/各自UTC龄期/版本/SHA；不插值或补演示参数，正式模式拒绝，真实姿态转换/迎风面积/Cd及实际推力未验证。28项CPU测试通过，保留CDF_EPOCH小数毫秒（编码约7.8125µs），5张实际记录/准入图；464任务及2346历史SHA保持，无新轨道/GPU/TIE。AUXAORBMAN0355等具体输入已定位但未取得，NCAR及Swarm技术问题仅草稿未发送。外部ZG、正式真实轨道BLOCKED、科学训练False及旧RK45FAIL均不改。入口reports/SWARM_PHYSICAL_FORCE_READINESS_V1.md。

> 最新（2026-11-03，四组高阶数值闭环）：仅新增D参考密度DOP853 30/15秒两条12h轨道，A/B/C六条只读复用；D使用作者原DEN与ZG。监督4537.543秒、峰值树RSS348.074MiB，66483次密度查询全部有效，各721点、07 P/V精确连续。D两配置最大位置差0.003142186m，旧D RK45 Tight对DOP15最大0.008395674m；四单轨0.02m与六配对1%门槛全部PASS。高阶终点Open−D9.177466951m、Updated−D4.482618108m，缩小51.15626%；全窗RMS3.493724028→2.115251817m（缩小39.45567%），07后RMS缩小39.78362%。07:01—07:23仍23点更远，07:24—13:00共337点更近；主要沿轨响应。7项新完成数据合同测试、393任务/2346历史SHA及10图检查通过。旧RK45 Base/Tight FAIL不改，正式高度EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、科学训练False保持。入口reports/ORBIT_12H_ABCD_DOP853_CLOSURE_V1.md。

> 最新（2026-11-03，B/C独立高阶验证）：仅新增Jan4 B/C各DOP853 30/15秒共4轨/8段/各721点，A只读复用、D未跑；监督9033.128秒、峰值树RSS350.797MiB，132966次密度查询全部有效。B/C单轨最大两设置位置差0.000320418/0.000850914m；效应差向量0.000979184m，占4.698005322m响应0.0208426%，原0.02m/1%门槛均PASS。旧RK45 Tight对DOP15 B/C最大差0.008554115/0.008212375m，独立参考PASS；旧效应4.698346661m与新效应终点范数差−0.000341340m、效应差向量最大0.000341740m。主要沿轨，R/A/C=−0.369592/+4.683442/+0.005226m。07 P/V位级连续、前361状态位级一致；3新CPU测试、326任务/2346历史SHA及NoDrag2数组不变。旧RK45 FAIL不改，D高阶NOT_RUN，真实轨道BLOCKED/科学训练False不变。8图/报告/讲稿完成，D双配置预算4513秒/安全6769秒仅建议，未启动。入口reports/ORBIT_12H_BC_DOP853_VALIDATION_V1.md。

> 最新（2026-11-03，独立数值参考）：不重跑旧8轨，仅新增A_NoDrag两条12h DOP853（冻结max30/15秒，同rtol2.5e-13、atol位置1e-6m/速度1e-9m/s），监督2755.582秒、峰值树RSS236.414MiB，均在3600秒/4GiB内。两DOP全窗最大差1.277898e-6m；旧RK45 Tight对DOP15最大0.008296216m、Base0.251764304m，终点比30.3469/描述阶4.9235。旧RK45无拒绝步、>99%受max_step限制，支持较大步长累计截断误差主导共同约0.24m差异；纯tol消融未做，H6未发现需改的直接错误。六配对恒等关系精确、共同误差抵消证实；269任务资产/97原输出/2346历史SHA不变，3新CPU合同测试通过。新NoDrag参考PASS_BOUNDED，旧ORBIT_NUMERICAL_CONVERGENCE_READY=FAIL不改，B/C/D高阶参考未执行，真实轨道BLOCKED/科学训练False保持。8图/报告/3分钟稿及复算决策完成；下一轮优先独立B/C高阶验证4.698m，需新授权。入口reports/ORBIT_12H_NUMERICAL_REFERENCE_V1.md。

> 最新（2026-11-03接续离线验收，10-31实际运行）：Jan4 Direct 01—13四组H6 Base/Tight共8轨/16段/各721点全部完成，监督6633.434秒、峰值树RSS359.766MiB，82422次密度查询全有效。07 P/V位级连续，B/C前6h位级一致。Tight Updated−Open终点4.698347m（R−0.369602/A+4.683784/C+0.005227m）；Open−TIE9.177625m、Updated−TIE4.482435m，终点缩小51.1591%，全窗RMS3.493828→2.115269m；07:01—07:23更新组反而更远，保留23点。关键：四单轨Base/Tight最大位置差0.24165—0.24371m，全部超过冻结0.02m；六配对1%门槛通过但整体数值收敛FAIL，8图明确红色标注。6新CPU测试、独立审计170任务/2346历史SHA不变。实际条件计算不是真实Swarm精度；正式坐标/气动/真实轨道BLOCKED、科学训练False不变。未自动重跑/扩窗/训练。入口reports/FOURCASTDEN_ORBIT_UPDATE_12H_V1.md。

> 最新（2026-10-31，状态更新轨道）：Jan4 06:30—07:30 Direct四组H6 Base/Tight共8条/16段实际完成，监督580.941秒、峰值树RSS359.586MiB；7182次实际密度查询全部有效，07左右P/V位级连续，B/C更新前位级一致。Updated−Open终点16.232023mm（R−15.128/A+5.866/C−0.451mm）；相对TIE参考条件轨道由16.235424mm降至6.286545mm。4单轨/6配对收敛及5新CPU测试通过，92任务/2346历史SHA不变。5图与讲稿完成。全部为PROVISIONAL_COORDINATE_A/合成气动/HINDCAST虚拟模型间差异，不是真实Swarm精度；正式高度/轨道BLOCKED、科学训练False保留。12h四组双精度外推6894秒，需另授权及覆盖检查，本轮未执行。入口reports/FOURCASTDEN_ORBIT_UPDATE_EVENT_V1.md。

> 最新（2026-10-31，同期SP3/准入）：Jan4/Mar24官方0203 SP3实际取得，880272字节，两日GPS/IGS20/SP3-d含原生P/V/10秒。DNS UTC与其原生网格近邻差2秒，Hermite+留出及独立插值核查通过，10新CPU测试；DNS/SP3名义共同地固位置差RMS4.367/3.594m，高度1.344/0.626m。01整点初始化含t0后2秒括点，明确历史回算；非实时可用性证明。复用缓存256单元有符号/均方残差预算，交叉抵消解释A/B效果反转；无新密度查询/模型/TIE/轨道。实际apex旧椭球常数明确，但不证明calczg零面，EXTERNAL_DATUM_UNVERIFIED继续，专家咨询仅草稿。102任务/2346历史SHA不变，Flow18失败保留；真实轨道BLOCKED，科学训练False。入口reports/SWARM_COORDINATE_ORBIT_READINESS_V1.md。

> 最新（2026-10-31，同期Swarm对照）：实际下载Jan4/Mar24 DNSAPOD0301两日原ZIP279730字节（各UTC30秒/2880条，目标各1441）；质量0名义有效，HAPI同点坐标/密度核对通过。复用原场103752次A/B/D/E查询，无GPU/TIE/轨道。主后窗共同N601/583，Mar24 Flow更新后18点明确拒绝，所有模型统一样本；A下八组相对RMS改善1.76%—39.80%，B下Mar24四组相对RMS反而增9.93%—22.03%，不得择优映射。8新测试、3072单元/20832标量及112插值独立核查，86输入/2346历史SHA不变，9图及讲稿完成。正式高度仍EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、科学训练False；观测原件与逐点表仅本地。入口reports/FOURCASTDEN_SWARM_OBSERVATION_COMPARISON_V1.md。

> 最新（2026-10-31，坐标/接缝）：事件感知原生密度接口和分段RK45组合已实现，17项CPU测试通过；192次真实查询与分支逐元素一致，188有效/4明确拒绝。120秒解析跳变测试P/V连续，tight位置误差3.248e-7m；未新增H6传播/GPU/TIE/训练。577旧Swarm/S7单因素复核仍是坐标假设敏感性，外部登记EXTERNAL_DATUM_UNVERIFIED不解除。Flow337坏列中334个界面质量在范围内而中点反演超界，独立矩阵/高精度复算指向交错层反演敏感性，非仅舍入；不能认定完整守恒律违规。现有Swarm观测无目标两窗重合且非171全状态。真实12h轨道BLOCKED，显式假设虚拟方案PARTIAL/待另授权。95输入及2346历史科学资产SHA不变，科学训练READY=False。入口reports/FOURCASTDEN_COORDINATE_AND_UPDATE_INTERFACE_V1.md。

> 最新（2026-10-31，6小时理想更新）：两个固定窗口、四模型新增8×6=48次forward完成，无Open-loop重跑。13UTC高层DEN相对RMS八组均改善54.37%—84.92%，但Mar24 Flow南高纬顶部恶化、热力重建失败列—时刻26→337；07重置成绩不计预测提升。基线576/96记录及10752独立标量复核通过，70任务/2346历史资产SHA不变。GPU监督47.75秒、峰值树RSS1.318GiB；16图及3分钟稿已生成。离线理想全状态更新非观测同化，不确定最佳周期；122候选科学训练READY=False保持，无轨道/TIE/训练。入口reports/FOURCASTDEN_IDEAL_UPDATE_6H_V1.md。

> GitHub同步成功（2026-10-31）：用户提供新的有效认证后，全部此前本地提交已安全推送main，含FourCastDEN虚拟轨道集成及重启审计成果，远端HEAD已独立核验。此前403是旧认证历史。按用户偏好仅配置本仓库、项目内socket的24小时内存认证缓存，不把令牌写文件/URL/Git配置；缓存过期/重启/令牌撤销后需重新认证。同步记录提交后再次安全推送并核对最终HEAD，无新科研实验。

> GitHub权限复核（2026-10-31，用户称已修改后）：有界重推仍403。独立API确认账号对仓库有admin/push且仓库未归档；最小Git内容写接口仍403 Resource not accessible by personal access token，响应要求contents=write。因此需再次核对本枚PAT所选仓库及Repository permissions/Contents读写并保存，不能仅据账号push=true判断令牌可写。未推送、未强推，原本地提交全部保留，令牌未持久化。

> GitHub认证更新（2026-10-31）：用户另提供临时PAT并要求后续优先此方式；只通过关闭回显的标准输入和Git进程内存使用，未写入文件/URL/配置。GitHub认证确认账号hhtbbc，但目标仓库push返回403 Permission denied；当前阻碍是令牌仓库写入权限，而非账号识别。需确认该仓库授权及Contents读写后再推。原提交保留，远端仍a53ce69，不绕过权限或强推。

> GitHub同步（2026-10-31，用户新授权）：待推送成果已检查，无大文件/权重/原始数组；服务器旧VS Code认证socket失效，换当前同用户通道后55秒推送超时，独立凭据预检12秒未取得可用凭据。连接器账号hhtbbc可读，但远端未包含4b5b3d7；本地成果完整保留，未强推/重建历史。需恢复服务器Git认证后继续，实际远端仍a53ce69。

> 最新（2026-10-31，AI密度集成）：复用既有预测，新增FourCastDENDensity原生查询与源方程驱动的TN/DEN/TLBC平均分子量反演→原生ZG诊断重建。11项CPU测试通过，含未来参考ZG毒化。Mar24 01—02时虚拟卫星A无阻力/B MSIS/C参考/D Direct共8次base/tight完成，556.789秒、RSS207.801MiB；6组配对收敛通过，D−C终点差0.005396859m，属于条件模型差而非真实轨道误差。正式外部高度登记仍未通过，轨道私有桥显式采用PROVISIONAL A假设，正式density接口继续拒绝；未来AI几何高度准确度未证明。29个Mar24 Flow重建无效列保留；新GPU/TIE/训练0，59输入及2346历史SHA不变，122候选门禁不改。入口reports/FOURCASTDEN_ORBIT_INTEGRATION_V1.md、docs/FOURCASTDEN_STATE_UPDATE_EXPERIMENT_PLAN.md。仅本地提交，不自动新增长窗/推理/训练。

> 最新（2026-10-31）：完成重启首分叉的离线复算与主线决策B。111行比较复现28/34 primary、9/9 secondary超差；12条UTC记录及160条rank驱动日志核对，2346项历史SHA不变。确认磁势回映射和istep首步分支路径不同，但首次恢复特有数值分叉仍未观测，不能归因于唯一数组。新增模型/编译/训练0；新4项CPU测试通过。建议连续积分与Restart工程问题解耦；科学训练门禁仍FAIL，原122帧不改。入口：reports/TIEGCM_RESTART_FIRST_DIVERGENCE_20261031.md、docs/TIEGCM_RESTART_MAINLINE_DECISION.md、docs/TIEGCM_END_TO_END_EXPLAINED.md。保留原未推送提交，本轮按最近远端限制仅本地提交，不push。

> 最新（2026-10-25接续）：2021双初态14天预热两组17天积分已完成（实际运行10月23日），450km候选密度P95=2.08102%、较7天降低64.54%；DEN/TN/风改善，O1/O2/N2未全部通过，科学训练READY仍False，122旧候选不改。详见本轮7vs14报告。

> 最新（2026-10-23）：2021双完整初场10天配对完成，14400步/1507.41秒，A及2022未重跑。450km全候选密度差P95=5.86926%，多变量/局部门槛FAIL，不能解除预热限制，科学训练READY=False。见本次敏感性报告及本文末节。

> 最新（2026-10-22）：两日期四模型连续6h完成，48正式forward+1短例、232测试；增强活动窗出现History中段/log末段条件优势，12/24h仅设计。

> 最新（2026-10-22）：五日期四模型统一01时短窗完成，新增16序列32forward、Jan4只读，226测试；6h仅设计，未训练/轨道。

> 最新（2026-10-22）：History首次复现及四模型统一01时基线完成，221测试通过。单窗History未优于Direct，详见末节；无训练或扩窗。

> 最新：五日期官方log-DEN及三模型共同物理评价完成，215测试通过；log全层绝对指标改善但高层相对指标未改善。无训练或扩窗。

> 最新（2026-10-22）：五日期Direct/Flow两小时检查完成，新增8序列/16forward，206测试通过；log-DEN仅静态审查，未训练或扩窗。

> 最新（2026-10-22）：官方Flow两小时复现及Direct/Flow同窗对照完成；198测试通过。尚无总体模型优劣或真实大气/轨道精度结论。

> 最新：第一阶段工程/条件成果已整理，正式科学验收待完成；FourCastDEN Direct两小时自回归已完成，第二阶段A启动，未训练。详见末节。

> 最新：统一H6的C0—C3六小时条件密度对照完成，详见末节及COMMON_FORCE_DENSITY_ORBIT_COMPARISON。正式物理精度门禁仍保留。

> 最新状态：H6六小时数值门禁完成，共同配置仅供PROVISIONAL条件实验；详见本文末节。以下早期摘要保留作历史记录。
更新时间：阻力接口与TIE-GCM2.0准备阶段完成；实际UTC见logs/drag_tiegcm_delivery.json。
当前阶段：可替换密度/风/气动参数的阻力模块及合成验证完成，28项测试通过；TIE-GCM2.0项目内栈编译链接及4rank官方2002默认单日正常完成。未做真实Swarm阻力对照、未做2023 TIE场；Cd/几何/推进器解释和spin-up等仍待解决。最新记录见末节。

## 初始化时已完成（历史快照）
空目录与路径检查；服务器环境检查；全部规划目录；长期规则/计划/技术路线；本地缓存入口；不含pip的隔离venv；论文与两个Zenodo记录核验；90,106字节源码包下载、MD5校验及静态配置核对。

## 初始化时的问题（历史快照，最新状态见末节）
ensurepip缺失；Python3.12与作者3.10/Windows配置有差异。权重/归一化/测试数据未下载与验证。2023测试集18.15GB，需单独批准或获取小样本。未执行模型推理、训练、真实数据读取、动力学程序或物理实验。模型结果未经过任何项目实测验证。

## 初始化后的入口（历史记录）
先读 AGENTS.md、此文件、WORKLOG.md、docs/RESOURCES.md；source scripts/activate.sh。等待用户下达10月19日后续工作：论文精读与Linux最小依赖方案，明确测试样本获取方式。不得自动推进10月20日或启动训练。

## 2026-10-19正式工作进展（覆盖上文初始化状态）
源码/学习/最小数据/环境文档已建立；.venv310可用、A100 CUDA验证通过、原AFNONet结构构建通过；三个真实小时样本与两套静态包已校验。权重包下载和最终单步验证进行中，最终结果以此文件后续记录及logs/minimal_validation.json为准。原.venv与初始化文档保留，今日没有重训练或完整测试集下载。

## 2026-10-19最终状态：当日任务完成，已停止
- 源码已获取并安全解压，原始代码保持不变，分析及补丁已留档。
- Python3.10.19位于项目内，.venv310可用；torch2.4.1+cu121调用A100成功，63包依赖检查通过。
- 四个权重已下载/校验，Direct严格加载成功；其他三种未运行推理。
- 真实最小样本三帧已通过Range取得，未下载完整18.15GB数据集（81.5GB说法未被当前资源清单证实）。
- Direct在2023-01-04 00→01 UTC单步预测完成，独立指标重算与反归一化检查通过。结果experiments/20261019_minimal_direct/result.npz；逐层指标results/metrics/20261019_direct_one_hour.csv；证据logs/minimal_validation.json、independent_result_checks.json。
- 验证状态：原模型结构/权重/单步运行已验证；多步/全年/磁暴/观测/轨道物理验证未完成。没有训练、动力学开发或10月20日可视化实验。
- 剩余问题：作者训练流程不完整；原配置/索引存在缺陷；Python补丁版本及CUDA runtime与作者环境不同，未跨环境数值比较；原NPZ缺单位元数据，压力层高度映射和ZG用途需核对。测试数据小窗口已取得，不再以“完全无真实数据”作为阻碍。
- 下次入口：先读长期规则与本文件最后一节、WORKLOG最后记录，source scripts/activate310.sh，查看docs/learning_notes/FOURCASTDEN_INTRO.md和logs/data_static_inspection.json。待用户10月20日指令后开展TIE-GCM驱动/变量/坐标/单位学习，读取已有真实样本并绘首张真实密度分布图；暂不新增大规模下载。

## 2026-10-19早会后最终状态（最新）
- 当前主线：第一阶段A=历史TLE/SGP4、B=经验大气/RK45、C=TIE-GCM2.0/RK45，以Swarm精密SP3参考验证；AI复现/改进转第二阶段，替代/效率转第三阶段。
- 今日完成：四份新方案与长期规则/计划更新；Swarm-A三份0203日SP3下载/CRC及SHA256，内部SP3-d/GPS/IGS20，10秒、25920点，连续；8条同星历史TLE取得/校验并冻结t0前最近一条；GFZ小窗口驱动取得；TIE-GCM2.0官方标签源码固定并安全解压，只读检查。
- 最小实验：SP3 reader和概览图完成，5单元测试通过。位置km→m、速度dm/s→m/s已验证；本次无时间尺度/坐标变换、无SGP4/RK45传播、无TIE-GCM编译/仿真、无新包安装和训练。
- 推荐Swarm-A（NORAD39452），48小时候选UTC2023-03-21 00:00:02→03-23 00:00:02；正式GPS/UTC转换、EOP、质量与机动状态仍待核验。TLE来自ETH/CelesTrak归档，Space-Track无凭证401；TLE历元早于t0但当年发布时间未证实。
- 阻碍：Fortran/MPI/NetCDF-Fortran/ESMF与csh工具未就绪；2.0原始IGRF不适用于2015后需官方更新并验证；2023完整驱动/初始场/spin-up未完成；实际质量/姿态面积/Cd和SP3xVAL尚缺。没有凭空填写物理参数。
- 现有FourCastDEN资料、权重、样本、单步结果原样保留，属于已完成工程基础，当前不继续训练/优化。TIE源码third_party/TIEGCM2.0保持原版，更新apex只归档尚未应用。
- 下一次入口：读AGENTS、本文件最新节、WORKLOG早会后记录及四新文档；source scripts/activate310.sh可复查SP3，先查logs/swarm_sp3_inspection.json和swarm_tle_audit.json。待10月20日指令后优先时间/框架/数据质量核验与独立轨道环境准备，不自动沿用旧AI主线日程。

## 2026-10-20最终状态：SGP4基准完成，已停止（最新）
- 已实现SGP4/TEME传播、冻结IERS与GPS/UTC、带速度的TEME/ITRS/GCRS转换、SP3 SI标准结构、RAC与位置差统计；仅今日授权范围，无RK45/TIE-GCM/训练。
- 同一TLE（归档id274764，历元2023-03-20 20:30:00.330336 UTC，起点前3.5004638小时），48小时2023-03-21 00:00:02→03-23 00:00:02 UTC。300秒577点先导通过，60秒2881点正式通过。
- 正式位置差：初始518.729191m，平均625.565892m，3D RMSE763.845573m，采样最大2247.936538m，终点1724.639883m。相对指定SP3产品，不是绝对真值或纯传播误差。
- 13项自动测试通过；IERS-B全覆盖、无SGP4错误/时间错配/非有限点；独立恒星时公式、坐标往返、RAC范数/CSV重算通过。新run-tag重复两采样结果数组及CSV一致。
- 三图results/figures/20261020_sgp4_{orbit_3d,position_error,rac_errors}.png；CSV results/metrics/20261020_sgp4_60s_errors.csv；标准化参考data/processed/swarm_a_sp3_standard_20261020.npz；主报告reports/SGP4_SP3_BASELINE_2026-10-20.md；汇总experiments/20261020_sgp4_60s/summary.json。
- 限制：8条TLE的逐条历史发布时间/抓取时间仍未知，当前仅历史历元前置对照；SP3xVAL/机动情况与参考协方差仍缺；IGS20按ITRF2020对齐ITRS使用，未估计实现偏差，不做厘米级精度声明。
- 复用.venv310，仅新增5个兼容包，无系统安装；入口scripts/activate_orbit.sh。原始SP3/TLE未重下载、未覆盖，既有AI研究不改。发现并在传播前修复ERFA早期闰秒表加载问题，初始失败日志保留。
- 下一次入口：读本节与WORKLOG最新节，先看技术报告和结果汇总；待用户指令再设计RK45二体与守恒/容差验证。加入阻力前需补有来源的质量/姿态迎风面积/Cd，不能自动用经验常数冒充实物参数。今天到此停止。

## RK45两体阶段最终状态（最新，用户授权的下一阶段）
- 完成two_body.py、通用rk45_propagator.py、run_rk45_two_body.py及4项新增测试；全套17项测试通过，复用.venv310，无安装、下载或全局修改。
- 400 km理想圆轨道：理论5553.624271252228 s，计算5553.624271645221 s；单圈闭合0.003185124 m，速度闭合2.95437e-6 m/s；10圈最大采样能量漂移1.51219e-9、角动量向量漂移7.56097e-10。五组容差/步长实验验证收敛。
- Swarm-A原生SP3单历元P/V于2023-03-21 00:00:02 UTC完整ITRS→GCRS转换，无未来拟合和中途修正。连续48小时、60秒2881点：起始约1.16e-10 m，均差2282136.241546 m，RMSE2629254.101844 m，最大/终点4538129.203999 m。
- 基准rtol1e-10，atol位置1e-3 m/速度1e-6 m/s，max_step30 s；5764接受步、34586次函数调用。更严容差/15秒步长的48小时轨迹最大差4.198266 m，是数值收敛证据，不是严格误差界。长时大误差主要反映两体物理不足，不能当作积分算法失败。
- 六图results/figures/rk45_two_body_v1_*.png，轨道/守恒CSV results/metrics/rk45_two_body_v1_*.csv；状态/完整统计experiments/rk45_two_body_v1/；报告reports/RK45_TWO_BODY_BASELINE.md；测试logs/rk45_two_body_tests.log。原始数据与SGP4正式产物SHA256不变。
- 限制：SP3是事后参考，协方差/机动验证缺失；IGS20作为ITRS实现的假设未作额外校准；SGP4历史TLE与RK45 SP3初态不同，不能将对照图解释为积分器排名。
- 下一入口：source scripts/activate_orbit.sh，阅读新报告/summary。等待用户授权后才增加独立J2力项，保持积分器/初始化/评价一致并检查对称轴及进动。当前不开发J2/阻力/TIE-GCM；阻力前仍需质量/姿态面积/Cd来源。到此停止。

## J2阶段最终状态（最新，用户授权范围已完成）
- 新增src/orbit/j2.py、scripts/run_rk45_j2.py、tests/test_j2.py及reports/RK45_J2_BASELINE.md；复用原通用RK45、时间/完整状态转换和评价模块，无已有动力学代码变更、无依赖安装。IERS参数μ=3.986004418e14 SI（不变）、R=6378136.6 m、J2=1.0826359e-3；原文/哈希归档docs/references/j2/。
- 地固ITRS重力对称轴以ERFA c2t06a转入GCRS，冻结IERS-B/闰秒、TT/UT1/xp/yp；不假设GCRS Z恒等地球轴。起点倾角0.128182408°。60秒轴网格插值、中点直接计算及Astropy独立变换核对通过，拒绝越界。
- 22项测试通过（原17+新5），正式传播前门禁通过。赤道J2向内0.012475493 m/s²，轴上向外0.024950986 m/s²（r=6778137 m）；r^-4、势能负梯度、Orekit分量公式和旋转协变通过。固定轴48小时能量/轴向角动量相对漂移2.93296e-9/1.46434e-9；RAAN实测-4.145009913°/天，对比一阶-4.127638009°/天，相差0.420868%。
- Swarm-A同一SP3 t0 P/V、同窗口2023-03-21 00:00:02→03-23 00:00:02 UTC、60秒2881点、同容差/30秒max_step。A数组与保留的两体基准完全一致。B=中心+J2：平均13053.035780 m、3D RMSE16157.482587 m、最大34991.847009 m、终点33772.321699 m；RMSE降低99.385473%，终点降低99.255810%。全部非起点采样改善，仅限本窗口/采样。
- B R/A/C RMSE=430.117159/16150.018370/236.958701 m；残余沿轨MSE占99.907628%，仍有长期负沿轨偏差。不能将未建模残差直接归因于阻力。
- rtol1e-10与1e-12、max_step30/15秒对照：48小时最大状态位置差4.094350 m、速度差0.00457118 m/s，收敛通过。A/B均5764接受步、34586函数调用；各3次积分中位时长约0.902199/3.762573 s（不含EOP/变换/绘图）。
- 六图results/figures/rk45_j2_v1_*.png；逐点误差/收敛和耗时CSV results/metrics/rk45_j2_v1_*.csv；状态/验证/完整汇总experiments/rk45_j2_v1/；测试/主运行/独立重算日志logs/rk45_j2_*。原始轨道、EOP和既有实验/报告/图等62个受保护文件哈希不变。
- 限制：SP3后处理参考、协方差和机动资料不足、框架实现差异；无实测dX/dY修正（与原Astropy保持一致）；牛顿原型尚未处理高精度TCG/TT兼容缩放；静态J2不是完整重力场。下一阶段前先读报告。
- 下一入口：source scripts/activate_orbit.sh；新run-tag可复现。等待用户授权；后续阻力需卫星质量/姿态面积/Cd来源、相对风速及密度单位/时间/高度接口验证，校准和评价区间隔离。当前停止，不自动进入阻力/TIE-GCM/FourCastDEN。

## 大气阻力与TIE-GCM2.0准备阶段（最新，已停止）
- 新增orbit/drag.py、atmosphere/density_interface.py，接口分离密度、相对地面中性风、卫星参数/姿态面积回调；真实框架用冻结EOP的完整GCRS/ITRS速度，不重复扣地球自转；积分器/原引力/J2未改。全套28测试通过，含rho/速度为零、方向/比例/SI/非法值、完整框架共转和轨道能量做功。
- 合成演示（不是Swarm）：m100 kg、A1 m²、Cd2.2、rho1e-12 kg/m³，400 km/3圈，能量变化-72.335582 J/kg、阻力比功-72.337376 J/kg，相对差2.48e-5；更严解最大位置差0.00523623 m。图/CSV/日志/summary保存在drag_synthetic_v1前缀目录，报告reports/DRAG_MODULE_VALIDATION.md。
- Swarm同期官方SC_ADYN 0601三天与DNSAPOD0301三天已取得/CRC/SHA/CDF读取；SC m_SC：03-21为400.337—400.447 kg、03-22为400.341—400.454 kg，正式不确定度未知，不能用473 kg发射质量。A_head/right/left/down是3分量截面相关向量，未核实全部几何/姿态含义；STR同期文件可下载列表已证实但未下载。仍无可直接采用的Cd或β(t)。
- SC_ADYN 03-21/22分别150/59条记录dt_thr>0，f_thr却全0，平台/姿态位标志和03-22的42秒空隙尚待解释，不能断言无机动/净推力。DNS每天2880点/30s，三天validity0，kg/m³；是沿轨事后POD密度、与SP3相关，不是全球预测或独立真值。参数报告docs/SWARM_DRAG_PARAMETERS.md及logs/swarm_*dynamics*、swarm_dns_cdf_audit.json。
- TIE栈在.envs/tiegcm，GNU12.4/OpenMPI5.0.8/NetCDF-C4.9.2/Fortran4.6.1/ESMF8.6.1；74包252.2MB，锁configs/tiegcm-stack-explicit.txt。源355文件与原包逐一相同，3个补丁只放构建覆盖层；nchist局部F77兼容选项已审查。4rank/5°/60s的2002默认单日1440步，returncode0，墙钟152.248519s，两个NetCDF共226636752字节；没有运行2023或多日spin-up。
- DEN实际ilev/g cm^-3、ZG ilev/cm已核验并显式换SI；次历史TN/UN/VN顶层fill dtype导致自动掩码失败，最终检查显式掩码且确认仅顶层。默认场顶448.964—513.086 km，不能保证Swarm460.312—489.989 km全覆盖。400km密度示例图明确2002默认低太阳场，不是2023。短例重跑主双精度有约1e-12K/1e-10cm/s舍入差，次历史DEN/ZG逐位一致；不声称官方benchmark回归。
- 依赖安装异常：初次micromamba create意外登记/root/.conda/environments.txt一行，已终止并改为经源码审查的既有prefix install路径；第二路径前后外部文件SHA/mtime不变。没有擅自外部清理，等待用户对仅删除该登记行的明确授权。事件logs/tiegcm_registry_incident.json。不能宣称本次从未越界。
- 其他初始失败均保留：旧GNU接口/BOZ/iprm尺寸、OpenMPI5无pt2pt组件、单rank60秒限时；4rank短例/单日成功，无运行中进程。cdf只新增cdflib1.3.6于.venv310，不改系统/其他项目/FourCastDEN；历史实验与原始轨道哈希保持不变。
- 新文档：reports/TIEGCM2_ENVIRONMENT.md、DRAG_MODULE_VALIDATION.md；docs/TIEGCM2_EXECUTION_PLAN.md、SWARM_DRAG_PARAMETERS.md、DENSITY_COMPARISON_DESIGN.md。旧TIE方案保留历史状态，当前以新报告为准。
- 下一入口：先读本节/WORKLOG/新报告；等指令处理SC标志/推力/姿态几何及Cd来源，TIE2.0官方2015后IGRF更新和2023驱动/初态/spin-up设计。B/C仅密度替换，共同气动参数/风/引力/积分不改，禁止未来SP3反向拟合。不自动开展真实阻力或2023/长期TIE仿真。


## TIE-GCM 2023适配准备（本次最新状态；系统日期2026-10-19）
- 官方固定提交84185ee0b97307567c78e32ce85643b48a5cc1a9 apex覆盖层已编译链接，experiments/tiegcm2_apex2023_v1；源码实际本来为apex.F90，首次文件名断言失败保留后修正。来源/新旧源/补丁SHA在apex_provenance.json，原third_party树不变，链接无重复apex符号。
- 官方更新含2020/2025主场及2025—2030SV；2023系数插值可用，NCAR的2020系数精度与NOAA DGRF2020小数位不完全一致，不宣称逐项完全相等。独立球谐势梯度核对feldg最大1.956e-5 nT差，验证算法而非独立观测/系数认证。
- 新10分钟2002默认4rank例正常退出2.269776s，不是2023结果；新旧DEN最大差6.939e-18g/cm³、ZG4cm，未要求逐位一致。报告reports/TIEGCM2023_APEX_VALIDATION.md。
- 2023驱动data/processed/tiegcm2023/gpi_20230312_20230325.nc：14日/112条Kp，valid03-14—23，Fobs及中心81日F107A，全部Kp/ap/Ap definitive，太阳API无逐条质量旗标。静态/NetCDF回读及实际rdgpi/getgpi消费者通过，未积分。报告reports/TIEGCM2023_DRIVERS.md，audit/sourcehash在logs；Ap日均一致。使用未来中心平均、事后地磁/姿态/IGRF资料，全部标hindcast。
- 实际util功率/电势公式不同于gpi旧开头注释；真实配置要禁用固定KP/F107/F107A/POWER/CTPOTEN覆盖，GPI日期越界主动拒绝。首次消费者忘设rd_kp、传86400秒日志保留并修正；重复独立读取通过，不是2023仿真。
- 初始化源码支持SOURCE_START选择旧源记录、START_YEAR/DAY设置目标初始日历；尚未实测2023日历适配/启动。3/7天方案docs/TIEGCM2023_INITIALIZATION_SPINUP.md待授权，未运行。当前可准备有限2023启动诊断，不能认为已有可信2023密度。
- 高度风险docs/SWARM_TIEGCM_HEIGHT_COVERAGE.md：真实2023覆盖率N/A；WGS84与ZG基准未闭合、可能超顶，禁止外推。新增保守8角stencil覆盖率检查，不是完整读场/坐标接口。
- 新取得3天STRAATT，保留CRC/SHA清单；3月22日80条/23日10条NaN四元数；q明确S/C→ITRF但标量顺序/符号/机动code4未核实。质量约400.3—400.5kg有记录，无正式sigma；面积投影、Cd和平台/推进器定义仍缺。补充docs/SWARM_DRAG_PARAMETERS_SUPPLEMENT.md。
- A/B/C/D新协议docs/ORBIT_DENSITY_EXPERIMENT_PROTOCOL.md；C/D只换密度，共同风/其他力/参数/初态，不用未来SP3拟合。当前不能开展真实阻力精度结论。
- 本次31项自动测试通过logs/tiegcm2023_all_tests.log；659既有源/实验/数据/报告文件SHA未变logs/tiegcm2023_preservation_check.json；无环境安装、无3/7天spin-up、无2023模型积分、未触碰外部登记记录。
- 下一入口：阅读六份新文档和日志；待用户授权后仅运行有资源上限的2023日历/驱动短段验证，再决定spin-up；并索取/核实ESA产品定义、Cd和面积/机动。当前任务结束停止。


## GitHub仓库提交准备（2026-10-19，最新）
- 按用户要求在唯一工作区内建立.git，分支main，origin=https://github.com/hhtbbc/261016project.git；无强推、无其他仓库改动。
- 已提交自研代码/测试、文档/报告、配置/补丁、图表/CSV、轻量实验与审计记录；.gitignore排除环境/缓存/临时、原始数据、第三方完整树、模型权重及编译/大状态文件，全部原文件仍在本地。资产清单configs/external-assets.json列出566文件共6221218821字节；并非完整数据备份。
- 增加docs/REPOSITORY_GUIDE.md、README最新入口与Orekit官方原LICENSE/NOTICE；Git提交身份仅项目内配置hhtbbc/254247411+hhtbbc@users.noreply.github.com，无全局Git配置修改。
- 首次push失败：VS Code认证socket ECONNREFUSED、GitHub No anonymous write access / Authentication failed；本地日志logs/github_push_initial.log。没有可用SSH客户端/agent工具。**尚未推送成功**，等待用户在服务器/VS Code恢复GitHub写入认证，不能将公开只读访问当作写权限。
- 完成常见凭据模式/文件体积/外指链接扫描，未发现命中；仅为发布检查，未重跑物理仿真，现有31项测试日志保留。归档参考及原始补丁有既存空白告警，未改写原资料。
- 下一入口：恢复认证后source scripts/activate_orbit.sh；git push -u origin main；比对git ls-remote origin refs/heads/main与git rev-parse HEAD，然后补记成功状态。当前科研阶段和未解决物理条件不变。


## GitHub推送成功（2026-10-19，最新）
- 用户恢复登录后，旧会话仍引用失效认证socket；只在本次Git进程环境中改用同一用户的当前有效VS Code认证通道，未修改全局配置/存储凭据。
- git push -u origin main返回0；首次成功的本地与远端main均为b6c284cb181a83b48688f4bdbc18e8b4132ac69f，已实际比对。目标https://github.com/hhtbbc/261016project。
- 本条及仓库说明补记一并提交推送；最终HEAD/远端一致性记录本地logs/github_push_verification.log。科研代码/数据/实验未改，原始数据、模型、环境等继续留在本地。
- 推送已完成，后续科研任务仍等待用户指令。


## 2023首次真实日历启动验证（2026-10-19，最新）
- 用户只授权一次10分钟；已执行且停止：experiments/tiegcm2023_startup_10min_v1，START_YEAR2023/DOY77，SOURCE_START80 0 0只读2002初猜；4rank、60秒、10步、5°，未修改原源码/restart，未下载/安装环境。
- returncode0、NORMAL EXIT，墙钟2.396588s，采样进程树RSS峰987189248字节（共享页重复计入/可能漏瞬时峰），两NetCDF67015120字节；60s超时/16GiB合计RSS/8GiB进程地址/512MiB输出/10GiB余盘门槛未触发，退出无残留模型进程。
- 日历输出2023-03-18 00:00/00:05/00:10，day77/calendar_advance1。apex更新对象实际调用年份2023；GPI首步实际请求2023/77/60s。10个分钟日志/5与10分钟主次历史驱动核对通过，最大double差2.8422e-14，Kp2、POWER27.03880839GW、CTPOTEN48.2kV；00:10 F107137.07058677/F107A161.80066164。
- 关键启动限制：t=0仍继承restart F107/F107A70、POWER18/CTPOTEN30，Kp缺失；从首步60s才用实际2023 GPI。不得将t0当2023驱动/平衡场，也不是固定配置覆盖。原日志CTPOTEN有旧Volts误标签，NetCDF/公式为kV。
- DEN/ZG/TN/UN/VN/主成分基础检查通过：DEN全垂直域1.34999648e-13—1.19784682e-6kg/m³；TN147.773—787.067K；高度递增。5/10分钟顶高449.03812—510.97656/449.09100—512.38628km，仍有Swarm超顶风险。TN/风顶层padding显式掩码；成分顶层有值，不套同一掩码，主要mmr和≈1。
- 相同apex.o独立subsol函数核对Astropy太阳/EOP通过（不是第二次模型运行/不是运行内太阳打点）；最大纬/经差0.00076531/0.00771561deg。原整数年apex初映射/分数年推进和太阳近似保留，未声称完整科学验证。
- 新脚本run_tiegcm2023_diagnostic.py、audit_tiegcm2023_diagnostic.py、check_tiegcm2023_solar.py、plot_tiegcm2023_diagnostic.py；新4项门禁测试，合计35测试通过。一次launch_once拒绝同目录再次启动，所有新产物拒绝覆盖。
- 首次静态错要求restart含N2、首次审计错将温度顶层掩码要求套到成分、太阳探针初次缺src导入路径：均已定位修正并保留失败说明/日志，未重复模型积分。659历史保护文件SHA未变。
- 新报告reports/TIEGCM2023_STARTUP_DIAGNOSTIC.md、决策docs/TIEGCM2023_SPINUP_DECISION.md；原生ZG顶高/400km诊断图results/figures/tiegcm2023_startup_10min_v1_native_fields.png，明确NOT spun up。审计JSON/配置在运行目录；完整小日志和测试可入库，大NetCDF仍本地。
- 决策：短时启动基础工程条件通过，尚未证明跨日/续算/多日稳定性和spin-up收敛；建议另授权有限更长/跨日续算兼容性验证，3/7天仍仅候选。Swarm参数/高度基准/机动风险未解决，不运行真实阻力或spin-up。
- 本次按新增长期GitHub规则安全提交并推送main；最终提交/远端一致性见本地logs/tiegcm2023_startup_github_verification.log，认证/冲突失败必须如实报告。科研范围到此停止。


## 2023跨日/Restart静态阻碍（2026-10-19，最新）
- 本次用户最多授权A连续20分钟+B1十分钟+B2十分钟；**实际启动0次**。原input.F948—960要求START与SOURCE_START时/分一致，只有日可不同。原2002场仅80 0 0，目标77 23 50不合法；将SOURCE_START改80 23 50也没有可读记录。没有修改原源码/重标时间/拼接状态/伪造_NM，也未追加预积分。
- 已检查data/experiments全部13个带mtime NetCDF，无23:50完整primary；logs/tiegcm2023_restart_inventory.json。可执行、GPI与原场SHA匹配前次成功诊断，logs/tiegcm2023_restart_asset_check.json。旧659保护文件与前次2023两NetCDF SHA不变，logs/tiegcm2023_restart_preservation.json。
- primary完整结构34项：当前预报/诊断状态、10个_NM和6个下边界，float64；原文件结构合格不代表续算数值已验证。次历史不够。官方continuation路径是省略SOURCE、从OUTPUT按START检索完整主历史、保留initial_year/day/mtime并append；未来在独立目录使用完整checkpoint字节快照且保留原B1，不能只靠显式SOURCE重置origin就声称严格等价。
- 新增src/atmosphere/restart_validation.py、tests/test_tiegcm2023_restart.py（7测试）；scripts/run_tiegcm2023_restart_validation.py是**仅静态准备入口，没有模型启动功能**，输出experiments/tiegcm2023_restart_static_v1/{static_audit,comparison_rules,tolerance_sensitivity}.json；A/B1/B2均DRAFT_NOT_RUN。全套42测试6.763s通过，logs/tiegcm2023_restart_all_tests.log。
- 预注册float64 rtol1e-10/float32 1e-6及按SI物理量的atol；算术ULP敏感性检查而非模型数值敏感性实测。连续与分段实际DEN/ZG/TN/风/成分误差、跨日稳定性均N/A。只生成状态CSV与输入推导驱动期望CSV，未做伪零差图表。零点期望F107141.04375、F107A161.7550154321、Kp1.5、POWER22.3223714449GW、CTPOTEN39.3kV，尚非模型读取记录。
- 报告reports/TIEGCM2023_RESTART_VALIDATION.md、决策docs/TIEGCM2023_SPINUP_READY.md。阻碍为合法起始状态，不是资源已超限；三段预计约260MiB输出、各数秒，预算已登记但未实测。
- 下一步优先提供/取得合法23:50完整主历史；如需从现有初猜生成，建议另授权一次2002默认00:00→23:50准备运行，1430步/4rank、只存完整主历史初末约34MB、预计151s，墙钟上限申请300s。它是额外准备启动、超过本次最多3次及90s限制，未运行。不能宣布多日spin-up就绪。
- 按长期规则提交/推送本次静态结果；实际HEAD/远端核对见本地logs/tiegcm2023_restart_github_verification.log，失败不得声称成功。本次科研工作停止，等待解除源时刻阻碍；不运行spin-up/Swarm真实阻力。


## 2023合法23:50检查点与跨日连续诊断（最新）
- 按最新授权仅一次2023-03-18 00:00→03-19 00:10积分：experiments/tiegcm2023_crossday_24h10_v1，4rank/5°/60s、1450步，returncode0、4条NORMAL EXIT，墙钟155.014390s。没有续算分支/额外重试/3或7天spin-up。
- 使用原合法SOURCE_START80 0 0与目标77 0 0；连续START/STOP/HIST相接序列配合MXHIST_PRIM1，模型原生写出四个单记录完整primary（00:00、23:50、次日00:00、00:10）；次历史仅末3时刻。primary_002.nc即合法23:50独立checkpoint，16993204B，SHA d0aab5804eeab7680977f0fa9ad1de165600fd884bde2ddc1e0c6754c5ab9a4f，无未来记录，无裁剪/重标/伪造_NM。
- 检查点34项float64状态/前一时间层/下边界、维度/单位/有限值/时间属性通过；year2023/day77/mtime77 23 50、initial_year/day/mtime2023/77/(77 0 0)。源码continuation输入前提成立，但实际恢复与连续/分段一致性仍未测试。未来只能对完整checkpoint副本原生无SOURCE续算并保留原文件。
- GPI实际跨日通过：00:00 F107141.04375、F107A161.755015432099、Kp1.5、POWER22.3223714448845GW、CTPOTEN39.3kV；145个独立runtime打印和3目标时刻主/次历史核对通过，double差最大2.8422e-14。冷初始echo仍带F10770/旧iter115200，暖态iter112310/112320/112330与日历一致，未改初始元数据。
- DEN全域9.4387654e-14—1.19825849e-6kg/m³、正有限；ZG逐列递增；TN有效147.417—1108.968K；主要mmr约和1；TN/风及_NM顶层padding显式mask，34主状态无NaN/Inf，日志无异常模式。末3时刻顶高545.36448—677.24912km范围，较冷场抬升；不是03-21—23的Swarm实际覆盖率，ZG/WGS84未核实，不能宣称沿轨查询全有效。
- 峰采样进程树RSS990973952B≈945.07MiB（共享页重计/可能漏瞬态），NetCDF92072344B≈87.807MiB；总输出512MiB/RSS16GiB/余盘20GiB/墙钟300s均未触发；每进程CPU300s，已替换旧60s限制；无GPU，无残留模型进程。963份旧文件哈希未变，原始2002场/可执行/GPI/apex哈希匹配，冷初始34字段与此前诊断逐位相同。
- 新run/audit/plot_tiegcm2023_crossday.py、src/atmosphere/tiegcm_drivers.py与8项新测试；全50项6.582s通过。报告reports/TIEGCM2023_CROSSDAY_DIAGNOSTIC.md、方案docs/TIEGCM2023_RESTART_NEXT_STEP.md；配置/审计/资源/未来分支草案JSON在运行目录；真实驱动CSV/图在results，原始NetCDF留本地。
- 下一步需新授权两个10分钟原生continuation分支B1（23:50→00:00）、B2（00:00→00:10），只比较本次保存的共同时刻；禁止把包含未来记录的连续参考放进可写OUTPUT。尚不宣布spin-up收敛/多日工程全通过，Swarm气动/机动/高度基准风险仍在。本次停止，安全GitHub同步结果见本地logs/tiegcm2023_crossday_github_verification.log。

## 最新任务：2023原生continuation验证（2026-10-19会话）
B1仅启动1次，2.183秒正常退出，时间/驱动/10步通过；完整primary 28/34超差，6项下边界相同，共同secondary 9/9超差。B2按门禁未运行。原23:50检查点及989项既有科学文件核验未变。56项自动化测试通过。当前不具备正式分段spin-up等价性条件；下一入口为reports/TIEGCM2023_CONTINUATION_VALIDATION.md与docs/TIEGCM2023_SPINUP_READY.md，等待授权定位原生电动力内部状态重建差异。未做spin-up/Swarm阻力实验。

## 最新：Restart源码定位与连续spin-up备用方案（2026-10-19）
仅只读分析，新增模型积分0次、编译0次。已确认磁势/POTEN映射、istep首步电场重建及上下边界赋值路径不同，尚未证明唯一根因。B1失败与B2未运行保持不变。新报告TIEGCM2023_RESTART_ROOT_CAUSE_ANALYSIS.md，备用docs/TIEGCM2023_CONTINUOUS_SPINUP_PLAN.md；模型/源/数据哈希及驱动覆盖静态复核见experiments/tiegcm2023_restart_analysis_v1/static_audit.json。推荐C：优先另授权S3连续5天10分，Restart限时诊断并行。S3/S7线性墙钟约771/1387秒，输出约2.47/2.57GB，均非实测；本次未生成运行器、补丁或运行命令。等待下一条授权。

## 最新：S3连续多日运行完成（2026-10-20收尾）
实际一次S3，2023-03-18 00:00→03-23 00:10，7210步/4rank/5°/60s，正常退出；墙钟786.805456秒，合并监控峰RSS947.293MiB，NetCDF2471152364B，最大卷192668980B。完整7主历史、293次历史时间记录，共同窗口290帧通过独立审计；冷00:00诊断未计算标N/A，292有效物理统计帧。721个runtime GPI打印/存储驱动核验通过，既有科学文件哈希未变。监控接管原因为冷echo误报风险，模型同一进程组连续运行，未重新启动。
63项测试通过，六张真实图及CSV完成。目标原生顶层ZG586.8335—741.1446km，Swarm WGS84高460.3115—489.9890km，基准未统一，精确沿轨有效率N/A。Swarm窗口浮点端点已用1微秒门限复核为17281样本，Swarm_window_review.json取代初稿相关字段。报告reports/TIEGCM2023_S3_RUN.md与S3_DATA_AUDIT.md；下次入口docs/TIEGCM2023_S3_S7_COMPARISON_PLAN.md。可以申请S7作敏感性对照，未证明3天收敛，未运行S7/轨道阻力/Restart修复。

日报入口：reports/DAILY_REPORT_2026-10-19.md，已区分当日执行与次日补充验收；科研状态不变。

## 最新：S7与S3/S7预热敏感性（2026-10-20）
一次S7从03-14 00:00至03-23 00:10，12970步、4rank/5°/60s；墙钟1382.676454秒，RSS峰944.566MiB，NetCDF2571233644B，11主历史/297次历史时刻（共同290）独立验收通过。无guardian、重试、continuation或新增轨道积分。冷echo DEN/ZG/N2限制性掩码逻辑经测试，76项测试通过。
S3/S7初始34物理字段逐位相同、26输出字段/公共网格和驱动一致。450km原生ZG全窗口密度RMSE7.6111e-14kg/m³、P95相对差5.980%；0→48h全球P95从6.601%降至4.016%。最后24h固定高度200—400km分区门槛通过，450/475/500km仍失败；TN/组分压力层门槛亦未通过，风矢量20m/s通过。3天预热未满足全部工程判据，不能称7天是真值。
两组目标原生顶高约587—741km/592—750km，Swarm椭球高约460—490km；高度基准仍未闭合，精确沿轨查询有效率N/A。数据/图/趋势/门禁详见reports/TIEGCM2023_S7_RUN.md、S7_DATA_AUDIT.md、S3_S7_COMPARISON.md。下一入口docs/TIEGCM2023_NEXT_STAGE_DECISION.md：优先高度登记与同起日不同合法初态设计；不自动更长预热/Restart修复/AI训练/真实阻力实验。

## 最新：原生ZG密度查询接口与外部坐标门禁（2026-10-20）
新增TiegcmDensityProvider，S3/S7共同290帧通过同一接口按需读取，八个时空列保守检查、垂直log密度/水平及时间线性密度、经度周期、极冠拒绝、单位转换和有界缓存。18项新测试通过，全套94项通过；46个原NetCDF前后SHA均匹配。每源1000次实际原生查询：S3平均11.292ms/P95 15.624ms，S7平均11.089ms/P95 15.401ms；进程峰RSS89.668/97.707MiB。线性垂直相对log方案差异P95约3.483%/3.493%，不是实际密度误差。
Swarm窗口17281点和WGS84坐标已复用原入口核对，但ZG下边界零面/纬度与WGS84严格关系仍未闭合，外部查询显式EXTERNAL_DATUM_UNVERIFIED，真实沿轨有效率/顶层裕量/密度曲线N/A。没有模型积分、真实阻力传播、训练或新依赖。工程接口完成，不代表物理适配完成。
入口reports/TIEGCM_DENSITY_INTERFACE_VALIDATION.md、SWARM_TIEGCM_COVERAGE_AUDIT.md，理论docs/TIEGCM_SWARM_COORDINATE_DATUM.md，离线证据experiments/tiegcm_density_interface_v2/audit.json。后续优先官方参考面澄清与同起日不同合法完整初场设计，具体见TIEGCM_NEXT_SPINUP_EXPERIMENT.md；任何新模型/轨道积分均待授权。本次结束后按规则同步GitHub并停止。

## 最新：PROVISIONAL Swarm坐标与沿轨密度敏感性（2026-10-20）
新增独立探索适配器及14项测试，正式密度/外部查询代码SHA保持不变，外部仍EXTERNAL_DATUM_UNVERIFIED；全套108项通过。官方ZCoordinates.pdf新增明确证据DEN在ilev，下边界实际为默认zbound+GSWM，仍没有严格WGS84零面转换。
粗采样577点×8假设×S3/S7共9232次，全部条件有效；通过后仅A0/B两映射完成17281个10秒点/源，共69124次，均条件有效，正式覆盖率仍N/A。S3/S7相对密度差P95为A6.0445%、B5.9749%，log RMSE0.048134/0.047789；这些不改变预热未全部通过的结论。A上−10/+10km人为扰动使密度中位数约+17.5%/−14.8%，不是已知高度误差范围。
完整A/B映射密度差P95约24%；粗采样拆分显示高度替换约24.1—24.3%，纬度替换约0.084%。A条件全轨迹垂直线性相对log插值P95约3.49/3.52%，不能当真实插值误差。29次经度接缝和高纬记录保留，未外推/补零/平滑。
粗/完整离线阶段32.074/162.686秒，累计峰RSS186.961MiB，主CSV47.18MB（全10秒表留data/processed，不上传）。54文件前后保护、3份SP3与旧审计哈希、独立前向WGS84几何/时间校验通过。报告SWARM_PROVISIONAL_DENSITY_ANALYSIS.md、TIEGCM_DENSITY_UNCERTAINTY.md，集成门禁ORBIT_DRAG_INTEGRATION_READINESS.md，证据experiments/swarm_provisional_v1。未启动新大气/轨道积分或训练。下一步优先官方登记、不同合法初场和气动/机动定义；任何新积分等待授权。按规则同步GitHub后停止。

## 最新：TIE-GCM密度接入RK45的探索实验完成（2026-10-20）
新增隔离ProvisionalDragForce，复用全部原时间/完整速度/J2/RK45/密度插值，正式外部接口拒绝行为和核心文件SHA不变。显式合成参数m400kg/Cd2.2/A1m²、共转零地固风，三重标记PROVISIONAL / SYNTHETIC_AERODYNAMIC_PARAMETERS / HINDCAST。新增6项测试，全套114项通过。
1h D0/D2及各tight门禁通过：最大阻力响应2.937451m，配对收敛差3.4087e-5m。随后D0—D4五组6h完成，另D0/D1/D2/D4四组tight；共13次真实初态探索传播，无失败重试或新大气积分。D1/D2终点差6.741712m，D3/D4差7.053848m；D1/D3映射差5.818585m，D2/D4差6.130734m。D1—D4对D0终点扰动109.588/116.330/115.407/122.461m，沿轨为主，均不是预测误差。阻力模约1.11e-7—2.12e-7m/s²。
6h抽查单轨基准/tight差约0.0584m，源/映射配对差收敛变化2.49e-5/5.02e-5m，冻结门槛通过；D3未单独tight，不泛化全面证明。45594次内部及2649次输出密度查询全有效、失败0；41次接缝邻列/2614次高纬查询通过审计。模型阶段1389.205s，峰RSS182.559MiB；计算后会话等待不计模型耗时，离线审计另19.579s。55项保护文件及旧SP3 SHA核验通过，原J2结果不覆盖。
交付报告PROVISIONAL_DRAG_ORBIT_EXPERIMENT.md、PROVISIONAL_DRAG_NUMERICAL_VALIDATION.md，缺口FORMAL_ORBIT_VALIDATION_GAPS.md，6张三重标签图、状态/模型差/资源CSV及experiments/provisional_drag_orbit_v1审计。原始逐查询压缩日志和NPZ约26.85MB留本地data/processed不上传。新核查6h窗口有22条非零dt_thr、f_thr全0、Maneuver_Id全0但质量位未解释；未用于拟合。正式高度登记、Cd/面积/姿态/推力、完整受力及高频场/初态敏感性仍未闭合。同步GitHub后停止，不继续48h或新的模型任务。

## 2026-10-20最新：NRLMSIS经验密度离线基准完成，等待指令

- pymsis0.13.0安装于既有.venv310，NRLMSIS固定2.1；70包依赖兼容，TIE环境未改。新接口支持显式冻结GFZ驱动、WGS84/ITRS和批量查询，失败报错；正式TIE外部门禁保持拒绝。
- 前日Fobs、目标日中心81日平均及7项Ap历史完整，ap/Ap均def，太阳API逐值质量未知；32条03-20—23边界审计通过，HINDCAST，不用Kp代替Ap，不走默认联网路径。
- 6小时SP3离线诊断：先73个300秒点，后361个60秒点，全有效；NRLMSIS密度1.129333e-12—1.805477e-12kg/m³，中位1.580192e-12。
- TIE相对NRLMSIS中位差S3/A−37.320%、S7/A−33.426%、S3/B−32.823%、S7/B−28.944%；全部TIE条件比较PROVISIONAL，不排名真实性。原46个NetCDF及2个查询CSV前后SHA相符。
- 全套126测试通过（新增12）；上游预存Fortran参考200行密度相对差最大0.043714%，低于其原0.2%舍入标准，不是观测精度。361点批量0.3405秒，标量均值2.026ms/P952.314ms，分析进程峰162.590MiB。
- 入口：reports/NRLMSIS_2023_DRIVERS.md、NRLMSIS_DENSITY_VALIDATION.md、NRLMSIS_TIEGCM_COMPARISON.md；audit在experiments/nrlmsis2023_v2，轻量CSV/五图nrlmsis2023_*。原初次脚本路径错误发生在读取阶段并保留日志，独立v2修正完成，未覆盖历史。
- 新TIE积分0、新RK45积分0；经验接口具备后续探索接入的软件条件，正式实验仍缺TIE参考登记、Cd/面积/姿态/推力及完整受力/初态与时间分辨率验证。停止等待新授权。Git实际同步以最终核对日志为准。


## 2026-10-20最新：D5经验密度轨道接入完成

本次只新增D5的1h基准/tight、6h基准/tight共4次传播，D0—D4没有重跑，133项测试通过。D5对D0六小时终点位移174.661680m，D5与D1/D2/D3/D4终点差分别65.074180, 58.332529, 59.255645, 52.201839m；均为PROVISIONAL / SYNTHETIC_AERODYNAMIC_PARAMETERS / HINDCAST模型差，不是正式预测误差。完整共同初态、力、气动/风、容差和输出冻结，NRL使用真实内部状态及WGS84，TIE A/B仍未正式登记。

三路线工程链路已齐备：历史TLE/SGP4、NRLMSIS/RK45、TIE条件密度/RK45；正式Swarm精度比较尚未完成，缺高度/气动/姿态/推力和完整受力、初态与高频场验证。阶段总结reports/PHASE1_ORBIT_DENSITY_COMPARISON.md，D5运行/数值报告MSIS_DRAG_ORBIT_EXPERIMENT.md及MSIS_DRAG_NUMERICAL_VALIDATION.md；实测数据experiments/msis_drag_orbit_v1。四次运行433.199s，峰163.195MiB，原122项保护哈希不变。无新TIE/旧D0-D4运行、无拟合或训练，完成后停止。Git实际提交/远端同步见任务结束核验日志。


## 2026-10-20最新：J3/J4无阻力扩展及正式参数审查完成

在不改原μ/R/J2/基础代码的前提下，核实GFZ EGM2008完全归一化C30/C40并按μR^n重表达为项目Jn，定义名义J2+静态J3/J4受控势，非完整EGM/IERS模型。9项新测试/全142通过，独立球坐标与势梯度、固定轴能量/轴向角动量及关闭恢复检查通过。

只新增G1、G2、G2-tight三次6h无阻力，G0读取D0；G1终点429.142m、全段RMSE418.474m；G2终点834.459m、RMSE731.931m，对比G0终点1066.087m/RMSE555.356m。G2终点改善但全段RMSE恶化31.795%，不挑点下结论。J3/J4分别引起终点923.004/815.786m增量，合计1735.560m，远大于旧条件密度差52—65m；不能把新旧引力差归因密度。G2 base/tight最大差0.058411m，配对变化1.58045e−5m；174项历史保护SHA未变。

新取得ESA官方公开链接5.13版2013产品定义并只存本地；识别q详细表/概览方向矛盾、Flags_Platform跨产品含义差异及f_thr单位mN。0601现行适用性、四元数顺序/几何/Cd/推力仍未闭合；未启用真实参数。为PDF阅读仅新增项目内pypdf/pycryptodome，无系统改动/原数值包升级。资料详见SWARM_FORMAL_FORCE_PARAMETERS.md。

入口：reports/HIGH_ORDER_GRAVITY_VALIDATION.md、HIGH_ORDER_GRAVITY_ORBIT_COMPARISON.md；docs/HIGH_ORDER_GRAVITY_DESIGN.md及UPDATED_GRAVITY_DENSITY_PROTOCOL.md，配置/审计experiments/high_order_gravity_v1，真实六图/CSV在results。原D0—D5、TIE场及正式坐标门禁不改，无新阻力矩阵/AI/48h扩展。下一步需新授权统一球谐（含非带谐）与真实气动/推力门禁研究，所有未来密度组须共同升级引力。本次完成后停止，Git真实SHA以最终核验为准。

## 2026-10-21最新：统一完整低阶8×8引力完成

上一af8ac82已安全补推并核验远端一致。新增EGM2008自身GM/R/C/S的静态tide_free 8×8（包括非带谐），完整地固旋转至GCRS，仅一个包含中心项的力，不叠加旧J2。独立SHTOOLS Fortran最大相对差1.3261e−15；新增9项、全151测试通过。原环境72包兼容，外部Fortran参考独立存.local/reference，未升级数值包。

本次仅十分钟预检+一次H1六小时base+一次tight，G0/G1/G2与D0—D5只读。H1终点622.748675m、全段RMSE310.911962m，R/A/C RMSE23.548/309.382/19.858m；相对G0终点与全段降低，但不能按终点选择G1，也不证明完整物理精度。H1 base/tight最大差0.058408m，预注册0.5m门槛通过；328.128s、累计峰RSS292.898MiB、177项历史SHA不变。模型GM/R/C20也不同，不能把全部变化只归因于增阶。

入口：reports/SPHERICAL_HARMONICS_VALIDATION.md、SPHERICAL_HARMONICS_ORBIT_COMPARISON.md、docs/SPHERICAL_HARMONICS_GRAVITY_DESIGN.md；配置与审计experiments/spherical_harmonics_v1，六图/CSV在results对应前缀。原始NPZ/wheel本地不上传。

真实质量记录有来源，但Cd/有效面积/姿态分量与0601标志/推进器实际力仍未确认；f_thr是名义mN字段，不能解释为实测推力。TIE正式高度门禁不变。下一步等待授权截断敏感性、日月/SRP/潮汐及真实参数核查；未来密度对照必须共同升级同一引力，当前不新增大气/阻力/AI/48h。Git最终SHA与实际同步见本次核验日志/汇报，不预先声称最终提交已推送。

## 2026-10-21最新：12/20阶截断与主要缺失受力审查完成

同源EGM2008仅读64KiB，完整20阶231对C/S、前16KiB与H1相同；源GM/R/归一化/无潮统一。新可回退gravity_truncation.py继承旧势/梯度，未改8阶原文件。三种截断与SHTOOLS独立Fortran最大相对差≤2.81e−15，扩展8阶在全部361个历史H1状态上的GCRS力逐位相同。传播前159测试、最终163测试通过。

仅一次H3十分钟预检、H2/H3六小时各一次、H3-tight一次；H1只读。8→12终点位移267.586752m、12→20为133.266130m（全段最大160.062686m、RMS77.777787m），5m候选目标未达到，不能认定20阶足够或把133m当20阶真实误差。SP3终点/RMSE：H1 622.749/310.912m、H2 355.388/177.073m、H3 223.025/107.677m；不按残差选最优阶。H3 base/tight最大0.058411m，通过0.5m门槛。流程498.429s、峰RSS146.430MiB，201项历史SHA不变，旧H1交付清单另行核验。

只在历史H1离线评估日月差分，太阳约2.74—3.90e−7/月球6.91e−7—1.10e−6m/s²；builtin ERFA位置而非JPL DE440，GM另有NASA来源。SRP/潮汐/单极GR仅显式条件量级，没有加入RHS或用a*t²推轨道误差。f_thr名义mN/真实气动与推力、TIE高度及预热等仍未闭合。

入口：reports/GRAVITY_TRUNCATION_VALIDATION.md、GRAVITY_TRUNCATION_ORBIT_COMPARISON.md；docs/ORBIT_MISSING_FORCE_BUDGET.md、NEXT_DENSITY_ORBIT_EXPERIMENT.md；experiments/gravity_truncation_v1；results同前缀CSV/图。下一步待授权更高阶截断/可靠星历第三体门禁，不进入正式密度精度排名，不自动新增阻力/大气/AI/长窗。Git实际SHA及远端核对见结束汇报。

## 2026-10-21最新：40阶与日月第三体受控实验完成

先安全补推上一提交2ad0c35并核对远端相同。本轮同源EGM2008只读取256KiB，完整40阶861对系数，前64KiB与20阶相同；新初始化模块复用旧势/梯度而不改历史实现。SHTOOLS最大相对差6.37e−15，新20阶在全部361历史H3状态上的GCRS力逐位相同；原176项最终测试通过。日月模块明确ERFA builtin，不自动下载；Moon TT原生GCRS/Sun TDB几何矢量Newtonian阶对齐，完整相对论空间/GM时标映射未闭合。NASA Horizons DE441三点独立检查最大位置差太阳1648m、月球4404m，保留PROVISIONAL_EPHEMERIS。

仅四次600s短例(base/tight各两组)和H4/H5各一次六小时，无H6/H3重跑。短例最大差约0.257mm，通过2cm门槛；六小时没有完整tight对照，FULL6H_CONVERGENCE_PENDING不可隐藏。H4−H3终点15.364167m/最大33.088719m/RMS20.704993m，5m截断目标未达；H5−H3终点4.617909m/最大12.665472m/RMS5.578434m，法向为主。SP3终点/RMSE：H3 223.025/107.677m、H4 234.817/104.212m、H5 224.480/108.093m，未预设新增力必改善。全新传播349.972s、峰148.348MiB，229项历史SHA不变，旧H3交付清单另核。

入口：reports/GRAVITY_40X40_VALIDATION.md、THIRD_BODY_GRAVITY_VALIDATION.md、GRAVITY_THIRD_BODY_ORBIT_COMPARISON.md；docs/COMMON_FORCE_MODEL_DECISION.md、FORMAL_PARAMETER_EVIDENCE_REQUESTS.md。数据/图/CSV同gravity_third_body_v1前缀，原NPZ/星历响应/模型前缀本地不上传。

尚不正式冻结40阶收敛或“40阶+日月”组合（H6未运行）；下一步须另授权补全窗收敛/候选组合及截断预算。仅可设计明确假设的统一动力学PROVISIONAL密度矩阵，真实气动/推力/TIE高度/预热和时间场门禁仍在。当前任务完成后停止，不自动H6/更高阶/阻力/TIE/AI/长窗。Git最终SHA与同步结果见结束核对。


## 2026-10-21：H6组合与完整六小时数值门禁已完成

H4/H5 tight、H6 base/tight共四次六小时及H6两次600秒预检完成，无重试、无旧轨道重跑。H4/H5/H6单轨最大base/tight差均小于0.5m，各配对差稳定性小于0.1m，181项测试通过。H6单轨最大差0.058398202m；40阶背景加入日月的终点位移4.618091m、全窗最大12.665426m。H6 SP3终点残差236.454619m、三维RMSE104.825766m。

本次传播墙钟1192.190s、峰RSS329.707MiB，低于1800s/2GiB；历史SHA不变。实际配置effective_configuration.json区分继承来源的旧状态字段，旧记录保留。仅冻结configs/provisional_common_force_model.json供下一阶段条件研究，标记PROVISIONAL / HINDCAST / FORCE_MODEL_INCOMPLETE，星历保留PROVISIONAL_EPHEMERIS。

40阶未证明截断收敛，真实气动/姿态推力、TIE外部ZG登记、预热和高频场仍未闭合；缺失潮汐/SRP/相对论等。C0—C3仅设计未运行。下一入口reports/H6_FORCE_MODEL_VALIDATION.md、reports/H6_ORBIT_COMPARISON.md及docs/PROVISIONAL_DENSITY_COMPARISON_PLAN.md。完成后停止，任何新阻力矩阵/更高阶/TIE/AI/长窗传播均需另授权。


## 2026-10-21：统一H6的C0—C3条件密度矩阵完成

C0复用H6，未重跑。新增C1/C2/C3各1h base/tight、6h base/tight，共12次，预注册单轨/配对门槛通过，187测试通过；无新TIE/更高阶/AI/长窗。C1−C2终点58.350988m，C1−C3 52.217924m，C2−C3 6.133109m。全部仍为PROVISIONAL / SYNTHETIC_AERODYNAMIC_PARAMETERS / HINDCAST / FORCE_MODEL_INCOMPLETE / PROVISIONAL_EPHEMERIS。

共同H6/旧实验/驱动保护SHA不变，正式TIE入口仍拒绝。总传播3250.304s、峰RSS161.594MiB。三种在线密度、同C0位置离线密度、力/轨道及SP3探索残差均有CSV/审计/图。主报告reports/COMMON_FORCE_DENSITY_ORBIT_COMPARISON.md。正式气动/推力/高度/预热/时间分辨率和缺失力门禁未解除；本轮完成后停止。下一步优先取得FORMAL_PARAMETER_EVIDENCE_REQUESTS列明的资料并设计物理验证，不自动扩窗或训练。


## 2026-10-21：第一阶段工程验收整理与FourCastDEN第二阶段A启动

新增PHASE1_STAGE_REVIEW_20261021及5张既有图索引，明确工程/条件敏感性通过、正式科学精度未验收；未重跑C0—C3/引力/TIE。恢复官方AI资产并SHA保护，历史单步不是新成果。一次Jan4 00→01→02官方Direct自回归成功，实际forward2次，第二步171状态逐元素反馈第一步预测；未来真实状态只评价，未来LBC/驱动显式HINDCAST。两步DEN有限正值，首步与历史逐元素一致；192测试通过。

第2小时六变量平均逐层RMSE均比第1小时增大，但两步全部171通道均优于固定00时持续性。GPU阶段5.600s<300s，未训练/微调/扩6或24h；内存/事件计时口径和局限见FOURCASTDEN_TWO_STEP_VALIDATION.md。S7实际14键/网格匹配，但3种lev场顶padding、1h抽取、分布与Z/ZG问题仍需规范转换，本次没有输入S7。完整训练入口与2000—2022数据未齐，不称完整论文复现。

下一入口docs/FOURCASTDEN_PHASE2_RESEARCH_PLAN.md；建议另授权官方Flow同样两小时对照，之后再补统一变体窗口。正式轨道气动/推力/高度、预热和缺失受力门禁保持。完成停止，安全Git同步以最终远端核对为准。


## 2026-10-22：官方Flow复现与Direct/Flow受控比较完成

一次Flow Jan4 00→01→02正式推理完成，真实forward2次，官方Flow权重严格加载。原位归一化增量/两步反馈逐元素验证通过；Direct只读取历史，未重跑，所有旧保护SHA保持。198项自动化测试、独立NumPy加权指标复核通过，Flow DEN100%正且有限，无裁剪或事后校正。GPU阶段3.400s，冷/第二forward152.144/18.435ms；新增数组约17MiB，无下载/安装/训练/TIE/轨道实验。

Flow第一小时170/171层、第二小时141/171层RMSE低于Direct；变量平均逐层RMSE第一小时TN/UN/VN/WN/Z较低，第二小时TN/UN/VN/Z较低，DEN两小时分别较高2.950%/2.842%，WN第二小时较高2.468%。DEN平均绝对RMSE受底层影响，上层相对/log指标另报，不能据单个初值排名架构。两模型均全部171层优于固定t0持续性；六变量平均误差均随步数增加。两套单次跨日GPU事件总时间差约0.978ms，不作速度优越性结论。

报告FOURCASTDEN_FLOW_TWO_STEP_VALIDATION.md、FOURCASTDEN_DIRECT_FLOW_COMPARISON.md；新增8图、4类逐层/汇总/配对CSV，配置、SHA、日志及审计在fourcastden_flow_two_step_v1。改进方向/未来独立初值与6/12/24h协议仅设计；本次不扩窗。下一项建议先多初值2h评价，或补1个Jan4 03样本建立history公平窗口，须另授权。完整训练入口/数据、独立大气/轨道验证、Swarm真实参数/推力及TIE高度/预热/时间分辨率等门禁保留。Git同步以最终SHA核对为准。


## 2026-10-22：FourCastDEN五日期Direct/Flow小规模泛化检查完成

固定新增Mar23/Jun21/Sep23/Dec21各00→01→02，12个真实官方NPZ经206/Content-Range/CRC/SHA/14键/层结构/finite/正性检查取得，传输25,849,991字节<100MiB，无整包或Jan4重下载。206项测试通过。8个新序列/16个forward完成，Direct/Flow各加载一次复用四个独立初始化，Jan4只读。真实物理状态反馈防泄漏、条件/统计/目标一致及独立NumPy指标通过，无NaN/负DEN、无裁剪或重试。监督墙钟27.342s/峰RSS约1.223GiB，GPU阶段含CPU审计/压缩19.099s，原始数组不入库。

五窗观察：Flow两时效TN/VN/Z均5/5平均层RMSE较低，第二小时UN/WN各4/5较低；第二小时DEN绝对平均层RMSE为Direct 5/5较低，但原生上层及参考中位ZG400—500km层组的平均相对RMS/logRMS为Flow 5/5较低。两模型全部日期六变量平均误差均增长，Flow上层第2/1小时倍率在五窗更大，不代表长期规律。Kp实际00—02输入Mar23仅0.5—0.867，五窗总体0.5—4.117，不能叫强磁暴验证；其余是季节候选，无总体/显著性排名。

报告FOURCASTDEN_MULTIDATE_VALIDATION.md、FOURCASTDEN_MULTIDATE_COMPARISON.md，指标CSV/7图/Range和运行/资源审计在fourcastden_multidate_v1。官方log-DEN仅CPU静态审查150项参数/177输入/static_log；没有forward，NumPy/CUDA分支和log/物理ACC公平定义仍需审查。建议下一项先官方log-DEN两小时，再history公平窗口，随后预注册6/12/24h和更强条件；见FOURCASTDEN_NEXT_EXPERIMENT_DECISION.md，需新授权。未训练/TIE/轨道传播，正式物理参数和坐标门禁不变。Git同步以最终远端SHA核对为准。


## 2026-10-22：官方log-DEN五日期复现与三模型对照完成

215项测试通过。小张量确认np.power的CUDA转换失败；另由CPU合成原循环确认static_log气候态前导单例和DEN通道仿射广播问题，隔离覆盖层逐项保值修复，原始树/权重/统计不改，完整diff/SHA/失败日志保留。唯一正式log工作进程5个独立两小时序列、10forward完成；Direct/Flow只读，无下载/训练/扩窗/TIE/轨道。监督17.213s，加兼容探针0.588s<600，峰RSS1.107GiB；全预测finite/DEN正，反馈逐元素核验，无失败或重试。

共同原始物理目标与普通气候态公平比较：2h全层平均绝对DEN RMSE log在5/5窗最低；但上层与参考中位ZG400—500km组相对RMS在两时效五窗均Flow低、Direct其次、log较高，未支持log改善高层相对误差。TN/Z等窗平均2h较Direct高约18.9%/20.6%，其他变量代价完整记录。各自匹配统计/权重不同，不能单因果归于log开关。三者均2h平均误差增大，n=5不推断全年/真实大气或轨道精度。

报告FOURCASTDEN_LOGDEN_COMPATIBILITY、LOGDEN_VALIDATION、THREE_MODEL_COMPARISON；原native/dex/log ACC与公平物理CSV分开，6张真实图，所有原始/预测数组本地。下一入口NEXT_EXPERIMENT_DECISION最新节，建议先history公平窗口（另授权补03并统一01初始化），之后6h再长时。所有正式物理门禁继续保留，完成停止。Git同步以最终远端SHA核对为准。

## 2026-10-22：官方History首次真实自回归与四模型共同01时对照完成

- 只新增Jan4 03时NPZ（HTTP206/Content-Range/CRC/SHA，传输3,063,982字节）；00—02不重取。4个模型都以01初始化新执行，History额外00真实历史，统一目标02/03；旧00起点结果保持。
- 官方History严格加载、354输入/171输出、66,870,720参数；独立CPU毒化测试和真实hooks确认第二步real01+pred02。4序列8正式forward，加唯一History预检1次；无训练/微调/扩窗/TIE/轨道，221项测试通过。
- 单窗新结果：History两时效六变量平均层RMSE均高于Direct；400—500km相关原生组第1h Flow最低、第2h Direct最低。第二小时DEN平均层绝对RMSE Direct4.99559e-11、Flow5.85038e-11、log5.12006e-11、History3.97000e-10 kg/m3。不能挑旧/新起点混排名。
- 4模型均finite/DEN正，误差均有增长；History DEN倍率较小但起点误差高，不证明更稳定。独立NumPy1368通道指标复核/356保护SHA通过。监督21.011s、峰RSS1.225GiB，新增约109MiB<150MiB。
- 报告FOURCASTDEN_HISTORY_VALIDATION.md、FOURCASTDEN_FOUR_MODEL_COMPARISON.md；5图/逐层物理与原native CSV、配置/审计/日志保留，大数组本地。下一阶段先补另外4日期03并统一01短窗，再6h；当前未执行。真实大气/轨道精度门禁不变。Git以最终远端HEAD核验为准。

## 2026-10-22：五日期四模型共同01时对照完成

- 后4固定日期03时合法补取，HTTP206/Content-Range/CRC/SHA/14字段/finite/正DEN及网格契约通过；网络9,274,427字节<20MiB，Jan4和已有数据不重取。新增16序列32forward，Jan4四组旧01时结果严格SHA只读，五窗四模型全部具备。
- 226项测试、6840个共同物理通道独立复核、422历史保护SHA通过；History354/其他177输入、171输出，归一化/增量/log/滑窗和未来辅助对齐，全部finite/DEN正。无训练/重试/扩窗/TIE/轨道。
- History DEN全层绝对与高层相对在两时效均0/5优于Direct、也0/5优于Flow；History在Dec第一小时WN及第二小时UN/VN/WN优于Direct。Flow近400—500组第1h5/5最低，第2h3/5最低，Direct2/5；第2h绝对DEN log3/5最低、Direct1/5、Flow1/5。所有模型六变量平均误差均增长，不能用增长倍率较低掩盖较高初始误差。
- 01相对00起点的第二小时高层误差增长在Jan/Dec突出，但Jun略降，不能说01总更难或归因某个驱动。History接口专查与Direct mean/std、01初态和real目标完全一致，已查路径无代码错误，不推断上游训练唯一根因。
- 监督42.5746s、峰RSS1.222GiB；新增约431MiB<650MiB，CPU分析10.557s/约364MiB。新7图/15类CSV/配置与审计，原始大数组本地。报告FOURCASTDEN_FOUR_MODEL_MULTIDATE_VALIDATION/COMPARISON；6小时仅设计Jan4+Mar24（外部GFZ预选，尚无该窗预测），最少12新帧，未下载/执行。
- 当前不能选最终模型或给真实大气/卫星轨道精度结论。下一入口FOURCASTDEN_SIX_HOUR_EXPERIMENT_PLAN.md；所有正式物理参数/高度门禁保留。Git同步以实际远端SHA核对为准。

## 2026-10-22：四模型两日期连续6小时完成

- Jan4 01→07、Mar24 01→07，8独立序列48正式forward+唯一Direct单forward短例；无训练/微调/12或24h/TIE/RK45。12新NPZ成功，初次7帧后HTTP500，保留日志并一次有界补取余5，累计26,985,595字节<40MiB，全CRC/SHA/14字段/范围/网格契约通过。
- 232项测试、8208物理通道独立复核、533历史保护SHA通过。六步状态/辅助/标量准确，History第三步起全预测窗口，Jan4前2步与既有四模型2h逐元素一致。全部finite/DEN正、TN约146.9—1736.6K，无明显数值发散，无结果修补/失败重试。
- +6h近400—500参考中位ZG原生组相对RMS：Jan4 Direct1.2391%、Flow1.4770%、log1.3359%、History1.5551%；Mar24依次4.2726%、4.3589%、3.9071%、4.0454%。Jan4 Direct2—6h最低；Mar24 History2—4h、log5—6h最低。History绝对DEN仍最高，不能按局部优势选最终模型。
- 作者Mar24小时Kp6.583—7.883，Jan4 3.35—4.633并非地磁安静。作者F107/Kp与GFZ约定/插值不完全一致，原样保留；两窗同UT、季节/初态/历史驱动混杂，不作因果。Mar24 near组+3h起22层中位超过500km被剔除，固定upper/逐层补充。
- 监督39.700s、峰RSS1.316GiB、GPU阶段30.841s含CPU处理；网络事件每序列约110—113ms，读取/标准化/原指标/保存单列，不等同端到端加速比。新增约392MiB<800MiB；8图/8类CSV，原始和大NPZ本地。
- 报告SIX_HOUR_VALIDATION、SIX_HOUR_COMPARISON、GEOMAGNETIC_WINDOW_COMPARISON；下一决策LONG_HORIZON_DECISION只设计先12h再24h，缺训练入口/2000—2022数据与独立观测/轨道接口条件。当前停止，Git以最终远端核验为准。

## 2026-10-22：Jan4四官方模型连续12小时完成

新增fourcastden_twelve_hour_jan4_v1，固定01→13，Direct/Flow/log/History各12步，共48正式forward，无额外GPU预检/重试。新增08—13六NPZ，206/CRC/SHA/14字段等通过，网络13,442,650字节<25MiB；原00—07只读。237测试通过。真实hooks前6步input/scalar/raw/state及统计全部与历史6h逐元素一致；公共六变量/旧DEN指标前缀亦精确相同，历史结果未改。

全部输出finite/正DEN/正TN。+12h参考中位ZG400—500km相关原生组相对RMS：Direct1.331348%、Flow1.623416%、log1.446208%、History1.899883%；全层DEN逐层绝对RMSE平均分别2.3451913e-10/3.0523764e-10/2.3876184e-10/8.3372090e-10kg/m3。Direct+2—12本窗口较低；高层误差并非单调，不能以单窗口选最终模型。HINDCAST/TIE参考拟合不等于观测或轨道精度。

监督39.43596秒、峰RSS1.387GiB，GPU worker30.07781秒含I/O/加载/评价/保存；网络12forward合计Direct358.082ms（首调用冷）、Flow217.901、log219.404、History225.480，不能作严格吞吐排名。独立NumPy8208通道时效复核，全部门槛保持。大数组只本地。

入口scripts/run_fourcastden_twelve_hour_jan4.py与supervise/analyze/audit同标签；报告FOURCASTDEN_TWELVE_HOUR_JAN4_VALIDATION/COMPARISON，训练静态审查docs/FOURCASTDEN_TRAINING_READINESS.md；Mar2412h仅方案docs/FOURCASTDEN_MAR24_TWELVE_HOUR_PLAN.md。当前缺完整作者训练入口/训练验证数据/原配置；不训练、不24h/TIE/RK45。旧9447e785已恢复推送核验，本次提交同步以实际远端核验为准。任务结束停止，下一项建议另授权Mar24同协议12h，不自动执行。

## 2026-10-22：Mar24四模型12小时与两窗口对照完成

fourcastden_twelve_hour_mar24_v1已完成固定01→13四组连续12步/48forward，0额外GPU预检/失败重试。239测试通过；六个新08—13样本全206/CRC/SHA/14键等校验，网络13,452,428字节<25MiB，旧00—07与Jan4只读。前6步input/scalar/raw/state/统计及原六变量与DEN指标逐元素一致，独立NumPy8208通道时效复核，原门槛不变。

Mar24 +12高层相关组相对RMS：Direct3.759760%、Flow3.964593%、log3.674795%、History4.078700%；全层平均绝对DEN RMSE分别7.8960708e-10/9.1789238e-10/7.6516976e-10/1.3607688e-9kg/m3。near Flow+1、History+2—4、log+5—12较低；固定upper20—28在+12为Direct较低，History顶部/极区有条件优势，不能据单组排名。near索引前2步20/21/22、中间3—11步20/21、+12重新20/21/22；Jan4为21/22/23，非固定450km或Swarm沿轨误差。两窗不作地磁因果/全年结论。

48输出finite/正DEN/TN，无数值发散；监督39.969886秒、峰RSS1,494,986,752字节，GPUworker30.514212秒含加载/IO/指标/保存。12forward网络事件D352.574/F218.047/log214.306/H220.807ms，首Direct冷调用，不作吞吐排名。原数组只本地。

报告FOURCASTDEN_TWELVE_HOUR_MAR24_VALIDATION与TWELVE_HOUR_TWO_WINDOW_COMPARISON；新训练实施计划docs/FOURCASTDEN_TRAINING_IMPLEMENTATION_PLAN.md明确P0作者材料/训练验证样本→隔离入口→资源预检→Direct基线→多步/分层损失。当前不训练/调参/24h/TIE/RK45，正式真实大气/轨道门禁未解除。下一项建议先取得完整训练协议与非2023合法小样本；24h仅另授权候选。Git以最终远端核验为准，结束停止。

## 2026-10-23：官方训练资源核查与独立最小训练工程

实时Zenodo软件概念22250237→版本22250238及数据21859635 API均200。软件仅源码/权重/普通static/static_log，数据仅2023.zip；本地原源码zip MD5与当日清单一致，原包无完整train_tiegcm.py。Apache2.0/CCBY4.0来自metadata，未取得非2023训练验证目录/许可/文件。MDPI正文/XML403（网页工具429），Crossref200核题目作者和摘要；不能宣称全文其他资源已全部查清。

已新增src/training独立Direct接口，复用不改原AFNONet，显式177+4→171、时间pair/年份split、归一化、loss/梯度/更新、validation、checkpoint/RNG恢复；不称官方完整训练复现。247全测试通过。首次GPU因缺CuBLAS确定性环境在首forward失败，零完成step；保留v1，独立cublas_v2预先设置:4096:8后完整官方结构随机初始化完成3合成SGD step，第2步唯一checkpoint保存/严格恢复后第3步成功。没有真实样本/官方权重训练，无新预测/TIE/RK45。

合成loss141.80748→141.80228→141.79710仅工程意义。GPU allocated峰641,605,120字节、进程峰1,335,885,824字节，2次监督合计12.2464秒<300/20GiB。唯一checkpoint258,850,242字节本地不提交；GPU用SGD0动量控制500MiB预算，CPU用非零动量验证完整optimizer恢复。norm两参数无梯度符合原forward未用的已知行为。

报告OFFICIAL_TRAINING_RESOURCE_AUDIT/TRAINING_SMOKE_TEST，MINIMAL_TRAINING_DESIGN/DATA_ACQUISITION_PLAN/IMPROVEMENT_EXPERIMENT_DESIGN。真实候选工程样本预注册2021-04-05→04-08和2022-04-05→04-07，未下载/执行。下一优先作者协议与合法小样本→真实adapter审计→基线训练；改进优先K2多步单因素，另行研究高层损失，2023不调参。正式大气/轨道门禁保留，任务后停止，Git以最终远端SHA为准。

## 2026-10-23：真实数据接口只读验证完成

Jan4三帧2023真实NPZ仅CPU读取，00→01与01→02两对的177输入/4scalar/171目标和官方原inference输入构建逐元素相同，历史input0复现；官方forecast边界捕获即中止，没有创建网络/执行forward、真实loss/backward/optimizer或GPU。未来目标171毒化输入不变，原2023训练/验证拒绝规则保留。8新+3既有时间检查共11通过，旧247为历史证据，不重跑合成训练。

原174归一化float32逐元素相同，单位/往返误差与原padding/哨兵检查通过。辅助AffineNormalizer float64与原32位有≤9.5367e-7差异，初次误要求位级相同的诊断失败已保留；精确实际输入门槛不变。普通static统计原来源年份仍未知，不能证明训练分布匹配。

官方latest API与旧元数据SHA相同，仍无2000—2021/2022数据或完整训练入口；MDPI403，邮件草稿完成但通讯人邮箱未核实/未发送。已有S7坐标与官方static精确相同且14字段可取得，但2021/2022需新驱动/日历短诊断、物理配置/预热/统计另审，不称作者原训练集。新增REAL_DATA_INTERFACE_AUDIT、AUTHOR_RESOURCE_REQUEST、ALTERNATIVE_TRAINING_DATA_PLAN、REAL_TRAINING_READINESS，实际训练BLOCKED于合法样本/协议/统计/科学优化器与预算。候选2021-04-05→08和2022-04-05→07未下载，未TIE/RK45/新预测/训练。完成后Git核验同步并停止。

## 2026-10-23：2021/2022历史驱动与最小诊断

2022 GFZ/GPI及新年份10分钟诊断通过，4MPI运行2.49秒、峰值约946MiB，14字段齐备；11项聚焦测试通过。2021因05-09 Fobs=-1（影响目标中心81日平均）阻断，未生成GPI/未启动，不补缺。所有10分钟冷启动/早期暖态场均NOT_TRAINING_DATA；122帧+候选7天预热仅估算，不执行。详见两份TIEGCM_2021_2022报告及独立数据生成决策。

## 2026-10-23：2021 F10.7缺测追查

缺测未可靠修复：GFZ两格式与复查JSON均确认−1，加拿大表缺目标日，CelesTrak76.2为INT；NOAA76候选跨源49日中23日超过预注册精度门槛，未采用。2021 def Kp120桶已取，但无新GPI/无模型启动。10项新增恢复测试及11项既有驱动测试通过；2022SHA保护通过、不重跑。多天生成/真实训练仍BLOCKED。见F107_2021_MISSING_DATA_INVESTIGATION及TIEGCM_2021_DRIVER_RECOVERY。

## 2026-10-23：Mar23新窗口v2启动门禁通过

用户另授权注册training_window_mar23_v2（2021训练03-23至26/2022验证03-23至25，7天候选预热），旧apr05_v1缺测状态保持。真实GFZ两年Fobs95/94条、def Kp120/112桶完整，新GPI与全合法域独立插值通过；两个年份各一次10分钟诊断通过，耗时2.63/2.43秒，14键及作者四坐标逐元素一致，11项新测试通过。全部10分钟记录NOT_TRAINING_DATA，未多日积分/训练。已具备v2候选多日运行输入条件，预热充分性/跨日稳定/作者分布/统计仍未证明。详见FOURCASTDEN_TRAINING_WINDOW_V2及三份TIEGCM_MAR23报告。

## 2026-10-23：2021十天连续积分及73帧候选完成

单次4MPI连续03-16至26，14400步，1537.049967秒（25.62分钟），4个NORMAL EXIT，MPI树峰值958.598MiB，NetCDF2,113,614,788字节；11主历史/240小时次历史完整，驱动及14键基础质量通过。提取73帧NPZ共150,413,422字节，72相邻对177输入/171目标/4标量及真值毒化通过。11项聚焦测试通过，2311项历史保护SHA无变化。全部候选继续SPINUP_SUFFICIENCY_UNVERIFIED/TRAINING_CANDIDATE_ONLY，无训练统计拟合/forward/backward/optimizer。2022长例只设计（预计约23分钟），未执行；正式科学训练门禁仍未闭合。

## 2026-10-23：2022九天及122帧候选数据联合审计完成

2022单次4MPI/OMP1连续12960步，1355.167537秒（22.59分钟）、946.609MiB采样MPI树RSS、NetCDF1,903,952,612字节；4NORMAL EXIT，10主/216小时次历史完整。49验证候选NPZ共101,247,255字节，14字段/48相邻小时177/171/4与未来真值毒化通过。联合2021已有73帧，共122帧/120小时对，时域无重叠、物理契约一致且SHA核验通过，11项本轮聚焦测试通过。两年分布显著不同仅作描述，不作因果/显著性或真实大气精度结论。

状态ENGINEERING_CANDIDATE_DATASET_PASS；科学训练READY=False，SPINUP_SUFFICIENCY_UNVERIFIED与训练/验证候选标签保留。本次无真实训练、统计拟合、AI预测、轨道或额外预热。下一步优先预热配对与独立训练协议冻结，详见三份2022长例报告、FOURCASTDEN_2021_2022_DATASET_AUDIT和REAL_TRAINING_GATE_DECISION。

本轮最终历史复核：2440项保护文件和803项早期官方资产SHA通过；2022新增科学产物约1.87GiB，候选显式mask_contract保留顶部层处理规则。大NetCDF/NPZ仅本地保留，轻量审计/图表/代码提交同步。

2026-10-23重复任务核验：已完成的2022九天成果只读复核通过，两年40卷NetCDF/122候选NPZ SHA一致；没有新增积分、覆盖、训练或统计拟合，现有候选与预热门禁状态不变。

## 2026-10-23：2021合法双初场配对实际完成

本次一次新B积分采用官方5°mareqx_smax完整初场，A旧smin轨迹只读；14400步/1507.405928秒，11主/240次历史，时间、网格、GPI及逐小时驱动一致。原生层DEN最后24小时逐格满足5%/95%点数规则，但原生ZG450km全候选P95为5.86926%，TN/水平风及四主要组分未全部满足历史多变量标准。差异整体衰减不能替代逐层/逐区域验收；500km共同覆盖约69.52%，沿轨高度关系仍N/A。

因此工程运行PASS，预热科学门禁未通过，2021/2022候选和SCIENCE_TRAINING_READY=False继续保留。下一步优先同驱动更长预热的输入/预算审查及组分、极区残差分析，再考虑2022独立配对；本次未执行这些未来任务。未生成B候选NPZ、未拟合统计、未训练。细节见TIEGCM_2021_SPINUP_SENSITIVITY及FOURCASTDEN_SPINUP_NEXT_DECISION。

## 2026-10-25接续验收：2021双初态14天预热

A14/B14模型实际于2026-10-23完成，各从03-09连续至03-26，24480步；墙钟2556.176244/2553.404599秒，18主/408次历史均完整。2026-10-25接续仅修复交叉分析时间epoch schema核验并完成离线验收，无模型重启。扩展2021 GPI使用原始GFZ完整102日Fobs与176个def Kp桶，中心81日平均与独立插值验证通过，新旧共同14401分钟驱动差0。

结论分类B：14天明显改善但多变量未全部通过。原生ZG450km全候选P95从5.869255%降至2.081022%（降低64.54369%），最后24h从4.796554%降至1.904001%，终点1.803217%。DEN、TN和水平风在全候选有效域逐时/层/区域门槛通过；HE最后24h通过但全候选早段仍79格失败。O1/O2/N2最后24h仍1060/1919/1633格失败，不能仅以DEN达标宣布全部科学PASS。500km共同候选覆盖72.93516%，仅限有效域，未外推。

SCIENCE_TRAINING_READY=False、SPINUP_SUFFICIENCY_UNVERIFIED继续保留。不能将新14天轨迹的改善追认至旧7天73/49帧；本次没有重新提取、替换122帧，也未拟合统计或训练。下一步先定位组分残余差异与调整时标/下边界读取，再审查是否值得超过14天，不自动追加更长积分；2022必须另做独立双初态验证。详见TIEGCM_2021_SPINUP_7VS14_COMPARISON、COMPOSITION_POLAR_ANALYSIS及本轮science_gate_decision.json。

2026-10-25按用户要求完成10月23日工作日志归档（含本次收尾），见reports/DAILY_WORK_LOG_20261023.md；明确实际积分10月23日、离线补充验收10月25日。仅文档整理，科学状态及实验数据不变。

## 2026-10-25：阶段汇报材料制作（仅文档）

完成本地内部材料：10页正文+2页备份、约7分钟讲稿、PPTX/同源版式PDF预览/DOCX、逐页来源及图表索引。仅读取既有结果，科学状态不变，无TIE/AI/训练/轨道运行；交付位于被忽略的deliverables/20261026_progress_report/，不自动公开。仅通用制作代码、公开科学来源哈希清单与依赖锁同步仓库。
本次公开辅助文件已本地提交，但GitHub写入持续超时；远端核查仍4bda69a，未同步成功。内部PPT/PDF/讲稿完整保存在本地，不受影响，未上传。

2026-10-25按用户要求恢复同步：此前c10e082/f789748公开辅助及失败记录提交已安全推送至main；内部PPT/PDF/讲稿仍未上传。此前未同步描述保留作历史，当前以本条与最终远端核验为准。

## 2026-10-30：14天预热组分残余根因离线审查

四条原始轨迹240/408小时逐记录复算，O1/O2/N2三个时窗失败格与历史完全一致；A/B五项实际驱动差0，857项历史科学资产SHA不变。确认组分位于lev而ZG位于ilev（顶层中点高度不外推）；组分下边界是总氧/梯度耦合条件，N2由1−O1−O2−HE诊断。近small点主导N2相对RMS尖峰却不能解释多数失败点，O1下层及O2/N2中高层仍有非痕量残余。化学/输运/边界各项主导贡献未有tendency预算证据，不能唯一归因或保证继续延长即通过。

报告reports/TIEGCM_2021_COMPOSITION_ROOT_CAUSE_ANALYSIS_20261030.md；逐层/区域、原始含量、时间/高度/极区图及独立审计results/tiegcm_composition_root_cause_20261030/。4项合成断言通过；未新增依赖。无新积分、训练、模型推理或统计拟合，旧122候选及SCIENCE_TRAINING_READY=False/SPINUP_SUFFICIENCY_UNVERIFIED保持。下一项仅建议受控过程预算诊断（先解决状态读取/恢复前缀一致性）或另授权更长双初态，不能自行执行。

本轮成果已本地提交e3af599；首次GitHub写入60秒超时，之后核对远端仍66e6360，尚未同步。保留本地成果及logs/composition_git_sync_20261030.json，未强推，后续以最终远端核验为准。

2026-10-30用户要求继续推送：重新核查干净main与远端，55秒及150秒两次有界推送均超时（后次确认同用户有效认证socket，并禁用Expect等待）；每次后独立查询远端，仍66e6360，49419c0尚未收到。成果和本地提交完整，未强推，未新增科研运行。最终重试审计见本地logs/composition_git_sync_20261030.json。

2026-10-30继续推送已恢复：凭据预检发现无用户名时现有askpass等待；仅Git进程指定已核实credential.username=hhtbbc后，安全推送66e6360→4f4d322成功，独立ls-remote核实已收到。此前超时描述保留历史，当前同步结果以本条及最终HEAD核验为准。未修改全局配置、remote或保存凭据，无科研运行。

## 2026-10-30：组分短时过程预算前置审查，未启动积分

A14/B14共同03-23 00:00 primary_015均为完整34项float64标准状态（iter118080），原配置除SOURCE相同、0—6小时7记录及驱动一致。但PHIM3D/EPHI3D/ELAM3D/EMZ3D未保存，首步恢复路径与连续轨迹不同且2021无损前缀尚未验证；现有历史也缺逐步化学/输运/扩散矩阵与滤波/截断修正。依用户“不能可靠恢复则停止”要求，MPI启动0，过程预算NOT_EVALUABLE，无物理归因排名。没有把2023已有恢复FAIL冒充2021本轮实测FAIL。

报告reports/TIEGCM_2021_PROCESS_BUDGET_DIAGNOSTICS.md及results/tiegcm_2021_process_budget_v1包含源码映射、双时间层隐式预算表达式、闭合标准草案、旧轨迹6小时观察净变化/5图及SHA；7项CPU合成门禁/算术测试通过。闭合草案未通过求解器资格验证，不用来宣称科学PASS。原122候选和SCIENCE_TRAINING_READY=False不变。下一步先恢复状态与插桩资格；不自动启动新的积分、训练或更长预热。

## 2026-10-30：运行时恢复极短2021资格试验——第一阶段FAIL，停止下游

开始时本地/远端均a53ce69，干净；按本轮新指令不远端同步。新标签tiegcm_runtime_restart_audit_v1，从相同合法A14完整primary建立新的连续20min与10+原生续算10min资格对照，未重跑旧A14/B14或旧2023续算。3次4MPI/OMP1/60s短启动共40步，均正常退出；墙钟合计7.497秒，峰值采样MPI树RSS868.09MiB，NetCDF160.23MiB。

中断前34项均在旧冻结数值容差内，6项位级相同；恢复终点28/34标准primary及9/9核心secondary超差（TN最大0.214774K、UN/VN0.615428/0.945317m/s、POTEN6.802985V）。初版离线分析误断言控制前缀位级相同而停止，保留原日志/SHA，另只读复核按原数值容差完成，未重跑或放宽。2346保护文件不变。

107行状态表与97源码有效构建清单、516条声明索引指出内部磁势/坐标电场缺持久化，另区分同名legacy数组/ESMF对象；未声称全部隐藏状态已穷尽或唯一根因已确定。RESTART_RECOVERY_READY=FAIL；INSTRUMENTATION_INVARIANCE_READY=PARTIAL（未执行）；STEPWISE_BUDGET_READY=PARTIAL（未执行）；SCIENTIFIC_TRAINING_READY=FAIL（放行条件未满足）。后两阶段无构建/无模型启动，预算R不可评价。详见TIEGCM_RUNTIME_RESTART_AUDIT、TIEGCM_INSTRUMENTATION_INVARIANCE、TIEGCM_STEPWISE_BUDGET_CLOSURE三报告。本轮不推送、不新增NPZ/统计/训练/长预热或2022实验。

## 2026-11-12：2021预热轨迹与同期Swarm密度条件对照

- `swarm_tiegcm_2021_spinup_observation_v1`已完成：取得2021-03-24官方DNSAPOD 0301，30秒2880条；四轨迹25个模型整点、同网格及原SHA核验，逐小时适配器复用原八列查询，不改10分钟接口。
- A/B/D/E四假设×A7/B7/A14/B14共46080查询全部有效，共同观测2880。A映射A初态RMSE改善0.4608%，B初态恶化6.5900%；双初态沿轨相对RMS差4.0065%→1.4477%。初态趋同不等于更接近真实反演观测。
- 8项新单元测试通过；4组实际网格点及16主指标独立复算通过；5张真实图。主阶段69.351秒，峰值373.359MiB；下载含元数据1595104字节<10MiB。无模型/轨道启动。
- 报告`reports/SWARM_TIEGCM_2021_SPINUP_OBSERVATION_V1.md`；代码`src/atmosphere/hourly_tiegcm_observation.py`；结果`results/swarm_tiegcm_2021_spinup_observation_v1/`。
- `EXTERNAL_DATUM_UNVERIFIED`、科学训练False和真实轨道BLOCKED保持，原122帧与历史实验不改。下一步可另授权2022同期条件观测对照；不自动积分、训练或扩大下载。

## 2026-11-12：2022同期Swarm与2021/2022跨年条件对照

- 现有2022 smin单轨迹只读复用；2022-03-24 DNSAPOD0301实际取得，2880个30秒点，质量均通过。四映射11520查询全有效，25小时模型帧包含03-25端点，未伪造10分钟输出。
- Map-A：2021 A7/2022基线RMSE为1.23805/2.91516×10⁻¹³kg/m³，相对RMS23.2364/20.5497%，平均有符号相对偏差−8.1984/−11.1713%，Pearson0.96155/0.97229，覆盖100%。绝对与相对指标不可混排；2022低纬相对误差较低、高纬较高。
- B/A条件密度变化绝对P95两年33.4775/29.2966%；仅纬度D/A约0.1618/0.1347%，仅高度E/A约33.4843/29.2839%。未知ZG参考面不因此解决。
- 新7项分组/指标测试及原8项小时接口回归均通过；16组旧2021指标复现、8组新跨年全局指标独立算术核验，历史SHA不变。主阶段50.370秒/RSS268.652MiB；下载含元数据1594255字节<10MiB；9张实际图，无新模型启动或训练。
- 报告：reports/SWARM_TIEGCM_2022_OBSERVATION_V1.md、reports/SWARM_TIEGCM_2021_2022_COMPARISON_V1.md；结果results/swarm_tiegcm_2022_observation_v1/。
- 2022双初态及14天未执行，SPINUP_SUFFICIENCY_UNVERIFIED、SCIENCE_TRAINING_READY=False、正式真实轨道BLOCKED保持。建议先另授权2022第二初态7天方案配对，再决定14天资源；外部高度依据并行处理，不自动进入下一轮。

## 2026-11-12：2022 smax单次连续模拟、双初态及Swarm对照完成

- `tiegcm_2022_dual_initial_spinup_v1`：新增且仅一次2022-03-16至25的smax连续积分，12960步/1374.713820秒、4MPI正常退出，峰值采样树RSS949.137MiB，NetCDF1903953476字节。10主/216次历史完整，原2022 smin/2021全部轨迹及122候选只读，无Restart或重试。
- 配置仅SOURCE不同，官方smax完整34状态/合法2002 DOY80记录、GPI/可执行/apex及旧输入SHA核验；暖态时间/网格/五驱动相同。冷echo源标量不同保留，不冒称实际GPI不一致。
- 450km候选/最后24h/终点双初态加权P95为8.93109/8.08026/7.32292%，覆盖100%，均超5%。原生压力层DEN/TN逐格规则通过；风候选572/最后24h340失败格，O1/O2/N2/HE仍FAIL。不能用压力层DEN通过替代固定高度通过。
- 2022-03-24四映射×双轨迹共同2880观测均有效。Map-A smin/smax RMSE2.91516/2.32728×10⁻¹³kg/m³，相对RMS20.5497/18.5338%；RMSE降低20.1663%、相对RMS降低9.8098%。Map-B/E相对RMS反而恶化约2.38%，不择优认定高度/初态。
- 匹配03-23至25的49帧，2021 7天/14天及2022 7天450km内部P95=6.05950/2.12373/8.93109%。19个实际图；7新测试通过，19新NC/304保护资产SHA及观测指标、450km独立复算通过。
- 报告入口：TIEGCM_2022_SMAX_LONGRUN_VALIDATION、TIEGCM_2022_DUAL_INITIAL_SPINUP_V1、SWARM_TIEGCM_2022_DUAL_INITIAL_OBSERVATION_V1、TIEGCM_2021_2022_DUAL_INITIAL_COMPARISON_V1。结果results/tiegcm_2022_dual_initial_spinup_v1/。
- 建议A：另行授权14天双初态研究以检验仍超限但下降的固定高度差异；不能预设充分或观测改善。需要补7天Fobs/56个Kp桶并新建GPI。当前科学训练False、EXTERNAL_DATUM_UNVERIFIED与真实轨道BLOCKED保持；本轮已结束模型运行，不自动14天/训练/轨道。


## 2026-11-12：2022十四天预热任务部分完成，B14停止放行

- 新扩展GPI完成：代码精算raw 03-07至27、中心81日Fobs01-26至05-06，101天Fobs/168个def Kp桶；仅补7天Fobs/56桶Kp，官方小型下载2298字节。新旧12961共同分钟驱动一致，新23041节点合法，无缺测填补/Fadj替代。
- A14仅一次连续运行03-09至25，23040步、17主/384小时次记录、33卷3371587712字节。原进程起算2433.814729秒；日志4 NORMAL EXIT，全部文件数据/日历/单位/网格/实际驱动审计通过。
- **完整工程状态PARTIAL：原监督器/proc竞态异常，接管原MPI无新增启动，但启动器退出码最终未取得（returncode=null）。不能以NORMAL EXIT伪造rc0。A14工程门禁未通过，B14未启动，无重试/续算。** 接管段采样峰值953.477MiB，采样缺口和缺失CPU waitrusage保留，不能称全程峰值已测得。
- 仅完成合法独立的A7/A14跨起日/历史驱动离线比较，以及A7/B7/A14四映射12组合共同2880观测对照。Map-A A7/A14 RMSE2.915160/2.739357e-13kg/m³（降低6.03066%）、相对RMS20.549745/19.892541%（降低3.19811%）；Map-B/E相对RMS分别恶化0.62390%/0.62777%。不据此认定正确映射/双初态收敛。
- A14/A7候选450km差异P95=2.786925%，是同源不同起日/历史响应，**不是A14/B14双初态P95**，不能与7天8.9311%计算收敛改善率。双初态14天、多变量14天充分性及完整跨年矩阵仍N/A。
- 9项CPU测试通过；422历史保护资产SHA不变、33新卷SHA、12观测指标组与450km独立插值统计复核通过，7张实际图。A7/A14主分析39.298秒/RSS1546.711MiB，观测7.543秒/RSS339.219MiB，最终独立审计10.915秒/RSS162.625MiB。
- 入口：reports/TIEGCM_2022_14DAY_LONGRUN_VALIDATION.md、TIEGCM_2022_SPINUP_7VS14_COMPARISON.md、SWARM_TIEGCM_2022_7VS14_OBSERVATION_V1.md；实验/结果tiegcm_2022_spinup_14day_v1，execution_decision.json明确停止B14。
- 原122帧/全部旧轨迹/第三方源码不变。SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED不变。后续先独立验证监督器可靠退出状态采集，再另行决定补齐方案；不自动重跑A14、启动B14、训练或轨道传播。
- 补充原8项小时查询接口回归通过，本轮共17项聚焦测试；首次独立回归命令缺PYTHONPATH的导入失败日志保留，不属模型数值失败。


## 2026-11-12：监督机制修复、A14只读审计与B14静态准备

- 新src/runtime/supervisor.py将直接Popen/wait与资源采样解耦；/proc逐PID捕获竞态、PID出生ticks/UID/PGID/SID核验，pidfd身份固定后送信号，不用未知PID组盲目终止。当前Python无原生pidfd导出，实测libc接口可用；无安装/无模型物理变更。
- 最终23项短CPU测试通过（1.402秒），包括真实0/7退出、短命进程竞态、超时、五类资源限制/小NC超限、采样异常/持续失败、信号/监督器SIGTERM、进程组KILL、无关进程保护、PID复用/异UID拒绝、未知退出/未知RSS、闭卷回调失败与禁止覆盖。初始失败和修复过程均保留。真实MPI/TIE端到端未执行，不能称已完整模型验证。
- 独立只读审计A14全部33卷及76项原历史文件前后SHA一致；23040日志最大步数、4 NORMAL EXIT、17主/384小时记录/网格单位填充与物理字段通过，实际驱动最大差2.842e-14。采样缺口739.822638秒保留；真实launcher退出状态在留存证据中不可恢复，A14_ENGINEERING=PARTIAL不改。
- B14仅静态预检：smax34项状态/合法SOURCE_START、扩展GPI23041分钟、可执行/apex/初场SHA及只有SOURCE变化的配置通过；当前112CPU亲和核、可用内存1831.8GiB、余盘1279.7GiB。按A14×B7/A7外推2468.92秒，1.5安全3703.38秒；参考4800秒/16GiB/5GiB/256MiB卷/余盘20GiB。不是新授权，未来须重查并给清理留预算。
- 协议A仍BLOCKED；协议B仅探索性v2草案，建议用户另行授权后可将A14 PARTIAL作为受限输入补B14，绝不回填原rc0或宣称原协议PASS。B14_STATIC_PRECHECK=PASS、B14_LAUNCH_ADMISSION=BLOCKED_PENDING_PROTOCOL_AUTHORIZATION、B14_ENGINEERING=NOT_RUN。
- 本轮真实模型启动0、无新查询/下载/训练/轨道。原122帧、DUAL14_SENSITIVITY=NOT_AVAILABLE、SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED不变。
- 入口：reports/TIEGCM_SUPERVISION_REPAIR_V1.md、reports/TIEGCM_A14_EVIDENCE_AUDIT_V1.md、docs/TIEGCM_B14_PRELAUNCH_PROTOCOL_DECISION_V1.md；一页研究说明docs/TIEGCM_2022_A14_STAGE_BRIEF_V1.md。实验/结果标签tiegcm_supervision_repair_v1。


## 2026-11-13接续：探索性v2补齐2022 B14及两年联合分析

- 本轮用户明确选择协议B；新tag tiegcm_2022_b14_exploratory_pair_v2启动前冻结协议/SHA。2022 A14数据PASS、工程PARTIAL/退出UNKNOWN原样保留；新B14工程独立PASS，不追认原v1双轨完整工程PASS。旧B14入口未调用，A14未重跑。
- 4-rank非物理MPI测试0.622844秒，真实父wait rc0、四rank同专属session、清理通过。新监督器源码SHA与上一轮23项测试冻结版本一致，本轮没有虚报重跑23项单元测试。
- B14仅一次2022-03-09至25连续23040步（60秒/4MPI/OMP1），17主/384小时次、33卷3371589248字节；2026-11-12运行端日志09:21:42—10:02:11 UTC，11-13继续仅收尾分析。真实父Popen.wait rc0，监督2429.787854秒，1206采样/0缺口，峰值采样会话RSS943.871MiB，CPU user/system8965.414/749.588秒，清理通过。文件mtime与运行端钟偏差保留，不以mtime代替monotonic预算。
- 配置除SOURCE/独立身份外物理相同；smax34状态、SOURCE_START、GPI/可执行/apex及旧资产SHA核验；2304个实际10分钟驱动日志节点、384暖态记录、完整日历/单位/网格/字段审计通过，驱动最大差2.84e-14。5GiB/16GiB/4800秒/256MiB卷/余盘20GiB及含旧A14的12GiB总预算未扩大，无重试/Restart。
- 2022候选49帧450km双初态P95由8.931086%降至3.298004%（降低63.07275%），最后24h3.061277%、终点2.852207%，覆盖100%。200—500km全有效域冻结门槛无失败格；原生层DEN/TN/风通过，但O1/O2/N2/HE全窗失败2965/4290/3688/35格，末24h1373/2122/1815/15格。完整状态科学质量仍FAIL。
- 四方案×四映射共同2880/2880 Swarm观测点；已有A7/B7/A14只读复用，仅新增B14 11520查询、全部有效，观测下载0。Map-A A7/A14 RMSE2.915160/2.739357e-13kg/m³（降低6.03066%），B7/B14 2.327279/2.512460e-13（反增7.95697%）；相对RMS A20.549745→19.892541%、B18.533847→19.113987%。Map-B/E下A相对RMS反增约0.624/0.628%，B相对RMS反降约0.877/0.875%，绝对RMSE方向却相反，不择优映射。
- 统一各年03-23至25的49帧：2021 450km P95 6.059497→2.123731%（降低64.95203%），2022 8.931086→3.298004%。两年Map-A均A源观测RMSE略降、B源反增，内部趋同不保证外部观测改善。2021原73帧5.869/2.081%报告保持不变；500km各域及八轨共同空间/时槽另报，不作年份单因素因果。
- 独立复算：473历史资产SHA不变、33新卷一致、16组观测指标、450km逐列独立插值/P95和全部门槛矩阵计数通过；9张真实图可读。独立验证14.462秒/RSS178.664MiB，旧A14与新实验/结果约6.34GiB<12GiB。源码/输入/输出SHA、资源及警告日志保留。
- 下一步建议另行冻结DEN专项工程候选v3，优先审查同smax且工程完整的2021 B14/2022 B14v2，理由是来源/工程资格一致而非观测误差排名；CPU新版本提取须另授权，随后才小规模单步Direct工程训练。完整171仍需标签稳定性、WN/Z等质量、统计/优化器协议和季节活动覆盖；组分不是171直接目标，但其物理影响不忽略。
- 原122帧、训练统计、权重及全部旧轨迹不改；无GPU/AI训练或新卫星传播。SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED与真实轨道BLOCKED保持。主报告TIEGCM_2022_B14_EXPLORATORY_V2、TIEGCM_2022_7VS14_COMPARISON_V2、SWARM_TIEGCM_2022_FOUR_SCHEME_V2、TIEGCM_2021_2022_SPINUP_SYNTHESIS_V2；方案docs/FOURCASTDEN_AFTER_B14_V2_TRAINING_PLAN.md。


## 2026-11-18 V14-A 新日期复现及扩展计划

NEW_DATE_VALIDATION=COMPLETE；MULTIDATE_EXPANSION_PLAN=COMPLETE。2021-03-25指定ZIP实际下载140187bytes，2880条质量有效；三背景25帧及6480/6480八列查询通过。37测试及独立复核通过，旧2979文件SHA不变。唯一监督任务38.466秒、CPU23.902秒、峰值331.223MiB。B14联合1/12，仅Latitude18首小时PASS；A7为2/12、B7为1/12，3/6小时局地方法仍FAIL。2022完整新日缺24小时帧，不能未经验证Restart续算。报告reports/CAUSAL_DENSITY_NEW_DATE_VALIDATION_V1.md；计划docs/THERMOSPHERE_MULTIDATE_DATA_EXPANSION_PLAN_V1.md。命令与资源见新实验目录。本轮未启动任何积分/GPU/DART/轨道，不自动进入下一轮；既有科学/高度/Restart门禁不变。


## 2026-11-18 V14-B：2022 Mar25正式运行准入准备

TIEGCM_2022_MAR25=RUN_READY_NOT_LAUNCHED。真实模型启动0、密度拟合/评价0。仅下载指定Swarm A0301ZIP139665bytes，2880条UTC30秒、flag0/质量有效2880，CRC/SHA通过。复用六份GFZ原始响应，扩展GPI22天/176桶/102天Fobs，21共同日逐元素一致、共同分钟差0，24481分钟边界通过。保留旧smax完整34状态、二进制/apex/GSWM及物理设置；独立新input只变STOP/SECSTOP/两输出卷列表/GPI路径，17天24480步，18primary/408secondary。MPI4 Python探针和监督终止清理通过；50CPU测试及独立复核通过，2372旧文件和全部旧B14原卷SHA不变。准备监督26.135秒，workerCPU8.852秒、RSS90.254MiB。

入口：experiments/tiegcm_2022_mar25_preparation_v1/launch_protocol.json；报告reports/TIEGCM_2022_MAR25_RUN_PREPARATION_V1.md；决策docs/TIEGCM_2022_MAR25_EXECUTION_DECISION_V1.md；实际input/GPI仅本地，公共配置脱敏。后续拟4800s/16GiB/5GiB/MPI4OMP1、一次不重试，须新授权；本轮不启动首小时/17天积分。新目标日八列覆盖尚待真实模型输出后验，不提前声称通过。科学训练False/外部高度未验证/RestartFAIL/DART未准入/真实轨道BLOCKED/A14历史身份全部保持。执行结束停止，不自动进入正式运行或评价。


## 2026-11-18：2022 Mar25执行机制复审与自动工程验收

TIEGCM_2022_MAR25_EXECUTION_REVIEW=STATIC_AND_CPU_TESTED_READY_FOR_EXPLICIT_AUTHORIZATION；ACTUAL_MODEL_RUN=NOT_RUN。起始本地远端cd4fe5eb2818194a62e66f3a85cf4b585b57db18。发现旧input已在run目录而supervise要求空目录的真实冲突、并发exists竞态、入口代码更新与冻结manifest冲突，以及仅MPI父退出0可能误判的问题。保留旧准备input/GPI/科学协议/报告，唯一旧源码修改为execute_tiegcm_2022_mar25_v1.py薄入口；execution_overlay钉住旧/新入口SHA并只允许此项运维替代。新工作目录atomic mkdir预约，supervisor原input_files暂存同字节，无重试。

新增四rank直接wait回执/SID/实际模型退出码；微型普通C MPI_Init/Finalize握手验证包装器/子进程均在监督session；模型stdout转发保留原致命日志/进展监控。新增只读工程验收：真实MPI父+四rank退出、24480进度和暖态iter、18主/408小时次记录及日历、DEN/ZG ilev/单位/填值、原GPI实际驱动、输出SHA、全部合格Swarm A点原Map-A八列无外推查询；全部PASS入口才成功返回。实际五项验收当前均NOT_RUN；原模型/数据无写入、新TIE/GPU/DART/轨道/真实拟合评分/下载均0。

60项最终不同CPU测试通过（执行22/冻结流程5/纬度14/小时8/晚间11），保留早期MPI abort缺peer回执和空fixture协议测试错误日志，未伪装为实际积分成功。只读旧首primary和一个暖态小时DEN/ZG样本；未重做整套原始CDF/GPI或长历史模型检查。2402受保护历史文件不变（仅上面明确旧入口修改例外）。命令、测试及资源分项见experiments/tiegcm_2022_mar25_execution_review_v1/。

报告reports/TIEGCM_2022_MAR25_EXECUTION_REVIEW_V1.md；清单docs/TIEGCM_2022_MAR25_POSTRUN_CHECKLIST_V1.md。后续需新授权一次MPI4OMP1、模型4800秒目标/16GiB/5GiB/余盘20GiB，零重试；单独自动只读验收另申请600秒/4GiB，非OS严格隔离，SIGKILL/断电可能UNKNOWN。CPU模拟通过不是Fortran物理积分或科学精度证明。科学训练False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DART未准入/REAL_ORBITBLOCKED/A14历史身份不变。本轮完成停止，不自动积分、评价或训练。


## 2026-11-19 V16：2022 Mar25唯一17天积分已完成，自动验收链未闭合

TIEGCM_2022_MAR25=ENGINEERING_FAIL；ACTUAL_MODEL_RUN=COMPLETED；AUTOMATED_ENGINEERING_ACCEPTANCE=FAIL_INCOMPLETE；INDEPENDENT_TARGET_DATA_AND_COVERAGE_CHECK=PASS。模型真实运行于2026-11-18 09:03:27—09:46:46 UTC，跨日继续时先读取同一任务结束状态，未重新启动。run_id=094fcac3949c4e2e981d3baac1a5d8bf，唯一MPI4OMP1冷启动24480步，父及四rank均退出0，9950次监督采样/缺口0。18 primary/408小时secondary，35卷，03-26 00边界真实存在；所有新输出SHA和目标日25帧DEN/ZG独立检查完成，2880/2880合格Swarm A点独立八列23040列查询通过，无外推、失败0。408条实际GPI驱动2040比较最大差5.68434e-14，未放宽1e-10。

模型墙钟2599.228584秒=43.320476分钟；采样树峰RSS0.94620GiB，NetCDF3581251512bytes=3.33530GiB，全模型目录约3.344GiB，最低余盘1259.92GiB，未资源超限。主只读自动验收在9.82893秒因fatal_log_pattern被SIGTERM(-15)，未生成acceptance.json；确切匹配为missing_value转换告警附带源码中的np.nan，不是已证实数组NaN。正式入口最终退出1，不能把MPI0当整链PASS。独立检查5.931秒/156.93MiB、驱动专项0.419秒通过，但不覆盖主失败，总状态ENGINEERING_FAIL保留。

命令：source scripts/activate_tiegcm.sh；python scripts/execute_tiegcm_2022_mar25_v1.py --authorize-17day-run，仅一次。此后只读独立脚本scripts/verify_tiegcm_v16_independent.py及固定驱动标量核验，不重跑主验收、不修改任何冻结代码/输入/GPI/坐标或旧科学结果；保护SHA复核保持。所有预约和原始NetCDF/日志保留本地。报告reports/TIEGCM_2022_MAR25_FORMAL_RUN_V16.md，下一步docs/TIEGCM_V16_POSTRUN_FAILURE_DECISION.md；证据experiments/tiegcm_2022_mar25_formal_run_v1/。

下一轮建议另授权最小告警复现和只读验收日志分类修复/重审，再对现有35卷只读完整验收；不需要新17天积分、不删预约。正式密度误差评价暂BLOCKED，等待工程验收闭合并另授权。科学训练False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DART未准入/REAL_ORBITBLOCKED及A14身份保持，无新校正拟合/误差评分/AI/DART/轨道/数据下载。本轮整理后停止。

V16真实模型/失败验收/独立专项证据完整提交：`e46f92df151ce9b69e366d756c1fd31da0cc85c4`。该提交是结果证据版本；随后提交仅登记此SHA。最终同步HEAD以本轮本地git_sync_local.json和最终答复的独立远端核验为准。


## 2026-11-19 V17：原真实成果保护与只读工程验收闭环

TIEGCM_2022_MAR25_V17=ENGINEERING_PASS；V16_ORIGINAL_ENGINEERING_STATUS=FAIL（旧文件不变）。本轮新模型启动0，35原始NetCDF逐SHA与V16清单一致，原run_id=094fcac3949c4e2e981d3baac1a5d8bf、父/四rank退出0、24480步、原预约及失败日志全部保留；前后2506保护文件SHA不变。原科学协议、GPI、CDF、初态/二进制/物理源码及冻结reader/acceptor/supervisor字节不改。

根因：真实DEN/ZG为float32，missing_value为float64 1e36，不可精确转换，自动掩码可能忽略标记；警告附带源码np.nan被旧词法监控误杀。只新增独立只读Warning provenance channel，对来源SHA/类型/完整文案严格匹配的该告警保留原文和源码上下文于本地journal，控制日志输出结构事件；未知告警、真实NaN/Inf/填值/Traceback/非零/信号/监控异常仍fail-closed。没有全局关闭警告或模型致命规则，没有改掩码科学规则或容差。

35项最终测试通过（18针对性/9验收回归/8小时算子），首轮子进程fixture短ISO时刻错误及修正保留日志。唯一完整只读复验python scripts/launch_tiegcm_v17_readonly.py，原主验收调用1次/独立算法1次/新TIE0，direct wait0、PASS、cleanup/采样无缺口，22.630436秒，采样树峰260.53MiB，自报进程峰269.20MiB，预算600s/4GiB/150MiB内。50条已知告警保留（31/32行各25），不压制数据异常。

全408暖态secondary原生DENGZ合法性正式通过，18 primary/35卷/UTC完整，原生cold echo按原规则；主实际驱动最大差2.84217e-14，独立5.68434e-14，门槛仍1e-10。主和独立均2880/2880 Swarm A成功、失败0、23040八列检查、无外推，未评分误差或拟合真实系数。

报告reports/TIEGCM_2022_MAR25_POSTRUN_ACCEPTANCE_V17.md；下轮docs/TIEGCM_V17_NEXT_DENSITY_VALIDATION_DECISION.md；完整轻量证据experiments/tiegcm_2022_mar25_postrun_acceptance_v17/，原始日志/夹具只本地。现可申请下一轮固定协议2022-03-25真实密度评价，2021-03-25冻结B14只读对照；本轮未评价且整理后停止。属性元数据风险仍须配合严格原生预检，不能推广任意数据默认掩码安全。SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED及A14身份保持。


## 2026-11-19 V18：新2022 Mar25密度评价，独立复核未闭合

TIEGCM_2022_MAR25_DENSITY_VALIDATION_V18=INCONCLUSIVE。唯一一次CPU科学评分已生成，未重试；35模型输出与原CDF/旧参数/原协议SHA不变，2880/2880真实八列查询，历史两窗口各360点，参数先冻结、两个截点独立1e20毒化通过。06Z b=-0.01894281508017137，18Z b=0.12096546690878363，局地低/中/高b=0.13122399131903073/0.13412716979060235/0.11448842140590543。18Z6h Raw/Global/Latitude RMSE=2.247752/1.637721/1.608624×10^-13kg/m³，相对RMS=19.1088/25.1090/25.4166%，主表联合0/12、单项19/48满足；2021冻结联合1/12只读对照，不宣称稳定收益。

33CPU回归通过。独立CDF/25帧/2880点八列复算先行断言通过，但18Z局地历史analysis近零Bias因math.exp与numpy.exp中纬乘数1ULP差使相对差约1.377e-13，超过冻结rtol1e-13/atol0；独立循环中止，联合未独立闭环，不改FAIL为PASS。监督11.810303秒、采样峰346.887MiB、退出1，无模型重启/科学重评分/新参数/容差放宽。故整体INCONCLUSIVE而非完成科学PASS。图表仅整理已存结果并标明复核待闭合；原V17ENGINEERING_PASS与V16历史FAIL不变。

报告reports/TIEGCM_2022_MAR25_DENSITY_VALIDATION_V18.md；决策docs/TIEGCM_V18_NEXT_DECISION.md；独立证据experiments/tiegcm_2022_mar25_density_validation_v18/。下一轮只读闭合算术复核需另授权；SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED全部保持。本轮整理后停止，未TIE/GPU/AI/DART/轨道/下载或外部联系。


## 2026-11-19 V19：V18既有评分独立数值复核闭环

TIEGCM_2022_MAR25_INDEPENDENT_VERIFICATION_V19=VERIFICATION_CLOSED_PASS。V18原INCONCLUSIVE与旧失败文件不改；新增正式评分/拟合/积分均0。保护4160文件及35NetCDF/CDF/SHA不变。5个历史b及exp诊断通过，冻结乘数重建6组17280点与正式数组逐位一致；168指标行、18非重叠块、112点级计数、42覆盖、20既有联合、336跨年引用全面复核，9051字段检查失败0。future poison历史输入不变性/同日Stale06/共同ID通过，rtol1e-13 atol0不变。

原math.exp与numpy.exp中纬乘数确差1ULP；原主评分再次调用numpy.exp(b)，结果与冻结multiplier逐位同值。按冻结合同复算原Bias=5.453772204284436e-16 kg/m³，与主值绝对差0。2022联合0/12、单项19/48，2021只读联合1/12独立确认；数值PASS不等于方法科学收益PASS。

22项测试（19合成/3序列化与检查点）通过。原只读worker在表格阶段前因numpy.bool_ JSON序列化中断，原result.json与预约/日志保留；仅无损序列化补充后接续从未执行的冻结表格代码，不重跑原完整入口，闭环独立写result_closed.json。监督两段6.246602+10.389655=16.636257秒，峰采样112.750MiB，退出1/0如实保留。原V18本地NPZ/完整ID缺少旧公开哈希的证据边界明确记录，并以原件/历史样本SHA/窗口ID/原生模型交叉核实当前身份，未伪造追溯证明。

报告reports/TIEGCM_2022_MAR25_INDEPENDENT_VERIFICATION_V19.md；决策docs/TIEGCM_V19_NEXT_DECISION.md；证据experiments/tiegcm_2022_mar25_independent_verification_v19/。仅新证据关闭复核；SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED保持。后续独立日期覆盖审查需新任务，本轮停止，无新模型/下载/AI/轨道/外部联系。


## 2026-11-19 V20：独立季节/活动条件验证规划

THERMOSPHERE_INDEPENDENT_DATE_VALIDATION_PLAN_V20=PARTIALLY_READY。确认V19数值闭环，2022累计联合0/12、2021冻结1/12，非方法科学收益PASS。旧2022Mar25缺模型/观测和建议重跑17天已过时，V16—V19身份纳入新6日期已用覆盖矩阵，旧计划不改。六个夏秋冬候选均无目标模型场；Swarm0301仅缓存目录确认，实际CDF均未取得/未验证，未读候选密度。

2021夏季101日Fobs有May09/June16两处-1，168Kp完整但GPI不能生成；2022夏季缺77日Fobs/168Kp。2021秋季101Fobs/168Kp已齐，是优先可执行备选；2022秋季缺101/168。冬季2021/22缺Fobs25/97日，2022Kp缺168。官方目录有junsol/sepeqx/decsol5°smax约16M，但均未取得，不能猜SOURCE_START/34状态；现有mareqx原生2002DOY80合法结构不等于夏冬适用。初态政策待批准，换季节源须显式背景身份，不伪称纯日期因素。

方法/窗口/指标/六日期与Kp操作性分类（全8def桶max<=2安静、>=5增强，其余中间，缺失UNKNOWN）已冻结。太阳指标连续报告；2021Jun21 Kpmax1.333安静，Sep23/Dec21均3.667中间，2022未知；不根据密度选阈值/日期。每次16天23040步预计40.05—40.77分钟、约3.14GiB；两次80.11—81.54分钟/约6.28GiB、顺序RSS预算16GiB，模型每次拟4800秒/5GiB，另分工程/评分/复核授权，不一次跑六组。

下一轮明确建议先授权秋季两份A0301ZIP共279776bytes、2022Fobs101/Kp168及一个官方sepeqx_smax初态（小数据1MiB、初态20MiB，合计21MiB网络cap），只取得并静态验收，不积分/生成GPI/评分。保留夏季高科学价值目标及缺口，不自动切换执行。12CPU测试通过；初次datetime通配符遮蔽已修正，错误日志保留，metadata复跑无物理数值扫描。报告reports/THERMOSPHERE_INDEPENDENT_DATE_VALIDATION_PLAN_V20.md；精确下一任务docs/THERMOSPHERE_V20_NEXT_ACQUISITION_TASK.md和新目录next_acquisition_request_final.json。核心预注册成功但数据/初态身份未闭合，不宣称全方案RUN_READY。旧科学/高度/Restart/DART/真实轨道门禁保持；新下载/积分/GPI/评分/拟合/GPU/DART/轨道均0。本轮停止。


## 2026-11-19 V21：秋季真实数据取得与初态403阻碍

THERMOSPHERE_AUTUMN_DATA_ACQUISITION_V21=DATA_PARTIAL，两年份均DATA_PARTIAL。两份指定Swarm A0301ZIP实际139634/140142bytes，CRC/HDR/CDF独立通过；各2880条UTC30秒flag0有效，异常/未知/无效密度坐标均0，历史各360、未来1/3/6h各120/360/720，各纬区最小31≥30。仅质量计数，未展示未来密度分布或计算残差/误差。2021原GFZ复用；2022Fobs101日3000bytes、defKp168桶5859bytes完整，21+21中心均值独立通过，未生成GPI。两年Fobs=89.7/146.3，81均值86.94814814814815/131.76666666666668sfu，Kpmax3.667/3.333均INTERMEDIATE，活动分组对比N/A。

官方sepeqx_smax精确URL一次请求返回HTTP403（TLS主机名已验证，html声明199bytes），停止该文件，未重试/换源/认证/镜像/自动使用mareqx。无初态原件与SHA，真实SOURCE_START、34状态、版本/网格/数值均NOT_RUN，不能猜测或声称初态损坏。A/B政策仍需用户审定，当前非RUN_READY。

成功保存正文288635bytes，全部实际TCP接收319773bytes、发送9598bytes，保守计额329371bytes含失败403/TLS/HTTP/CONNECT（小数据320272/1MiB，初态9099/20MiB），未宣称IP层抓包额度。ZIP唯一解压388878bytes，含所有验证/读取pass保守解码1944390<2MiB。17项不同测试通过；监督10.543813秒、workerCPU0.799568秒、采样树峰84.453MiB，退出0意味着PARTIAL处理完成而非全包成功。原V20协议SHA与受保护旧文件不变。

报告reports/THERMOSPHERE_AUTUMN_DATA_ACQUISITION_V21.md；决策docs/THERMOSPHERE_V21_SEED_POLICY_NEXT_DECISION.md；原件仅data/raw/thermosphere_autumn_data_acquisition_v21/。下一步先合法取得并审查初态/政策，不重下已通过数据；未生成GPI/改积分配置/启动模型/评分/拟合/AI/DART/轨道/外部联系。SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED保持。本轮同步后停止。

## 2026-11-19 V22：秋季GPI就绪，初态政策待审定

THERMOSPHERE_AUTUMN_GPI_V22=GPI_READY_SEED_POLICY_PENDING。2021/2022分别GPI_READY：复用V21真实GFZ，21日GPI原始节点09-07—09-27，Fobs支撑07-29—11-06共101日，168def Kp；候选模型区间09-09 00至09-25 00。原春季arrays/write_gpi及运行驱动公式SHA不变。独立原始重解析、中心81日fsum、显式三次插值及Kp中心括区复核，每年23041分钟+112边界节点，最大驱动绝对差5.684341886080802e-14<1e-10，中心平均差≤2.842170943040401e-14<1e-12；无缺失/重复/外推，无填补/平滑。17CPU测试通过，含34状态合成初态审查，非实物sepeqx验证。

新GPI各2556bytes，SHA分别d401d0ae525babb343faaa6d1dd9a8d3c4fb1c2ea85beb26d2b0025cdf001b9a、7d43db220fe7fbaded6b2182db8db32ee09cedf99dc5760815824ccf8298ebb2，仅本地0444，不入GitHub。V21原Swarm/GFZ及V20协议SHA不变，未重新下载。监督5.414462秒/workerCPU5.235911秒，自RSS高水位71.551MiB，采样树57.797MiB；17测试2.887秒。psutil缺失在worker启动前发现，改procfs监测无安装。资源监测不宣称OS隔离。

SEPEQX_SOURCE_NOT_ACQUIRED。未重试403；官方文档说明邮箱下载流程、5°数据包约1.5GB，列出精确sepeqx文件，但当前交付及替代单文件路径未验证，未提交表单或下载大包。本地文件/归档成员未发现原件；PyTorch后缀tar实际ZIP的解析澄清保留，未改权重。A mareqx源2002DOY80 00与SHA已核实但秋季适应未知；B SOURCE_IDENTITY_PENDING。两年均非RUN_READY，仍需用户审定初态政策。

报告reports/THERMOSPHERE_AUTUMN_GPI_AND_SEED_POLICY_V22.md；人工操作docs/THERMOSPHERE_V22_SEED_ACQUISITION_AND_POLICY.md；成果experiments/thermosphere_autumn_gpi_seed_policy_v22/。下一步先合法导入审查初态/决定A或B，再冻结配置并另申请逐次16天积分。本轮无模型/评分/拟合/新原始数据/外部联系。SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED不变。

## 2026-11-19 V23：A路线获批，双秋季配置冻结，模型未启动

SEED_POLICY=A_MAREQX_APPROVED。2021/2022分别CONFIG_FROZEN_READY_FOR_RUN_AUTHORIZATION；ACTUAL_MODEL_RUN=NOT_RUN、真实验收NOT_RUN，均没有actual_run目录或真实预约。本轮用户只批准mareqx受限政策和配置准备，不批准积分。V22政策未决历史不改；A路线不再因sepeqx403而阻塞，AUTUMN_ADAPTATION_UNVERIFIED/FOURTEEN_DAY_SPINUP_NOT_PROVEN_CONVERGED/SEPEQX_SOURCE_NOT_ACQUIRED保留。

原件SHA a710e39b9b992cab55b839e1ab11298305e02d0205135efa5a93254cb30fd4e7、原生2002DOY80 00、34原生状态、36×72/29网格重验通过且未修改。input.F允许SOURCE_START与START日不同、小时分钟须同；rdsource显式SOURCE走只读冷启动，init按目标START设iter。因此秋季SOURCE_START80 0 0、START252 0 0合法，不重标源日历。两个16天配置STEP60/23040步、17primary/384secondary/33文件，V22各自GPI SHA绑定不变；仅日历、驱动、分卷及LABEL必要变化，SOURCE/GSWM路径变量展开后同原件。目标秋季14天适应与March25实际16天适应差异披露，不称纯季节单因素实验。

新增秋季薄执行/验收适配，旧春季执行器、模型源码/二进制、原科学算法及V20协议不改。复用原supervisor/rank直接wait与V17告警通道；每年原子mkdir永久预约，跨年flock，SHA/资源/活动进程门禁，失败无自动重试，无授权在子进程前拒绝。50项检查通过：43单元与V17回归、4补充反例、1原Fortran路径探针（8字段）、2逐年release/NOT_RUN静态探针；两个普通MPI辅助作业不含真实模型。PROJECTROOT无下划线，规避Fortran变量名分隔符误解析。

MPI5.0.8/全部动态库SHA匹配春季，当前CPU affinity112、余盘约1259.49GiB、主机MemAvailable约1817.23GiB、活动模型0；资源是当前快照非独占/OS隔离保证。单次拟4800秒/16GiB RSS/5GiB输出，启动余盘25GiB、运行余盘20GiB，另600秒/4GiB只读验收及独立复核；每次积分需新授权。下一轮先申请2021秋季单次16天，完成工程验收后停止，2022另行授权，不按2021误差改配置。

报告reports/THERMOSPHERE_AUTUMN_MAREQX_CONFIG_FREEZE_V23.md；方案docs/THERMOSPHERE_AUTUMN_V23_NEXT_EXECUTION.md；证据experiments/thermosphere_autumn_mareqx_config_v23/。新下载/模型积分/科学评分/拟合/GPU/DART/轨道均0。SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED不变。

## 2026-11-19 V24：2021秋季真实积分完成，主验收cold echo误判未闭环

AUTUMN_2021_PHYSICAL_RUN=COMPLETED；AUTUMN_2021_FORMAL_RUN_V24=ENGINEERING_FAIL。明确单次授权后使用V23冻结入口，仅2021冷启动23040步，模型UTC终点2021-09-25 00:00，真实监督2444.204256秒（40.736738分钟），MPI父/四rank均退出0、无stop_reason/采样缺口、cleanup_verified。run_id18726974f5d3450ba61f82c23c8da3a0。真实17primary/384secondary/33NetCDF，共3371588992bytes（3.140037GiB），采样树峰0.997269GiB、CPU合计9774.710498秒；一次性预约和全部原件保留，无重试/续算/模型改编译。

主验收supervision/MPI退出/进度PASS；output_files在首primary因Illegal cold-echo exemption失败，主全程扫描未完成、主Swarm覆盖NOT_RUN。实际首primary global run_type=''，但原生2021DOY252 00/CF/initial日历正确，cold iter115200继承源；暖态首362940、末385920正确。旧V16春季首primary也空，原生echo走copyhist而非常规define_hist，V23严格要求run_type=initial误判。不是NaN告警误杀；本轮不改冻结工具/原NC/判据，不重新验收冒充PASS。

独立原始复核PASS：全33SHA/17+384精确时间轴，全部384帧DEN/ZG及TN/风/组分有效，独立GFZ构造实际驱动最大差2.842170943040401e-14<1e-10，CDF2880合格/2880八列查询成功/0失败、23040列含零权重、不外推。独立汇总仍ENGINEERING_FAIL（主FAIL），不能代替正式闭环。主+独立监督10.250303秒，含后续少量header诊断窗口150.514647秒<600，独立采样RSS160.78MiB；6项新增只读工具小测试PASS，原V23代码及161项保护资产不变。

2022 input/GPI/初态/协议保持冻结，未启动；其运行门禁依赖2021主验收PASS，当前AUTUMN_2022_EXECUTION_GATE=BLOCKED_2021_MAIN_ACCEPTANCE。下一轮建议新授权版本化只读冷echo修复与一次完整复验，保留V24FAIL，不重跑模型；闭环后另审查2022审计绑定并单独申请积分。报告reports/THERMOSPHERE_AUTUMN_2021_FORMAL_RUN_V24.md；决策docs/THERMOSPHERE_AUTUMN_V24_POSTRUN_DECISION.md；最终轻量状态experiments/thermosphere_autumn_2021_formal_run_v24/result_final.json；原始数据留V23/2021/actual_run。首result.json的主记录数null保留，由result_final引用独立实测17/384，不覆盖历史。

SEED_POLICY=A_MAREQX_APPROVED、AUTUMN_ADAPTATION_UNVERIFIED、FOURTEEN_DAY_SPINUP_NOT_PROVEN_CONVERGED、EXTERNAL_DATUM_UNVERIFIED、RestartFAIL、SCIENCE_TRAINING_READY=False、DARTNOT_ADMITTED、REAL_ORBITBLOCKED全部保持。无密度评分/拟合、新下载、2022积分、GPU/AI/DART/轨道；本轮同步后停止。


## 2026-11-23 V27 2022 秋季运行准备

2022_CONFIG_READY_FOR_RUN_AUTHORIZATION。2022_ACTUAL_MODEL_RUN=NOT_RUN，正式运行目录、预约与验收目录均无。V27独立覆盖层绑定V26证据SHA，V24历史FAIL不改。28项CPU测试通过，14 CPU等效/288 GiB/65库身份通过。真实启动须新授权和CPU会话/队列确认。报告 reports/THERMOSPHERE_AUTUMN_2022_EXECUTION_PREPARATION_V27.md。


## 2026-11-23 V28 2022 秋季积分预检

V28=NOT_RUN。V27 check-only 退出0，CPU配额14等效、内存限额288 GiB、OpenMPI 5.0.8，冻结SHA及GFZ身份通过。当前站点CPU队列/节点许可和持续监督能力未核实，零模型、GPU、预约、验收。入口 reports/THERMOSPHERE_AUTUMN_2022_FORMAL_RUN_V28.md。


## 2026-11-23 V29 2022 秋季正式积分与验收

V29=ENGINEERING_PASS。2022秋季唯一一次真实积分4a89e99eaee548f28240ea47f4b98e47完成23040步/17+384/33卷，主独立均PASS，2880/2880，驱动两条路径最大差5.684341886080802e-14，无GPU、评分或自动接续。报告 reports/THERMOSPHERE_AUTUMN_2022_FORMAL_RUN_V29.md，科学评价另授权。


## 2026-11-23 V30 两年秋季密度评价

V30=SCIENTIFIC_EVALUATION_COMPLETE_VERIFIED。秋季各正式评分1次，双年先冻参数，4组毒化通过，独立6882数值项0失败。累计联合2021 8/12、2022 6/12；科学门禁保持。入口reports/THERMOSPHERE_AUTUMN_DENSITY_VALIDATION_V30.md。


## 2026-11-23 V31 春秋误差机制诊断

V31=MECHANISM_DIAGNOSTIC_COMPLETE_VERIFIED。32,008项新诊断独立核对零失败，V30原评分及冻结源保持，零正式重评分/新预测/拟合/GPU/积分。优先开发集机制诊断及并行ZG物理基准审查，随后冻结新日期。入口 reports/THERMOSPHERE_SPRING_AUTUMN_FAILURE_MECHANISM_V31.md。


## 2026-11-23 V32 历史稳定性与 ZG 证据审查

V32_RESEARCH_DESIGN_COMPLETE；A STABILITY_DESIGN_INCONCLUSIVE，B ZG_EVIDENCE_REVIEW_COMPLETE，零面仍EXTERNAL_DATUM_UNVERIFIED。16窗、1570项独立数值与19项检查通过；V33先ZG证据及条件敏感性。报告 reports/THERMOSPHERE_COEFFICIENT_STABILITY_AND_ZG_AUDIT_V32.md。


## 2026-11-23 V33 原生 ZG 垂直敏感性

ZG_GRADIENT_VERIFIED + FIXED_OFFSET_NOT_ADMITTED。240/240 个已评分秋季开发样本八列均有效；21 项 CPU 测试、17,040 项独立数值检查及 720 次有限差分通过。外部高度身份保持 EXTERNAL_DATUM_UNVERIFIED。下一步优先取得版本匹配的独立零面及纬度证据。入口 reports/THERMOSPHERE_ZG_VERTICAL_SENSITIVITY_V33.md。



## 2026-11-23 V34 ZG 外部高度登记证据审查

V34_EVIDENCE_REVIEW_COMPLETE + EXTERNAL_DATUM_UNVERIFIED + FIXED_OFFSET_NOT_ADMITTED。官方 2.0、两年 CDF/HDR 与真实 NetCDF 交叉检查，320 项验证通过；独立外部控制点准入数量为零。V35 推荐先冻结仅用开发数据的因果校正设计。入口 reports/THERMOSPHERE_ZG_EXTERNAL_DATUM_EVIDENCE_V34.md。



## 2026-11-23 V35 历史系数收缩设计冻结

SHRINKAGE_DESIGN_FROZEN_READY。Raw/Global 冻结，λ=0.5 为唯一新增固定对照。16 个历史窗核验，四日八窗准入 V36；25 项 CPU 测试和两组毒化通过。V36 探索性评分须另行授权，夏冬未见目标继续保护。入口 reports/THERMOSPHERE_CAUSAL_SHRINKAGE_DESIGN_V35.md。



## 2026-11-23 V36 四日期开发集收缩评价

DEVELOPMENT_EVALUATION_COMPLETE_VERIFIED + CANDIDATE_FOR_UNSEEN_VALIDATION。一次评分，Raw/Global 逐点精确重现。累计联合通过 7/24 → 14/24，无原 PASS 丢失，独立 33,195 项通过。λ=0.5 继续冻结，V37 仅建议注册新日验证。入口 reports/THERMOSPHERE_CAUSAL_SHRINKAGE_DEVELOPMENT_V36.md。



## 2026-11-23 V37 未见日期验证预注册

UNSEEN_PROTOCOL_FROZEN_READY + UNSEEN_DATA_PARTIAL。Raw、Global 与固定 Half 冻结，夏季优先；冬季只保留后续。2021 夏季两天 Fobs 无效，2022 夏季缺 70 日 Fobs、168 个 def Kp 桶；两日 Swarm 与季节初态尚未取得。25项门禁测试通过，目标密度解码零，RUN_READY=False。报告 reports/THERMOSPHERE_SHRINKAGE_UNSEEN_PREREG_V37.md。



## 2026-11-23 V38 夏季真实资产获取

SUMMER_DATA_ACQUISITION_PARTIAL；2021 GFZ_BLOCKED（两个 −1 未修订），2022 GFZ_COMPLETE（101/168，中心窗21/21）。ESA 两份指定 ZIP 同源各两次超时；NCAR junsol 单文件403。夏季初态待定，RUN_READY=False，未见密度解码零。报告 reports/THERMOSPHERE_SUMMER_DATA_ACQUISITION_V38.md。



## 2026-11-23 V39 夏季原件交接

V39_ASSET_PARTIAL。交接及验收脚本已测试，三份真实原件尚未取得。加拿大 06-16 两个非 20Z 实测和 NOAA 日汇编无法解除原 GFZ 合同缺测，2021 BLOCKED、2022 驱动 COMPLETE。40 项 CPU 验收通过，目标解码为零，RUN_READY=False。报告 reports/THERMOSPHERE_SUMMER_ASSET_HANDOFF_V39.md。



## 2026-11-24 V40 NCAR 夏至初态交付

V40_NCAR_ACQUISITION_BLOCKED。官方注册交付 HEAD 302 跳邮箱登记页，无 TAR；junsol 和两份 ESA 文件均未交接。限量续传、TAR 单成员提取及独立验收工具 56 项 CPU 测试通过，未见目标读取和积分为零。报告 reports/THERMOSPHERE_NCAR_JUNSOL_ACQUISITION_V40.md。



## V41 夏季科研原件交接状态

V41_NO_NEW_ORIGINALS。无 NCAR TAR/.part、junsol 或两份 ESA 0301 ZIP；V37–V40 SHA 核验通过。2021 GFZ_BLOCKED、2022 GFZ_COMPLETE，SUMMER_SEED_POLICY_PENDING，RUN_READY=False。报告 reports/THERMOSPHERE_SUMMER_ORIGINAL_ACCEPTANCE_V41.md。


## V42 夏季交付与 GFZ 预检

V42_PARTIAL。2022 GFZ_PREFLIGHT_VERIFIED（101 日 Fobs，168 个 definitive Kp，21 个中心窗口），15 项 CPU 检查通过。NCAR_AWAITING_DELIVERY，ESA_NOT_ACQUIRED。2021 GFZ_BLOCKED，夏季初态政策待审，两年份 RUN_READY=False。 入口 reports/THERMOSPHERE_SUMMER_DOWNLOAD_AND_PREFLIGHT_V42.md。


## V43 夏季 GPI 工程候选

V43_PARTIAL。2022 GPI_ENGINEERING_CANDIDATE_VERIFIED，FORTRAN 静态合同匹配，实际模型读取 NOT_RUN。NCAR 与 ESA 仍待交接，2021 GFZ_BLOCKED，两年份 RUN_READY=False。 入口 reports/THERMOSPHERE_SUMMER_GPI_CANDIDATE_V43.md。


## NCAR 服务器下载专项

NCAR_DOWNLOAD_REGISTRATION_REQUIRED。官方登记 HEAD 302 至邮箱页，直文件 HEAD 经现有代理 200，声明 TAR 1565061120 字节和 byte ranges。尚无授权交付或实际下载，原件和 .part 均缺，junsol 未验收。


## V44 夏至初态验收

V44_JUNSOL_ACCEPTED_VERIFIED。真实 TAR 及 junsol 验收通过，夏季政策 B 待批。2021 GFZ_BLOCKED、ESA 未取得，两年 RUN_READY=False。 入口 reports/THERMOSPHERE_NCAR_JUNSOL_REAL_ACCEPTANCE_V44.md。


## V45 夏季初态政策及离线配置

V45_CONFIG_DESIGN_COMPLETE。2022 离线配置候选静态通过，B 初态政策待批，RUN_READY=False，2021 GFZ_BLOCKED，ESA 未交接。 入口 reports/THERMOSPHERE_SUMMER_SEED_POLICY_AND_CONFIG_V45.md。


## V46 2022 夏季双初态工程对照

V46_PARTIAL_RUN / SEED_SENSITIVITY_INCONCLUSIVE。A CPU 23040 步和 33 卷独立核验通过；B 源路径截断、初始化退出 2，零步零卷，无重试。 入口 reports/THERMOSPHERE_SUMMER_SEED_SENSITIVITY_V46.md。


## V47 夏季 B 恢复预检

V47_B_RECOVERY_READY_FOR_AUTHORIZATION。短相对路径以真实 NetCDF-Fortran 读取全部 34 项状态，保留 V46 A 和旧失败；未授权、未启动新 B。 入口 reports/THERMOSPHERE_SUMMER_SEED_RECOVERY_V47.md。


## V48 2022 夏季 junsol 恢复与配对验证

V48_PAIRED_ANALYSIS_COMPLETE_VERIFIED / SEED_SENSITIVITY_FAIL。唯一恢复 B 完成 23040 步，四 rank 正常，33 卷验收通过。与原 V46 A 配对完成，冻结独立复核通过；组分局部门槛未达。 入口 reports/THERMOSPHERE_SUMMER_SEED_RECOVERY_EXECUTION_V48.md。


## V49 2022 夏季组分慢调整诊断

V49_COMPONENT_DIAGNOSIS_COMPLETE_VERIFIED / SEED_SENSITIVITY_FAIL。全部 2196 失败单元逐项复现；密度有有限不敏感证据，组分局地慢调整仍存在。可考虑另行批准 21 天预热配对，不启动。 入口 reports/THERMOSPHERE_SUMMER_COMPONENT_CONVERGENCE_V49.md。


## V50 夏季追加七天预热准备

V50_ADD7_READY_FOR_RUN_AUTHORIZATION。108 Fobs、224 Kp、28 日 GPI 及 A/B 离线配置独立核验通过。V51 需新执行适配和明确授权，未启动。 入口 reports/THERMOSPHERE_SUMMER_SPINUP_ADD7_PREPARATION_V50.md。


## V51 2022 夏季 21 天预热积分与同 UTC 对照

V51_PAIRED_ANALYSIS_COMPLETE_VERIFIED / V51_BOTH_RUNS_ENGINEERING_PASS / SEED_SENSITIVITY_FAIL。双组合计 94 卷/各 552 个小时；末期失败单元 2196→118。总密度有限不敏感为 SUPPORTED。V37 正式评分、未见密度、GPU 和额外积分未启动。 入口 reports/THERMOSPHERE_SUMMER_SPINUP_ADD7_EXECUTION_V51.md。


## V52 夏季 N2 残余失败诊断

V52_N2_RESIDUAL_DIAGNOSIS_COMPLETE_VERIFIED。N2 118 键独立复现，5,602 个去重失败格点时次中 258 近下限、5,344 两组远离。保留完整状态 FAIL、总密度 SUPPORTED。EXTEND_28D_NOT_RECOMMENDED，优先观测及高度配准准备。 入口 reports/THERMOSPHERE_SUMMER_N2_RESIDUAL_DIAGNOSIS_V52.md。


## V53 夏季 Swarm 原件元数据准入

V53_SWARM_METADATA_ADMISSION_COMPLETE_VERIFIED。两份用户上传原件非密度元数据验收通过，各2880条/flag0。官方来源未认证，密度继续封存，高度登记与V37正式评分均未准入。 入口 reports/THERMOSPHERE_SWARM_SUMMER_METADATA_ADMISSION_V53.md。


## V54 外部证据与 2021 GFZ 复核

V54_EXTERNAL_EVIDENCE_PARTIAL。ESA 0301 两条精确目录名/字节数匹配；无交付字节认证。两日 MOD 在架 0601，HDR 0504 未得。ZG 外部零面及误差界未证，GFZ 两日仍 −1，V37 评分保留封存。 入口 reports/THERMOSPHERE_SWARM_EXTERNAL_DATUM_AND_GFZ_V54.md。


## V55 外部证据交接与数值准备

V55_EXTERNAL_HANDOFF_AND_NUMERIC_PREPARATION_COMPLETE_VERIFIED。三份中英咨询、0504 受控验收及独立几何入口、资料交接和 V37 依赖图就绪。6050+72 个合成控制点通过。GFZ 两缺测、ESA 交付、0504、外部 ZG 和目标封存保持。 入口 reports/THERMOSPHERE_EXTERNAL_EVIDENCE_HANDOFF_V55.md。


## V56 多时效 UTC 与未来访问隔离

V56_NON_TARGET_TIME_INDEX_AND_SEALING_COMPLETE_VERIFIED / EXTERNAL_EVIDENCE_NOT_RECEIVED。36 个 UTC 端点、5040 个插值、12 截点毒化及独立复核通过。V37、GFZ、ESA、ZG 及目标封存保持。 入口 reports/THERMOSPHERE_EXTERNAL_EVIDENCE_AND_NON_TARGET_PROTOCOL_V56.md。

## 2026-11-27 V57 真实非目标预测基线

V57_REAL_DEVELOPMENT_BASELINES_AND_ISOLATION_VERIFIED。八个 V37 开发日 16 个合法窗、5,760 条输入记录、48 个样本 ID，Persistence 48/48、TwoFrameLinear 30/48 有效。Linux 沙箱及合成毒化实测通过，未见标签继续封存。GFZ/ESA/NCAR 无新交接。下一步优先扩展经授权的历史开发日期和独立日期块。入口 reports/THERMOSPHERE_REAL_DEVELOPMENT_BASELINE_V57.md。

## 2026-11-27 V58 开发数据和 AI 准入

V58_DEVELOPMENT_DATA_FEASIBILITY_COMPLETE_VERIFIED。272 卷原生次历史、107 个 UTC 日期、2,216 个去重整点、最长 552 帧；Swarm A 有 15 日，授权历史窗仍限八日。539 个工程候选端点，监督训练/验证/测试为 0/0/0。下一轮优先申请已有秋季固定网格 12+12 端点的模型标签，用于独立于 V37 的 CPU 工程 MVP。未见标签与其他外部门禁保持。入口 reports/THERMOSPHERE_DEVELOPMENT_DATA_AND_AI_FEASIBILITY_V58.md。

## 2026-11-27 V59 原生模型 DEN 三基线

V59_NATIVE_DENSITY_BASELINES_COMPLETE_VERIFIED。24 个真实秋季模型端点、8 截点、48 个不同原生场。+1h 对数线性绝对 MAE/RMSE 最低，+3/+6h Persistence 最低。+6h 原值线性 11 个非正格点。预测隔离及 1,782 行指标独立复核通过。独立科学测试、Swarm 评分和 AI 训练未启动。入口 reports/THERMOSPHERE_NATIVE_DENSITY_BASELINES_V59.md。

## 2026-11-27 V60 小型 Direct CPU 工程验证

V60_TINY_DIRECT_CPU_ENGINEERING_COMPLETE_VERIFIED。固定 80 步、1,027 参数，2022 三时效绝对 RMSE 低于三基线，log RMSE 全部更高且层位与极区退化。独立复核通过，保留 Physics/HINDCAST 局限和 V37 门禁。V61 优先扩大合法独立日期和地磁事件。入口 reports/THERMOSPHERE_TINY_DIRECT_CPU_V60.md。

## 2026-11-27 V61 跨年失效与独立事件

V61 误差归因已复核。底部三层占 2022 绝对 SSE 净改善 92.66%–94.65%，删最坏 1% 后 log 误差仍退化。20 个保守预热截点中 8 已用、12 待申请，严格静稳/扰动独立候选均为 0。保持 V37 与 Swarm 门禁。入口 reports/THERMOSPHERE_DIRECT_FAILURE_AND_EVENT_DESIGN_V61.md。

## 2026-11-27 V62 独立事件与无训练基线

V62 完成 GFZ 驱动及两份静态预检：2023-05-02 静稳、2023-05-20 中等扰动，均无新积分。冻结旧秋季比较中地方时旋转基线改善全层绝对及 log RMSE，仍需独立事件验证。V63 先申请两次 CPU 冷启动，标签另授权。入口 reports/THERMOSPHERE_INDEPENDENT_EVENT_PRODUCTION_AND_BASELINES_V62.md。

## 2026-11-27 V63 独立事件真实 CPU 生产

两次独立冷启动均 ENGINEERING_PASS。静稳 24,480 步、扰动 25,920 步，合计 72 卷、840 整点。7 个截点及 21 个目标已定位并封存，降权访问拒绝，DEN 值读取为零。V64 分阶段另授权，预热收敛和 V37 门槛保持。入口 reports/THERMOSPHERE_INDEPENDENT_EVENT_CPU_EXECUTION_V63.md。

## 2026-11-27 V64-B 评价前置核查

未取得 V64-A 预测锁定和隔离证据，评价在目标开放前停止。21 个目标保持封存。入口 reports/THERMOSPHERE_INDEPENDENT_EVENT_FORECAST_EVALUATION_V64.md。

## 2026-11-28 V64-A 真实独立事件预测

8 方法、168 场已锁定且独立复核。两个授权历史范围各 21 场，9 个跨截点重合在早期预测锁定后提取。真实标签评分读取为零，等待新提交 V64-B 授权。入口 reports/THERMOSPHERE_INDEPENDENT_EVENT_PREDICTION_LOCK_V64.md。

## 2026-11-28 V64-B 独立事件评价

8 方法、168 预测、21 模型目标完成一次冻结评价。LT 所有时效均优于 P，Daily 静稳 +3/+6h 最优。CNN 主指标退化，两事件归为暴露先导。V65 仅提出新事件生产。

## 2026-11-28 V65 四训练事件数据生产

四次冷启动全部工程验收，97,920 步、140 卷、1,632 整点。冻结 132 滑窗、396 目标关联和 168 唯一场。仅 TRAIN。V66 训练另授权，验证测试仍未生产。

## 2026-11-28 V66 成对残差训练及验证封存

两臂各 200 次真实 CPU 更新，P-CNN 优于 P，LT-CNN 对 LT 的训练收益很小且不一致。VAL1/VAL2 均工程 PASS，12 目标封存。GFZ 回信已在 V55 登记，研究者补值协议待审。

## 2026-11-28 V67 独立验证与研究补值双初态

8 图及 72 个预测场、12 个冻结目标的六法评价完成。AI 附加价值尚未建立。2021 A-fill 两臂各 33,120 步事后验证，内部全状态及有限密度均 FAIL；有限密度因 475 km 末期趋势。V37、原始观测和 B 方案门禁保持。


## 2026-11-30 V68 保守残差与驱动敏感性

V68_PARTIAL_D4_OOF_AND_STRONG_VALIDATION。D4 可验收三折，因首折监督日志停滞，M2 使用安全零收缩。D5 五折及完整训练均通过 200 步，285 窗口、855 目标关联、330 唯一 DEN 场，TRAIN OOF 给出零收缩。VAL3 通过 9 方法、108 预测和 12 标签的隔离锁定评价。VAL4 在第 20,540 个已记录步之后 SIGSEGV，未重跑或读取其 DEN。静稳结果不足以选 AI，保留 LT 与 Daily。

B2/junsol 工程 PASS，33,120 步。2021-06-21 00Z 原生 DEN 相对 P95 0.02441%，内部 450/475 km 为 0.14454%/0.15296%，分别为 A1/A2 初态差的 28.4%/31.5%。保留研究者 A/B 补值不确定性和 2021/2022 历史 FAIL。V37、最终测试、ESA、ZG、Restart、DART 和真实轨道门禁继续。报告见 reports/THERMOSPHERE_CONSERVATIVE_RESIDUAL_AND_STRONG_EVENT_V68.md 及 reports/THERMOSPHERE_SUMMER_2021_DRIVER_SENSITIVITY_V68.md。


## 2026-11-30 V69 地方时输入对齐、故障复现与完整双因素实验

V69 五项授权实验均取得实际收据。VAL5/VAL6/B1 工程通过。六次 CPU CNN 各 200 步，12 方法、324 预测、27 目标完成冻结评价。对齐在两个事件 +1h 各降低约 1% log RMSE，均败于零参数阻尼趋势，底层退化超过门槛，候选未准入。最终测试保持锁定。调试复现于 2025-11-12 06:22Z 第 20,542 步在 rank 2/3 捕获 zpotm3d 第二层 NaN，上游 NaN 首发点未定位。原生产 ELF 不变。

2021 夏季四个组合按 79 时次对照。B 完整与有限密度双初态均 FAIL，475 km 末期正趋势仍在，组分 O1/O2/N2 仍有失败。A/B 交互对目标日密度远小于初态变化。原始 GFZ 缺测、V37、ESA、ZG、Restart、DART 和真实轨道门禁不变。见 reports/THERMOSPHERE_LOCAL_TIME_ALIGNED_RESIDUAL_V69.md、reports/THERMOSPHERE_VAL4_NUMERICAL_FAULT_DIAGNOSIS_V69.md、reports/THERMOSPHERE_SUMMER_2021_FACTORIAL_SENSITIVITY_V69.md。


## 2026-12-01 V70 地方时阻尼趋势与地理位势高度追踪

V70 完成两组生产、三个训练和锁定评分。VAL7/VAL8 分别验收 33,120/24,480 步，11 法、495 场和 45 个目标。TrendResidual +1h 相对冻结趋势在强扰动改善约 0.019%，静稳恶化 1.289%，两事件底部接口严重退化，候选未准入。VAL7 父目录权限修复只重做验收。VAL4 调试在第 20,542 步确认地理位势高度进入 `dynamo_inputs` 前已非有限，上游具体算术产生点待定位。

300 个截点均有完整 GFZ Kp / ap 24 小时历史桶，档案缺逐桶发布时间，标记 `RETROSPECTIVE_ONLY_AVAILABILITY_UNVERIFIED`。2021 夏季 FAIL、V37、ESA、外部 ZG、Restart、DART、Swarm 及真实轨道门禁保持。三份 V70 报告分别记录趋势残差、VAL4 和历史地磁特征证据。


## 2026-12-01 V71 VAL4 高度首次 NaN

唯一 DEBUG_ONLY 冷启动在原 06:22Z、步 20542 复现。rank 2/3 的 `addiag` 输入 TN/O1/O2/HE 已为 NaN，下边界仍有限；原高度累加语句在 k=1 写入首个非有限 Z(2)，早于故障 rank 本步极区和 halo 调用。前序 345 组真实 owner/ghost 交换后差为零，TN/组分更上游的首发语句尚未判定。生产 ELF 不变，无 DEN、训练或生产复跑。入口 reports/THERMOSPHERE_VAL4_FIRST_NAN_ROOT_CAUSE_V71.md。


## 2026-12-01 V72 VAL4 状态首次非有限值

完成唯一 DEBUG_ONLY 冷启动。20541 步、06:21Z、rank 2 (34,31,27) 的 `qji_tn` 已为 NaN，`dt.F:173` 将其传入总加热，保护在第 204 行后、故障点新 TN 写入及本步周期/槽位轮换前停止。345 组是 V71 的 Z 对照，V72 为 348 组 TN/组分实际通信对照，发送与接收差均 0；464 项轮换保持相同物理槽和值。已定位温度方程污染路径，四状态首次 NaN 写入以及 qji_tn 首发算术仍未观测。生产 ELF、V70/V71 和所有科研门禁保持。入口 reports/THERMOSPHERE_VAL4_INPUT_FIRST_NAN_V72.md。

## 2026-12-01 V73 VAL4 中性焦耳加热

完成唯一 DEBUG_ONLY 冷启动。20541 步、06:21Z、rank 2 的 (34,31,27) 进入 qjoule 前只有相邻接口 `lam1(28)` 已为 NaN。独立复算尺度高度、速度差及平方和有限，原第 168–170 行会将 NaN 写入 qji_tn，探针在实际写入前停止。上游生产语句定位至 `lamdas.F:358`，两中点输入及乘积未直接观察。生产对象与独立编译逐字节一致，生产 ELF、历史 V70–V72 及全部门禁保持。入口 reports/THERMOSPHERE_VAL4_QJOULE_FIRST_NAN_V73.md。

## 2026-12-02 V74 VAL4 中点拖曳系数上游

唯一 DEBUG_ONLY 冷启动在 20541 步、06:21Z、rank 2 (34,31,28) 捕获 NO⁺ 数密度 `nop` 在 `lamdas` 入口已为 NaN。前一步两个中点均为有限正值，乘积 3.5126174279044391e−14 s⁻²，开方正常。故障步停在中点公式前。已映射到同一步的 `elden.F:218–221` 生产赋值，内部首发运算待定。生产 ELF 与历史门禁保持。入口 reports/THERMOSPHERE_VAL4_LAMDA1TMP_FIRST_NAN_V74.md。

## 2026-12-02 V75 VAL4 电子密度求根与 NO⁺ 生产

唯一 DEBUG_ONLY 冷启动在 rank 2 (34,31,28)、20541 步、06:21Z 捕获 `elden.F:308` 的实平方根被开方数 −2.76058065737e−37，原运算前安全停止。第 28 层四个采样步的多项式系数全正、无正实根。20538 步 NO⁺ 和 O₂⁺ 已为有限负值，界面 29 的 N⁺、O₂⁺、N₂⁺ 生产率已负。求根直接失效机制已定位，最先写入负生产率的环节待查。生产 ELF 及历史门禁保持。入口 reports/THERMOSPHERE_VAL4_ELDEN_FIRST_NAN_V75.md。

## 2026-12-02 V76 VAL4 负离子生产率首发

从冷启动第 1 步连续取证至 20541。rank 2 (34,31) 界面 29 首次负 O₂⁺、N⁺、N₂⁺ 分别为第 1、352、354 步，均由 aurora.F:1118–1125 的正中点线性外推写出；qrj/qinite 未产生负率。两个界面 41,082 步位记录独立复算验证。V75 第 308 行故障复现，生产 ELF 和历史门禁保持。入口 reports/THERMOSPHERE_VAL4_ION_PRODUCTION_FIRST_NEGATIVE_V76.md。

## 2026-12-02 V77 VAL4 非负外推离线比较

V76 20,541 步冻结同态回放，B/C/D 各消除界面 29 的 N⁺/O₂⁺/N₂⁺ 负率 12,492/10,390/11,613 个，界面 28 逐点相同。D 的界面差扰动最小，C 无零增量但仍改变原正值。342 个整点原生 ZG 支持界面 28–29 部分柱，C 相对 A 的累计变化 +23.97/+8.57/+11.05%，全分钟柱积分不可计算。工程门槛已冻结，物理容差待依据；仅提名 C 为候选、D 为数值对照。0 次模型/MPI 启动，生产 ELF/源码保持。入口 reports/THERMOSPHERE_VAL4_BOUNDARY_COUNTERFACTUAL_V77.md。


## V115 初态准入与数值效率

2026-06-23 同机顺序完成 P0/P1 两条六小时传播。位置差 RMS 1.037 mm，最大 2.406 mm，通过数值门槛。完整耗时 448.380→390.754 s，下降 12.85%，低于 20% 目标，保留 15 s 设置。FAST MOD 参考点和框架仍阻塞，I0/I4 未执行。07-07 和 07-21 仅元数据预登记。正式前瞻保持 PAUSED_PENDING_EXTERNAL_EVIDENCE。入口见 reports/SWARM_INITIAL_EFFICIENCY_V115.md。

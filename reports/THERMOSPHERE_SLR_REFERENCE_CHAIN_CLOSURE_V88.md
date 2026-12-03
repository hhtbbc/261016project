# V88 Swarm-A 独立激光测距参考链闭合审查

**272 个正常点中，完整物理准入为 0。** 已确认交付 COM 0201 的实际输入文件名、ESA 四元数坐标变换约定，以及 16 个 CRD 会话的时钟类型和可追溯的公共时间参考。正式双程 O−C 未执行。 [V88 审计目录](../experiments/thermosphere_slr_reference_chain_v88/)

## 0201 处理链与独立性

两份实际交付 HDR 均列出对应日 GPSA_RO、MODA_SC、STRAATT 和 SC_ADYN **0402** 的精确文件名。MOD 是对应日的 SW_OPER_MODA_SC_1B 全日 0402 SP3，不是 0301 所引用的 0504。两份 COM 的 RDOD_AR_WGT 与对应的 RDOD_AR.inp 名称来自实际 SP3 注释。只确认配置名，缺其内容、实际外部资料版本以及 0402 原件、生成日期和 SHA。两个公开 ESA 目录的 12 个限定分页覆盖两日期，三类关键产品仅见 0601；这个结论限于所查目录和本地资产。0601 两日 STRAATT/SC_ADYN 的 HDR 生成于 2025 年 7 月，交付 COM 的 HDR 生成于 2022 年。没有取得可证明等价的正式版本映射。 [产品血缘表](../experiments/thermosphere_slr_reference_chain_v88/slr_input_product_version_traceability.csv) · [ESA COM 定义](https://swarm-disc.github.io/product-catalogue-tools/SW_SP3xCOM_2_.html)

SP3AVAL 第 8–9 页只标 Swarm-A POD，精确星历和交付文件的数值对应仍为 UNKNOWN。报告的测距图及公开 GNSS 输入清单无法排除 SLR、站点偏差或相关校准参与拟合或调参。需要处理方提供确切星历标识、观测使用清单及留出规则。 [独立性审查](../experiments/thermosphere_slr_reference_chain_v88/sp3acom_slr_independence_assessment.md)

## 历史系统参考点与框架

8 站都有历史 XYZ、速度和参考历元候选，**0/8** 站完成系统参考点验收。7090、7105、7110 有旧局部测量的偏心向量，可优先补证。另 5 站仍缺数值偏心量或明确零向量/同点证明。Herstmonceux、Katzively、Simeiz 日志记录了轴交点描述；Potsdam 日志另有双站收发几何及局部标志。描述和 DOMES 对应尚不能证明 SINEX 参考点、局部测量点、望远镜轴交点与 CRD 延迟校准点在目标日期重合。CDDIS 的确切历史偏心文件入口转向登录；EDC 探测路径未返回产品。San Fernando 继续使用 2022 对应的 DOMES 13402S007 候选，禁止套用 2024 更换后轴点。

独立复核 18 行历元传播候选。对于 SLRF2020 的 9 行，按 Altamimi 等表 6 作全球 ITRF2020→ITRF2014 候选映射，显式应用历元平移、比例及速度项，位置变化约 1.55–5.64 mm。该变化只展示框架映射量级。IGb14 通过 IGS14 对齐 ITRF2014；局部站点解与时间相关位移仍须独立验收。Monument Peak 的 2019 后坐标解段及已有 PSD 记录应分开处理。冻存 IERS-B 覆盖两日，尚未应用站点潮汐、负荷、局部系统偏心或计算最终 IGb14 SRP。 [测站准入表](../experiments/thermosphere_slr_reference_chain_v88/station_system_reference_point_admission_v88.csv) · [ITRF 全球映射](https://doi.org/10.1007/s00190-023-01738-w) · [IGb14 对齐](https://lists.igs.org/pipermail/igsmail/2020/007917.html)

## 时间、姿态与光学

CRD v1 H2 的 3、4、7 分别是 UTC(USNO)、UTC(GPS)、UTC(BIPM)。16 会话依次为 11、4、1 个，覆盖 165、105、2 点。UTC(GPS) 是 GPS 播发的 UTC 预测参考，和 SP3 的 GPS 时间标签需分别处理。Circular T 402/414 第 1 节给出 USNO 实验室的相邻五日 UTC 差与 1.5 ns 合成不确定度。将该表在会话中点作线性插值所得约为 2021 的 −1.57 至 −1.54 ns，2022 的 −0.28 至 −0.24 ns，仅作实验室参考。第 4 节报告两日播发参考差 +1.1/+1.7 ns。它们均未证明对应接收机、授时链、硬件历元延迟及钟偏在站端的实际误差。西班牙 7824 的 UTC(BIPM) 代码也缺本地实现链证据。16 个会话的实际钟偏和端到端不确定度仍未知，没有应用零值或参考值。 [CRD v1.01](https://ilrs.gsfc.nasa.gov/docs/crd_v1.01.pdf) · [BIPM 402](https://webtai.bipm.org/ftp/pub/tai/Circular-T/cirt/cirt.402) · [BIPM 414](https://webtai.bipm.org/ftp/pub/tai/Circular-T/cirt/cirt.414) · [会话时间审计](../experiments/thermosphere_slr_reference_chain_v88/crd_time_realization_audit.csv)

ESA 算法 6.15 附录 B 明确四元数矢量在前、q4 标量在后，坐标变换是 q 共轭在左乘的被动约定。用附录的 30° 矢量例独立验算方向。产品定义 5.27 和 0601 CDF 给出 S/C→ITRF，附录 C 给出 S/C 的一般原点和轴。2022 有 53 点接触 CHU2 缺测或受亮体遮挡标记，另有 PPS 状态异常对应点。Maneuver_Id 4 在所获定义中未查明具体事件和适用时间。精确 ITRF 实现、0402/0601 共原点以及 0601 CoG 与交付 COM、LRA 测量标记的一致性仍未证实。没有对真实数据执行 SLERP 或以 0601 重建质心几何。 [ESA 算法附录 B/C](https://earth.esa.int/eogateway/documents/20142/37627/swarm-level-1b-processor-algorithms.pdf) · [四元数审查](../experiments/thermosphere_slr_reference_chain_v88/attitude_quaternion_semantics_v88.csv)

逐会话绑定 C0–C3 配置，识别 MCP-PMT、SPAD、PMT、CSPAD 等不同系统，记录波长、激光脉冲、探测器输出和定时器。Simeiz 缺 C1–C3。未找到适用于实际测站、观测日及系统的 Swarm-A 光学目标修正。名义 LRA 向量与探测器表现研究只提供几何和模型背景，未移用其他卫星修正。 [ILRS Swarm 光学阵列](https://ilrs.gsfc.nasa.gov/missions/satellite_missions/current_missions/swmb_reflector.html) · [逐会话光学配置](../experiments/thermosphere_slr_reference_chain_v88/swarm_lra_station_optical_correction_v88.csv)

## 气象与逐点准入

2021 的 28 点全部在记录舍入精度内同历元；2022 为 164 点同历元、61 点仅有双侧包围、19 点无包围。61 点的包围跨度分别约 354 s（Herstmonceux）、370 s（Katzively）和 1509 s（San Fernando），仍需确认代表性和传感器校准。Simeiz 的 19 个无包围点不能静默补齐。日志中的设备、标称记录频率及传感器至 SRP 高差仅作候选，未假定设备在观测时实际工作或已归算压力。未给出无物理依据的插值截断和对流层延迟。 [气象准入](../experiments/thermosphere_slr_reference_chain_v88/weather_temporal_admissibility_v88.csv)

**两年正式 O−C 均为 0，未达到 READY_FOR_V89_RANGE_VALIDATION。** COM 仍为条件性参考，V37、ZG 和正式密度预测门禁保持，V83 冻结，密度封存。优先请 ESA/TU Delft 确认处理输入、姿态版本与 SLR 留出；请 ILRS/站方闭合历史 SRP、时钟及光学标定。三站偏心候选可优先推进，但目前没有任何站具备完整测距准入。两份咨询草稿未发出。 [逐点准入表](../experiments/thermosphere_slr_reference_chain_v88/slr_point_level_admission_v88.csv) · [人工咨询包](../experiments/thermosphere_slr_reference_chain_v88/V88_OFFICIAL_TECHNICAL_REQUEST_PACKAGE.md)

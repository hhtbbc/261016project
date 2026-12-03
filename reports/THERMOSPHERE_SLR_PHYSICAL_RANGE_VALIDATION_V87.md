# V87 Swarm-A 双程激光测距物理准入

**本轮未准入正式 O−C。** 两个日期的原始 CRD v1 数据可解码为具有明确单位和事件定义的观测量。为交付 SP3ACOM 0201 预报同定义测距，还缺历史系统参考点、可追溯的姿态/反射器物理配置和目标特征校准。没有以拟合偏差或简化距离代替这些资料。 [审计产物](../experiments/thermosphere_slr_physical_range_v87/)

## 原始测距、气象与野值规则

独立检查 2021 年 6 会话 28 点、2022 年 10 会话 244 点。16 会话均为双程，事件 2 表示地面发射。H4 的第一个数字是发布号，2022 HERL 会话为 1。全部气象、CoM、接收振幅旗均 0，测站系统延迟应用旗均 1，质量警示均 0。CRD 11 的双程 TOF 单位为秒；乘光速再除以 2 得单程等效观测距离。记录 40 的校准值不能再次从已改正观测里扣除。同步日期、原始时间/TOF、系统 ID、光学波长、正常点窗口和单发数及散布均已逐点保存于本地。公开清单只发布字段说明、会话质量和派生插值差。 [CRD v1.01](https://ilrs.gsfc.nasa.gov/docs/crd_v1.01.pdf) · [字段审计](../experiments/thermosphere_slr_physical_range_v87/crd_v1_field_and_correction_audit.csv)

每会话均有记录 20。按 0.51 ms 的打印舍入匹配窗或双侧时间包围规则，2021 为 **28/28**，2022 为 **225/244**。后者的 19 个未包围点均在 Simeiz，唯一气象记录距最远观测约 167.40 s，且该会话没有 C1/C2/C3。San Fernando 虽有双侧包围，但最大最近点间隔为 633.52 s，仍须验证该间隔的气象代表性。C0 波长范围 532.00–532.20 nm。Mendes–Pavlis 光学天顶延迟配 FCULa 可作为候选，正式修正还须验证传感器和测站高程、双腿仰角、时间支持及误差传播。当前未计算正式对流层延迟。 [气象审查](../experiments/thermosphere_slr_physical_range_v87/station_meteorology_readiness.csv) · [天顶延迟](https://doi.org/10.1029/2004GL020308) · [映射函数](https://doi.org/10.1029/2001GL014394)

## 历史测站与参考点

取得 IERS/IGN ITRF2014 ILRS TRF、断点和 PSD 文件，ILRS SLRF2020 与数据处理清单，以及 8 份 EDC 站点日志。**8/8** 站找到可追溯的参考历元 XYZ/V 候选，分别保留 ITRF2014 与 SLRF2020 候选、解段、参考历元和形式误差，以及未含 PSD、负荷与系统偏心的目标日 00Z 线性外推。尚未验收观测时刻的系统参考点。Greenbelt、Monument Peak、Potsdam 在两套资料中的适用解段不同，San Fernando 的 2022 点位为历史 13402S007，2024 更换站点不能向前套用。Yarragadee、Greenbelt、Monument Peak 找到三份历史北/东/上偏心量候选，另五站日志对应栏无数值。CDDIS 官方偏心档与 SLRF2014 扩展文件访问探针返回认证重定向，未使用账号。

IGb14 与 ITRF2014 同族并经 IGS 对齐。站解仍须根据自身参考历元、测站断点和 PSD 传播，与适用的外部框架和 EOP 一致转换，再处理系统偏心及站点加载位移。2020 框架坐标及现代站点也不能直接代入 2021/2022。ILRS 数据清单的其他卫星偏差及排除项未转用于 Swarm-A，当前未建立这八站适用的 Swarm-A 全部排除条件。 [站点资料](https://ilrs.gsfc.nasa.gov/network/site_information/) · [IGb14 定义](https://lists.igs.org/pipermail/igsmail/2020/007917.html) · [坐标清单](../experiments/thermosphere_slr_physical_range_v87/station_historical_coordinate_inventory.csv)

## 姿态、反射器与报告血缘

两个目标日的 STRAATT 和 SC_ADYN **0601** 共四份 ZIP 通过目录、字节、CRC 和成员 SHA 核验。四个产品分别有 86,400 条，全部 272 个 UTC 发射历元均有相邻有限支撑。姿态列描述 S/C→ITRF，ESA 5.27 §6.12 明确 UTC。尚未获得发布方可用于运行的四元数组顺序、转动约定及精确 ITRF 实现的成套证明，因此未旋转向量。原始质量标记保留：2021 的 28 点没有非零姿态支撑标记；2022 有 53 点涉及非零 Flags_q，两日的支撑记录出现 Maneuver_Id 4，2022 的 SC_ADYN 有 1 点对应含 Flags_Platform 16 的支撑。没有用姿态标记或编号单独判定机动改正有效。SC_ADYN 的 CoG 三轴米值有实物来源，2021 支撑范围 X −1.959 至 −1.958，2022 为 −1.966；两日 Y 0.001、Z −0.334。标称 LRA 相位中心为 [−2.420, 0.520, −0.031] m。正式应用仍须证实产品原点、轴和 CoM/CoG 登记一致并处理探测器、离轴角及测距系统相关光学响应。ILRS 链接的站相关 CoM 表未列 Swarm；原始文献给出探测器依赖性，没有移用其他卫星的补偿。 [ESA 产品定义](https://earth.esa.int/eogateway/documents/20142/37627/swarm-level-1b-product-definition-specification.pdf) · [反射器](https://ilrs.gsfc.nasa.gov/missions/satellite_missions/current_missions/swmb_reflector.html) · [探测器研究](https://www.sciencedirect.com/science/article/pii/S0263224121007399)

0201 COM 引用 0402，不能用 0601 冒充原处理版本。0504 仍是 0301 的处理参考，其输出点尚未验证。交付 COM 的注释是 RDOD_AR_WGT、日期对应 RDOD_AR.inp。SP3AVAL 第 6–7 页列不同轨道名，第 8–9 页只写 Swarm-A POD；站号和正常点时间簇在图示分辨率内相符，无法证实逐点使用、留出或数值轨道身份。未找到可用于数值比对的精确内部文件。咨询草稿已补充，未发送。 [对应表](../experiments/thermosphere_slr_physical_range_v87/sp3aval_exact_ephemeris_traceability.csv)

## 时间插值与门禁

在实际发射历元比较两端 P/V Hermite 和六点位置五次多项式及其导数，未重跑 V86 留点。所有点有双侧 10 s 包围及中心六点支持。两年位置差中位数/最大值分别为 **0.116/0.293 mm** 与 **0.166/0.297 mm**；速度差最大值 **0.089/0.088 mm/s**。这是同一轨道在发射时刻的内部方法差异，正式双程模型须求反射时刻并重新插值，现有结果不能约束真实轨道误差上界。 [逐点差异](../experiments/thermosphere_slr_physical_range_v87/slr_transmit_interpolation_sensitivity.csv) · [测距设计](../experiments/thermosphere_slr_physical_range_v87/slr_range_equation_and_units.md)

两日期有效 **O−C 均为 0**。COM 为条件性参考，V37 保持 BLOCKED，V83 冻结，密度封存。ZG 缺外部零面、严格纬度与垂向约定及独立 UTC/XYZ–ZG 控制点，已验收数为 0；V2.2 仍待人工审阅和发送。本轮未读取密度、积分、传播、拟合或正式评分。

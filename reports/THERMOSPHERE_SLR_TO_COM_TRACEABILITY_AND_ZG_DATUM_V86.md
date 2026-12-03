# V86 Swarm-A 独立测距可追溯性、ZG 基准及轨道时间插值

本轮取得两个目标日的原始正常点，完成轨道留点测试。交付 COM 的测距复算与 ZG 外部登记仍有独立阻碍。密度标签保持封存。 [审计产物](../experiments/thermosphere_slr_zg_reference_v86/)

## A. SP3AVAL 的外部测距证据

逐页重看两份 V85 原始 PDF。第 6 页是轨道解之间的对照，2021 对照 RDOD_24hr.sp3k 与 RDOD.sp3，2022 对照 RDOD_24hr.sp3k 与 RDOD_24hr.sp3。第 7 页是前一日 RDOD.sp3 与 lap2.sp3 的邻弧重叠。第 8 和 9 页的 SLR 图只标 Swarm-A POD，未列明实际用于计算的星历文件。图的残差坐标为 cm，逐站图注另以 mm 给出。第 8 页图注为 −0.2 ± 0.2 cm 和 −0.5 ± 2.8 cm，符号的 O−C/C−O 定义、± 统计量、观测筛选、误差权重及是否参与拟合均为 UNKNOWN。

GPS/POD 拟合之外的 SLR 观测可以提供独立测距证据，前提是观测和相应偏差约束未用于拟合或调参。公开产品方法把 SLR 用于轨道验证，不能据此确认这两个报告的具体留出身份。日间的测站与弧覆盖不同，只能描述比较，无法据此给出可跨年直接比较的轨道精度。COM 头部的 TU Delft RDOD 处理线索与报告同族，但两日 COM/VAL 的共同输入都只证明处理关系。第 8–9 页对应的内部轨道及其与交付 0201 的确切关系保持 UNKNOWN。0504 所用 NAPEOS 输出点仍待证，COM 0201 的 CoM 定义明确，输入 MOD 0402；DNSAPOD 0301 引用 MOD 0504。 [逐页审计](../experiments/thermosphere_slr_zg_reference_v86/slr_report_traceability.csv) · [TU Delft SLR 验证](https://repository.tudelft.nl/record/uuid%3A38943d23-e0c0-4b8e-8c01-d27278ee6cfb)

## B. 原始 SLR 观测与交付 COM 复算准入

ILRS 对照给出 Swarm-A 的 ILRS ID 1306702、SIC 8007、NORAD 39452 和 SP3 L47。NASA 分发访问探针转向 Earthdata 登录，公共 EDC 可直接访问。从 CRD v1 路径取得两份精确目标日 granule，总计 **56,073 字节**。两个目录尺寸均与实收一致，实物 H1 声明 CRD 1。两份原始字节均完全由对应目标站会话构成，本地保留的会话文件与完整响应 SHA 相同。CRD v2 目录未提供这两个目标日的精确归档条目，符合该时期尚处于 v1→v2 过渡。未获取全速率、整月或其他日期数据。 [ILRS 卫星对照](https://ilrs.gsfc.nasa.gov/missions/correspondence_table.html) · [CRD 版本](https://ilrs.gsfc.nasa.gov/data_and_products/formats/crd.html) · [收据](../experiments/thermosphere_slr_zg_reference_v86/slr_raw_data_receipts.json)

2021 年 7090 站有 **6 个归档会话、28 个正常点**，发射 UTC 约 09:53–09:56、21:17–21:21。2022 年有 **8 站、10 个会话、244 个正常点**，约 00:53 至 22:05 UTC。会话与物理过境需区分。站号及系统编号与第 9 页一致，归档点集与报告筛选所用点集的逐条对应未确认。正常点均为事件 2，时间表示地面发射时刻，H4 标记双程、站内延迟已改正、未做大气折射及 CoM 校正，质量警示字段为 0。C0、气象、校准和会话统计记录已编目。归档标志是原文件自报。 [站点目录](https://ilrs.gsfc.nasa.gov/network/stations/active/index.html) · [CRD v1 规范](https://ilrs.gsfc.nasa.gov/docs/crd_v1.01.pdf)

**交付 COM 的独立测距复算未执行。** 已找到 ILRS 站坐标、速度和偏心改正的权威目录，以及 Swarm 反射器的公开名义相位中心。还需验收各会话系统参考点的坐标/速度、参考历元和偏心量，匹配同日姿态、质心到反射器偏移及光学响应，核对大气延迟和站点偏差，冻结站点位移和 EOP/潮汐。计算须从发射事件求解双程光行时，采用一致框架计及地球旋转与相对论项，避免重复应用 CRD 已处理的延迟。当前残差样本数为 0，COM 维持 CONDITIONAL_COM_REFERENCE。 [ILRS 站位置与偏心](https://ilrs.gsfc.nasa.gov/network/site_information/) · [反射器定义](https://ilrs.gsfc.nasa.gov/missions/satellite_missions/current_missions/swmc_reflector.html)

## C. TIE-GCM 2.0 外部 ZG

定向复查官方 2.0 定义、V85 本地 NetCDF 头和已锁定高度源码。Zp 是无量纲压力坐标，Z 是固定重力约定的位势高度，ZG 用变重力逐层积分，ZGMID 是中点几何高度。项目 DEN/ZG 在 ilev。底部 ZG 继承 Z 与由背景和潮汐决定的 z_lbc，默认 zbound 是背景项。地理网格规定东经与纬度中心，getapex 给出磁映射接口约定；这些证据未确定动力网格严格大地纬度、外部垂向和零面。没有找到权威可验的 ITRS→原生坐标变换。官方后处理与已发表沿轨插值案例未给出独立的 XYZ 与原生 ZG 配对及误差。**已验收独立控制点 0，EXTERNAL_DATUM_UNVERIFIED。** [NCAR 2.0 网格](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/grid.html) · [NCAR 高度约定](https://download.hao.ucar.edu/pub/stans/tgcm/ZCoordinates.pdf) · [沿轨论文](https://doi.org/10.1029/2017JA025118)

V2.2 英文咨询正文、证据对照、最小脱敏附件及人工发送清单已准备。官方旧 HTML 仍描述受审邮件列表，Mailman 探针返回 HTTP 403，现行投递方式须人工确认。ESA/TU Delft 和 NCAR 草稿均未发送。 [V2.2](../docs/TIEGCM_ZG_EXTERNAL_REGISTRATION_REQUEST_V2_2.md)

## D. 时间插值与误差

用冻结时间表转换两份 0201。两日各 2,880 个标称 UTC 30 秒目标均有 10 秒轨道包围点，目标相对左点延迟 8 秒，精确共同历元仍为 0。比较线性 P/V、端点 P/V 三次 Hermite、位置三次和五次局部多项式。以同一轨道解内原生点留出，验证 20 秒中点及 30 秒间隔 1/3、2/3，相同指标分边界与内部。20 秒中点整日三维位置 RMS，Hermite 为 4.60 / 4.50 mm，五次多项式为 0.120 / 0.139 mm；Hermite 速度 RMS 约 5.4 µm/s，两年相近。30 秒留点 Hermite 位置 RMS 为 18.39 / 18.00 mm，速度约 1.84 / 1.80 mm/s。原生点源自同一轨道，测试仅衡量内部重建；实际 10 秒间隔相位 0.8 的分数历元缺少真值，方法及容差未正式准入。本轮未传播轨道或作空间配准。 [预登记](../experiments/thermosphere_slr_zg_reference_v86/time_interpolation_preregistration.md) · [完整指标](../experiments/thermosphere_slr_zg_reference_v86/interpolation_holdout_validation.csv)

V37 仍 BLOCKED，V83 协议冻结，2022 单年仅设计，2021 Fobs 两处缺测，DNSAACC 未准入。正式密度预测仍需独立观测质量和共同误差审查、驱动与预热科学验收、外部 ZG 和授权。真实轨道对照另需对应的独立 COM 测距证据、冻结时标和框架、历史 TLE 可用性、真实气动与机动参数、共用受力和数值收敛。

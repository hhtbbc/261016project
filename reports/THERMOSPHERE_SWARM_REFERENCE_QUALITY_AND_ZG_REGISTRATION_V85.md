# V85 Swarm-A 参考质量及 ZG 外部登记

通过 ESA 公共分发接口重新核对并获取六份指定文件，共 **1,921,086 字节**。HTTP 200、签发目录字节、ZIP CRC、路径安全、实物 HDR 和各成员 SHA 均通过。SHA 是本地交付收据，未取得发布方签名。原始 ZIP 和解压文件分别保留在项目内，Git 仅保存审计证据。 [文件清单](../experiments/thermosphere_swarm_reference_quality_v85/target_asset_manifest.csv) · [ESA 分发目录](https://swarm-diss.eo.esa.int/)

## 两日质心轨道与质量诊断

| 指标 | 2021-06-21 | 2022-06-21 |
|---|---|---|
| 实物和参考点 | SP3-d/V、0201、Swarm-A L47，HDR 明示 CoM | 同规格 |
| 框架、时间与覆盖 | IGb14、GPS、10 s；8,640 个位置和速度；GPS 00:00:00–23:59:50 | 同规格 |
| UTC 实际覆盖 | 前日 23:59:42 至当日 23:59:32 | 同规格 |
| 缺失 / 重复 / 断点 | 0 / 0 / 0 | 0 / 0 / 0 |
| GPS 伪距、载波相位拟合（页 2 的 ± 项） | 0.76 m、5.4 mm | 0.78 m、5.9 mm |
| 轨道解对照 R/T/N（页 6 的 ± 项） | 11 / 4 / 4 mm | 16 / 7 / 4 mm |
| 邻弧重叠对照 R/T/N（页 7 的 ± 项） | 0.8 / 1.0 / 1.7 mm | 0.4 / 0.2 / 0.9 mm |
| SLR 残差（页 8 图注） | −0.2 ± 0.2 cm | −0.5 ± 2.8 cm |
| 页 9 有图的站点 | 1（Yarragadee） | 8 |
| 独立速度质量 | UNAVAILABLE | UNAVAILABLE |
| 准入 | 完整性通过，条件性质心参考 | 完整性通过，条件性质心参考 |

同日同版 SP3AVAL 覆盖 Swarm-A 的约化动力学和运动学轨道方案，其 HDR 与 COM 的四项输入名称一致。VAL 的 HDR 没有列出交付 COM 的精确输出文件名；两年份页 6 所列参照轨道文件也不同。2022 页 6 在 GPS 约 05 时的局部差别较大，SLR 在约 19 时出现明显散布。SLR 属于与 GPS 测量不同的外部测距证据，受测距方向、站点、过境和统计筛选限制；当日报告未明确逐条观测完全留出或与交付 COM 文件哈希的对应。日间数值可作报告层面的描述比较，不能据此推断全日三维精度或速度误差。GPS 事后拟合与重叠对照反映内部一致性。图注按原印 ± 项抄录，未将其重定义为 RMS。 [质量汇总](../experiments/thermosphere_swarm_reference_quality_v85/sp3aval_0201_quality_summary.csv) · [逐站图注](../experiments/thermosphere_swarm_reference_quality_v85/sp3aval_slr_station_summary.csv) · [IGS 框架](https://igs.org/wg/reference-frame/) · [TU Delft 对 Swarm SLR 验证的说明](https://research.tudelft.nl/en/publications/impact-of-gps-receiver-tracking-loop-modifications-on-precise-swa/)

两份 COM 均可在同版、同框架、同时标、同采样的层面比较。COM 的 GPS 10 s 网格转为 UTC 后，与 0301 的 UTC 30 s 网格精确重合历元均为 **0**。这与 V83 的 0504 对 0301 各日 2,880 个精确交集并存。未来 COM 沿轨对照须冻结插值及边缘规则、参考点和框架变换，独立验算误差后才可使用，本轮未作配准或传播。

## 密度产品质量和 0504 血缘

两份 DNSAVAL 0301 的 HDR 分别明确指向当日 DNSAPOD 0301 和 ACCAPOD 0401，覆盖 UTC 00:00:00–23:59:30。PDF 均是一页含轨均密度曲线的产品报告。只核验结构、标签、单位和参考类型，暂停密度曲线及任何可恢复时间序列的读取和数字化。图例中是 POD 与 NRLMSISE-00 的轨均对照，以及 POD 与模型气动加速度。它提供处理链路和模型对照证据，未确立独立密度准确度、分纬度高度误差、逐点质量或辐射压力误差界。DNSAPOD 的 CDF 数组保持封存。

Swarm-A 的 Entire_mission_data 两个相关目录均越过两目标日，DNSAACC/TDAAVAL 均无目标命中。公开 ACC/AE 目录只列 Sat_C；Sat_A CAL 目录不证明存在两个目标日的 AE 或 DNSAACC 发布版。本轮未下载 ACC 产品，第二条密度估计路径尚未准入。

0504 的 SP3 头注再次核对为 NAPEOS BAHN、IGS08、PCV IGS08_1663、OL/AL:FES2004、ORB:CoN、CLK:CoN，EEF 标记 VALID_PRODUCT。IGS08 与 ITRF2008 对齐，框架参考历元 2005.0。ESA 算法 6.15 第 8.2 节描述其通用相位中心、姿态处理及潮汐/地球定向计算；实物头注与通用文档不足以明确该批次 PCO/PCV、宏模型、潮汐/EOP 全套配置及最终轨道参考点。**OUTPUT_POINT_UNVERIFIED**。0301 指向 MOD 0504，但平滑、插值及参考点修正规则仍待证。新的 COM 0201 HDR 明列 MOD **0402**，与 DNSAPOD 的 0504 血缘应分别保存。ESA 回复的交付叙述保留 USER_RELAYED。 [ESA 算法 §8.2](https://earth.esa.int/eogateway/documents/20142/37627/swarm-level-1b-processor-algorithms.pdf) · [V83 血缘证据](../experiments/thermosphere_esa_0504_sp3_mainline_v83/product_lineage_independence.md)

## ZG 登记与正式门禁

新增格式化证据矩阵，并复查本地源码及真实 NetCDF 的变量头。Zp 是对数压力，Z 是常重力位势高度。calczg 以随配置和潮汐等变化的下边界作为 ZG 起点，再按温度、组分及经验变重力逐层积分。ZG、Z 与本版本的 DEN 在 ilev，实物中高度为 cm、密度为 g/cm³。ZGMID 为中点诊断，所查实物没有输出该变量。模型地理网格定义了东经和纬度中心，磁映射接口使用地理纬度约定，仍缺动力网格到外部地固的严格参考面和垂向定义。默认 zbound、轨道质心和 SLR 均不能独立给出 ZG 零点。已验收外部控制点仍为 **0**，保留 **EXTERNAL_DATUM_UNVERIFIED**。 [NCAR 高度定义](https://download.hao.ucar.edu/pub/stans/tgcm/ZCoordinates.pdf) · [网格](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/grid.html) · [诊断](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/diags.html) · [控制点验收方案](../experiments/thermosphere_swarm_reference_quality_v85/zg_external_control_point_acceptance_plan.md)

2021 Fobs 仍 99/101，05-09 和 06-16 20 UTC 未见正式修订；2022 Fobs 101/101、Kp 168/168，因此可设计封存条件下的单年工程探索，本轮为 DESIGN_ONLY。正式 V37 双年份验证继续 BLOCKED，V83 +1/+3/+6h 协议未改。剩余门槛包括独立密度参考质量和相关误差、2021 驱动、ZG 外部登记、初态与预热科学验收及正式授权。真实轨道比较还须校核参考轨道、不同时标/框架、历史 TLE 可用时间、同一质心初态与验证窗口、真实质量/面积/Cd/姿态/推力和统一受力及数值收敛。先闭合密度验证和高度登记，再开展正式预测、真实轨道三路线比较，其后才推进 FourCastDEN。两份咨询草稿的补充均未发送。

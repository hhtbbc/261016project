# V118 Swarm-A 机动证据与轨道参考血缘

## 官方事件证据和编码

目标是 STRAATT 0602 的 CDF 全局处理元数据明确引用的 SW_OPER_AUXAORBMAN_20140115T115151_20260731T060336_0732。ESA DISS 的 Swarm 根、Level1b、Entire_mission_data 和 Latest_baselines 清单均 HTTP 200，HIGHWAY Native STAC 目录也返回 HTTP 200。查过的公开清单没有匹配的 AUXAORBMAN 产品项，无法证实权限限制、内部归档路径、文件格式或实际覆盖。没有猜测下载地址，没有替用其他版本。ESOC 任务门户提供任务运行背景，ILRS 公开导航页指向 Swarm 姿态历史入口，均未取得本次事件的正式记录。

现有 ESA/DTU Level 1B 定义 SW-RS-DSC-SY-0007 Issue 5.27，第 28、35、59 页有机动标识语义及 AD05 引用。AD05 指向 SW.IF.EAD.GS.00017《Swarm Level 0 Products》。该定义证实 Maneuver_Id 是当前机动标识码，**0602 的值 2 在 0732 中对应何种事件、状态或具体编码仍未知**。AD05 对应版本、0732 原件和机动执行日志均未取得。保留全部原码，事件号、类型、指令与执行区间、推进器编号和净冲量为 UNKNOWN。未发送询证稿。

[ESA Swarm 任务运行门户](https://esoc.esa.int/content/swarm) · [ILRS 机动及姿态入口](https://ilrs.gsfc.nasa.gov/data_and_products/predictions/maneuver.html) · [官方目录与 SHA256](../experiments/swarm_maneuver_evidence_v118/acquisition.json) · [事件询证稿](SWARM_MANEUVER_EVENT_V118_ESOC_QUERY_DRAFT.md)

## 平台产品时间线

SC_ADYN 与 STRAATT 原 ZIP CRC、CDF SHA256、版本及记录时间复核通过。两个文件均有 86,400 条 UTC CDF_EPOCH 记录，分析窗为 00:00:00–06:00:02 UTC，严格排除 t0。SC_ADYN 的亚秒时间和 STRAATT 的整秒时间分别保存。就近配对限制为半秒，并要求双方均早于 t0。共配对 21,601 行，实际时差 0.240–0.244 s。

| UTC 观测时段 | 记录 | 结果 |
|---|---|---|
| 01:50:04.757–01:50:37.756 | SC_ADYN dt_thr | 32 条非零 |
| 03:22:32.757–03:23:00.757 | SC_ADYN dt_thr | 29 条非零 |
| 03:49:19–06:15:14 | STRAATT 原码 2 | 全天连续段 8,756 条，起点前 7,843 条 |
| 03:50:12.756–03:50:49.756、03:55:24.757–03:56:09.756 | SC_ADYN dt_thr | 分别 38 和 46 条非零 |
| 04:00:05.757–06:00:01.757 | SC_ADYN dt_thr | 此显示分组 6,861 条非零，截于起点前 |
| 04:20:02.756–05:52:54.757 | SC_ADYN f_thr | 5,573 条非零名义合成力 |
| 05:59:11.756–06:00:01.757 | SC_ADYN f_thr | 4 条非零名义合成力 |

起点前 dt_thr 和 f_thr 分别有 7,006、5,577 条非零行。能够与起点前 STRAATT 配对的 5,576 条非零 f_thr 记录全部对应原码 2，另 1 条的最近 STRAATT 样本恰好是 t0，排除。上述分组描述的是观测行，最长 120 秒无活动间隔用于显示分组，未推断实际事件数或执行长度。

dt_thr 是各通道开启时间，单位秒。f_thr 是激活推进器的名义合成力分量，单位 mN。实际冲量是实际作用力对执行时间积分，需要经标定的力和方向、实际执行区间及可用姿态。原始四元数和质量字段可核查，起点前产品 m_SC 为 380.843–382.154 kg。质量取值和姿态不能补足实际推力、三轴参考系与标定缺口。本轮没有力积分或 Δv 数值估计。

[时间对齐收据](../experiments/swarm_maneuver_evidence_v118/telemetry_alignment.json) · [观测时段](../results/swarm_maneuver_evidence_v118/telemetry_segments.csv) · [事件对应表](../experiments/swarm_maneuver_evidence_v118/event_correspondence.csv)

## SP3KIN、SP3COM 和 SP3VAL

从 ESA DISS 的确切 Sat_A 目录各获取一份 0203。KIN ZIP 4,899,272 字节，VAL ZIP 451,490 字节，HTTP 200，原件及成员 SHA256、CRC 均在收据。COM 是减动力学质心位置和速度解，KIN 是运动学质心位置解。两者实物均为 L47、GPS、IGc20。KIN 有 84,503 个位置历元，无 V 记录；时间间隔字段为 0，实际多数间隔 1 秒，存在缺口。采用冻结 GPS–UTC 18 秒关系进行整秒精确交集，不填补 1,897 个缺失秒位。分析窗内 2,100/2,161 个 COM 历元配对，三维差 RMS **2.41 cm**。主要名义推力时段前、时段内、结束到 t0 的 RMS 分别为 **1.28、4.19、2.41 cm**，对应样本数 1,521、536、43。

| UTC | COM–KIN 三维差 | KIN−COM 沿轨差 | 原 TLE−KIN 沿轨差（COM 基底） |
|---|---:|---:|---:|
| 04:20:02 | 2.43 cm | +2.14 cm | +439.54 m |
| 05:00:02 | 2.56 cm | −1.30 cm | +1,270.33 m |
| 05:30:02 | 8.27 cm | +1.72 cm | +6,009.30 m |
| 06:00:02 | 2.79 cm | +0.77 cm | +13,806.58 m |

同一冻结 TLE 对两个估计器显示相同的轨道相位分离。COM 和 KIN 的厘米差远小于 TLE 的公里级变化。两轨的 HDR 及 VAL HDR 同列 GPSA_RO、OPER MODA_SC、SC_ADYN 和 STRAATT 0602 四个完整输入名。KIN 提供不同估计方式的交叉检查，保留 PARTIALLY_INDEPENDENT，不能消除共同观测和辅助数据带来的误差相关。

VAL 原始 PDF 九页。第 6 页全日轨道差图标注 R/A/C 为 0.001±0.013、0.000±0.007、0.000±0.006 m。第 8 页 SLR 残差标注 **−14.6±11.9 mm**，第 9 页 Irkutsk 为 **−21.1±7.5 mm**、Monument Peak 为 **+0.7±3.0 mm**。图中激光测距观测组约在 01 和 15 GPS 小时附近，主要推力时窗未见覆盖。SLR 是单独的测距观测，报告是质量评估，未形成覆盖机动时段的独立绝对轨道。未把图中 ± 数值重新定义为 RMS，也未从散点近似还原逐条观测。第 2 页经验加速度图有接近活动时段的阴影，图中未注释为特定机动或给出精确执行边界。

[ESA KIN 产品目录](https://ds.highway.esa.int/stac/native/collections/SW_SP3xKIN_2_) · [ESA COM 产品定义](https://swarm-disc.github.io/product-catalogue-tools/SW_SP3xCOM_2_.html) · [精确历元指标](../results/swarm_maneuver_evidence_v118/orbit_anchor_comparison.csv) · [质量图页号与读录](../experiments/swarm_maneuver_evidence_v118/sp3val_review.json) · [九产品血缘矩阵](../experiments/swarm_maneuver_evidence_v118/orbit_reference_lineage.csv)

## 技术决策

已确认的是起点前存在产品记录的推力活动、原 TLE 相位分离，以及两种 POD 估计器对这段变化的一致显示。最有证据的解释是冻结 TLE 未反映起点前的轨道变化。正式事件语义、执行状态、因果定量贡献和实际冲量仍未解决。若轨道平均运动改变，原 TLE 按旧相位模型传播会随时间逐步偏离，因此 14 km 不能当成传播器自身的误差。

R0/R1 设计保留原动力学和 RK45、V117 共享缓存。条件满足后，共用经核验的机动前六维初态，只对 R1 加入已证实的实际作用力，到原 t0 为止。当前缺经过准入的初态、执行日志、实际推力矢量、坐标和标定，以及实际不确定度，**未开展短弧或六小时传播**。FAST 两项物理点和六维定义缺口保留，I0/I4 未执行，B4 质量门槛未变。正式前瞻仍为 PAUSED_PENDING_EXTERNAL_EVIDENCE。

V116 原 47 项、V117 新 6 项和 V118 新 7 项均通过。AUX 原件缺失，相关真实解码没有验收。源文件、失败中间结果与报告图件保留服务器。

[重建准入及证据责任方](../experiments/swarm_maneuver_evidence_v118/reconstruction_readiness.json) · [复现和修正记录](../experiments/swarm_maneuver_evidence_v118/README.md) · [完整测试](../experiments/swarm_maneuver_evidence_v118/regression.txt)

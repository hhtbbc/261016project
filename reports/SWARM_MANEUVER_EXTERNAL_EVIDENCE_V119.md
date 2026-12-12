# V119 Swarm-A 机动外部证据与轨道重建准入

对象为 Swarm-A（NORAD 39452），冻结起点为 2026-07-21 06:00:02 UTC。沿用 V118 原始数据及 COM/KIN 对照，V119 新增轨道传播 0 条。

| 验收项 | 结果 |
| --- | --- |
| AUXAORBMAN 0732 | 所查公开分支未列出，原件未取得 |
| Maneuver_Id=2 | UNKNOWN，缺少与 0602 对应的 AD05 编码表 |
| 正式事件 ID、类型、执行状态和时间 | UNKNOWN |
| 实际推力与标定 | UNKNOWN |
| 实际冲量、Δv 及不确定度 | UNKNOWN |
| 合格独立机动前、后原生六维状态 | 各 0 个 |
| 机动感知重建 | BLOCKED |

## 官方资料检索

ESA Swarm DISS 审计覆盖 53 个相关目录分支，含 Level1b、Advanced、Fast、Multimission、辅助目录与 POD。复用了 21 份目录快照，32 次新增请求均为 HTTP 200。目录 URL、响应码、原始响应哈希和复用情况见 [DISS 收据](../experiments/swarm_maneuver_external_evidence_v119/diss_catalogue.json)。在 HIGHWAY Native STAC 注册表及相关集合复核中同样没有发现 0732 的发布入口。上述结果仅适用于实际查询范围，访问权限及历史保留政策仍未知。 [ESA DISS](https://swarm-diss.eo.esa.int/)，[ESA HIGHWAY](https://ds.highway.esa.int/stac/browser/native)

Issue 5.27 将 Maneuver_Id 指向 SW.IF.EAD.GS.00017（AD05）。公开资料中找到的 AD05 版本引用用于 GPSANAV Level 0，无法据此确定 STRAATT 0602 的适用版本。V119 未取得官方原件、完整编码表或连接编码 2 和 0732 记录的版本化映射。另核查了 ESA 公开二级产品规范，其中未发现目标辅助档案的定义。 [ESA Swarm 文档入口](https://earth.esa.int/eogateway/missions/swarm/documentation)

## 平台字段和物理准入

V118 的原始 STRAATT 编码 2 连续出现在 03:49:19–06:15:14 UTC。SC_ADYN 的主要非零名义力时段为 04:20:02.756–05:52:54.757 UTC。两者的重叠支持进一步核实执行记录。Issue 5.27 详细表与实际 0602 CDF 均支持将 dt_thr 读作 12 路推进器开启时长（s），将 f_thr 读作三分量名义合成力（mN）。SC_ADYN 起点前有 320 行 Flags_Platform=16，规范通用表将其标为推进器开启。该标志未提供推进器身份、已执行事件或标定关系。m_SC 可读为 kg，仍缺机动时刻的标定与不确定度。

Issue 5.27 的姿态概览与详细表对四元数方向的写法相反。实际 CDF 的 ITRF ← S/C 标注与详细表一致。缺少版本化的方向约定和正式推力坐标系，无法把四元数用于推力矢量转换。见 [字段审查收据](../experiments/swarm_maneuver_external_evidence_v119/field_definition_review.json)。

## 独立状态审查

沿用 V118 已冻结的 COM/KIN 对照。两者在 2,100 个共同历元上位置差 RMS 为 2.41 cm，共享四项处理输入。它们在起点附近相对冻结 TLE 均有约 13.81 km 沿轨分离。COM 是事后轨道解，KIN 原件仅提供位置。两者支持轨道变化的解释，现有资料无法把变化归因到一个正式事件。

ESA FAST GPSxNAV/MOD 目录均列有起点附近的 0602 记录。较早文件名的终点早于主要名义力时窗，但晚于 STRAATT 原码 2 的开始。覆盖仅来自目录文件名，原生时标、物理参考点、框架实现、确切可用时间及不确定度仍需核验。7 月 21 日 OPER MOD 已在 V118 原始 HDR 中列为定轨输入，存在共同血缘。

ESA 发往 TUM EDC 的 CPFv2 跟踪预报有两个相关条目。早一份归档入站早于 t0，后一份晚于 t0。公开片段显示 180 秒采样位置，完整六维与协方差未得到核验。另查两条 SLR 法向点记录，Irkutsk 00:44:50–00:47:49 共 7 点，Monument Peak 14:38:43–14:38:53 共 3 点，均在主要名义力时窗外。这两段观测提供距离交叉核查线索，尚无可准入的六维状态。 [早班 CPF](https://edc.dgfi.tum.de/en/data/cpf2/438790/)，[晚班 CPF](https://edc.dgfi.tum.de/en/data/cpf2/439073/)，[Irkutsk](https://edc.dgfi.tum.de/en/data/npt2/1105825/)，[Monument Peak](https://edc.dgfi.tum.de/en/data/npt2/1105630/)

## 后续决策

等待 ESA/ESOC 提供版本化事件定义、执行记录、经标定的推力和姿态约定，以及具备历元和不确定度的六维状态。已准备英文询证稿和证据附件，未发送。FAST、7 月 21 日 B4 和正式前瞻门禁继续生效。收到资料后先按 [准入收据](../experiments/swarm_maneuver_external_evidence_v119/admission.json) 核验，再决定是否适合设计机动短弧对照。

V118 已发布产物 SHA 清单复核通过。V116–V119 定向 67 项通过。全量发现运行了 1,013 项，报 10 个错误，其中 9 个为历史测试夹具路径已存在，1 个为 MPI 冒烟测试的 mpicc 子进程退出。见 [测试收据](../experiments/swarm_maneuver_external_evidence_v119/test_receipt.json)。

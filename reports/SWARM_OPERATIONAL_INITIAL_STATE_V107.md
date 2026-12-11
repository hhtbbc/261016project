# V107 Swarm-A FAST 导航初态准入与质量灵敏度验证

## 缩小后的结论

ESA 公开档案实际提供 Swarm-A FAST GPSxNAV 与 FAST MOD。两日期成功取得原生位置和速度、HDR、最终 SP3 以及同期质量和姿态。两日期业务初态均未准入，时间代理、坐标及航天器参考点、冻结驱动缺口分别保留。在原始 TLE 瞬时初态上另做了一次新六小时 RK45 质量灵敏度传播。

## 受限的产品发现及日期冻结

以官方 ESA 目录父节点实际返回路径逐层访问 FAST、OPER 及最终轨道。两类 FAST 目录各返回 585 条文件，文件起日可见范围同为 2026-06-12 至 2026-12-10。VirES 实测 HAPI 提供 `SW_FAST_MODA_SC_1B`，覆盖 2026-06-09T10:14:21Z 至 2026-12-10T19:28:21Z，变量为 UTC、地固球坐标纬度/经度/半径，当前采到的 HAPI 信息页不含速度或 FAST GPSxNAV。公开 GPSxNAV 产品说明的 FAST 条目与实测归档存在差异。四个带 SW_FAST 标识的 HDR 和 ESA 实际文件证实两个产品分支在选定切片均有 FAST 输出，不凭流程图判定其他日期的归属。

按现有 FAST 同切片交集筛最多三个日窗（2026-06-13、14、15），要求两种 FAST 都有对应最终 0203 和同期辅助目录项以及完整同日六小时。选择前两个；第三个仅登记，未取其日文件，未按 SP3 残差择日。仅六份轨道 ZIP（22,747,054 字节）及四份同期辅助 ZIP 被获取。轨道与辅助原件仅保存于本地，CRC32、SHA256 和原始单位有收据。 [ESA 分发](https://swarm-diss.eo.esa.int/) · [VirES FAST HAPI](https://vires.services/hapi/) · [GPSxNAV 产品说明入口](https://swarmhandbook.earth.esa.int/catalogue/SW_GPSxNAV_1B) · [下载收据](../experiments/swarm_operational_initial_state_v107/product_acquisition.json)

| 日期 | 导航状态原生 UTC（两产品） | 诊断起点 UTC | 状态龄期 | 导航初态六小时 RMS | SGP4 六小时 RMS |
|---|---|---|---:|---|---|
| 2026-06-13 | 05:39:21 | 06:07:02 | 1661 s | 未准入 | 未运行 |
| 2026-06-14 | 01:49:21 | 02:13:02 | 1421 s | 未准入 | 未运行 |

起点只是在未获发布时间时，将两产品可能可用的目录代理向上对齐到预设 SP3 网格所得，不能当作业务发布时刻。两窗口各有 361 个精确 SP3 历元。各 HDR 创建时间与服务器 mtime 单列。3 月和 1 月既有 FAST 调查没有重复。新窗口没有取得可核验发布时间的同期 TLE，也没有启动 A/B0/B1/B2。 [发布时间表](../experiments/swarm_operational_initial_state_v107/product_release_timeline.csv)

## 准入缺口与实际 P/V 诊断

1. 没有文件级实际发布或历史送达日志。第一窗 GPSxNAV/FAST MOD HDR 创建为 06:06:13/06:06:15、mtime 为 06:06:27/06:06:32；第二窗 HDR 创建 02:12:32/02:12:33、mtime 为 02:12:55/02:12:48。均只用于代理时间，发布时间留空。
2. 实物 GPSxNAV 0602 头部为 **ITRF**，目录产品系列资料描述 WGS84，当前无二者的实现说明和航天器参考点凭据。FAST MOD 0602 头部为 **IGS08**，SP3ACOM 0203 为 **IGc20**。IGS 公告将 IGc20 明列为其实现，而不是任意 ITRF 标签。未验证这批产品的实现和航天器参考点转换，不将其包装成 GCRS 业务状态，也不把 ORB:CoN 或最终 SP3 的 CoM 定义当作 FAST 参考点。协方差留空。
3. GPSxNAV 的机载导航输出由 GMV 封装，MOD 为 ESOC NAPEOS 输出。HDR 显示两 FAST 产品在每个日期列有相同的两份 GPSANAV_0_ 输入，另有其他共同辅助输入。最终 SP3 HDR 使用 OPER MOD 与 GPSA_RO，未列出当前两份 FAST 精确文件名。业务链路不同但均利用同一星载 GNSS 信号，产品间结果不构成独立外部真值。
4. 两窗所需 definitive ap/Ap 已取得，中心 81 日 Fobs 的 **2026-05-09** 在 GFZ 官方 JSON 中为 −1，两个冻结向量均无法构造。第三个登记窗的81日范围同样包含该日。附加 ASCII 路径尝试返回 404，未补值或换驱动。当次驱动脚本初次在原始缺测值上终止，随后只补记准入状态。 [GFZ 数据服务](https://kp.gfz.de/en/data) · [IGc20 说明](https://files.igs.org/pub/mail/igsreport/2026-July/031047.html) · [产品准入收据](../experiments/swarm_operational_initial_state_v107/initial_state_availability.json)

各取原生端点前 600 个一秒间隔。在各自原生坐标轴内比较 P 差分速度与相邻原生 V 的均值。GPSxNAV 两日闭合 RMS **0.20752 / 0.10044 m/s**，FAST MOD **0.001058 / 0.001079 m/s**。FAST MOD 的 P/V 更平滑、内部闭合更好，不能据此判定其绝对误差更小。各产品的 P/V 精度及其是否优于 TLE 仍待合规传播和独立评价。 [数值诊断](../results/swarm_operational_initial_state_v107/initial_state_errors.csv)

## 真实气动与机动资料

3 月和 1 月已取得的 0601 原件不重复下载。新两日 0602 SC_ADYN 与 STRAATT 均在目标窗有各 21,600 条记录。质量为 382.161–382.228 kg 和 382.162–382.203 kg，非零开启记录为 79 和 61 行，名义力非零均为 0。Maneuver_Id=4 原码为 7135 和 0 行。这些是产品记录范围和原码数，不构成净推力、真实机动或测量不确定度。定义文档明确质量单位 kg、开启时间是秒、名义力为 mN，仍缺 0601/0602 匹配质量码、姿态分量和旋转约定以及 AUXAORBMAN 对应记录和字典。有效面积、Cd 指定参考面积、实际净推力维持 UNKNOWN。没有将逐秒质量引入力模型。固体潮没有取得兼容 tide-free 的完整实现和独立核验，IERS 2010 单因素试验本轮延期。 [气动与机动证据](../experiments/swarm_operational_initial_state_v107/aerodynamic_maneuver_status.json) · [IERS 第六章](https://iers-conventions.obspm.fr/chapter6.php)

## 实际六小时单因素传播

2023-03-24 复用 V102 已验收的 400 kg 原始 TLE 初态和冻结 NRLMSISE-00 轨迹，新增一次同初态 400.4 kg 传播。0.4 kg 是事先登记的固定工程扰动，未按误差调节，未采用未准入的逐时实测质量。继续固定 Cd=2.2、A=1 m²、零地固风、ERFA 第三体和等价 40 阶编译静态重力；RK45 Tight 及评价网格保持一致。无 SP3 参与状态构造，未重跑 V106 的 SP3 理想初态。

| 时效 | 400 kg SP3 累计 RMS (m) | 400.4 kg SP3 累计 RMS (m) | 轨迹间累计 RMS (m) | 有符号终点沿轨变化 (m) |
|---|---:|---:|---:|---:|
| +1 h | 1551.22019 | 1551.21913 | 0.00236 | −0.00548 |
| +3 h | 1856.83127 | 1856.80591 | 0.03203 | −0.07282 |
| +6 h | 2231.46654 | 2231.35673 | 0.13054 | −0.29096 |

起点后的六小时累计 RMS 降低 **0.10981 m（0.00492%）**。沿轨终点实测变化 −0.29096 m，固定状态圆轨道 Hill 估计 −0.29156 m；固定状态三维加速度差 RMS 4.25e−10 m/s²。该正向结果只说明本窗的 0.1% 固定质量扰动是亚米量级，未证明真实质量时变可改善预测，也不能外推到 2026 年较低质量的卫星状态。

新轨道耗时 438.15 s、完整工作进程 447.43 s、峰值 RSS 163.05 MiB、8,666 RHS。实测地固转换约 23.98 ms、重力内核约 94.57 µs、密度查询约 0.98 ms。复用的 400 kg 历史传播加写盘约 669.48 s，无法据此计算同机同任务端到端加速比。3 项定向测试通过，独立复算所有 SP3 指标和轨迹 SHA。 [质量结果](../results/swarm_operational_initial_state_v107/mass_sensitivity.csv) · [RAC 变化图](../results/swarm_operational_initial_state_v107/mass_RAC_difference.png) · [资源](../results/swarm_operational_initial_state_v107/resource_usage.csv)

## 决策

业务初态仍缺文件级送达凭证、明确的源参考点和实现桥，以及可用大气驱动的并行冻结。下一次应前瞻记录 FAST 到达时间和 SHA，在发布前冻结初态、驱动和同期 TLE，并等待事后最终 SP3。首选对同一 RK45 执行 TLE 与 FAST MOD/GPSxNAV 初态对照，在独立记录的比较中保留 SGP4。没有公平证据支持当前 RK45 导航方案优于 SGP4。没有启动 V108。

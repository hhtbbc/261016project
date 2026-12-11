# V110 可信 UTC 接收链与因果驱动准入

本轮修复了因果驱动的接收截止和预报完整桶判定，并交付可在授权 Linux 主机运行的 Chrony 预检。现有服务器仍无可信 UTC 上界。同批 FAST/TLE、正式 EOP、完整因果驱动和 FAST 六维初态均未准入。未冻结 t0，未执行 B0–B3，无新增轨道精度结果。

## 接收链与外部条件

项目记录与本机服务清单未提供已授权备用主机或 TSA。只运行一次新预检以验证 BLOCKED 路径，内核返回 TIME_ERROR，Chrony 不可用，PTP 设备数为 0。未修改系统，未调用 TSA，未下载新 FAST/TLE。

预检记录 Chrony 选中及合并时间源、源龄、参考时间、stratum、offset、频率、delay、dispersion 及查询前后的内核状态。成功路径要求操作者事先确认所有参与同步的来源与 UTC 可追溯、指定最大源龄和最大允许误差。按 Chrony 公式评估单次采样误差，前提是参考源正确。该程序在当前机器只实测了阻塞路径，成功路径由合成测试覆盖。实际下载仍需要在同一主机上取覆盖请求过程的可信误差证据，并核验时钟未跳变。 [Chrony tracking 官方定义](https://chrony-project.org/doc/4.7/chronyc.html)

在授权主机的项目根目录激活 scripts/activate_orbit.sh，运行 python -B scripts/preflight_trusted_intake_v110.py，按已有授权提供 --approved-source、--max-age-s 和 --max-error-s。预检 JSON 含 UTC 观察读数和规范化收据 SHA256。真实接收应将原始响应头与来源签发、版本、有效期、SHA256 和时间证据一并保存。共同时点应距所有预测输入最晚可信可用上界至少 60 秒，FAST 状态年龄继续限制为 12 小时。最终 SP3 作为独立事后评分参考继续受 V108 第七项门禁约束，未改为两阶段协议。

## 天气数据

DriverRecord 增加时钟来源、时钟收据 SHA256 和误差界。误差向外取整到微秒，冻结只接受可信接收上界不晚于 t0 的记录。时间字段和收据引用须由上游审计，接口本身不为源或时钟背书。OFFICIAL_FORECAST 的签发时间须不晚于桶起点。28 档 Kp→ap 和 V109 归档逐桶复核通过，00:30 签发的 00:00 首桶继续排除，23 个完整桶中正式准入 0 个。

NOAA 当前 JSON v1.0 与文本的 90 个值逐日一致，样本签发 2026-12-11 00:00 UTC，有效日期为 2026-12-11 至 2027-01-24。前 7 日逐日更新，第 8–45 日每周日更新，可信度按不同预报期解释。单位元数据为日 Ap（nT）、F10.7（sfu），日 Ap 与三小时 ap 分开使用。文档和载荷均未明确该预报产品采用地日实际距离或 1 AU，因此未转换或写入 Fobs。缺少按可信截止冻结的历史通量以及 GFZ definitive/nowcast 历史三小时桶，未建立 81 日均值及七元素 Ap。业务准入还需核验从最早 FAST 选用历元前至少 69 小时到 t0+6h 的地磁档案，同时检查中心 81 日所需的太阳通量覆盖。 [NOAA 产品定义](https://www.spaceweather.gov/products/45-day-forecast) · [NOAA JSON](https://services.swpc.noaa.gov/json/45-day-forecast.json) · [NOAA 文本](https://services.swpc.noaa.gov/text/45-day-forecast.txt)

## FAST、EOP 和评分参考

复核 V108 两个 0602 SP3 实物头和 HDR SHA。GPSxNAV 的 ITRF 标签仍缺实际实现和参考点，通用 WGS84 描述不足以确定。MOD 的 IGS08 标签仍缺产品级带变化率转换证据和参考点定义。没有用 SP3COM 的 CoM 反推 FAST，未应用 FAST 六维变换。现成 ITRS/GCRS 全状态回归通过，产品级准入仍 BLOCKED。

IERS 的 finals.data 元数据给出 2026-12-10 和每周更新，该页面不能证明已存 finals.all 的精确版本。重用 V109 原始 EOP，诊断窗口所需两个锚点的极移、UT1 和天球极移状态均为 P，xp、yp、UT1−UTC、dX、dY 均完整。缺精确签发版本绑定与可信接收上界，正式 EOP 仍未准入。ESA 对同目录仅查询尾页，仍未见对应 12 月窗口，状态 AWAITING_FINAL_SP3。 [IERS 数据注册](https://datacenter.iers.org/eop.php)

## 验证与当前决策

使用 .venv310、单线程 CPU，运行 PYTHONPATH=src:.:scripts python -B -m unittest discover -s tests -p 'test_swarm_operational*'。为保持共用接口回归，只更新 V108 测试夹具的合成签发时刻和接收证据，V108/V109 实验产物与配置保留。资源见 verification.json，软件核验与合成测试不替代外部数据准入。首要外部条件是授权可审计的 Chrony 主机及明确可追溯的 UTC 参考源，其后还需补齐产品级六维定义、因果天气和 EOP 凭据，并等候同窗最终 SP3。

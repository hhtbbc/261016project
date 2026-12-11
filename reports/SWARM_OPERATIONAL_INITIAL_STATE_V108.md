# V108 Swarm-A FAST 前瞻接收与因果预测准入

## 实际接收

复核基准 eee293c6f677cdc4e928aa9417fd31544e457e43 及 V107 原始收据、历史结果、H6 动力学和 FrozenGfzDrivers。本轮从 ESA 根目录逐层核实 FAST、OPER MOD 和最终 SP3COM。按最新共同切片选择一次全新接收，而非复用 V107 六月文件。两个实际响应均为 HTTPS 200，局部 ZIP CRC、文件大小及 SHA256 核验通过。

两产品均为 0602、Swarm-A L47、SP3-c PV、1 Hz、GPS 时间，各 28,561 个原生 P/V。GPS 日历转 UTC 后与 HDR 两个有效端点匹配。原生观测覆盖为 **2026-12-10 19:28:21 至 2026-12-11 03:24:21 UTC**。

| 文件 | HDR 创建 UTC | ESA 目录 mtime UTC | 本机请求开始 UTC | 本机接收完成 UTC | 字节 |
|---|---|---|---|---|---:|
| FAST GPSxNAV | 03:50:09 | 03:50:40 | 04:36:30.641335 | 04:37:10.338089 | 4,416,149 |
| FAST MOD | 03:50:10 | 03:50:32 | 04:36:30.641899 | 04:37:43.861358 | 6,959,168 |

表内均为 2026-12-11。两个响应 HTTP Date 均为 04:35:21 GMT，无 Last-Modified 头。解释这些时间时保留响应时间、目录修改时间、产品生成和真实首发的区别。接收前后内核 adjtimex 为 TIME_ERROR，未建立独立 UTC 误差界。真实下载已发生且原件及请求日志可追溯，本机墙钟只作记录，当前不能证明某个未来试验 cutoff 的可信接收上界。一次取得两产品支持可访问性，不测得跨日持续可用率或产品发布时延。

本次看到的最新 OPER MOD 日文件为 2026-12-07，最新最终 SP3COM 0203 覆盖到 2026-10-07 的日窗。本轮无与新 FAST 切片相配的最终 SP3 六小时数据，没有下载不匹配的旧参考。 [ESA 分发服务](https://swarm-diss.eo.esa.int/) · [目录及接收收据](../experiments/swarm_operational_initial_state_v108/actual_reception_receipt.json) · [原生资产及 SHA](../experiments/swarm_operational_initial_state_v108/native_fast_product_receipts.json)

## 框架、参考点和 EOP

- 新 GPSxNAV 的实物仍标 ITRF，系列文档描述 WGS84，具体实现及航天器参考点未证明。ESA 在线 NAV 说明直连返回 403，复用已有 ESA 产品定义原件及其 SHA，仍缺 0602 对应实现说明。
- FAST MOD 标 IGS08，IGS 文献支持其对齐 ITRF2008，且说明参考网及天线相位中心处理的影响。近期 SP3COM 使用 IGc20，IGS 正式通知给出其与 ITRF2020-u2024 的关系，以及和 IGS20/IGb20 之间零对齐参数。这并没有确证实际 FAST 产品 IGS08 到 IGc20 的完整转换，也没有证明 FAST 的航天器参考点。IGN 直接请求返回 503，未用任何猜测参数补齐。
- 两 FAST HDR 登记有共同 GPSANAV_0_ 输入，最终 SP3 的 CoM 定义不能反推 FAST 参考点。各源 SP3-c/d GPS 时间，位置 km、速度 dm/s转为 m、m/s。全状态 ITRS↔GCRS 测试保留旋转速度项，但只适用于已登记实现和参考点。现有冻结 IERS-B 覆盖至 2026-09-11，不能用于 12 月状态或传播。因果 EOP 产品也需要单独冻结合格版本。 [IGS08 原始论文](https://files.igs.org/pub/resource/pubs/IGS08_The_IGS_Realization_of_ITRF2008.pdf) · [IGc20 正式通告](https://lists.igs.org/pipermail/igsmail/2025/008630.html) · [实物框架表](../experiments/swarm_operational_initial_state_v108/frame_reference_point_audit.csv)

## 驱动因果性

| 项目 | 本轮证据 | 当前准入 |
|---|---|---|
| 前一日 F10.7 | GFZ 有历史观测和滚动产品；NRCan 有原始观测和调整量的分列 | 历史可检索与起点前实际接收分开 |
| 中心 81 日 F10.7A | NOAA 当次 45 日预报于 2026-12-11 00:00 UTC 签发，逐日覆盖 12-11 至 2027-01-24 | 时段足够提供未来约 40 天。仍须验证预报量与 observed-distance Fobs 的等价性，以及每期起点可见前段的合格覆盖 |
| 日 Ap | 同次 NOAA 预报有 45 个日 Ap | 日 Ap 预报是候选，与三小时 ap 分开 |
| 三小时 ap | NOAA 2026-12-11 00:30 UTC 产品提供三小时 Kp；GFZ 快照有历史三小时 ap、当前不完整/未来桶为缺测 | 没有准入的当前及未来三小时 ap。Kp 不直接入 MSIS |

GFZ JSON 复查确认 2026-05-09 Fobs 仍为 −1。加拿大 DRAO 原始表该日有 **17:00 UTC observed 121.5 sfu、adjusted 123.8 sfu**，其选择时刻及历史发布证据未纳入 GFZ 原协议。本轮没有替换历史输入或用 Fadj 冒充 Fobs。快照时间也不能还原每个观测桶的首发时间。

CONDITIONAL_HINDCAST 继续沿用历史 definitive GFZ、目标日中心观测均值和冻结起点向量。它允许未来实测信息且不能宣称实时。OPERATIONAL_CAUSAL 程序只接受有签发、接收、时间桶、官方类型、量 convention、版本、原始 SHA 的记录。未完成观测桶和截止后才收到的修订自动拒绝。由起点前固定的合格记录集计算各日中心 81 日均值，按真实 3 h 桶生成七项 ap 向量，先检查接续段及整个六小时，再允许密度查询。无插值、Kp 直代或持久化自动补缺。

严格因果驱动在软件层面可构造，当前**真实数据不足以实例化完整可用驱动**。可以另行验证已截止的前向持久化、尾随均值或正式 Kp→ap 预测映射，均需标明假设、单位和独立验收，不能让它们冒充目前的固定协议。 [NOAA 45 日预报](https://services.swpc.noaa.gov/text/45-day-forecast.txt) · [NOAA 三日产品](https://services.swpc.noaa.gov/text/3-day-forecast.txt) · [GFZ 数据说明](https://kp.gfz.de/en/data) · [加拿大通量数据说明](https://www.spaceweather.gc.ca/forecast-prevision/solar-solaire/solarflux/sx-3-en.php) · [驱动时间表](../experiments/swarm_operational_initial_state_v108/driver_source_publication_matrix.csv)

## 验证、成本和决定

新增冻结接口保留 B0、B1、B2、B3 语义，并强制 B3 与 B0 的 TLE 及 t0 身份一致。配套文件固定 40 阶编译重力、ERFA 第三体、演示气动、NRLMSISE-00、RK45 Tight、361 个共同评价历元及 RMS/RAC/+1/+3/+6小时等指标。未来 SP3 不进入初态、拟合或模式选择。最终产品仍共享 GNSS 传感器信息，独立评分程序只支持产品间比较。

9 项测试通过。合成驱动覆盖跨午夜六小时逐分钟，共 361 个查询时刻，另有版本0真实密度后端的三次合成输入查询。检验了缺测、未来观测、迟到修订、Kp/Fadj、超范围、时钟、组身份及完整速度回转。FAST 正文总计 11,375,317 字节，目录和接收耗时 131.53 s，验证 2.07 s。测试峰值 RSS 145.96 MiB。首次解析因缺少 Path 导入在读取首个 ZIP 清单时中止，修正后复用原件完成，未重复下载。外部计时程序不可用，测试改用 Python 标准库计时。

仅登记了可哈希的实验协议。正式 t0、运行配置和 B0–B3 状态未冻结，六小时 RK45、SGP4 对照与轨道评分均未执行，正式 RHS 为 0。下一轮优先在有独立 UTC 误差界的同一机器上同步接收 FAST 与 TLE，同时取得实际参考点说明和覆盖窗口的 t0 可用 EOP、三小时 ap 和太阳通量协议。待最终 SP3 收齐后依冻结输入评分，保留 SGP4 工程基线。 [八项门禁](../experiments/swarm_operational_initial_state_v108/formal_gate_check.json) · [冻结和评价协议](../experiments/swarm_operational_initial_state_v108/initial_state_and_evaluation_protocol.md) · [测试报告](../results/swarm_operational_initial_state_v108/test_report.txt) · [资源](../results/swarm_operational_initial_state_v108/resource_usage.json)

# V109 Swarm-A FAST 输入准入

NOAA 预报 Kp 到 ap 已完成实际换算。IERS 数据覆盖诊断区间的极移、UT1−UTC 和天球极移。可信 UTC、FAST 产品级坐标和参考点、完整因果天气驱动及同期最终 SP3 仍未闭合。共同 t0 未冻结，B0–B3 传播 0 次，RHS 0 次，无轨道精度结果。

## 接收时间与准入

两次只读内核查询均为 TIME_ERROR。环境没有 timedatectl、chronyc 或 adjtimex CLI，未发现 PTP 设备，未证实已授权的备用授时主机或 TSA。可信源、源龄、offset、delay、dispersion 和 UTC 误差界无法建立。HTTP Date、Last-Modified 和本机记录不能代替误差上界。本轮没有新 FAST 或 TLE 请求。V108 原件与收据继续保留。新协议登记至少 60 秒安全间隔，须在所有当时可用输入的最迟可信上界之后冻结 t0，并检查 FAST 选用历元早于 t0 且年龄不超过 12 小时。

## 坐标和完整六维状态

GPSxNAV 0602 标记 ITRF，具体实现和参考点未知。FAST MOD 0602 标记 IGS08，通用 IGS08 与 ITRF2008 的对齐资料仍缺 Swarm 产品级应用证据。最终 SP3COM 0203 的 IGc20/CoM 定义不能用于推断 FAST 参考点。IERS 目录确认 ITRF2008、ITRF2020 及更新版存在，欠缺正式参数适用性与参考点偏移证据。没有应用零平移、经验偏置或任何 FAST 六维转换。下一次需要版本对应的 ESA 参考点及速度定义、带历元和变化率的框架链，以及适用时的姿态与参考点偏移率。[IERS ITRF 实现目录](https://www.iers.org/iers/en/dataproducts/itrf/itrf) · [IGS 框架说明](https://igs.org/itrf/)

## 天气驱动

按 NOAA 的 28 个行星 Kp 三分档逐项查表。V108 原报签发 2026-12-11 00:30 UTC，转换出 24 个三小时桶，23 个完整桶起始时间不早于签发时刻。首桶在签发前已开始，独立标记。1.33、1.67、3.67 分别对应 ap 5、6、22。CSV 保存原值、转换值、签发与 UTC 有效区间。时间未准入，正式 DriverRecord 新增 0 个。 [NOAA 行星 Kp/ap 表](https://www.ngdc.noaa.gov/geomag/indices/kp_ap.html) · [NOAA 三日预报](https://www.spaceweather.gov/products/3-day-forecast)

45 日预报提供每日通量和每日 Ap。现有证据没有核实该产品是 observed-distance 还是 1 AU 通量，也没有形成同一可信截止下足够的 Fobs 历史、日报 Ap 及历史三小时 ap。中心 81 日 F10.7A 和七元素 Ap 均未构造。后续驱动检查须覆盖最早选用的 FAST 状态至 t0+6h。事后历史驱动只可用于 CONDITIONAL_HINDCAST。本轮未执行该模式。 [NOAA 45 日预报定义](https://www.spaceweather.gov/products/45-day-forecast)

## EOP 和参考轨道

USNO 请求遇 TLS 握手超时，IERS 镜像取得 IAU 2000A 文件。诊断区间为 2026-12-11 03:24:21–12:00:00 UTC，非正式窗口。12 月 11、12 日两个日插值锚点均有预报 xp、yp、UT1−UTC、dX、dY。Bulletin C 72 确认 2026 年末无新增闰秒，UTC−TAI = −37 秒，与冻结 GPS−UTC = 18 秒一致。滚动文件的具体签发版本及可信接收上界未闭合，EOP 为 PASS_PROTOCOL_ONLY。原冻结 IERS-B 保留，未启用在线更新。 [IERS EOP 镜像](https://datacenter.iers.org/data/latestVersion/finals.all.iau2000.txt) · [Bulletin C](https://datacenter.iers.org/data/latestVersion/bulletinC.txt)

ESA 目录返回 5,792 个 Swarm-A SP3COM 条目，最新文件结束时间标签为 2026-10-07 23:59:42，没有 12 月 11 日匹配件。状态 AWAITING_FINAL_SP3，未获取替代轨道。若其余门禁先闭合，可另行申请两阶段协议。最终评分仍属于共享 GNSS 输入的产品间条件残差比较。

## 复现与资源

项目根目录激活 scripts/activate_orbit.sh，设置 PYTHONPATH=src:.:scripts，运行 python -B -m unittest discover -s tests -p 'test_swarm_operational*'。运行 python -B scripts/audit_swarm_operational_orbit_v109.py，按顺序传入 V108 的 noaa_3day.txt 和 V109 的 kp_ap.html，可重建换算 CSV。用 sha256sum -c experiments/swarm_operational_orbit_v109/artifact_sha256.txt 核验提交产物。

定向与回归共 15 项通过。首次测试误将 3.67 的预期 ap 写为 27，已按官方表更正，初次失败记录保留。收据保存网络耗时与字节数，测试峰值 RSS 和 CPU 时间见 verification.json。后续正式运行须继续保留 PROVISIONAL、SYNTHETIC_AERODYNAMIC_PARAMETERS 和 FORCE_MODEL_INCOMPLETE。M5 未准入。

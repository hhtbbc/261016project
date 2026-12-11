# V111 可信授时与 Swarm 输入接收

V111 修复了真实 Chrony CSV 布局的成功分支，建立了下载前后授时核验与隔离收据。当前环境仍为 WAITING_FOR_AUTHORIZED_HOST，未完成真实可信 UTC 或新增 FAST/TLE 接收。没有可信接收时间上界、共同 t0 或轨道结果。

## 授时解析与接收事务

tracking 按 14 列解析，sources 按 10 列解析。用 system time offset、root dispersion 和半个 root delay 计算采样误差界。只允许一个选中源，并验证全部参与源的批准情况、身份连续性、龄期、reach、leap 和内核状态。IPv4、IPv6 及本地参考钟匹配依据 Chrony 实现。测试使用按上游格式构造的脱敏值与边界案例。实机只验证了 Linux 计时器能够启动，未在同步 Chrony 主机上实测成功分支。 [Chrony CSV 实现](https://github.com/mlichvar/chrony/blob/master/client.c) · [参考源标识算法](https://github.com/mlichvar/chrony/blob/master/util.c)

新事务在请求前和文件关闭校验后保留授时原始读数，用 monotonic_ns 记录耗时并用 CLOCK_MONOTONIC_RAW、Linux timerfd 的取消标志核验时钟连续性。连续误差上界取两次采样界的较大值，加上按已批准漂移率与时长计算的增长、检测容差和量化余量。该估计依赖主机参考源与速率界的外部证据。HTTP Date 独立保留且不用于授时。新的接收成功状态仅为待产品准入。

## 产品门禁

主机哈希与 V110 一致，Chrony 可用性未变化，无已授权授时主机、UTC 源或预算。未重复查询 adjtimex，未访问新卫星原件、TLE、天气、EOP 或 SP3 端点。归档中两个 V108 FAST 0602 ZIP 各 28,561 个原生 P/V 历元，离线复核 CRC、HDR、P/V、GPS 时间及 UTC 覆盖通过。实物文件头仍为 GPSxNAV ITRF 和 FAST MOD IGS08。具体坐标实现、参考点和产品级六维转换继续 BLOCKED。

因果天气仍缺 F10.7 距离约定及在可信起点前冻结的完整历史和预报；EOP 缺精确签发与接收时效证据。最终 SP3 继承 V110 的 AWAITING_FINAL_SP3。没有变化线索，本轮不重查目录。V108 八项门禁及评价协议保留，两阶段评价未授权。

## 验证

31 项定向和必要回归通过。运行命令为 PYTHONPATH=src:.:scripts python -B -m unittest discover -s tests -p 'test_swarm_operational*'，使用 .venv310 与单线程 CPU。含归档校验约 4.33 秒，峰值 RSS 约 236 MiB。新接收 0 次，B0–B3 传播 0 次，RHS 0。更新了在用的 V110 预检入口和其合成测试夹具，V108–V110 历史收据、配置与实验输出未改。V110 SHA 清单继续对应 V110 提交。

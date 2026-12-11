# V112 Swarm-A 历史条件传播对照

## 窗口及输入

在 V107 的本地 ESA 归档目录中，按日期顺序登记 2026-06-19 至 2026-06-23 五个候选日。6 月 19、20 日具备气象和 EOP 数值覆盖，但预定三日回看内未找到早于起点的 TLE。6 月 21 日首个通过 B0/B3 输入门禁，冻结 **2026-06-21 04:33:02–10:33:02 UTC**。其余两日没有依据轨道误差复筛。TLE 来自 SatChecker 的 Space-Track 档案，NORAD 39452，历元 2026-06-20 09:08:55.490 UTC。归档收集标记 6 月 21 日 16:32:04 UTC 晚于实验起点，历史发布可用性为 AVAILABILITY_UNVERIFIED。 [SatChecker API](https://satchecker.readthedocs.io/en/latest/tools_data_access.html)

共同 GFZ 驱动为前一日 Fobs 112.5 sfu、中心 81 日 F10.7A 133.86049 sfu、七元素 Ap [4, 5, 4, 5, 6, 6, 6.875]。实际完整 81 日通量和 20 个三小时桶通过检查，未补值。背景 definitive 数据可包含起点之后取得的信息，结论限于 CONDITIONAL_HINDCAST。 [GFZ 数据服务](https://kp.gfz.de/en/data)

冻结 IERS-B 和闰秒覆盖。参考为同日最终 SP3COM 0203、L47、GPS、IGc20、CoM，匹配原生 361 个历元。IGc20 的基准与 ITRF2020 对齐，按 ITRS↔GCRS 全 P/V 路径处理。准备阶段只解释参考元数据和时间网格，传播阶段不读取参考 P/V。 [IGS IGc20 依据](https://lists.igs.org/pipermail/igsmail/2025/008630.html)

## 分组准入和数值预检

B0/B3 使用同一原始 TLE、同一预测起点和对应的同一 GCRS 初始状态。B0 采用 EGM2008 40×40 编译引力、日月第三体、冻结 MSISE-00 和 400 kg / Cd 2.2 / 1 m² / 零 ITRS 风，积分器与容差保持 V106 冻结值。B3 使用标准 SGP4/WGS72。两积分器 120 秒预检的最大位置差约 2.985 微米，阈值 0.02 m。

两份 FAST 0602 均通过压缩包、HDR、GPS 时间及完整 P/V 复核，各 27,361 个历元，末态均为 04:07:21 UTC，距起点 1,541 秒。HDR 确认引用 GPSANAV_0_、AUXAGPS、AUXACONSC、AUXABUS、AUXASTR、AUXAL1BPC、AUX_USNEOP、AUX_USLEAP。输入清单没有提供 GPSxNAV ITRF 的确切实现、FAST MOD IGS08 的产品级转换、两者输出参考点或偏移率的完整定义。B1/B2 因此未执行。同期 SC_ADYN、STRAATT 原件通过 CRC，可用于留档，未用于改变动力学。B4 未执行。 [FAST 分组门禁](../experiments/swarm_historical_fast_orbit_v112/fast_product_gate.json)

准备阶段曾因归档文件匹配误把传输头收据当 TLE 清单而停止。随后识别 SP3 HDR 结束时刻是最后 10 秒采样间隔的右边界，补上检查后完成冻结。两次均发生在正式传播前，原日志保留。

## 实际传播与评分

两组各执行一次六小时正式传播，统一评分 361 个精确参考历元。两组共同起点残差为 **499.52 m 和 0.59319 m/s**。独立重算累计 RMS 与 RAC 一致。

| 组别 | +1 h 累计 RMS m | +3 h 累计 RMS m | +6 h 累计 RMS m | +6 h 终点 m | +6 h 相对 SGP4 改善 |
|---|---:|---:|---:|---:|---:|
| B0 TLE + RK45 | 383.07 | 562.56 | 684.50 | 1116.45 | 11.51% |
| B3 同 TLE + SGP4 | 449.35 | 793.96 | 773.55 | 404.66 | 基线 |

B0 在 +1 h、+3 h、+6 h 的累计 RMS 分别改善 14.75%、29.15%、11.51%，六小时终点误差却高 711.79 m。B0 的终点误差较共同起点增加 616.94 m，B3 则减少 94.86 m。这表明该窗的平均传播残差与末点排序不同。

| 组别 | 六小时径向 RMS m | 沿轨 RMS m | 横轨 RMS m | 终点有符号沿轨 m | 六小时速度 RMS m/s |
|---|---:|---:|---:|---:|---:|
| B0 | 80.44 | 632.58 | 248.80 | +1069.64 | 0.75737 |
| B3 | 60.99 | 746.48 | 193.45 | +331.80 | 0.85691 |

B0 的累计沿轨 RMS 小 113.90 m，径向与横轨 RMS 均较高。相同初态让差异可解释为该窗两种传播方案的综合差异，无法单独分离重力、阻力或积分方法的贡献。FAST 未准入，无法判断 FAST 初态优势或接续损耗。B4 未运行，无法判断密度校正收益。结果适用于一个条件历史窗及产品间残差，正式前瞻路线仍为 PAUSED_PENDING_EXTERNAL_EVIDENCE。

## 计算成本

B0 RK45 核心积分及其 RHS 日志记录为 462.28 s，传播加方法输出为 472.31 s，整个方法进程为 486.40 s，峰值 RSS 164.25 MiB。正式 RHS 8666 次，全部调用密度模型，另有 361 次输出诊断密度查询。B3 SGP4 核心调用约 0.000434 s，含坐标转换与输出 0.256 s，整个方法进程 0.284 s，峰值 RSS 160.41 MiB。两组均无初态接续。共用本地冻结准备 0.171 s，独立评分及绘图 1.737 s。已记录的本地顺序流程累计约 488.59 s，不含下载、环境启动与阻塞诊断。同窗累计 RMS 的收益伴随显著额外计算，末点风险仍需更多预登记窗口检验。

三个 V112 定向测试通过。原始轨迹、完整传播日志和逐 RHS 数据留在服务器，结果 CSV 和五张实际图随本轮钉住。 [指标](../results/swarm_historical_fast_orbit_v112/metrics.csv) · [资源](../results/swarm_historical_fast_orbit_v112/resources.csv) · [位置误差](../results/swarm_historical_fast_orbit_v112/position_error.png) · [时效 RMS](../results/swarm_historical_fast_orbit_v112/horizon_rms.png) · [RAC](../results/swarm_historical_fast_orbit_v112/rac_error.png) · [精度与成本](../results/swarm_historical_fast_orbit_v112/accuracy_cost.png) · [初态与增长](../results/swarm_historical_fast_orbit_v112/initial_error_growth.png)

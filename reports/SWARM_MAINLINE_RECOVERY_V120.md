# V120 Swarm-A 初态诊断与 RK45/SGP4 主线准入

以 V116 冻结 TLE、SP3COM 0203、IERS-B 和闰秒为输入，单点重算两窗的 SGP4 起始 P/V。复算 GCRS 六维值通过原初态 SHA。只读取了已暴露的评价参考用于诊断。未调整初态，新增科学传播 0 次。

## 7 月 21 日的 14 km 残差

以 SGP4 减 SP3COM 为符号约定，R/A/C 基底按同历元 SP3COM 状态定向。

| UTC 起点 | 位置差 m | 位置 R / A / C m | 速度差 m/s | 速度 R / A / C m/s |
| --- | ---: | --- | ---: | --- |
| 07-07 06:00:02 | 499.599 | −75.732 / +462.070 / +174.230 | 0.504675 | −0.489878 / +0.096212 / +0.073888 |
| 07-21 06:00:02 | 14042.296 | −2556.384 / +13806.586 / +170.738 | 15.612349 | −15.543686 / +1.456524 / +0.133437 |

7 月 21 日 GCRS XYZ 位置差为 [+4104.444, +2817.010, −13130.273] m，速度差为 [+11.388185, +10.603235, +1.275187] m/s。沿轨占位置差平方范数的 96.67%，投影相位差 +0.116414°。同历元地心半径差 −2542.356 m，速率差 +1.452996 m/s，瞬时密切半长轴差 −2506.231 m。这些量表明显著相位分离伴随径向轨道差异。RAC 速度差含速度方向差，不能直接作为机动 Δv。

冻结 TLE 历元为 07-20 19:53:46.243 UTC，归档收集于 07-21 00:30:58 UTC，正式发布时间未核验。两日龄期分别约 10.03 h 和 10.10 h。V117 用同一份 07-21 TLE 得到 04:20:02 残差约 498 m，随后增至 14.04 km。两日龄期接近及同窗增长均支持冻结 TLE 与参考轨道在起点前逐步分离。V117 已记录的相位积分和 V118 的 COM/KIN 近一致性仍是共享数据条件下的证据。

- SP3 原生 GPS 标签为 06:00:20，冻结闰秒给出 GPS−UTC=18 s。独立扫原始历元标签得到一个精确命中，评价状态无插值，时间差为零。独立 TLE 历元解析差约 1.2 ns。
- 冻结 IERS-B 在起点提供 UT1−UTC 和极移。Astropy TEME→GCRS 与独立组装 ERFA 矩阵及其速度导数的差分别约 1.3 nm、3.5 nm/s。两条实现共用冻结 EOP 和同一标准。
- 固定 SP3 在原起点，仅将 SGP4 查询偏移 −2 s，残差仍约 2.980 km，径向分量约 −2.562 km。+2 s 时约 29.241 km。该量是离散敏感性检查，未估计或修正冻结历元。
- SP3COM 标注 IGc20/CoM，历史评价按已记录的 ITRF2020 对齐桥转到 GCRS。TLE 推导状态未提供可追溯的 CoM/APC 桥及偏移，参考点和产品框架实现残余贡献为 UNKNOWN。上述复核确认了所测时间和转换实现的一致性。
- V118 记录的名义推力活动与分离时段重合。V119 未确认执行事件、实际力或 Δv，物理归因仍为 UNKNOWN。

[完整复算与输入 SHA](../experiments/swarm_mainline_recovery_v120/initial_residual_decomposition.json)

## 新窗口筛查与下一次比较

现有资产中合格的正式事前六维状态为 0。TLE 文件给出平均轨道元素，SGP4 可在共同起点生成六维状态，用于历史条件性基线。SP3COM 六维状态可用于回顾诊断和事后评分。KIN、FAST、MOD/POD、CPF 和 SLR 的产品限制及适用角色见来源矩阵。

[初态来源矩阵](../experiments/swarm_mainline_recovery_v120/initial_state_provenance_matrix.csv) · [窗口淘汰登记](../experiments/swarm_mainline_recovery_v120/candidate_window_register.csv)

筛查 V91/V92 历史窗、V107/V108 导航窗，以及 V112–V116 已登记及已评分窗口。已经评分的日期属于暴露窗。较早归档收集记录可以支持历史截点证据，正式发布时间和项目当时接收仍未核验。7 月 21 日另有 59/360 校正样本门槛及事件状态缺口。未找到新的合格窗口，未冻结正式实验配置或执行对照。

后续优先取得一个未暴露、平台状态明确的 Swarm-A 日窗。最小输入为具有起点前获取凭证的冻结 TLE、可追溯的共同六维状态定义、独立角色明确的 SP3COM、DNSAPOD 0301、冻结 EOP/闰秒与完整 F10.7/Ap 驱动。若采用 definitive GFZ，应明确标为条件性历史回放。若采用独立导航 P/V，应另预登记不同初态的端到端比较，标准 SGP4 无法直接以任意 GCRS 瞬时向量作为输入。严格同初态对照应让 B3 使用冻结 TLE，B0/B4 共用 B3 在起点的六维状态。

保持 V114 的 B0 NRLMSISE-00 v0、B4 起点前 3 h 的观测校正、B3 WGS72 SGP4。校正参数冻结后才打开未来标签。以 361 个共同时刻评分，报告各时效累计 RMS 和终点误差、RAC 和速度及误差曲线、密度 RMSE/MAE/Bias/相对 RMS/P95/覆盖率，以及 RHS、密度查询次数、积分及流程时间和峰值 RSS。需同时报告累计及终点优劣。

V113 的六月开发窗密度 RMSE 降 13.22%，轨道 RMS 只降 0.376%。V114 两个复验窗，原 RK45 累计 RMS 优势 1/2，含开发窗 2/3，终点优势 0/3。V116 7 月 7 日密度 RMSE 降 37.17%，轨道累计 RMS 反增 1.72 m。这些是历史结果，V120 无新的精度优势可报告。机动重建、FAST、7 月 21 日 B4 与正式前瞻验证沿用 V119 的准入状态。

## 验证与复现

在项目根目录执行：

```bash
source scripts/activate_orbit.sh
export PYTHONPATH="$PWD/src:$PWD/scripts:$PWD"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B scripts/diagnose_swarm_mainline_v120.py
python -B -m unittest discover -s tests -p test_swarm_mainline_v120.py
sha256sum -c experiments/swarm_mainline_recovery_v120/artifact_sha256.txt
```

[全量与历史失败逐项审计](../experiments/swarm_mainline_recovery_v120/test_audit.json)

V120 定向 2 项通过。全量 1,022 项复现 V119 的同一组 10 个历史错误。逐项对应九个历史夹具路径冲突，以及 MPI 编译包装器在当前 PATH 找不到配置的 C 编译器。未修改遗留用例或清理历史夹具。

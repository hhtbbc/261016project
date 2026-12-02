# V78 VAL4 极光上边界独立物理依据与验收阈值审查

## 决策

**选择 C 类决策：BLOCKED。** 单独电离生产项的非负性可确立为硬约束。现有证据无法给出 VAL4 顶部的物种产率、梯度、时序或部分柱生产量的独立物理误差限。保留 V77 的工程门槛与原方案 A。推荐对数方案 C 优先参加未来独立离线检验，D 作为数值对照。尚无方案取得配对积分准入。

## 实际版本与计算链

工作区的生产 ELF 为 `f60832a66caf7f95d5de8e7aafa44f0b6981ae38d130fe237b9df28fdf896776`。其基线是 NCAR TIE-GCM 2.0，使用固定的官方 2025 apex/IGRF 更新（NCAR 提交 `84185ee0b97307567c78e32ce85643b48a5cc1a9`）及既有 GNU 兼容覆盖。VAL4 使用 5°、60 秒、Heelis、`CALC_HELIUM=1`。磁坐标覆盖的版本来源与极光电离代码分别核查。V76 三个生产对象已通过逐字节独立重编，V78 对照其 SHA 与源文件清单。生产 2.0 的 He 中性组分输运保持启用，`aurora_ions` 的电离分配分母没有 He 项。[NCAR 更新说明](https://www.hao.ucar.edu/modeling/tgcm/) · [2.0 Release Notes](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/release/html/release_notes.html) · [本地构建溯源](TIEGCM2023_APEX_VALIDATION.md)

| 变量或阶段 | 本地依据 | 审查结论 |
|---|---|---|
| `p` | `dynamics.F:219–272`；`qrj.F:326–328`；`qinite.F:124–128` | 同步、同界面的 `qrj` 光化学与 `qinite` 背景贡献之和，发生在极光赋值前。此处 p 是产率，网格公式的压力另记为 P。 |
| 沉降及分配 | `aurora.F:988–1028` | 电子沉降分量加权后经温度、平均分子质量等尺度转换形成 `qsum`。组成与反分子质量构成 Δ＝1.5·O₂＋0.56·O＋0.92·N₂ 的同尺度数密度组合。O₂⁺ 分支为 `qsum·O₂/Δ`，N₂⁺ 为 `qsum·0.7·N₂/Δ`（原代码有 N₂ 局部下限）。这里物种符号指数量密度等比例量。可选沉降路径及初始化为 0 的 `qia` 仍按源码区分。 |
| `U,L` | `aurora.F:1018,1028,1069–1077,1118–1127` | 同物种极光体积生产率的上、下中点，V76 分别为 28、27；界面 28 用几何平均，界面 29 用线性延伸。N⁺ 读取 N₂⁺ 极光增量乘 `0.22/0.7`，与 2.0 代码分配的 0.22 和 0.70 配套。比例仅约束极光增量，三个总率及其比例还含各自背景。 |
| 下游与相关边界量 | `elden.F:90–162,218–221,308`；`aurora.F:1120–1127` | 中点化学用相邻界面率；V75/V76 记录负源项至无正实根及非法开方。顶部同一外推还写 O⁺ 和 `qtef`（电子加热相关量），V77 未验证这两项的预算。它们须在未来修改范围审查中单独列账。 |

`defs.h` 与 `cons.F:543–555` 给出无量纲坐标 \(z=\ln(P_0/P)\)，\(P_0=5\times10^{-4}\) dyn cm⁻²；间隔 0.5，中点 27、28 分别为 6.25、6.75，界面 28、29 为 6.5、7.0。这是层间半步延伸。系数可由等距坐标线性插值多项式延伸到其区间外的半步直接推导，公式需要局部线性近似，无法由网格构造保证非负。2.0 源注释给出顶部外推，未给该 stencil 的作者或物理误差依据。旁边的 1.9x/LTR/CMIT 注释适用于**下**边界。Roble & Ridley 的可核验资料建立的是极光沉降与分配的历史来源；本地分配代码引用旧文献式 13–16，原刊正文及 DOI 未核实。无法把 `1.5,-0.5` 的代码来源或适用性归给原文。[2.0 网格手册](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/grid.html) · [NASA NTRS 旧文献记录](https://ntrs.nasa.gov/citations/19880035782)

V77 已冻结的 342 个整点 ZG 显示，rank 2 目标列 −25°、62.5° 的界面 29 几何高度为 **591.134–797.437 km**，界面 28 为 **555.031–735.123 km**，共同区间厚度 **31.997–64.414 km**。最后共同整点 2025-11-12 06:00Z 分别为 797.437 与 733.024 km；06:21Z 无对应分钟 ZG。这里的顶面是模型截断的压力面，实际高度随状态改变，大气和粒子过程可继续到网格外。模型内部几何高度的外部参考面仍待验证。[V77 几何取样](../experiments/thermosphere_val4_boundary_counterfactual_v77/hourly_native_interval_column.csv)

### 3.0 文献的适用范围

Wu 等（2025）§3.5.2 的式 (25)–(29) 回顾旧电离结构，式 (27)–(28) 用 `0.92×0.24`、`0.92×0.76` 描述 N⁺、N₂⁺ 分支。这与本地 2.0 的 0.22、0.70 数值接近而有差别，两者不可替换。3.0 的式 (30) 把分母改为 `1.5 N_O2 + 0.56 N_O + 0.43 N_He + 1.15 N_N2`，文献也说明后续计算未显式使用 He⁺ 产率。§3.2 的 \(z=7\) 与 \(z=11\) 对照展示域扩展对顶部电离层的影响。§4.3 处理 O⁺ 数通量和电子热通量，是另一组边界条件。该论文没有对本地 2.0 的 C 或 D 做顶部物种产率验证，其高度、He 与输运结果无法直接给出本任务容差。[Wu 等，2025，§3.2、§3.5.2、§4.3](https://doi.org/10.1029/2025JA034219)

## 独立物理依据

**数学非负性。** 对真实的产生事件，物种源率可写成非负靶密度乘沉降粒子通量与电离截面的能量、角度积分，再加入非负次级产生项。因子单位配合后得到 cm⁻³ s⁻¹；零通量或无有效靶可给出零源率。这个约束适用于分离出来的生产源项，净化学变化、输运散度和顶部带方向通量可以有符号。Fang 等的沉降架构用非负能量沉积除以正的电子—离子对产生能量。由此支持生产源项硬下限 **0**。求解稳定性仍需考察求根、反馈和全步积分；真实大气一致性另外需要经匹配的外部参考。[Fang 等，2008，§2](https://acd-ext.gsfc.nasa.gov/People/Jackman/Fang_2008.pdf) · [Fang 等，2010](https://doi.org/10.1029/2010GL045406)

两个内点为正，只约束它们各自的位置。顶部可以递减至很小或零，亦可随沉降谱、目标成分和沉积效率变化而上升。无全球单调门槛。例如令一条正的插值剖面乘以 `exp(c*(z−z_L)*(z−z_U))`，中点保持原值，而顶部可随 c 改变为任意正值。也能构造平滑非负、在第三点为零的曲线。指定正下限、单调或峰值位置必须另有物理条件。指数型密度只是直观动机；局部体积电离率还取决于粒子谱、吸收路径、组分及分配，不能由静水平衡单独推出。

**C 的假设。** 在正值域保持局部对数压力斜率，并呈连续正增量。若局部产率近似随压力呈幂律，则 C 有可检验的模型动机。几何高度分层不均、不同物种变化或沉降谱突变均可使该假设失效。未找到针对 VAL4 顶部 N⁺/O₂⁺/N₂⁺ 的独立验证。[Fang 等，2008，§2–4](https://acd-ext.gsfc.nasa.gov/People/Jackman/Fang_2008.pdf)

**D 的假设。** 对 `x=1.5U−0.5L` 取 `max(0,x)`，在零点连续且 1-Lipschitz，导数从 0 跳至 1。其零值区和斜率折点可能改变时序与垂直形状，即使产率值本身无跳变。物理上允许停止产生的情形，仍需用谱、组分或有效通量证明；仅触及线性外推的零点无法提供这一证据。

**能量与观测可检验项。** 可在匹配时空下，先以独立粒子差分能谱及俯仰角、同温度组分和中性柱质量驱动电子输运参照，输出全高度沉积、单位体积电离和种属分配；从能量预算分离入射、穿出、背散射及其他损失，避免将三个通道和背景混成全部极光产率。O⁺ 与电子加热须同时检查。粒子或紫外观测可约束沉降输入，雷达电子密度与 Swarm 沿轨电子密度可验证输运化学计算后的状态；这些密度不能作种属电离率真值。Swarm-A 中性质量密度用于项目独立的中性密度预测评价。[Fang 等，2010](https://doi.org/10.1029/2010GL045406) · [Bender 等，2021，§2–4](https://doi.org/10.5194/angeo-39-899-2021) · [ESA Swarm 仪器](https://www.esa.int/Applications/Observing_the_Earth/FutureEO/Swarm/New_generation_of_sensors)

仓库在有界的 docs、reports、configs 与跟踪文件名检索中，已有 Swarm 密度、坐标产品说明和 TIE-GCM 模型场，未定位到可用于当前列、顶部高度、时刻和物种的独立粒子谱加种属产率参照。检索无需读取任何观测标签或下载新模型数据。V76/V77 是同事件、同列、同状态，不能构成独立验证。Fang（2008）§4 的约 ±5% 适用于其总峰值/全高度积分与输运计算的对照，既无这里的物种、截断高度和时序支撑，也无法移作 V77 阈值。

## 阈值逐项审查与 C/D 取舍

| V77 物理指标 | V78 可冻结的物理容差 | 关闭证据缺口 |
|---|---|---|
| 原正值相对变化中位数 | 未建立 | 参考源率、检测下限和有量纲偏差 |
| 原正值相对和绝对 P95/P99 | 未建立 | 独立事件尾部样本及近零不确定性 |
| 近顶部总生产率 | 未建立 | 同高度的种属生产率与全部源项预算 |
| 梯度连续性 | 未建立 | 独立垂直剖面与分辨率卷积误差 |
| 物种比例 | 未建立 | 独立分配率或受约束的种属来源，区分纯极光增量和混合总率 |
| 时间演化与峰值 | 未建立 | 同步的谱与观测序列、时延误差及峰检测约定 |
| 原生 ZG 部分柱 | 未建立 | 相同几何上下界的含组分参照、垂直配准与时间采样不确定性 |

V77 的零负率和零非有限、同输入不变性、1e−14 物种比例实现容差、6e−13 公式复算容差及 25,920 步完成条件继续是工程门槛。物理硬下限 0 独立成立。没有新定任何物理百分比容限。配对设计、候选及物理阈值均不得由本事件看得的结果回调。

**优先研究 C，保留 D 对照。** C 具有明确的可证伪剖面假设，D 对原场扰动较小但大部分极光增量为零，适合作为数值干预对照。独立标量复算确认在 V77 的 \(L\ge U>0\) 上，C 增量介于 D 与 B 之间。仅看 V77 原正样本，C 的相对变化 P99 依 N⁺、O₂⁺、N₂⁺ 分别为约 2,781%、782%、2,753%，D 为约 797%、2.54%、876%；近零分母可能放大相对值。C 的冻结几何部分柱增加约 23.97%、8.57%、11.05%，D 分别为 11.39%、1.92%、5.25%。这些量说明 C 和 D 的影响范围有差别，尚不能排序其物理真实性。[逐项阈值](../experiments/thermosphere_val4_physical_basis_audit_v78/threshold_feasibility.csv) · [准入记录](../experiments/thermosphere_val4_physical_basis_audit_v78/admission_decision.json)

下一步优先建立**独立离线参照**。先登记静稳和扰动事件、粒子能谱覆盖、组成/几何匹配及误差预算，前瞻冻结检测下限、绝对尺度与峰值时间分辨率；在独立样本上检验顶部单调假设、粒子能量闭合及 O⁺/电子加热相关项，才为确认性配对积分提交新申请。项目总体方向仍是 TIE-GCM 背景、Swarm-A 外部验证、+1/+3/+6h 与 Persistence、线性外推和 TIE-GCM 对照，后续在高度、气动及轨道门槛闭合后评价轨道误差及效率。本轮无模型、GPU、AI、DART、轨道、外部联系或标签访问。

## 文献及证据索引

- NSF NCAR HAO，*TIEGCM 2.0 User's Guide*（Grid Structure and Resolution），以及 *Release Notes for TIEGCM 2.0*（2016，He implementation）。技术站点未列 DOI。[网格手册](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/grid.html) · [发行说明](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/release/html/release_notes.html)
- Roble, R. G. & Ridley, E. C. (1987), *An auroral model for the NCAR thermospheric general circulation model (TGCM)*, Annales Geophysicae, Series A, 5(6), 369–382。NASA 摘要与馆藏书目可核，正文及 DOI 未核实。[NASA NTRS 19880035782](https://ntrs.nasa.gov/citations/19880035782) · [CNRS 书目](https://pascal-francis.inist.fr/vibad/index.php?action=getRecordDetail&idt=7448083)
- Fang, X., Randall, C. E., Lummerzheim, D., Solomon, S. C., Mills, M. J., Marsh, D. R., Jackman, C. H., Wang, W. & Lu, G. (2008), *Electron impact ionization: A new parameterization for 100 eV to 1 MeV electrons*, JGR Space Physics, 113, A09311，§2–4、图4，DOI 10.1029/2008JA013384。[作者论文](https://acd-ext.gsfc.nasa.gov/People/Jackman/Fang_2008.pdf)
- Fang, X., Randall, C. E., Lummerzheim, D., Wang, W., Lu, G., Solomon, S. C. & Frahm, R. A. (2010), *Parameterization of monoenergetic electron impact ionization*, GRL, 37, L22106，摘要与高度剖面输运对照，DOI 10.1029/2010GL045406。[论文](https://doi.org/10.1029/2010GL045406)
- Wu, H., Wang, W., Pham, K. H., Lin, D., Rao, N., Wiltberger, M. J., et al. (2025), *The NCAR-TIEGCM Version 3.0*, JGR Space Physics, 130(9), e2025JA034219，§3.2、§3.5.2 式 (25)–(30)、§4.3，DOI 10.1029/2025JA034219。[论文](https://doi.org/10.1029/2025JA034219)
- Bender, S., Espy, P. J. & Paxton, L. J. (2021), *Validation of SSUSI-derived auroral electron densities: comparisons to EISCAT data*, Annales Geophysicae, 39, 899–910，§2–4、式 (1)–(3)，DOI 10.5194/angeo-39-899-2021。[论文](https://doi.org/10.5194/angeo-39-899-2021)
- ESA，*New generation of sensors*，Swarm 仪器说明，Langmuir probe 和 accelerometer；网页未列 DOI。[ESA 说明](https://www.esa.int/Applications/Observing_the_Earth/FutureEO/Swarm/New_generation_of_sensors)

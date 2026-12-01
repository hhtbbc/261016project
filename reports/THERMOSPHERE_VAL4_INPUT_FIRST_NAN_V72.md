# V72 VAL4 上游 TN 与组分首次非有限值

## 源码、数据和预检

从 V71 提交 `804e1512a40361b620231a6673e0c55e3ff418be` 接续。核对 V71 完整公开清单、输入身份、原对象 SHA 和 V71 现场。复用原始 2025-10-29 至 2025-11-16 VAL4 配置，唯一授权执行为 4 MPI rank × 1 OMP 的 DEBUG_ONLY 冷启动。生产 ELF 使用原 SHA256 `f60832a66caf7f95d5de8e7aafa44f0b6981ae38d130fe237b9df28fdf896776`。

V72 在独立目录编译 `addiag.F`、`advance.F`、`pdynamo.F`、`dynamics.F`、`dt.F`、`comp.F`、`trsolv.F`，与原对象链接。原 GNU Fortran 12.4、Open MPI 5.0.8、O2 和默认实数 8 字节保持。V71 的 addiag、高度边界与磁映射保护原样保留。新增探针仅在 20,540–20,542 步检查目标状态。初次静态编译检查指出 `dt` 调试探针缺少时间槽声明，补齐调试导入后通过固定格式编译、源语句顺序检查及合成有限/NaN 检查，随后启动唯一一次 MPI。合成结果仅用于工程检查。原始 seed/GPI/input 字节哈希与 V71 相同。[构建清单](../experiments/thermosphere_val4_input_first_nan_v72/build_manifest.json) · [源码差异](../experiments/thermosphere_val4_input_first_nan_v72/diagnostic_source.diff)

## 生产调用链与写入位置

```text
read source → initialize two slots
advance: step clock → lower boundary → addiag(itp)
  → pole and latitude/longitude exchange(itp)
  → hdif1/2 → auroral conditions → dynamics
dynamics:
  cpktkm → swdot → heating/chemistry and charged fields
  → hdif3 and qjoule_tn
  → dt(read itp and TN_NM, write itc TN and TN_NM)
      horizontal / vertical advection and smoothing → heating and coefficients
      → trsolv → longitude filter → time smoothing and limits
  → duv → comp_o2o (source/loss terms)
  → comp(read itp and species_NM, write itc O1/O2/HE and *_NM)
      transport and chemistry → coupled solve → upper boundary
      → longitude filter → time smoothing, clamps and normalization
advance: dynamo uses itp → history from itc
  → mp_periodic_f4d(itc) → rotate slots → next addiag reads new itp
```

| 变量 | 真实写入入口和语句范围 | 主要输入 | 目标槽 |
|---|---|---|---|
| TN | `dynamics.F:791–811` → `dt.F:342` 三对角解，352 滤波，370 顶层哨兵，384 温度下界 | TN 和 TN_NM、热源/冷却、风和扩散、质量及温度下界 | TN 的 itc |
| TN_NM | `dt.F:362–363,371` | 旧 TN_NM、旧 TN、新 TN | TN_NM 的 itc |
| O2、O1、HE | `dynamics.F:895–917` → `comp.F:849–871` 求解量转存与顶界，889–892 分别滤波，936–962 限幅与归一化 | 旧组分及其 NM、TN、风、N2、扩散、化学源项和顶界系数 | 各自 itc |
| O2_NM、O1_NM、HE_NM | `comp.F:904–912,941–974` | 前一时间层和相应新、旧组分 | 各自 NM 的 itc |
| N2 | `addiag.F:75` 和 `comp.F:980–981` | 由对应状态的 `1−O2−O1−HE` 闭合 | 单独的三维字段；V72 两槽 N2 为离线重算 |

源历史初始化写入旧槽。极区、纬度、经度与周期例程是另外的通用数组写入路径。TN（K）、O2、O1、HE（质量混合比）通过 `fields.F:222–282` 的 `f4d` 前 28 项注册，相关 NM 时间字段也在历史注册段。 `advance.F:400–402` 将字段选择设为真，随后按 `itp` 调用 `mp_bndlats` 和 `mp_bndlons`。 `mpi.F:2747–2884` 的 `mp_periodic_f4d` 遍历前 `nf4d_hist=28` 个字段，因此四个目标实际参与周期覆盖。MPI 周期复制是 `1,2 ← 73,74` 和 `75,76 ← 3,4`。rank 2 的 i=1 与 rank 3 的 i=73 是周期对，rank 3 的 i=39 是另一物理经度，且是 rank 2 的内部经度 ghost 来源。

advance 的初始双交换分别为源历史回显与恢复计算语义。正式步读 `itp`，写 `itc`，先同步 `itc` 周期带，再在原 `advance.F:683–685` 执行 `itmp=itp; itp=itc; itc=itmp`。第三个名称只保存槽号，实际数组分配两槽。modeltime 在步首推进，日志中的 UTC 标记当前步待产生的状态时刻，`itp` 是进入该步的旧状态，`itc` 先是重用存储，完成各变量写入后才代表该步的新状态。NM 是独立历史字段，不能等同于另一物理槽。

水平平流读取经纬各 ±1、±2 网格及相应风，垂直求解依赖整柱，Fourier 滤波还依赖同纬度的完整经度行。诊断保留 j=31 的 i=1、39、73 两槽全层值，以及 j=29–33 物理子域有限性检查。热方程记录实际 `total_heat`、`cptn`、`q`、下界 RHS，以及温度求解器的枢轴、除法和回代节点。状态表记录各变量写出阶段，错误触发后立即停止，后续未到达的写入阶段不作数值判断。有限性扫描与完整依赖项的原值采集范围不同。

## 首个实测非有限值

在 **2025-11-12 06:21Z、第 20541 步、rank 2 的物理格点 (i,j,k)=(34,31,27)**，`DT_HEAT` 保护触发。现场 `itp=1`，`itc=2`。旧 TN 为 **1752.2148378866 K**，平均摩尔质量为 **21.5376091848 g/mol**，两个垂直风切变量为 784.749064 和 768.647974，分子扩散加热 `qm=93509.9647814`，均为有限值。**中性焦耳加热 `qji_tn(k,i,lat)` 已经为 NaN。** `dt.F:173` 将该输入加到 `total_heat`。探针在后续 `dt.F:204` 的 `total_heat(k,i) = total_heat(k,i)+qm(k,i)` 后读到 NaN，并在下一条 `cptn` 更新前终止。第 204 行加的是有限值，NaN 至少已在第 173 行由 `qji_tn` 传给总加热。该点 TN 新槽写入及后续组分更新未到达。

这是真实的**动力学计算阶段上游输入异常**。触发早于该步的周期交换和时间槽轮换。现场与 V71 同纬度，但位于不同经度和层位。V72 没有运行到四个状态变量写入后的 NaN，也没有复现 V71 的次步高度停点。分别判定 TN、O1、O2、HE 首次写入 NaN 的语句或是否同时写入仍缺证据。整柱温度解和同纬度 Fourier 滤波提供可能的传播路径，停止后的传播并未实测。旧槽 TN 仍有限，而且组分更新主要读取旧槽 TN，不能仅凭热方程 NaN 断定三个组分由新 TN 污染。

| 证据等级 | 结论 |
|---|---|
| 直接观测 | 首个保护触发时 `qji_tn` 与 `total_heat` 为 NaN，当前 TN、`qm` 和上述已记录因子有限。 |
| 源码与数值共同支持 | `dt.F:173` 把现有焦耳加热 NaN 传入温度方程总加热。已确认这一污染语句，尚未直接看到 `qji_tn` 自身首次产生非有限的表达式。 |
| 待验证 | `qjoule.F:158–175` 的尺度高度、三方向离子/中性速度差、`lam1` 平均、平方和及乘积均为候选上游阶段。当前证据不能判定先坏的输入。对未采样字段或更早的通信也不作排除。 |

[首发收据与原始日志摘要](../experiments/thermosphere_val4_input_first_nan_v72/first_nonfinite_evidence.json) · [热方程实际中间量](../experiments/thermosphere_val4_input_first_nan_v72/thermal_intermediates.csv)

## 通信、槽位与独立复核

20,540 步轮换前为 `itp=2,itc=1`，轮换后为 `itp=1,itc=2`，随后 20,541 步读取槽 1。独立核对 464 项状态，轮换前后作为新读取态的物理槽和值均一致。老一步从 `itp` 读 06:19Z 状态并生成 06:20Z 的 `itc`；这一结果在 06:21Z 模型步读入槽 1。故障步输出槽 2 尚未形成完整新状态。实测范围内未发现槽号错误。

在可达阶段，独立复算 TN/O1/O2/HE 的 **232 组内部经度 halo、116 组周期复制**，接收值与发送值最大差均为 0。20,540 步周期复制例子中，rank 2 i=1 的 TN 第一层由 167.328281 K 更新为 rank 3 i=73 发送的 167.320112 K。20,541 步地理经度交换使 rank 2 i=39 ghost 的 TN 第一层由 168.059987 K 更新为 rank 3 owner 的 168.034985 K。20,541 步周期阶段在保护触发前未到达。

独立解析 7,424 个状态记录、128 个阶段和 884 个热方程中间量记录。与 V71 同坐标同阶段比较 464 项有限输入，最大差分别为 TN 3.18e−12 K、O1 4.55e−15、O2 6.38e−16、HE 4.44e−15（组分为质量混合比）。插桩运行的状态前缀与 V71 接近，存在末位差异。V72 诊断只验证上述采样点和目标字段，V71 的 Z 交换证据单独保留。

[实测状态与双槽图](../experiments/thermosphere_val4_input_first_nan_v72/figures/state_and_slots.png) · [通信对照](../experiments/thermosphere_val4_input_first_nan_v72/communication.csv) · [时间槽及更新对照](../experiments/thermosphere_val4_input_first_nan_v72/state_transitions.csv)

## 运行和 V73 建议

唯一启动 `ba8695adfa5e4aef9b1a54eab627e8e9`。实际墙钟 **3188.575 秒**，进程 CPU **6377.828 秒**，采样峰值 RSS **1,044,652,032 字节**，30 个原生卷共 **3,000,439,764 字节**。诊断停止后 MPI 退出码 14，监督器收据确认清理完成。没有重试、生产源码修改、DEN 解码、额外积分、训练或评分。生产 ELF 在启动前和结束后 SHA 一致。

V73 最小有用探针是在 20,541 步 `qjoule_tn` 的 (34,31,27) 及相邻接口，逐句记录 `lam1(k:k+1)`、`ui/vi/wi`、`un/vn/w`、`barm`、尺度高度、三项速度差及平方和。在失败前按计算顺序检查正好参与的各值，必要时再向 `lamdas`、`ionvel` 或 `swdot` 追溯。V72 保留故障与全部科研门禁，V73 未启动。

[运行收据](../experiments/thermosphere_val4_input_first_nan_v72/run_receipt.json) · [实测图表](../experiments/thermosphere_val4_input_first_nan_v72/figures/)

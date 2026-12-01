# V71 VAL4 地理位势高度首次 NaN 定位

V71 从 `6f4e7830b8674174986cd8ae40c46be1949217ea` 接续。V70 的报告、收据、模型、图表和评价资产保持原内容。V71 在独立目录以原 GNU Fortran、Open MPI、`-O2`、`-fdefault-real-8` 重新编译 `addiag.F`、`advance.F` 及带原 V70 保护的 `pdynamo.F`，其余使用生产 build 对象。原源码、对象、Make 环境、隔离 ELF 与编译命令都有 SHA 清单。两次前置源码差异检查拒绝均发生在 MPI 启动前。修正检查器后，源码顺序、固定格式列宽、V70 磁网格探针字节对照及有限/非有限合成检查通过。生产 ELF 的 SHA256 仍为 `f60832a66caf7f95d5de8e7aafa44f0b6981ae38d130fe237b9df28fdf896776`。[构建清单](../experiments/thermosphere_val4_first_nan_v71/build_manifest.json)

## 有效源码和公式

```text
advance: tuvz_lbc → pefield → addiag(tn/o2/o1/he/vn at itp)
  addiag: N2 closure → midpoint barm → interface barm
          → z(1)=z_lbc → w1 mass mean → TN/w1 → (dz/dzgrav)×w1
          → z(k+1)=w1+z(k)
          → calczg (separate ZG) and diagnostics
  advance: mp_polelats(itp) → mp_bndlats → mp_bndlons
           → Z time-slot copy → horizontal diffusion → dynamics
           → calc_wn → dynamo_inputs → magnetic mapping
  advance later in the step: mp_periodic_f4d(itc) → time-slot rotation
```

| 变量 | 物理含义 | 来源 | 单位 | 使用位置 |
|---|---|---|---|---|
| TN | 中性温度 | `advance.F:364–378` 的 `tn(…,itp)` | K | 高度增量的分子 |
| O2、O1、HE | 中性组分质量混合比 | 同一 `itp` 原生状态 | 无量纲 | 倒分子量加权 |
| N2 | 氮质量混合比 | `addiag.F:75`，`1−O2−O1−HE` | 无量纲 | 倒分子量加权 |
| barm | 中性平均摩尔质量的模型数值 | `addiag.F:97–124`，先中点再接口 | g/mol | 相邻接口平均进入增量分母 |
| vc | 纬向余弦加权的经向风 | `addiag.F:85`，`cs(j)×vn` | cm/s | 独立动力量 |
| dz / dzgrav | 高度积分系数 | `cons.F` 和实际层间距 | 与 TN/barm 合成 cm | 增量比例 |
| z_lbc | 地理位势下边界 | `advance.F:298` 调用 `lbc.F` 的背景及 GSWM 潮汐组合 | cm | `z(1)` |
| Z / ZG | 常重力位势高度 / 变重力诊断高度 | `addiag.F:161–203` | cm | Z 送入 Dynamo，ZG 另行诊断 |

原程序取 O2、O1、N2、HE 的摩尔质量分别为 32、16、28、4。中点 \(M_k=[O2_k/32+O1_k/16+HE_k/4+N2_k/28]^{-1}\)。接口质量 \(B_1=1.5M_1-0.5M_2\)，\(B_k=(M_k+M_{k-1})/2\)（\(k≥2\)）。高度先置 \(Z_1=z_{lbc}\)，再对 \(k=1,\ldots,28\) 执行

```text
bmean(k) = 0.5 × (B(k) + B(k+1))
w1(k)    = (dz / dzgrav) × (TN(k) / bmean(k))
Z(k+1)   = Z(k) + w1(k)
```

现场 `dz=0.5`，`dzgrav=1.0464277122925187e−5`（`grav/gask`，其中 870 与 8.314e7 来自 `cons.F`）。实际高度递推不用第 29 层的 TN。地理数组用 `(k,i,j,itp)`，水平子域两侧各有两个额外缓冲索引，积分覆盖 `lon0:lon1,lat0:lat1`。生产语句保持原样，探针记录原计算的 `w1` 值。离线独立复算 1,288 项有限增量，最大绝对差为 0 cm。

## 首个高度 NaN

唯一 DEBUG_ONLY 运行 `2584364e650647cea202e41e7a0b6835` 在 **2025-11-12 06:22Z，步 20542** 复现。两个故障柱均在 `addiag.F:195` 原语句 `z(k+1,i,j) = w1(k,i)+z(k,i,j)` 的第一段，即 \(k=1→Z_2\)，首次记录高度 NaN。

| rank 和全局 i,j | 06:21Z 的 TN(1) K | 06:21Z 的 bmean(1) g/mol | 06:21Z 的 ΔZ(1) cm | 06:22Z 的 Z(1) cm | 06:22Z 的 TN、组分、bmean、ΔZ、Z(2) |
|---|---:|---:|---:|---:|---|
| 2，(1,31) | 167.3201 | 28.70803 | 278487.397 | 9649949.545 | 全部 NaN |
| 3，(39,31) | 168.0350 | 28.72613 | 279500.489 | 9623743.683 | 全部 NaN |

06:22Z 的 O1、O2、HE 已经是进入 `addiag` 的非有限输入。由它们计算的 N2、倒质量、接口平均分子量和高度增量依次为 NaN。第一段累计高度语句将非有限增量传给第二层。两 rank 在 `addiag` 内终止，故障点的 `POST_ADDIAG` 和 `PRE_DYNAMO` 未到达，V70 此前已在同一时刻观察到 `GEO_INPUT` NaN。V71 锁定了首条产生 **高度** NaN 的语句，TN 与组分在上游变成 NaN 的第一条语句仍未知。当前没有依据修复生产公式。

## 边界与所有权

`fields.F:358–364` 把 Z 注册为四维通信字段。四个 rank 按经度 1–38 / 39–76 和纬度 1–18 / 19–36 分区。两个现场分别由 rank 2、rank 3 计算，代表纬度 62.5° 上的 170°E 和 0°。i=1 是 rank 2 模型子域内的周期带存储槽，其周期对应索引 i=73，和 rank 3 的 i=39 代表不同经度。rank 2 的右侧内部经度 ghost 包含 rank 3 的 i=39；纬度内部交换发生在 j=18/19 交界。实际 `mp_bndlats`（`mpi.F:1212–1346`）只写本地经度区间的纬向 ghost，`mp_bndlons`（1475–1614）随后写内部经向 ghost；全局经度周期带由独立的 `mp_periodic_f4d` 路径处理。极区更新为独立调用。

20519–20541 步采样的 **276 组纬向和 69 组经向** owner/ghost 按实际写入区域配对，交换后差均为 0 cm。交换前最大差分别为 308.358 和 95.409 cm。例如 20541 步 (39,31,2) 的 rank 2 ghost 从 9903303.762 cm 更新为 rank 3 owner 的 9903263.314 cm。极区 276 项快照保持有限，更新最大绝对变化 134.028 cm。20542 步 rank 2/3 在故障形成时尚未进入本步边界调用；rank 0/1 日志最多到纬向交换前。由此排除本步边界处理是这两个已观测高度 NaN 的直接产生点。上一步 TN 或组分的通信异常尚未被实测排除。

## 资源与后续

4 MPI rank、OMP=1、一次冷启动。墙钟 2200.642 s，进程 CPU 6602.093 s（1.834 核小时），采样峰值 RSS 975,474,688 字节（约 930.3 MiB），30 个原生卷共 3,000,439,764 字节（2.794 GiB）。探针记录后执行 STOP，监督器也识别到非有限日志并完成进程清理，退出码 14。无重试、DEN 解码、GPU、生产积分、训练或评分。

V72 的最小新增探针应提前一整步，在 20541 步的 `dynamics` 内部逐段记录原故障柱的 TN、O1、O2、HE 及候选周边槽，特别覆盖时间槽更新前后与 `mp_periodic_f4d` 之前和之后。根据首次异常所在阶段再缩小到物理更新表达式或收发缓冲区。当前仅提出方案。

[现场清单](../experiments/thermosphere_val4_first_nan_v71/first_nan_evidence.json) · [逐层数据](../experiments/thermosphere_val4_first_nan_v71/layers.csv) · [Halo 对照](../experiments/thermosphere_val4_first_nan_v71/owner_ghost.csv) · [图表](../experiments/thermosphere_val4_first_nan_v71/figures/) · [运行收据](../experiments/thermosphere_val4_first_nan_v71/run_receipt.json)

# V74 VAL4 中性焦耳加热上游追踪

## 构建和运行范围

从本地 HEAD、origin/main 和 GitHub main 一致的 `31de2d72d606402a4e53b0e41ee3de0a3f39d11f` 接续。核验 V73 发布清单、原始 VAL4 三项输入、生产 ELF 和对象。只在 V72 DEBUG_ONLY 构建副本中插桩 `lamdas.F`，其余 V72 对象逐字节保留。生产编译命令独立重建的未插桩 `lamdas.o` 与生产对象逐字节一致。保留 GNU Fortran 12.4、Open MPI 5.0.8、`-O2`、`-fdefault-real-8` 和原链接环境。固定格式预检首次发现两行诊断输出过长，修正后通过。该预检没有启动 MPI。合成测试验证正常、负乘积、NaN 和 Inf 的诊断判别。

探针仅覆盖 rank 2 的 (i,j)=(34,31)、第 20540–20541 步、k=27 和 k=28，并记录旧槽 `itp`、更新槽 `itc`。原公式全部保留。被开方数在独立实数变量中以原精度计算，输出记录了原数组的两个操作数。仅在有限且非负时放行原平方根，写入值另行读取。采样不读取 DEN 或验证目标。

[源码与生产对象身份](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/source_identity.json) · [完整构建清单](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/build_manifest.json) · [插桩差异](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/diagnostic_source.diff)

## 实际调用与公式

`dynamics.F:395–410` 给 `lamdas` 传入旧槽 TN、TI、TE、BARM、O1、O2、O⁺、O₂⁺ 及本地 N₂、NO⁺。输出 `lamda1` 写入物理列上的三维字段 `lam1`。经度循环按列处理。中点计算使用 `lev0:lev1−1`，内部接口循环使用 `lev0:lev1−2`。因此故障表达式读取 k=27、28 两个合法中点，写入第 28 接口。

| 阶段 | 生产源码 | 原值或单位 |
|---|---|---|
| 磁场与转换系数 | `lamdas.F:143–164` | `bgauss=bmod2(i,lat)` 为 G，`qe_fac` 等效为 (e/B) 乘 cm⁻³ 到 m⁻³ 的转换 |
| 中性密度转换 | `lamdas.F:223–230` | `xnmbar=p0·expz·mean(barm)/(boltz·TN)`，单位 (g/mol)/cm³；乘质量混合比及反摩尔质量后得到物种数密度 cm⁻³ |
| 碰撞项 | `lamdas.F:191–208,251–279` | 离子传递系数 cm³/s；数密度加权并除以旋磁频率后，`rnu_*` 无量纲 |
| Pedersen 电导率 | `lamdas.F:307–314` | (n_e=n_{O^+}+n_{O_2^+}+n_{NO^+})，(sigma_P=qe_facsum_s n_s r_s/(1+r_s^2))，单位 S/m |
| 中点拖曳 | `lamdas.F:343–344` | (lambda_mathrm{tmp}=sigma_P(10^{-4}B_mathrm{G})^2 N_A/(10^3 xnmbar))，单位 s⁻¹ |
| 接口拖曳 | `lamdas.F:358` | (lambda_1(28,34)=sqrt{lambda_mathrm{tmp}(27,34)lambda_mathrm{tmp}(28,34)}) |

电子一项在 `lamdas.F:265–279` 计算。N₂ 项为 `2.33e-11*n2_cm3*TE*(1.-1.21e-4*TE)`。O₂、O 项各有自己的温度因子。三项相加后乘电子旋磁频率倒数及原源码系数 4。独立分析按实测输入分解这些贡献，其结果与生产中间量分别记录。

## 实测结果

| rank 2，(i,j)=(34,31) | 20540，06:20Z | 20541，06:21Z |
|---|---:|---:|
| 旧槽 / 更新槽 | 2 / 1 | 1 / 2 |
| `lamda1tmp(27,34)`，s⁻¹ | +3.3710916113818957×10⁻⁷ | 未执行中点计算 |
| `lamda1tmp(28,34)`，s⁻¹ | +1.0419821923689960×10⁻⁷ | 未执行中点计算 |
| 两个中点乘积，s⁻² | +3.5126174279044391×10⁻¹⁴ | 未执行乘法 |
| 原语句写出的 `lamda1(28,34)`，s⁻¹ | +1.8741978091718172×10⁻⁷ | 未执行开方 |
| `nop(27,34)`，cm⁻³ | +52.7145498194 | +39.3085262288 |
| `nop(28,34)`，cm⁻³ | −195.2863452483 | **NaN** |
| `o2p(28,34)`，cm⁻³ | −5.81538107186 | −7.44536811472 |
| `TE(28,34)`，K | 4424.424824 | 4393.996652 |
| `sigma_ped(28,34)`，S/m | +1.2061180232753209×10⁻¹² | 未执行电导率计算 |

时间均为 2025-11-12 UTC。参考步两个系数均正且有限，乘积没有溢出、下溢或非法运算。独立重算碰撞、电导率、中点、乘积与开方共 8 项，最大差为 0。原接口写出也与 V73 的前一步实测值一致。故障步第 27 层入口 20 项均有限，第 28 层入口只有 `nop` 非有限。探针在首个非有限输入处停止，故障步的两个中点、乘积和开方没有现场值。第 358 行的开方会传播 NaN，在这个证据链中，异常已经早于开方出现。

参考步第 28 层的负 NO⁺、O₂⁺ 数密度与源项 `ne = op + o2p + nop` 重算得到的负电子数密度（−18.0448988076 cm⁻³）违反数密度的物理非负性。当时 O⁺、O₂⁺、NO⁺ 和电子对 Pedersen 括号内的贡献依次为 +5.61212×10⁻⁴、−5.50376×10⁻⁶、−1.83021×10⁻⁴、−1.05704×10⁻⁷ cm⁻³。总电导率仍为正。参考步磁场 0.49487337 G，两个中点的 `xnmbar` 和中点分母均正。碰撞电子项有限，N₂ 的电子温度因子第 28 层为 +0.46464460。故障步入口 TE、TN、TI、分子量和磁场均有限，已捕获的上游异常指向离子化学输出。

[中点、乘积和开方实测](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/lamda1tmp_trace.csv) · [入口和碰撞数据](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/upstream_variables.csv) · [独立核验证据](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/first_nonfinite_evidence.json)

## 上游生产位置与证据边界

**直接观测。** 20541 步、rank 2、(34,31,28)，进入 `lamdas` 的 `nop` 已为 NaN，早于该层在 `lamdas.F:191` 附近的首个温度计算。参考步同点数密度已出现有限负值。

**源码和数值共同支持。** `dynamics.F:351–372` 在同一步调用 `elden`，将 NO⁺ 写入三维单槽 `nop`，随后第 395 行调用 `lamdas` 并消费该字段。这段同列传递没有对 `nop` 进行时间槽轮换或 halo 交换。与此不同，`elden` 本步写入 `o2p(itc)`，`lamdas` 读 `o2p(itp)`，是原调用定义的不同来源。没有证据表明这里发生时间槽或垂直索引错误。

`elden.F:218–221` 是该 `nop(k,i)` 对应的生产赋值，依赖局部化学系数、反应系数和第 191 行 `vquart` 求得的电子密度根。若继续执行，已出现的 NO⁺ NaN 将污染 `lamdas.F:307` 的电子数密度与 310–314 的电导率，再经 343–344 传播至层 28 中点和 358 的接口。这条故障步算术链是依源码推得，V74 在它执行前停止。V73 在下游实测接口 NaN，V72 实测焦耳加热 NaN。

**尚未证实。** `elden` 内部首先失效的操作数和具体运算尚未直接观测。四次方程求根已异常、反应参数或浓度已异常、分母无效等情形仍需区分。现有数据确认了非物理的离子数密度及局部传播路径，尚不足以确定其物理成因。

```mermaid
flowchart LR
    A["elden.F:218–221 生成 NO⁺<br/>内部首发运算待核实"] --> B["V74 实测 lamdas 入口<br/>k=28 NO⁺ 为 NaN，触发停止"]
    B -. "源码推断" .-> C["电导率 → 中点系数 → 第 28 接口"]
    C --> D["V73 实测 lam1(28) 为 NaN"]
    D --> E["V72 实测 qji_tn 为 NaN"]
```

[实测中点和乘积图](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/figures/midpoint_and_product.png) · [实测输入支持的电导率分项图](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/figures/pedersen_contributions.png)

## 运行资源与下一步

唯一冷启动 `ae18c5aed01749f0ac8d65a71459a3ee`，4 MPI rank × 1 OMP，墙钟 3078.098 s，累计进程 CPU 6157.943 s，采样峰值 RSS 1,088,974,848 字节，30 个原生卷共 3,000,439,764 字节。rank 2 探针按计划执行 `STOP 74`，MPI 总退出码为 14，监督器未触发资源停止且完成清理。没有重试、GPU、训练、DEN 解码或其他事件积分。生产对象和 ELF 保持原样。

V75 的最小工作是在同一步同柱记录 `elden.F:218–221` 的三条分母、根和输入系数。若现场根已非有限，再针对 `vquart` 的输入系数与第 296–326 行运算定位首发语句。V74 未实施生产修复或启动 V75。

[运行收据](../experiments/thermosphere_val4_lamda1tmp_first_nan_v74/run_receipt.json)

# V84 Swarm-A 密度参考独立性及轨道产品血缘审查

V83 的 +1/+3/+6h 协议与角色保持冻结。沿用两日各 2,880 个精确共同 UTC 历元的收据。本轮读取目录元数据和既有轨道文件头，未解封密度、获取科学数据或运行预测。审计目录为 [thermosphere_swarm_product_independence_v84](../experiments/thermosphere_swarm_product_independence_v84/)。

## 从 GNSS 到轨道与密度

| 产品 | 已核实的角色 | 正式使用的限制 |
|---|---|---|
| MODx_SC_1B | L1B 中精度定轨。0504 实物为 GPS 时间、IGS08、L47、1 s，由 NAPEOS 处理。0301 HDR 直接引用对应 0504，支持沿轨坐标血缘与一致性审查。 | 输出参考点、0504 版本变更细节、精确天线改正与潮汐约定 UNVERIFIED。 |
| SP3xCOM_2_ | GPS 原始记录、MOD、姿态、动力学与 IGS/IERS/CODE 进入约化动力学定轨。产品定义为 ITRF 下质心位置与速度。 | 同日同版 SP3xVAL 和文件实物决定可用性。共同 MOD、GNSS 和外部参考导致轨道误差可能相关。 |
| DNSxPOD_2_ | ACCxPOD 从 GNSS/POD 估计非引力加速度，经力模型及气动反演得到质量密度。MOD 另提供位置辅助。 | GPS 噪声与差分、经验力/平滑、太阳及地球辐射建模误差在弱阻力时尤其重要。0301 精确滤波核与 DNSxVAL 当日字段仍待核。 |
| DNSxACC_2_ | 以校准加速度计路径的 ACCx_AE 气动加速度为输入，并利用 SP3 COM 状态及姿态、动力学、辐射与地磁太阳辅助数据。位置辅助依赖 MOD。 | 标称 10 s。目标日实际 ACC 校准发布版、质量标识、量程、缺测和频率响应尚无实物证据。 |

官方定义及持久标识见 [MOD](https://swarm-disc.github.io/product-catalogue-tools/SW_MODx_SC_1B.html)、[COM](https://swarm-disc.github.io/product-catalogue-tools/SW_SP3xCOM_2_.html)、[POD 密度](https://swarm-disc.github.io/product-catalogue-tools/SW_DNSxPOD_2_.html)、[ACC 密度](https://swarm-disc.github.io/product-catalogue-tools/SW_DNSxACC_2_.html) 和 [ESA Level-1B 算法，第 8.2 节](https://earth.esa.int/eogateway/documents/20142/37627/swarm-level-1b-processor-algorithms.pdf)。

IGS08 是与 ITRF2008 对齐的 IGS 实现，框架参考历元为 2005.0。应分别保留框架参考历元、文件采样历元、潮汐约定。HDR 的 PCV IGS08_1663 指向 GNSS 天线校准模型。PCO 描述天线参考点到平均相位中心的偏移，PCV 描述随入射方向变化的调整。姿态决定卫星本体系偏移如何转换到地固，宏模型和动力学产品为质量、质心及几何提供依据。最终报告状态参考点需要独立的处理说明，当前产品家族算法或校准标签不足以指定 0504 的输出点。质心产品的官方算法使用约 30 小时定轨弧并输出中心 24 小时，SP3AVAL 应核对同版历元、轨道诊断以及是否确有独立 SLR 残差。文献中 SLR 结果不能移植为指定日期的误差。 [IGS08 实现说明](https://www.ngs.noaa.gov/web/news/mycs1.shtml) · [Swarm 约化动力学定轨](https://doi.org/10.1016/j.asr.2015.06.002) · [Swarm 定轨与 SLR 验证](https://doi.org/10.1186/s40623-016-0459-4)

## 密度独立性与质量证据

加速度计可直接感受到航天器非引力运动；质量密度还需扣除辐射、异常推力等贡献，使用质量、姿态、气动面积、气体表面作用与相对风反演。仅在拖曳同向的标量简化下，关系可写为 ρ≈2m|a_drag|/(C_D A_eff |v_rel|²)。真实管线涉及方向投影和力模型。公开论文记录了加速度计跳变、尖峰、偏差、温度及尺度校准，涉及敏感质量点与质心的重力梯度和转动改正，且 GPS 派生加速度参与校准。ESA 技术资料展示了低频 POD 与高频经校正加速度计的组合路径。V84 未证实两日的 ACCx_AE 版本采用同样的分频或配置。30 s 的 POD 发布采样也不能代表 30 s 的独立物理带宽，已发表处理的有效分辨率约 20 分钟，当前 0301 的确切响应仍待核。 [POD 密度反演](https://doi.org/10.1016/j.asr.2020.01.004) · [加速度计校准](https://doi.org/10.1186/s40623-016-0474-5) · [ESA 加速度计与非引力力处理技术资料](https://lps25.esa.int/lps25-presentations/poster/Swarm%20accelerometer%20as%20a%20component%20in%20derivation%20of%20the%20non-gravitational%20forces%20acting%20on%20the%20spacecraft.pdf) · [密度产品不确定性](https://doi.org/10.1016/j.asr.2024.02.057)

两种密度估计的主要信息源有差异，适合交叉检查沿轨结构和检验预测结果对参考产品的敏感性。其低频 GPS 校准、位置、时间基准、姿态、质量、气动和辐射模型可能产生共同误差，相关程度及误差归因目前不可量化。DNSxVAL、TDAxVAL 是对应质量报告，逐日内容、独立参考和指标定义应以确切发布版本审查。0301 位置元数据中的 flag 0 不能替代密度有效性检查。TDAxVAL 缺失期间，不能将 POD 标志规则移用到 ACC。

## 指定日期和历史轨道

| 资产 | 2021-06-21 | 2022-06-21 |
|---|---|---|
| MODA 0504 | 本地，V83 已验收 SP3/HDR/EEF | 本地，V83 已验收 SP3/HDR/EEF |
| DNSAPOD 0301 | 本地，沿用 V82 元数据、覆盖、SHA 收据 | 本地，沿用 V82 元数据、覆盖、SHA 收据 |
| DNSAVAL 0301 | ESA 列名，87,728 B，无本地原件 | ESA 列名，91,308 B，无本地原件 |
| SP3ACOM 0201 | ESA 列名，439,927 B，无本地原件 | ESA 列名，440,098 B，无本地原件 |
| SP3AVAL 0201 | ESA 列名，431,336 B，无本地原件 | ESA 列名，430,689 B，无本地原件 |
| DNSAACC 与 TDAAVAL | 已查 Swarm-A 公共目录无匹配；本地无科学文件 | 已查 Swarm-A 公共目录无匹配；本地无科学文件 |

无命中的结论限于所查目录和本地资产范围。DNSAACC 精确文件名、版本、大小无法由通用约定推出。本地 HAPI 描述只提供架构证据。两年 COM 文件的实物框架和时间系统仍待验收。0504 以 V83 的版本为准。精确文件名、目录、目录标示字节和证据见 [资产表](../experiments/thermosphere_swarm_product_independence_v84/local_asset_inventory.csv)。

本地五份 2023 年 0203 文件均是 COM 家族，SP3-d/V、IGS20、GPS、L47、10 s，各 8,640 个 P 和 V 记录。SHA 与历史资产保护记录一致，既有 2023 年 3 月轨道实验引用该家族。五日同版 SP3AVAL 都有官方目录条目，本地未发现原件，仍无完整逐日质量证据。IGS20 对应 ITRF2020 族，不能混作 0504 的 IGS08。 [本地实物审计](../experiments/thermosphere_swarm_product_independence_v84/sp3com_2023_header_audit.csv) · [历史轨道输入](../docs/ORBIT_DATA_SOURCES.md) · [IGS 参考框架](https://igs.org/wg/reference-frame/)

## 三层准入及研究顺序

1. **密度参考。** 保留封存的 0301 为主参考。若取得同日合格 DNSAACC 和 TDAAVAL，另外登记为第二估计路径。先冻结同 UTC/沿轨匹配规则、共同掩码与各自有效覆盖、时间滤波和间断处理。比较一致带宽内的分布、均值、方差、极区和低密度表现、轨道尺度变化及频谱，记录不同分母和样本数。事件或轨道用作统计分组，两个日期只能提供有限描述性证据。V83 的时效、方法、网格和隔离协议继续适用。
2. **轨道参考。** 优先获取两日 0201 SP3ACOM 及同版 SP3AVAL，以及两份 DNSAVAL。验收精确框架、时间、质心、历元、质量报告与独立 SLR 可用性。0504 用于 0301 轨道溯源与一致性核查。两条产品路线共享输入，跨产品残差仅反映一致性。之后开展真实轨道实验还须确认可用的历史 TLE、相同 SP3 单 t0 的 B/C 初态、真实同期质量、姿态、面积、Cd、推进器与风，冻结共用受力、EOP/闰秒及数值收敛门槛。按相同未来窗口评分，保留 A 路线初态差异，不使用未来 SP3 回拟。
3. **外部高度。** NCAR 网格文档定义原生地理经纬度及对数压力格，诊断文档的 ZG 是由模型温度、组分和重力构造的几何高度，受下边界高度约束。现有文档未给出具备精度约束的外部 ITRS/椭球到模型零面和垂直方向的登记方案，项目独立控制点仍为 0。NCAR 权威说明或可验证的官方变换与外部控制点均可推进审查。质心位置、两产品一致性和毫米级椭球间几何差均不能闭合这一门槛。 [NCAR 高度坐标说明](https://download.hao.ucar.edu/pub/stans/tgcm/ZCoordinates.pdf) · [2.0 网格](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/grid.html) · [2.0 诊断](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/diags.html) · [项目坐标合同](../docs/TIEGCM_SWARM_COORDINATE_DATUM.md)

2021 Fobs 99/101，05-09 与 06-16 20 UTC 仍缺，未发现可核验的发布方数据修订。2022 Fobs 101/101、Kp 168/168，仅驱动通过。若另获授权，可设计保留封存的 2022 工程探索分支，例如质心轨道文件验收和模型内部覆盖预检；正式两年比较仍需完整 2021 驱动、共同初态与预热科学验收、外部高度、质量与独立性审查，以及正式授权。建议优先推进独立密度验证所需的数据和高度准入，密度证据闭合后再开展真实三路线轨道精度对照。**EXTERNAL_DATUM_UNVERIFIED / V37_FORMAL_VALIDATION_BLOCKED**。

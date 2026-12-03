# V89 ILRS 历史偏心量与 Swarm-A 测距准入

官方 UNE 为八站两日的 16 个站日提供有效记录。用对应 SLRF2020 解段的坐标和速度重建 16 个静态光轴交点，其中 9 个站日有实际 CRD 观测。272 个正常点的静态几何证据均得到补充。瞬时 IGb14 系统参考点仍为 0/8，完整测距准入为 0/272，正式 O−C 为 0。

## 官方文件与版本

官方 URL 返回 HTTP 200，共 113,246 字节。SHA256 为 `a66476b2f811f87073d0fcc8e7ae92a92d1b68c4f2deabbad317b1b5d5c625c5`。分发页面和文件名标示 2026-05-27。SINEX 2.02 的内部生成历元为 `26:036:12000`。FILE/REFERENCE 的描述保留 **UNE 250513**，INPUT 将该日期的 SINEX 列为前版，同时确认官方输入版本为 **260205**；FILE/COMMENT 记载 2026-02-05 新增 San Fernando 新点。三个标识分别对应分发标签、沿用的描述及输入基线。源头提供的校验签名未见。头部起始历元为 `68:041:00000`，开放的结束标记为 `00:000:00000`。单站适用期按各记录读取。文件的实际偏心量区块叫 SITE/ECCENTRICITY。它建议优先使用 UNE 以避免长局部向量转入 XYZ 时的误差。两个目标日期均由当前分发文件覆盖。未另下载历史版。[ILRS 偏心量说明](https://ilrs.gsfc.nasa.gov/network/site_procedures/eccentricity.html) · [官方 UNE](https://ilrs.cddis.eosdis.nasa.gov/docs/2026/slrecc.260527.ILRS.une.snx)

## 站点匹配

按 SITE/ID 的站号、点代码、DOMES 和 SOD 联结偏心量记录，并以原始 CRD H2 中站号、系统号、占用号交叉确认。两个 6 月 21 日均为 DOY 172。

| 站号 | SOD | DOMES | U / N / E（m） | SINEX 起止 |
|---|---|---|---|---|
| 7090 | 70900513 | 50107M001 | 3.1827 / −0.0064 / 0.0194 | 14:080 至开放 |
| 7105 | 71050725 | 40451M105 | 3.1379 / −0.0087 / −0.0327 | 12:152 至 24:089 86399 |
| 7110 | 71100412 | 40497M001 | 3.1895 / −0.0242 / −0.0148 | 18:137 至开放 |
| 7840 | 78403501 | 13212S001 | 0 / 0 / 0 | 83:001 至开放 |
| 1893 | 18931801 | 12337S006 | 0 / 0 / 0 | 76:122 至开放 |
| 7841 | 78418701 | 14106S011 | 0 / 0 / 0 | 01:001 至开放 |
| 7824 | 78244502 | 13402S007 | 0 / 0 / 0 | 99:102 74011 至 22:243 00000 |
| 1873 | 18734901 | 12337S003 | 0 / 0 / 0 | 76:122 至开放 |

五个永久系统的 DOMES 类型为 S，ILRS 定义坐标参考点为光轴交点。三站移动系统 DOMES 类型为 M，从地面标志点向光轴交点加偏心量。Greenbelt 2024 年新 UNE 和 San Fernando 新点 C / 13402S008 / 78244503 均排除。San Fernando 台站日志中的 2022 年设备日期和 SINEX 新点的 2025:074 生效分别保留。Monument Peak 使用 2019 断点后的 SLRF2020 解段 4。[ILRS 站点信息](https://ilrs.gsfc.nasa.gov/network/site_information/) · [变更规则](https://ilrs.gsfc.nasa.gov/network/site_procedures/system_changes.html) · [测量报告索引](https://ilrs.gsfc.nasa.gov/network/site_procedures/site_survey.html)

## 坐标重建、检验和误差

复用 V88 冻结的 SLRF2020 260205 坐标和速度解段，逐站检查解段覆盖后，以 365.25 日的年长线性传播至两日 UTC 00:00。用传播后的 XYZ 求 WGS84 大地纬经，按局部上、北、东基向量将官方 UNE 加到静态参考点。这里 WGS84 用于定义站点局部法线。每个偏心量应用一次，五个永久系统保持原 XYZ。独立脚本用固定列重读 SINEX、重读原始 CRD H2/H4/11，并用 Astropy/ERFA 将重建差值投回局部坐标。最大分量闭合差为 3.08×10⁻¹⁰ m 以下。这个数只衡量计算一致性。

另列由官方 ITRF2020→ITRF2014 全局变换参数得到的坐标候选。IGb14 的站点级联系、PSD、地球潮汐、极潮与加载的适用模型和观测历元实现仍待闭合。SLRF2020 的位置和速度形式标准差已保留。ILRS 给出的常见偏心量精度约 1–2 mm 属于通用说明。文件无这八站各条记录的协方差，总测距不确定度保持未知。[ITRF2020 方法及变换](https://doi.org/10.1007/s00190-023-01738-w) · [ILRS 偏心量精度说明](https://ilrs.gsfc.nasa.gov/network/site_procedures/eccentricity.html)

## 会话与逐点准入

16 个会话继承原始 CRD C0–C3 解码，并与站点日志及 H4 时段联结。日志中 Yarragadee 的 2020 时序电缆变动、Potsdam 的 2022-10 设备安装、San Fernando 的旧点过渡均作为日期证据保留。会话波长、激光器、探测器、计时源和已记录延迟可查。历史日志仍未给出目标会话的端到端校准和不确定度。系统延迟不重复应用。气象代表性继续沿用 V88 限制。

所有正常点获得 `ECCENTRICITY_EVIDENCE_READY` 和限定为静态 SLRF2020 光轴交点的 `SRP_GEOMETRY_READY`。正式 `STATION_RANGE_REFERENCE_READY` 和 `FULL_RANGE_READY` 均为零。Swarm-A 的名义本体系 LRA 几何仍为 (−2.420, 0.520, −0.031) m。该几何不能确定各探测系统对回波的有效光学中心。公开 ILRS CoM 改正表针对列明的大地测量卫星，此次未找到按站、波长、探测器和入射角适用的 Swarm-A 专用校准。0402 实物、CoM/姿态联系、SP3AVAL 的精确星历和 SLR 是否参与估计仍未闭合。[Swarm 反射器](https://ilrs.gsfc.nasa.gov/missions/satellite_missions/current_missions/swmb_reflector.html) · [ILRS CoM 改正适用范围](https://ilrs.gsfc.nasa.gov/network/site_information/CofM_correction_overview.html)

## 门禁及优先级

V37 和正式密度预测继续 BLOCKED。ZG 保持 EXTERNAL_DATUM_UNVERIFIED，独立控制点为零。V83 冻结，密度标签封存，2021 GFZ 缺口未解决。V89 未做 O−C、轨道传播、模型积分或密度评分。外部咨询草稿只保留清单，未发送。

当前最值得将 SLR 放入等待外部证据的队列。ESA/TU Delft 需补齐交付轨道实际输入与 SLR 独立性。ILRS 和站方需补齐会话计时、校准与目标响应。项目主线建议优先推进 ZG 可验证的外部登记和 GFZ 2021 正式驱动缺测证据，之后再根据各门禁决定独立 Swarm-A 密度评估。V89 到此停止。

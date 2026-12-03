# 0504 与 0301 的产品关系

两份 0301 HDR 的输入清单均逐字列出各日实物 0504 SP3 名称，另列同日 STRAATT 0504。两份 MOD 文件声明 ESOC/NAPEOS BAHN、IGS08 和 GPS。ESA MOD 产品分类为 Level 1B 中精度轨道。DNS 产品公开规范说明密度由 GPS 导出的加速度得到。实际头部证实处理血缘相关；尚未证明 DNS 轨道字段逐秒直接复制 MOD 轨迹。即便将来配准成功，只可报告跨产品一致性。

用户提供的 Level 1B 算法文档已用 curl 获取到内存并审查，标识 SW-RS-DSC-SY-0002 Issue 6.15，2390787 字节，SHA256 db5b9cb4632c476bf0b48ba2c0d40306c5420e5680ae7ae78db35dce2905ea91。§8.2 pp.107–121 描述 MOD 轨道求解、IGS/GPS 输入、姿态和相位中心校正，并讨论 Bernese 流程。实物为 ESOC/NAPEOS，未找到可适用于该 0504 批次的输出参考点定义。Level 2 SP3xCOM 明示质心，属于另一产品。DNS 产品族支持 GRS80 大地坐标，其精确 0301 参考点及 ITRF 实现仍缺。V83 只核时间交集，空间差值留空。

共同 UTC 不提供独立轨道误差。即便以后证实两个产品轨道字段空间一致，仍需要独立依据确定 TIE-GCM ZG 零面和地理纬度登记。没有拟合高度偏移。

[ESA 算法 §8.2](https://earth.esa.int/eogateway/documents/20142/37627/swarm-level-1b-processor-algorithms.pdf) · [MOD 产品](https://doi.org/10.57780/esa-5966e05) · [DNS 产品](https://doi.org/10.57780/esa-ef59315) · [L2 SP3xCOM 产品](https://doi.org/10.57780/esa-8579355)

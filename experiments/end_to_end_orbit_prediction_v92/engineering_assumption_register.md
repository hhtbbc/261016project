# V92 工程假设

| 项目 | 采用的假设 | 解释边界 |
|---|---|---|
| 数据角色 | 曝露过的 2023-03-24，CONDITIONAL_HINDCAST | 不用于证明独立泛化或实时能力 |
| 参考轨道 | IGS20 SP3ACOM 按 ITRS 接入，起点原生 P/V | 产品解存在自身误差，DNSAPOD 与定轨处理存在共享信息 |
| 地理登记 | PROVISIONAL_COORDINATE_A | NCAR ZG 外部零面尚未闭合，正式 Provider 拒绝机制保留 |
| 气动 | SYNTHETIC_AERODYNAMIC_PARAMETERS，400 kg、Cd 2.2、1 m²、地固零风 | 未用于估计 Swarm 的实物参数 |
| 非阻力动力学 | H6，EGM2008 40×40、ERFA 日月 | FORCE_MODEL_INCOMPLETE，轨道差可能含遗漏物理及误差补偿 |
| AI | 已保存开环 Direct，01 UTC 初始化，作者辅助条件 | 本次推理次数为 0，实际生成时间只引用历史记录 |
| 校正 | 同一历史窗口，分别固定半幅 log 中位数 | 不改垂直坐标、力模型、物理演化或气动 |
| 耗时 | 本次串行 CPU，历史 GPU forward 独列 | 同任务端到端加速尚未实测 |

# 公司技术摘要 · Swarm-A AI 密度与轨道预测 V103

**已交付**。两个历史日期各有五组六小时对照，同日共享冻结 TLE 初态。SGP4、NRLMSISE-00、作者三维物理场、FourCastDEN Direct 及 Direct + Swarm 的轨道、密度和实测在线成本均可复算。四条本轮新 RK45 轨迹各完成 8,666 次 RHS，无密度查询失败。本轮未启动推理或训练。

**结果**。Direct 比物理冻结场的密度 RMSE 降低 40.76% 和 34.22%，对应轨道 RMS 分别降低 8.32 m、增加 1.96 m。观测校正在 3 月改善密度 41.75%，在 1 月恶化 2.46%；两个日期的 TLE 初态轨道误差均略增。SGP4 的六小时 RMS 两日均最低，历史运行约 0.18 s，RK45 本轮约 664–674 s。

**发现**。3 月同一校正产生约 27.75 m 的终点轨迹位移，在 SP3 初态实验减小沿轨误差，在 TLE 初态实验增加沿轨误差。有符号分解解释了此窗口的方向变化。两个日期仍属条件性历史开发结果，输入起点业务可用性、气动及正式科学验证待闭合。

**优先级**。保持 SGP4 为默认工程基线，保留 Direct 为密度候选。下一轮先做 TLE 初态和数值动力学一致性的受控诊断，并建立主要气动和未建模力的量级预算，再决定训练与端到端速度评测投入。

[技术报告](SWARM_AI_DENSITY_ORBIT_V103.md) · [跨日期改善率](../results/swarm_ai_density_orbit_v103/cross_date_gains.png) · [初态对照](../results/swarm_ai_density_orbit_v103/signed_along_initial_comparison.png)

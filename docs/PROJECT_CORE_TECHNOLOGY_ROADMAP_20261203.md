# 公司低轨轨道预测核心技术路线 · 2026-12-03

目标是可复现、可量化评价的单星 LEO 轨道预测原型。核心问题依次是 TIE-GCM 对 SGP4/经验大气的精度贡献、历史观测校正的增益、AI 的精度与效率、三者联合的实际技术价值。

路线 A 优先推进密度预测与校正、强传统基线、预训练 AI、轨道耦合和技术交付。路线 B 保留科学可信性验证、正式测试门禁及外部证据队列。工作的方向性分配为 40% 轨道与耦合、40% 密度预测与 AI、20% 必要数据和科学支线。

获当轮授权的工程实验可在可追溯假设下使用已暴露数据、条件坐标桥及演示气动系数。每项结果要标明数据角色、坐标和参数、已测精度及成本。正式生产 DensityProvider、高度登记、数据隔离和独立验证门禁照旧。

| 里程碑 | 验收条件 |
|---|---|
| M1 端到端原型 | 同窗经验/物理/AI 传播，真实历史观测校正，SP3 条件残差，实测耗时，SGP4 同期对照或明确缺失 |
| M2 多日期条件验证 | 预选日期及活动窗口，同协议复核，记录失败和反例，比较密度改进与轨道收益的方向和稳定性 |
| M3 AI 精度与效率 | 比较强传统基线、预训练 FourCastDEN 和固定观测校正，在同机同任务实测生成及在线成本 |
| M4 公司技术交付 | 可运行程序、资产清单、配置、误差、效率、适用范围、局限与复现命令 |
| M5 正式科学与业务适用 | 独立封存日期、外部 ZG、真实气动与受力、历史可用初态及驱动、正式轨道验证 |

未来一至两周的顺序是交付首个真实日期的 M1、按另行授权复验第二日期，再比较强传统密度基线和预训练 AI 的同任务成本。固定 ilev 的预测需有独立合法的几何高度表示，未来真实 ZG 不作为补丁。M5 独立推进，外部证据待收不阻断已授权的工程原型。

V91 实际状态：M1 的已暴露日期工程窗口完成，B–F 五条六小时轨迹、真实历史校正和统一评价均实跑，SGP4 同期 TLE 无记录。M4 已具备单日期原型材料。后续推进 M2 日期复核和 M3 同机同任务测时。结果见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V91.md，M5 仍未准入。

V92 实际状态。M2 已完成预定 2023-03-24 的第二日期六小时工程复验，五组共同 H6/RK45 均完成。校正收益跨日期不稳定，密度与轨道评分在部分对照中方向不同。M4 增加两日期同口径交付材料。M3 同机同任务成本和 M5 正式科学验证待验收。报告见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V92.md。

V93 在 V91/V92 已保存轨迹与暴露结果上完成时效复算，120 行密度、60 行轨道，5 个测试通过。冻结三份 2023-03-21/22/23 候选，因匹配作者场和 Direct 时域缺口，完整准入 0/3。03-23 优先补齐 04–13 UTC 后经授权复验。M3 统计口径已登记，正式科学门禁维持。详见 reports/END_TO_END_CALIBRATION_HORIZON_STABILITY_V93.md。

V94 已获取并验收 2023-03-23 04–13 UTC 十个作者小时场，34 次 HTTP 206，共读取 20.73 MiB。Direct 原权重和前缀 SHA 已核验，当前会话 CUDA 设备数为 0，续推、校正和 B–F 均未启动，M2 第三日期未完成。参见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94.md。

V102 实际状态。M1 已在共同 TLE 初态下完成包含 SGP4、经验、物理、AI 与历史 Swarm 校正的六小时窗口。M4 增加五路可复现结果、成本和公司汇报图。M2 尚需固定新窗口复验 AI 校正收益；本窗密度改善与轨道改善方向相反。M3 已测缓存在线使用与实际传播，端到端生成的同机同任务对照待执行。M5 正式门禁保持。见 reports/SWARM_AI_DENSITY_ORBIT_V102.md。

V103 实际状态。M2 已完成固定第二日期共同 TLE 初态的五组六小时 AI 工程复验。Direct 的密度收益复现，轨道改善存在日期反转，SGP4 两个日期六小时 RMS 均最低。M4 增加四种初态场景误差交叉项分解和公司摘要。近期优先诊断 TLE 初态与数值动力学一致性及主要受力量级。M3 完整同机同任务成本仍未测，M5 门禁保持。见 reports/SWARM_AI_DENSITY_ORBIT_V103.md。

V104 实际状态。以同一 TLE 的历史 SGP4 伪观测拟合 H6/RK45 初态，完成两个既定窗口的四条六小时传播。适配令 Direct 六小时 RMS 在 3 月改善 5.98%，1 月恶化 121.61%，SGP4 两日仍最低。M2 保留对照结果与负面证据，M4 增加初态和遗漏力预算。后续优先核验更高阶静态引力并开展同瞬时初态的单因素配对实验，同时补齐同期气动与机动证据。M3 同任务效率与 M5 正式准入仍待完成。见 reports/SWARM_ORBIT_INITIAL_ADAPTATION_V104.md。

V105 实际状态。M2 完成原 TLE 瞬时初态不变的两条 EGM2008 90 阶六小时单因素复验。相对 40 阶的累计 RMS 分别增加 2.08 m 和 4.64 m，两日仍落后 SGP4 数百米。M4 交付通过独立核验的高阶内核、米级敏感性结果及 3 月同期 0601 证据。继续以 40 阶作为冻结对照。优先获取有时效与协方差证据的起点轨道并闭合气动和机动信息。M3 同任务端到端效率及 M5 正式准入待完成。见 reports/SWARM_HIGH_DEGREE_GRAVITY_V105.md。

V106 实际状态。M2 完成两日期四条六小时 SP3 理想初态受控传播。经验大气和 Direct 的累计 RMS 随初态改善降低 95.60%–99.01%，但 Direct 在两日期的六小时 RMS 均高于同初态的经验大气。两份 MOD 0601 已取得，发布时效、参考点登记与共享信息使其未获 I1 准入。M4 增加独立初态准入表、理想精度边界与灵敏度结果。继续以 SGP4 为业务基线，下一项优先取得起点可用的独立高精度 P/V。M3 全流程效率和 M5 正式验证仍待完成。见 reports/SWARM_INITIAL_STATE_COMPARISON_V106.md。

V107 实际状态。两个新历史窗口取得 ESA FAST GPSxNAV、FAST MOD、最终 SP3 及同期 0602 质量和姿态实物。未取得历史发布时间，参考点与坐标实现未闭合且两个日期的中心 81 日 GFZ 驱动缺数据，导航初态业务准入为零。完成固定 +0.4 kg 的新六小时质量灵敏度传播，结果为亚米级。M4 增加 FAST 源和原生闭合证据，保留 SGP4 与 M5 门禁。优先前瞻记录 FAST 到达凭证并冻结可用驱动。见 reports/SWARM_OPERATIONAL_INITIAL_STATE_V107.md。

V108 实际状态。M4 增加最新 FAST GPSxNAV/MOD 原件接收、独立 ZIP/HDR/SP3 核验和可哈希的因果驱动及四组冻结协议。接收时钟未获误差界，参考点与地球框架桥、因果 EOP、天气驱动和对应最终 SP3 未闭合。未冻结 t0 或执行正式轨道实验。M2 与 M5 不升级。下一步先在可审计时钟上同时冻结 FAST/TLE 与配套输入，再用最终 SP3 独立评分。详见 reports/SWARM_OPERATIONAL_INITIAL_STATE_V108.md。

V109 输入准入进展。官方 NOAA Kp→ap 查表和 IERS EOP 诊断覆盖已证实，尚未形成因果驱动或共同 t0。两次 TIME_ERROR，FAST/TLE 同步接收未执行。FAST 框架与参考点、最终 SP3 等门禁保持，M2/M5 未升级。详见 reports/SWARM_OPERATIONAL_ORBIT_V109.md。

V110 修复业务驱动接收上界与完整预报桶的判定，完成可移植授时预检和 NOAA 45 日载荷交叉核验。真实授时和 FAST 产品、空间天气及 EOP 准入仍待外部证据，M2/M5 无升级。详见 reports/SWARM_OPERATIONAL_ORBIT_V110.md。

V111 修复 Chrony 产品实用格式及接收事务。软件和已有归档检查通过，真实可信接收待授权授时主机，FAST、天气、EOP 和最终 SP3 门禁保留，M2/M5 未升级。见 reports/SWARM_OPERATIONAL_ORBIT_V111.md。

V112 主线调整。路线 A 优先使用真实历史资料开展同窗、同初态轨道传播对照，随后再开展密度与 AI 增量实验。V112 采用 2026-06-21 条件窗口，FAST 组的六维证据缺口各自保留。路线 B 的正式前瞻验证为 PAUSED_PENDING_EXTERNAL_EVIDENCE，原门禁与历史成果保留。见 reports/SWARM_HISTORICAL_FAST_ORBIT_V112.md。

V113 在 V112 已暴露历史窗开展同初态 DNSAPOD 标量密度增量试验。FAST MOD 六维证据仍缺，保留产品门禁与待发 ESA 咨询稿；正式前瞻路线维持 PAUSED_PENDING_EXTERNAL_EVIDENCE。见 reports/SWARM_DENSITY_INITIAL_INCREMENT_V113.md。

V114 完成两新日期、六条条件历史轨迹。DNSAPOD 校正的密度及小幅轨道收益在两窗复现，RK45 对 SGP4 的六小时优势未稳定复现。优先高质量初态和非相邻窗口，FAST 门禁及正式前瞻 PAUSED_PENDING_EXTERNAL_EVIDENCE 保留。见 reports/SWARM_MULTIDAY_DENSITY_ORBIT_V114.md。

V115 完成同机 RK45 步长上限单因素对照。60 s 上限在 06-23 窗口通过亚米一致性门槛，完整耗时下降 12.85%，保留 15 s 基线与 FAST 初态外部证据门禁。07-07 和 07-21 完成元数据预登记。正式前瞻维持 PAUSED_PENDING_EXTERNAL_EVIDENCE。见 reports/SWARM_INITIAL_EFFICIENCY_V115.md。

V116 完成两个非相邻窗口，原 RK45 相对 SGP4 的六小时累计及终点优势各为 1/2。7 月 7 日密度改善而轨道 RMS 略恶化，7 月 21 日历史密度未准入。精确共享地固变换使配对六小时完整耗时下降 46.29%，轨迹和逐 RHS 日志 SHA 相同，作为后续默认候选。保留固定数值设置、FAST 产品级门禁和正式前瞻暂停。见 reports/SWARM_NONADJACENT_DENSITY_ORBIT_V116.md。

V117 在 07-21 取得 ESA 平台遥测证据，起点前名义推力活动与轨道半长轴、相位逐步分离一致；保留事件类型、冲量和独立绝对参考的缺口。共享缓存第二窗口在 361 历元数值与日志不变时降低完整耗时 46.23%，确认为默认工程候选。V116 B4/FAST/正式前瞻门禁保持。见 reports/SWARM_INITIAL_STATE_DIAGNOSIS_AND_FRAME_CACHE_V117.md。

V118 取得 07-21 KIN/VAL，确认 13.81 km 沿轨相位差对两种同血缘轨道解均成立。相互差为厘米级，VAL 未显示主推力窗的独立 SLR 覆盖。AUXAORBMAN 0732 与执行级力/姿态标定尚缺，机动感知重建和前瞻业务未准入。见 reports/SWARM_MANEUVER_EVIDENCE_AND_REFERENCE_LINEAGE_V118.md。

# 工作日志
## 2026-10-19：项目初始化
- 目标：仅初始化，不进入模型开发与后续日期任务。
- 初始情况：pwd/realpath均为 /workspace/data/20261016，目录为空，无覆盖已有内容。
- 完成：硬件/软件检查、建议目录创建、.venv基础隔离、项目内缓存脚本、AGENTS/README/STATUS/计划/架构/资源和环境报告；源码小包静态核验。
- 关键命令：pwd；realpath；ls -la；lscpu；free -h；df -h；nvidia-smi；nvcc --version；python3 --version；python3 -m venv .venv（失败）；python3 -m venv --without-pip .venv（成功）。HTTP通过urllib请求DOI、Zenodo API、MDPI、Crossref；源码包用hashlib.md5与API比对，用zipfile读取目录及配置，未运行任何第三方代码。
- 环境：Ubuntu24.04.1、Python3.12.3、A100 80GB、驱动575.57.08、nvcc12.8.93；完整证据 logs/environment_checks.json。
- 新增文件：AGENTS.md、README.md、STATUS.md、WORKLOG.md、.gitignore、scripts/activate.sh、docs/PROJECT_PLAN.md、docs/ARCHITECTURE.md、docs/RESOURCES.md、docs/upstream/、reports/ENVIRONMENT_2026-10-19.md、logs/资源与环境核验、third_party/FourCastDEN.zip；目录树见 reports/DIRECTORY_TREE.txt。
- 结果：Zenodo页面/API200，代码包90106字节且MD5匹配；权重包2,901,442,296字节、测试包18,149,758,909字节仅清单核验。论文HTTP403但Crossref200与网页搜索取得正文。
- 验证：基础venv sys.prefix不同于sys.base_prefix且user site=False；激活脚本、缓存路径与文档存在性另见 logs/initialization_validation.json。未做科学/物理验证，初始化无需生成实验图表。
- 异常：ensurepip缺失，未运行系统建议的apt；保留错误 logs/venv_creation_error.txt，采用without-pip。作者环境为Python3.10 Windows导出，未强行安装。论文资源声明与推理包不含训练代码存在范围差异。
- 下一步：等待用户授权当天论文精读/依赖分析；超过5GB数据需单独批准。初始化到此停止。

## 2026-10-19：正式任务（接续初始化）
- 授权范围：源码分析、Linux环境、论文学习、最小真实数据方案及条件允许的单步验证；不训练、不下载完整测试集。
- 已先读AGENTS/STATUS/WORKLOG/PROJECT_PLAN/RESOURCES与实际存在的下划线版本环境报告，无重复初始化。
- 源码：复用已校验90,106字节归档复制到data/raw，安全检查解压到third_party/FourCastDEN；所有原始文件字节与ZIP一致。另建Linux运行副本，补丁见patches/。
- 环境命令：uv python install 3.10 --no-bin（项目内安装目录）；uv venv --python 项目内python3.10 .venv310；uv pip install --python .venv310/bin/python（详细版本见configs/requirements-inference-linux.txt）；uv pip freeze/check。所有uv缓存和临时文件均由项目环境变量指定。
- 环境结果：3.10.19独立环境、63包一致性通过；torch2.4.1+cu121可用A100，GPU FFT往返误差0；精确原AFNONet结构可建立，64,695,744参数。模型未加载权重前未做前向输出。
- 数据：重查Zenodo API并记录实际大小，2023.zip18.15GB而非已证实81.5GB；Range206，经中央目录与局部压缩成员提取3个小时，总传输7,218,463字节，成员CRC校验及SHA256留档。static/static_log下载并MD5匹配。
- 关键脚本：fetch_verified_artifacts.py、fetch_minimal_test_window.py、activate310.sh、validate_fourcastden.py、check_minimal_result.py。原样本保存在data/raw/test_minimal_2023/。
- 文档新增：FOURCASTDEN_CODE_ANALYSIS、FOURCASTDEN_INTRO、MINIMAL_INFERENCE_PLAN、FOURCASTDEN_ENVIRONMENT；README/RESOURCES追加最新入口与核验。
- 问题：Windows绝对路径、作者img_shape默认0、CLI全年索引与小窗口不兼容、训练完整入口缺失；详细见分析文档。PDF/XML直接HTTP403。权重ZIP尾部截断读取因ZIP64寻址失败，保留logs/checkpoint_tail_probe_error.txt，不能解释为归档损坏；按完整小于5GB归档下载校验。初次安装未结束时numpy探针失败，留logs/first_dependency_probe.log，完成安装后导入成功。
- 最终权重与单步结果在本节后续追加，以实际日志为准。

### 2026-10-19最终结果与收尾
- 权重下载完成：ZIP2,901,442,296字节，MD5=78aa5107bf60927e6898cb19449520b7；安全解压四成员且CRC检查通过；SHA256见logs/checkpoint_sha256.json。Direct含epoch/model_state/optimizer_state_dict，150项model_state。仅Direct被实际运行。
- 单步命令：source scripts/activate310.sh；python scripts/validate_fourcastden.py > logs/minimal_validation.log 2>&1；python scripts/check_minimal_result.py > logs/independent_result_checks.log 2>&1。
- 运行：原AFNONet64,695,744参数，strict=True加载；真实2023-01-04 00→01 UTC，单次预测+评价约0.96秒、峰值分配显存约1.035GB；pred包含初始帧。输出experiments/20261019_minimal_direct/result.npz，171层通道指标results/metrics/20261019_direct_one_hour.csv。
- 指标：TN逐层平均RMSE0.433796K/ACC0.9999887；DEN逐层平均RMSE1.969162e-14g/cm³/ACC0.9999898，正密度比例100%。只针对单小时TIE-GCM参考，未观测/轨道验证。
- 科学/数值核验：独立NumPy重算RMSE相对差最大1.882e-7、ACC绝对差最大1.456e-7；zscore往返误差4.596e-14。另核对同窗口persistence对照，结果logs/one_hour_persistence_comparison.json；未据此推广全年泛化。
- 加载异常与处理：weights_only默认允许列表不含ruamel ScalarFloat；初次safe_globals上下文在torch2.4.1不可用；保留两次完整错误日志，静态检查pickle GLOBAL后采用add_safe_globals显式允许ScalarFloat，weights_only检查成功。作者推理加载逻辑未改写。
- 所有六个交付文档已完成/更新，README与RESOURCES只追加本次信息；路径审计logs/day1_path_audit.json显示无项目外链接，旧.venv到系统解释器的只读引用单独记录。最终交付检查见logs/day1_delivery_checks.json。
- 下一步：停止今日实验，等待10月20日用户指令；届时理解TIE-GCM并绘已有真实样本密度图，明确单位与压力层/几何高度，不提前实施动力学、多步推理或训练。

## 2026-10-19：早会后任务调整
- 目标：保留既有AI研究成果，切换当前主线为Swarm SP3参考+SGP4/MSIS-RK45/TIE-GCM-RK45；仅方案、数据核验、最小读取/可视化，不运行长期仿真。
- 开始：pwd/realpath确认工作区；读AGENTS/STATUS/WORKLOG/PROJECT_PLAN、已有环境与资源报告。环境审计logs/meeting_environment_audit.json：磁盘约670GB可用，CPU/内存可见值不视为独占；缺Fortran/MPI/nf-config/nc-config与csh，已有numpy/netCDF4/matplotlib，轨道库尚未安装。
- 资料核验：urllib GET/HEAD，实际响应与URL、错误保存在logs/meeting_sources_http*.json、tiegcm_support_head.json；原网页/API/PDF在data/raw/meeting_sources/。所有请求有体积/时间限制，不访问其他项目、不注册/发送邮件。
- 数据成果：ESA匿名目录HTTP200，三份Swarm-A0203 SP3 ZIP共1,319,995字节，安全提取CRC并记SHA256。真实头为SP3-d、GPS、IGS20；三日10秒网格25920点连续。ETH匿名历史API取得8条NORAD39452 TLE，全部69字符/编号/校验和通过；冻结03-20 20:30:00.330336 UTC一条，距拟t0 3.50046小时，历史发布时间未知。Space-Track无凭证查询401，未伪造登录成功。
- 选窗：建议UTC2023-03-21 00:00:02至03-23 00:00:02，GPS采样对齐，正式闰秒转换仍待10月20日；SP3机动和质量报告未核实。
- TIE-GCM：标签tiegcm2.0/commit da712811d925376ff8ef40ff64bda7cc070ca661，原tar.gz11,770,244字节、374成员安全解压到third_party/TIEGCM2.0，SHA256见logs/tiegcm_source_acquisition.json。未执行make/job。源码确认ESMF/MPI/NetCDF/Fortran依赖，DEN=ilev/g/cm3。官方声明2015后必须更新apex；已固定下载更新原件但未应用/编译。初场/潮汐文件只HEAD核验，未下载默认整包。
- 驱动：GFZ Fobs/Fadj各95日、Kp105个3小时值已下载/finite检查，足供候选窗口与拟预热的制作支持；没有把旧截止2017的gpi当作2023驱动，没有制作尚未核验的生产NetCDF。
- 新增代码：src/evaluation/sp3_reader.py，scripts/inspect_swarm_sp3.py，scripts/audit_swarm_tle.py，tests/test_sp3_reader.py。未创建空的SGP4/RK45实现来冒充完成。
- 关键命令：source scripts/activate310.sh；python scripts/inspect_swarm_sp3.py > logs/swarm_sp3_inspection.log 2>&1；python scripts/audit_swarm_tle.py > logs/swarm_tle_audit.log 2>&1；python -m unittest discover -s tests -p test_sp3_reader.py -v > logs/sp3_reader_tests.log 2>&1。依赖未安装/升级。
- 结果/验证：SP3五项测试通过，真实三文件单位/连续性/量级检查通过，P中心差分与V最大残差约0.161m/s（含10秒差分截断，不当精度证明）。图results/figures/20261019_swarm_a_sp3_overview.png已目视检查，地心半径/地固XY概览，不是预测轨迹；raw时间保留GPS，无UTC/框架变换。
- 文档：新增UPDATED_RESEARCH_PLAN、ORBIT_DATA_SOURCES、TIEGCM_MINIMAL_RUN_PLAN、ORBIT_VALIDATION_DESIGN；AGENTS/STATUS/WORKLOG/PROJECT_PLAN更新，原计划全文保留于PROJECT_PLAN下方历史节；README/ARCHITECTURE仅追加新入口。FourCastDEN四份研究文档/数据/结果未改写。
- 异常：HAO猜测tar目录404，官方GitHub标签成功；源码首次内联路径拼接类型错误发生在下载前，修正后取得归档；TU Delft几何站点本机TLS握手超时，具体几何/Cd/质量未取得；部分网页工具超时/406，不能视为产品内容验证成功。SP3标准PDF实际取得，目录概述SP3c与实际SP3d已明确区分。
- 风险：框架/时间/速度/EOP、TLE历史可用性、参考与机动质量、气动物性、重力截断、模型顶边界、spin-up和未来驱动适用性，详见验证设计。
- 下一步：停止当日工作；等待10月20日指令，先冻结时间/框架/数据manifest，检查质量/机动/物性与轨道依赖，再准备SGP4。不得自行开启训练、长期CPU/GPU任务或第二天开发。

- 最终交付检查通过：logs/meeting_delivery_checks.json；四份新方案、代码/测试和图片均存在且真实路径在项目内，原FourCastDEN归档SHA256与前次一致，.venv310依赖freeze逐字一致。检查后已停止，无后台训练或仿真任务。

## 2026-10-20：SGP4与SP3正式基准
- 当日目标：只实现单历史TLE的SGP4及SP3对照，300秒先导后60秒48小时正式试验；不进入RK45/TIE-GCM/AI。
- 开始：确认pwd/realpath，阅读AGENTS/STATUS/WORKLOG和三份新版方案；原SP3ZIP/解压文件SHA256与前次一致，无重新下载。环境/资源与PyPI兼容/轮子检查logs/20261020_preflight.json；用户任务标签10月20日，服务器实际UTC检查值保留其中。
- 环境：source scripts/activate_orbit.sh，预建XDG项目内Astropy配置/缓存。uv pip --dry-run后显式--python .venv310/bin/python安装scipy1.15.3、sgp42.25、astropy6.1.7、astropy-iers-data0.2026.10.19.0.52.1、pyerfa2.0.1.5共5新增包；numpy1.25.0/matplotlib3.10.0等原包保持。全环境68包一致性通过，新锁文件configs/requirements-orbit-20261020.lock.txt，原锁不覆盖。
- 数据标准化：真实SP3-d/GPS/IGS20，P/V分别km/dm/s→m/m/s；转换为Astropy时间，独立核对每份ESA HDR UTC首历元，无硬编码GPS-UTC秒差；保存data/processed/swarm_a_sp3_standard_20261020.npz及质量来源json。完整三日连续、取公共网格无插值。
- EOP：从固定IERS包复制IERS20C04与闰秒表到data/raw/earth_orientation，记SHA256、禁自动更新和外推。试验全部IERS-B有效，正式EOP行与形式误差保存。方法依据Astropy与python-sgp4官方资料及已安装源码。
- TLE：重验8条长度/NORAD/checksum，冻结既有id274764，历元2023-03-20T20:30:00.330336 UTC。访问ETH关于页/只读元信息/公开源码，仍无逐条发布时间/摄入时刻，详情endpoint404；以availability未核实标记，只报告历史传播，未编造过去可用性。全部TLE精确元数据JSON/CSV另存。
- 新增实现：src/orbit/frames.py、sgp4_baseline.py；src/evaluation/orbit_data.py、orbit_metrics.py；scripts/activate_orbit.sh、run_sgp4_comparison.py；tests/test_orbit_baseline.py；配置与新报告。既有sp3_reader接口不破坏。
- 关键命令：python -m unittest discover -s tests -p test_sp3_reader.py -v；python -m unittest discover -s tests -p test_orbit_baseline.py -v；python scripts/run_sgp4_comparison.py --cadence 300；通过后--cadence 60。日志分别20261020_sp3_tests.log、20261020_orbit_tests_fixed.log、20261020_sgp4_300s.log、20261020_sgp4_60s.log。
- 实验：UTC2023-03-21 00:00:02至03-23 00:00:02，固定WGS72/i模式；TEME完整状态→ITRS对SP3，参考GCRS构RAC，未平滑/删峰/滚动TLE/拟合参数。300秒577点、60秒2881点。
- 正式指标m：初始518.729191，均值625.565892，3D RMSE763.845573，采样最大2247.936538（2023-03-22T23:42:02.000000000 UTC），终点1724.639883；R/A/C RMSE=[143.05477351809108, 734.1425856527912, 155.0163051717532]。起点约519m已单列，不把所有差异算作新增传播误差。
- 验证：既有5+新增8测试通过；Vallado向量、GPS/HDR锚点、地固点自转速度、EOP缺失拒绝、实际位置/速度往返、RAC符号/范数和统计正确；SGP4错误0、无非有限/越界。正式TEME/ITRS位置往返2.982e-09m，独立GMST82位置差1.315663e-04m。CSV独立回读重算通过。
- 可复现执行：增--run-tag避免覆盖；在20261020_sgp4_repro标签重新执行300/60秒，两者状态数组完全一致、CSV字节一致，logs/20261020_reproducibility_check.json。仅因新增安全重跑入口进行复现验证，没有扩大科学范围。
- 输出：三图results/figures/20261020_sgp4_orbit_3d.png、position_error.png、rac_errors.png已逐张目视检查；CSV及states/summary/eop/tle元数据，完整说明reports/SGP4_SP3_BASELINE_2026-10-20.md。
- 异常及修复：初始IERS_B.open传Path在Astropy6.1不支持，改str，原错误日志保留。更重要是ERFA置空后只装1972年起IERS表导致1980锚点偏7.105968秒；在任何传播前改initialize_erfa=True保留早期漂移定义，全部时间测试通过，日志20261020_leap_loading_fix.json。初始失败日志未覆盖。正式运行警告仅Matplotlib/Pyparsing弃用，不涉及轨道/EOP；2100年warning属于故意越界单元测试。
- 限制：SP3xVAL/无机动确认与本窗口协方差缺失；TLE历史发布时间未知；SP3后处理参考及框架实现差异未消除。报告只给本产品差异与历史对照，不评价RK45优劣。
- 下一步：等待用户后续指令，先RK45二体周期/能量/角动量和容差收敛，再考虑J2；阻力前补实际质量/面积/Cd及姿态。今天不写完整RK45、不安装TIE-GCM、不训练。

- 最终交付检查：logs/20261020_delivery_checks.json通过；原SP3/TLE哈希不变，原63包版本均未改变，只增5包；图/CSV/标准结构/脚本/报告/测试均存在且真实路径在工作区内。已停止当天工作。

## RK45两体轨道阶段（实际UTC见交付日志；不擅自改为下一日期任务）
- 目标：仅中心引力+RK45，理想圆轨道数值验证后，接入真实Swarm-A原生P/V单历元自由传播；保留SGP4。
- 已读取AGENTS/STATUS/WORKLOG及研究/验证方案、SGP4报告；复用既有SP3、冻结EOP/闰秒、完整状态转换和RAC模块。核验NGA WGS84 GM=3.986004418e14 SI，测试半径6378137+400000 m；查SciPy1.15.3官方RK45接口。未安装依赖、未下载数据、未实现其他摄动。
- 新增src/orbit/two_body.py、rk45_propagator.py、scripts/run_rk45_two_body.py、tests/test_two_body.py、reports/RK45_TWO_BODY_BASELINE.md；更新STATUS/本日志。积分器接收通用rhs，输出稠密采样与内部接受步，显式向量atol，检查成功到达终点。
- 关键命令：source scripts/activate_orbit.sh；python scripts/run_rk45_two_body.py > logs/rk45_two_body_v1.log 2>&1；python -m unittest discover -s tests -v > logs/rk45_two_body_tests.log 2>&1。重跑使用新--run-tag，禁止覆盖旧目录。
- 实验与验证：5组圆轨道10圈、解析周期/位置/状态闭合/比机械能和比角动量；基准周期误差3.92993e-7 s，单圈位置闭合0.003185124 m，采样能量漂移1.51219e-9、角动量漂移7.56097e-10；收紧容差、减步长均改善。独立门限通过后才读取Swarm真实初态并传播。
- 原生SP3 P/V而非未来差分速度：初始惯性速度7639.362695 m/s，地心距离6827080.934718 m，完整转换往返位置1.16e-10 m、速度8.48e-10 m/s；仅t0初始化，其后无SP3反馈。48小时2881点，均差2282136.241546 m、3D RMSE2629254.101844 m、终点/最大4538129.203999 m。1/3/6/12/24/48小时结果见summary和报告。
- 数值与物理区别：rtol1e-10、atol1e-3 m/1e-6 m/s、max_step30 s，接受5764步/nfev34586/本次积分0.912 s；更严解与基准最大位置差4.198266 m，远小于与SP3的模型差，不是严格误差界。SGP4与RK45不同初态和受力，不能评价积分器优劣。
- 六张原始结果图、逐点误差/圆轨道守恒CSV、states/circle NPZ及summary/preserved_inputs保存；比较图已目视检查。17项测试通过（含旧13项），另回读CSV重算/时间网格/量级检查通过，原始数据与SGP4产物哈希不变。全部路径位于唯一工作区。
- 问题：SP3事后参考/协方差与机动信息不足、TLE当年可用性不明，保留既有限制；没有虚构数据。读取git状态发现当前工作区不是Git仓库，没有初始化或变更版本管理。当前无阻断问题。
- 下一步：等用户授权J2阶段，新增独立加速度函数和验证，保持本次基准；质量/面积/Cd在阻力前补充。没有执行J2/阻力/TIE-GCM或训练。

## J2摄动阶段（按用户下一阶段指令，实际UTC见交付日志）
- 目标：只加J2，在同SP3 P/V初态、同积分设置下与两体做受控比较；不开展阻力、TIE-GCM或AI。
- 开始检查：读取AGENTS/STATUS/WORKLOG、RK45两体报告和轨道验证方案，检查two_body/rk45_propagator/frames/metrics。确认各输出目录真实目标位于唯一工作区。
- 参数/原理：核验巴黎天文台IERS常数表与IERS TN36印刷页18：同μ3.986004418e14、J2参考半径6378136.6 m、zero-tide名义J2=1.0826359e-3。独立核对Orekit13.0.3分量公式（未安装/运行Orekit）；参考HTML/PDF/官方Java总量约3.05MB保存docs/references/j2/，sources.json含来源/状态/大小/SHA256。无轨道数据重下载。
- 实现：独立j2_acceleration与势能、固定轴能量/h轴向分量；EarthFigureAxis将ITRS figure Z经ERFA c2t06a的TT/UT1/极移/岁差章动转入GCRS，60秒预表插值归一化，拒绝外推；不等同CIP或瞬时omega，未加dX/dY（与Astropy相同）。模型装配通过make_state_derivative，未改旧积分器或旧成果。
- 独立验证：新5项+旧17项共22项测试通过。赤道/轴上符号、r^-4/量级、势能负梯度、独立分量公式/旋转协变、固定轴完整能量与轴向角动量、节点进动、轴变换/插值均通过。固定轴能量漂移2.93296e-9、轴向h漂移1.46434e-9；RAAN -4.145009913 vs理论-4.127638009°/天，差0.420868%，一阶近似门限1%。未错误要求两体能量或完整h矢量守恒。
- 正式实验：起点2023-03-21 00:00:02 UTC，仅单历元原生P/V，完整ITRS→GCRS，无未来拟合/中途更新；48小时2881点，A/B正式rtol1e-10、位置atol1e-3 m/速度1e-6 m/s、max_step30 s均一致。A状态与旧两体逐元素相同。
- B结果(m)：起始1.16e-10，均差13053.035780，3D RMSE16157.482587，最大34991.847009（2023-03-22 23:44:02 UTC），终点33772.321699；RAC RMSE430.117159/16150.018370/236.958701。1/3/6/12/24/48h=632.849192/646.057538/1066.086777/5821.364406/13249.683833/33772.321699 m。
- 比较：RMSE降低99.385473%、终点降低99.255810%；2880个非起点采样改善，不外推全部连续时刻或其他卫星。沿轨占残余MSE99.907628%，仍长期积累；约93.18%的绝对MSE减少来自沿轨。不能将剩余差直接认定为阻力。
- 数值/计算量：B紧解rtol1e-12、位置atol1e-5 m/速度1e-8 m/s、max_step15 s与基准最大位置差4.094350 m/速度0.00457118 m/s，满足预设10m门限；不是严格误差界。A/B均5764步/34586次函数调用，3次积分中位0.902199/3.762573 s，计时不含轴构建/坐标变换/绘图。轴中点插值方向最大差5.26412e-14、加速度差1.23369e-15 m/s²。
- 命令：source scripts/activate_orbit.sh；python -m unittest discover -s tests -v > logs/rk45_j2_tests_v1.log 2>&1；python scripts/run_rk45_j2.py > logs/rk45_j2_v1.log 2>&1。重跑用新--run-tag；环境复用.venv310，无安装。
- 文件：新增src/orbit/j2.py、scripts/run_rk45_j2.py、tests/test_j2.py、reports/RK45_J2_BASELINE.md；六图/两个CSV、experiments/rk45_j2_v1/{states.npz,fixed_axis_validation.npz,summary.json,accelerations.json,preserved_inputs.json}、参考源和logs检查日志。更新STATUS/WORKLOG。六图均目视检查，CSV/NPZ独立回读重算与RAC范数核对通过，原始轨道/EOP/旧实验等62文件SHA256不变。
- 问题/处理：检查时误用不存在的Astropy内部gcrs_to_itrs_mat产生ImportError，随后查真实分步实现并采用等价公开ERFA算法、Astropy对照测试，说明保存在logs/rk45_j2_axis_implementation_note.txt。网页工具部分来源失败；IERS PDF/常数HTML/官方Java在项目内直接下载200成功；不依赖未获取NASA资料。系统无pdftotext且环境无PDF解析库，未安装；用只读zlib查看PDF文本流确认常数及zero-tide标注。确认IERS对TCG/TT兼容μ的细节，报告明确原牛顿框架约定尚未升级，不宣称米级物理精度。
- 限制与下一步：SP3参考不是真值、事后初态、无机动/协方差资料；更多重力/潮汐、阻力、第三体、辐射压尚缺。等用户下一指令；阻力前补质量/姿态面积/Cd和时空密度/相对风速验证，校准用t0前数据。到此停止，不实现后续模型。

## 大气阻力建模与TIE-GCM2.0准备（实际UTC见logs/drag_tiegcm_delivery.json）
- 任务边界：建立可替换密度/风/气动参数的独立阻力模型；核查Swarm实际参数；准备2.0 Linux并验证官方默认算例。保持旧SGP4/两体/J2/FourCastDEN与原始轨道不变，不做真实卫星阻力精度比较、2023 TIE或多日预热/长期训练。
- 开始读取AGENTS/STATUS/WORKLOG、J2/两体报告、旧TIE准备/轨道验证设计；检查目录真实目标。磁盘空闲约719GB，系统无Fortran/MPI/NetCDF开发栈/csh。预检及原始文件保护哈希logs/drag_tiegcm_preflight.json。
- Swarm核查：ESA事实页的473kg是发射值，未采用。列举官方SC_xDYN/Sat_A与STRxATT/Sat_A目录，取得SC_ADYN0601三天（各3.6MB左右），含HDR/CDF/DQC；取得DNSAPOD0301三天共418465字节，ZIP CRC/SHA与安全路径检查通过。STR姿态只确认同期3文件存在，各约2.77MB，未下载。
- 动态CDF：m_SC确为kg，03-21范围400.337—400.447、03-22 400.341—400.454、03-23 400.331—400.459；正式不确定度未提供，范围不当误差。面积字段A_head/right/left/down为3分量轨道系截面相关向量，有负分量，几何/姿态/遮挡/法向约定待核验。dt_thr>0记录03-21/22为150/59条，f_thr仍全0，不能假定没有姿态控制或净推力；Flags_Platform/Flags_q含非零值，03-22有42s最大间隙，尚未解码。质量/姿态/推力规范仍是实星阻力门槛。
- DNS：CDF实读每天2880点、UTC30s、validity全0，kg/m³；三天density范围约9.05e-13—3.47e-12，具体按日见日志。它来自POD且与SP3共享GPS/动力学信息，不当独立真值或全球密度场；未用于传播或拟合。日志logs/swarm_dns_cdf_audit.json、swarm_dynamics_summary.json、swarm_drag_parameter_findings.json，原包路径/哈希data/raw/swarm_drag/*manifest.json。
- 来源障碍：ESA几何/热光学PDF403，TUD模型站直接超时，未绕过；公开研究指出需气动/气体表面模型与姿态，未选择现成Cd/β。新增docs/SWARM_DRAG_PARAMETERS.md完整区分查到/未核验内容。未用未来SP3拟合参数。
- 阻力实现：src/orbit/drag.py、src/atmosphere/density_interface.py；rho/Cd/A/m SI验证，完整GCRS→ITRS位置/速度后减地固中性风，再仅旋转物理加速度回GCRS。共转为ITRS风0，不重复扣omega×r。DensityQuery提供UTC/ITRS/WGS84经纬高；密度、风、姿态面积/Cd回调独立，不把力模型写入积分器，不内置Swarm默认参数。
- 阻力验证：tests/test_drag.py新增6项，最终全套28通过（logs/drag_tests_v2.log，先前27项日志保留）。覆盖零密度/零相对速度、方向和线性比例、单位量级/非法输入、地固共转点完整速度变换/风/面积回调及轨道能量-功。合成演示m100kg/A1m²/Cd2.2/rho1e-12，400km/3圈，全部明确非Swarm。比能变化-72.335582368 J/kg，比功-72.337376235，相对差2.47986e-5；更严解位置最大差0.00523623m。实验、能量CSV/图/运行日志见drag_synthetic_v1前缀，reports/DRAG_MODULE_VALIDATION.md。
- Python依赖：.venv310无pip模块（未使用全局安装），改既有uv精确指定项目Python，dry-run确认仅新增cdflib1.3.6，其他包复用；新锁configs/requirements-drag-20261019.lock.txt。
- TIE安装预检：micromamba2.9.0官方包元数据/SHA匹配后安全提取单个二进制，未执行下载脚本。解算74包总252214893字节、最大60389645字节、解压预算4GB，资源充足。首次create发生外部环境登记副作用，详见下段。随后download-only、逐项审计包post-link（只写PREFIX消息），对既有项目前缀offline install成功；无全局包变更。
- 路径隔离异常（不能隐瞒）：micromamba create在初始阶段向/root/.conda/environments.txt登记本项目.envs/tiegcm行，违反唯一工作区约束；发现后暂停并kill安装进程，未擅自清理外部文件，已异步请求用户仅移除该行的授权。查看官方2.9.0 install.cpp确认register_env仅创建分支触发；改为项目内手动conda-meta/history后install（create_env=false），外部登记文件前后SHA与mtime不变。相关logs/tiegcm_registry_incident.json、tiegcm_safe_install_registry_check.json及脚本备注已留档；当前清理仍待明确答复，不把沉默当同意。不重设HOME，不修改其他项目。
- TIE环境：.envs/tiegcm，GNU12.4.0/OpenMPI5.0.8/NetCDF-C4.9.2/Fortran4.6.1/ESMF8.6.1；configs/tiegcm-stack-explicit.txt和logs/tiegcm2_stack_manifest.json固定包/可执行哈希。脚本activate_tiegcm/prepare_tiegcm_environment/install_tiegcm_stack均项目路径；源码355文件与官方2.0原包逐字节相同，logs/tiegcm2_source_integrity_current.json。
- 编译记录：build_attempt1 theta秩错误，补theta(*)声明；attempt2旧NetCDF F77不同秩错误，审查长度/ABI后仅nchist.o允许旧接口秩差，不全局屏蔽；attempt3非法BOZ→REAL，改整数位型TRANSFER到binary64；attempt4 mud参数iprm16/17，修为17匹配COMMON/被调用定义；attempt5成功链接。三个补丁configs/patches/tiegcm2_gfortran12_*.patch只写构建覆盖层，原third_party树不动；编译有旧边界/时钟偏差警告，未声称全科学移植验证。新构建脚本可生成完全一致覆盖层，日志tiegcm_build_overlay_repro.json。
- 默认资产：3个官方5°启动/GSWM文件总64772708字节，无需认证且HEAD/GET200、大小/SHA/NetCDF结构通过，data/raw/tiegcm2_support/manifest.json。此前源码来自官方GitHub公开标签，此次不为旧表单填写邮箱或绕过注册；仅表单资源未来需用户操作。保持2.0，不以3.0替代。
- 启动异常：nf-config --all包脚本有未定义all函数，改用--version/--flibs/--fflags；/usr/bin/time不可用，改Python计时/限时；OpenMPI5无osc=pt2pt导致MPI_Init错误14，检查组件改rdma；单rank10分钟例在首步60s限时未完成，保留日志/部分文件，不声称单rank成功。4rank/10步例2.270261s正常退出，然后按实测资源预算运行官方2002默认单日，300s墙钟上限，未启动长期仿真。所有MPI临时路径工作区内，TCP/self传输、PMIx hash、无GPU。
- 默认单日真实结果：2002-03-21→22、5°、60s、4rank、1440步，returncode0/NORMAL EXIT，墙钟152.248519s。原默认常量F107/F107A70、POWER18/CTPOTEN30及GSWM；未使用2023驱动。主历史2时刻/次历史24小时样本，两个NetCDF共226636752字节，experiments/tiegcm2_default_1day_v1；logs/tiegcm2_default_1day_v1{.log,_resources.json,_netcdf_audit.json}。资源max_launcher_rss_kb不能当MPI全进程内存总峰值。
- 输出核验：DEN在ilev且g/cm³→kg/m³乘1000，ZG同ilev/cm→m乘0.01，每列高度递增且DEN正/有限。TN/UN/VN在lev，顶层约1e36填值，由于float32/metadata float64导致netCDF4自动mask警告，最终检查按dtype显式mask，并确认只有顶层padding。TN有效147.721—788.829K；默认DEN全垂直域1.257e-13—1.199e-6kg/m³。ZG顶448.964—513.086km不能保证实际Swarm椭球高460.312—489.989km全覆盖；不得外推，也不能默认模型ZG等于WGS84椭球高。
- 可视化：默认2002-03-22 00UTC、400km原生ZG逐列log-linear无外推图/NPZ（非2023），密度3.794e-13—9.357e-13kg/m³；源码整理scripts/plot_tiegcm_demo.py、元数据logs/tiegcm2_default_demo_map.json。两张新图均目视检查；合成阻力与默认模型结果均明确标注，不冒充真实预测。
- 短例重复执行：新增build-tag/默认4rank安全入口后重跑10分钟。主历史双精度未逐位一致，初始严格断言失败保留；差仅TN3.07e-12K、UN/VN1.29e-10/7.91e-11cm/s，时间和次历史float32 DEN/ZG完全一致。后验数值诊断一致，不宣称官方benchmark或位级确定性，logs/tiegcm2_smoke_repro_check.json。
- 新交付文档：docs/SWARM_DRAG_PARAMETERS.md、TIEGCM2_EXECUTION_PLAN.md、DENSITY_COMPARISON_DESIGN.md；reports/DRAG_MODULE_VALIDATION.md、TIEGCM2_ENVIRONMENT.md；旧计划/报告保留。更新AGENTS以记住禁止create外部登记和物理/接口约定，更新STATUS/本日志。bash语法/py_compile检查通过，旧实验/源/原始轨道保护哈希无差异，环境/代码/实验目录无外指符号链接。
- 复现关键命令：source scripts/activate_orbit.sh；python -m unittest discover -s tests -v；python scripts/run_drag_synthetic.py --run-tag 新标签。TIE source scripts/activate_tiegcm.sh；python scripts/build_tiegcm2_workspace.py --build-tag 新构建；make -j2 -C experiments/新构建 all；python scripts/run_tiegcm2_smoke.py --build-tag 新构建 --run-tag 新运行 --ranks 4 [--minutes 1440]；Python检查脚本inspect_tiegcm_outputs.py按运行tag读取。所有新目录拒绝覆盖。
- 下一次：先解码SC动态/姿态/推力和验证几何/Cd/质量不确定性，再制定实星参数协议；TIE需官方2015后IGRF更新、2023完整驱动/初始场与spin-up/顶高验证，当前未执行。B/C仅换密度，共同参数/风/引力/积分一致，未来参考不得用于反向拟合。完成本任务后停止；外部登记行清理仍待用户明确授权。


## 工作记录：TIE-GCM 2023适配准备（本次最新状态；系统日期2026-10-19）
- 官方固定提交84185ee0b97307567c78e32ce85643b48a5cc1a9 apex覆盖层已编译链接，experiments/tiegcm2_apex2023_v1；源码实际本来为apex.F90，首次文件名断言失败保留后修正。来源/新旧源/补丁SHA在apex_provenance.json，原third_party树不变，链接无重复apex符号。
- 官方更新含2020/2025主场及2025—2030SV；2023系数插值可用，NCAR的2020系数精度与NOAA DGRF2020小数位不完全一致，不宣称逐项完全相等。独立球谐势梯度核对feldg最大1.956e-5 nT差，验证算法而非独立观测/系数认证。
- 新10分钟2002默认4rank例正常退出2.269776s，不是2023结果；新旧DEN最大差6.939e-18g/cm³、ZG4cm，未要求逐位一致。报告reports/TIEGCM2023_APEX_VALIDATION.md。
- 2023驱动data/processed/tiegcm2023/gpi_20230312_20230325.nc：14日/112条Kp，valid03-14—23，Fobs及中心81日F107A，全部Kp/ap/Ap definitive，太阳API无逐条质量旗标。静态/NetCDF回读及实际rdgpi/getgpi消费者通过，未积分。报告reports/TIEGCM2023_DRIVERS.md，audit/sourcehash在logs；Ap日均一致。使用未来中心平均、事后地磁/姿态/IGRF资料，全部标hindcast。
- 实际util功率/电势公式不同于gpi旧开头注释；真实配置要禁用固定KP/F107/F107A/POWER/CTPOTEN覆盖，GPI日期越界主动拒绝。首次消费者忘设rd_kp、传86400秒日志保留并修正；重复独立读取通过，不是2023仿真。
- 初始化源码支持SOURCE_START选择旧源记录、START_YEAR/DAY设置目标初始日历；尚未实测2023日历适配/启动。3/7天方案docs/TIEGCM2023_INITIALIZATION_SPINUP.md待授权，未运行。当前可准备有限2023启动诊断，不能认为已有可信2023密度。
- 高度风险docs/SWARM_TIEGCM_HEIGHT_COVERAGE.md：真实2023覆盖率N/A；WGS84与ZG基准未闭合、可能超顶，禁止外推。新增保守8角stencil覆盖率检查，不是完整读场/坐标接口。
- 新取得3天STRAATT，保留CRC/SHA清单；3月22日80条/23日10条NaN四元数；q明确S/C→ITRF但标量顺序/符号/机动code4未核实。质量约400.3—400.5kg有记录，无正式sigma；面积投影、Cd和平台/推进器定义仍缺。补充docs/SWARM_DRAG_PARAMETERS_SUPPLEMENT.md。
- A/B/C/D新协议docs/ORBIT_DENSITY_EXPERIMENT_PROTOCOL.md；C/D只换密度，共同风/其他力/参数/初态，不用未来SP3拟合。当前不能开展真实阻力精度结论。
- 本次31项自动测试通过logs/tiegcm2023_all_tests.log；659既有源/实验/数据/报告文件SHA未变logs/tiegcm2023_preservation_check.json；无环境安装、无3/7天spin-up、无2023模型积分、未触碰外部登记记录。
- 下一入口：阅读六份新文档和日志；待用户授权后仅运行有资源上限的2023日历/驱动短段验证，再决定spin-up；并索取/核实ESA产品定义、Cd和面积/机动。当前任务结束停止。

关键复现命令：source scripts/activate_tiegcm.sh；python scripts/prepare_apex2023_build.py（新构建/已生成覆盖层元数据）；make -j2 -C experiments/tiegcm2_apex2023_v1 all；python scripts/run_tiegcm2_smoke.py --build-tag tiegcm2_apex2023_v1 --run-tag 新标签 --ranks 4；python scripts/check_tiegcm2023_gpi_consumer.py --log-tag 新标签（仅文件读取/插值）。source scripts/activate_orbit.sh；python scripts/prepare_tiegcm2023_drivers.py（拒绝已有输出目录）；python -m unittest discover -s tests -v。
新增脚本prepare_apex2023_build.py、prepare_tiegcm2023_drivers.py、check_tiegcm2023_gpi_consumer.py；coverage.py/test_tiegcm2023_preparation.py；六份报告/设计、官方apex补丁、驱动NetCDF、姿态资产及审计日志。未新增依赖；沿用.venv310和.envs/tiegcm。NOAA HTTPS容器TLS失败、ESA PDF403、GFZ年文件404均如实保留，网页可核查不等于本地文件下载成功。


## GitHub仓库提交准备（2026-10-19，最新）
- 按用户要求在唯一工作区内建立.git，分支main，origin=https://github.com/hhtbbc/261016project.git；无强推、无其他仓库改动。
- 已提交自研代码/测试、文档/报告、配置/补丁、图表/CSV、轻量实验与审计记录；.gitignore排除环境/缓存/临时、原始数据、第三方完整树、模型权重及编译/大状态文件，全部原文件仍在本地。资产清单configs/external-assets.json列出566文件共6221218821字节；并非完整数据备份。
- 增加docs/REPOSITORY_GUIDE.md、README最新入口与Orekit官方原LICENSE/NOTICE；Git提交身份仅项目内配置hhtbbc/254247411+hhtbbc@users.noreply.github.com，无全局Git配置修改。
- 首次push失败：VS Code认证socket ECONNREFUSED、GitHub No anonymous write access / Authentication failed；本地日志logs/github_push_initial.log。没有可用SSH客户端/agent工具。**尚未推送成功**，等待用户在服务器/VS Code恢复GitHub写入认证，不能将公开只读访问当作写权限。
- 完成常见凭据模式/文件体积/外指链接扫描，未发现命中；仅为发布检查，未重跑物理仿真，现有31项测试日志保留。归档参考及原始补丁有既存空白告警，未改写原资料。
- 下一入口：恢复认证后source scripts/activate_orbit.sh；git push -u origin main；比对git ls-remote origin refs/heads/main与git rev-parse HEAD，然后补记成功状态。当前科研阶段和未解决物理条件不变。


## GitHub推送成功（2026-10-19，最新）
- 用户恢复登录后，旧会话仍引用失效认证socket；只在本次Git进程环境中改用同一用户的当前有效VS Code认证通道，未修改全局配置/存储凭据。
- git push -u origin main返回0；首次成功的本地与远端main均为b6c284cb181a83b48688f4bdbc18e8b4132ac69f，已实际比对。目标https://github.com/hhtbbc/261016project。
- 本条及仓库说明补记一并提交推送；最终HEAD/远端一致性记录本地logs/github_push_verification.log。科研代码/数据/实验未改，原始数据、模型、环境等继续留在本地。
- 推送已完成，后续科研任务仍等待用户指令。


## 2023首次真实日历启动验证（2026-10-19，最新）
- 用户只授权一次10分钟；已执行且停止：experiments/tiegcm2023_startup_10min_v1，START_YEAR2023/DOY77，SOURCE_START80 0 0只读2002初猜；4rank、60秒、10步、5°，未修改原源码/restart，未下载/安装环境。
- returncode0、NORMAL EXIT，墙钟2.396588s，采样进程树RSS峰987189248字节（共享页重复计入/可能漏瞬时峰），两NetCDF67015120字节；60s超时/16GiB合计RSS/8GiB进程地址/512MiB输出/10GiB余盘门槛未触发，退出无残留模型进程。
- 日历输出2023-03-18 00:00/00:05/00:10，day77/calendar_advance1。apex更新对象实际调用年份2023；GPI首步实际请求2023/77/60s。10个分钟日志/5与10分钟主次历史驱动核对通过，最大double差2.8422e-14，Kp2、POWER27.03880839GW、CTPOTEN48.2kV；00:10 F107137.07058677/F107A161.80066164。
- 关键启动限制：t=0仍继承restart F107/F107A70、POWER18/CTPOTEN30，Kp缺失；从首步60s才用实际2023 GPI。不得将t0当2023驱动/平衡场，也不是固定配置覆盖。原日志CTPOTEN有旧Volts误标签，NetCDF/公式为kV。
- DEN/ZG/TN/UN/VN/主成分基础检查通过：DEN全垂直域1.34999648e-13—1.19784682e-6kg/m³；TN147.773—787.067K；高度递增。5/10分钟顶高449.03812—510.97656/449.09100—512.38628km，仍有Swarm超顶风险。TN/风顶层padding显式掩码；成分顶层有值，不套同一掩码，主要mmr和≈1。
- 相同apex.o独立subsol函数核对Astropy太阳/EOP通过（不是第二次模型运行/不是运行内太阳打点）；最大纬/经差0.00076531/0.00771561deg。原整数年apex初映射/分数年推进和太阳近似保留，未声称完整科学验证。
- 新脚本run_tiegcm2023_diagnostic.py、audit_tiegcm2023_diagnostic.py、check_tiegcm2023_solar.py、plot_tiegcm2023_diagnostic.py；新4项门禁测试，合计35测试通过。一次launch_once拒绝同目录再次启动，所有新产物拒绝覆盖。
- 首次静态错要求restart含N2、首次审计错将温度顶层掩码要求套到成分、太阳探针初次缺src导入路径：均已定位修正并保留失败说明/日志，未重复模型积分。659历史保护文件SHA未变。
- 新报告reports/TIEGCM2023_STARTUP_DIAGNOSTIC.md、决策docs/TIEGCM2023_SPINUP_DECISION.md；原生ZG顶高/400km诊断图results/figures/tiegcm2023_startup_10min_v1_native_fields.png，明确NOT spun up。审计JSON/配置在运行目录；完整小日志和测试可入库，大NetCDF仍本地。
- 决策：短时启动基础工程条件通过，尚未证明跨日/续算/多日稳定性和spin-up收敛；建议另授权有限更长/跨日续算兼容性验证，3/7天仍仅候选。Swarm参数/高度基准/机动风险未解决，不运行真实阻力或spin-up。
- 本次按新增长期GitHub规则安全提交并推送main；最终提交/远端一致性见本地logs/tiegcm2023_startup_github_verification.log，认证/冲突失败必须如实报告。科研范围到此停止。

关键命令：source scripts/activate_tiegcm.sh；python scripts/run_tiegcm2023_diagnostic.py --run-tag tiegcm2023_startup_10min_v1（静态）；同命令加--execute（本次唯一模型启动，已完成）；python scripts/inspect_tiegcm_outputs.py tiegcm2023_startup_10min_v1；python scripts/audit_tiegcm2023_diagnostic.py --run-tag tiegcm2023_startup_10min_v1；python scripts/check_tiegcm2023_solar.py --run-tag tiegcm2023_startup_10min_v1（仅函数）；source scripts/activate_orbit.sh；python -m unittest discover -s tests -v（35通过）；python scripts/plot_tiegcm2023_diagnostic.py --run-tag tiegcm2023_startup_10min_v1。此处记录用于接续，不授权重跑已消耗的模型运行。


## 2023跨日/Restart静态阻碍（2026-10-19，最新）
- 本次用户最多授权A连续20分钟+B1十分钟+B2十分钟；**实际启动0次**。原input.F948—960要求START与SOURCE_START时/分一致，只有日可不同。原2002场仅80 0 0，目标77 23 50不合法；将SOURCE_START改80 23 50也没有可读记录。没有修改原源码/重标时间/拼接状态/伪造_NM，也未追加预积分。
- 已检查data/experiments全部13个带mtime NetCDF，无23:50完整primary；logs/tiegcm2023_restart_inventory.json。可执行、GPI与原场SHA匹配前次成功诊断，logs/tiegcm2023_restart_asset_check.json。旧659保护文件与前次2023两NetCDF SHA不变，logs/tiegcm2023_restart_preservation.json。
- primary完整结构34项：当前预报/诊断状态、10个_NM和6个下边界，float64；原文件结构合格不代表续算数值已验证。次历史不够。官方continuation路径是省略SOURCE、从OUTPUT按START检索完整主历史、保留initial_year/day/mtime并append；未来在独立目录使用完整checkpoint字节快照且保留原B1，不能只靠显式SOURCE重置origin就声称严格等价。
- 新增src/atmosphere/restart_validation.py、tests/test_tiegcm2023_restart.py（7测试）；scripts/run_tiegcm2023_restart_validation.py是**仅静态准备入口，没有模型启动功能**，输出experiments/tiegcm2023_restart_static_v1/{static_audit,comparison_rules,tolerance_sensitivity}.json；A/B1/B2均DRAFT_NOT_RUN。全套42测试6.763s通过，logs/tiegcm2023_restart_all_tests.log。
- 预注册float64 rtol1e-10/float32 1e-6及按SI物理量的atol；算术ULP敏感性检查而非模型数值敏感性实测。连续与分段实际DEN/ZG/TN/风/成分误差、跨日稳定性均N/A。只生成状态CSV与输入推导驱动期望CSV，未做伪零差图表。零点期望F107141.04375、F107A161.7550154321、Kp1.5、POWER22.3223714449GW、CTPOTEN39.3kV，尚非模型读取记录。
- 报告reports/TIEGCM2023_RESTART_VALIDATION.md、决策docs/TIEGCM2023_SPINUP_READY.md。阻碍为合法起始状态，不是资源已超限；三段预计约260MiB输出、各数秒，预算已登记但未实测。
- 下一步优先提供/取得合法23:50完整主历史；如需从现有初猜生成，建议另授权一次2002默认00:00→23:50准备运行，1430步/4rank、只存完整主历史初末约34MB、预计151s，墙钟上限申请300s。它是额外准备启动、超过本次最多3次及90s限制，未运行。不能宣布多日spin-up就绪。
- 按长期规则提交/推送本次静态结果；实际HEAD/远端核对见本地logs/tiegcm2023_restart_github_verification.log，失败不得声称成功。本次科研工作停止，等待解除源时刻阻碍；不运行spin-up/Swarm真实阻力。

本次关键命令：source scripts/activate_tiegcm.sh；读取input.F948—960、rdsource.F35—65、nchist.F479—488/1826与fields.F；python scripts/run_tiegcm2023_restart_validation.py --run-tag tiegcm2023_restart_static_v1（只静态，无--execute）；python -m unittest discover -s tests -v（42项）；原场/可执行/GPI SHA及13份NetCDF时标只读扫描。新输出拒绝已有run-tag；当前不是完成了模型续算执行器。


## 2023合法23:50检查点与跨日连续诊断（最新）
- 按最新授权仅一次2023-03-18 00:00→03-19 00:10积分：experiments/tiegcm2023_crossday_24h10_v1，4rank/5°/60s、1450步，returncode0、4条NORMAL EXIT，墙钟155.014390s。没有续算分支/额外重试/3或7天spin-up。
- 使用原合法SOURCE_START80 0 0与目标77 0 0；连续START/STOP/HIST相接序列配合MXHIST_PRIM1，模型原生写出四个单记录完整primary（00:00、23:50、次日00:00、00:10）；次历史仅末3时刻。primary_002.nc即合法23:50独立checkpoint，16993204B，SHA d0aab5804eeab7680977f0fa9ad1de165600fd884bde2ddc1e0c6754c5ab9a4f，无未来记录，无裁剪/重标/伪造_NM。
- 检查点34项float64状态/前一时间层/下边界、维度/单位/有限值/时间属性通过；year2023/day77/mtime77 23 50、initial_year/day/mtime2023/77/(77 0 0)。源码continuation输入前提成立，但实际恢复与连续/分段一致性仍未测试。未来只能对完整checkpoint副本原生无SOURCE续算并保留原文件。
- GPI实际跨日通过：00:00 F107141.04375、F107A161.755015432099、Kp1.5、POWER22.3223714448845GW、CTPOTEN39.3kV；145个独立runtime打印和3目标时刻主/次历史核对通过，double差最大2.8422e-14。冷初始echo仍带F10770/旧iter115200，暖态iter112310/112320/112330与日历一致，未改初始元数据。
- DEN全域9.4387654e-14—1.19825849e-6kg/m³、正有限；ZG逐列递增；TN有效147.417—1108.968K；主要mmr约和1；TN/风及_NM顶层padding显式mask，34主状态无NaN/Inf，日志无异常模式。末3时刻顶高545.36448—677.24912km范围，较冷场抬升；不是03-21—23的Swarm实际覆盖率，ZG/WGS84未核实，不能宣称沿轨查询全有效。
- 峰采样进程树RSS990973952B≈945.07MiB（共享页重计/可能漏瞬态），NetCDF92072344B≈87.807MiB；总输出512MiB/RSS16GiB/余盘20GiB/墙钟300s均未触发；每进程CPU300s，已替换旧60s限制；无GPU，无残留模型进程。963份旧文件哈希未变，原始2002场/可执行/GPI/apex哈希匹配，冷初始34字段与此前诊断逐位相同。
- 新run/audit/plot_tiegcm2023_crossday.py、src/atmosphere/tiegcm_drivers.py与8项新测试；全50项6.582s通过。报告reports/TIEGCM2023_CROSSDAY_DIAGNOSTIC.md、方案docs/TIEGCM2023_RESTART_NEXT_STEP.md；配置/审计/资源/未来分支草案JSON在运行目录；真实驱动CSV/图在results，原始NetCDF留本地。
- 下一步需新授权两个10分钟原生continuation分支B1（23:50→00:00）、B2（00:00→00:10），只比较本次保存的共同时刻；禁止把包含未来记录的连续参考放进可写OUTPUT。尚不宣布spin-up收敛/多日工程全通过，Swarm气动/机动/高度基准风险仍在。本次停止，安全GitHub同步结果见本地logs/tiegcm2023_crossday_github_verification.log。

关键命令：source scripts/activate_tiegcm.sh；python scripts/run_tiegcm2023_crossday.py --run-tag tiegcm2023_crossday_24h10_v1（静态）；同命令--execute（本次唯一积分，已完成）；python scripts/audit_tiegcm2023_crossday.py --run-tag tiegcm2023_crossday_24h10_v1（只读）；source scripts/activate_orbit.sh；python -m unittest discover -s tests -v（50通过）；python scripts/plot_tiegcm2023_crossday.py --run-tag tiegcm2023_crossday_24h10_v1。新产物拒绝已有run-tag，运行独占launch_once。没有环境安装/下载/原源码修改。Git提交/推送按照长期安全规则进行，实际成功以最终HEAD核对日志为准。

## 2026-10-19：原生continuation B1门禁失败，停止B2
目标：复用23:50完整primary验证B1/B2，无24h重跑。新增run_tiegcm2023_continuation.py及6项测试，生成独立配置、冻结容差、资源/驱动/状态审计。activate_tiegcm环境4rank/5°/60s，实际仅B1一次10分钟，2.183秒，采样RSS932.43MiB，正常退出。34项primary有28项超差；TN最大差0.442936K、VN1.362064m/s、POTEN9.452503V；DEN最大差3.878842e-12kg/m³、ZG368.6m。初始副本与原件SHA一致、989项既有文件未变；10步及实际GPI核验通过。全套56测试通过，原生数值等价失败，B2未创建未执行，不重试。
关键命令及逐项指标见reports/TIEGCM2023_CONTINUATION_VALIDATION.md、experiments/tiegcm2023_continuation_v1*/和results/metrics/tiegcm2023_continuation_v1_B1_errors.csv；图results/figures/tiegcm2023_continuation_v1_B1_errors.png。保留旧记录并更新SPINUP_READY/STATUS/AGENTS/README。源码发现首步重建未序列化磁坐标势/电场的不同路径，仅为候选原因，未改原源码或运行推测修复。下一步待授权诊断首次分歧，不开展spin-up。任务成果按规则提交推送，提交哈希以Git及最终汇报为准。

## 2026-10-19：Restart原因分析与连续spin-up设计
阅读长期规则/进度/跨日及B1报告、初始化方案；使用rg/sed只读追踪rdsource/advance/pdynamo/ionvel/GSWM/历史输出；原始树与有效构建相关源哈希归档。确认phim3d等6个native数组未存primary，首步pefield与pthreed映射/极区/上下边界处理不相同，不能宣布唯一根因。复核可执行/apex/GPI/初场及23:50SHA匹配；独立GpiDriver对DOY73—82每分钟全部可查询。NetCDF读取数组长度时库给出missing_value不能安全转dtype的提示，未用于有效性判断、未修改数据；预算只取nbytes，实际科学分析必须按dtype显式掩码。
新增报告reports/TIEGCM2023_RESTART_ROOT_CAUSE_ANALYSIS.md、方案docs/TIEGCM2023_CONTINUOUS_SPINUP_PLAN.md及静态审计JSON。新积分0/新编译0/新补丁0，所有旧模型结果保留。用现有1450步155.014390秒和真实每帧负载计算：7210/12970步约770.80/1386.58秒，约2.471/2.571GB NetCDF负载；设计每支4GiB生成上限、wall1800/3000秒、RSS16GiB，需另授权。共同290帧10分钟输出覆盖SP3终点+2秒；设计原生/几何高度/沿轨密度、温度/风/组分、初态独立性分层验证。不把3/7相近当科学真值。下一步建议单次连续S3先行、Restart探针评审限时并行，均不自动执行。Git提交和推送以最终核对为准。

## 2026-10-20收尾：S3单次连续多日TIE-GCM
实际模型执行UTC见日志为2026-10-19 08:58:34—09:11:41。本次授权最多1次，实际1次，目标DOY77—82共7210步；原源码/二进制/驱动/初场及旧实验保护哈希不变。新增run_tiegcm2023_s3.py、audit_tiegcm2023_s3.py、supervise_tiegcm2023_s3.py及7项测试。按numfiles源码修正secondary滚卷13→14，记录数293/共同290不变。prepare静态通过后唯一execute；无重试、continuation、S7或轨道积分。
发现冷启动secondary在addfld前无DEN/ZG诊断，保留缺失而不是伪造数值。原监督器存在误报风险，约279.74秒在sleep点暂停其Python等待器，guardian以原预算监督同一MPI组，模型未暂停/重启；识别prterun和poll等待点的两次前置检查均在未改变进程前终止。模型正常完成后恢复原父进程获取真实returncode0，监控峰值和采样合并，事件全披露。修正仅作用监控/审计冷echo掩码，所有暖态严格检查保留；新增冷缺失/暖缺失拒绝测试。
墙钟786.805456秒，聚合RSS峰947.293MiB，NetCDF2,471,152,364B；每卷最大192,668,980B。7完整主历史及293次历史时间戳通过，实际721个GPI打印点/存储驱动最大误差5.684e-14；292有效物理帧密度正有限、ZG递增、温风/组分基础筛查通过。63测试7.229秒通过；audit独立读数据，统计/六图真实输出。450km原生ZG平均密度03-19约9.8351e-13→03-21约1.4755e-12kg/m³，不能据单轨迹证明预热收敛。20分钟抽稀P95误差0.124664%，不是10分钟误差保证。
Swarm首稿严格浮点时间选择少1端点；不改原数据/初稿，以Swarm_window_review.json用1微秒门限复核17281个10秒样本。目标顶高586.8335—741.1446km与椭球高460.3115—489.9890km分别报告，基准/8邻列未闭合，有效率N/A。
关键命令source scripts/activate_tiegcm.sh；python scripts/run_tiegcm2023_s3.py --run-tag tiegcm2023_s3_continuous_v1（静态后唯一--execute）；source scripts/activate_orbit.sh；python scripts/audit_tiegcm2023_s3.py --run-tag tiegcm2023_s3_continuous_v1；python -m unittest discover -s tests -v。新增报告S3_RUN/S3_DATA_AUDIT、docs/TIEGCM2023_S3_S7_COMPARISON_PLAN.md，全部证据在experiments/tiegcm2023_s3_continuous_v1。下一步等待授权S7，建议wall3000秒/RSS16GiB/4GiB输出，不自动运行。Git提交推送以最终核验为准，大NetCDF仅本地。

## 2026-10-20：整理10月19日工作日报
依据工作日志及S3运行/审计报告生成reports/DAILY_REPORT_2026-10-19.md。区分10月19日执行与10月20日补充验收，记录Restart候选原因、S3实测资源、数据结果、风险和下一步；未运行新实验。按长期规则同步文档。

## 2026-10-20：S7连续运行与S3/S7离线比较
开始读取长期规则/进度/S3运行审计/连续方案，核实S3全部21个NetCDF及模型/apex/GPI/原初场SHA。新增独立run_tiegcm2023_s7.py，锁定runner/input哈希，原生输出11主历史、297次历史时刻/14卷；冷echo身份严格限定，仅DEN/ZG/N2原生未计算允许N/A，冷prognostic照查，暖态缺失/NaN/负密度等拒绝。9个新增监控/防重启测试及4个比较公式测试，全套76通过。
仅一次--execute：目标2023-03-14 00:00→03-23 00:10，实际12970步/4rank/5°/60s，1382.676454秒、RSS944.566MiB、NetCDF2571233644B，returncode0/4NORMAL EXIT。独立运行器在线监督23个完成卷、结束检查全部25卷，无S3式guardian、无重试或原生续算。初始34项与S3逐位相同，公共物理配置相同。实际1297个打印时刻和NetCDF驱动核对最大5.684e-14，共同290帧完整，既有文件哈希未变。
审计/比较脚本audit_tiegcm2023_s7.py、compare_tiegcm2023_s3_s7.py、analyze_tiegcm2023_regional_trends.py全部离线；原生逐层/六纬区、固定ZG200—500km、温度/风/组分、逐时刻门禁与6h/区域趋势完成。450km全窗口密度RMSE7.6111e-14kg/m³/P95相对5.980%，0/24/48hP95为6.601/4.981/4.016%；最后24h450/475/500km仍有45/269/420个时刻区域组合失败。风矢量最大差19.223m/s通过20m/s；TN最大20.842K及主要组分不全通过。原生固定高度总体下降，少数压力层增长，保留152个变量层区域时段增长组合；OLS仅描述，非独立样本推断。
N2在接近small=1e-6数值下限处相对差巨大，附绝对差和comp.F限幅/顶中点含义，未改冻结1e-8门限或事后移除边界追求PASS。官方grid.html与addiag/diags源码核实原生ZG含义和DEN ilev，外部WGS84基准仍未闭合；沿轨查询有效率N/A，未外推补0。新增高度审查、S7运行/审计/比较报告、下一阶段决策；真实比较7张图、S7六图、分层CSV和审计JSON。
关键命令source scripts/activate_tiegcm.sh；python scripts/run_tiegcm2023_s7.py --run-tag tiegcm2023_s7_continuous_v1（prepare后唯一--execute）；source scripts/activate_orbit.sh；python scripts/audit_tiegcm2023_s7.py --run-tag tiegcm2023_s7_continuous_v1；python scripts/compare_tiegcm2023_s3_s7.py；python scripts/analyze_tiegcm2023_regional_trends.py。下一步等待授权高度登记/不同初态对照，不自动延长预热、修Restart、训练或轨道阻力传播。Git按规则仅轻量成果提交同步，实际SHA以最终核验为准。

## 2026-10-20：TIE-GCM原生密度查询接口与Swarm坐标审查
目标：只读复用S3/S7，建立可审计查询和外部坐标门禁。阅读长期规则/进度及S3/S7/高度报告，核验官方grid说明、支持目录和addiag/diags/getapex/apex/cons/lbc源码。确认变重力ZG积分和下边界登记，无法证明WGS84严格转换，未编造误差界。未修改第三方源树或既有物理数据。
新增src/atmosphere/tiegcm_density_provider.py、18项测试、validate/plot_tiegcm_density_interface相关脚本，查询按八列完整性/单调高度/正有限密度/时空边界门禁，LRU256列，with关闭文件。外部适配返回未验证，标量协议抛异常避免补0。首轮v1后增加manifest溯源/CF时间交叉检查，以v2重新进行最终离线验证，无模型启动。
命令：source scripts/activate_orbit.sh；python -m unittest discover -s tests（94通过）；python -m unittest discover -s tests -p test_tiegcm_density_provider.py（18通过）；python scripts/validate_tiegcm_density_interface.py --run-tag tiegcm_density_interface_v2；python scripts/plot_tiegcm_density_validation.py。环境.venv310复用，无安装/数据下载/仿真/轨道传播。新增报告、坐标审查、下一预热设计、原生查询CSV与性能图、审计JSON和日志，路径见STATUS最新节。
S3/S7共46原NetCDF读取前后SHA匹配，每源3个原生网格点恢复相对误差<2e-15；1000次查询全部有效（只代表构造原生测试点）。平均11.292/11.089ms、P95 15.624/15.401ms，进程累计峰RSS89.668/97.707MiB；缓存数组118784字节。线性垂直与log垂直差异P95 3.483/3.493%，全log水平时间替代差异P95约0.043/0.042%。不是准确度界或Swarm真实密度结果。
v1真实网格直接读取曾有NetCDF missing_value安全转dtype警告，读的是已核查有限内层标量；v2显式关闭自动mask并在提供器按源dtype检查填充值，最终日志无该警告。Swarm沿用冻结时间/SP3入口，窗口17281点，WGS84高460311.510587—489988.985679m；正式密度查询0次，覆盖率N/A，未以球半径/椭球高替代ZG。
剩余：官方高度/纬度参考登记、初场敏感性/预热、时序离散验证、质量/迎风面积/Cd/姿态/推进器和其他受力。后续实验只设计未执行；等待授权。GitHub同步的真实提交及远端核验见最终汇报，不预先声称推送成功。

## 2026-10-20：探索性Swarm高度映射与离线密度敏感性
目标：不改变正式拒绝行为，核查官方高度资料并执行明确PROVISIONAL的条件查询。阅读规则/进度、坐标/接口/S3-S7/气动报告。实际获取官方ZCoordinates.pdf（85756B，SHA b76e040fbfbf60e9563d199b3c380b7d442e24c7f521718635c11b75f5abe512），明确其第2页DEN在ilev；源码与实际日志确认ibgrddata=0、zbound+GSWM下边界。PDF截图工具超时、系统无pdftotext，保留工具限制说明；正文解析与原始下载成功。未安装系统工具。
新增provisional_coordinate_adapter.py（没有正式density_kg_m3方法）、14项几何/边界/正式拒绝/导数测试；全108测试通过。A=WGS84坐标近似原生，B=地心纬度/r−6371000m，C=A上7档人为偏移。所有偏移不是已知误差界。先577个5分钟点×8假设×2源=9232次，32.074秒，全条件有效；据此预算门禁通过后，仅A0/B基线执行全17281点/源，69124查询、162.686秒，峰RSS186.961MiB。高低纬/经度接缝/原生网格边界记录及每点实际采用坐标保留，29次接缝无独有大幅跳变，不作真实大气准确性结论。
S3/S7完整条件相对差P95 A6.0445%、B5.9749%，log RMSE0.048134/0.047789；偏移−10/+10km密度中位数约+17.5%/−14.8%。另做粗采样D纬度单独替换/E高度单独替换：P95约0.084%/24.1—24.3%，无新模型积分。分离垂直/水平/时间算法替代：A全轨迹P95约3.49—3.52%/0.0369%/0.0078%；隔层抽稀约0.89%，均属内部敏感性不是误差界。全球/纬带、6h、导数/尺度高度与局部预测残差均保存统计。
关键命令：source scripts/activate_orbit.sh；python -m unittest discover -s tests；python scripts/analyze_swarm_provisional_density.py --run-tag swarm_provisional_v1 --full-after-coarse；python scripts/summarize_swarm_provisional_density.py --preview；同脚本无--preview；python scripts/analyze_provisional_mapping_components.py；python scripts/audit_swarm_provisional_delivery.py。独立审计54个受保护文件前后SHA、3份SP3匹配旧审计、几何前向误差最大约5.54e-7m、历元差最大1.46e-11s；正式提供器/契约SHA与原始版本一致。
环境复用.venv310及冻结时间资料，无新依赖；主CSV47.18MB，全10秒原表留data/processed/swarm_provisional_v1（Git忽略），公开5分钟表每源2.77MB。生成三张PROVISIONAL图、两份报告、坐标更新及阻力就绪设计；配置/哈希/边界/统计/审计在experiments/swarm_provisional_v1。源码/旧场/旧结果不改；新大气积分0、新真实轨道传播0、训练0。仍缺正式参考登记、初态敏感性/高频参考、可靠Cd/面积/姿态位/机动定义，优先同起日不同合法初态设计而非直接宣称S7更准。任务结束安全提交同步，实际SHA见最终核对，停止等待后续授权。

## 2026-10-20：合成气动参数下TIE-GCM/RK45探索集成
阅读长期规则、状态、原RK45/J2/阻力和高度/原生密度/探索映射报告。新增provisional_drag_provider.py私有显式桥，复用DragForce/EarthFixedFrame和全部已有插值/求解器，不修改正式接口。冻结m400kg、Cd2.2、A1m²、β=m/(CdA)=181.8181818kg/m²及零ITRS风；A/B映射同前任务。每次RHS实际状态实时查密度，失败即抛错，三重标签PROVISIONAL / SYNTHETIC_AERODYNAMIC_PARAMETERS / HINDCAST逐记录保留。6项新增测试覆盖零密度/面积/Cd无阻力等价、方向和SI/缩放、完整速度及力向量、同状态S3/S7比例、非法密度中止及正式拒绝；全114项通过。
预检D0/D2各1h及各tight，共4次；响应2.937451m，单轨差约1.54mm，配对差0.034mm，通过预注册2cm/1%门禁。矩阵预计1560.57秒，在剩余预算内再启动D0—D4五组6h；D0/D1/D2/D4四组tight验证重要源/映射/加阻力差，不追加D3 tight。13次真实初态传播全部成功，无自动重试、重拟合、中途校正、TIE积分或训练。D0旧J2最大差8.18e-5m且原文件SHA不变。
实际D1/D2与D3/D4终点位移6.741712/7.053848m，D1/D3与D2/D4为5.818585/6.130734m；对D0约109.588—122.461m且沿轨为主，不能称预测误差。基准/tight单轨差约5.84cm，重要配对差变化2.49e-5/5.02e-5m，加入阻力响应变化1.58e-4m，冻结阈值均通过。力模1.11e-7—2.12e-7m/s²。探索SP3残差单列且不据此评真实精度，当前气动/高度/受力均不完整。
模型阶段墙钟1389.205秒/进程峰182.559MiB，低于1800s/2GiB，GPU未用。计算已完成后会话等待较长；用户“继续”后仅读结果/审计/出报告，未重新运行传播，monotonic累计等待与模型耗时分开记录。独立流式审计19.579s，45594个RHS密度和2649个输出查询全部有效，公式重算差0，旋转范数最大差7.94e-23m/s²，完整状态往返约2.98e-9m/5.40e-9m/s，抽样密度重查差0。55保护文件和3份SP3旧清单通过；41接缝邻列/2614高纬查询保留。压缩逐查询日志/NPZ约26.85MB留data/processed，不入Git。
新增run/summarize/audit/write_provisional_drag相关脚本、两报告和FORMAL_ORBIT_VALIDATION_GAPS.md；6张三重标签图、13组状态CSV、差值/资源CSV和审计JSON。复用.venv310及冻结IERS/闰秒，无新依赖。命令：source scripts/activate_orbit.sh；python -m unittest discover -s tests；OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/run_provisional_drag_orbit.py --run-tag provisional_drag_orbit_v1 --phase precheck --execute；门禁后同脚本--phase matrix --duration-hours 6 --execute；python scripts/summarize_provisional_drag_orbit.py；python scripts/audit_provisional_drag_orbit.py；python scripts/audit_provisional_drag_window_parameters.py；python scripts/write_provisional_drag_reports.py。已使用标签拒绝重放。
正式阻碍继续复核：既有CDF在本6h内m_SC400.338—400.447kg、22条非零dt_thr、f_thr0、Maneuver_Id0但质量位未解释；CDF时间对HDR差−0.804ms/0ms，不做GPS偏移。实际参数未用于演示拟合。官方pymsis文档新增明确WGS84/km、前日F107/居中81日、历史Ap和自动缓存要求，本次未安装。Swarm尝试目录链接未访问成功，不声称取得码定义；高度PDF仍无严格WGS84零面关系。等待后续授权，不扩窗、不自动正式化。按规则只同步轻量公开产物，最终SHA以核对为准。

## 2026-10-20：NRLMSIS2.1经验密度与TIE条件离线比较

读取长期规则、状态和既有阻力/驱动/高度/比较报告；核对官方pymsis API、PyPI实际0.13.0元数据及已下载wheel源码。cp310 Linux wheel1,309,366字节SHA与PyPI一致；现有venv无pip模块，首次pip命令失败未安装，转用已审计uv pip显式--python .venv310/bin/python --no-deps，无旧包升级。70包兼容、底层Fortran及系数SHA入档，安装包/缓存/日志均项目内，不修改TIE栈。

新增FrozenGfzDrivers/MsisDensityProvider、12项测试及prepare/run/report脚本；复用原GFZ Fobs/ap/Ap不下载，原SHA与既有审计匹配。前日Fobs/目标日中心81日、7项Ap历史按UTC半开桶冻结，最长57小时，03-20—23共32条边界核查。ap/Ap全def，太阳逐值质量未知；没有把Kp当Ap，也未联网默认补数。前日156.1/中心160.791358sfu，03-21起始Ap=[6,9,9,5,27,10.125,6.875]。

首版分析因旧清单文件名需相对运行目录而在读取阶段停止，无计算结果；保留v1/失败日志，新独立v2完成。复核S3/S7共46NetCDF和2既有离线轨迹CSV，前后SHA不变，三份SP3沿用冻结时间/HDR校验；TIE对照取相同SP3轨迹的旧条件查询，不取上次各自传播轨迹。先5分钟73点，再60秒361点，逐点UTC/ITRS/WGS84一致，密度全有效。NRL范围1.129333e-12—1.805477e-12kg/m³，中位1.580192e-12；TIE/NRL−1中位S3/A−37.320%、S7/A−33.426%、S3/B−32.823%、S7/B−28.944%，不视为真实误差或排名。

全126测试通过；200行上游独立预存Fortran舍入参考密度最大相对差0.043714%，原阈值0.2%保持，非观测验证。新增缺测/版本/长度/NaN失败、太阳历史、日期、极区/周期、向量、契约及正式拒绝测试。批量361点0.340478秒，标量均值2.026ms/P952.314ms，总离线审计绘图17.394秒、峰RSS162.590MiB。密度比/纬度/峰值/驱动及费用五图、逐点CSV、审计JSON和三报告完成。费用区分MSIS调用与TIE既有CSV重用，不冒充TIE仿真耗时。

关键命令：source scripts/activate_orbit.sh；uv pip install --python .venv310/bin/python --no-deps data/raw/msis_validation/pymsis-0.13.0-*.whl；uv pip check --python .venv310/bin/python；python scripts/prepare_nrlmsis_drivers.py；PYTHONPATH=src python -m unittest discover -s tests -v；OPENBLAS_NUM_THREADS=1 python scripts/run_nrlmsis_comparison.py --run-tag nrlmsis2023_v2；python scripts/write_nrlmsis_reports.py。新输出/标签拒绝覆盖；复现可指定新--output-prefix。

本次新TIE/RK45积分0，无训练/气动拟合/默认补数/外推。更新正式缺口分类、STATUS及比较方案；TIE正式坐标门禁未改。后续需授权经验密度探索传播，正式评估仍受高度、气动、机动、高阶力、初态/高频输出验证阻碍。按长期规则安全同步Git，真实SHA与推送结果见最终核对；完成后停止。


## 2026-10-20最新：D5经验密度轨道接入完成

本次只新增D5的1h基准/tight、6h基准/tight共4次传播，D0—D4没有重跑，133项测试通过。D5对D0六小时终点位移174.661680m，D5与D1/D2/D3/D4终点差分别65.074180, 58.332529, 59.255645, 52.201839m；均为PROVISIONAL / SYNTHETIC_AERODYNAMIC_PARAMETERS / HINDCAST模型差，不是正式预测误差。完整共同初态、力、气动/风、容差和输出冻结，NRL使用真实内部状态及WGS84，TIE A/B仍未正式登记。

三路线工程链路已齐备：历史TLE/SGP4、NRLMSIS/RK45、TIE条件密度/RK45；正式Swarm精度比较尚未完成，缺高度/气动/姿态/推力和完整受力、初态与高频场验证。阶段总结reports/PHASE1_ORBIT_DENSITY_COMPARISON.md，D5运行/数值报告MSIS_DRAG_ORBIT_EXPERIMENT.md及MSIS_DRAG_NUMERICAL_VALIDATION.md；实测数据experiments/msis_drag_orbit_v1。四次运行433.199s，峰163.195MiB，原122项保护哈希不变。无新TIE/旧D0-D4运行、无拟合或训练，完成后停止。Git实际提交/远端同步见任务结束核验日志。

关键操作：先读长期规则/研究计划/协议/原运行数值和MSIS报告；核实本地与远端main均为b0c5bd0，非重复提交上一任务。新增msis_drag_provider.py研究审计桥、独立run_msis_drag_orbit.py及7测试；复用原DragForce/EarthFixedFrame/J2/RK45，修正MSIS时间序列化到datetime64避免默认毫秒舍入，未改正式TIE门禁。静态SHA/初态/参数/资源与预算门禁后执行一次运行器，按1h门禁顺序完成4传播，无重试。逐RHS压缩日志/NPZ留data/processed，本次轻量CSV/七图/审计JSON及三报告入库。全量重算驱动/阻力，抽样完整状态/旋转；主要配对tight复用旧D0/D1/D2/D4，D3未做新tight且明确限制。

命令：source scripts/activate_orbit.sh；PYTHONPATH=src python -m unittest discover -s tests -v；python scripts/run_msis_drag_orbit.py --run-tag msis_drag_orbit_v1；OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/run_msis_drag_orbit.py --run-tag msis_drag_orbit_v1 --execute；python scripts/analyze_msis_drag_orbit.py；python scripts/write_msis_drag_reports.py。所有已存在run-tag/输出拒绝覆盖，禁止重放本次授权。下一步待新指令核实真实气动/机动/高度与高阶力，不能自动以本次残差排名或扩窗。


## 2026-10-20最新：J3/J4无阻力扩展及正式参数审查完成

在不改原μ/R/J2/基础代码的前提下，核实GFZ EGM2008完全归一化C30/C40并按μR^n重表达为项目Jn，定义名义J2+静态J3/J4受控势，非完整EGM/IERS模型。9项新测试/全142通过，独立球坐标与势梯度、固定轴能量/轴向角动量及关闭恢复检查通过。

只新增G1、G2、G2-tight三次6h无阻力，G0读取D0；G1终点429.142m、全段RMSE418.474m；G2终点834.459m、RMSE731.931m，对比G0终点1066.087m/RMSE555.356m。G2终点改善但全段RMSE恶化31.795%，不挑点下结论。J3/J4分别引起终点923.004/815.786m增量，合计1735.560m，远大于旧条件密度差52—65m；不能把新旧引力差归因密度。G2 base/tight最大差0.058411m，配对变化1.58045e−5m；174项历史保护SHA未变。

新取得ESA官方公开链接5.13版2013产品定义并只存本地；识别q详细表/概览方向矛盾、Flags_Platform跨产品含义差异及f_thr单位mN。0601现行适用性、四元数顺序/几何/Cd/推力仍未闭合；未启用真实参数。为PDF阅读仅新增项目内pypdf/pycryptodome，无系统改动/原数值包升级。资料详见SWARM_FORMAL_FORCE_PARAMETERS.md。

入口：reports/HIGH_ORDER_GRAVITY_VALIDATION.md、HIGH_ORDER_GRAVITY_ORBIT_COMPARISON.md；docs/HIGH_ORDER_GRAVITY_DESIGN.md及UPDATED_GRAVITY_DENSITY_PROTOCOL.md，配置/审计experiments/high_order_gravity_v1，真实六图/CSV在results。原D0—D5、TIE场及正式坐标门禁不改，无新阻力矩阵/AI/48h扩展。下一步需新授权统一球谐（含非带谐）与真实气动/推力门禁研究，所有未来密度组须共同升级引力。本次完成后停止，Git真实SHA以最终核验为准。

关键命令：source scripts/activate_orbit.sh；PYTHONPATH=src python -m unittest discover -s tests -p test_higher_order_gravity.py -v；全套discover；python scripts/validate_high_order_gravity.py（仅合成验证）；python scripts/run_high_order_gravity_comparison.py --run-tag high_order_gravity_v1（静态）；同命令--execute（3次已完成）；python scripts/analyze_high_order_gravity.py；python scripts/audit_swarm_formal_force_parameters.py；python scripts/write_high_order_gravity_reports.py。只读复用6份CDF，生成505个记录待审连续段，不把它们叫独立机动。原PDF、系数部分文件及wheel留data/raw，NetCDF/环境不入库。起初系数解析未支持Fortran小写d指数，静态阶段修正无模型启动；PDF首次读取因缺AES后端失败，项目内安装校验wheel后正常解析，无密码尝试或第三方源码修改。

## 2026-10-21：完整低阶球谐引力与真实参数复核

先读规则/状态/日志及J3/J4设计、验证、轨道比较、Swarm参数和阶段报告。Git初始main af8ac82、远端e89d51a；旧继承认证socket失效，采用现有同用户活跃认证通道，不保存凭据/改全局配置，成功补推af8ac8254236f5fa9e892b8968145f4ea6a7122a并核验远端相同。未重复提交旧成果。

复用已有GFZ EGM2008 16384B前缀，验证SHA、完整n≤8所有m；不下载104MB全模型。明确fully_normalized/no CS、tide_free、源GM398600441500000/R6378136.3，完整C22/S22等。新模块笛卡尔实心球谐及梯度，ITRS计算物理力并沿用EarthFixedFrame/冻结ERFA矩阵旋回GCRS，不叠旧中心/J2、不加虚拟力、不改旧模块。新GM/R/C20与旧基准差异单独披露，不拟合SP3。

PyPI官方pyshtools4.14.1 wheel13,898,723B校验后用独立Fortran参考；初始no-deps安装使高层依赖检查发现4缺项，随后卸载单一新增包并隔离解包于.local/reference，原72包兼容，无数值包升级。只加载wheel已验证Fortran扩展，不宣称全高层API安装。首次degree0多插degree1零项的静态错误已修复；SHTOOLS精确极点会Fortran STOP，保留限制日志，外部对照近极，生产极点独立连续性测试，未扩大门限。100随机点最大绝对/相对差1.0734e−14m/s²/1.3261e−15；有限差分三档二阶收敛，100m步相对1.186e−10。新增9/全151通过；最终隔离参考环境全量复验通过。

静态配置/177保护SHA及原SP3初态核验后，仅一次执行器内H1十分钟短例和H1/H1-tight六小时各一次，未重跑G0/G1/G2/D0—D5。base原1e−10/1mm/1μm/s/30s，tight1e−12/10μm/10nm/s/15s；同361个输出。H1终点622.748675m、全段RMSE310.911962m、R/A/C RMS23.548/309.382/19.858m，相对G0终点−443.338m/全段−244.444m。终点不如旧G1不表示应选G1；法向显著减小但沿轨仍大。新旧源参数及未建模项不能唯一归因。base/tight最大0.058408m，门限0.5m通过。base108.466s/4346nfev/724步，tight215.963s/8666/1444；新传播流程328.128s、累计峰292.898MiB，177历史文件SHA未变。

新增生产/测试、prepare/validate/run/analyze/report/delivery脚本；独立审计再次重算SP3三维/RAC指标、初态和代码/历史哈希。六张真实图、六个CSV、JSON/原配置及测试日志公开；NPZ、参考wheel/二进制/原CDF仍本地。构造1000Cartesian点的纯引力计算平均0.805ms/P950.815ms，与含完整框架的积分耗时分开，不宣称与旧缓存轴J2公平加速比。

Swarm复用六CDF/官方旧PDF，逐SHA未变；再次访问ESA页仍链接2013版，handbook不可访问、catalogue超时，未声称取得0601新字典。f_thr原DESCRIPTION为activated thrusters的名义组合力、mN，不确认实际执行推力；22非零dt_thr和505记录段仍只是待审。质量400.331—400.459kg有记录，Cd/有效面积/姿态/标志及推力标定未闭合。

命令：source scripts/activate_orbit.sh；python scripts/prepare_spherical_reference.py；PYTHONPATH=src python -m unittest discover -s tests -v；python scripts/validate_spherical_harmonics.py；python scripts/run_spherical_harmonics_comparison.py（静态）及--execute（唯一）；python scripts/analyze_spherical_harmonics.py；python scripts/write_spherical_harmonics_reports.py；python scripts/audit_spherical_harmonics_delivery.py。后续20×20/第三体/SRP/正式参数及统一引力密度矩阵仅建议，未执行。无新TIE/AI/阻力/48h或未来SP3拟合，任务完成后停止。最终Git以实际核对SHA为准。

## 2026-10-21：引力截断敏感性与缺失受力审查

读取AGENTS/STATUS/WORKLOG及8阶验证/比较/设计、Swarm参数和阶段报告；确认本地main/远端均588b119，工作区干净。检查磁盘366GiB以上/系统可用内存充分；项目.venv310/缓存复用，无新增依赖安装。官方GFZ gfc只读65536字节即关闭（HTTP完整长度252140870B并未下载），新前缀SHA1ed7794419ff81568285fb4ebfbc1f82aedac938ac67bd5fbe7c68776b88fc00，前16384B与旧SHA相同。完整20阶231对，统一源GM/R/fully_normalized/noCS/tide_free，显式地心一阶零项，不填未知缺项。

新增可回退gravity_truncation.ExtendedEarthGravity仅初始化，继承原笛卡尔势/梯度，旧8阶/时间/积分源不改。8/12/20各100随机点及赤道/近极/多高度SHTOOLS Fortran比较最大相对1.85/2.10/2.80e−15；中心差分10km/1km/100m二阶收敛。扩展8阶在全361个H1状态经真实EarthFixedFrame后力值逐位相同；二进制SHA核验。8新引力测试/预传播全159通过；随后4个离线预算数学测试加入，最终163通过。5m终点/全段候选目标和0.5m数值门槛在真实传播前冻结，未按SP3改系数/阶数/门槛。

run_gravity_truncation.py唯一--execute：H3短600s4.214s/146nfev，1.5安全系数预计剩余751.451s<1795.738s后，才H2六小时114.335s/4346nfev/724步、H3 126.906s/4346/724、H3tight252.876s/8666/1444。总498.429s、峰RSS146.430MiB，低于1800s/2GiB，无GPU、重试或旧H1/D0—D5重放。H3base/tight最大0.058411m，通过原0.5m门槛；H2没有tight，配对收敛限制保留。201历史保护SHA不变。

实际H2−H1终点267.586752m，H3−H2终点133.266130m/最大160.062686m/RMS77.777787m，均沿轨主导；H3−H1终点399.914236m。12→20差仍大于历史密度终点52—65m，5m目标失败；不是20阶对真值误差的数值界，不自动增阶。H1/H2/H3的SP3终点622.749/355.388/223.025m，RMSE310.912/177.073/107.677m；H3法向RMS比H2增大，不用残差最小选择模型。共7图/状态、差值/RAC/残差/加速度/费用/收敛CSV及JSON；全部原NPZ留data/processed不入库。

缺失力只读历史H1：Astropy6.1.7 builtin ERFA epv00/moon98、显式TDB，几何同时位置，NASA NAIF小文件给DE440日月GM（不是DE440位置），SHA入档。稳定地心差分含参考项，与直接式/线性潮汐/零地心测试比对。太阳2.74—3.90e−7、月球6.91e−7—1.10e−6m/s²；SRP演示m400/A0.5—2/Cr1—2、球形有限圆盘遮影，半影只给[0,1]，非实参/置信界；潮汐k2=.3、单极GR、人工ΔC20量级均明确局限，未a*t²外推。初版C20固定轴单位敏感性保留，v2改用验证时变地固轴，初脚本本地归档；最终判断只用v2。IERS表6.1低轨7331km例90阶，不称20足够。ESA页仍链接2013版、eogateway403；复核六CDF SHA，未取得0601新字典，f_thr名义mN不能冒充实际推力。

关键命令source scripts/activate_orbit.sh；PYTHONPATH=src python -m unittest discover -s tests -v；python scripts/prepare_gravity_degree20.py；python scripts/validate_gravity_truncation.py；python scripts/run_gravity_truncation.py（静态）与--execute（唯一）；python scripts/analyze_gravity_truncation.py；python scripts/estimate_missing_force_budget.py；python scripts/write_missing_force_budget.py；python scripts/write_gravity_truncation_reports.py；python scripts/audit_gravity_truncation_delivery.py。一次交互导出系数忘记PYTHONPATH导致ModuleNotFoundError，补入口后导出成功，不涉及传播失败/重试。

当前建议先设计更高阶截断与日月/潮汐规范门禁，再统一引力下另授权密度矩阵；真实气动/推力/TIE高度/预热时间场门禁保留。无新TIE、阻力、AI、24/48h或拟合。文档/状态/计划更新，安全提交和实际远端SHA见结束核对。完成后停止。

## 2026-10-21：40×40截断与日月第三体

先读AGENTS/状态/日志与用户列出的方案、20阶验证/比较、缺失力和正式缺口报告。Git本地2ad0c35、远端588b119且无冲突；通过现有同用户活跃认证通道安全补推，核对远端2ad0c354a0c845f33929d13cf1adc18fa701b163，无凭据存储/强推。纠正沿用表中的12阶终点355.338笔误，实物355.387674m。

GFZ同源只读262144字节，前65536 SHA匹配旧源，完整40阶861对C/S；不下载完整252MB。新gravity_degree40.py仅初始化，继承原势/梯度，40阶80!约7e118/中间双阶乘约1e59有有限余量但仍逐点验证。SHTOOLS100随机点/赤道近极、精确极点连续、负梯度三档二阶收敛通过，最大相对6.3701e−15。新20阶在全部361个H3状态GCRS力逐位相同，旧模块未改。

新增third_body_gravity.py包装原稳定差分数学核，保留地心参考减项、动态时间与体开关/越界拒绝。NASA旧GM文件SHA保持，SI×1e9；不伪称JPL位置。生产位置ERFA epv00 TDB Sun几何地心矢量/TT moon98原生GCRS，Newtonian阶GCRS对齐、完整相对论空间/GM时标映射未实现，严格PROVISIONAL_EPHEMERIS。独立NASA Horizons API 0/3/6h、500@399/ICRF/FRAME/TDB/VEC_CORR NONE几何矢量(source DE441)共两份约7KB响应；太阳/月球最大差1648.265/4403.516m，原20/40km工程门槛通过，非置信界；同H3点差分加速度相对差最高1.97e−8/3.084e−5。精简六点JSON与来源公开，原响应本地。独立直接式/地心零/趋零/极端方向/连续/关闭恢复20阶RHS/量级/单位测试通过。新增5+8项，全176通过；后将新测试改读公开冻结几何参考，最终再次176通过，无旧163测试修改。

静态SHA/参考/229历史文件及资源门禁后只一次run_h4h5.py --execute：H4/H5各600s base/tight共四短例(6.100/11.137/4.339/7.901s)，最大0.000257193/0.000257151m<2cm。按短例实测time/nfev×预计4346并乘1.5，预计主传播466.139s<1770.432s剩余后，仅H4/H5各一次6h。H4 183.913s/H5 130.571s，均4346nfev/724接受步。全349.972s、峰148.348MiB<1800s/2GiB，无GPU/重试/H6/旧H3重跑。严格遵守每组六小时一次，未额外full-tight；所有六小时全窗及配对收敛显式PENDING，旧H3 5.84cm不能替代该证明。

实际H4−H3终点15.364167m/最大33.088719m/RMS20.704993m，终点R/A/C −1.237/−12.300/−9.124m；H5−H3终点4.617909m/最大12.665472m/RMS5.578434m，终点−0.057/−1.699/−4.294m。40阶5m目标未达，不能称40阶收敛；日月全段最大超过5m不能只据终点删去。H3/H4/H5 SP3终点223.025/234.817/224.480m，RMSE107.677/104.212/108.093m；H4终点恶化但全段稍降，H5法向降但整体略升，真实结果保留、不拟合/选最小残差。太阳2.740—3.896e−7/月球6.911e−7—1.103e−6m/s²，只作实际位置下加速度，不a*t²推误差。

离线分析与独立审计复用现有SP3/时间/框架/误差模块，另手算RAC/范数重核；229保护SHA/旧H3交付清单不变。七图、状态/差值/RAC/加速度/费用/短收敛CSV和JSON保存，NPZ及原前缀/响应不入库。复用72兼容包，无新安装；所有路径/缓存项目内。资料核查仅复用ESA/NCAR已获证据，不重复403搜索；列出应取得0601 SW-RS-DSC-SY-0007/ACCELE03.25/ORBATT03.25、AD05机动码/通道定标/面积Cd与NCAR高度登记等资料，未猜测字段或启用真实推力。

关键命令source scripts/activate_orbit.sh；PYTHONPATH=src python -m unittest discover -s tests -v；python scripts/validate_h4h5.py；python scripts/run_h4h5.py（静态）及--execute（唯一）；python scripts/analyze_h4h5.py；python scripts/write_h4h5_reports.py；python scripts/audit_h4h5_delivery.py。当前只能设计明确限制的PROVISIONAL共同矩阵，下一步待新授权补六小时收敛/候选40阶+日月(H6)/截断预算，正式气动/推力/TIE高度与预热/高频门禁不变。本轮无阻力/TIE/AI/24或48h，完成停止。最终Git实际SHA/远端核对以日志与结束汇报为准。


## 2026-10-21：H6组合与完整六小时数值门禁已完成

H4/H5 tight、H6 base/tight共四次六小时及H6两次600秒预检完成，无重试、无旧轨道重跑。H4/H5/H6单轨最大base/tight差均小于0.5m，各配对差稳定性小于0.1m，181项测试通过。H6单轨最大差0.058398202m；40阶背景加入日月的终点位移4.618091m、全窗最大12.665426m。H6 SP3终点残差236.454619m、三维RMSE104.825766m。

本次传播墙钟1192.190s、峰RSS329.707MiB，低于1800s/2GiB；历史SHA不变。实际配置effective_configuration.json区分继承来源的旧状态字段，旧记录保留。仅冻结configs/provisional_common_force_model.json供下一阶段条件研究，标记PROVISIONAL / HINDCAST / FORCE_MODEL_INCOMPLETE，星历保留PROVISIONAL_EPHEMERIS。

40阶未证明截断收敛，真实气动/姿态推力、TIE外部ZG登记、预热和高频场仍未闭合；缺失潮汐/SRP/相对论等。C0—C3仅设计未运行。下一入口reports/H6_FORCE_MODEL_VALIDATION.md、reports/H6_ORBIT_COMPARISON.md及docs/PROVISIONAL_DENSITY_COMPARISON_PLAN.md。完成后停止，任何新阻力矩阵/更高阶/TIE/AI/长窗传播均需另授权。

关键操作：source scripts/activate_orbit.sh；python -m unittest discover -s tests（新增测试首次src导入路径错误，修正测试引导后181项通过，未发生模型重试）；OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/run_common_force_validation.py（唯一）；python scripts/prepare_common_force_effective_config.py；python scripts/analyze_common_force.py；python scripts/write_common_force_reports.py；python scripts/update_common_force_status.py；python scripts/audit_common_force.py。运行日志logs/common_force_runs.log，测试logs/common_force_tests_pass.log；实际JSON/launch_once/门禁、NPZ、CSV与6图全部本地保存。无安装、下载、TIE/阻力/AI/24或48h运行，无参数拟合。沿用项目.venv310、冻结EOP/闰秒及GFZ系数/ERFA，系统环境未改。

新增组合模块及测试、受限运行/离线分析/独立审计脚本、两报告、预注册和C0—C3设计、条件配置；更新长期门禁/研究计划。旧实验、原始源码和正式TIE门禁不变。Git安全提交与实际远端SHA核对以最终同步日志和结束汇报为准。


## 2026-10-21：统一H6的C0—C3条件密度矩阵完成

C0复用H6，未重跑。新增C1/C2/C3各1h base/tight、6h base/tight，共12次，预注册单轨/配对门槛通过，187测试通过；无新TIE/更高阶/AI/长窗。C1−C2终点58.350988m，C1−C3 52.217924m，C2−C3 6.133109m。全部仍为PROVISIONAL / SYNTHETIC_AERODYNAMIC_PARAMETERS / HINDCAST / FORCE_MODEL_INCOMPLETE / PROVISIONAL_EPHEMERIS。

共同H6/旧实验/驱动保护SHA不变，正式TIE入口仍拒绝。总传播3250.304s、峰RSS161.594MiB。三种在线密度、同C0位置离线密度、力/轨道及SP3探索残差均有CSV/审计/图。主报告reports/COMMON_FORCE_DENSITY_ORBIT_COMPARISON.md。正式气动/推力/高度/预热/时间分辨率和缺失力门禁未解除；本轮完成后停止。下一步优先取得FORMAL_PARAMETER_EVIDENCE_REQUESTS列明的资料并设计物理验证，不自动扩窗或训练。


关键命令及文件：source scripts/activate_orbit.sh；187项unittest；run_common_force_density_comparison.py静态及唯一--execute；analyze_common_density.py离线；write_common_density_reports.py；audit_common_density.py逐查询/历史SHA独立审计。复用.venv310，无安装/下载；缓存日志均项目内。新增common_density_research包装复用现有力/坐标/密度实现，冻结配置未修改。运行器按一小时实测×6×1.10预算门禁，失败不重试。Git安全提交与远端实际SHA核对见同步日志及最终汇报。

独立审计实际通过：12次传播共48,204条逐查询记录；逐条阻力方向/公式、NRLMSIS冻结驱动及TIE原生8列/PROVISIONAL标识核对，全部收敛指标/SP3范数及RAC独立重算，298项历史保护清单与共同配置SHA未变。日志logs/common_density_audit.log；清单experiments/common_density_h6_v1/independent_audit.json。生成10张真实图，未平滑Ap桶切换，旧PHASE1报告保留，新增PHASE1_H6_DENSITY_UPDATE.md。


## 2026-10-21：第一阶段工程验收整理与FourCastDEN第二阶段A启动

新增PHASE1_STAGE_REVIEW_20261021及5张既有图索引，明确工程/条件敏感性通过、正式科学精度未验收；未重跑C0—C3/引力/TIE。恢复官方AI资产并SHA保护，历史单步不是新成果。一次Jan4 00→01→02官方Direct自回归成功，实际forward2次，第二步171状态逐元素反馈第一步预测；未来真实状态只评价，未来LBC/驱动显式HINDCAST。两步DEN有限正值，首步与历史逐元素一致；192测试通过。

第2小时六变量平均逐层RMSE均比第1小时增大，但两步全部171通道均优于固定00时持续性。GPU阶段5.600s<300s，未训练/微调/扩6或24h；内存/事件计时口径和局限见FOURCASTDEN_TWO_STEP_VALIDATION.md。S7实际14键/网格匹配，但3种lev场顶padding、1h抽取、分布与Z/ZG问题仍需规范转换，本次没有输入S7。完整训练入口与2000—2022数据未齐，不称完整论文复现。

下一入口docs/FOURCASTDEN_PHASE2_RESEARCH_PLAN.md；建议另授权官方Flow同样两小时对照，之后再补统一变体窗口。正式轨道气动/推力/高度、预热和缺失受力门禁保持。完成停止，安全Git同步以最终远端核对为准。


执行命令：activate310；192项unittest；run_fourcastden_multistep.py静态和唯一--execute（timeout300）；analyze_fourcastden_multistep.py；write_phase1_stage_review.py；write_fourcastden_two_step_report.py；audit_fourcastden_delivery.py。模型/预处理/数据与指标均真实官方来源，CPU合成毒化测试不作为科研预测。源码/权重/static/样本和历史结果保护，原始源码不改，无包安装/新下载。S7_schema_probe只读目标记录并显式核验有限padding。正文首次MDPI请求429但官方搜索可读取训练划分摘要，未声称下载本地全文。实际完整交付SHA/容量/同步状态见审计JSON与最终汇报。


## 2026-10-22：官方Flow复现与Direct/Flow受控比较完成

一次Flow Jan4 00→01→02正式推理完成，真实forward2次，官方Flow权重严格加载。原位归一化增量/两步反馈逐元素验证通过；Direct只读取历史，未重跑，所有旧保护SHA保持。198项自动化测试、独立NumPy加权指标复核通过，Flow DEN100%正且有限，无裁剪或事后校正。GPU阶段3.400s，冷/第二forward152.144/18.435ms；新增数组约17MiB，无下载/安装/训练/TIE/轨道实验。

Flow第一小时170/171层、第二小时141/171层RMSE低于Direct；变量平均逐层RMSE第一小时TN/UN/VN/WN/Z较低，第二小时TN/UN/VN/Z较低，DEN两小时分别较高2.950%/2.842%，WN第二小时较高2.468%。DEN平均绝对RMSE受底层影响，上层相对/log指标另报，不能据单个初值排名架构。两模型均全部171层优于固定t0持续性；六变量平均误差均随步数增加。两套单次跨日GPU事件总时间差约0.978ms，不作速度优越性结论。

报告FOURCASTDEN_FLOW_TWO_STEP_VALIDATION.md、FOURCASTDEN_DIRECT_FLOW_COMPARISON.md；新增8图、4类逐层/汇总/配对CSV，配置、SHA、日志及审计在fourcastden_flow_two_step_v1。改进方向/未来独立初值与6/12/24h协议仅设计；本次不扩窗。下一项建议先多初值2h评价，或补1个Jan4 03样本建立history公平窗口，须另授权。完整训练入口/数据、独立大气/轨道验证、Swarm真实参数/推力及TIE高度/预热/时间分辨率等门禁保留。Git同步以最终SHA核对为准。

关键命令：source scripts/activate310.sh；python -m unittest discover -s tests（198项，24.685s）；run_fourcastden_flow_two_step.py静态及唯一--execute（timeout300）；analyze_fourcastden_direct_flow.py；write_fourcastden_flow_reports.py；audit_fourcastden_flow.py。Python3.10.19/torch2.4.1+cu121/A100，FP32且TF32关闭，无依赖改动。官网正文请求429，模型语义以本地官方源码/README为直接依据，不宣称本次已重新读完整论文。未来数据清单只检查已有官方ZIP中央目录，未联网获取新资产。图像已实际查看，原生ilev=4/数组22，不是固定450km。


## 2026-10-22：FourCastDEN五日期Direct/Flow小规模泛化检查完成

固定新增Mar23/Jun21/Sep23/Dec21各00→01→02，12个真实官方NPZ经206/Content-Range/CRC/SHA/14键/层结构/finite/正性检查取得，传输25,849,991字节<100MiB，无整包或Jan4重下载。206项测试通过。8个新序列/16个forward完成，Direct/Flow各加载一次复用四个独立初始化，Jan4只读。真实物理状态反馈防泄漏、条件/统计/目标一致及独立NumPy指标通过，无NaN/负DEN、无裁剪或重试。监督墙钟27.342s/峰RSS约1.223GiB，GPU阶段含CPU审计/压缩19.099s，原始数组不入库。

五窗观察：Flow两时效TN/VN/Z均5/5平均层RMSE较低，第二小时UN/WN各4/5较低；第二小时DEN绝对平均层RMSE为Direct 5/5较低，但原生上层及参考中位ZG400—500km层组的平均相对RMS/logRMS为Flow 5/5较低。两模型全部日期六变量平均误差均增长，Flow上层第2/1小时倍率在五窗更大，不代表长期规律。Kp实际00—02输入Mar23仅0.5—0.867，五窗总体0.5—4.117，不能叫强磁暴验证；其余是季节候选，无总体/显著性排名。

报告FOURCASTDEN_MULTIDATE_VALIDATION.md、FOURCASTDEN_MULTIDATE_COMPARISON.md，指标CSV/7图/Range和运行/资源审计在fourcastden_multidate_v1。官方log-DEN仅CPU静态审查150项参数/177输入/static_log；没有forward，NumPy/CUDA分支和log/物理ACC公平定义仍需审查。建议下一项先官方log-DEN两小时，再history公平窗口，随后预注册6/12/24h和更强条件；见FOURCASTDEN_NEXT_EXPERIMENT_DECISION.md，需新授权。未训练/TIE/轨道传播，正式物理参数和坐标门禁不变。Git同步以最终远端SHA核对为准。

实际命令：source scripts/activate310.sh；python -m unittest discover -s tests（206项，24.073s）；run_fourcastden_multidate.py静态/--fetch；supervise_fourcastden_multidate.py（唯一GPU工作进程，8序列，不重试）；analyze_fourcastden_multidate.py；inspect_fourcastden_log_static.py（仅CPU）；write_fourcastden_multidate_reports.py；audit_fourcastden_multidate.py。复用Python3.10/torch2.4.1+cu121/A100，未安装包，缓存和所有新文件在唯一工作区。原始NPZ缺独立坐标/单位属性，按作者不可变static与UNIT_VARS契约，不冒充独立大地基准核验；Z非ZG，压力层非固定几何高度。原始保护SHA/新增字节预算及完整结果见最终audit。


## 2026-10-22：官方log-DEN五日期复现与三模型对照完成

215项测试通过。小张量确认np.power的CUDA转换失败；另由CPU合成原循环确认static_log气候态前导单例和DEN通道仿射广播问题，隔离覆盖层逐项保值修复，原始树/权重/统计不改，完整diff/SHA/失败日志保留。唯一正式log工作进程5个独立两小时序列、10forward完成；Direct/Flow只读，无下载/训练/扩窗/TIE/轨道。监督17.213s，加兼容探针0.588s<600，峰RSS1.107GiB；全预测finite/DEN正，反馈逐元素核验，无失败或重试。

共同原始物理目标与普通气候态公平比较：2h全层平均绝对DEN RMSE log在5/5窗最低；但上层与参考中位ZG400—500km组相对RMS在两时效五窗均Flow低、Direct其次、log较高，未支持log改善高层相对误差。TN/Z等窗平均2h较Direct高约18.9%/20.6%，其他变量代价完整记录。各自匹配统计/权重不同，不能单因果归于log开关。三者均2h平均误差增大，n=5不推断全年/真实大气或轨道精度。

报告FOURCASTDEN_LOGDEN_COMPATIBILITY、LOGDEN_VALIDATION、THREE_MODEL_COMPARISON；原native/dex/log ACC与公平物理CSV分开，6张真实图，所有原始/预测数组本地。下一入口NEXT_EXPERIMENT_DECISION最新节，建议先history公平窗口（另授权补03并统一01初始化），之后6h再长时。所有正式物理门禁继续保留，完成停止。Git同步以最终远端SHA核对为准。

命令：source scripts/activate310.sh；check_fourcastden_logden_compatibility.py；CPU测试发现广播错误/合成参考指数溢出后留档，修复数学维度并选有界毒化输入，最终215项全套unittest通过（23.943s）；run_fourcastden_logden_multidate.py静态；supervise_fourcastden_logden.py唯一GPU；analyze_fourcastden_three_models.py；write_fourcastden_logden_reports.py；audit_fourcastden_logden.py。复用.venv310/torch2.4.1+cu121/A100，FP32/TF32false，未安装或下载。原生与公平指标区分，float32log输入往返数ppm记录，SEA因官方坐标dtype约1e-6差别不改匹配处理。

## 2026-10-22：官方History首次复现及共同01时四模型对照

先读AGENTS/STATUS/WORKLOG及源分析/第二阶段计划/下一决策/评价协议/多日期及三模型/兼容报告，核对本地main和远端main均c15d8bfc6da12c732555d8404e7ad83a46837e17。保护旧资产和结果356项SHA；本次不重用旧00时结果冒充新起点。

从作者原循环确认H=1按两个177通道旧→新输入354（每块171状态+下一小时6辅助），4标量为目标时刻。History权重严格加载150项state、66,870,720参数；flowfalse/logfalse/普通static，其他三模型各匹配checkpoint/static，log复用既有等价覆盖层。6项新CPU合成实际循环/毒化/错序/teacher-forcing拒绝测试，全221项24.452s通过。聚焦导入曾有旧numpy.ndarray尺寸warning，完整测试与正式运行无对应失败，未安装/修改环境；全套ERFA旧测试dubious-year警告留档。

唯一新下载2023_01_04_030000.npz，复用BoundedRemoteZip，所有206/Content-Range正确、CRC/SHA/14字段/网格契约/finite/正DEN/ZG顺序通过，网络3,063,982字节<10MiB；00—02只读。原NPZ没有独立单位/时间属性，单位按作者契约，不能冒称外部高度验证。

History唯一真实forward预检通过，随后History/Direct/Flow/log各一次正式01→02→03共8forward，无重试/训练/扩窗。真实hooks逐元素验证历史窗口从real00+real01滑到real01+pred02，其他模型单状态反馈，未来真值只评价。实际预测全部finite/DEN正。监督墙钟21.011274s、峰RSS1,315,291,136字节；History冷预检146.774ms、正式18.619/18.375ms，其他共享CUDA热状态不作速度排名。独立读取/加载、循环含指标/hooks、保存和GPU事件各记录，CPU分析3.825s。

公共raw02/03物理目标与普通物理气候态、相同01持续性，DEN kg/m3、自然log差/分层/极区；native log ACC/dex单列。1368个共同物理通道指标及native RMSE/ACC独立NumPy复核通过。单窗History两个时效六变量均高于Direct，DEN绝对均差分别约12.74/7.95倍；近400—500原生层组第1h Flow最低、第2h Direct最低；log旧窗口绝对优势未延续。4模型平均误差均增长，History DEN增长较慢不等于绝对精度/稳定性更好；全171层均优于共同持续性。只读参考相邻小时变化核查未见03数量级跳变，不把误差增大归于未证实数据损坏或地磁因果。不剔除不利层/日期、不拟合2023。

命令：source scripts/activate310.sh；python -m unittest discover -s tests；run_fourcastden_history_comparison.py --fetch；同脚本无参静态；supervise_fourcastden_history.py；analyze_fourcastden_history.py；audit_fourcastden_history.py；write_fourcastden_history_reports.py；audit_fourcastden_history.py --final。日志logs/fourcastden_history*，配置/SHA/请求/feedback/审计在experiments/fourcastden_history_comparison_v1，大数组data/processed同标签不入Git；报告HISTORY_VALIDATION、FOUR_MODEL_COMPARISON，5图/8类CSV。无新依赖，复用Python3.10/torch2.4.1+cu121/A100，FP32/TF32false。

下一阶段仅设计：其他4日期各补03，16新2h序列，Jan4只读；再6h（Jan4另缺04—07四帧），之后12/24h/独立强活动，训练和AI轨道前继续数据/参数/高度门禁。已停止，Git同步以最终SHA核验为准。

发布前补充CPU只读checkpoint结构核验：150项state，patch_embed.proj.weight=(768,354,4,4)，参数元素66,870,720，未做forward；checkpoint_structure.json保留。图像已查看。报告明确pred171/real177形状，随后以audit_fourcastden_history.py --release重新执行最终全项审计，早前audit快照保留，不覆盖。

## 2026-10-22：五日期四模型统一01时起点评价

先阅读AGENTS/STATUS/WORKLOG、History验证/比较、三模型比较与第二阶段计划/下一决策/评价协议，核对本地和远端main均58c35d9dee2bf15145d2cd85a47235eaa723f7ac。冻结preregistration，Jan4四组01时结果只读，不重跑；后四日期不依误差换窗。保护422项原始源码/Linux副本/权重/static/旧NPZ及指标日志SHA。

复用BoundedRemoteZip，一次中央目录确认四个03成员全部存在，再206/Content-Range/ZIP及zlib CRC/SHA、14字段/单位网格契约/finite/哨兵/正DEN/ZG顺序校验。总网络9,274,427字节（8.845MiB）<20MiB，新原始数据0444；没有全年下载或重取。NPZ无自带时间/单位坐标属性，来源契约与外部高度验证分开。

新增5项日期批处理防Jan4重跑/连续小时/非法history/窗口等权统计测试，全226项24.779s通过；原有CPU毒化/History滑窗/log兼容测试保留。唯一监督工作进程16序列32真实forward，无额外预检、重试、训练/微调、6h/TIE/轨道。四模型各严格加载一次，独立初始化4日期；History354输入，其他177，171输出、4标量；直接复用作者循环、原log覆盖层，Flow按normalized增量、Historyreal00+real01滚动real01+pred02，后步绝不喂real02。每次实际174原始通道匹配归一化逐元素核对，hooks完整反馈和futureaux标量对齐。

实际监督墙钟42.574574s，GPU phase34.062319s含CPU处理/压缩；峰RSS1,311,993,856字节约1.222GiB。首次History冷forward157.167ms，其他约18—20ms；模型加载History/Direct/Flow/log约1.386/1.126/1.131/1.135s。不同预热/缓存条件不作吞吐排名；CPU分析10.557s、峰373024KiB。新增约431MiB<650MiB，原始和大预测NPZ不入库。

全部五窗共同raw02/03物理参考、普通物理气候态、real01持续性，SI密度kg/m3、风m/s、Z位势高度m，自然log误差与原生log ACC/dex分表。独立NumPy6840通道物理指标/原native阈值通过，Jan4 40项密度指标复现旧值。History mean/std、最新01初态及real目标与Direct完全一致；检查权重/时间/354顺序/反馈未见错误，保留较差残差，不宣称唯一训练根因或修补结果。

观察：History DEN绝对/高层相对两时效0/5优于Direct/Flow；Dec第一小时WN、第二小时UN/VN/WN优于Direct，其余变量无统一优势。近400—500原生组Flow第一小时5/5最低，第二小时3/5最低、Direct2/5。绝对DEN第一小时Flow5/5最低，第二小时log3/5、Direct1/5、Flow1/5。4模型5窗6变量均平均RMSE增长，History倍率小但初始误差大，不能称稳定性改善。新01与旧00同lead不同target，Jan/Dec第二小时高层误差明显增加、Jun略降；另存共同02目标异lead对比，不作地磁因果。

命令：source scripts/activate310.sh；unittest discover；run_fourcastden_four_model_multidate.py --fetch；无参静态；supervise_fourcastden_four_model.py；analyze_fourcastden_four_model_multidate.py；audit_fourcastden_four_model_multidate.py；History_interface_diagnostics离线逐元素核对；write_fourcastden_four_model_reports.py；最终audit --final。15类CSV、7真实图、配置/请求/驱动/保护审计在新标签；报告VALIDATION/COMPARISON，下一6h方案单独文档。脚本读取旧数据，无覆盖；复用Python3.10/torch2.4.1+cu121/A100/FP32/TF32false，无依赖安装。

6h仅设计Jan4工程基准与外部GFZ def Kp00/03/06均>=5的Mar24（7.333/8/6.333），未看该窗模型误差；本地官方目录确认00—07存在，12帧待取（Jan4缺04—07四帧、Mar24缺八帧）。未来要升级任意步反馈毒化、独立预算授权，当前未取未来帧/未6h/训练/轨道。正式真实大气/Swarm气动推力/高度/预热/受力门禁不变，任务后停止，Git以最终远端核验为准。

## 2026-10-22：FourCastDEN两日期四模型连续6小时与增强活动条件比较

先读AGENTS/STATUS/WORKLOG、六小时方案、下一决策/评价协议、多日期验证/比较、History验证，核验本地main/远端均a1b474481155d252281ec3ff7751351f82b4d18a。复用原官方4权重/static/隔离log层，保护533项历史资产SHA。两日期固定Jan4和按GFZ外部规则预选Mar24，未按新误差选窗。

新增autoregression.py支持任意正L/H0/H1，实际作者CPU循环+合成网络对四模式6步未来真值毒化预测不变，History第三步两个预测状态、后期teacher forcing/aux/scalar错位及Flow增量误用拒绝。新增6测试，全232项25.416s通过；旧ERFA测试与focused导入warning原日志保留，无环境安装/屏蔽。预注册freeze后才真实GPU。

只新增Jan4 04—07和Mar24 00—07共12NPZ。已存目录压缩25,019,661字节，网络中央目录复核CRC/大小/真实header offset。初次完成7帧后读取第8文件名Range遇HTTP500、0body，保留失败日志/ranges；另一次有界--resume-fetch仅取剩5帧，不覆盖/重取已完成，累计26,985,595字节（25.74MiB）、保守reserved26,985,662<40MiB。所有成功Range206/Content-Range/长度正确，ZIP/zlib CRC、SHA、14键、float32、finite/哨兵、正DEN/TN/ZG单调及单位网格契约通过，raw0444。NPZ无独立单位/时间坐标属性，契约不等于外部参考基准。

先唯一Jan4 Direct真实单forward短例通过，再8独立六步序列共48正式forward，模型各加载一次复用两个独立初始化。新DatasetTimer/MetricTimer只透传原函数计时，不改原数学/源码/返回；实际174通道匹配标准化和所有hooks逐步核对；Flow normalized增量、log匹配log10/stat/pow10、History从real00+real01滑到预测窗口，无未来物理真值重置。两日期原NPZ未来LBC/标量/SEA/磁辅助给定，HINDCAST。无模型失败/重试或输出裁剪。

全部预测finite/DEN正，TN146.87—1736.58K、最大绝对风分量1095.52m/s、Z位势高度95.65—854.88km，无明显数值发散；这不是实际观测准确证明。独立NumPy8208物理通道/作者native检查通过，rtol/ACC门槛不改；Jan4四组前2步与旧2h数组逐元素一致。作者log ACC/dex与公共物理指标分表。

结果：Jan4高层DEN第一小时Flow最低、2—6h Direct最低；Mar24第一小时Flow最低、2—4h History最低、5—6h log最低。+6h near相对RMS Jan4 D/F/log/H=1.23908/1.47699/1.33594/1.55513%，Mar24=4.27263/4.35886/3.90706/4.04544%。History全层绝对DEN所有时效仍最高，低倍率不能当稳定。Jan4部分WN、Mar24四组VN有一步平均RMSE下降，不预设单调。Mar24 near组从20/21/22变20/21（+3h起22中位超过500km），固定upper与全逐层同时报告。Jan4工程基准Kp3.35—4.633非安静，Mar24作者Kp6.583—7.883，GFZ桶/观测F107/中心81平均与作者不完全同约定，不替换。两窗同UT，季节/初态/历史条件混杂，不作磁暴因果/时延结论。

监督39.700139s、峰RSS1,413,128,192字节=1.316GiB；GPU phase30.840975s含CPU I/O/压缩，6次forward合计每组约110—113ms。首次原native指标事件546.599ms及log分支116.391ms含冷编译/派发等待，不当纯kernel；数据读取解码/标准化/其余预处理、加载、指标、loop和保存分别记录，不作AI替代TIE端到端速度比。CPU分析10.55367s、峰650964KiB，新增约392MiB<800MiB。

命令：source scripts/activate310.sh；unittest discover；run_fourcastden_six_hour.py --fetch；--resume-fetch（一次余量补取）；无参静态；driver_comparison离线GFZ审查；supervise_fourcastden_six_hour.py；analyze_fourcastden_six_hour.py；audit_fourcastden_six_hour.py；write_fourcastden_six_hour_reports.py；最终audit --final。新8图/8类CSV、配置/输入SHA/原生及物理审计，原始/预测NPZ本地不入Git；3报告与LONG_HORIZON_DECISION。长期路线第二阶段未训练，第一阶段正式物理门禁不变。

后续只设计先同两窗四组12h（每窗缺08—13六帧共12），通过后再24h；不按当前两个窗口选择最终模型或在2023拟合参数。缺作者完整训练入口/2000—2022数据/独立验证、多种子训练消融、真实观测密度及Z/ZG/时间/Swarm气动姿态推力/共同受力条件。当前停止，不继续12/24h、训练/TIE/轨道；Git同步以实际远端HEAD为准。

## 2026-10-22｜Jan4四模型连续12小时与训练准备静态审查

目标：沿用既有六小时官方路径完成一个Jan4 01→13窗口，不拼接、不输入中途真值；Mar24只设计，训练资源只读。先核对clean main本地9447e785、远端a1b474；通过有效同用户Git认证通道安全push成功，ls-remote核验9447e785，未重提交历史/强推。

新增独立run/supervise/analyze/audit/write脚本与12步5测试，复用原autoregression/profiling/log隔离层。全237测试27.861秒通过，旧ERFA合成dubious-year警告原样保存。预注册docs/FOURCASTDEN_TWELVE_HOUR_PREREGISTRATION.md先冻结前6步精确门槛和原指标容差；按既有保守600秒/4GiB/800MiB监督，磁盘20GiB门禁。既有权重/static/原作者树/旧数据结果全部保护SHA。

--fetch只获取Jan4 08—13六NPZ，目录元数据/206/Content-Range/CRC/SHA/14键/shape/float32/finite哨兵/正DEN与TN/ZG单调通过，网络13,442,650字节，无失败重试，raw0444。00—07用symlink只读。新preflight逐一数据和配置SHA后启动一次监督进程，4模型各12forward共48、0额外GPU预检，各自独立初始化；future aux/scalar逐时对齐，仅物理171状态自回归，History第三步起两个预测状态。严格checkpoint/FP32/TF32关闭，Flow增量和log10/static_log/pow10沿用验证层，未改原源码/权重/统计。

真实hooks前6步input/scalar/raw/state精确等于旧6h（最大差0），means/std亦精确；执行完原六变量summary及旧DEN指标前24模型时效全部精确相同，prefix_metrics_gate.json。无teacher forcing/裁剪/补零，48输出finite/正DEN/正TN。独立NumPy公共8208通道时效以及native指标复核通过，保留原rtol2e-5/ACC2e-6与公共1e-12；逐层/极区/顶部/固定upper20—28/near21—23及持续性全部保存。

+12h near相对RMS D/F/log/H=1.331348/1.623416/1.446208/1.899883%，全层DEN平均RMSE=2.3451913e-10/3.0523764e-10/2.3876184e-10/8.3372090e-10kg/m3。Direct本窗口+2—12较低；near D/F/log+9h峰后小降，History+11h峰后降，History全层绝对仍持续增大，不能以增长比单独称稳定或选全年模型。Z为位势高度、near是参考中位压力层非固定450km。Kp原NPZ约3.30—4.633，非安静基准，不将误差曲线直接归因驱动。

监督39.435960秒/峰RSS1,489,559,552字节，GPUworker30.077811秒含I/O/加载/指标/保存；12forward D358.082ms含首次冷、F217.901/log219.404/H225.480，CUDAallocated峰315.70—329.25MiB。独立分析9.1605秒。新8图/8类CSV、配置/逐步物理范围/反馈与保护审计，大预测NPZ不入Git；完整体积与SHA见final_delivery_audit.json。静态作者README明确推理包，Lightning残留value/flow/warp接口与实际AFNONet不等同，缺完整训练入口及2000—2021训练/2022验证数据和四变体精确协议；未下载/训练/安装。未来Mar24缺08—13六帧，本次仅设计。正式外部高度/气动/受力/观测验证门禁继续。

命令：source scripts/activate310.sh；unittest discover；run_fourcastden_twelve_hour_jan4.py --fetch；无参preflight；supervise_fourcastden_twelve_hour_jan4.py；analyze；audit；write_reports；audit --final。无额外模型推理/重试，未TIE/RK45/训练/Mar2412h或24h。成果完成后安全Git同步并核验远端，结束停止。

## 2026-10-22｜Mar24连续12小时与Jan4同lead离线对照

先读取AGENTS/STATUS/WORKLOG、Mar24方案/长时决策/训练审查/Jan4与旧6h报告，核实clean main本地与远端均b081de700089634221381d9ee4aad2eb6e2355b9。复用四官方权重/static/static_log/原作者循环与隔离log兼容层，不修改作者树/权重/归一化。新增独立run/supervise/analyze/audit/compare/write与2日期隔离/精确门禁测试，全239测试27.884秒通过（旧ERFA合成warning保留），原12步CPU四模式毒化与History末步窗口测试一并通过。

新预注册固定Mar24 01→13、48forward/0额外GPU预检，网络25MiB、GPU600秒、RAM4GiB、新文件800MiB/磁盘20GiB硬门禁。目录先确认六08—13成员、压缩12,469,476字节；Range实际13,452,428字节，全206/Content-Range/CRC/SHA/14键/shape/finite哨兵/正DEN和TN/ZG单调通过，无失败下载/重试，raw0444；00—07只读，不重下。Jan4原结果和代码/数据/配置纳入保护SHA。

preflight后只启动一次GPUworker，四模型各完整12步，未来物理真值仅评价，aux/scalar按作者给定HINDCAST；Flow normalized增量、log10/static_log/pow10、History滚动双历史保持。真实hooks前6步input/scalar/raw/state/means/std全部与Mar24旧6h精确相同，独立旧六变量summary和DEN组指标亦精确一致；没有在+6h输入真值或拼接6h。48状态finite/正DEN/TN，无裁剪/补零/平滑/自动重试，原门槛未放宽；公共NumPy8208通道时效与native指标独立复核，逐层/ACC/极值/偏差/持续性全保留。

Mar24 +12 near相对RMS D/F/log/H=3.759760/3.964593/3.674795/4.078700%，全层平均绝对DEN=7.8960708e-10/9.1789238e-10/7.6516976e-10/1.3607688e-9kg/m3。near Flow+1最低、History+2—4、log+5—12；+12固定upper20—28则Direct最低，不能挑层排名。Mar24 near组+1/+2为20/21/22，+3—11为20/21，+12再次20/21/22，需分组变化解释；Jan4组始终21/22/23。+12 Mar24 near误差约Jan4的2.15—2.82倍，仅条件比较，不作地磁因果/真实大气或轨道精度。History局地顶部/极区有优势但全层绝对始终最高；四组误差后段起伏非单调。原作者Kp04时7.8833降至13时2.5833，F107/F107A逐时原样保存，未用GFZ替代或由误差估物理时延。

监督39.969886秒、RSS峰1,494,986,752字节，GPUworker30.514212秒含加载/IO/指标/保存；网络12forward合计D352.574/F218.047/log214.306/H220.807ms，CUDAallocated315.70—329.25MiB；独立分析9.125692秒。新增物理解码hook计时约0.019—0.033秒/组，属于loop独立检查成本，Jan4原未单独计时记N/A，不填0/不混纯网络与端到端。新16图（Mar24单窗8+两窗8）与本次8类/两窗6类CSV、完整配置/日志/SHA/原指标与物理指标保留，大NPZ只本地。最终体积和保护计数见final_delivery_audit.json。

训练静态计划明确：先请求作者完整入口/四变体配置/训练验证清单与许可/统计采样种子学习曲线（未发送联系消息），再取得非2023合法小样本、隔离数据与训练工程、A100资源预检、重训Direct、单因素多步/分层损失/多seed。2023不调参，缺原协议不能称完整论文训练复现；本次未训练/微调/下载训练集/24h/TIE/RK45。更新LONG_HORIZON_DECISION与PHASE2，24h仅候选需另授权和24步毒化/12h前缀门禁。正式高度/气动/推力/受力与观测验证门禁继续。

命令：source scripts/activate310.sh；unittest discover；run_fourcastden_twelve_hour_mar24.py --fetch；无参preflight；supervise；analyze；compare（Jan4只读）；audit；write_reports；audit --final。检查敏感信息/ignore/历史SHA，提交轻量成果并安全推送核远端；完成后停止等待新指令。

发布阶段纠正：新两窗汇总CSV原CRLF触发git diff --check，转LF后解析行列精确不变，未动模型数组/旧实验；修正新CSV写入器lineterminator。保留原final审计快照，追加publication_line_endings_audit及publication_delivery_audit，后者是最终当前SHA清单。无新增forward。

## 2026-10-23｜FourCastDEN训练资源实时核查与独立合成训练工程

读取长期规则/进度/训练审查计划/两窗12h结果与phase2；clean main与远端均ef28fb9bc2628c2473cf92f50a887695cac4be80。仅本次授权合成工程，不真实训练/微调/新预测/TIE/RK45。官方四权重/static/原作者树/旧实验保护789项SHA，最终独立复核。

先直接API小元数据：Zenodo22250237跳22250238，HTTP200，软件4文件（source/static/static_log/checkpoint_files）；21859635HTTP200，仅2023.zip。原source zip MD5匹配官方8d8fd015f933455c74e0610d864664f0，核全成员、README及残留代码。记录作者/日期/无字符串version/版本关系、完整文件大小checksum和Apache2.0/CCBY4.0；没有公开非2023目录或完整训练入口/四变体活动配置/学习曲线。MDPI正文和XML403、网页工具429；Crossref200匹配论文标题、四作者及摘要，全文其他资源不能断言已排除。不下载大型归档/训练数据/旧权重，不发送联系消息。原源码根无LICENSE文件，记录声明许可与原AFNO引用链要后续确认，不修改/复制第三方。依赖只现有torch/numpy/timm/einops，未安装。

独立src/training/pipeline实现AFNONet原结构随机初始化、EpochPairs合法年份/UTC/连续/跨年/跨split拒绝、目标aux/scalar与当前171state拼177、目标171只label、OfficialFrameSource复用原get_data、174仿射归一化组件、MSE/显式优化器调度/梯度clip与有限性、validation无更新、checkpoint严格model_state/optimizer/scheduler/step/Python NumPy CPU CUDA RNG/模式/config/元数据和可信本地恢复。真实adapter仅实现未真实数据运行。配置JSON明确独立假设/合成无物理单位，不冒充原训练损失/纬度权重/优化器协议。原64,695,744参数网络不缩小，输入177+4/输出171。

新增8 CPU测试，247全套27.191秒通过（旧ERFA合成warning不屏蔽）：梯度/更新/shape、no_grad验证、带动量optimizer恢复/调度/RNG/step及下一步与连续精确等价、同seed复现、未来目标毒化输入不变、年份split/时区/缺帧跨年拒绝、归一化与错误输入/不可信checkpoint拒绝。GPU使用同架构随机初始化、不load任何官方checkpoint、不读真实NPZ。

v1首次GPU监督4.679802秒，确定性CuBLAS在第一forward报缺CUBLAS_WORKSPACE_CONFIG，0完成step/0更新/无checkpoint；保留失败日志、原preflight/源码SHA。未取消确定性；新独立cublas_v2在torch导入前设:4096:8，剩余295秒监督。成功训练3步，step2保存唯一checkpoint、释放原模型、重建后严格恢复hash/optimizer/scheduler/step再继续step3；validation另合成无更新。两次监督累计12.246402秒<300，成功监督7.566601秒/worker5.407854秒，GPU进程峰1,335,885,824字节<20GiB，CUDAallocated641,605,120/reserved744,488,960字节，CPU峰1,390,276KiB。

合成loss141.807479858→141.802276611→141.797103882，裁剪前梯度51.9373/51.9301/51.9226，参数更新真实，纯工程不作大气精度改善。原norm.weight/bias未被forward使用无梯度是旧数学行为保留。SGD lr1e-4/momentum0/StepLRgamma1/clip1是资源受限合成假设；Adam参数+两动量checkpoint约0.75GiB超500MiB，本次唯一完整参数checkpoint258,850,242字节约246.859MiB，仅本地。CPU另用momentum0.9证明非空状态恢复，GPU空动量state不伪称Adam恢复。

形成官方资源审计/合成smoke报告、最小训练设计/数据获取及真实小样本协议/改进单因素设计；2021-04-05 00→04-08 00（73帧72pair）训练与2022-04-05→04-07（49帧48pair）验证候选日期在获取数据和看loss前冻结，未下载。优先作者完整入口/四变体配置/数据许可清单/统计采样seed日志→非2023小样本→真实数据接口审计→独立Direct baseline→K2多步再另B分层相对损失，多seed/2022验证选择，2023不拟合。24h/真实训练/TIE/RK45/AI轨道全部未执行。

命令source scripts/activate310.sh；unittest discover；run/supervise_fourcastden_training_smoke（v1失败保留）；run/supervise_fourcastden_training_smoke_cublas（新标签3步）；write_fourcastden_training_reports；audit_fourcastden_training_smoke。GPU前完整code/config SHA与资源preflight保留。最终新增体积/保护SHA/发布清单见delivery_audit.json；忽略.pt/环境/原始数据，仅提交代码/小元数据/日志/docs/配置与审计。安全Git同步后停止，等待新指令。

## 2026-10-23｜FourCastDEN真实NPZ只读接口与训练资料准备

首检clean main/远端f3c788b5c1084137c0f2f07730c203edfbf6ed0b，读长期规则/训练设计数据与改进方案/上轮审计。复用原pipeline.py、普通static、三真实Jan4 00/01/02，不训练不修改历史。新readonly_interface不是Dataset，仅在inference_mode返回hash/shape证据。脚本构造不含网络的TGCMForecast对象，调用原inference拼接，到forecast边界捕获输入后专用异常中止；patch禁止Module调用/backward/DirectTrainer初始化，CUDA_VISIBLE_DEVICES为空。0模型forward/真实loss/backward/optimizer.step，无新预测、合成训练、TIE/RK45/下载数据或发邮件。

初次v1将辅助AffineNormalizer float64输出错误要求与作者float32逐元素相同，在约一float32末位差（首帧最大4.768e-7）处断言失败，原checker/日志/initial_failure完整保留。新v2分开原32位精确验证与辅助64位差异记录，不修改raw/static/pipeline或放宽实际input门槛。三帧辅助最大差9.536743e-7；actual OfficialFrameSource与作者输入逐元素差0。DEN往返最大相对约4.136e-8，接近零UN可约0.003068相对差但最大绝对仅2.5e-5m/s，理论float32往返界通过，绝对/相对/SI全部CSV不隐去。

v2实际CPU8.060616秒，全部14键/shape/dtype/finite/abs>1e30/正TN TLBC DEN/ZG递增通过；无缺失字段和top padding补0。174物理/LBC按原mean/std float32精确，固定3scalar公式在浮点界内，实际全部4scalar/目标6aux/171truth与原官方捕获逐元素一致。00→01和01→02都从真实当前state只读组装，后者不是重跑自回归；旧00→01真实forward input0/scalars0精确复现，不执行网络。

对官方get_data返回目标171和独立source目标state分别毒化（aux/scalar不动），input/scalar SHA不变/target SHA变；未来真值不进入当前state。原EpochPairs train/validation对2023仍拒绝，不绕过年份创建可训练Dataset。8新只读/时间测试+3既有时间隔离测试共11通过（新测试首次把shape异常期望写错ValueError，而npassert实际AssertionError，修正测试期望，失败日志保留）；没有重跑247全套中的合成训练。2000—2021各年/2022合法，重复/不连续/跨年/跨split/非UTC/naive/非法shape/NaN拒绝。作者epochs原为文件名UTC契约下naive，核实具体小时后登记UTC，不把外部非UTC直接重标。

官方继续核查限定两个known versions/latest，均200并与上轮响应SHA相同，无新增训练入口/非2023文件清单；MDPI通讯页一次403，网页查询无有用官方新资源，未猜邮箱/URL或重复批量请求。英文邮件draft仅写待核实通讯作者/邮箱和用户署名，不发送。GFZ官方数据页确认历史驱动/API/桶起点约定，不下载2021/2022值；现有本地驱动仅2023。

已有S7 secondary_010坐标lat36/lon72/lev29/ilev29与普通static逐元素相同；TN/UN/VN28有效层由原read_var已核实top fill裁剪，Z非ZG/cgs转换被原源码注释。S7具TN/风/DEN/Z/ZG/NE/LBC/f107d/f107a/Kp所需字段（Kp大小写，不是小写kp）；静态mag年覆盖另保存，不等于模型物理分布相同。备用方案：各年03-29 00起7天候选预热后训练2021-04-05→08/验证2022-04-05→07，仅设计10/9天连续，避免未严格等价continuation。历史S7实测9天10分钟1382.676秒/4MPI/2.571GB；粗外推两run约3000秒，2倍安全6000秒/4GiB建议未来预算非实测，不在本次启动。候选新驱动/初态/预热/14字段/小时瞬时筛选/来源许可/统计都需另授权和审计，不能称原作者训练数据。

交付REAL_DATA_INTERFACE_AUDIT与roundtripCSV/输入目标hash/毒化/数据范围/源码与staticSHA；AUTHOR_RESOURCE_REQUEST草稿、ALTERNATIVE_TRAINING_DATA_PLAN、REAL_TRAINING_READINESS。更新TRAINING_IMPLEMENTATION_PLAN是用户授权文档更新，最终保护审计记录该项允许变化，所有原代码/科学历史/权重/上轮synthetic_step2.pt不改。真实训练仍缺合法非2023数据/许可/统计来源/配置/科学优化器/算力checkpoint预算，SGD合成配方不直接继承。K1真实baseline后K2单因素，2022验证选择、2023不调参，额外计算单列。

命令source scripts/activate310.sh；CUDA_VISIBLE_DEVICES='' audit_fourcastden_real_data_interface.py（v1精度诊断失败留档，v2精确正式检查通过）；仅新8+旧3时间unittest；write_fourcastden_real_interface_report；finalize_fourcastden_real_interface。全部新增<200MiB（实际见delivery_audit），大资产/原NPZ/checkpoint不提交。检查敏感/ignore/历史SHA后commit安全推送核main；本次结束停止，不自动真实训练/仿真/邮件发送。

## 2026-10-23：新年份历史驱动门禁与2022诊断

- 起始本地/远端main均7927b10c2d794246ae6bbbcb98e24283ca05a158。
- GFZ小范围Fobs获取发现2021-05-09缺测−1，保留HTTP200响应与SHA，失败即停，2021无GPI/模型启动；2022 Fobs94条、def Kp112条，6727字节，NETCDF3 GPI与fsum平均/独立插值通过。
- 2022静态门禁后仅一次4MPI十分钟诊断，2.489824秒、992227328字节峰值RSS、67015120字节NetCDF、正常退出。14字段与实际模型驱动核验成功；初猜/早期暖态均不能训练。
- 新增11项CPU聚焦测试通过；未重跑GPU训练/预测/轨道/旧模型。825项旧保护清单核验，824匹配，唯一旧进度文档差异已在前次提交，本次未改。
- gpigen公开源码有fill_fobs及不同有效终点语义，不据此填补缺测；未来122帧及7天候选预热仅资源/版本设计，不实际运行。

## 2026-10-23：2021真实观测缺口调查

- 起始本地与远端main均a25bb3a63bb0c03211b62353aac7a994649a2207，工作区干净。
- 保留原GFZ95日原件，FTP年度ASCII61,627字节与原Fobs全重叠精确一致；新05-07至11小JSON仍−1。年度文件提取15天120个def Kp桶。
- 加拿大门户TLS/工具超时，未关闭证书验证；公开fluxtable HTTP206小片二分定位，实际表内05-09无记录，保留重复时间行，不挑行。CelesTrak25,000字节HTTP206取76.2/INT。NOAA季度7,554字节取76候选，但按事前0.55sfu标准，49日23失败、最大8.8，不采用。
- 独立恢复门禁10测试与旧驱动/配置11测试通过，旧2021/2022证据SHA保护通过。敏感性ΔFobs/81及条件平均值只方法研究，未生成驱动版本。
- 最终DATA_GAP_UNRESOLVED；没有GPI、模型启动、GPU、训练、轨道或AI预测。下一阶段等待可信观测/质量解释或另行审查估算驱动方案。

## 2026-10-23：training_window_mar23_v2预注册和两年诊断

- 起始本地/远端80630055554be0bc6ba8e6a6be5238928acc6ec5，干净；先冻结新旧配置JSON，不修改旧日期和缺测证据。
- 边界代码计算：2021 raw03-14至28、Fobs02-02至05-07；2022 raw03-14至27、Fobs02-02至05-06。复用现有GFZ原件，只补2022各13天Fobs/Kp，新增HTTP200正文4110字节。两年完整性门禁均通过后才生成新GPI；无估算/Fadj/跨年替代。
- 新GPI NETCDF3/i4+f8、81日fsum与全合法域独立多项式/Kp插值通过。新脚本复用旧builder及GpiDriver，旧脚本和输出均不改。
- 两年静态门禁后各正式启动一次4MPI/OMP1、600秒模拟，2021墙钟2.632098秒/RSS991989760字节；2022墙钟2.432667秒/RSS988168192字节；各67015128字节NetCDF，退出0/4个NORMAL EXIT，无重试。
- 每分钟驱动、暖态输出、14键、padding及作者lat/lon/lev/ilev精确一致；11项新窗口测试通过。所有诊断记录NOT_TRAINING_DATA，无多日/训练/AI/轨道任务。
- 122小时帧及7天候选预热只设计：19天约49分钟历史外推，候选6000秒；根据实际8.04MB/次历史记录修正默认输出预算至8GiB。预热/跨日/分布和训练统计风险保持。

## 2026-10-23：2021十天单次连续运行与候选提取

- 起始本地/远端main一致b530f2040d5ccc61b250749d87470d5b7c5bdb47。复用冻结exe/2002初猜/2021 GPI/apex，HEELIS/GSWM/SECFLDS不裁减，6项静态测试后只启动一次固定tag，无Restart、无重试。
- 实际UTC 2026-10-23 04:27:25至04:53:02；模型2021-03-16 00至03-26 00、14400×60秒，4MPI/OMP1；1537.049967秒，958.598MiB采样MPI树RSS，子进程CPU6140.521秒，NetCDF2,113,614,788字节；4NORMAL EXIT，所有监督预算内。
- 11primary/240secondary日期有序唯一，73目标时刻齐全；1440个实际十分钟驱动日志节点及240小时NetCDF核验通过（后者最大差2.84e-14），逐分钟合法域静态14401节点检查，未冒称逐分钟运行trace。
- DEN正/有限、TN146.62—956.45K、ZG递增、14字段/原生单位/28有效lev+29ilev/官方坐标匹配；绘制DEN/纬带/TN风/驱动/组分/ZG并输出逐小时CSV。时间变化不等于初态敏感性，单初场7天充分性UNVERIFIED。
- 03-23至26提取73NPZ共150,413,422字节，逐元素匹配直接NetCDF float32；72相邻小时只读作者输入/177/171/4与真值毒化通过，既有missing_value类型警告经显式mask及独立对照审查。未拟合统计、未实例化模型/forward/backward/optimizer。
- 聚焦11测试通过，2311项旧保护文件SHA一致；所有新NPZ只读且附四标签manifest。2022仅成本外推1383.345秒与方案，无2022长例/AI/轨道/训练。后续先独立验证及初始化质量配对，不自动开始。

## 2026-10-23：2022九天连续验证候选与联合质量审计

- 起始本地/远端main为10900aaf063fa8f35b858cbb4d82cdc615c276eb，干净。读取AGENTS/STATUS/WORKLOG与窗口/2021报告，逐文件复核2021交付SHA；未重跑或修改2021。
- 新2022固定tag单次4MPI/OMP1/60秒，START75/STOP84，原2002初猜、2022 GPI、相同exe/apex/HEELIS/GSWM/SECFLDS；12961个预期分钟节点静态检查。7项静态测试后启动，无Restart/重试。
- 实际2026-10-23 06:52:39至07:15:14；模型03-16 00至03-25 00，12960步/1355.167537秒，MPI退出0/4NORMAL EXIT，峰值946.609MiB树RSS、子进程CPU5413.352秒，NetCDF1,903,952,612字节，所有预算内。
- 10primary/216secondary时刻完整，1296个十分钟实际驱动日志及逐小时NetCDF通过；后者最大差2.84e-14。DEN有限正、TN146.85—1021.49K、ZG递增、14键/单位/顶padding及作者网格通过；单初场7天充分性仍UNVERIFIED。
- 提取49验证候选、101,247,255字节NPZ；48相邻小时177输入/171目标/4标量与真值毒化通过，原生单位和直接NetCDF float32逐元素一致。已有missing_value类型警告保留并经显式mask/直接对照核验，无神经网络forward/backward/optimizer。
- 联合122帧/120小时对及源SHA/网格/单位/模型/时域隔离检查通过。原生ZG450km候选小时均值的中位数2021为2.95517e-13、2022为6.78842e-13kg/m³，仅描述性分布，未用2022拟合训练统计或调参，不归因于单一活动因素/初始化误差。
- 本轮11聚焦测试通过。更新真实训练门禁：科学READY=False，先预热敏感性配对及独立训练协议/2021统计冻结；不自动真实训练、更多积分/AI/轨道。大型NC/NPZ本地保留，仅安全同步轻量结果。
- GitHub同步：主成果0c0fa857626319c71b9655dac399bd67e5d98f7b首推60秒超时，先核验远端仍旧HEAD；出站pack1,050,905字节略超默认1MiB。仅对下一Git进程设HTTP/1.1与postBuffer8MiB后正常推送，核实远端与主成果SHA相同。代理/分块兼容仅为诊断假设，不改全局配置、不强推；过程记录logs/tiegcm_2022_git_transport.json不含凭据。

## 2026-10-23：重复2022任务只读核验

用户再次提供相同2022九天任务；确认已完成，未重跑模型或覆盖结果。重新逐文件核验两年40个NetCDF卷及122个候选NPZ SHA全部一致，2022仍12960步/10主/216次/49验证候选，联合120小时对。起始本地/远端均2c8d5d8，工作区干净；本次新增模型启动0，无训练/拟合统计/额外预热。审计记录logs/tiegcm_2022_recheck_20261023T074953Z.json；科学训练READY=False，预热未验证，后续等待新授权。

## 2026-10-23：2021不同官方完整初态同历元预热敏感性

- 目标：在原2021 A轨迹只读基础上，一次B十天连续积分，仅更换合法完整初场，检验7天预热后的初始化敏感性。先读取AGENTS/STATUS/WORKLOG及2021/2022数据、窗口/门禁/原预注册判据；本地与远端main起始e3470524842cd286c0128e379cf9534e55d31856，工作区干净。
- 来源：实际NCAR官方2.0支持目录HTTP200，保存目录及元数据，只下载5°mareqx_smax一个16,993,144字节资产，SHA a710e39b9b992cab55b839e1ab11298305e02d0205135efa5a93254cb30fd4e7。实际2002 DOY80 primary/initial、trunk svn1249，上游1.95路径如实记录；原始NC只读不发布，许可证按NCAR Academic Research条款记录，无单独数据CC许可证据。
- 静态：34项当前/_NM/下边界float64、坐标及units与A一致，SOURCE_START合法。首次检查器将TI/TE原生顶部spval误当异常，0次模型启动即停止；依settei.F638—659和A/B相同mask修正检查器，保留incident，不改数据/物理/阈值。初始TN最大差696.299966K。
- 冻结：新B namelist逐字只替换A SOURCE，LABEL/SOURCE_START及全部物理、exe/apex/GPI/输出保持。启动前frozen_comparison_rules沿用DEN5%、TN10K、风矢量20m/s、组分5%及95%逐时/层/区域，组分floor1e-8不改。6项初始静态测试通过；无额外10分钟模型预检。
- 命令/环境：source scripts/activate_tiegcm.sh；run_tiegcm_2021_initial_condition.py --run-tag tiegcm_2021_spinup_initial_condition_v1 --execute。单次4MPI/OMP1/60秒，2021-03-16至26连续14400步；2026-10-23 08:11:05至08:36:12 UTC，1507.405928秒，MPI0/4 NORMAL EXIT，峰值采样树RSS951.672MiB，NetCDF2,113,615,748字节，未重试/Restart，所有监督预算内。
- 验证：audit_tiegcm_2021_initial_condition.py检查11主/240次历史、14字段/单位/顶mask/正DEN/TN及ZG递增；1440实际十分钟GPI日志与逐小时驱动通过，最大差2.84e-14。初始冷primary诊断N/A规则不放宽至暖态。既有missing_value类型警告保留，显式mask/原生检查有效，不补0。
- 配对：compare_tiegcm_2021_initial_conditions.py只读240共同小时，时间/全schema/网格/5项驱动一致，73候选/25最后24h记录，全部6纬带/层/固定ZG高度和A中位ZG选层分别统计。450km P95第1天175.262%、第7天6.694826%、第10天4.411339%；全候选5.869255%，最后24h4.796554%。所有原生层合并候选P95仅1.488771%，不能代替同高度检验。
- 结果：最后24h原生DEN逐格PASS；TN16格FAIL、风53格FAIL，O1/O2/N2/HE也FAIL；450km局部58格失败，500km候选共同覆盖69.52%。全局固定高度logRMSE斜率均负，但不等于逐小时单调/全部区域通过。未解除SPINUP_SUFFICIENCY_UNVERIFIED，科学训练READY=False。
- 独立数值复核：候选起点/最后24h起点/终点逐列numpy.interp与向量化最大相对差3.67e-15，小于预设1e-12；P95及点数比例独立复算。10项新增静态/算法测试及11项既有长例基础测试通过（共21聚焦），不声称全项目测试数量。
- 交付：3份INITIAL_STATE/SPINUP_SENSITIVITY/INITIAL_CONDITION报告、下一步决策、4个自有脚本/测试及results逐层/纬带/高度CSV和真实图；原始初场/NC及完整日志本地。未生成B训练候选，原122帧不改。
- 下一步：先审查更长预热同驱动配对的驱动/预算，必要时单独授权；2022结论不能由2021代替。真实训练、统计拟合、2022/14天积分、AI长预测、RK45均未启动。
- 最终保护复核：2556个既有科学文件SHA全部一致；独立列插值/全流程P95与点数比例在3个检查点差小于1e-12，冻结物理门槛不变。提交及推送后的真实HEAD核验保留于logs/tiegcm_2021_initial_condition_git_sync.json及最终汇报，不提交大型数据。

## 2026-10-23运行 / 2026-10-25接续：2021十四天预热双初态质量验收

- 授权范围：扩展2021 GPI，A14/B14各一次03-09至26连续24480步，14天候选预热+3天共同评价；禁止重跑旧A7/B7、2022、新NPZ或真实训练。起始main/远端ec0f2576c8210a6c1bdd2aa4ae8eb9700a39febe；发现上一任务本地同步审计JSON未跟踪，保留原文件并在本次安全纳入元数据，不改历史内容。
- 首读AGENTS/STATUS/WORKLOG及双初场/门禁/窗口资料。精确支持由代码计算：GPI raw03-07至28、Fobs01-26至05-07，102有效观测日/176个definitive桶，无缺测/重复/Fadj/估算混用；复用原GFZ年度原始文件，不新增下载。GPI SHA 6dad9d0ff290e841c32fb736b8f097365d7c4eebe2e12a0cef5c301b0eae8847；独立fsum81差1.42e-14、插值差7.11e-14，新旧共同14401分钟节点差0，原GPI未变。
- 新入口source scripts/activate_tiegcm.sh；prepare_tiegcm_2021_14day_drivers.py；run_tiegcm_2021_14day.py分prepare/execute，run_tiegcm_2021_14day_pair.py串行A→工程审计→B，无自动重试。两源及exe/apex/GPI SHA冻结，数值规则字节级复用旧冻结文件，实际实验身份/两次启动上限由独立protocol覆盖旧模板身份字段。A14/B14 namelist仅SOURCE不同，SOURCE_START80不变，实际START68/STOP85；旧LABEL文字不作为时长证据。
- 实际A14于10-23 09:03:14至09:45:50 UTC，2556.176244秒、951.789MiB采样MPI树RSS、3,581,249,880字节NC；B14于09:46:57至10:29:30，2553.404599秒、946.609MiB、3,581,251,512字节。各4MPI/OMP1/60秒、24480步/4NORMAL EXIT，18primary+408secondary/35卷，各2448十分钟实际驱动日志及每小时NetCDF驱动通过（最大差2.84e-14），全部14字段/单位/顶mask/正DEN/宽物理范围/ZG递增通过。合计5109.580844模型监督秒，完整编排5212.324348秒，无Restart/额外短例/资源超限。
- 10-25用户“继续”时确认两组已在授权单次运行中完成，进程均退出；未重新启动任何模型。原分析已完成delta14，但A14_A7因time.units不同（minutes since03-16 vs03-09）严格schema检查停止。保留失败日志；只增加各文件time按其epoch解码后与绝对2021 mtime/UTC核对，再规范time schema。所有物理schema/阈值不放宽，保存patch及前后代码SHA；交叉分析用独立calendar_v2日志完成，delta14不重算/覆盖，B14_B7离线完成。
- compare_tiegcm_2021_7vs14.py形成三套完整时间/层/6纬带/原生ZG200/300/400/450/475/500统计；独立逐记录audit_tiegcm_2021_14day_acceptance.py复算旧/新最后24h原生验收格计数完全一致，补充全候选/终点最差比例与失败小时矩阵。独立逐列numpy.interp在起点/最后24h起点/终点与向量化相对差≤3.78e-15，P95在继承1e-12数值容差内一致。11项新静态/格式/日历回归测试通过，无物理门槛调整。
- 450km原生ZG候选窗P95 5.869255%→2.081022%（降低64.54369%），最后24h4.796554%→1.904001%，终点4.411339%→1.803217%，起点6.694826%→2.285300%。DEN/TN/风全候选逐时/层/区域有效域门槛通过；HE全窗早段79格失败，最后24h通过；O1/O2/N2最后24h仍1060/1919/1633格失败，终点37/75/65。500km候选共同覆盖72.93516%，不外推、不冒称全域。分类B：明显改善但多变量未全部通过，科学训练READY=False。
- 主要组分是mmr，floor1e-8及原生N2 small不改；没有将Z当ZG、原生高度当WGS84或Swarm误差。交叉A14-A7/B14-B7仅诊断更早启动与额外历史，不直接称初态误差。旧122帧不提取/替换/追认，无训练统计拟合/神经网络forward/backward/optimizer。
- 报告：14DAY_DRIVER、14DAY_LONGRUN、SPINUP_7VS14、COMPOSITION_POLAR四份；results目录含原生逐时/层/区域/高度CSV、验收矩阵与实际7/14曲线。更新下一步决策/科学训练门禁/窗口/状态/研究计划。未来先组分调整与下边界契约审查，再审查是否超过14天；2022需另授权独立双初态（候选03-09至25），不直接套用2021。
- 最终保护：2686个既有科学文件SHA一致；70卷新增NC SHA再核验。大型NC/GPI/初场/NPZ仍留本地，仅同步代码、测试、配置、CSV、小图与报告。真实commit及远端HEAD核验保存logs/tiegcm_2021_14day_git_sync.json，禁止强推；本次结束后不自动追加积分或训练。
- 另补四轨迹共同有效域复核（仅离线）：450km四方100%覆盖、主P95降低结论不变；500km同一四方掩码下仍报告7/14各自P95和覆盖，不将域变化混为模型改善。结果four_way_common_height_domain.csv，未新增积分。

## 2026-10-25：按任务归属整理10月23日工作日志

用户明确本次为10月23日工作收尾。读取AGENTS/STATUS/WORKLOG，核对5次连续积分实际UTC、候选联合审计及7/14天验收结果，新增reports/DAILY_WORK_LOG_20261023.md。区分10月23日实际运行与10月25日离线补充验收，不重标历史日期。更新状态索引；未执行模型、训练或修改科学数据。核验文档指标与已提交成果1a21d85一致，按长期规则仅提交日志/状态文档并安全同步main。

## 2026-10-25：制作阶段汇报材料，无新增科研实验

- 目标：为下一次阶段汇报制作5—8分钟材料。读取AGENTS/STATUS/WORKLOG、阶段一、四模型五日期/两窗口12h、合成训练、2021/2022候选及7/14天预热/科学门禁报告，对照实际CSV与原图。先列出已完成/工程条件验证/未达标三类状态，归档于本地交付目录。
- 输出：10页正文+2页备份，可编辑PPTX；同一场景生成PDF预览（非Office转换）；逐页DOCX/MD讲稿（正文1569字，计划约7分钟）及追问/回答；逐页来源定义、单位/日期/SHA、图表索引与本地构建/验证源码。内部内容默认不公开，deliverables路径显式gitignore。
- 实际图：2023 Jan4/Mar24四模型完整1—12h共96点，直接读原CSV并逐一核对+12h；2021双初态原生ZG450km7/14天三时窗P95柱图，64.54%明确解释为初态敏感性差异相对下降，不是AI精度改善。122候选、177/171/4接口、HE范围/组分失败/500km72.94%有效域及科学训练READY=False均有明确范围。无曲线拟合、无伪造指标，原科研结果未改。
- 工具：优先.venv310和既有matplotlib/Pillow；必要增加python-pptx/python-docx/reportlab/PyMuPDF及3个依赖，前后锁比对仅7项新增，无原数值包移除或升级。中文Noto Sans SC由官方Google Fonts源取得，SIL OFL、实际URL/SHA/许可保留在项目内，不全局安装字体。
- 命令：source scripts/activate_orbit.sh；本地source/build_report.py生成；source/validate_artifacts.py检查。PPTX与DOCX ZIP/解析通过，12页PDF全部渲染、中文glyph覆盖、所有原生shape/文本边界和行高检查通过；逐页联系表及核心页检查未见遮挡或乱码。无MS Office/LibreOffice客户端，不能声称做过Office实际渲染；PDF为可直接阅读的同源版式预览。
- 发布：公开仅scripts/reporting通用渲染器/说明、已有公开科学报告和指标文件的SHA列表、依赖锁及状态日志；不提交PPT/PDF/讲稿/内部场景/缩略图。全部科学来源SHA保持，未启动TIE-GCM、FourCastDEN推理/训练或RK45。安全同步main并核验远端，完成后停止等待指令。
- 本次同步实际结果：公开辅助提交c10e0828c2ff0b353c6404cbb85cc242e12db55a已本地生成；默认push与单进程HTTP/1.1+8MiB postBuffer push均60秒超时，随后15秒dry-run也超时。每次之后核查远端，仍4bda69aa06c32fdc01086c83b3af7f746409ea99，未盲目重复或强推，未存储/打印凭据、未改全局配置。读取正常而写入链路超时的具体原因未确定；保留全部本地提交，内部材料不上传。

## 2026-10-25：恢复汇报辅助代码同步

用户要求再次提交。检查唯一工作区、规则/状态/日志、干净main、正确origin及远端4bda69a，确认此前两个本地提交未收到。使用同用户现有有效认证通道及仅Git进程HTTP/1.1、8MiB postBuffer，安全推送4bda69a→f789748成功，无强推或凭据存储/全局配置修改。更新同步状态记录后再安全推送并核验最终SHA。没有科研运行，内部deliverables仍被忽略且未上传。

## 2026-10-30：TIE-GCM 14天预热组分根因分析（仅离线）

- 先核对唯一工作区/AGENTS/STATUS/WORKLOG、指定7/14报告、科学门禁、候选联合审计及main；本地/远端起始均66e6360，工作区干净。读取四组原始次历史、官方完整初态及comp/lbc/comp_o2o/nchist/fields/diags等源码，不修改第三方或历史结果。
- 入口source scripts/activate_orbit.sh；新增analyze_tiegcm_composition_root_cause_20261030.py流式读取，170.86秒完成240+408对小时记录。绝对日历/mtime/网格/schema/mask/非有限检查、同驱动及候选/最后24h/终点门禁独立复算通过；O1/O2/N2全候选4315/6014/5226、最后24h1060/1919/1633、终点37/75/65全部精确复现。五实际驱动最大差0。
- 新增摘要、边界相邻演化、small贡献与原始交叉检查、旧SHA审计及绘图入口。857项历史科学资产包括原primary、候选NPZ和TIE原源码SHA与旧台账一致；108卷次历史读取前后不变。全部CSV/7图/来源哈希保存在独立results标签，83MiB完整逐小时层区域表只本地，公开轻量汇总，原122帧不改。
- 关键证据：组分lev中点、ZG ilev界面，索引0底部；内部高度按压力坐标插值，顶中点高度N/A不外推。lbc固定矩阵约束O1+O2=.234、O1梯度、He边界，不是分别固定O1/O2；GSWM动态T/U/V/Z并非逐时组分真值。comp/addiag的N2闭合、small/归一化及化学/输运耦合有直接源码；闭合残差约4.82e-8。近small组对N2平方相对误差贡献逐小时中位98.94%，只占超限点中位0.01127%；不能解释大量内部非痕量失败，也不据此删点/改floor。具体过程贡献和调整时标仍待预算诊断，不夸称已定位唯一物理机制。
- 验证：首次pytest命令因环境未装pytest退出，无测试执行；未安装依赖，随后直接执行4项同一合成断言全部通过，日志保留。不是新物理实验验证。报告列明未加权新增描述统计与历史加权P95/逐点门禁的差异，不重定义原判据。
- 交付reports/TIEGCM_2021_COMPOSITION_ROOT_CAUSE_ANALYSIS_20261030.md及results审计、脚本、测试。明确下一步短时过程预算/前缀一致性和备用21天双初态资源方案均仅设计，需另授权；2022仍待独立敏感性。没有TIE/MPI、Restart、网络forward/backward、训练统计或轨道运行。SCIENCE_TRAINING_READY=False与原候选标签保持。结束安全同步main并独立核验远端，不强推。
- 本轮实际同步：科学交付提交e3af599d802aeab9e361491b7d954967d96ffadf已保存。安全HTTP/1.1推送60秒超时后先查远端，仍66e6360，未实际收到；同步审计留本地忽略日志。未强推或覆盖远端，未泄露凭据。最终同步状态以最后实际核验为准，不能将本地提交当作远端成功。

## 2026-10-30：按用户指令继续GitHub推送

先核对唯一路径、AGENTS既有规则、STATUS/WORKLOG、干净main、正确HTTPS origin及本地49419c0/远端66e6360。安全HTTP/1.1+8MiB postBuffer第一次55秒超时；远端核查未收到。确认仅一个同用户有效VS Code认证socket，第二次使用同通道、禁用Expect等待并延长监督至150秒，仍超时，无成功传输响应。之后独立ls-remote仍66e6360，不能报告成功；保留全部本地成果与忽略同步日志，不强推、不存储或打印凭据、不改全局配置。仅记录重试事实，无科研运行或数据改动。停止自动重试。

## 2026-10-30：恢复组分离线分析成果同步

按用户继续推送指令，核对干净main、本地4f4d322与远端66e6360。凭据fill预检15秒等待未返回；禁止交互的隔离检查明确要求GitHub用户名。通过GitHub连接器只读核实登录账号hhtbbc后，仅在Git进程设置credential.username=hhtbbc，继续复用同用户现有VS Code认证socket，25秒有界push成功66e6360→4f4d322。独立ls-remote已确认相同SHA。没有输出/写入令牌、修改全局配置或remote，没有新科研执行。更新成功记录后安全同步此元数据提交并核对最终HEAD。

## 2026-10-30：TIE-GCM组分短时过程预算前置核查

- 读取AGENTS/STATUS/WORKLOG及用户指定根因/预热/极区报告，检查干净main、本地ae78b9e比远端4f4d322多一项同步说明，保留原提交，不覆盖。源码审查comp、comp_o2o、lbc、hdif、smooth、cons、pdynamo、rdsource、advance、nchist等；没有修改/编译TIE原树。
- 激活source scripts/activate_orbit.sh，运行python scripts/audit_tiegcm_process_budget.py。共同A14/B14 primary_015为2021 DOY82 00、iter118080、34项标准预报/历史/LBC字段完整；五实际驱动差0，0—6h七个原次历史时刻完整，四坐标相同，原namelist仅SOURCE不同。按旧delivery SHA及读取前后再次验证源卷。
- 前置阻碍：四内部磁坐标数组PHIM3D/EPHI3D/ELAM3D/EMZ3D未保存；pdynamo首步重建路径及历史continuation失败不允许把结构完整当无损恢复PASS。旧2023反例不是2021本轮实测FAIL，2021前缀未运行。选定历史未保存fs/原生成损失、逐步平流、隐式算子分量、滤波及截断修正。按用户停止条件，实际MPI启动0、模型步数0、GPU0、无Restart或新分支积分。
- 交付16条带源码位置/输入输出/SHA映射；推导mmr、2dt隐式三对角预算、NM记忆桥接、Shapiro/Fourier、NM时间滤波和small归一化的独立记账，N2为负三组分和派生贡献。提出1e-12+1e-10尺度的双精度逐点闭合候选并标待求解器资格验证，未改变旧物理门槛，不进行事后PASS调整。
- 已有连续轨迹只读+6h净变化RMS A/B：O1 .04103350/.04183313、O2 .00646782/.00655947、N2 .03485958/.03561001 mmr；不称作过程贡献。N2增量代数关系残差最大8.72e-8是float32存储量级，不是物理预算闭合。输出逐时层/6区域CSV、净变化/AB对比/五图；所有未观测过程贡献与闭合R留空并标NOT_EVALUABLE，未生成假过程柱图。
- 审查主脚本6.558秒、Python峰值RSS154.72MiB，产物约2MiB；没有使用模型180秒MPI预算。python tests/test_tiegcm_process_budget.py的7项CPU合成算术/门禁/非有限/缺项拒绝测试通过，无新增依赖。日志logs/tiegcm_process_budget_v1_{audit,tests}.log。
- 新报告reports/TIEGCM_2021_PROCESS_BUDGET_DIAGNOSTICS.md、configs/tiegcm_process_budget_v1.json、src/atmosphere/tiegcm_process_budget.py及独立结果标签。旧A7/B7/A14/B14、122候选、科学训练READY=False保持。下一阶段恢复探针/checkpoint资格、插桩等价性及闭合资格需独立明确协议；不自动执行新实验。按长期规则安全同步main、保存真实远端核验，不强推。

## 2026-10-30：运行时状态恢复、插桩与预算三阶段门禁

- 核对唯一工作区/AGENTS/STATUS/WORKLOG、上一轮PROCESS_BUDGET及旧CONTINUATION报告、当前真实Git：本地/远端a53ce69646eb8a49e797777af98c57753f1f7ef7且干净。用户最新明确禁止未经授权同步，本轮不push/fetch/reset/clean/rebase，不覆盖旧提交和科研产物。
- 审查实际构建Srcfiles/Depends/Make.env/Make.workspace：97个有效源码、同exe SHA f60832a66caf7f95d5de8e7aafa44f0b6981ae38d130fe237b9df28fdf896776、GNU12 -fdefault-real-8/-O2及原GNU兼容/apex覆盖，不编译新模型。状态表107行与516条模块/SAVE声明候选索引；明确不是全程序活跃性证明，未知生命周期/单位保留待核查。审查pdynamo四原生磁数组、fields同名legacy数组、ESMF对象、当前/NM双缓冲、化学工作区、扩散/滤波、驱动与时间/历史控制。
- 冻结新suiteprotocol：2021-03-23 00源为A14/primary_015，C00→20、S00→10、R10→20原生continuation；3启动/40步、4MPI/OMP1/60秒，上限每次60s/合计180s、RSS16GiB、新增512MiB/卷256MiB/余盘20GiB。仅新独立目录，无旧模型重跑、无源码/物理阈值修改。copy完整S primary到R后省略SOURCE，不重标时刻、不补NM、最大记录≤START。
- 命令：source scripts/activate_tiegcm.sh；python scripts/run_tiegcm_runtime_restart_audit.py > logs/tiegcm_runtime_restart_audit_v1_suite.log。C20步3.323357s/RSS910262272字节，S10步2.182291s/901955584，R10步1.991724s/900648960；三者MPI0/各4NORMAL EXIT。总7.497372s，原始NC168017388字节，均预算内，无第4次启动/重试。
- 原离线compare在控制前缀误用bitwise断言停止，原脚本/错误log/SHA保留；从实际数据发现28项仅末位差，全部34项按原冻结SI atol/rtol通过，最坏归一化0.787726，6LBC位级相同。没有更改预注册数值阈值，没有将位级不一致改成一致。source scripts/activate_orbit.sh；python scripts/analyze_tiegcm_runtime_restart_audit.py仅离线完成比较。
- 终点原生恢复FAIL：28/34 primary、9/9核心secondary超差；24补充共同场精确比较18差/6同。TN最大0.214774K、UN/VN0.615428/0.945317m/s、O1 1.97465e-4mmr、POTEN6.802985V、DEN5.38805e-12kg/m3、ZG254.28m。中断前舍入/MPI量级差与恢复后大差异分开，未声称唯一根因是四数组，也未比较未观测原生内部场。源copy00:10的34数组append后仍位级不变，驱动完整精度最大差1.42109e-14，日志三位精度核查及DEN正/TN宽范围/ZG递增通过。
- 后续命令：python scripts/audit_tiegcm_runtime_state_inventory.py；python scripts/finalize_tiegcm_runtime_restart_audit.py。2346原保护文件SHA一致，含122候选、70A14/B14NC、旧科学交付及TIE原源。新测试python tests/test_runtime_restart_audit.py：6项配置/原生模式/限额/冻结mmr规则测试通过（0.005s）；按用户要求未重复旧7项预算CPU测试。没有模型插桩构建、没有阶段二/三积分、没有真实预算贡献值，缺项/R留空。
- 交付三报告、结果tiegcm_runtime_restart_audit_v1、冻结实验元数据/原始NC/输入输出SHA/控制前缀和67行终点统计/真实差场图/独立故障记录。四门禁FAIL/PARTIAL/PARTIAL/FAIL，PARTIAL只表静态方案已有而下游未执行；scientific_training_READY=false不解除。下一阶段先明确恢复诊断/内部原生状态序列化和短验证协议，不能直接延长预热或开展预算/训练。
- 本轮只建立本地审查提交，远端保持原状态，不推送；实际本地SHA及只读远端核查写入本地logs/tiegcm_runtime_restart_audit_v1_git_state.json。结束停止，不自动追加任何实验。
- 交付检查：代码/报告/CSV/JSON的git whitespace检查单独通过；原模型stdout和冻结namelist含原生尾随空格，保留原字节以维护SHA审计，不对实验输入/原日志做格式化。分阶段停止与完整性最终复核通过不改变科学恢复FAIL结论。


## 2026-10-31：重启首分叉定位与主线恢复（离线）

- 依次读取AGENTS/STATUS/WORKLOG及runtime、instrumentation、stepwise和process-budget报告，核对真实本地工作区；起始HEAD 86c0d97a44812f0373fe47303a83e305df2fa4cc、只读git ls-remote远端main a53ce69646eb8a49e797777af98c57753f1f7ef7，保留原未推送提交。不fetch/reset/clean/rebase/push。用户最近明确远端限制继续执行。
- 实际审查tgcm→init/readsource→magdyn/init_lbc→advance→pefield→dynamics→pdynamo调用顺序，源文件行号/SHA及首步分支索引独立保存。R省略SOURCE/SOURCE_START，按START在独立OUTPUT找到n=2的00:10，绝对iter118090；首恢复步00:11与连续同UTC，但istep=1对11。新增确认pdynamo首步二维几何重映射也需排查，不能把四磁数组当唯一原因。
- source scripts/activate_orbit.sh；python scripts/analyze_tiegcm_restart_divergence.py。首v1离线因旧冻结JSON只枚举primary、无DEN条目而KeyError，错误日志logs/tiegcm_restart_divergence_v1.log保留，无模型启动。v2显式沿用旧analyzer UNIT政策（DEN atol=1e-25 SI、ZG沿Z、N2沿O1，float32 rtol=1e-6），没有放宽阈值；新独立results/tiegcm_restart_divergence_v2不覆盖失败标签。
- 成功命令同上，日志logs/tiegcm_restart_divergence_v2.log。独立复算111行字段比较，对核心终点43行与历史结果核对一致；12条CF/UTC/iter记录、160条rank分钟驱动日志核验；2346项历史SHA通过。8.916242秒、进程峰值RSS61.105MiB；新模型启动0、积分步0、GPU0、编译0、物理补丁0。
- 34项文件内00:10检查点保真；C/S前缀存在末位差但冻结数值全部PASS；终点28/34 primary、9/9 secondary FAIL，TN/UN/VN/POTEN/ZG最大差仍0.214774K/0.615428m/s/0.945317m/s/6.802985V/254.28m。读后RAM、首次完整步、四原生磁数组数值均未捕获，不能把文件内相等说成内存恢复PASS；第一处恢复特有分叉准确分钟仍UNOBSERVED。
- 新测试python tests/test_tiegcm_restart_divergence.py，4项通过0.020秒：异CF起算原点等价、错误年份拒绝、mask差异拒绝、NaN不被mask遮蔽。未重复旧7项预算/旧6项恢复测试，未重跑原三组模型。未安装依赖。
- 交付首分叉/内部影响报告、最小探针及条件修复方案（未实现未运行）、主线决策B，以及docs/TIEGCM_END_TO_END_EXPLAINED.md中文详细原理、源码入口、全数据流Mermaid与3分钟领导讲解。原源码和阈值不改；无证据支持实际恢复补丁，未假称修复成功。
- 项目决策B：已有17天完整连续轨迹不依赖Restart；重启失败不自动否定连续轨迹工程/有界敏感性研究，但组分/2022/训练协议门禁独立保留。Restart FAIL、插桩PARTIAL、预算PARTIAL、科学训练FAIL；122帧候选不重提取/不拟合统计/不训练，不延长预热或新轨道。下一任务优先数据科学质量和训练协议，恢复工程按最小探针有限投入，任何新数值实验仍等待授权。
- 本轮仅建立本地提交；提交后真实HEAD/远端状态记录于logs/tiegcm_restart_divergence_git_state.json，不将未同步报告为成功。完成后停止。


## 2026-10-31：FourCastDEN密度查询与一小时虚拟卫星H6/RK45集成

- 读取AGENTS/STATUS/WORKLOG、Restart主线决策、端到端讲解、FourCastDEN分析/评价/长时决策及原轨道密度协议/H6报告。唯一ROOT、各写入目录realpath均在项目内。起始HEAD3245380，既有未跟踪logs/tiegcm_restart_divergence_git_state.json保留；远端只读仍a53ce69，不覆盖/暂存原未提交资产。继承最近远端限制，本轮不push。
- 盘点51个data/processed/fourcastden*/NPZ的pred NPY头、统计键/形状（不重新推理）；确认Jan4/Mar24四模型13状态完整，旧五日期2h和两日期6h保留。真实Swarm H6窗03-21至23与本次Mar24不重合，因此选择受控虚拟卫星，不平移旧SP3/初态。不下载任何新数据。
- 学习实际dt.F DEN与addiag.F/calczg：Z常重力870cm/s²、DEN/ZG在ilev、TN在lev。实现源方程驱动的界面质量B=rho R Ti/p反演中点M，再用TN/M及预测Z逐层构建原生ZG；仅用保存预测TN/DEN/Z、ilev/纬度/常数及作者允许的目标TLBC，不用未来真实ZG/组分。保持顶压力重复与顶高度源码构造；质量超4—32、非单调/非正/非有限拒绝，不裁剪。正式ITRS/WGS84到ZG登记未解决，不把该近似误称真实高度精度。
- 新src/atmosphere/fourcastden_density.py支持原生高度和压力索引查询、原NPZ自身统计反归一化/log10恢复、SI转换、周期经度、双线性水平/密度线性时间/log垂直插值、全部8列有效域门禁。正式density_kg_m3仍EXTERNAL_DATUM_UNVERIFIED，轨道仅独立脚本显式VirtualBridge采用A_WGS84_AS_NATIVE_ZG条件假设；不修改原H6/DragForce/RK45/正式TIE接口。
- 命令source scripts/activate_orbit.sh；python tests/test_fourcastden_density.py。初10项通过0.206秒；新增未来参考ZG毒化测试后最终11项全部通过0.217秒，原/毒化NPZ的AI密度和重建高度逐元素相同。未安装依赖、无GPU/真实训练。
- python scripts/run_fourcastden_orbit_integration_v1.py prepare；analyze。提前冻结Mar24 01→02一小时、Direct基线、4×base/tight最多8传播、600秒/RSS1536MiB/新文件100MiB/余盘20GiB，单轨0.02m/配对响应1%，原生重建参考450km的密度影响P95 0.1%/max1%工程预算（非科学精度标准）。59输入SHA与原runtime匹配，原H6实现哈希一致。
- 26个参考小时场高度重建：Jan4逐帧P95最高2.136m/max26.825m；Mar24 P95最高7.239m/max119.146m，残差非零，不能宣称精确ZG或将全部差归因float32。实际目标两帧5184个450km参考点的密度高度影响P95=0.0040393%/max0.0133544%，工程门禁通过；将Z直接当ZG的P95约13.35—13.46km。完整12h预测的Mar24 Flow 29列时刻反推质量超界，首次+4h，原DEN仍正；完整保存失败位置，未放宽或删除。
- python scripts/run_fourcastden_orbit_integration_v1.py integrate（唯一正式8传播，无重试）。Mar24 01—02 UTC，虚拟60°倾角/名义450km，m400kg/A1m²/Cd2.2，零ITRS风，同H6与完整状态坐标转换。A无阻力/B冻结GFZ NRLMSIS2.1/C作者参考DEN+ZG/D Direct预测DEN+自重建ZG。每组61输出；base各746RHS，tight1466RHS。总556.789334秒，RSS207.800781MiB，均正常完成，预算内。MPI/TIE积分0、新AI forward0/backward0/optimizer0。
- python scripts/run_fourcastden_orbit_integration_v1.py finalize；python scripts/finalize_fourcastden_orbit_delivery.py。四单轨base/tight最大约1.55mm，六组配对向量收敛均通过；D-C终点/最大0.00539685947m、全窗RMS0.00170515454m，配对数值差3.635693e-6m。B/C/D相对A终点9.848619/7.536932/7.541792m；它们是条件模型差，非真实SP3/大气预测精度。共同A路径密度相对差P95 1.14465%，不线性推断真实轨道误差。
- 生成8张真实PNG（全球450km原生密度、压力层误差、既有12h曲线、三维轨道、位置/沿轨密度、RAC、共同路径密度、层间时效对照），2张已人工图像检查；完整CSV、状态NPZ、RHS查询、协议/输入SHA/运行日志保留。2346项历史科学资产及59本任务输入SHA再核验无变化；51个NPY头独立复核。大型原预测仅只读，无新权重/NetCDF/候选NPZ。
- 交付reports/FOURCASTDEN_ORBIT_INTEGRATION_V1.md及docs/FOURCASTDEN_STATE_UPDATE_EXPERIMENT_PLAN.md。原生查询和条件虚拟轨道工程通过；未来AI几何高度精度/外部登记仍未证明，科学训练READY不改，122候选保持。下一步建议另授权同12h任务在+6h理想TIE全状态更新对照，明确不是业务观测同化；本轮不执行、不宣布最佳修正周期，不扩大长窗。
- 实际Git提交/远端只读状态记录本轮Git审计日志；仅安全本地提交任务代码、轻量表图及报告，原未推送提交与未跟踪文件保留，不强推。任务结束停止。


## 2026-10-31：用户授权提交GitHub，服务器Git认证受阻

- 检查本地main 4b5b3d7及3个待推送提交、origin=https://github.com/hhtbbc/261016project.git，远端a53ce69是本地祖先，可fast-forward。123个差异文件逐项检查，最大295376字节，无新增NetCDF/NPZ/权重/环境或凭据模式。原两份未跟踪审计日志保留。
- 首次有界git push因旧VS Code socket ECONNREFUSED而认证失败（exit128）。只读检查同UID socket后，仅在Git进程指定当前有效通道和credential.username=hhtbbc，未修改全局配置/remote/保存凭据；第二次55秒push超时exit124。随后git credential fill仅在内存预检、12秒超时并终止该进程组，未输出/保存任何凭据。没有在无凭据条件下盲目重复网络上传。
- 只读ls-remote仍a53ce69646eb8a49e797777af98c57753f1f7ef7；GitHub连接器确认用户hhtbbc，但获取本地4b5b3d7提交对象返回404。连接器create_commit不支持保留原作者/时间等完整原始对象，故未改用重建提交方式制造SHA分叉或覆盖历史。没有远端写入成功，不声称同步。
- 本轮仅记录同步阻碍并保留本地提交；无模型运行、训练、轨道传播、下载或科学文件修改。下一步需当前服务器VS Code Git认证恢复后安全重推并核对HEAD。审计logs/github_sync_20261031_preflight.json及logs/github_sync_20261031_result.json；不强推、不reset/clean/rebase。


## 2026-10-31：用户指定PAT认证，确认仓库写权限403

- 用户明确授权临时使用提供的PAT，并要求后续优先采用该认证方式；只记录认证偏好，不将令牌本身写入项目、Git配置、URL或日志。通过TTY关闭回显读入，Authorization只在短命Git进程环境内存；所有诊断输出遮蔽原凭据及其编码，无科学运行。
- 首次PAT push exit128；随后独立GitHub认证预检确认authenticated_login=hhtbbc，清空继承HTTP头后使用HTTP/1.1/Expect禁用的有界push仍exit128，明确403：Permission to hhtbbc/261016project.git denied to hhtbbc。只读复核远端仍a53ce69、本地此前1a3f09a，未同步。
- 需要用户核对PAT所选仓库及Contents Read and write权限。未将未能写入的凭据放入持久凭据库，也不改用重建提交或强推绕过。若以后配置认证，仅使用安全凭据管理器或仓库限定内存缓存，不明文保存；当前未声称跨会话已永久保存令牌。
- 脱敏审计logs/github_sync_20261031_pat_result.json和logs/github_sync_20261031_pat_diagnostic.json保留本地；本轮仅提交状态记录，原科研提交及未跟踪日志保持。无reset/clean/rebase、无新模型/轨道/训练任务。


## 2026-10-31：用户修改权限后再核查，PAT内容写权限仍未生效

- 再次核对main/远端祖先关系与未跟踪审计日志，临时内存认证重推仍403，远端保持a53ce69。没有强推或重新生成历史提交。
- 最小API复核：仓库GET200，未归档/未disabled，账号admin/push均true；对Git内容对象的最小空blob写探针返回403 Resource not accessible by personal access token，X-Accepted-GitHub-Permissions=contents=write。写探针未创建文件或改变分支；账号权限与PAT仓库授权/权限必须分开判断。
- 令牌仅通过关闭回显标准输入与短命进程内存使用，不写日志/配置/URL，未配置无效写权限凭据的长期存储。只记录脱敏结果logs/github_sync_20261031_reauthorized.json及logs/github_sync_20261031_permission_probe.json。需用户确认同一PAT的Repository access含hhtbbc/261016project，Repository permissions/Contents为Read and write并保存后再试，无科学实验。


## 2026-10-31：新认证恢复GitHub同步

- 用户提供新认证并授权使用；关闭TTY回显、仅Git进程内存HTTP认证，不写令牌到文件、URL或配置。正常fast-forward push成功，第一轮独立核验本地与远端均为34cf711c4593e83badb56478564667d68553eea1；此前待推送科研和同步记录提交全部保留并上传，无强推/reset/rebase。
- 为后续推送配置本仓库限定credential-cache，项目内.cache/git-credential/socket、目录0700、24小时内存有效；仅Git本地配置包含helper路径和用户名，不含令牌，全局配置不改。缓存过期、服务器重启或令牌撤销后需重新认证，不承诺永久保留。
- 本次只同步与记录，未运行科研模型、训练或轨道积分。原未跟踪审计日志不自动提交。提交本条同步记录后再次安全推送，最终精确HEAD见logs/github_sync_20261031_new_auth_success.json。


## 2026-10-31：FourCastDEN第6小时理想全状态更新实际对照

- 目标：固定Jan4/Mar24 01—13UTC，复用已有12h Open-loop；07时参考全状态重置，History另用06时，08—13共8组6步、48次新forward。未训练、未新增TIE/轨道、未下载大数据，原122帧门禁不改。
- 环境/命令：source scripts/activate_orbit.sh；run_fourcastden_ideal_update_6h.py baseline/supervise；analyze/plot/audit_fourcastden_ideal_update_6h.py；write_fourcastden_ideal_update_report.py。正式标签拒绝重放。8项新CPU测试通过；原GPU关键代码冻结，权重严格加载、FP32、自回归hooks及未来真值毒化通过。
- 基线576变量及96密度窗口记录复现；独立1536行/10752标量检查通过；70本轮资产及2346历史科学资产SHA不变。逐层125856行、聚合9568行、配对2496行。
- GPU监督47.752秒、worker39.039秒、48次网络CUDA event累计1.324秒，4次权重加载4.758秒、保存18.332秒；树RSS峰值1.318GiB、allocated显存0.325GiB。外部全球更新状态获取成本NOT_MEASURED，不计算业务加速倍数。
- 13UTC高层相对RMS：Jan4 Direct1.331348→0.214793%、Flow1.623416→0.244823%、LogDEN1.446208→0.277519%、History1.899883→0.866898%；Mar24分别3.759760→1.101757%、3.964593→1.372466%、3.674795→1.195478%、4.078700→1.249540%。原生层组并非固定450km。
- 全球六变量逐时均改善，但局地不一致：Mar24 Flow南高纬顶部13时相对RMS7.6086→8.9208%；Direct北高纬UN42.085→57.988m/s。Mar2408—13热力反演无效列—时刻Flow26→337、Direct0→7、History0→1、LogDEN0→0，全部保留；无负DEN/TN或非有限预测。
- 07更新跳变独立报告，不计为零误差成绩。History多一帧参考信息，不作纯网络消融。结论只适用两窗一种理想更新间隔，不能认定6小时最优或真实观测改善。
- 交付：reports/FOURCASTDEN_IDEAL_UPDATE_6H_V1.md、docs/FOURCASTDEN_IDEAL_UPDATE_6H_TALK.md、results/fourcastden_ideal_update_6h_v1/16图及CSV、experiments同标签协议/日志/SHA。大型预测NPZ仅本地，逐层CSV以无损xz公开。
- 故障保留：审计最终JSON序列化变量覆盖报错，仅修复记录输出并以--finish核验既有表；报告生成f-string兼容性错误仅修正文档脚本。原错误日志保留，未重跑GPU或修改科研数据/容差。
- 下一步仅建议：可获得的实际更新状态、物理一致性、外部坐标登记和07时密度接缝验证；本轮结束停止。安全同步前审查仅本任务轻量文件；实际提交/远端HEAD以同步审计及最终汇报为准。


## 2026-10-31：外部坐标登记、理想更新接缝与轨道准备

- 目标：复用48forward及旧轨道成果，核查外部坐标，实际开发事件感知密度和RK45分段组合，有限诊断Flow反演并审查真实观测。源码/临时/元信息均在项目内；无GPU、TIE/MPI、H6轨道、网络训练或大数据下载。
- 新代码：src/atmosphere/event_aware_density.py、src/orbit/event_segments.py；scripts/audit_fourcastden_coordinate_update_v1.py及plot脚本；tests/test_event_aware_density.py。原H6/RK45/正式密度源码不改。source scripts/activate_orbit.sh后运行；最初15项测试通过，新增真实provider绑定ODE及失败中止测试后17项通过0.440秒。
- 主离线审查17.267秒、411.672MiB RSS，192次真实事件查询逐元素匹配，188有效、4次Flow原坏列拒绝。07左右帧独立，06—07不读更新分支；普通查询右连续，事件侧可显式选择。
- 3组保存的120秒解析二次阻力ODE：max位置误差2.393887e-3/2.952025e-5/3.247987e-7m，事件P/V跳变为0，加速度4倍；nfev100/130/232外加每组2次事件加速度诊断。单元测试另有合成ODE调用，均非H6/真实轨道；无12小时轨道执行。
- 复用旧S7/SP3的577组A/B及D纬度单因素/E高度单因素，独立ITRS几何复算；纬度差绝对P95约0.178611deg、高度差P95约14.071km；密度差P95纬度单因素0.08478%、高度24.0931%，均为条件敏感性、不是登记误差或置信界。正式EXTERNAL_DATUM_UNVERIFIED保持。
- Flow Updated337个列—时刻中334个界面B均4—32内，中点M却超界，全部坏列有用于calczg增量的低层失败；最严重索引4—8且均高纬。线性逆cond2=58.134、逆无穷范数56，高精度重算差1.14e-13、float32重算差2.30e-5g/mol，无法解释最大5.7883越界。DEN/TN对称代数分解逐点闭合约1e-13，不能称物理过程或网络因果百分比。未裁剪/补真值/修改旧门槛。
- 官方NCAR网格HTTP200、VirES HAPI DNS info200、ESA handbook403原响应保留；条款为ESA PDF已存SHA。新元信息约58kB、无新Swarm观测下载。HAPI标GRS80，Height_GD说明文字有误；旧本地DNS0301为03-21至23、30秒、每2880条，SP3 GPS/IGS20十秒；不覆盖Jan4/Mar24目标。沿轨密度不能提供全球171状态，归档21天延迟非当前业务保证。缺requests时仅改用标准库urllib，未安装软件。
- 95本轮输入和2346历史科学资产SHA不变。交付主报告FOURCASTDEN_COORDINATE_AND_UPDATE_INTERFACE_V1.md、3分钟讲稿、6张PNG、逐时/层/区域/失败列/观测CSV及实验审计。
- 决策：正式真实轨道BLOCKED；显式A假设虚拟12小时PARTIAL，待授权、完整路径有效覆盖与全窗数值门槛。原122候选/科学训练READY=False不改。下一步仅建议坐标依据/同UTC真实观测算子和反演资格验证，不自动延长模拟。提交与同步实际HEAD见最终Git审计；保留其他未跟踪日志，不强推。


## 2026-10-31：Swarm-A同期真实反演密度与FourCastDEN条件对照

- 授权范围：只读复用四模型两窗12h及6h理想更新；实际取得同期小规模DNS，不训练、不forward、不TIE/MPI、不轨道、不拟合偏移/参数。
- 官方Sat_A清单实际列出Jan4/Mar24各唯一0301文件，139812/139918字节，合279730；按预冻结预算下载，长度/ZIP CRC/成员字节/SHA通过。每日2880条UTC30s，目标各1441；flag全0，按照官方0 nominal/1 anomalous、未知隔离+正有限非fill的规则处理；瞬时density和轨道均值分开。HAPI每日期1记录逐值核对GRS80坐标、密度和flag，先由GRS80建地固位置再转WGS84。原件及逐点重打包结果仅本地。
- 新代码：prepare/analyze/finalize/plot/write_fourcastden_swarm_observation*、audit_fourcastden_swarm_delivery.py，src/evaluation/swarm_density_comparison.py、tests/test_swarm_density_comparison.py。source scripts/activate_orbit.sh；8新测试0.039秒通过，无依赖安装。
- 实际103752次基本查询（另参考±1km、07左右诊断），A/B及纬度D/高度E单因素均保留。86任务输入及2346历史科学资产SHA不变。主分析84.171秒、RSS434.078MiB；独立3072单元/20832标量核验15.458秒；112真实插值独立抽查和9图验收8.304秒。均未超1800秒/4GiB/500MiB限制。
- 相同后窗08—13主集合：Jan4 N601，Mar24 N583/601，拒绝18点为Updated Flow无效重建；其余模型也用同583点，不静默改样本。过渡07—08另拒绝5点。07事件不计预测提升，前720点Open/Updated逐元素一致。
- A下后窗相对RMS：Jan4 Direct18.4101→17.0928%、Flow18.4352→17.0422%、LogDEN18.6661→16.9303%、History17.8080→17.4946%；Mar24 Direct17.4501→12.6269%、Flow17.7301→12.6872%、LogDEN17.4919→12.2123%、History17.9943→10.8323%。
- B下Jan4 History恶化3.79%；Mar24四模型相对RMS分别恶化15.94/20.20/22.03/9.93%，部分绝对RMSE仍小幅改善，不能只选有利指标。A下Mar24北高纬四组亦恶化；07时A/Direct观测相对偏差从-21.35%变-59.81%，单点另报不混入后窗成绩。
- 同轨参考A/B响应绝对P95 Jan4 26.7124%、Mar24 21.9821%；纬度单因素0.2458/0.2206%、高度26.7339/21.9687%。仅敏感性，不是误差置信界、不拟合更优映射、不相加总误差。
- 交付reports/FOURCASTDEN_SWARM_OBSERVATION_COMPARISON_V1.md、docs/FOURCASTDEN_SWARM_OBSERVATION_TALK.md、results同标签聚合CSV/9图及experiments配置/SHA/审计。图排版两版中间产物保留，最终图明确0301/PROVISIONAL；无科研数据重算覆盖。
- 原GPS/IGS20 SP3不移用；旧官方目录有同期0203候选但未下载实际头/PV；真实气动/姿态/推力/坐标仍缺，真实轨道BLOCKED。沿轨反演不是无误差真值或全球171状态；两日期相关样本不支持全年/显著性/最佳周期结论。科学训练False保留。
- 安全同步轻量代码、派生指标和图，不发布原始观测/模型/逐点完整数据；旧未跟踪同步日志保留。实际Git HEAD及远端状态见最终同步审计。任务完成停止，不自动继续下载、训练或积分。

- 发布检查事件：results通配包含使两个aligned_local.npz进入本轮自有未推送提交；扫描发现且远端仍旧HEAD，未上传。保留本地数据及原未发布提交到本地private审计ref，只修正本轮自有提交的发布文件集合；原main科研历史不改、不强推。新增精确忽略规则并重新独立扫描，后续Git步骤不与失败检查放在同一无退出保护的shell中。


## 2026-10-31：同期Swarm SP3、DNS几何与真实轨道准入

- 目标：实际获取Jan4/Mar24 SP3，复用DNS0301及上轮缓存，不重复103752次查询。读取AGENTS/STATUS/WORKLOG及十份指定资料，保护原成果和未跟踪日志。
- 官方目录确认两份0203：440043/440229字节，共880272；含目录总网络2687424字节，小于10MiB。下载39.094秒，ZIP CRC/长度/成员SHA通过；本地SHA不冒称发布方checksum。原件/统一P/V只在data内。
- 原read_sp3/load_sp3_reference/frames不改；新src/evaluation/orbit_interpolation.py和10新CPU测试通过0.062秒。实物GPS/IGS20/SP3-d/#dV/L47/10s/各8640完整P/V；单位km、dm/s正确转SI；HDR UTC锚点误差0，冻结IERS/闰秒覆盖通过。缺少P记录机动尾标不代表无推力。
- DNS为UTC30s，距原生SP3近邻2s；三次Hermite按P/V在TAI秒轴插值，不外推/跨缺口。01时t0需未来2s括点标历史插值初始化，另存01:00:02原生选项；全SP3均事后产品，不称实时初态。
- 两日期各1441同步点：三维差RMS4.367043/3.593996m、最大14.5245/10.4836m；高度差RMS1.344195/0.626311m、绝对P95 2.790706/1.444848m。10s Hermite对独立7节点六次位置插值最大差0.0001306/0.0001290m；20s隔点留出最大0.004637/0.004644m，不能当真实误差界。IGS20作为ITRF2020/ITRS对齐实现，DNS精确框架实现仍待确认，未拟合偏移/Helmert。
- 主分析15.736秒、236.137MiB；256残差单元独立核验14.234秒、101.152MiB；102本轮输入/2346历史SHA不变。新GPU/TIE/轨道/密度查询均0。保留Flow原18失效时刻，原122候选科学门禁不改。
- 缓存三方有符号残差严格相加，均方保留交叉项；B/Mar24 Direct相对均方交叉项从-0.0315300变+0.00815588，AI-TIE项虽减小，观测相对均方反而增大。不是把RMSE或P95相加，不解释成唯一物理因果。
- 30s残差lag1相关0.98267—0.99641，描述性首次1/e为510—720s，未估有效N或置信区间；固定小时块、纬带/密度水平诊断不用于筛选日期/调参。
- 定向源码补证：实际apex覆盖层SHA匹配S7，req6378.160km、逆扁率298.25；getapex传hs130km，独立于calczg经验重力/下边界。相同数值纬度高度的旧椭球几何差约23m不能直接修正ZG；旧mapping.tex明确v1.8适用，不用于放行2.0。保留ZG未知零面及EXTERNAL_DATUM_UNVERIFIED。生成NCAR英文咨询草稿，未发送、未猜邮箱。
- 一次辅助表达式abs(list)在写出前报错，仅转显式numpy数组并保存extend脚本，未重启主分析或下载；incident.json保留。
- 交付reports/SWARM_COORDINATE_ORBIT_READINESS_V1.md、docs/TIEGCM_ZG_EXTERNAL_REGISTRATION_QUESTIONS.md及3分钟讲稿，5张真实图、几何/残差/ACF/高度证据/准入CSV。真实轨道仍BLOCKED：同期气动面积/Cd/质量/姿态/推力及ZG登记未闭合。
- 安全同步只提交轻量派生统计、代码与审计；不发布原始观测、统一状态和逐点表，不改历史Git/private审计ref，不强推。最终精确HEAD见同步日志及汇报。完成停止，不自动下载、训练或积分。


## 2026-10-31：FourCastDEN理想更新跨事件条件轨道实测

- 目标：Jan4 06:30—07:30、07事件，四组同初态H6、400kg/1m²/Cd2.2，明确历史SP3平滑初始化与PROVISIONAL_COORDINATE_A，不做真实精度评价。指定资料及源码/数据已读取和冻结。
- 新实验桥src/atmosphere/provisional_event_bridge.py仅显式PROVISIONAL启用，正式接口继续拒绝外部登记；5新CPU测试通过0.020秒。复用EventAwareDensity、event_segments与H6核心，未改旧源码/阈值。
- SP3只读预检1089/1089有效，最小顶高余量115736.484m。06:30初态使用未来2秒括点，传播后不读未来SP3修正。
- 正式前发现psutil缺失，0次传播启动时替换只读/proc监督，不安装依赖；原冻结、运行版SHA与incident均保存。正式worker一次、不重试。
- source scripts/activate_orbit.sh；run_fourcastden_orbit_update_event_v1.py prepare/supervise执行四组Base/Tight，共8条轨迹/16段；所有组07分段并复制相同6维状态。监督580.941秒，峰值树RSS359.586MiB；含准备、复算及独立SHA审计预算606.502秒。
- Updated事件rho8.19264775e-13→8.82861684e-13kg/m³（+7.762681%），阻力加速度模1.30932284e-7→1.41096139e-7m/s²，跳变量模1.01638552e-8；P/V均0跳变。B/C事件前位级一致；7182查询全有效、括点分支无跨事件。
- Tight终点C−B=16.232023mm，B−D=16.235424mm、C−D=6.286545mm；C−B径向−15.1281/沿轨+5.8664/法向−0.4512mm。本例径向位置响应最大，不将其当阻力方向或真实预测误差。
- analyze、audit独立复算4单轨/6配对全部通过旧0.02m/1%门槛；C−B向量Base/Tight最大差2.76713e-7m，最大配对相对数值差0.06561%。92任务/2346历史SHA不变。未运行旧17测试/旧传播，无GPU/TIE/训练。
- 交付主报告、3分钟讲稿、5实际PNG、pair/event/performance/convergence CSV、完整配置与本地轨迹/逐查询表。图像检查无明显遮挡。原状态与逐点位置文件Git忽略；只提交轻量统计和代码，不上传原SP3/NPZ/权重。
- 12h数据列支持不代表自由轨迹覆盖；四组Base/Tight约6894秒、1.5系数10341秒，A/B七组约12619秒，均需新授权，不自动执行。正式高度/真实气动/姿态推力/受力门禁保持，SCIENCE_TRAINING_READY=False。
- Git同步按长期授权安全执行，不强推；精确最终HEAD及远端核验见本轮同步记录和最终答复。完成停止。


## 2026-11-03接续：12小时理想大气更新条件轨道验收（实际运行2026-10-31）

- 目标：Jan4 Direct 01:00—13:00，07事件，冻结A无阻力/B原预测/C更新/D参考四组和400kg/1m²/Cd2.2零ITRS风；仅PROVISIONAL_COORDINATE_A，非真实Swarm轨道预测。读取用户指定8份资料及上一轮脚本和SHA；初态01:00 SP3 Hermite使用00:59:52/01:00:02括点，传播后不反馈SP3。
- 新独立runner复用旧providers、EventAwareDensity、ProvisionalEventBridge、event_segments和H6核心；静态编译发现生成脚本括号及继承预算字面量问题，正式准备/传播前修复，0正式启动，incident保留。6项新CPU阶段门禁测试通过0.137秒，无旧短例重跑。
- 预检12969/12969查询有效，最小顶高余量110681.350m。四组Base完整性、有限值、时间及P/V交接通过，再按实测剩余预算门禁执行Tight。后台一次worker从2026-10-31 09:16:34 UTC启动，8条12小时轨迹/16段全完成；11-03继续只做离线结果验收，没有重启进程或新增轨道。
- 监督6633.434秒，worker内部6627.937秒，峰值进程树RSS359.766MiB；准备23.228秒；主复算/独立及扩展审计累计6670.687秒<10500。原配置10500秒/4GiB/200MiB/余盘20GiB未扩大，无GPU/TIE/下载/训练。实际实验目录约23.4MB、结果约5.1MB，最终以inventory为准。
- 82422次实际密度查询全有效，八列/时间分支独立核查；A零密度调用。07左右P/V严格0跳变，B/C更新前361状态位级一致。C Tight rho8.19152725e-13→8.82741889e-13kg/m³（+7.762797%），阻力加速度跳变量1.01625993e-8m/s²，不冒用上一小时短例结果。
- Tight C−B终点4.698346661m，B−D9.177625127m、C−D4.482434833m，条件终点差降低51.1591%；全窗RMS3.493828216→2.115268669m。07后337点更新更近、23点更远（07:01—07:23），逐分钟全部保留。C−B终点R/A/C −0.369602/+4.683784/+0.005227m，长窗以沿轨位置差为主，不等同该方向阻力。
- 重要失败：4单轨Base/Tight最大位置差0.241654—0.243708m，全部超过原0.02m。6配对差向量全部通过1%门槛，C−B数值差0.000550691m、C−D0.002087629m；整体ORBIT_NUMERICAL_CONVERGENCE_READY=FAIL。没有放宽阈值、没有新指标替代、没有为通过而重跑。当前只报告两设置下的条件差异，不宣布完整数值资格或真实精度。
- 独立审计170任务/2346历史SHA不变；8轨接受步长30/15秒上限、SI量级、三方差向量恒等式及rho/阻力模一致性通过。审计本身PASS与数值收敛FAIL明确区分。单轨曲线共同成分明显，但根因尚未独立定位，不能把Base/Tight差当Tight真实误差界。
- 交付主报告、约3分钟讲稿、8张实际图（全部红字标整体数值FAIL）、721时刻/六配对位置速度/RAC、分时效/分块及事件CSV。原轨迹NPZ/初态/逐查询位置表只本地；pair_curves公开无损xz并复核解压SHA。实际命令见实验command_record.json，科学训练False及正式真实轨道BLOCKED保持。
- 下一步建议先限定数值误差诊断及真实高度/气动/姿态/推力资料；不能直接扩大多日期、多模型或24h。任何新传播需新授权，本轮已停止模型计算。
- Git按长期规则只安全提交轻量代码、图表、报告及审计，不上传原始SP3/DNS/权重/凭据，不强推；保留旧未跟踪日志。最终本地/远端SHA见同步记录和最终答复。


## 2026-11-03：12小时数值误差定位与独立DOP853基准

- 读取AGENTS、STATUS、WORKLOG及指定4份报告/协议和原8轨721点、旧冻结配置/完整SHA、H6/RK45/event源码；根目录唯一，旧未跟踪同步日志保留。目标不是重跑旧8轨，原单轨0.02m/配对1%门槛不改。
- 离线复算e_i=Base−Tight，统一旧A_NoDrag Tight RAC基。终点方向余弦B/C/D相对A≥0.99999990，误差向量分量展平相关≥0.9999983；六配对向量恒等式逐元素精确，证实共同分量抵消，不以相关性独立判因果。旧误差首个非零保存点01:01，A/D04:46、B/C04:47首次超2cm，07前后无P/V跳变。
- 审查实际SciPy1.15.3 RK45路径及nfev：16段无拒绝步，Base约99.31%/Tight约99.65%接受步卡max_step。dense_output后按60秒输出，无t_eval控制步长。源码及行号、当前SciPy实现写入审计。
- H6冻结8状态、224次直接求值：重复位级一致、速度±0.001m/s不影响NoDrag引力，时间/空间小扰动有限且未发现明显跳变；小δ二阶差分舍入放大保留。旧RHS与新NoDrag RHS在4冻结状态另8次H6求值位级一致，不改旧物理代码/常数。
- 3新CPU合同测试通过0.084秒，验证DOP853六维分量atol/连续输出、RK45 nfev计数及12+3阶段成本；不重放旧短时事件实验。
- 实测H6 median0.041786秒/调用，原候选DOP10/5秒预计8123秒超3600预算。事前冻结DOP30/15秒、相同rtol2.5e-13及位置atol1e-6m/速度1e-9m/s，两条NoDrag预计2707.75秒、安全3309.30秒；内存/磁盘/CPU检查及第二条剩余预算门禁通过。只新增两条12h/四个6h段，无B/C/D、密度查询、GPU、TIE或训练。
- 实际DOP30用时915.842秒/nfev21724，DOP15用时1833.983秒/nfev43294；监督2755.582秒，峰值树RSS236.414MiB，未超3600秒/4GiB，未重试。07六维状态精确交接、721点及同初态检查通过。
- 新两DOP最大位置差1.27789777e-6m、速度1.48405723e-9m/s；旧NoDrag RK45 Tight对DOP15最大0.008296216m、Base0.251764304m。终点误差比30.346884、log2阶4.923476，结合实际max_step限制及高阶参考，支持较大步长的RK45累计截断误差是主要来源。没有严格单因素隔离tol/起步效应，不称DOP15精确解/微米真值界，不声称验证H6物理精度。
- 新NoDrag参考PASS_BOUNDED；历史旧Base/Tight单轨FAIL仍FAIL，不能据A的8.3mm差就认定B/C/D已合格。4.698m保留旧配对敏感性支持，仍缺独立高阶B/C验证。暂无证据需要改H6。
- 269项冻结任务资产、97项旧输出SHA及2346项历史科学资产检查通过；3个新参考汇总及六旧配对独立重算通过，8张PNG和来源SHA完整。原8轨及此前报告/CSV不改，所有新NPZ只本地。
- 交付reports/ORBIT_12H_NUMERICAL_REFERENCE_V1.md、docs/ORBIT_12H_REFERENCE_RECOMPUTE_DECISION.md、约3分钟讲稿，8图及逐时/RAC/共同分量/探针/参考对照CSV。实际命令见本轮command_record.json，源码/输入/输出SHA分别保留。
- 后续建议只补B/C DOP双设置（4条）验证状态更新效应，必要时再补D；A可读复用。B/C成本外推9074秒、安全13612秒，B/C/D约13612秒、安全20417秒，RSS<1GiB预估/上限4GiB，输出<100MiB；均待新授权，不本轮执行。若要严格区分tol/步长，可另做约750秒NoDrag Base容差+15秒单因素桥接，不自动启动。
- 按长期授权安全提交轻量代码/报告/图表与派生数据，原轨道NPZ、原观测、权重和凭据不上传，不强推。精确HEAD/远端核验见最终同步记录。全部模型计算结束后停止。


## 2026-11-03：B/C十二小时状态更新效应独立DOP853资格验证

- 读取指定AGENTS/STATUS/WORKLOG与5份报告/协议，核对原RK45状态、NoDrag两高阶参考及Direct原/更新预测SHA。唯一工作区不变，保留旧未跟踪日志；无项目重置、旧轨道覆盖、参数拟合或新数据下载。
- 新src/orbit/dop853_events.py以独立globals副本只替换原event_segments函数的单段solver，事件原字节码/左右绑定直接复用，原模块globals与H6/RK45代码均不改。3新CPU解析/拒绝/不扰动测试通过0.044秒，不是旧H6短例重跑。
- 原SP3-derived路径坐标重查B/C8646/8646有效，最小顶高余量110681.350m；97项原输出SHA与两条NoDrag参考核对通过，预测分支热力列有效。正式接口仍EXTERNAL_DATUM_UNVERIFIED，显式A假设仅用于私有桥，原生单位/反归一化/08后预测信息处理不改。
- 冻结H6、400kg/1m²/Cd2.2/零ITRS风、原GCRS初态（含后验2秒SP3括点）、721输出、07分段；DOP853 rtol2.5e-13，位置atol1e-6m/速度1e-9m/s、max30/15秒。总监督13620秒/4GiB，新输出100MiB。依次B30/C30/B15/C15，每条独立积分不复用前缀，不并行不重试。
- B30/C30阶段完整性、有限状态、P/V交接和前361状态位级一致门禁PASS；剩余10598.006秒，细步长预算6586.259秒PASS后才启动DOP15。用户中途“继续”后检查原进程结果，未重新启动任何轨道。
- 四条实际含诊断保存耗时1508.699/1512.816/2996.170/3007.388秒，nfev21724/21724/43309/43309；监督9033.128秒，峰值树RSS350.797MiB。132966次密度查询全有效，含连续输出的3额外DOP阶段和721诊断点等，不隐瞒额外调用。07位置速度精确0跳变，B/C两配置前6h位级一致。无A/D新传播、GPU/TIE/训练。
- 高阶单轨B最大差0.000320417841m、C0.000850914370m；两者低于0.02m。BC效应差向量最大/终点0.000979184419m，DOP15最大响应4.698005321851m，敏感性0.0208425566%低于1%。不以位移范数差替代向量差，不把两设置差当精确解误差上界。
- DOP15更新效应终点4.698005322m、全窗RMS1.461819639m；旧RK45 Tight为4.698346661m，终点范数差−0.000341339557m，旧新效应差向量全窗最大0.000341740255m。主要方向保持沿轨：R/A/C −0.369591949/+4.683441948/+0.005226459m。旧RK45 Tight单轨B/C对新DOP15最大差0.008554115/0.008212375m，新增独立对照PASS；历史Base/Tight FAIL不改。
- C事件DOP15密度+7.76279715%、阻力加速度跳变量模1.01625994e-8m/s²，P/V连续。07前高阶数值差B/C相同（最大0.07884mm），07后C略大但亚毫米；不能独立分配插值、非线性反馈与浮点贡献。07:01效应1.89697e-5m、两DOP效应差1.04125e-9m，零效应点不造百分比。扩展仅读保存数组，无新力/密度调用。
- 独立审计326任务/2346历史SHA与NoDrag2数组不变；逐查询八列/垂直域/时刻分支、nfev+725计数、保存rho/v_rel/阻力方程和效应向量独立复核通过。8张实际图及来源SHA、全部时序/分时效/分时段CSV、主报告、3分钟稿和D预算决策已生成。
- 当前BC30/BC15、B/C单轨、BC配对和RK45 Tight独立参考均PASS；D_REFERENCE_HIGH_ORDER_READY=NOT_RUN，正式真实Swarm轨道BLOCKED、科学训练False保持。原始轨迹NPZ与查询位置日志只本地，派生完整曲线CSV公开无损xz并验证解压SHA。
- 推荐下一轮只补D30/D15，实测外推4512.537秒、1.5安全6768.805秒，预计RSS<1GiB/硬上限4GiB、输出<50MiB、余盘20GiB；需新授权，不能用剩余预算自动运行。用于补齐相对D的高阶改善判断，不把当前BC稳定效应当真实精度或最佳更新周期。
- Git按长期安全规则只同步本任务轻量代码/报告/统计/图及审计，不上传SP3/DNS、原状态数组、权重或凭据，不强推；精确最终HEAD与远端核验见同步记录及最终答复。完成本轮后停止。


## 2026-11-03：12小时A/B/C/D完整DOP853高阶闭环

- 目标与授权：只新增D_TIE-GCM Reference的DOP30/DOP15；A/B/C六条高阶及旧RK45八条全部只读，不训练、不forward、不启动TIE，不下载。先阅读AGENTS/STATUS/WORKLOG及用户指定5份报告/决策/协议，检查main与远端16e7783一致，保留18份旧未跟踪日志。
- 预检核对旧97输出、A两条/B/C四条原数组SHA和输入；D使用作者参考DEN+原ZG（AUTHOR_REFERENCE_ZG），两支各7帧29×36×72、全部列有效。已保存SP3路径4323/4323查询通过，顶部最小余量111616.158m；实际自由轨迹仍逐RHS检查八列/高度/时间，不补零外推。
- 新脚本复用既有providers/EventAwareDensity/ProvisionalEventBridge/H6/dop853_events，不改变物理或核心积分器。冻结rtol2.5e-13、位置atol1e-6m/速度1e-9m/s、max30/15秒、07分段、原初态和400kg/1m²/Cd2.2零ITRS风。6800秒/4GiB/输出50MiB/余盘20GiB。
- 顺序D30→工程门禁及剩余预算→D15，两次完整12小时各721点，无重试。D30积分1495.909秒/总1514.696秒/nfev21724/查询22449；D15积分2996.236秒/总3015.216秒/nfev43309/查询44034。监督4537.543秒、峰值树RSS348.074MiB，总66483次有效。纯user/system CPU秒未单独采集，不能把墙钟冒充其值。
- D单轨DOP30−15最大0.003142185723m、RMS0.001353995316m，旧D RK45 Tight对DOP15最大0.008395673584m。四组高阶单轨均通过原0.02m，六配对效应差向量均通过原1%；最不利相对数值敏感性C−D为0.0524634%，最大绝对配对敏感性B−D为0.003270409m。
- DOP15终点B−D9.177466951m、C−D4.482618108m，缩小51.1562599%；全窗RMS3.493724028→2.115251817m，缩小39.4556697%；07后RMS缩小39.7836222%。旧约51.16%获得独立高阶支持，但07:01—07:23的23个点仍更远，07:24至13:00的337个点更近；采样相关，不作独立显著性实验。RAC主要沿轨，C−B终点4.698005322m不变。
- 7项新完成数据合同测试通过0.058秒；独立复算六配对向量、RMS、查询计数/分支括点/高度余量、rho-vrel-drag方程及P/V交接，393保护资产/2346历史SHA不变。10张实际图，首版事件图y轴掩盖局部响应，首版保留后按真实局部数据修正显示；无积分重跑。首轮测试未关闭CSV句柄警告已修复，保留首日志，最终无警告。
- 交付主报告、3分钟汇报稿、冻结配置/源与输出SHA、逐分时序/六配对/RAC/分时效/独立查询CSV、10PNG。comparison_curves公开无损xz并验证解压逐字节一致，原NPZ/逐查询位置/SP3路径只本地，.gitignore显式保护。实际命令见本轮command_record.json及报告。
- 数值闭环PASS仅限条件虚拟轨道；旧RK45 Base/Tight FAIL保持，真实外部坐标/气动/姿态/推力/完整受力未闭合，正式Swarm BLOCKED、科学训练False。下一步优先真实高度与气动证据，不自动多日期/24h/训练。
- Git仅同步本任务轻量材料，不上传原始轨道/观测/权重/凭据；不强推。实际提交及本地远端逐字核验以最终答复和本地同步记录为准。

- 离线审计附记：最终图版复核首次被CSV独占写入保护拒绝（未覆盖原表、无轨道重算）；将首版审计表移至本轮本地草稿目录后，final_v2独立审计完整通过。原失败日志及SHA保留。


## 2026-11-03：Swarm-A真实物理输入与轨道准入

- 目标：由条件数值闭环转入真实受力输入。读取用户指定9份项目资料、现有CDF审查/读取/元信息与代码，保留c3bc074提交和旧未跟踪日志；不重跑轨道、网络、TIE或下载旧3月产品。
- 实际查询ESA SC_xDYN/STRxATT Sat_A清单，冻结唯一Jan4全天0601及大小；仅下载两ZIP6332638字节，目录/其他元信息计入保存响应共9329038字节<30MiB。检查磁盘约601GiB空闲、内存/CPU；ZIP CRC与成员SHA/解压CDF逐字节核验。未提供发布方SHA不冒充签名；原件/逐记录重打包均只本地。
- 下载主阶段68.776秒/RSS60.961MiB；主分析8.582秒/RSS129.242MiB；首末段绘图与独立核验20.056秒/RSS285.5MiB。按阶段分别统计，非纯user/system CPU秒。全部无需新增依赖；轨道.venv310/activate_orbit.sh，缓存/临时CDF测试在项目内。
- 两产品各全天86400记录，实际UTC CDF_EPOCH与Sensing_Start一致；SC_ADYN为约.757秒相位而STRAATT整秒，目标质量43200条、姿态43201条。接口以前一原始记录快照查询，质量龄期0.240—0.244秒，不把0.756—0.760秒后的未来最近记录冒充同刻值，不跨缺口/质量变化插值。
- 质量目标范围400.712—400.815kg，均值400.755221713kg，相对演示400kg高0.178—0.20375%；相邻最大变化0.002kg。范围不是不确定度，不据此认定燃料变化；仅计算400/m的代数阻力灵敏度，无积分。m_SC记录/单位可核验，0601质量/不确定度尚缺，正式采用PARTIAL。
- 姿态q实物声明ITRF←S/C，全部有限、范数最大偏离约8.892e-10；但分量顺序/主动被动约定未证实，不实现实际旋转。原Flags_q/SyncStatus/Maneuver_Id全部保留，不按非零一律删点。Maneuver_Id4有14274条，SyncStatus1有65条，不能猜码义。
- 推进器dt_thr正记录82条/9个连续记录段，12通道记录值合计16.862秒（不是净持续时间或冲量），最大单通道记录0.110秒；f_thr全0但单位明确mN→N乘1e-3，不能据0排除推力；thr_set原1、平台原16共296条。不计算未知净力。具体候选UTC保留CSV。
- A_*实际为orbit-frame三分量截面向量m²，不能以范数当迎风面积；ORB定义、完整几何/遮挡、参考面积与GSI配套仍缺。仅合成凸闭合面元/已知Hamilton旋转验证程序，实际面积/Cd均UNVERIFIED。2021 GSI原始文献和作者预印本提供物理模型链，非Jan4具体Cd；适应系数不当Cd，2.2不回填。
- src/orbit/swarm_force_inputs.py提供显式Mode.RESEARCH_PROVISIONAL与FORMAL_VALIDATED；正式缺证据即拒绝，普通bool不能绕过。核验版本0601、单位、实际数组形状、CDF UTC和SHA，记录原始质量/姿态/推力与各自溯源，无缺省气动值。27项测试最终4.548秒全部通过，包含合成解析几何/正逆转、真实CDF、损坏/版本/形状/单位/未知推力/异常码/时间边界与缺项拒绝；前版26测试记录保留，不充当新增真实实验。
- 有界官方核验：公开定义页仍2013，替代定义403/handbook不可读，不绕过；两目录txt因64KiB保护未读取正文（清单显示各约1.1MB），没有为了资料搜索无界追加。当前L1目录无公开AUX入口；STRAATT实物明确AUXAORBMAN0355、AUXAL1BPC0109等具体版本，下一轮可定向请求。NCAR2.0官方文档确认本项目DEN ilev/ZGMID lev，不提供外部零面新证据；新HAO邮件候选不可读，不用作结论。NCAR原稿不改，新增Swarm问题草稿均未发送。
- 交付主报告、3分钟稿、5图/来源、全质量时序（本地）、小时汇总、候选推力/原码段、字段/版本证据、12项准入矩阵、一页ZG状态和请求问题；464项保护/2346历史科学SHA保持。正式Swarm轨道BLOCKED、EXTERNAL_DATUM_UNVERIFIED、科学训练False；旧数值结论不改。
- 优先级：实物气动力链、推力/质量码闭环、外部高度；下一轮先请求0601适用字典和已明确版本的机动/定标文件。建议先元信息后≤10MiB小下载、CPU≤300秒/RSS≤1GiB，不自动轨道/训练。Git按长期规则只提交轻量代码/汇总/图/报告，不上传原件/权重/凭据，不强推；精确提交及远端核验见本地同步记录和最终答复。

- 最终时间精度补充：发现cdflib默认to_datetime丢弃CDF_EPOCH亚毫秒部分，新增cdf_epoch_utc64保留序列化float64分数毫秒；2023编码ULP约7.8125µs，ns格式不等于ns精度。首版自身导出、图及报告移存本轮initial_millisecond_export_local，不覆盖其他历史成果。最终按完整时间重算目标表，前一快照龄期0.239093750—0.243210938秒，未来近邻偏移0.756789062—0.760906250秒；质量/候选计数不变。最终28项测试4.545秒PASS，最终主分析8.686秒/RSS129.859MiB、绘图/独立核验19.716秒/RSS287.270MiB。前版26/27测试与毫秒导出结果保留作审计，不作为额外独立实验。

## 2026-11-12：2021双初态7/14天预热与同期真实反演密度比较

- 先核对main本地/远端159398508c2df1efa0fc893b51d8457badf521d2一致、保留旧未跟踪日志，阅读AGENTS及最新记录和指定6份资料/模块。既有A7/B7/A14/B14保持只读，独立新标签。
- 先官方目录查询唯一20210324 DNSAPOD 0301，实际ZIP140593字节，含目录/HAPI元数据1595104字节；CRC和成员SHA留存，原件只本地。实际UTC/30秒/瞬时kg/m3，官方当前HAPI明确flag0 nominal/1 anomalous及GRS80地理坐标，2880点质量均通过，不用orbitmean代替。
- 新小时适配层继承成熟原生查询：检查25整点无缺帧、CF与year/mtime、29×36×72网格、DEN/ZG ilev原单位、原data_audit SHA；不改变原10分钟构造器行为。八列检查、垂直logDEN、水平与时间密度线性、无外推/补零；四组同历元f107d/f107a/Kp逐值相等。
- 单日46080次CPU查询100%有效，A/B/D/E与四轨迹共同2880点。主统计及南北高纬/中低纬、覆盖/失败原因、四种配对差异CSV完整保存。A映射观测相对RMS A7/A14为23.2364/23.2003%，B7/B14为22.4170/22.8152%；RMSE A初态改善0.4608%、B初态恶化6.5900%。双初态沿轨相对RMS4.0065→1.4477%，证明趋同和观测符合改善不是一回事。B假设中绝对/相对误差改善方向亦不同，保留全部不利结果，不择优映射。
- 8项合成单元测试（首次未设置PYTHONPATH导入失败，修正命令；最终无警告0.164秒），4组实际网格点/全部选取数组质量核验及16主指标独立点积复算通过。实际NetCDF缺测属性dtype自动掩码警告保留，独立检查本轮DEN/ZG均有限正密度/递增高度，无缺值进入统计。
- 主阶段69.351秒、峰值RSS373.359MiB。5张实际图、来源索引、下载/输入/质量/驱动/独立审计与SHA齐全。新原始观测和逐点NPZ/CSV仅本地，不上传。无TIE-GCM、GPU、训练或轨道启动，原122候选及原科学门禁保持。
- 实际命令：source scripts/activate_orbit.sh；PYTHONPATH=src python -m unittest discover -s tests -p test_hourly_tiegcm_observation.py -v；python scripts/run_swarm_tiegcm_2021_observation.py；python scripts/finalize_swarm_tiegcm_2021_observation.py。完成标签拒绝覆盖，后续复现须显式改新标签。
- 交付报告reports/SWARM_TIEGCM_2021_SPINUP_OBSERVATION_V1.md，结果与实验目录同标签。下一步建议2022同期独立观测比较与组分/高度依据补充，不据此启动真实AI训练。Git只安全提交轻量代码、报告、聚合CSV和图，不强推；最终同步状态见本轮答复与同步记录。

- Git实际结果：本轮科研提交26227f9930731ee83fbee9c339f0221cf6befd1c已保存。首次push因旧VS Code socket失效/认证被拒；仅Git进程切换到同用户活跃socket后仍未在约一分钟有界等待内完成，停止该push，再核对远端main仍为159398508c2df1efa0fc893b51d8457badf521d2。未强推、未写入凭据，当前远端同步未完成；所有本地成果保留。CSV使用标准CRLF格式，git whitespace检查将CR记为行尾空白，未改变统计数值，未重写科研表求通过。

## 2026-11-12：2022独立Swarm密度对照与跨年份验证

- 核对唯一根目录和main，实际本地/远端9585e6b一致；用户提示的“上次未推送”是旧状态，已读取本地成功同步记录确认，未reset/覆盖。读取指定报告/协议、2021实际runner/finalizer/tests和2022配置/数据审计，保留全部旧未跟踪日志。
- 预先冻结Map-A主结果及A/B/D/E、观测分母无floor、逐年全映射共同域、低中高纬30/60°、南北/半球、固定高度分箱、3小时块、少于30点N/A。新src/evaluation/swarm_crossyear.py复用原compare_density/paired_valid_mask，仅扩展描述性分组和有符号相对偏差，不拟合、不改旧指标。
- 本地无20220324原件，官方清单确认唯一0301；ZIP139744字节、CRC和成员SHA/逐字节独立核验，含目录/HAPI实际1594255字节<10MiB。CDF实物UTC/30秒/瞬时kg/m³，当前官方HAPI核实GRS80和0 nominal/1 anomalous；全2880点flag0，nominal不作无误差保证。原件只本地。
- 核对2021/2022源smin、SOURCE_START、60秒、HEELIS/GSWM、完整多行SECFLDS和输出规则相同；源/GPI/实际可执行/apex SHA核验。2022只有一套03-16至25连续运行，预热充分性仍未验证；目标03-24距启动8—9天，7天是候选预热方案名，不把目标日说成刚好第7天。
- 复用HourlyTiegcmObservation，目标25整点原NetCDF SHA、CF/mtime、DEN/ZG ilev与SI转换、有限/正性/高度单调和实际网格点独立列公式通过。完整四映射11520查询全有效，无外推/补洞。2021只读旧aligned数组和原CDF，16组既有主指标复现，未重跑46080查询；旧结果SHA全保持。
- 两年Map-A：RMSE1.238053e-13/2.915160e-13、相对RMS23.236426/20.549745%、平均逐点有符号相对Bias−8.198387/−11.171306%、Pearson0.961548/0.972295。两年共同覆盖均2880/2880，但不是同位置/同高度/同驱动的单因素实验。四映射下2022相对RMS均较低，Map-A相对降低11.562%、Map-B仅1.464%，没有捏造排序反转。
- 区域主结果：低纬2021/2022相对RMS30.909/18.392%，高纬15.895/22.610%。全球汇总不能掩盖极区。仅高度E/A条件密度变化P95约33.484/29.284%，仅纬度D/A约0.162/0.135%，不把敏感性当未知登记误差界。逐高度/半球/3小时块及观测均值、f107d/f107a/Kp实测整点均输出，不归因太阳活动因果，不构造虚假置信区间。
- 新7项CPU测试初始0.044秒/最终0.037秒PASS，原8项小时接口回归0.164秒PASS，8跨年主指标独立点积/相对误差算术复核PASS。主阶段50.370秒/RSS268.652MiB，主要绘图独立核验2.545秒/RSS170.473MiB；分阶段墙钟不是纯CPU秒。NetCDF缺测属性dtype警告日志保留，实际选取字段无缺值。纬度图首版样本注释超轴范围，初版保留本地，只调整注释位置，无统计重算或删样本。
- 交付两份报告、9真实PNG、全指标/覆盖/驱动/几何/敏感性CSV、冻结配置/下载清单/原SHA/独立审计与命令日志。完整逐点数组及原CDF本地，公开只轻量派生图表。无TIE-GCM、GPU、轨道或训练启动，原122帧与科学门禁不改。
- 实际命令：source scripts/activate_orbit.sh；PYTHONPATH=src python -m unittest discover -s tests -p test_swarm_crossyear.py -v；PYTHONPATH=src python -m unittest discover -s tests -p test_hourly_tiegcm_observation.py -v；python scripts/run_swarm_tiegcm_2022_observation.py；python scripts/finalize_swarm_tiegcm_crossyear.py；python scripts/supplement_swarm_crossyear_figures.py。完成标签独占写保护，复现须新标签。
- 下一步建议先2022 smax 9天连续配对（预估1355秒、安全2033秒、约1GiB树RSS/1.78GiB NetCDF），凭冻结多变量结果决定14天双初态，不从观测残差直接推断延长有益。并行请求ZG独立依据；训练仅可继续只读门禁审查，不自动正式训练或拟合统计。所有新增积分均待授权。
- Git按既有规则安全提交/同步轻量文件，不上传原始观测/权重/逐点副本，不强推；实际同步结果以本轮最终HEAD/远端核验和同步日志为准。

## 2026-11-12：2022双合法初态连续配对与同期Swarm外部评价

- 目标/环境：按用户新授权仅新增2022 smax九天连续积分。确认唯一真实根目录、main本地/远端3fbbcc5一致，保留旧未跟踪日志；按指定顺序读AGENTS/STATUS/WORKLOG及10份报告/协议和现有代码。运行source scripts/activate_tiegcm.sh，分析activate_orbit.sh/.venv310，临时与缓存全部项目内，未安装依赖。
- 复用原2022 runner的MPI监督/基础卷检查、2021统计与gate_cells、2022工程审计、小时查询与Map-A/B/D/E和已有DNS。隔离模块/源适配只改路径/结束DOY/时窗，metrics/gate_cells/csvout AST完全一致；原脚本、第三方物理源码和历史输入不改。新run-tag tiegcm_2022_dual_initial_spinup_v1，无第二次模型启动。
- 官方smax原件SHA a710e39b9b992cab55b839e1ab11298305e02d0205135efa5a93254cb30fd4e7，与2021下载记录一致。实查34项double当前/NM/下边界及单位/掩码/网格一致，2002 DOY80 00唯一记录合法，未重标时间；保留内部trunk及历史来源身份，不靠smax文件名认定兼容。配置diff只有SOURCE路径改变，SOURCE_START/HEELIS/GSWM/IGRF/apex/输出/60秒/4MPI/OMP1原样。
- 启动前旧19卷/122候选、GPI/可执行/apex及输入SHA核验，12961个分钟驱动静态节点有效；当前CPU112亲和核、内存/磁盘余量通过。按2022 A实测估计1355.17秒、安全2032.75秒、1.90395GB NetCDF、约946.6MiB树RSS，非新实测。冻结3600秒/16GiB树RSS/本轮5GiB/每卷256MiB/余盘20GiB与单次启动标记，不自动重试。
- 实际一次mpirun 2026-11-12 04:20:36.701至04:43:31.415 UTC连续完成12960步，监督1374.713820秒，峰值树RSS995241984字节=949.137MiB，user5064.768024+system426.479113 CPU秒。4 NORMAL EXIT/rc0，NetCDF1903953476字节；10单记录primary、9卷216次历史、49候选窗口整点齐全。所有卷独立审计，暖态DEN正、ZG递增、温度/风/组分/14字段工程检查通过；没有Restart/重跑A/额外启动/训练/新观测下载。
- 驱动：原2022 GPI 9bf83f53133a9290002d72300705681fc9da9ee89b2d2ed712271cdc799ec6f7；1296个实际10分钟驱动trace节点通过，暖态输出对独立公式最大差2.84e-14，A/B全部暖态五驱动同历元一致。冷00初始primary继承两源70/200等不同标量，是源身份，不能当实际GPI覆盖，也不伪称t0相同。
- 原生门槛全候选/最后24h/终点失败格：DEN0/0/0、TN0/0/0、风572/340/0、O1 5417/2726/107、O2 6023/2995/117、N2 4930/2487/97、HE5335/2572/116。原floor1e-8、small、95%点数/5%/10K/20m/s不变。500km及200—475km本次共同覆盖100%；450kmP95候选8.931086%、最后24h8.080261%、终点7.322917%，候选起点9.923753%。固定高度多区域仍失败，六个共同高度最后24h logRMSE斜率均负，不外推14/20天必然通过。
- 原生DEN全层相对P95约1.9312%、TN RMS2.8393K与原规则通过，但压力面ZG结构RMS2379.94m/P955155.76m仍不同，不能由压力层通过推出450km通过。风最大向量差33.7054m/s；TN最大10.3904K但每时/层/区域仍≥95%点，按冻结规则PASS不隐藏最大值。N2高于1e-5子集中1866371/3609069格点—时刻超5%，最大绝对差0.0599799，不能将全部失败解释为small相对放大；完整绝对/相对/层区/分母记录保留。
- Swarm：核验既有20220324 DNSAPOD0301 ZIP/CDF及旧alignedSHA，0下载。旧A7查询只读复用，新增B7 11520次均有效，8组合共同2880/2880，UTC30秒瞬时kg/m³，原质量规则/GRS80和固定映射不变。Map-A smin/smax RMSE2.915160/2.327279e-13、MAE2.26296/1.82066e-13、Bias−1.94830/−1.32069e-13、相对RMS20.549745/18.533847%，平均有符号相对Bias−11.1713/−5.6878%，RMSE降低20.1663%、相对RMS降低9.8098%。Map-B/E相对RMS反而增加2.3841/2.3877%，全部反例保留；有符号残差恒等式验证，不相加RMSE/P95，不选最优映射/初态宣称正确。
- 跨年份：只读匹配各年03-23至03-25共49帧，2021_7/2021_14/2022_7在450km加权P95=6.059497/2.123731/8.931086%，覆盖100%。500km各案例覆盖率显式标注，不能用不同有效域排名。新增匹配49帧原生变量/gate表，不覆盖2021原73帧报告；2022没有14天结果，不能推断其已改善/恶化观测。
- 测试/审计：启动前4项CPU测试0.153秒PASS；增加3项冻结分析测试，首版用整数权重不符合原浮点统计函数而失败，改成实际cos纬度同型float权重后7项1.200秒PASS，原函数不改；Matplotlib旧Pyparsing弃用警告保留。工程审计15.840秒，比较44.483秒，独立逐记录验收3.622秒，观测8.078秒，匹配原生变量35.630秒/RSS1003.828MiB等阶段分别记录。最终独立450km逐列插值/P95/RMSE、8组观测指标和19新NC SHA通过，304保护资产不变，模型stdout无WARNING/ERROR/NaN/Inf。分析NetCDF dtype掩码警告另行保留且有效值检查通过，不混同模型警告。
- 交付4份主报告、14天决策文档、19张实际PNG（8核心）、逐层/区域/时窗矩阵、驱动/覆盖/观测/跨年/小值诊断表、输入/输出SHA与完整命令日志。两张图首版保留本地，补压力层DEN标签/500km覆盖标注，不改数据。全模型数组及逐点观测只本地，原122候选不提取/替换、不拟合训练统计。
- 下一步主建议A：另授权2022两条03-09至25的16天/23040步连续轨迹检验14天预热，不预设科学PASS或观测改善。按本轮实测外推每条2443.9秒、两条4887.9秒、1.5安全7331.8秒；输出按卷数17主+16次卷估计每条3.140GiB（简单时长外推3.152GiB）。建议待授权上限4800秒/组、9600秒/总、5GiB/组、12GiB/总、16GiB RSS及余盘20GiB。现GPI模型域DOY75—84，不可从03-09使用；代码计算新raw03-07至27、Fobs01-26至05-06，本地缺Jan26—Feb1的7天Fobs和Mar7—13的56Kp桶。只读清点，无下载/新GPI/14天启动。
- 当前整体预热仍FAIL/UNVERIFIED、科学训练False、EXTERNAL_DATUM_UNVERIFIED、正式真实轨道BLOCKED。按AGENTS仅安全提交公开代码/轻量表图/审计，不上传NC/CDF/原始观测/权重/凭据，不强推；具体HEAD/远端核验见最终同步记录。完成停止。

- 公开包检查：94项初始轻量文件约8.09MB，无NC/CDF/NPZ/ZIP/HDR或凭据入库，之后补关键源代码SHA清单。git空白检查仅提示冻结input.inp原SECFLDS两行末空格；为保持与A仅SOURCE不同及输入SHA，不修剪冻结配置。旧未跟踪同步日志未纳入提交。


## 2026-11-12（本轮）：2022双初态14天授权任务——监督异常与部分交付

- 新扩展GPI完成：代码精算raw 03-07至27、中心81日Fobs01-26至05-06，101天Fobs/168个def Kp桶；仅补7天Fobs/56桶Kp，官方小型下载2298字节。新旧12961共同分钟驱动一致，新23041节点合法，无缺测填补/Fadj替代。
- A14仅一次连续运行03-09至25，23040步、17主/384小时次记录、33卷3371587712字节。原进程起算2433.814729秒；日志4 NORMAL EXIT，全部文件数据/日历/单位/网格/实际驱动审计通过。
- **完整工程状态PARTIAL：原监督器/proc竞态异常，接管原MPI无新增启动，但启动器退出码最终未取得（returncode=null）。不能以NORMAL EXIT伪造rc0。A14工程门禁未通过，B14未启动，无重试/续算。** 接管段采样峰值953.477MiB，采样缺口和缺失CPU waitrusage保留，不能称全程峰值已测得。
- 仅完成合法独立的A7/A14跨起日/历史驱动离线比较，以及A7/B7/A14四映射12组合共同2880观测对照。Map-A A7/A14 RMSE2.915160/2.739357e-13kg/m³（降低6.03066%）、相对RMS20.549745/19.892541%（降低3.19811%）；Map-B/E相对RMS分别恶化0.62390%/0.62777%。不据此认定正确映射/双初态收敛。
- A14/A7候选450km差异P95=2.786925%，是同源不同起日/历史响应，**不是A14/B14双初态P95**，不能与7天8.9311%计算收敛改善率。双初态14天、多变量14天充分性及完整跨年矩阵仍N/A。
- 9项CPU测试通过；422历史保护资产SHA不变、33新卷SHA、12观测指标组与450km独立插值统计复核通过，7张实际图。A7/A14主分析39.298秒/RSS1546.711MiB，观测7.543秒/RSS339.219MiB，最终独立审计10.915秒/RSS162.625MiB。
- 入口：reports/TIEGCM_2022_14DAY_LONGRUN_VALIDATION.md、TIEGCM_2022_SPINUP_7VS14_COMPARISON.md、SWARM_TIEGCM_2022_7VS14_OBSERVATION_V1.md；实验/结果tiegcm_2022_spinup_14day_v1，execution_decision.json明确停止B14。
- 原122帧/全部旧轨迹/第三方源码不变。SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED不变。后续先独立验证监督器可靠退出状态采集，再另行决定补齐方案；不自动重跑A14、启动B14、训练或轨道传播。

- 环境与命令：source scripts/activate_tiegcm.sh；prepare_tiegcm_2022_14day_drivers.py、run_tiegcm_2022_14day.py --group A14、run_tiegcm_2022_14day_pair.py；原监督异常后tiegcm_2022_runtime_guardian.py附着同一进程，resume_tiegcm_2022_14day_after_guardian.py按门禁停止，未执行B14。详见commands.json，所有启动命令单次使用，不能重放已有run-tag。
- 文件审计使用audit_tiegcm_2022_14day_partial.py，明确数据完整性PASS/完整工程False；没有修改原run_status或回填未知rc。随后activate_orbit.sh运行compare_tiegcm_2022_14day.py --case A14_A7、observe_tiegcm_2022_A14_partial.py、finalize_tiegcm_2022_A14_partial.py、audit_tiegcm_2022_A14_partial_final.py。全部命令/日志/预启动故障与监控中断保留。
- 原工程审计/双轨/全矩阵代码已准备但相关执行前置不满足；其未执行部分不作为实验成果。完成的7图仅标记A14部分证据，未伪造A14/B14时间序列或完整两年矩阵。
- 前期准备曾TypeError重复free_disk_bytes，模型启动0；修正只涉及新编排字典。实际一次A14启动后旧process_tree_rss遍历/proc竞态异常。接管期间完整源场/可执行/GPI/物理配置不变。监督故障不是物理模型数值失稳的证据，但必须保留工程资格缺口。
- 未执行训练/新GPU推理/卫星传播/2022 B14；不替换122候选。后续需要可靠父进程waitpid或明确子进程回收机制的独立短测试，不能以普通进程列表轮询承诺必能恢复退出码；是否补齐B14或新工程合格A14待另授权。
- Git只提交本轮公开代码、轻量审计、报告/CSV/PNG；原NC/观测及逐点派生、缓存/凭据不入库，旧无关同步日志保留不提交。远端同步以最终实际核验为准。
- 补充8项既有小时密度接口回归通过（0.199秒），与9项新测试合计17项。第一次单独运行旧测试漏设项目src的PYTHONPATH，导入阶段失败、未执行测试；保留原日志，按既有正确PYTHONPATH入口运行后通过，未改变测试或模块。记录见hourly_regression.json。公开包包含README区分实际执行/未执行代码，不把准备代码当实验结果。


## 2026-11-12：监督机制修复、A14只读审计与B14静态准备

- 新src/runtime/supervisor.py将直接Popen/wait与资源采样解耦；/proc逐PID捕获竞态、PID出生ticks/UID/PGID/SID核验，pidfd身份固定后送信号，不用未知PID组盲目终止。当前Python无原生pidfd导出，实测libc接口可用；无安装/无模型物理变更。
- 最终23项短CPU测试通过（1.402秒），包括真实0/7退出、短命进程竞态、超时、五类资源限制/小NC超限、采样异常/持续失败、信号/监督器SIGTERM、进程组KILL、无关进程保护、PID复用/异UID拒绝、未知退出/未知RSS、闭卷回调失败与禁止覆盖。初始失败和修复过程均保留。真实MPI/TIE端到端未执行，不能称已完整模型验证。
- 独立只读审计A14全部33卷及76项原历史文件前后SHA一致；23040日志最大步数、4 NORMAL EXIT、17主/384小时记录/网格单位填充与物理字段通过，实际驱动最大差2.842e-14。采样缺口739.822638秒保留；真实launcher退出状态在留存证据中不可恢复，A14_ENGINEERING=PARTIAL不改。
- B14仅静态预检：smax34项状态/合法SOURCE_START、扩展GPI23041分钟、可执行/apex/初场SHA及只有SOURCE变化的配置通过；当前112CPU亲和核、可用内存1831.8GiB、余盘1279.7GiB。按A14×B7/A7外推2468.92秒，1.5安全3703.38秒；参考4800秒/16GiB/5GiB/256MiB卷/余盘20GiB。不是新授权，未来须重查并给清理留预算。
- 协议A仍BLOCKED；协议B仅探索性v2草案，建议用户另行授权后可将A14 PARTIAL作为受限输入补B14，绝不回填原rc0或宣称原协议PASS。B14_STATIC_PRECHECK=PASS、B14_LAUNCH_ADMISSION=BLOCKED_PENDING_PROTOCOL_AUTHORIZATION、B14_ENGINEERING=NOT_RUN。
- 本轮真实模型启动0、无新查询/下载/训练/轨道。原122帧、DUAL14_SENSITIVITY=NOT_AVAILABLE、SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED不变。
- 入口：reports/TIEGCM_SUPERVISION_REPAIR_V1.md、reports/TIEGCM_A14_EVIDENCE_AUDIT_V1.md、docs/TIEGCM_B14_PRELAUNCH_PROTOCOL_DECISION_V1.md；一页研究说明docs/TIEGCM_2022_A14_STAGE_BRIEF_V1.md。实验/结果标签tiegcm_supervision_repair_v1。

- 实际命令：source scripts/activate_orbit.sh；PYTHONPATH="$PWD/src:$PWD/scripts" python tests/test_runtime_supervisor.py（各版日志保留）；python scripts/audit_tiegcm_supervision_repair.py；python scripts/finalize_tiegcm_supervision_repair.py。audit_v2只读审计15.559秒，最终测试1.402秒；每个模拟任务小于3秒/内存数MiB量级，无TIE启动。
- 初轮测试发现Python pidfd API缺失，补libc绑定；第二轮验证器异常计数提前归零，移至全部采样成功后才清零；首审计误以为primary均有DEN，按实际schema记录合法未输出诊断，未改原物理检查/原数据。初始18测试5失败1错误、第二版20测试1失败均原样保留，最终23通过。源/日志SHA见final_verification.json，早期source_logs_SHA256为阶段快照。
- 新监督器不是抗SIGKILL/断电的服务；永久I/O阻塞或外部强杀下无法保证收尾记录，必须UNKNOWN/PARTIAL。当前只支持本机专属会话进程；跨主机MPI/主动逃逸会话不在本轮证据范围。采样RSS非连续峰值；原A14资源缺口不插补。
- 仅安全提交本轮新代码/测试/轻量报告/审计与失败日志，保留所有历史提交及无关未跟踪日志；Git同步以本轮最终本地/远端核验记录为准，不强推、不上传原始NC/观测/凭据。结束停止，不启动B14。


## 2026-11-13接续：探索性v2补齐2022 B14及两年联合分析

- 本轮用户明确选择协议B；新tag tiegcm_2022_b14_exploratory_pair_v2启动前冻结协议/SHA。2022 A14数据PASS、工程PARTIAL/退出UNKNOWN原样保留；新B14工程独立PASS，不追认原v1双轨完整工程PASS。旧B14入口未调用，A14未重跑。
- 4-rank非物理MPI测试0.622844秒，真实父wait rc0、四rank同专属session、清理通过。新监督器源码SHA与上一轮23项测试冻结版本一致，本轮没有虚报重跑23项单元测试。
- B14仅一次2022-03-09至25连续23040步（60秒/4MPI/OMP1），17主/384小时次、33卷3371589248字节；2026-11-12运行端日志09:21:42—10:02:11 UTC，11-13继续仅收尾分析。真实父Popen.wait rc0，监督2429.787854秒，1206采样/0缺口，峰值采样会话RSS943.871MiB，CPU user/system8965.414/749.588秒，清理通过。文件mtime与运行端钟偏差保留，不以mtime代替monotonic预算。
- 配置除SOURCE/独立身份外物理相同；smax34状态、SOURCE_START、GPI/可执行/apex及旧资产SHA核验；2304个实际10分钟驱动日志节点、384暖态记录、完整日历/单位/网格/字段审计通过，驱动最大差2.84e-14。5GiB/16GiB/4800秒/256MiB卷/余盘20GiB及含旧A14的12GiB总预算未扩大，无重试/Restart。
- 2022候选49帧450km双初态P95由8.931086%降至3.298004%（降低63.07275%），最后24h3.061277%、终点2.852207%，覆盖100%。200—500km全有效域冻结门槛无失败格；原生层DEN/TN/风通过，但O1/O2/N2/HE全窗失败2965/4290/3688/35格，末24h1373/2122/1815/15格。完整状态科学质量仍FAIL。
- 四方案×四映射共同2880/2880 Swarm观测点；已有A7/B7/A14只读复用，仅新增B14 11520查询、全部有效，观测下载0。Map-A A7/A14 RMSE2.915160/2.739357e-13kg/m³（降低6.03066%），B7/B14 2.327279/2.512460e-13（反增7.95697%）；相对RMS A20.549745→19.892541%、B18.533847→19.113987%。Map-B/E下A相对RMS反增约0.624/0.628%，B相对RMS反降约0.877/0.875%，绝对RMSE方向却相反，不择优映射。
- 统一各年03-23至25的49帧：2021 450km P95 6.059497→2.123731%（降低64.95203%），2022 8.931086→3.298004%。两年Map-A均A源观测RMSE略降、B源反增，内部趋同不保证外部观测改善。2021原73帧5.869/2.081%报告保持不变；500km各域及八轨共同空间/时槽另报，不作年份单因素因果。
- 独立复算：473历史资产SHA不变、33新卷一致、16组观测指标、450km逐列独立插值/P95和全部门槛矩阵计数通过；9张真实图可读。独立验证14.462秒/RSS178.664MiB，旧A14与新实验/结果约6.34GiB<12GiB。源码/输入/输出SHA、资源及警告日志保留。
- 下一步建议另行冻结DEN专项工程候选v3，优先审查同smax且工程完整的2021 B14/2022 B14v2，理由是来源/工程资格一致而非观测误差排名；CPU新版本提取须另授权，随后才小规模单步Direct工程训练。完整171仍需标签稳定性、WN/Z等质量、统计/优化器协议和季节活动覆盖；组分不是171直接目标，但其物理影响不忽略。
- 原122帧、训练统计、权重及全部旧轨迹不改；无GPU/AI训练或新卫星传播。SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED与真实轨道BLOCKED保持。主报告TIEGCM_2022_B14_EXPLORATORY_V2、TIEGCM_2022_7VS14_COMPARISON_V2、SWARM_TIEGCM_2022_FOUR_SCHEME_V2、TIEGCM_2021_2022_SPINUP_SYNTHESIS_V2；方案docs/FOURCASTDEN_AFTER_B14_V2_TRAINING_PLAN.md。

- 实际命令与单次启动警告见本tag commands.json：activate_tiegcm.sh后run_tiegcm_2022_b14_v2.py prepare / mpi-test / execute；finish_tiegcm_2022_b14_v2.py只等待新gate后执行独立工程审计、delta14/B14_B7/joint及观测；activate_orbit.sh后finalize及verify。区域摘要算法存scripts/summarize_tiegcm_b14_regions_v2.py并与实际CSV逐值核对。
- 模型/监督执行无错误；离线NetCDF missing_value dtype警告保留，有效值/填充检查通过。一次报告源编辑定位断言和一次收尾编排语法错误均未启动任何模型或改动科学结果，修正后语法检查通过；无模型重试/阈值变化。数值指标函数复用不改，只有新路径/身份/输出适配。
- 仅安全提交本任务公开代码、冻结配置、报告、轻量CSV/PNG与审计清单。新/旧NetCDF、逐点观测、权重与凭据不上传；无关未跟踪同步日志保留。远端同步见最终本地核验记录。结束停止，不自动生成候选、训练或追加模拟。
- 图表终检发现验收矩阵横轴标签重叠；只改纵横比例和换行，首版PNG保留本地figure_draft_local，数值完全不改。layout_revision.json与pre_layout SHA快照保留，最终代码/图SHA重核验于final_delivery_verification.json和code_output_sha.json。


## 2026-11-13 DEN专项工程数据v3与唯一GPU预检

- 目标：不再运行TIE/下载/轨道，采用2021/2022 B14建立独立DEN工程数据，训练统计只用2021，Persistence和CPU门禁后最多一次10更新GPU。来源为最新6ba60c9d，原始B14与旧122帧/权重/static保持。
- 实际：新提取73+49帧（72+48对），原NetCDF float32逐元素核验/UTC/单位/正值/单调ZG通过；DEN=142:171，X177/D4/Y171但只DEN29监督。完整174通道2021统计Welford与独立两遍一致；120对作者输入精确拼接与未来真值毒化通过。2022不拟合、2023未读取物理场。
- Persistence：2021/2022全层相对RMS1.722953%/1.992488%，upper20—28为1.793025%/2.242242%，严格正目标无floor、cos纬度加权；逐层/区域/小时CSV与独立数组求和验证，100%覆盖。绝对全层RMSE由低层高密度主导，不代表400km误差。
- 复用作者TGCMDataset/read_var、EpochPairs/AffineNormalizer/DirectTrainer；新den_engineering模块与6个独立脚本，旧pipeline/readonly不改。原AFNONet171头随机初始化方案A，DEN29损失，其他142不具备训练资格。seed20261113、AdamW1e-4、batch1、clip1、常数LR、CuBLAS :4096:8。
- CPU：9新DEN+8pipeline+8真实接口共25前置通过；真实CPU checkpoint小模型测试不当作GPU AFNONet成功。唯一GPU任务失败后1项import-isolation子进程回归通过，共26。
- GPU：预检A10080GB/CUDA12.1/PyTorch2.4.1可见，81153MiB可用；唯一训练任务direct wait rc1、监督2.927959秒、采样树RSS450.238MiB，实际0forward/0更新/0checkpoint。训练导入Persistence时其模块级CUDA_VISIBLE_DEVICES=''覆盖worker设置，是直接根因；已将设置移至main，新旧SHA及精确diff保留。本轮没有GPU重试，没有真实训练损失曲线/AI验证/模型泛化结论。
- 资源：成功CPU提取31.197秒/峰值1095.340MiB；Persistence4.904秒/467.105MiB；最终审计绘图46.394秒/743.527MiB。数据约241MiB、结果约3.9MiB。246保护文件最终SHA一致；原始与122新帧SHA均核验。
- 两次CPU构建失败保留原日志：原F107单位字符串与sfu表达差异，明确1.e-22 W/m2/Hz等价不改值；独立统计路径ROOT[...]笔误，修正后只读验证已有NPZ继续，无覆盖源数据。
- 图：01分布、02归一化、03Persistence、04预注册2022首对/ilev24标签与Persistence。GPU失败不画虚构loss/AI图。主报告reports/FOURCASTDEN_DEN_ENGINEERING_V3.md；后续资源申请docs/FOURCASTDEN_DEN_V3_NEXT_TRAINING_DECISION.md。
- 命令、原异常、来源/统计/代码SHA、GPU退出与修复diff在experiments/fourcastden_den_engineering_v3；实际入口commands.json，日志logs/den_engineering_v3*.log。全部输出/缓存在项目内，.venv310 via activate_orbit.sh。
- 门禁：DEN数据与CPU工程PASS，真实GPU预检FAIL_BEFORE_FIRST_FORWARD、AI验证NOT_RUN、GPU恢复NOT_TESTED。科学训练False、A14工程PARTIAL、外部高度未验证、真实轨道BLOCKED均不改。下轮先新tag同配置≤10步工程预检，之后再申请单样本过拟合；本轮停止，不启动后续。
- Git仅提交本任务轻量代码、CSV/PNG、协议与审计；NPZ/NC、原始观测、权重、checkpoint、缓存与凭据不入库，无关同步日志保留。远端/本地提交核验见本轮最终同步记录。

- Git实际结果：成果提交541a6d9b405bab0082572c37f98d218996920447；仅一次push因既有VS Code Git socket失效/远端认证失败退出128，未重试/强推。远端main独立读取仍6ba60c9d077a524189f1f6bab8b1b4cb8702912e。本地成果保留；本条同步失败记录另提交，原无关未跟踪日志保留。


## 2026-11-13 CUDA污染修复与DEN首次真实GPU训练v4

- 接续：本地/远端均1e9d0740c456add606449a1754847c97d2a1cabb；此前认证问题已解决，本轮不覆盖旧v3失败、数据或统计。以新fourcastden_den_gpu_smoke_v4执行唯一授权GPU任务。
- 根因代码/原日志/旧SHA与patch核实：v3 worker先设CUDA0，再导入旧Persistence清空CUDA；上一轮已移main，本轮进一步去掉CPU构建/后处理/Persistence与旧worker/launcher的设备赋值。新gpu_environment显式配置CuBLAS并验证前后visibility，继承用户/调度分配，禁GPU或异常时拒绝，不重置0。
- 实际37项CPU测试通过：11环境、9DEN、8pipeline、8真实接口、1import。246是历史保护文件数不是测试数；本轮412冻结资产包含原246及v3数据/统计/报告/失败身份，最终SHA不变。120对重新只读毒化/契约、122帧DEN正/ZG单调/往返与统计来源检查通过，无提取或拟合。
- 同原AFNONet64,695,744参数/177输入/4条件/171头，仅DEN142:171监督；seed20261113、AdamW1e-4/weight_decay0、batch1、clip1、常数LR/FP32确定性。2021前10对更新、2022全48对no_grad验证。其他142头梯度0/参数精确不变；148梯度张量有限且非零。闲置norm.weight/bias无梯度由原作者forward未调用的源码证实，未改网络。
- 唯一真实训练：监督器直接wait rc0/PASS、38.743094秒，worker35.954204秒。10optimizer hooks/10更新/62forward（训练10、固定训练对2、checkpoint探针2、验证48），无额外更新或重试。每步loss162.235962→15.630704（不同连续训练样本）；固定同训练对before162.235962→after14.358800；2022 normalized loss36.120926。
- 第5步可信本地完整模型/AdamW/StepLR/RNG/config/代码与数据SHA保存及恢复，模型/optimizer/scheduler与GPU预测精确一致，随后只跑6—10。最终step10保存。每份776596618bytes，两份SHA见GPU_result；未上传权重。
- 2022公平物理对照48对全部保留，Persistence逐层/区域与旧CSV复算一致。全29层AI相对RMS31.851231% vs1.992488%；upper20—28为38.221614% vs2.242242%；top28为37.463726% vs2.909416%。全部29层AI更差。AI全层RMSE4.638778e-8 vs3.474371e-9kg/m³，不能因低层主导解释成400km指标。
- 3608064预测全部有限，1316非正，正值率99.963526%；普通指标保留所有预测，不裁剪/补值。log原条件域披露覆盖，另算AI正值共同子域下双方logRMS：全层0.3315203 vs0.0199782等。不是观测精度或泛化能力证明。
- 更新平均0.156330秒/中位0.126887秒，forward GPU中位31.686ms；allocated峰值1.535GiB、reserved1.709GiB、进程GPU采样2.260GiB；CPU自身峰值2091.582MiB/监督采样1845.582MiB，监控缺口0。训练输出约1.46GiB<2GiB，GPU/900秒限额满足。独立后处理21.041秒/566.652MiB，原数据审计43.056秒，均CPU另计。
- 新增GPU策略、prepare/worker/launcher/finalize、11环境回归；restore_den仅扩可信项目内实验root，旧pipeline行为不改。5张真实图及逐步/逐层/逐区指标，预注册2022第0对/ilev24展示，不挑样。GPU任务期间冻结代码不修改；后处理新增共域log审查，不改变损失/数据/普通误差。
- 报告reports/FOURCASTDEN_DEN_GPU_SMOKE_V4.md；下一步docs/FOURCASTDEN_DEN_GPU_V4_NEXT_TRAINING_PLAN.md。工程真实更新/恢复/独立验证PASS；AI优于Persistence及物理正值FAIL；SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、A14历史PARTIAL/旧v3FAIL均保持。
- 命令与日志索引experiments/fourcastden_den_gpu_smoke_v4/commands.json。activate_orbit/.venv310，所有输出/缓存项目内。未TIE/新下载/轨道/训练数据重建/统计拟合/多步/额外GPU任务。只提出下轮100步固定样本过拟合300秒预算，不执行。
- Git仅安全提交本任务轻量代码、协议、审计、CSV与5PNG；checkpoint/完整预测NPZ/raw日志不上传。原无关未跟踪同步记录保留，不强推。最终HEAD/远端核验另存本tag同步记录。


## 2026-11-13 AFNONet真实DEN固定单样本100步过拟合v5

- 接续本地/远端ca09097700874650af716ff3675bc7c46094e2c1；只新fourcastden_den_overfit_v5，原v3数据/统计、v4记录和两checkpoint、官方模型/权重/static只读。无TIE、数据提取/统计重拟合、Swarm、轨道、多步。
- 冻结2021 B14第一对03-23 00→01；CPU读一次/GPU拷一次固定tuple100次，input object身份100次核验、X/D/Y缓存最终SHA精确一致。原AFNONet64695744参数177/4/171仅DEN142:171，seed20261113、AdamW1e-4/weight_decay0、clip1、StepLR gamma1、batch1、FP32/确定性；不续v4，初始模型SHA与v4同种子完全相同。
- 42项CPU通过（新增5策略/真样本，原环境11/DEN9/pipeline8/interface8/import1）；固定样本未来物理毒化、单位/形状/正值/ZG/往返及训练统计2021来源通过。449项历史资产最终SHA保持，含v4两完整checkpoint及v3冻结数据。未改变成熟训练器，只新实验编排/小型策略helpers。
- 唯一GPU真实任务100optimizer hooks/100更新/153forward（训练100、0/10/50/100评价4、恢复1、最终验证48），监督直接wait rc0/PASS59.235946秒，worker56.319710秒。原CUDA继承/CuBLAS首次torch前配置，无外部GPU0硬编码、无重试/变参。
- 固定样本检查点normalized loss162.235962/8.943881/0.455307/0.199936；全层relativeRMS59.678349/14.046070/3.153300/2.084117%，upper66.663092/15.767940/3.549186/2.384187%，top86.014904/20.193869/3.995043/3.043031%。Persistence固定相应1.673781/1.748587/2.372184%。非正3312/9/0/0，step50/100正值100%。只有level08胜Persistence（1.451635% vs1.513853%），其余28层保留。
- loss整体下降99.876762%但99相邻变化29次上升，最后20条均值0.231769，存在小幅震荡；全部clip前梯度9.954618—294.416887>1，148张量有限非零、有效参数每步变化，其他142头梯度0/参数不变，闲置norm两个参数如旧报告。不能由有限梯度值直接称爆炸，也不能loss下降即充分过拟合。
- 2022只在100步和checkpoint恢复后创建并一次48对no_grad验证，模型/optimizer/step不变。全层/upper/top相对RMS20.706686/25.205819/27.530085%，Persistence1.992488/2.242242/2.909416%；全部29层仍更差。3608064预测0非有限、18非正均顶层，正值99.999501%。普通误差全保留，无裁剪；log披露无效域并共同正值配对。相比历史v4数值较低但训练样本组织不同，无本轮2022中途曲线，不作纯90步因果或盲测声明。
- 可信本地step100.pt完整模型/AdamW/StepLR/RNG/配置/代码数据SHA，776602314bytes，SHA e5183727e11c487b8f0c964dc5c80220f7e6a8448ecf60f3de5ef28165524eda；新模型恢复后状态/optimizer/scheduler及GPU171输出精确一致，未执行第101更新。不存中间全量checkpoint、不覆盖v4。
- 纯更新12.364493秒、均值0.123645/中位0.120352秒；fixed评价7.682428秒、保存恢复5.730622秒、最终验证5.874228秒、保存数组1.372579秒；计时有包含关系不机械相加。allocated峰值1.521GiB/reserved1.715GiB/进程GPU采样2.265625GiB，CPU树2089.473MiB，无采样缺口；新GPU产物约0.752GiB、预算300秒/20GiB/8GiB/2GiB/余盘20GiB满足。
- 独立CPU后处理22.831秒/604.785MiB，物理数组复算所有固定点及48对验证；用实际float32目标重算逐层normalized MSE一致，保存std/target比例解释归一化误差和相对误差并非同量。Persistence最终48对与v3逐值相同；未重跑网络评价。
- 7主图+3细节图来自真实结果，原全量图保留，log尺度显露末段震荡/全层最终细节/ilev24最终共色标细节明确排除step0仅显示细节，未换样本。报告reports/FOURCASTDEN_DEN_OVERFIT_V5.md；下一步docs/FOURCASTDEN_DEN_OVERFIT_V5_NEXT_DECISION.md：先有界固定样本200步收敛对照，再72对200步/321forward对照，预算仅申请不执行，不同时换网络/loss。
- 实际命令/日志在本tag commands.json；activate_orbit/.venv310，所有缓存/数据/文件项目内。工程100步/恢复/验证PASS，局部拟合改善明确但不设事后1%门槛；科学训练False/外部高度未验证/真实轨道BLOCKED/A14PARTIAL/旧v3FAIL不改。
- 只提交轻量代码/协议/CSV/PNG/报告/审计，原NPZ/NC、完整预测/checkpoint和凭据不上传；保留无关未跟踪文件，安全核对远端与本地后同步，不强推。同步核验独立记入本tag。结束停止。


## 2026-11-13 AFNONet固定真实DEN累计200步接续v6

- 接续main本地/远端4d67a9d385f0df62fc279b80d180d960cdbeb9df；独立fourcastden_den_overfit_continuation_v6。v5step100.pt源SHA e5183727e11c487b8f0c964dc5c80220f7e6a8448ecf60f3de5ef28165524eda，原始路径/metadata身份/统计与manifest/pair0/config/step100、AdamW148组state各100通过。532项旧数据/统计/源码/官方资源/v4-v5 checkpoint和历史产物最终SHA不变。
- 原restore_den与原config严格校验不改，保留max_train_steps100；新增独立ContinuationBudget在optimizer前后约束start100/new100/end200。48CPU测试通过（6新严格恢复/RNG/预算，原42回归）；CPU模拟夹具不是实际step100模型。
- 源model SHA7dfb2b5d...精确恢复，AdamW/scheduler、Python/NumPy/Torch/CUDA RNG与模式精确一致。初始no_grad固定2021 03-23 00→01输入，DEN与v5保存数组逐元素相同、最大绝对差0、loss差0、三组各指标差0，新更新计数仍0才开门。原训练样本缓存100次对象身份/前后X-D-Y SHA一致。无重新随机权重训练、无额外样本。
- 同原AFNONet64695744/177-4-171仅DEN142:171、AdamW1e-4/weight_decay0/StepLRgamma1/clip1/FP32/确定性，CUDA可见性继承。一次GPU任务实际累计101—200/新100步、原AdamW内部计数逐步一致；152forward=训练100+固定100/150/200三次+最终恢复1+验证48，无重试/改参/续超过200。
- 固定100/150/200 normalized loss0.199936286/0.155578896/0.091136366；全29层relativeRMS2.084117/1.859141/1.419518%，upper2.384187/2.078698/1.547587%，top3.043031/2.767925/2.048351%。固定Persistence1.673781/1.748587/2.372184%，三个聚合胜P，但只有28/29单层胜P，level24为1.595718% vs1.592990%。全部29层相对100有改善，三新物理点均0非正/100%正值。
- 后100normalized loss降54.417296%、全层relativeRMS降31.888771%；44/99次相邻loss上升，末20均值0.111417808（历史0.231769），存在震荡但检查点仍降，未证明不可降低平台。clip前梯度7.914377—16.264854，全100clip生效；148张量有限非零，每步有效参数变，非DEN头梯度0/头参数精确不变，闲置norm如历史保留。不能以震荡推断lr错误或梯度爆炸。
- 只在累计200及恢复后创建2022验证，48对no_grad一次，模型/optimizer/step不变。全层relativeRMS20.706686→19.711886%，upper25.205819→23.897766%，top27.530085→26.411914%，仍全部29层差于P1.992488/2.242242/2.909416%。3608064预测0非有限、13非正均顶层，正值99.999640%；普通误差不删/裁剪，log披露有效域与共同正值配对。2022旧开发验证不称新盲测。
- 只保存step200.pt=776610058bytes，SHA3ec6eaeed7427924fbcae2b5ae50c12554da0a41ff7a37d103e6a46a4bd7e80f；完整模型/AdamW/scheduler/RNG/config/源SHA/独立预算/数据代码SHA，累计200且config仍100。新模型恢复所有状态与GPU171输出精确一致，未执行201，v5源不覆盖。
- 实际监督exit0/PASS65.083723秒、worker62.230206秒；纯100新更新12.246442秒，均值0.122464/中位0.119643；初始恢复6.447578、固定评价6.436304、最终保存恢复8.222694、验证5.909815、保存数组1.356527秒（计时有包含关系）。allocated峰值1.520GiB/reserved1.709GiB，进程GPU采样2.259766GiB，CPU树2162.277MiB/自身2168.926MiB，无采样缺口；新增约0.752GiB<2GiB，300秒/20GiB/8GiB/余盘20GiB满足。
- 独立CPU后处理24.368秒/606.773MiB，复算新100/150/200全部物理与normalized指标、48对验证直接数组求和、Persistence与旧CSV逐值一致；历史0—100只读引用、不重跑其模型、不重算旧指标。7实际图完整拼接/来源区分、保留level24/震荡/2022劣势，未补造中间物理时点。
- 主报告reports/FOURCASTDEN_DEN_CONTINUATION_V6.md；下一轮docs/FOURCASTDEN_DEN_CONTINUATION_V6_NEXT_PLAN.md：同seed从随机初始化72对固定顺序200更新，前56对3次/余16对2次，最终72训练+48验证+恢复探针计321forward，预算300秒/20GiB/8GiB/2GiB仅候选。保持现网络loss、不同参数化另单因素，当前不执行。
- 所有文件/缓存项目内、activate_orbit/.venv310；命令与日志索引本tag commands.json。无新TIE/数据提取/统计拟合/Swarm/轨道/多步/超参搜索。工程恢复/新100更新/最终验证PASS，科学训练False/外部高度未验证/真实轨道BLOCKED/A14PARTIAL/旧v3FAIL不改。
- Git仅轻量代码/协议/审计/CSV/PNG/报告，checkpoint/原NPZ-NC/完整预测/环境凭据不入库。保留无关未跟踪文件，安全核对远端同步、不强推，最终本地/远端SHA记录本tag。结束停止。

- 最终checkpoint包以checkpoint_bundle_manifest.json将step200.pt SHA与100条JSONL/CSV更新、计划/preflight/恢复证据SHA绑定；逐步记录作为伴随文件，不重复嵌入pickle，原权重和已验证状态不作事后修改。


## 2026-11-13 AFNONet72对真实DEN多样本200步v7

- 接续main本地/远端2006ae2579bd36c90c336619ade21ebd7be8b318，独立fourcastden_den_multisample_v7；保留无关历史未跟踪同步日志。先阅读AGENTS/STATUS/WORKLOG与v3/v4/v5/v6报告、计划和训练实现，复用pipeline/DenTrainer/原AFNONet/归一化/Persistence/通用监督/可信恢复，新增顺序与门禁辅助、准备/启动/训练/CPU终结脚本，无原核心改动。
- 2021 B14 73帧72对训练、2022 B14 49帧48对开发，全部NPZ SHA/时间/正DEN/严格递增ZG核实；统计SHA df9a8c2b...仅2021，数据无重提取/无重拟合。120对177/4/171契约与未来真实物理状态毒化不改X/D；DEN142:171、native ilev29、原单位转换，归一化往返DEN最大relative2.400706e-8。586旧数据/统计/作者实现/v4-v6 checkpoint及历史产物SHA最终一致。
- 新9项CPU测试：精确顺序/56×3与16×2曝光/修改协议拒绝/初始SHA门禁/200更新上限/跨年隔离/验证禁止backward-step/独占启动标记/资源限额；原48回归通过，共57。仅CPU夹具，真实GPU证据另外记录。
- 启动前冻结plan/preflight与全200索引CSV；不恢复v6，不加载官方权重，从seed20261113新初始化64,695,744参数原AFNONet，实际initialstate SHA b3c177d26245e7be75f25995f243318b47f8a44148645010f6a3d4cfe16a68e7通过后才训练。原架构/FP32/AdamW1e-4 wd0/StepLRgamma1/clip1/cos纬度DEN-only normalized MSE不变。CUDA继承、torch前CuBLAS4096:8、确定性保留。
- 唯一GPU任务实际200次optimizer.step，pair_index=(step-1)%72，全程真实输入SHA/UTC/梯度/参数变化/LR/耗时/显存逐次记录。每步148有限非零梯度张量，DEN之外head梯度0且参数逐元素不变，闲置norm.weight/bias按原作者实现记录；clip前12.1643—294.4169，全200次clip1。前56对各3次、后16对各2次，未擅自到216。
- 200训练forward后才eval/no_grad最终72训练及48开发，模型/optimizer SHA与step不变，无中途2022；最终checkpoint恢复探针1，共321forward与冻结预算完全一致。2022不参与训练/统计/超参选择。本轮未测完整初始72对物理误差，不能虚构整体下降量；各对末访pre-update loss均低于首访（72/72），首访均值10.03422/末访0.563178，但不是同模型整集初末评价。原始loss首162.235962/末0.669284，尾随24步均值仅描述性。
- 最终train72相对RMS全层/upper20—28/top28=3.804484/4.347241/5.609567%，P1.722953/1.793025/2.451758%；dev48=10.082082/12.401138/13.167300%，P1.992488/2.242242/2.909416%。训练各对3.250987—4.217717%，0/72胜P、两年逐层均0/29胜P；2022各对9.527256—10.746636%。训练全层normalized loss0.653466/开发3.359030，不能与relative RMS混淆。
- 与v6只读对照：首对v7全层3.757451% vs v6单样本1.419518%与P1.673781%；开发10.082082% vs v6 19.711886%，下降48.852777%但仍P的5.06倍。v6从未完整评价全部72训练对，保持NOT_AVAILABLE、不加载模型补算。不能把多样本策略解释成纯训练时长，也不能把开发改善宣称可靠跨季节泛化。
- 两年最终预测分别5412096/3608064值全部有限且正，非正0，普通/正值/log覆盖100%，无裁剪/删坏样本；matched_positive_log.csv给出共同正域配对。训练北/南高纬全层5.74979/5.60373%，2022为9.86857/9.43719%，详CSV。原生层上部误差偏大，不等同固定几何高度。
- step200.pt SHA82483f890db2d20ec00159ff0588217dd71d37889195ca5b77b1b3ac740e722f；完整模型/AdamW/scheduler/RNG/200索引/数据代码SHA/资源快照，148 optimizer状态各step200。可信本地恢复全状态与模式精确一致，完整171输出bitwise相同，无201步。伴随manifest绑定checkpoint、顺序/JSONL/CSV、计划/preflight/恢复/最终监督SHA，不追写历史权重。
- 监督exit0/PASS79.098605秒，worker76.279626；纯更新24.545047秒（均值0.122725/中位0.119255），训练循环29.189485；CPU缓存2.848311、建模1.950818、train72评价5.984823、dev48评价5.979260、保存恢复7.211193、保存数组3.236812秒，计时存在包含关系。A100-SXM4-80GB/torch2.4.1+cu121，allocated1.521465GiB、reserved1.710938GiB、进程GPU采样2.261719GiB、CPU树2.385857GiB，77采样/0缺口，输出约0.7893GiB<2GiB，余盘>20GiB，300秒/20GiB/8GiB限制满足。
- 独立CPU后处理30.261631秒、633.004MiB：全部120全层物理指标直接数组加权复算、Persistence120对全部组/区与v3精确一致，8实际PNG、逐层/纬区/逐时CSV、v6对照与曝光诊断。无额外GPU/model forward。
- 实际命令及日志索引experiments/fourcastden_den_multisample_v7/commands.json；source scripts/activate_orbit.sh/.venv310，所有缓存/临时/数据在项目内。主报告reports/FOURCASTDEN_DEN_MULTISAMPLE_V7.md，下一步docs/FOURCASTDEN_DEN_MULTISAMPLE_V7_NEXT_DECISION.md：优先同72对训练长度单因素至720累计（新增520、642forward、300秒候选）；后续残差/log/正值独立实验。本轮不执行下一轮。
- 工程训练/数据/恢复/最终评价PASS，但Persistence优势FAIL；SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、A14历史PARTIAL及旧FAIL不变。只DEN受监督，其他142输出不能当可信全状态或用于多步反馈。无新TIE/数据/统计/Swarm/轨道/调参。
- Git仅提交轻量代码/配置/报告/CSV/PNG/审计，原NetCDF-NPZ、预测数组/完整checkpoint、worker环境和凭据不上传；保留历史未跟踪文件，不强推，安全同步与最终HEAD核验独立记录于本tag。结束停止。

- 交付扫描首个一次性工具在项目Python3.10误用了3.11才有的hashlib.file_digest，未生成交付manifest；改用既有streaming sha后重新完成扫描，8PNG/586旧SHA与公开文件检查通过。此为CPU交付工具兼容问题，无新增模型推理/训练重试。


## 2026-11-13 AFNONet72对真实DEN累计720步训练长度接续v8

- 起始main本地/远端d16e3edcafe21757ff1099e1590251898fecd203；读取AGENTS/STATUS/WORKLOG、v7主报告/决策/plan/GPU结果/恢复证据与v6接续协议，保留无关历史未跟踪日志。新tag fourcastden_den_multisample_continuation_v8，原作者模型/旧训练器/恢复/监督模块不改，新增独立policy、准备/训练/启动/CPU终结与8项测试。
- 唯一可信源experiments/fourcastden_den_multisample_v7/step200.pt SHA82483f890db2d20ec00159ff0588217dd71d37889195ca5b77b1b3ac740e722f，可信本地SHA核实后检查tag/数据/统计/config/200/148 AdamW内部step200/scheduler/Python-NumPy-Torch-CUDA RNG/原model_training=False。模型SHA b8ced924...与v7一致，不从v6/官方/新随机参数训练；新网络仅作严格加载容器。
- 原restore_den/checkpoint_summary/audited_restore严格校验不变，config max_train_steps200保留；ContinuationBudget(start200,additional520)在optimizer前后hook核对，累计720拒绝721。GPU初始探针eval/no_grad对同首对DEN与v7保存数组逐元素相同，最大abs差0；模型/optimizer/scheduler/RNG不变、新更新数0，之后显式train且逐次forward断言training=True，原train_step也自动train。未验证与step1无中断720逐位等价，不做该声明。
- DEN v3原2021 B14 73帧/72对与2022 B14 49帧/48对只读，统计SHA df9a8c2b...与manifest c94f251b...不变；全122帧SHA/正DEN/严格递增ZG、120对X-D-Y SHA和未来物理真值毒化通过。638旧资产含v3-v7数据/统计/作者实现/权重/历史产物最终SHA不变。无提取/新统计/Swarm/TIE/轨道。
- 65CPU测试通过：新增8项接续schedule从56开始/每对10次/config200不改/拒绝v6或错SHA/拒绝超预算与中间开发/642forward/探针无状态变化/eval切train实际train_step，57旧回归。CPU夹具不冒充真实模型恢复。
- 冻结新520索引，201—216为56—71，217—720按累计index%72；与v7原200只读拼接完整720条，每对10次。原AFNONet64695744、177/4/171、DEN142:171 29层、FP32/AdamW1e-4 wd0/StepLRgamma1/clip1/cos纬度normalized MSE不变。所有输入仍当前真状态/合法未来辅助与驱动，HINDCAST，无未来物理状态输入，无142未监督输出反馈。
- 唯一GPU任务真实新增520次至累计720；200步历史不重跑，642forward=恢复1+训练520+train72+dev48+最终恢复1。全程每步148有限非零梯度张量、有效head参数变；非DEN head行梯度0/参数精确不变，原闲置norm.weight/bias记录。clip前11.629607—16.521229，全520clip1，无异常/改参/重试/追加。
- 最终720后train72与dev48各eval/no_grad一次，模型/AdamW/step/空梯度不变；2022不用于训练/统计/选checkpoint。训练全层/upper/toprelative RMS=2.276034/2.597529/3.485630%，P1.722953/1.793025/2.451758%；开发6.725325/8.435358/10.315506%，P1.992488/2.242242/2.909416%。较v7全层降低40.174961%/33.294283%，但训练0/72对胜P、两年均0/29层胜P，仍非预测优势。
- 2021全部72对（1.892739—2.826061%）、2022全部48对（6.352296—7.150970%）和两年全部29层均较v7改善，非只挑时段；开发/训练差4.449291百分点，开发为P3.375倍，不能全归因过拟合/数据少。训练北/南高纬3.16998/3.36043%，开发6.81826/6.49682%；高层误差仍较大。两个年份分别5412096/3608064预测均正且有限，非正0、不裁剪不删点，ordinary/positive/log覆盖100%。
- 10个完整72访问遍历均值10.034221/0.802052/0.509115/0.375271/0.312443/0.271111/0.239297/0.213519/0.192064/0.175885；第10次较第9次低8.423658%，72/72同pair访问下降，仍改善未证实平台。这些pre-update值对应不断变化的模型，不能代替统一checkpoint误差。最终train normalized loss0.233667（v7 .653466，降64.241967%）、dev1.469681（原3.359030）。
- 最终只保存step720.pt=776768010bytes，SHA04a4d9fc45a35c375ac9d4c1528c3ecc23b33cddace68ba62d157bcc900afd1f；完整model/AdamW/scheduler/RNG/720/原config200/源SHA/独立预算/520记录与索引/数据代码SHA/资源快照。可信恢复完整171输出逐元素一致；原v7 checkpoint不覆盖。伴随包清单绑定最终监督/计划/恢复/合并历史与曝光证据SHA。
- A100-SXM4-80GB/torch2.4.1+cu121；继承CUDA可见性，torch前CuBLAS4096:8与确定性/FP32保持。监督exit0/PASS131.596228秒，worker128.747013；新520纯更新61.846914秒（均0.118936/中位0.117721），训练循环73.859106；缓存2.882023、容器1.931383、初始严格恢复4.653986、train72评价5.999296、dev48评价5.976961、保存恢复7.328037、保存数组3.262770秒，分项有包含关系。allocated1.520779GiB/reserved1.708984GiB，进程GPU2.259766GiB/CPU树2.458340GiB，128采样/0缺口；worker产物约0.790223GiB，300秒/20GiB/8GiB/2GiB与余盘20GiB满足。
- CPU后处理39.095241秒/666.75MiB：直接数组复算120全层指标、统一模块独立重算全部AI逐层/纬区指标、Persistence与v3全部匹配，normalized逐层损失反算通过，9真实PNG/完整720历史和逐层区域CSV。无额外模型forward。
- 命令与日志索引本tag commands.json；source scripts/activate_orbit.sh/.venv310，全部文件/缓存项目内。报告reports/FOURCASTDEN_DEN_MULTISAMPLE_CONTINUATION_V8.md；决策docs/FOURCASTDEN_DEN_MULTISAMPLE_V8_NEXT_DECISION.md建议残差单因素对照，不因当前未胜P无限追加训练，直接DEN尚未平台。残差基于当前DEN+标准化增量，沿用仅2021统计、无正值保证，不与旧checkpoint兼容；严谨对照需冻结与v7/v8相同阶段边界，资源预算仅建议未执行。
- 工程恢复/更新/最终评价/保存PASS，Persistence优势FAIL；SCIENCE_TRAINING_READY=False、EXTERNAL_DATUM_UNVERIFIED、真实轨道BLOCKED、A14历史PARTIAL与旧FAIL不改。只公开轻量代码/配置/审计/CSV/PNG/报告；原大数据、预测数组、完整checkpoint与凭据不上传。不强推、保留无关未跟踪成果，最终Git同步审计本地保存；任务完成停止。


## 2026-11-16：观测约束物理优先技术路线可行性v1
- 授权：初场/Restart及DART静态审查，多卫星目录，复用A两日、最多一个C单日≤10MiB；无模型积分、同化、校正拟合、训练和轨道传播。新优先级OBSERVATION_CONSTRAINED_PHYSICS_FIRST，历史AI成果不作废。
- 复用：既有0301 CDF读取/质量筛选、原生密度和坐标隔离接口、多年预热/观测指标、H6/SP3/真实受力审计；新增src/observations/density_catalog.py与独立DART EOS检查，不改变正式外部接口或第三方模型。
- 真实输入：两日A原件只读，新增C 2022-03-24 DNSCPOD0301 ZIP139647字节，CRC与SHA验证；2880个30秒记录全部质量有效。全部原始/文档/固定DART源码/作者Code.rar下载共3588547字节；B仅目录与HAPI元数据，无密度值下载或读取。Code.rar仅验证官方MD5、RAR5目录头CRC/成员名，未解压执行，约2.55GB结果mat未下载。
- 审计：官方2002 smin/smax真实日期/34primary变量/当前前时层及边界，8轨迹来源、6实际状态文件与568变量行。完整状态可作新背景，既有严格重启一致性FAIL仍保留。DART示例9变量和本地匹配，但示例、文档、论文配置不同；默认O/O2/N2密度路径忽略本地He，真实B14 lev24条件EOS比值P95变化约13.14%/14.03%，不是已测DART同化误差或Swarm误差。
- 实验：prepare_thermosphere_feasibility_v1.py（113.45秒）；analyze_thermosphere_feasibility_v1.py（23.892972秒、峰值RSS570.085938MiB）；inspect_author_archive_metadata_v1.py；verify_thermosphere_feasibility_v1.py。激活scripts/activate_orbit.sh，CPU分析使用子进程CUDA_VISIBLE_DEVICES=''，不修改库导入环境。完整命令见本run commands.json。
- 验证：tests/test_observation_feasibility_v1.py 14项通过（0.052秒），覆盖版本/SHA/质量/保留B/因果截止/单位EOS及状态结构。独立直读CDF的9时刻UTC/密度/坐标精确匹配，4图格式验证且密度时序图视觉检查通过；690旧资产逐一SHA未变。原件和完整观测值CSV仅本地，公开文件索引/统计/小图。
- 异常：CPU分析第一次因2021旧run-tag路径少spinup而在数据读取前失败；保存analysis_initial_failed.py、analysis_path_incident.json与失败日志，最小路径修正后独立v2分析成功，不涉及模型或下载重试。服务器DART文档403/论文PDF403及TU Delft访问超时保留，网页工具实际可读的官方文档/论文与本地下载状态分开；未安装解压器或DART。
- 结论：内部预热趋同不保证观测误差改善。当前MSIS为2.1，不能改名2.0，也没有本轮2021/22三模型公平计算。新增C与A同为POD反演、非完全独立真值。仅冻结未来校正/验证隔离方案，06Z仅用[03,06)的360条A，未来1/3/6小时不泄漏。
- 交付：7份新报告/计划、4图、9产品目录、变量/轨迹清单、既有32行观测指标只读引用；入口reports/LEADERSHIP_TECHNICAL_FEASIBILITY_BRIEF_V1.md。后续优先小规模因果输出校正并平行求官方高度登记，DART部署排后；不自动执行。
- 状态：科学训练False、外部高度未验证、真实轨道BLOCKED、A14历史工程PARTIAL不变。Git同步以本轮实际提交及远端逐字核验为准，认证不成功不追认。


## 2026-11-16：严格因果密度校正首轮v1
- 范围：CPU输出校正、观测算子验证、高度有界官方审查；无原始观测下载、TIE/DART/GPU/轨道。v9本地3c394fc...完整保留；用户记录的v9 SHA有笔误，以实际HEAD为准。远端仍b2c8752...且为本地祖先，正常推送一次因旧VSCode socket认证失败，未强推/覆盖，继续本地实验。
- 协议：v9局地核为待最终冻结候选，本轮用户明确4.1/4.2常数中位数；曾发澄清，按当前明确公式和半开窗口冻结。B14主背景不由未来表现选择，A7/B7对照，A14工程PARTIAL仅敏感性。过去A[03,06)360点，各背景独立b；C未来不拟合，B未读；未来[06,07)/[06,09)/[06,12)，无衰减/拟合高度/调参。
- 输入/算子：复用0301 CDF、hourly TIE及独立Map-A适配。4背景10小时帧、29ilev×36×72，7200真实查询全部有效；逐点时空/8邻列/垂直层及权重存query_trace_local.jsonl，原NetCDF/source/GPI/input历史SHA核验。未在v9保护表找到旧aligned NPZ的历史SHA，因此只冻结当前辅助身份，主实验重查原NetCDF。
- 验证：52 CPU测试通过（14+18+8+6+6），9真实CDF探针、24真实8列重建探针通过；独立显式扫描原DEN/ZG填值/非有限/正性，0无效。未来A毒化20数量级不改变b；C/B禁止拟合；raw/corrected同ID。原数据及统计不改。
- 结果：B14 b0.1261252775057784、exp(b)1.1344242772252575。A未来1/3/6h RMSE改善43.977936/41.790363/39.639338%；C40.383928/39.631699/38.748437%。6h relativeRMS A19.152622→14.618712%、C19.694606→15.015780%；A206/720、C200/720点恶化，低纬略过校正，Pearson缩放不变。累计RMSE收益略减，相对RMS收益非单调；不拟合衰减率或作IID显著性。全案例/区域/分析期和不重叠时段指标保留。
- 异常保留：测试入口缺src PYTHONPATH；首查询前旧NPZ SHA列表KeyError；第二次通用监督将NetCDF warning回显np.nan误报fatal。两次未校正；第三次只把Python warnings原样存结构化文件，监督/物理门槛不改，数据不补0。CPU失败/脚本快照/事件日志保留；非模型积分重试。
- 实测资源：计量核心CPU任务含失败尝试合计26.310秒（不冒称交互文件操作或自然等待总墙钟），查询监督10.928秒、估计绘图监督6.143秒、峰值采样树RSS306.508MiB，目录约20.877MiB；600秒/4GiB/150MiB预算未扩张。6图已生成，图6视觉检查通过，52测试及独立核验日志/完整命令在新run目录。
- 高度：重读NCAR2016 grid/altitude及VirES官方定义，仍无外部零面等价证明；复用已有咨询草稿，未发邮件。保持EXTERNAL_DATUM_UNVERIFIED。
- 交付：reports/CAUSAL_DENSITY_CORRECTION_PILOT_V1.md、reports/HEIGHT_DATUM_OFFICIAL_EVIDENCE_UPDATE_V1.md、docs/CAUSAL_DENSITY_CORRECTION_NEXT_DECISION_V1.md；新模块/测试/查询与评价脚本、残差/系数/指标/覆盖/资源/SHA/6图。状态PILOT_COMPLETE不等于科学PASS；优先新cutoff/日期复现+高度登记，DART和真实轨道均不准入，科学训练False、A14PARTIAL不改。


## 2026-11-16：跨年份严格因果密度校正v11
- 授权范围：仅CPU复用2021 A与TIE四组，固定2022 B14系数Transfer、2021过去3h Adaptive，不增加模型复杂度，无新观测下载/TIE/GPU/DART/轨道。起始本地远端均c469f9c...，未重复推送，保护历史未跟踪同步日志。
- 预注册：B14主、A7/B7对照、A14敏感性；2021[03,06)360与未来[06,07)/[06,09)/[06,12)120/360/720及不重叠时间窗。仅B14 Transfer，精确b2022 .1261252775057784。所有Adaptive只各自过去A残差中位数，参数先冻结再未来评价；未来毒化不变，B/C未读。
- 输入：2021CDF SHA/UTC/单位/flag0共2880检查；inputs.json的8原NetCDF卷SHA与历史审计匹配，DEN/ZG ilev29及g/cm3×1000/cm×.01不改。四组真实退出0和4NORMAL EXIT、工程PASS；2021 A14仍仅敏感性，与2022历史PARTIAL分别保留。全状态O1/O2/N2科学失败不解除。
- 复用：原hourly/provider、Map-A、v10标量应用、quality/metric_row/strata；新日期显式evaluation.cross_year_correction模块不改变旧2022入口。4320真实查询全有效、10小时帧；8列/层/权重完整本地记录，所有填值/非有限/非正扫描通过。48CPU测试通过，1080CDF数据独立精确匹配、12插值探针、54指标行物理公式独立复算通过。
- 结果：B14 b2021 .09399076703699727、乘数1.0985496030025081。1/3/6h Adaptive绝对RMSE下降27.6119/20.4714/20.4004%，Transfer34.7921/24.9096/25.9526%；但相对RMS全部累计窗口恶化。6h Raw/Adaptive/Transfer relativeRMS24.0041/25.0208/26.2255%，relativeP9541.0294/54.9278/59.9872%，logRMS .248409/.224725/.225218，Pearson缩放不变。A7/B7/A14亦RMSE改善而相对RMS恶化。
- 结构：2021低纬有符号relativeBias .4502→10.3495% Adaptive/13.9532% Transfer，过校正重复；低纬及430—440km相对RMS变差，中高纬改善。6h Adaptive470改善250恶化，Transfer455改善265恶化。7—9h相对误差恶化、9—12h改善，不拟合衰减或作IID显著性；不把两年差异归因单一太阳活动。
- 实测：监督任务正常exit0/PASS 14.143秒，核心任务含预检/核验/测试墙钟合计19.135秒（零散文件检查不逐项计时，不冒称自然墙钟），峰值采样树RSS326.027MiB，报告前目录12.902MiB。无失败重试，600秒/4GiB/150MiB未扩大。7图已生成，图5视觉检查通过。
- 高度：仅复核官方grid页仍April2016，无新零面定义/维护者回复，不重复历史搜索，不发邮件；引用v10高度报告。EXTERNAL_DATUM_UNVERIFIED、RestartFAIL、DART未准入、真实轨道BLOCKED和科学训练False保持。
- 交付：reports/CROSS_YEAR_CAUSAL_DENSITY_VALIDATION_V1.md、docs/CROSS_YEAR_CAUSAL_DENSITY_NEXT_DECISION_V1.md及新run协议/输入/系数/区域/点级/资源/命令/SHA/7图。结论绝对RMSE部分跨年收益复现，但全指标稳定收益未成立；下一轮仅建议联合评价目标和预注册新截点/日期，不自动运行。原始观测、完整匹配和逐点查询只本地；Git最终SHA及同步结果以实际核验记录为准。


## 2026-11-16：晚时段因果密度校正与双向跨年迁移v12
- 范围：仅CPU，Raw/Adaptive18/Stale06/CrossYearTransfer18；不改中位数，不新增局地/高度/衰减拟合，不读B/C，不下载观测/TIE/GPU/DART/轨道。起始本地远端c7c401b...一致，无重复旧实验，历史未跟踪日志保留。
- 门禁：两年B14主、A7/B7控制，六组输入/source/GPI/原CDF-NetCDF SHA与退出0/4NORMAL EXIT审计通过，15—次日00十帧连续且支持23:59:30。A14两年排除，2021工程PASS仅敏感性及2022PARTIAL不改。DEN/ZG ilev29、g/cm3×1000/cm×.01不改，实际原始帧显式填值/非有限/DEN非正0。6480真实查询全有效；完整8列/层/权重诊断只本地。
- 冻结：各年[15,18)360过去A点，未来[18,19)/[18,21)/[18,24)120/360/720，非重叠三块；所有六本地参数及双向应用系数在未来指标前保存，毒化不变。2022→2021是回溯迁移，不称2021时已可用的业务因果预报。
- 结果：B14 b18 2021 .11749836810129466、乘数1.1246797945787346；2022 .12331192397950375、乘数1.131237225937738。旧06值 .0939907670/.1261252775原样使用。2021首小时三修正均恶化，两年其余累计RMSE有改善但所有累计relativeRMS恶化。6h Adaptive RMSE改善26.636%/12.385%，relativeRMS恶化9.296%/37.300%，低纬Bias -2.356→9.818% / .577→13.776%，2022中高纬同样变差。未来四旗标联合0/30，无少样本N/A伪通过。
- 分解：预注册未来观测五分位仅诊断；SSE/MSE贡献/占比、relative平方量、Bias/logRMS完整。2021Q5贡献79.32%净绝对改善，2022Q5 193.14%（其他箱抵消），Q1相对损失明显。带符号贡献不是概率；权重恒等式逐窗检验。纬×高N<30 N/A，高度是外部椭球高统计分层，非登记或因果证明。
- 验证：53CPU测试，2160CDF直接一致，18真实插值探针，112指标行、80分箱贡献划分、70联合判定独立复核；正密度/有限全通过。旧原数据与代码/产物SHA保持，无失败重试。9真实图，图5视觉检查通过。
- 资源：监督exit0/PASS 20.462秒；核心预检+监督+核验+5套测试已计量合计30.981秒，峰值采样RSS328.352MiB，报告前目录19.823MiB；交互小文件操作不逐项计时，不冒称对话自然墙钟/连续RSS峰值，600秒/4GiB/150MiB未扩张。
- 高度：复用v10官方证据更新，无新定义/维护者回复，不重复历史搜索或发邮件。EXTERNAL_DATUM_UNVERIFIED、RestartFAIL、DART未准入、训练False、真实轨道BLOCKED保持。
- 交付：reports/CAUSAL_DENSITY_LATE_DAY_VALIDATION_V1.md、docs/CAUSAL_DENSITY_LATE_DAY_NEXT_DECISION_V1.md、协议/来源/系数/指标/区域/密度箱/逐点/时间块/联合/资源/SHA/命令/9图。研究状态COMPLETE非科学PASS；有局地单因素假设依据，尚未证实局地有效，下一轮另授权，不自动执行。只公开轻量派生结果，原始和完整查询/匹配本地；Git结果以实际逐字HEAD核验为准。


## 2026-11-16：v13纬度分区独立日期数据准入审计（BLOCKED）
- 起始本地/远端main逐字一致b3e4fc1a31dbc5a6c674be8915e3dd356ce74bbc，未重复推送旧成果；AGENTS/STATUS/WORKLOG与v10/v11/v12报告/v12决策实际读取。旧同步未跟踪日志不动。
- 按本轮2.2先查本地观测：97487个工作区文件无2021/2022-03-23 A0301目标ZIP/CDF/HDR；独立rg --files --hidden --no-ignore全根扫描也0匹配。两旧listing.json SHA cc3cb2ec...与各自HTTP200下载凭证一致，准确列示20210323...0301.ZIP 140271字节、20220323...0301.ZIP139397字节，官方路径及原凭证保存。只使用缓存，不声称当前服务器可访问。
- 数据缺口：两日实际CDF未取得，CDF SHA/UTC覆盖/2880记录/30秒/单位/flag/经纬高均NOT_VERIFIED_NO_CDF，不照搬3月24日有效率。禁止下载严格执行，原始新增0字节；不改日期，不用2023替代。
- 停止边界：CAUSAL_DENSITY_LATITUDE=BLOCKED_MISSING_HOLDOUT_OBSERVATION；未进入阶段2，无frozen_protocol/参数/拟合/未来指标/科研图。原模型目标日15—24Z、次日00/8列沿轨验收未运行，不根据旧03-24报告写PASS。3月23日Stale06也尚未拟合，不借03-24系数。
- 交付：scripts/audit_latitude_holdout_v1.py（仅本地审计、无网络/模型/拟合入口），新run preflight/candidate_holdout_audit/source_manifest/data_acquisition_request/resource/commands/独立复核/SHA；reports/CAUSAL_DENSITY_LATITUDE_VALIDATION_V1.md明确未运行，docs/CAUSAL_DENSITY_LATITUDE_NEXT_DECISION_V1.md只申请数据。
- 实测：本地审计2.310秒，单进程rusage峰值27.238MiB，资源限制未扩张；小交互/Git操作不逐项计时。独立核验2日期、缓存SHA和279668字节合计、无替代/无阶段2输出通过。未实施数值算法，故不虚构局地数值测试/系数或联合通过数。
- 下一步：等待用户授权仅取得两日A ZIP与必要小元数据（缓存合计约0.267MiB，建议下载上限1MiB、安全解压2MiB；实际版本/大小变化即停），验证SHA/CRC/CDF再做模型门禁，之后才能冻结和执行既定纬区方法。请求不是授权，本轮不执行。
- 状态：科学训练False、EXTERNAL_DATUM_UNVERIFIED、RestartFAIL、DART未准入、真实轨道BLOCKED、2021A14工程PASS仅敏感性/2022A14PARTIAL保持。v10—v12原代码/数据/结果不覆盖，按安全规则只提交轻量审计/文档；最终Git以实际HEAD核验记录为准。


## 2026-11-16：v13-A独立日期获取及目标模型覆盖预检
- 授权范围：仅两份03-23 A0301 ZIP下载≤1MiB、解压≤2MiB、CDF/模型覆盖；无拟合/未来误差/联合评价、TIE/DART/GPU/轨道/训练。起始本地/远端477c6a8...一致；旧experiments/causal_density_latitude_v1全目录SHA保留，不改历史BLOCKED审计。
- 下载：复用旧缓存精确URL/大小；HTTPS证书+主机、25秒超时、HTTP200/Content-Length/最终官方host、流式计数/ZIP头、独占临时文件与原子不覆盖发布。2021 140271字节SHA74008af3...，2022 139397字节SHA8c7bb8e3...；实际2请求合计279668字节，0元数据新下载/0重试。HAPI原文件SHA17ccced1...与已提交官方合同一致。
- 归档：ZIP各恰好CDF+HDR，testzip/成员CRC/安全路径/无符号链接重复通过，解压合计388878字节；CDF各191682、HDR各2757。CRC详细见download_manifest/CDF_contracts，原件仅data/raw/causal_density_latitude_v1且Git忽略。
- 质量：0301 TITLE/HDR身份、CDF_EPOCH/UTC00至23:59:30、2880条严格30秒、density瞬时kg/m3/经纬deg/高度m独立核验。两日flag0各2880，flag1/未知/无效密度/无效坐标0，最终各2880。过去[15,18)低/中/高2021 123/122/115，2022 119/117/124；仅计数、没有b。
- 模型：原source/GPI/input/NetCDF历史SHA及退出0/4NORMAL EXIT核验，两年B14/A7/B7目标03-23 15—03-24 00真实10帧，DEN/ZG ilev29/单位/填值/有限正性/ZG严格单调通过。6480质量有效Map-A查询全成功，全部八列、无外推；支持末23:59:30。B14最小模型顶高余量33.667/94.944km不是正式高度误差界。
- 异常真实保留：两ZIP完整后首次worker因把HDR CRC误等同ZIP/zlib CRC而退出1。独立GNU cksum与Python POSIX(含长度)验证HDR2091013208/1035431957，ZIP成员CRC d2325e04/c73622a7单独通过。无下载或解压重试，后续verify-local只读既有SHA原件。该进程实际rc0，却因末尾NO FIT OR ERROR METRICS触发通用TIE日志ERROR误报；其qualificationFAIL/日志保留不改。改未来措辞，最终独立受监督审计rc0/PASS，不重新查询模型、不改原件或质量阈值。
- 测试：52当前CPU项通过（12传输/安全/CRC、14质量、8hourly、18native），初版11项另留。独立5760CDF、6480查询缓存及18原列重建探针通过，CRC/SHA/HTTP/样本计数再次核验，无科学误差指标。
- 资源：已计量核心含失败/误报监督和最终审计/独立核验/全部测试合计25.973秒，峰值采样RSS296.570MiB，报告前审计目录17.269MiB；准备与交互文件操作不逐项计时，不冒称对话墙钟/连续RSS峰值。网络/解压/600秒/4GiB/150MiB均未扩张。
- 交付：reports/CAUSAL_DENSITY_LATITUDE_ACQUISITION_V1.md，docs/CAUSAL_DENSITY_LATITUDE_ACQUISITION_NEXT_DECISION_V1.md，protocol/download/CDF合同/质量/样本计数/model coverage/资源/原始异常/独立审计/命令/SHA。状态获取COMPLETE，纬度任务READY_FOR_V13_PROTOCOL_FREEZE；算法未执行，等待下一轮，不自动算Stale06/局地b或任何未来误差。科学训练False、EXTERNAL_DATUM_UNVERIFIED、RestartFAIL、DART未准入、真实轨道BLOCKED与两年A14资格保持。Git仅轻量审计，实际同步以远端HEAD独立核验为准。


## 2026-11-16 — v13-B 纬度分区因果密度校正

目标：仅改变空间代表性，03-23独立观测日期，B14主/A7B7控制，A14排除。根目录realpath已核验；起始本地/远端main=dcff26fca4f637d6c7bda693a1ef0319e6ba59b9，无覆盖旧目录。
实际：重验两CDF与六原卷/配置/驱动SHA；B14同日[03,06)各360/360四帧八列、晚间六背景各1080/1080十帧，共7200有效查询，无外推或填充值；协议SHA bb1346ddbb0bae33fb8678a0b5341d804b627612999fd94e113a7c23ca90941c。所有26系数先冻结再未来毒化和评分，Stale不借03-24。三纬区历史N2021=123/122/115，2022=119/117/124。
环境/命令：source scripts/activate_orbit.sh；unittest新14+旧51=65项；prepare_causal_density_latitude_v1.py→launch_causal_density_latitude_v1.py→verify_causal_density_latitude_v1.py。入口有已存在目录/一次性标记拒绝重复，未运行GPU/TIE/DART/轨道或下载。完整命令见experiments/causal_density_latitude_correction_v1/commands.json。
结果：B14局地1/3/6h绝对RMSE均下降，但relative RMS仅2021首小时下降；联合0/6、控制局地0/12。2021六小时Raw/Global/Latitude相对RMS20.795/23.426/28.354%，2022为22.197/28.189/26.319%。低纬Bias2021从+1.450%变+24.661%，2022从−1.913%变+1.627%；未形成一致收益。B14局地四旗标计11/24（6+1+0+4），全部局地尾部未通过。42项主要未来联合评价中仅2021 B14 Stale首小时通过，不是新方法成功。
验证：独立排序中位数/exp/历史N和SHA/560指标/98联合行，rtol1e-13 atol0；未来毒化不影响系数；205保护文件不变，8PNG。核验器首试误读缓存latitude为lat发生KeyError，仅修正核验脚本后复核成功，失败日志与成功日志均保留，正式拟合评价未重跑。
资源：预检3.425s，正式监督15.440s/exit0/PASS，worker14.366s/峰RSS318.047MiB，独立核验4.075s；采样树317.379MiB不是连续最大值。CPU计算阶段远低600s，输出约21MiB且<150MiB；编辑/交互不虚构连续采样。详见resource_audit.json。
文件：src/evaluation/causal_density_latitude.py，prepare/run/verify/launch/finalize入口，tests/test_causal_density_latitude.py，新实验CSV/JSON/8图；reports/CAUSAL_DENSITY_LATITUDE_CORRECTION_V1.md和下一阶段决策。完整逐点原始值/查询轨迹只保存在_local缓存，不入库。
状态：COMPLETE仅工程执行，科学训练False/高度未登记/RestartFAIL/DART未准入/真实轨道BLOCKED不变，2021A14工程PASS仅历史敏感性、2022A14PARTIAL保持。下一步建议先闭合高度与只读历史代表性诊断，不自动新校正/同化；完成后停止。Git按安全规则逐文件白名单、远端复核再正常推送，最终SHA与同步结果由本轮本地sync审计及最终答复记录。


## 2026-11-16 — TIE-GCM ZG外部高度登记咨询准备V2

目标：只复核证据并形成可发送英文咨询/回复验收，不进行新物理实验。起始realpath=/workspace/data/20261016，本地/远端main=30671bd15d2712361e77d230cd7162349925809b，无并发提交；旧未跟踪同步日志保留不入库。
读取：AGENTS/STATUS/WORKLOG及九项指定历史资料；实际cons/lbc/addiag/getapex/apex覆盖层/Make.env与编译SHA、2021/2022 B14 input/log/preflight及v13-B原卷元数据。旧草稿和所有正式/临时接口均保护。
方法：学习高度链→有限行段摘录→实际运行配置追溯→官方证据矩阵→四组英文咨询→预注册回复验收。calczg有效半径与apex椭球分开，ZG底层=Z底层=z_lbc而非已知现代椭球零面；实际DEN/ZG均ilev(g/cm3/cm)，lev=ilev+.25。两B14 ibgrddata0/迁移GSWM1,1/非迁移0,0，默认zbound约96.372290km；实际二进制/apexSHA与历史启动一致。作者2023配置不由此推定。
官方有界查阅：NCAR grid、manual index、contact和VirES HAPI网页成功；ESA Handbook产品页406不可读，未绕过/重试或下载新数据。旧PDF/HAPI缓存SHA核实。Contact官方2016文档列示tgcmgroup渠道，当前投递/负责人仍未验证；无消息/表单/订阅操作。
产物：experiments/tiegcm_zg_external_registration_v2/的protocol、source inventory、model manifest、7问证据/7类回复矩阵、源码及回显摘录、SHA/资源/命令/两项验证；docs/TIEGCM_ZG_EXTERNAL_REGISTRATION_REQUEST_V2.md（复用旧稿，未发送）；reports/TIEGCM_ZG_EXTERNAL_REGISTRATION_PACKAGE_V2.md。完整原始NetCDF/CDF不上传，host/logname私有属性不公开。
实际命令：source scripts/activate_orbit.sh；python scripts/prepare_zg_registration_package_v2.py；python scripts/verify_zg_registration_package_v2.py（日志logs/zg_registration_v2_verification.log）；未重做大规模场或沿轨审计。静态溯源/元数据断言通过，独立验证88受保护文件逐字SHA不变；7问题=5部分/2未验证、0完整闭合；7类回复都不自动放行。
资源：准备墙钟1.617804s/CPU1.583448s/进程峰RSS794.992MiB；独立检查0.995463s/CPU0.973781s/峰18.285MiB，受测CPU合计2.557229s。浏览/Git/编辑不冒充连续进程监控，原始新数据0、模型/GPU/DART/轨道/训练/查询/拟合0，公开成果远低150MiB。
结果/问题：仍未证实整个模型地理纬度的外部定义、ZG/zbound零面与椭球关系、官方产品专用严格转换或总误差界。CONTACT为官方旧文档渠道已核实而当前可投递未核实；无维护者回复。EXTERNAL_DATUM_UNVERIFIED/科学训练False/RestartFAIL/DART未准入/真实轨道BLOCKED/A14历史资格均保持。
下一步：用户补姓名单位并确认收件渠道后决定发送；任何实际回复先核版本、独立数学、坐标样例、误差预算、共同沿轨域五项，再另授权审查接口。任务完成停止，不进入代表性诊断/v14/DART。Git采用逐文件白名单及远端再核对，不强推；最终SHA/同步结果记录于本轮ignored sync本地审计与最终答复。


## 2026-11-16 — ZG外部登记咨询包V2.1：渠道校正与外部附件脱敏

目标：仅核实指定两官方联系页，保持技术问题不变，制作可对外分享副本。根目录/realpath正确；初始本地远端main均915347f916e8080cebc5f707ac80622d12db918e；旧未跟踪同步记录保留。V2邮件/报告/全目录SHA冻结保护，不修改原manifest。
官方结果：Contact网页工具与直接GET200（5419字节，SHA7f914849...），显示tgcmgroup@ucar.edu，字面锚点http://mailman.ucar.edu/mailman/listinfo/tgcmgroup仅记录未访问。用户指定HTTPS Mailman页两种读取均404，未重试其他域名/协议、未提交表单。用户提供的发帖地址tgcmgroup@mailman.ucar.edu与管理员批准要求明确标USER_SUPPLIED_PENDING_OFFICIAL_REVALIDATION；当前subscriber-only/closed-list政策未验证，moderated不等于封闭列表。
实现：scripts/prepare_zg_registration_v2_1.py白名单生成四份英文external_share附件，不复制原manifest。新V2.1 To按用户要求填写，前提为人工复核当前渠道、成功订阅/管理员批准；技术正文与V2逐字不变，个人信息均占位。无消息/订阅/表单/外部联系。
验证：scripts/verify_zg_registration_v2_1.py独立全文/递归JSON/CSV字段扫描，新附件/邮件0问题；tests/test_zg_external_share_redaction.py15项全通过。实际hostname/账号值只在内存检测不输出；禁内部路径/敏感字段/原始模型或观测文件名/非批准邮箱/凭据模式/额外日志。V2原件SHA和更早文档/接口SHA保持；出口commit/sourceSHA/apexSHA/日历/单位/数值独立比对通过。
命令环境：source scripts/activate_orbit.sh；python scripts/prepare_zg_registration_v2_1.py；python -m unittest discover -s tests -p test_zg_external_share_redaction.py -v；python scripts/verify_zg_registration_v2_1.py。两种官方读取失败/成功的实际记录、规则、SHA及资源均存新目录；_local页面/同步记录不公开。
资源：四外部附件13001字节，受测三进程CPU约0.01979s、测试主体0.004s，峰进程自报794.992MiB；页面等待单列，不冒充全程连续监控。新观测0、模型/GPU/DART/轨道/训练0。
结论：附件SANITIZED_ATTACHMENTS_READY；整体TIEGCM_ZG_EXTERNAL_REGISTRATION_V2_1=ATTACHMENTS_SANITIZED_CONTACT_ROUTE_UNVERIFIED，不把当前404渠道认定已验证，manual_sending_ready=False。外部高度未验证/科学训练False/RestartFAIL/DART未准入/真实轨道BLOCKED及A14身份不变。下一步用户补渠道证据、确认审批并填占位符后决定人工发送，未批准前不宣称可立即投递；完成停止，无v14/历史代表性/DART。Git逐文件白名单、远端复核、正常推送，最终精确SHA在本地ignored同步审计及最终汇报。


## 2026-11-18 — 历史残差代表性与坐标数值一致性诊断 V1

目标/范围：OBSERVATION_CONSTRAINED_PHYSICS_FIRST，4固定日期(2021/2022-03-23/24)×06/18Z，B14主/A7B7控制，A14排除。开始根目录/realpath和main/远端=5b4d1be17841040fd7a29ff4eafae3bba6d784a2核实，读全部指定资料和已有模块。冻结协议SHA dfdeb2fe5354dbcd7d1652bd233e2ad9951182a3600a0b99b83eab84009e4077，先于未来分布与坐标试验。
数据：四原CDF SHA/flag0/UTC30s/GRS80/密度正值通过，六背景12卷原SHA/ilevDEN(g/cm3)/ZG(cm)及工程记录通过。v10缓存格式不同（无source_manifest）已按它原始SHA清单处理；仅复用A值，不读取C/B/A14值参与分析。20160旧配对值复用，03-23早窗5760必要八列查询重建全有效，无外推。203受保护旧文件/参数/接口不改。
学习/实现/运行：新增residual_representativeness模块、prepare/run/verify/launch/finalize脚本及12基础测试。source scripts/activate_orbit.sh；首次unittest缺PYTHONPATH导入失败，日志保留，设PYTHONPATH="$PWD/src:$PWD"后12通过，源码和协议无变化；既有临时坐标14/小时8/联合11通过，合计45不同测试。唯一CPU监督运行python scripts/launch_residual_representativeness_v1.py，真实exit0/PASS。服务器随后在整理阶段重启；恢复先检查run_result/退出证据/文件，不再启动诊断。
结果：384分布统计、288中位数差、区域与覆盖/固定1h块，3744贡献行、596坐标行；126历史指标/54旧四旗标逐项核验不变。新03-23早窗无冻结校正结果，仅Raw统计；未来中位数不产生预测，无新拟合。B14全域Δb范围−.133064至+.120258，3/24符号翻转；2021-03-23 18Z全域中位数.088227/.086280近似稳定，但旧Global relativeRMS仍恶化12.649%。低纬历史代表性与估计目标不一致均有实测依据，非唯一物理因果归因。
贡献：两年03-23晚窗Q5驱动大部分绝对净收益，Q1/Q2驱动相对损失；纬度法2021最差5%点全部低纬/低密度，2022最差5%全低密度而非低纬。保留全分箱/纬度/时间块，未删除不利点或普通IID显著性。
坐标：预冻结独立显式椭球+Astropy/ERFA数值容差XYZ/高1e−5m、角5e−10deg，596行均通过；198解析/100固定卫星位置、原向量本地保留。往返XYZ最大2.945e−9m，库坐标独立正算最大2.013e−6m；同一卫星XYZ的GRS/WGS高度差最大.104568mm、大地地心纬差最大.180224deg。数值自洽不能解决ZG零面或模型纬度外部定义。
资源：唯一监督30.827680s，worker29.822154s/CPU33.409526s/峰RSS330.895MiB，采样树峰约329.656MiB；独立8.590895s已含worker，不能重复相加。预检3.557768s，输出约19MiB；计算远低600s/4GiB/公开150MiB；交互编辑/Git/服务器暂停不冒充连续采样。原始新下载/模型/GPU/DART/轨道/训练/新校正/高度拟合/外部联系均0。
文件：新experiments/thermosphere_residual_representativeness_v1/派生CSV/JSON及8PNG；报告reports/THERMOSPHERE_RESIDUAL_REPRESENTATIVENESS_V1.md；决策docs/THERMOSPHERE_RESIDUAL_REPRESENTATIVENESS_NEXT_DECISION_V1.md；实际命令/错误/资源/SHA均保存。完整配对、查询和原始XYZ_local仅本地，不上传。
状态：COMPLETE仅诊断；SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED和A14历史身份不变。下一步建议另授权新增独立日期覆盖、同算法同指标复现，先核模型有效域/预热和观测资产，不自动更换日期或积分；本轮完成停止，不新校正/AI/DART/轨道。按安全白名单正常提交/推送并独立核远端，最终SHA和同步结果在本地ignored审计及最终答复记录。


## 2026-11-18 V14-A 新日期复现及扩展计划

NEW_DATE_VALIDATION=COMPLETE；MULTIDATE_EXPANSION_PLAN=COMPLETE。2021-03-25指定ZIP实际下载140187bytes，2880条质量有效；三背景25帧及6480/6480八列查询通过。37测试及独立复核通过，旧2979文件SHA不变。唯一监督任务38.466秒、CPU23.902秒、峰值331.223MiB。B14联合1/12，仅Latitude18首小时PASS；A7为2/12、B7为1/12，3/6小时局地方法仍FAIL。2022完整新日缺24小时帧，不能未经验证Restart续算。报告reports/CAUSAL_DENSITY_NEW_DATE_VALIDATION_V1.md；计划docs/THERMOSPHERE_MULTIDATE_DATA_EXPANSION_PLAN_V1.md。命令与资源见新实验目录。本轮未启动任何积分/GPU/DART/轨道，不自动进入下一轮；既有科学/高度/Restart门禁不变。


## 2026-11-18 V14-B：2022 Mar25正式运行准入准备

TIEGCM_2022_MAR25=RUN_READY_NOT_LAUNCHED。真实模型启动0、密度拟合/评价0。仅下载指定Swarm A0301ZIP139665bytes，2880条UTC30秒、flag0/质量有效2880，CRC/SHA通过。复用六份GFZ原始响应，扩展GPI22天/176桶/102天Fobs，21共同日逐元素一致、共同分钟差0，24481分钟边界通过。保留旧smax完整34状态、二进制/apex/GSWM及物理设置；独立新input只变STOP/SECSTOP/两输出卷列表/GPI路径，17天24480步，18primary/408secondary。MPI4 Python探针和监督终止清理通过；50CPU测试及独立复核通过，2372旧文件和全部旧B14原卷SHA不变。准备监督26.135秒，workerCPU8.852秒、RSS90.254MiB。

入口：experiments/tiegcm_2022_mar25_preparation_v1/launch_protocol.json；报告reports/TIEGCM_2022_MAR25_RUN_PREPARATION_V1.md；决策docs/TIEGCM_2022_MAR25_EXECUTION_DECISION_V1.md；实际input/GPI仅本地，公共配置脱敏。后续拟4800s/16GiB/5GiB/MPI4OMP1、一次不重试，须新授权；本轮不启动首小时/17天积分。新目标日八列覆盖尚待真实模型输出后验，不提前声称通过。科学训练False/外部高度未验证/RestartFAIL/DART未准入/真实轨道BLOCKED/A14历史身份全部保持。执行结束停止，不自动进入正式运行或评价。


## 2026-11-18：2022 Mar25执行机制复审与自动工程验收

TIEGCM_2022_MAR25_EXECUTION_REVIEW=STATIC_AND_CPU_TESTED_READY_FOR_EXPLICIT_AUTHORIZATION；ACTUAL_MODEL_RUN=NOT_RUN。起始本地远端cd4fe5eb2818194a62e66f3a85cf4b585b57db18。发现旧input已在run目录而supervise要求空目录的真实冲突、并发exists竞态、入口代码更新与冻结manifest冲突，以及仅MPI父退出0可能误判的问题。保留旧准备input/GPI/科学协议/报告，唯一旧源码修改为execute_tiegcm_2022_mar25_v1.py薄入口；execution_overlay钉住旧/新入口SHA并只允许此项运维替代。新工作目录atomic mkdir预约，supervisor原input_files暂存同字节，无重试。

新增四rank直接wait回执/SID/实际模型退出码；微型普通C MPI_Init/Finalize握手验证包装器/子进程均在监督session；模型stdout转发保留原致命日志/进展监控。新增只读工程验收：真实MPI父+四rank退出、24480进度和暖态iter、18主/408小时次记录及日历、DEN/ZG ilev/单位/填值、原GPI实际驱动、输出SHA、全部合格Swarm A点原Map-A八列无外推查询；全部PASS入口才成功返回。实际五项验收当前均NOT_RUN；原模型/数据无写入、新TIE/GPU/DART/轨道/真实拟合评分/下载均0。

60项最终不同CPU测试通过（执行22/冻结流程5/纬度14/小时8/晚间11），保留早期MPI abort缺peer回执和空fixture协议测试错误日志，未伪装为实际积分成功。只读旧首primary和一个暖态小时DEN/ZG样本；未重做整套原始CDF/GPI或长历史模型检查。2402受保护历史文件不变（仅上面明确旧入口修改例外）。命令、测试及资源分项见experiments/tiegcm_2022_mar25_execution_review_v1/。

报告reports/TIEGCM_2022_MAR25_EXECUTION_REVIEW_V1.md；清单docs/TIEGCM_2022_MAR25_POSTRUN_CHECKLIST_V1.md。后续需新授权一次MPI4OMP1、模型4800秒目标/16GiB/5GiB/余盘20GiB，零重试；单独自动只读验收另申请600秒/4GiB，非OS严格隔离，SIGKILL/断电可能UNKNOWN。CPU模拟通过不是Fortran物理积分或科学精度证明。科学训练False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DART未准入/REAL_ORBITBLOCKED/A14历史身份不变。本轮完成停止，不自动积分、评价或训练。


## 2026-11-19 V16：2022 Mar25唯一17天积分已完成，自动验收链未闭合

TIEGCM_2022_MAR25=ENGINEERING_FAIL；ACTUAL_MODEL_RUN=COMPLETED；AUTOMATED_ENGINEERING_ACCEPTANCE=FAIL_INCOMPLETE；INDEPENDENT_TARGET_DATA_AND_COVERAGE_CHECK=PASS。模型真实运行于2026-11-18 09:03:27—09:46:46 UTC，跨日继续时先读取同一任务结束状态，未重新启动。run_id=094fcac3949c4e2e981d3baac1a5d8bf，唯一MPI4OMP1冷启动24480步，父及四rank均退出0，9950次监督采样/缺口0。18 primary/408小时secondary，35卷，03-26 00边界真实存在；所有新输出SHA和目标日25帧DEN/ZG独立检查完成，2880/2880合格Swarm A点独立八列23040列查询通过，无外推、失败0。408条实际GPI驱动2040比较最大差5.68434e-14，未放宽1e-10。

模型墙钟2599.228584秒=43.320476分钟；采样树峰RSS0.94620GiB，NetCDF3581251512bytes=3.33530GiB，全模型目录约3.344GiB，最低余盘1259.92GiB，未资源超限。主只读自动验收在9.82893秒因fatal_log_pattern被SIGTERM(-15)，未生成acceptance.json；确切匹配为missing_value转换告警附带源码中的np.nan，不是已证实数组NaN。正式入口最终退出1，不能把MPI0当整链PASS。独立检查5.931秒/156.93MiB、驱动专项0.419秒通过，但不覆盖主失败，总状态ENGINEERING_FAIL保留。

命令：source scripts/activate_tiegcm.sh；python scripts/execute_tiegcm_2022_mar25_v1.py --authorize-17day-run，仅一次。此后只读独立脚本scripts/verify_tiegcm_v16_independent.py及固定驱动标量核验，不重跑主验收、不修改任何冻结代码/输入/GPI/坐标或旧科学结果；保护SHA复核保持。所有预约和原始NetCDF/日志保留本地。报告reports/TIEGCM_2022_MAR25_FORMAL_RUN_V16.md，下一步docs/TIEGCM_V16_POSTRUN_FAILURE_DECISION.md；证据experiments/tiegcm_2022_mar25_formal_run_v1/。

下一轮建议另授权最小告警复现和只读验收日志分类修复/重审，再对现有35卷只读完整验收；不需要新17天积分、不删预约。正式密度误差评价暂BLOCKED，等待工程验收闭合并另授权。科学训练False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DART未准入/REAL_ORBITBLOCKED及A14身份保持，无新校正拟合/误差评分/AI/DART/轨道/数据下载。本轮整理后停止。

V16真实模型/失败验收/独立专项证据完整提交：`e46f92df151ce9b69e366d756c1fd31da0cc85c4`。该提交是结果证据版本；随后提交仅登记此SHA。最终同步HEAD以本轮本地git_sync_local.json和最终答复的独立远端核验为准。


## 2026-11-19 V17：原真实成果保护与只读工程验收闭环

TIEGCM_2022_MAR25_V17=ENGINEERING_PASS；V16_ORIGINAL_ENGINEERING_STATUS=FAIL（旧文件不变）。本轮新模型启动0，35原始NetCDF逐SHA与V16清单一致，原run_id=094fcac3949c4e2e981d3baac1a5d8bf、父/四rank退出0、24480步、原预约及失败日志全部保留；前后2506保护文件SHA不变。原科学协议、GPI、CDF、初态/二进制/物理源码及冻结reader/acceptor/supervisor字节不改。

根因：真实DEN/ZG为float32，missing_value为float64 1e36，不可精确转换，自动掩码可能忽略标记；警告附带源码np.nan被旧词法监控误杀。只新增独立只读Warning provenance channel，对来源SHA/类型/完整文案严格匹配的该告警保留原文和源码上下文于本地journal，控制日志输出结构事件；未知告警、真实NaN/Inf/填值/Traceback/非零/信号/监控异常仍fail-closed。没有全局关闭警告或模型致命规则，没有改掩码科学规则或容差。

35项最终测试通过（18针对性/9验收回归/8小时算子），首轮子进程fixture短ISO时刻错误及修正保留日志。唯一完整只读复验python scripts/launch_tiegcm_v17_readonly.py，原主验收调用1次/独立算法1次/新TIE0，direct wait0、PASS、cleanup/采样无缺口，22.630436秒，采样树峰260.53MiB，自报进程峰269.20MiB，预算600s/4GiB/150MiB内。50条已知告警保留（31/32行各25），不压制数据异常。

全408暖态secondary原生DENGZ合法性正式通过，18 primary/35卷/UTC完整，原生cold echo按原规则；主实际驱动最大差2.84217e-14，独立5.68434e-14，门槛仍1e-10。主和独立均2880/2880 Swarm A成功、失败0、23040八列检查、无外推，未评分误差或拟合真实系数。

报告reports/TIEGCM_2022_MAR25_POSTRUN_ACCEPTANCE_V17.md；下轮docs/TIEGCM_V17_NEXT_DENSITY_VALIDATION_DECISION.md；完整轻量证据experiments/tiegcm_2022_mar25_postrun_acceptance_v17/，原始日志/夹具只本地。现可申请下一轮固定协议2022-03-25真实密度评价，2021-03-25冻结B14只读对照；本轮未评价且整理后停止。属性元数据风险仍须配合严格原生预检，不能推广任意数据默认掩码安全。SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED及A14身份保持。


## 2026-11-19 V18：新2022 Mar25密度评价，独立复核未闭合

TIEGCM_2022_MAR25_DENSITY_VALIDATION_V18=INCONCLUSIVE。唯一一次CPU科学评分已生成，未重试；35模型输出与原CDF/旧参数/原协议SHA不变，2880/2880真实八列查询，历史两窗口各360点，参数先冻结、两个截点独立1e20毒化通过。06Z b=-0.01894281508017137，18Z b=0.12096546690878363，局地低/中/高b=0.13122399131903073/0.13412716979060235/0.11448842140590543。18Z6h Raw/Global/Latitude RMSE=2.247752/1.637721/1.608624×10^-13kg/m³，相对RMS=19.1088/25.1090/25.4166%，主表联合0/12、单项19/48满足；2021冻结联合1/12只读对照，不宣称稳定收益。

33CPU回归通过。独立CDF/25帧/2880点八列复算先行断言通过，但18Z局地历史analysis近零Bias因math.exp与numpy.exp中纬乘数1ULP差使相对差约1.377e-13，超过冻结rtol1e-13/atol0；独立循环中止，联合未独立闭环，不改FAIL为PASS。监督11.810303秒、采样峰346.887MiB、退出1，无模型重启/科学重评分/新参数/容差放宽。故整体INCONCLUSIVE而非完成科学PASS。图表仅整理已存结果并标明复核待闭合；原V17ENGINEERING_PASS与V16历史FAIL不变。

报告reports/TIEGCM_2022_MAR25_DENSITY_VALIDATION_V18.md；决策docs/TIEGCM_V18_NEXT_DECISION.md；独立证据experiments/tiegcm_2022_mar25_density_validation_v18/。下一轮只读闭合算术复核需另授权；SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED全部保持。本轮整理后停止，未TIE/GPU/AI/DART/轨道/下载或外部联系。

V18补充执行记录：prepare预检约5.91秒；33回归（14纬度/11晚间/8小时）通过。唯一launch_density_validation_v18.py的评分子进程在独立复核失败后退出1；未再运行history/score/verify。后续finalize仅整理原CSV/NPZ/绘图，首轮多行报告字符串SyntaxError（0.044秒）修正后10.109秒整理通过，原失败日志保留。字体不支持上标负号的初稿保留本地，正式图用ASCII幂次单位。全部产物约13.18MiB，其中公开约1.94MiB；原始配对数组/观测ID/轨迹/完整日志已检查gitignore排除。此记录不把格式整理成功当作科学评价PASS。


## 2026-11-19 V19：V18既有评分独立数值复核闭环

TIEGCM_2022_MAR25_INDEPENDENT_VERIFICATION_V19=VERIFICATION_CLOSED_PASS。V18原INCONCLUSIVE与旧失败文件不改；新增正式评分/拟合/积分均0。保护4160文件及35NetCDF/CDF/SHA不变。5个历史b及exp诊断通过，冻结乘数重建6组17280点与正式数组逐位一致；168指标行、18非重叠块、112点级计数、42覆盖、20既有联合、336跨年引用全面复核，9051字段检查失败0。future poison历史输入不变性/同日Stale06/共同ID通过，rtol1e-13 atol0不变。

原math.exp与numpy.exp中纬乘数确差1ULP；原主评分再次调用numpy.exp(b)，结果与冻结multiplier逐位同值。按冻结合同复算原Bias=5.453772204284436e-16 kg/m³，与主值绝对差0。2022联合0/12、单项19/48，2021只读联合1/12独立确认；数值PASS不等于方法科学收益PASS。

22项测试（19合成/3序列化与检查点）通过。原只读worker在表格阶段前因numpy.bool_ JSON序列化中断，原result.json与预约/日志保留；仅无损序列化补充后接续从未执行的冻结表格代码，不重跑原完整入口，闭环独立写result_closed.json。监督两段6.246602+10.389655=16.636257秒，峰采样112.750MiB，退出1/0如实保留。原V18本地NPZ/完整ID缺少旧公开哈希的证据边界明确记录，并以原件/历史样本SHA/窗口ID/原生模型交叉核实当前身份，未伪造追溯证明。

报告reports/TIEGCM_2022_MAR25_INDEPENDENT_VERIFICATION_V19.md；决策docs/TIEGCM_V19_NEXT_DECISION.md；证据experiments/tiegcm_2022_mar25_independent_verification_v19/。仅新证据关闭复核；SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED保持。后续独立日期覆盖审查需新任务，本轮停止，无新模型/下载/AI/轨道/外部联系。


## 2026-11-19 V20：独立季节/活动条件验证规划

THERMOSPHERE_INDEPENDENT_DATE_VALIDATION_PLAN_V20=PARTIALLY_READY。确认V19数值闭环，2022累计联合0/12、2021冻结1/12，非方法科学收益PASS。旧2022Mar25缺模型/观测和建议重跑17天已过时，V16—V19身份纳入新6日期已用覆盖矩阵，旧计划不改。六个夏秋冬候选均无目标模型场；Swarm0301仅缓存目录确认，实际CDF均未取得/未验证，未读候选密度。

2021夏季101日Fobs有May09/June16两处-1，168Kp完整但GPI不能生成；2022夏季缺77日Fobs/168Kp。2021秋季101Fobs/168Kp已齐，是优先可执行备选；2022秋季缺101/168。冬季2021/22缺Fobs25/97日，2022Kp缺168。官方目录有junsol/sepeqx/decsol5°smax约16M，但均未取得，不能猜SOURCE_START/34状态；现有mareqx原生2002DOY80合法结构不等于夏冬适用。初态政策待批准，换季节源须显式背景身份，不伪称纯日期因素。

方法/窗口/指标/六日期与Kp操作性分类（全8def桶max<=2安静、>=5增强，其余中间，缺失UNKNOWN）已冻结。太阳指标连续报告；2021Jun21 Kpmax1.333安静，Sep23/Dec21均3.667中间，2022未知；不根据密度选阈值/日期。每次16天23040步预计40.05—40.77分钟、约3.14GiB；两次80.11—81.54分钟/约6.28GiB、顺序RSS预算16GiB，模型每次拟4800秒/5GiB，另分工程/评分/复核授权，不一次跑六组。

下一轮明确建议先授权秋季两份A0301ZIP共279776bytes、2022Fobs101/Kp168及一个官方sepeqx_smax初态（小数据1MiB、初态20MiB，合计21MiB网络cap），只取得并静态验收，不积分/生成GPI/评分。保留夏季高科学价值目标及缺口，不自动切换执行。12CPU测试通过；初次datetime通配符遮蔽已修正，错误日志保留，metadata复跑无物理数值扫描。报告reports/THERMOSPHERE_INDEPENDENT_DATE_VALIDATION_PLAN_V20.md；精确下一任务docs/THERMOSPHERE_V20_NEXT_ACQUISITION_TASK.md和新目录next_acquisition_request_final.json。核心预注册成功但数据/初态身份未闭合，不宣称全方案RUN_READY。旧科学/高度/Restart/DART/真实轨道门禁保持；新下载/积分/GPI/评分/拟合/GPU/DART/轨道均0。本轮停止。


## 2026-11-19 V21：秋季真实数据取得与初态403阻碍

THERMOSPHERE_AUTUMN_DATA_ACQUISITION_V21=DATA_PARTIAL，两年份均DATA_PARTIAL。两份指定Swarm A0301ZIP实际139634/140142bytes，CRC/HDR/CDF独立通过；各2880条UTC30秒flag0有效，异常/未知/无效密度坐标均0，历史各360、未来1/3/6h各120/360/720，各纬区最小31≥30。仅质量计数，未展示未来密度分布或计算残差/误差。2021原GFZ复用；2022Fobs101日3000bytes、defKp168桶5859bytes完整，21+21中心均值独立通过，未生成GPI。两年Fobs=89.7/146.3，81均值86.94814814814815/131.76666666666668sfu，Kpmax3.667/3.333均INTERMEDIATE，活动分组对比N/A。

官方sepeqx_smax精确URL一次请求返回HTTP403（TLS主机名已验证，html声明199bytes），停止该文件，未重试/换源/认证/镜像/自动使用mareqx。无初态原件与SHA，真实SOURCE_START、34状态、版本/网格/数值均NOT_RUN，不能猜测或声称初态损坏。A/B政策仍需用户审定，当前非RUN_READY。

成功保存正文288635bytes，全部实际TCP接收319773bytes、发送9598bytes，保守计额329371bytes含失败403/TLS/HTTP/CONNECT（小数据320272/1MiB，初态9099/20MiB），未宣称IP层抓包额度。ZIP唯一解压388878bytes，含所有验证/读取pass保守解码1944390<2MiB。17项不同测试通过；监督10.543813秒、workerCPU0.799568秒、采样树峰84.453MiB，退出0意味着PARTIAL处理完成而非全包成功。原V20协议SHA与受保护旧文件不变。

报告reports/THERMOSPHERE_AUTUMN_DATA_ACQUISITION_V21.md；决策docs/THERMOSPHERE_V21_SEED_POLICY_NEXT_DECISION.md；原件仅data/raw/thermosphere_autumn_data_acquisition_v21/。下一步先合法取得并审查初态/政策，不重下已通过数据；未生成GPI/改积分配置/启动模型/评分/拟合/AI/DART/轨道/外部联系。SCIENCE_TRAINING_READY=False/EXTERNAL_DATUM_UNVERIFIED/RestartFAIL/DARTNOT_ADMITTED/REAL_ORBITBLOCKED保持。本轮同步后停止。

## 2026-11-19 V22：独立秋季GPI生成与初态路径闭环准备

目标：利用V21已取得原件生成2021/2022秋季GPI，独立复核驱动，保留sepeqx403并调查合法获取，不积分/评分。

环境与命令：项目realpath核对，本地/远端起始d3ead6ebf77e7068fcec9cad60ca5ce3b42caf81；source scripts/activate_orbit.sh，PYTHONPATH=src:scripts；python -m unittest discover -s tests -p test_autumn_gpi_v22.py -v（17项/2.887秒）；python scripts/prepare_autumn_gpi_v22.py由procfs资源监督一次执行，退出0。新模块src/atmosphere/autumn_gpi_validation.py，生成脚本scripts/prepare_autumn_gpi_v22.py，tests/test_autumn_gpi_v22.py；旧生成器、运行插值、初态检查器不改。

实际：先逐文件比V21及V20旧SHA，再独占冻结protocol和每年份input_sources。21日源、101Fobs和168def Kp完整，每份2556bytes NETCDF3_CLASSIC；两年各23041分钟+112边界节点复核，驱动最大差5.684341886080802e-14、中心平均最大差2.842170943040401e-14，保持1e-10/1e-12严格门槛；结构与已实跑春季GPI相同。GPI均GPI_READY，保留源/产物/代码SHA；原GFZ/Swarm和旧协议/参数不变。

问题：初次监督设置因未安装psutil在任何worker启动前失败，改为只读/proc监测不安装依赖。归档元数据初扫遇PyTorch ZIP序列化的tar后缀，记录并按ZIP目录核实，无反序列化/提取/改写。一次GPIworker监督5.414462秒、CPU5.235911秒、自峰73268KiB、采样树60604416bytes；测试与元数据检索分列，不虚构整会话CPU总量。新原始数据下载0，仅官方HTML资料查询（工具无传输字节计数）。

官方来源：QuickStart/dirstruct及download.php，文档说明邮箱流程和约1.5GB完整5°包；门户当前仅可解析输入元素，不证明交付可用。没有核实可用替代单文件路径，不重试V21受限URL，不提交表单、联系人员或下载大包。项目文件名及45归档元数据未发现精确sepeqx原件，SOURCE_IDENTITY_PENDING/SEPEQX_SOURCE_NOT_ACQUIRED。既有34状态审查器经合成正反例验证，实际初态NOT_RUN。A/B政策不代用户选择；春分同源可比性与秋分季节适应风险分别保留，两年非RUN_READY。

成果：reports/THERMOSPHERE_AUTUMN_GPI_AND_SEED_POLICY_V22.md，docs/THERMOSPHERE_V22_SEED_ACQUISITION_AND_POLICY.md，experiments/thermosphere_autumn_gpi_seed_policy_v22/。Git仅轻量新代码/报告/CSV/JSON，不含GPI原件。下一步先人工合法提供初态并批准A/B政策，再准备正式配置；本轮停止。科学训练/高度/Restart/DART/真实轨道门禁不变。提交与远端同步核验见Git提交记录及本轮git_sync_local.json（仅本地）。

## 2026-11-19 V23：mareqx受限初态批准、双秋季配置与启动门禁

目标/授权：用户明确批准A路线，禁止真实积分；新目录thermosphere_autumn_mareqx_config_v23，不改V22或更早成果。本地/远端起始b655314c59a2208568c2673cbcbe3f414d97805c，原不相关未跟踪日志保留。

实际执行：读AGENTS/STATUS/WORKLOG、V22/V20/春季执行审查与冻结程序；source scripts/activate_tiegcm.sh，python scripts/prepare_tiegcm_autumn_v23.py生成独占政策收据和2021/2022独立input/launch_protocol。原件SHA与完整34状态、网格、原生2002年第80日00重验，SOURCE_START保持80 0 0。input.F/rdsource.F/init.F证明源记录选择和目标日历分离，目标START252 00合法。原GSWM/HEELIS/STEP等不变，绑定各自V22真实GPI，原文件SHA保护。目录actual_run均未创建。

代码与验证：新增runtime/tiegcm_autumn_execution.py、atmosphere/tiegcm_autumn_acceptance.py及秋季prepare/execute/audit/verify/test脚本；旧supervisor、rank wrapper、原生检查、V17 WarningChannel、Map-A等按SHA复用。每年永久原子预约、跨年flock、显式授权、SHA/动态库/磁盘内存/活动进程门禁。独立namelist解析/UTC/路径/输出列表核对通过，参照原生分卷及已有16天17/384审计确定33文件，不照搬春季17天18/408。V20方法/协议SHA不变，秋季观测只复用质量证据，不读目标误差或拟合。

测试：python scripts/test_tiegcm_autumn_v23.py共43项（含V17告警回归、普通MPI四rank正常/异常辅助作业），2.813031秒、CPU0.525623秒；4新增SHA/源网格反例0.027280秒；原util.F expand_path子程序小探针1项/8字段；2年份冻结包及不允许子进程的NOT_RUN探针，总50项通过。模拟Traceback和rank2非零退出为预期负例，不是物理积分。首次准备0.877754秒、CPU0.732612秒，自峰897808KiB；不是整任务连续采样树峰。路径变量PROJECTROOT刻意不含下划线，原Fortran会把下划线当分隔符；原源码不改，小探针不是重编译模型。

当前状态：两年份CONFIG_FROZEN_READY_FOR_RUN_AUTHORIZATION，真实积分/验收NOT_RUN；每年admission.json为完成静态检查后的最终状态，launch_protocol/preparation_result中的PENDING字段保留创建阶段收据，不覆盖旧文件。A批准不解除秋季适应/14天未证充分/sepeqx缺失限制；March25实际距源启动16天、秋季目标距启动14天，不能作纯季节因果归因。资源快照及源码/ELF/库SHA无明显新阻碍；无额外下载/GPI重建/模型/评分/拟合/GPU/AI/DART/轨道。

成果：reports/THERMOSPHERE_AUTUMN_MAREQX_CONFIG_FREEZE_V23.md，docs/THERMOSPHERE_AUTUMN_V23_NEXT_EXECUTION.md和新目录内决策/配置/diff/原件保护/50项测试/独立核验/资源/release清单。下一轮仅申请2021秋季一次16天及只读工程验收/原件独立复核，4800秒/16GiB/5GiB，另600秒/4GiB审计；2022另授权，不能按未来误差调配置。本轮同步后停止，所有旧科学门禁保留。最终提交/远端核验记录见git_sync_local.json及Git历史，不把未执行模型写成完成。

## 2026-11-19 V24：2021秋季一次真实16天计算与未闭环工程验收

授权/环境：明确只授权2021秋季16天冷启动和额外600秒/4GiB只读主验收及独立复核；本地/远端起始8f2490cdcc43a01190ebf6e0a85fefc89156f01c。读AGENTS/STATUS/WORKLOG、V23冻结报告/代码/清单与V20协议；source scripts/activate_tiegcm.sh，verify_package(2021)+environment_review验证全部SHA、初态原生身份、MPI/库、无预约/活动模型。当前CPU112、余盘1258.36GiB、可见主机MemAvailable1816.49GiB。冻结161旧资产SHA及单次授权，2022不在授权内。

真实命令：python scripts/execute_tiegcm_autumn_v23.py --year 2021 --authorize-16day-run。仅一次Popen调用冻结入口，原成熟supervisor持有MPI直接wait，原rank wrapper持有四子进程wait。run_id18726974f5d3450ba61f82c23c8da3a0；最早rank记录2026-11-19T07:36:10.316275Z，最晚08:16:54.223115Z。监督2444.204256秒/40.736738分钟，23040步至2021-09-25 00:00，父/四rank均0，记录完整，无资源超限或重试。原始路径experiments/thermosphere_autumn_mareqx_config_v23/2021/actual_run/，真实33NC/17primary/384secondary，共3371588992bytes。CPU user9019.942417/system754.768081秒，采样RSS1070809088bytes，最低余盘1254.856445GiB；采样不是OS硬隔离/瞬时峰保证。

主验收一次执行退出2：首primary run_type空而V23要求initial，output_files FAIL Illegal cold-echo exemption；supervision/rank/step_logs PASS，后续主全扫描及主查询NOT_RUN。冻结入口据此退出1，不等于物理MPI失败。没有改冻工具、清预约、改原NC或二次积分。cold echo实际初始日历正确、iter115200；暖态362940起、385920终。旧V16首primary同样run_type空；查output.F/hist.F/nchist.F原生echo不同于常规define_hist路径，保存header/源码证据，不直接改判据。

独立工具scripts/verify_tiegcm_autumn_2021_v24.py在剩余预算中一次只读运行，直接检查父wait/events/rank、2304条每rank进度、33SHA和全时间轴/384帧原生DEN/ZG/TN/风/组分、独立GFZ中心均值/插值。原始数据检查PASS、实际驱动最大差2.842170943040401e-14；CDF2880全部有效，独立坐标/邻点/log垂向重建2880成功，检查23040列，零权重不跳过、无外推，不算任何密度误差。独立总状态ENGINEERING_FAIL因主FAIL而退出2，不强行闭环。主+独立监督10.250303秒；额外有限header诊断完成时总只读窗口150.514647秒<600，停止原始数值读取。6小型合成/静态测试通过；V24独立工具v1代码副本与v2新增既定schema检查收据保存，无V23修改。

结果/问题：最终ENGINEERING_FAIL，物理积分COMPLETED。scripts/finalize_tiegcm_autumn_v24.py只汇总已完成记录；首result.json主计数null表示主扫描未完成，保留原件，result_final.json明确引用独立实测17/384及主失败；没有将独立PASS冒充完整验收PASS。161旧资产保持SHA，2022冻结配置不变且未启动。所有33输出/hash和完整日志本地保留，公开仅摘要/索引/代码/报告。

交付：reports/THERMOSPHERE_AUTUMN_2021_FORMAL_RUN_V24.md；docs/THERMOSPHERE_AUTUMN_V24_POSTRUN_DECISION.md；experiments/thermosphere_autumn_2021_formal_run_v24/。下一轮先授权只读cold echo身份修复/回归与完整复验，不需重积分；2021主验收PASS前不直接启动2022，之后还需单独授权并审查其同类审计绑定。A_MAREQX_APPROVED有效，秋季适应/14天预热/外部ZG/Restart/科学训练/DART/轨道门禁均保留。新密度评分/拟合、新下载、2022模型、AI/GPU/DART/轨道均0。本轮同步后停止。


## 2026-11-23 V27 2022 秋季运行准备

起始本地与远端bd46914e2c3aca83c6b5bca95d91994336432365。复验V26证据链及冻结2022输入/GPI/mareqx/ELF；运行原Fortran探针四次与23041节点GPI静态检查。Python -B运行28项测试及无授权CLI反例；--check-only确认CPU资源、OpenMPI 5.0.8及65库。V27代码/发布、证据见experiments/thermosphere_autumn_2022_execution_preparation_v27/。无真实模型、预约、GPU、评分、DART、AI和轨道。下一轮先确认批准CPU会话与一次性授权。


## 2026-11-23 V28 2022 秋季积分预检

起始本地与实查远端1fd01541b18fd21a86ed917a2e0128e089add3a8。激活冻结环境后执行 V27 --year 2022 --check-only，退出0，0.624秒；只读核验两份GFZ、发布及历史证据。Kubernetes会话中缺站点长作业许可和至少5400秒加开销的持续监督依据。未提供会话确认参数，未创建正式路径或预约。成果 experiments/thermosphere_autumn_2022_formal_run_v28/。后续待站点CPU与会话确认。


## 2026-11-23 V29 2022 秋季正式积分与验收

起始本地及远端46465e5e0c7cc72e272b0ee6b149def4fa710fc9。CPU明确授权，非PTY/HUP隔离及原V27监督；check-only 后正式命令一次，run_id 4a89e99eaee548f28240ea47f4b98e47。墙钟 2441.927s，MPI父/四rank 0，采样峰 980705280 bytes。独立只读 7.350s 重查33SHA、全部字段、GFZ、Swarm与历史保护，不评分。证据 experiments/thermosphere_autumn_2022_formal_run_v29/；原件 experiments/thermosphere_autumn_mareqx_config_v23/2022/actual_run/。


## 2026-11-23 V30 两年秋季密度评价

V30使用CPU-only Python -B运行 prepare/history/poison、逐年 score、独立verify及展示脚本。两年66卷、CDF和V20完整哈希；独立共5760点/46080列，详见两年各172行指标和各24行联合结果。初稿图的上标负号缺字，采用数学字体重绘，评分及复核数据未改。实验目录experiments/thermosphere_autumn_density_validation_v30/。没有模型/GPU/调参；后续另授权开展机制诊断与新预注册日期。


## 2026-11-23 V31 春秋误差机制诊断

V31仅复用V30缓存及春季冻结表。CPU Python -B运行 diagnose/verify/plot 三脚本，256残差、48窗、1296分组、6图；156个输入SHA及66卷独立重核，32,008项通过。主8.24s/独立8.27s，峰81572KiB。无重评分或科学阈值变更。方案 docs/THERMOSPHERE_MECHANISM_NEXT_STAGE_PLAN_V31.md。


## 2026-11-23 V32 历史稳定性与 ZG 证据审查

CPU Python -B执行stability_zg_v32 roles/history/associate、review_zg_v32与verify_stability_zg_v32。16历史窗先冻特征再连接发表标签。独立首次JSON写出遇numpy.bool_，保留局部证据并仅修正序列化；1570字段和19检查通过。V30/V31/V2/V2.1不改，无积分、GPU、新方法或联系。V33方案 docs/THERMOSPHERE_V33_ZG_SENSITIVITY_AND_CAUSAL_INPUT_PLAN.md。


## 2026-11-23 V33 原生 ZG 垂直敏感性

在既有 TIE-GCM Python 环境依次执行 scripts/zg_vertical_v33.py 的 freeze、diagnostic，随后运行 scripts/verify_zg_vertical_v33.py 与 scripts/plot_zg_vertical_v33.py。四历史窗冻结 240 点，检验 1,920 列；独立校验按窗口修正次日午夜误判，保留初次错误收据。主任务 9.97 s、86.91 MiB，独立复核 1.54 s、86.52 MiB。CPU 测试 21/21；GPU、积分、正式评分和拟合均为零。成果在 experiments/thermosphere_zg_vertical_sensitivity_v33/。继续补充独立外部高度证据，固定物理偏移未准入。



## 2026-11-23 V34 ZG 外部高度登记证据审查

查阅 NCAR 2.0、VirES、ESA MOD 及产品方法原文，保留手册访问失败与 HAPI 标签歧义。CPU 执行 scripts/verify_zg_external_datum_v34.py；两处 Python 版本兼容问题经分块 SHA、整数 UTC 编码修复。152 个资产、320 项检查通过，包含 240 个 V33 样本身份及正反例。没有合格的外部物理控制点；未运行新映射、积分、GPU 或评分。成果 experiments/thermosphere_zg_external_datum_v34/。下一轮先冻结路线 B 设计，同步保留独立物理登记路线。



## 2026-11-23 V35 历史系数收缩设计冻结

在已有 CPU 环境执行 scripts/verify_causal_shrinkage_v35.py 与 scripts/freeze_causal_shrinkage_v35.py。锁定 0/0.5/1、原 Global 参数和共同 ID。保留独立标量 log 舍入差，原 NumPy 对数合同与独立排序在八窗完全一致。25 项测试、两个 cutoff 毒化和 48 个未来窗口 ID 元数据核对通过；没有解码真实未来密度或进行评分。V36 候选仅四日期八窗，成果在 experiments/thermosphere_causal_shrinkage_design_v35/。



## 2026-11-23 V36 四日期开发集收缩评价

CPU 先用 scripts/causal_shrinkage_development_v36.py freeze 冻结参数、5,760 ID 与背景，修正春季 2021 缓存形状假设并补旧区域表索引后，仅一次 score。独立 scripts/verify_causal_shrinkage_development_v36.py 对原 CDF、17,280 个预测及指标计 33,195 项零失败。汇总脚本生成六图，记录累计、分块和负面结果。所有未见日、GPU、积分及后续科研执行均为零。成果 experiments/thermosphere_causal_shrinkage_development_v36/。



## 2026-11-23 V37 未见日期验证预注册

服务器 CPU 执行 scripts/audit_shrinkage_unseen_v37.py、scripts/verify_shrinkage_unseen_v37.py 和 scripts/freeze_shrinkage_unseen_v37.py。V21 秋季驱动补齐 2022 夏末7天、冬前12天。保存旧春分短例严格初态 schema 拒绝的起始失败，逐件审计后闭环。25项测试、40项保护SHA、11个驱动来源SHA通过。无新下载、目标密度、参数拟合、GPI、输入、积分或评分。成果 experiments/thermosphere_shrinkage_unseen_prereg_v37/，V38 等夏季获取授权。



## 2026-11-23 V38 夏季真实资产获取

CPU 执行 fetch_summer_assets_v38、retry_summer_swarm_v38、audit_summer_assets_v38、verify_summer_assets_v38。四份 GFZ 官方原始 JSON 留服务器，2021仍−1，2022独立复核全部驱动通过。ESA 超时与 NCAR 403 原样留账。31项测试全通过，保留首次 mock fill 属性错误。累计应用层计额77070字节，全部未见读值、正式GPI/input、积分、拟合、评分、GPU均零。成果 experiments/thermosphere_summer_data_acquisition_v38/。



## 2026-11-23 V39 夏季原件交接

服务器 CPU 运行 scripts/import_summer_handoff_v39.py --inspect 和 scripts/verify_summer_handoff_v39.py，实物零件；40 项合成及回归测试通过，复核 V38 四份 GFZ 原始 SHA、22 项历史发布、V37 10 项保护。加拿大原表 20Z 对照 58/58 完全一致，目标两日仍无合规 GFZ 修订。公开文档核实 ESA 和 NCAR 人工路径，不重复请求旧二进制地址。成果 experiments/thermosphere_summer_asset_handoff_v39/，无下载原件、目标解码、配置、积分、评分或 GPU。



## 2026-11-24 V40 NCAR 夏至初态交付

服务器 CPU 以 scripts/download_ncar_v40.py --download 核查官方注册入口，HEAD 返回 302 到邮件登记，未提交信息或请求 TAR 正文。新增 scripts/extract_ncar_junsol_v40.py 和 scripts/verify_ncar_junsol_v40.py。56 项测试通过；V39 空目录复核，实物验收零。V37–V39、旧 mareqx、两年 GFZ 状态保持，未见密度/GPI/input/积分/GPU 均零。成果 experiments/thermosphere_ncar_junsol_acquisition_v40/，等待官方手工交接。



## V41 夏季科研原件交接状态

仅查阅并核对发布 SHA 和持久化目录。V40 数据目录、V39 staging/accepted 为空，项目 data/experiments 搜索未找到候选。原件验收未运行；无联网重试、旧 CPU 测试重跑、目标解码、GPU、模型积分或配置变更。轻量收据 experiments/thermosphere_summer_original_acceptance_v41/status.json，等待官方原件交接。


## V42 夏季交付与 GFZ 预检

V42 在冻结环境执行 preflight_summer_gfz_v42.py，独立 Decimal 核对 21 个中心均值，最大差 2.842170943040401e-14 sfu。ESA 首页 HEAD 在 TLS 后、HTTP 前超时。保留 Chrome 下载，服务器交接区无原件。V37–V41 共 53 项 SHA 一致。未解封目标密度，未生成正式驱动或 input，无积分与 GPU。后续接收原件并独立验收。 入口 reports/THERMOSPHERE_SUMMER_DOWNLOAD_AND_PREFLIGHT_V42.md。


## V43 夏季 GPI 工程候选

复用冻结 CPU 环境写入隔离 GPI，2656 bytes。21 个中心均值、168 个 Kp、23169 个查询时点独立验证通过，16 项 CPU 检查通过。起止交接目录为空；无正式 input、运行预约、积分、GPU、未见密度读取或科学评分。 入口 reports/THERMOSPHERE_SUMMER_GPI_CANDIDATE_V43.md。


## NCAR 服务器下载专项

NCAR 服务器专项使用冻结 CPU 环境运行 download_ncar_v40.py --download，并以有界 HEAD 检查官方直文件地址。登记流程停在邮箱门禁。直址 HEAD 约 1.38 秒收到首字节，正文传输 0 字节，真实续传和服务器会话限制未验证。V40 本地收据 http_probe_20261124T104226054643Z_local.json。无环境改动、GPU、模型、配置生成或未见目标读取。下一步完成官方登记并确认服务器授权交付。


## V44 夏至初态验收

2026-11-25：核对原件与受控副本 SHA 后定向提取 16,993,144 字节 junsol；V39/V40 真品复核通过，原生 SOURCE_START=172 0 0。冻结资产 SHA 一致。未运行模型、未读取未见目标密度、未生成正式配置。 入口 reports/THERMOSPHERE_NCAR_JUNSOL_REAL_ACCEPTANCE_V44.md。


## V45 夏季初态政策及离线配置

冻结 CPU 环境完成候选写入、只读复核及 NetCDF-Fortran 时钟直读，16 项负例和实际 CLI 启动拒绝通过。保留 V37—V44 冻结证据，未创建运行目录或启动 TIE-GCM。 入口 reports/THERMOSPHERE_SUMMER_SEED_POLICY_AND_CONFIG_V45.md。


## V46 2022 夏季双初态工程对照

2026-11-25：两组各一次串行。A 约 40.44 分钟完成并通过独立验收；B 约 0.736 秒初始化失败。147 字节 SOURCE 被 rdsource.F 的 120 字符 diskfile 截断，nchist.F 报 End of record。冻结数据和 V37 顺序保持；拟议短相对路径方案需单独授权。未读 Swarm、未使用 GPU。 入口 reports/THERMOSPHERE_SUMMER_SEED_SENSITIVITY_V46.md。


## V47 夏季 B 恢复预检

2026-11-25：复核 V46 A 33 卷及 B 退出证据，复现 147→120 路径截断；只读副本与 V44 SHA 相同。33 项 CPU 测试通过，零 MPI、模型步及未见目标读取。下一轮单次新 B 须明确授权。 入口 reports/THERMOSPHERE_SUMMER_SEED_RECOVERY_V47.md。


## V48 2022 夏季 junsol 恢复与配对验证

2026-11-25：按 V48 批复只启动 B 一次，短 SOURCE 真实读取通过；保留原 A、旧失败 B、冷回显和资源收据。末 24 小时 31050 个有效单元中 2196 失败，全为组分。保留 P95 首轮复核失败，按历史等值排序独立重放 270102 项通过；11 图。未读取 Swarm 或使用 GPU。 入口 reports/THERMOSPHERE_SUMMER_SEED_RECOVERY_EXECUTION_V48.md。


## V49 2022 夏季组分慢调整诊断

2026-11-25：冻结 CPU 环境运行 diagnose、verify、summarize、attribute 四入口，复核 66 卷原生 SHA、31350 单元和 15000 余关联及局地时记录。11 图；未使用 TIE-GCM、GPU 或未见密度。提前 7 天需补真实 Kp 56 桶。 入口 reports/THERMOSPHERE_SUMMER_COMPONENT_CONVERGENCE_V49.md。


## V50 夏季追加七天预热准备

2026-11-25：官方 GFZ 新取 56 definitive Kp，独立复算 33121 分钟节点及 736 边缘点，V43 重叠驱动相同。双初态各 34 字段 Fortran 读通；39 CPU 检查通过。无积分、未见密度或 GPU。 入口 reports/THERMOSPHERE_SUMMER_SPINUP_ADD7_PREPARATION_V50.md。


## V51 2022 夏季 21 天预热执行

2026-11-25：执行适配器经 V50 next_admission 和共享锁串行各启动一次。通过独立工程验收后运行 V50 冻结分析与复算（38460 行）及 12 图。V48/V49 原资产保持，联合失败 2196→118，无未见 Swarm 或 GPU。 入口 reports/THERMOSPHERE_SUMMER_SPINUP_ADD7_EXECUTION_V51.md。


## V52 夏季 N2 残余失败诊断

2026-11-27：使用冻结 CPU 环境执行 diagnose / verify / summarize 三入口。94+66 原卷、4350 门槛行、25 个末期 P95 及 8 项 CPU 检查通过。12 图通过，首轮图表相关性元组接线已校正。21 天组分残差在保存舍入范围闭合，原因归因尚不充分。无新模型、未见密度、GPU、V37 正式评分。 入口 reports/THERMOSPHERE_SUMMER_N2_RESIDUAL_DIAGNOSIS_V52.md。


## V53 夏季 Swarm 原件元数据准入

2026-11-27：查找项目根上传ZIP，核验无覆盖staging和冻结V39 accepted，独立复读五字段及系统POSIX cksum。两年日内UTC匹配2880对。2022 A/B 内部ZG条件包围各2880点。50项CPU检查通过，原始目标密度解码、新积分、GPU、拟合和正式评分均0。 入口 reports/THERMOSPHERE_SWARM_SUMMER_METADATA_ADMISSION_V53.md。


## V54 外部证据与 2021 GFZ 复核

2026-11-27：访问有界官方目录/API/技术说明，核对 25 份公开响应 SHA、94+66 卷及前轮发布。5,760 点双路坐标计算、V51 底接口锚点、14 项 CPU 检查通过。无 ESA 产品下载、未见密度解码、GPI 改动、GPU、新积分或评分。 入口 reports/THERMOSPHERE_SWARM_EXTERNAL_DATUM_AND_GFZ_V54.md。


## V55 外部证据交接与数值准备

2026-11-27：实现受控交接、解析 SP3-c 和保留原生内核的合成小时插值。6050 主控制点、72 独立控制点、14 数值拒绝和 14 接收测试通过。五项真实外部资料 NOT_ACQUIRED。未发外部信息、读取密度、生成 GPI、启动 TIE-GCM 或评分。 入口 reports/THERMOSPHERE_EXTERNAL_EVIDENCE_HANDOFF_V55.md。


## V56 多时效 UTC 与未来访问隔离

2026-11-27：只读复核 V55 并准备三方咨询。运行三个 49 帧原生合成场和独立数值验证，24 次预测子进程通过成对毒化，156 条访问拒绝、18 条查询拒绝和 10 项独立测试。真实仅元数据 UTC，未见密度、新积分、GPU、拟合、评分和外发均 0。 入口 reports/THERMOSPHERE_EXTERNAL_EVIDENCE_AND_NON_TARGET_PROTOCOL_V56.md。

## 2026-11-27 V57 真实历史切片和预测隔离

在 activate_tiegcm.sh 环境执行 python -B scripts/run_real_development_v57.py 与 python -B scripts/verify_real_development_v57.py。V37 八日 CDF 仅按授权 VVR 字节范围读出 5,760 条历史记录。静态 CPU worker 运行于独立 chroot 和 seccomp 白名单，16 截点生成 96 条预测，独立逐记录重建及预测位值核对通过。首次数量断言 720 修正为 360，原证据保留。10 项权限断言、1 项毒化、5 项额外拒绝通过。V56/V55、V37、Swarm 和模型历史通过身份保护。完整结果见 experiments/thermosphere_real_development_v57/，原始切片仅服务器保留。无真实未来评分、模型积分、GPU、AI训练或对外联系。下一步扩大合规历史样本，正式标签仍封存。

## 2026-11-27 V58 真实数据盘点与时空任务

在 activate_tiegcm.sh 环境执行 inventory_historical_density_v58.py 和 verify_development_feasibility_v58.py。原始模型次历史目录、SHA、原生 UTC 与网格单位盘点；复核 V57 的 16 个历史切片和发布资产、V51 46 个次历史卷与 V37。独立重解 539 个候选端点时间和 24 个拟议划分支持，检查 10 项合成隔离、8 个拒绝及 1 个正例。中间复跑遇到独占文件保护，移动本轮草稿至本地子目录后复核通过。没有新积分、真实未来标签读取、AI、GPU、评分或外发。V55 staging 无回件。成果目录 experiments/thermosphere_development_feasibility_v58/。

## 2026-11-27 V59 秋季模型场定量基线

在 activate_tiegcm.sh 环境运行 run_native_density_baselines_v59.py、verify_native_density_baselines_v59.py 和 plot_native_density_baselines_v59.py。V58 两组收据及 32 卷 SHA 匹配。首轮 CPython memfd 绑定缺失，标签目录为空，以 libc 同等内核封条恢复，保留现场。主实验约 19 秒、峰 267 MiB、4 核。24 组预测先锁再读标签，1,782 行独立复核通过。无未见观测、训练、GPU、新积分、DART、轨道或外发。下一轮小型 Direct 仅可申请工程演示，成果见 experiments/thermosphere_native_density_baselines_v59/。

## 2026-11-27 V60 真实模型密度小型 Direct

activate_tiegcm.sh 环境运行 train_tiny_direct_v60.py、evaluate_tiny_direct_v60.py、verify_tiny_direct_v60.py 和 plot_tiny_direct_v60.py。核验 V59 与 32 卷 SHA，按 V60 授权重用 2021/2022 各四个截点。CPU 80 步、13.56 秒、峰 588248 KiB，独立复算 396 条模型指标，匹配 1188 条 V59 年份子集。2022 目标在预测锁后才打开。正值覆盖 100%，绝对误差下降且 log 误差上升。GPU、Swarm、新积分、正式评分为零。成果见 experiments/thermosphere_tiny_direct_cpu_v60/。

## 2026-11-27 V61 冻结 V60 误差归因与地磁事件

在 activate_tiegcm.sh 环境执行三个 v61 分析/元数据/复核脚本。只读复用 24 个授权 DEN 目标和预测，分解逐层/纬区 SSE 和残差，按 definitive Kp 编目。独立归约与归一化复核通过，合成缺桶夹具补齐后通过。没有新模型 DEN 解码、Swarm、网络训练、GPU、积分、评分或外发。V55 staging 无回件。下一轮优先受权增独立事件、廉价基线，避免按旧验证调参。结果 experiments/thermosphere_direct_failure_event_v61/。

## 2026-11-27 V62 独立生产配置与廉价基线

通过 GFZ HTTPS 下载官方综合快照，用冻结事件规则生产候选、三规模估算和 q/d 短目录配置。长路径预检拒绝 123 字节后恢复至 103 字节，无启动。运行三个 v62 Python 入口锁定并评价三种新基线，独立重算 24 组预测并核验 45 GPI 日。无 GPU、新积分、训练、未授权 DEN 或 Swarm。V55 无新交接，旧10个原生运行身份未找到。成果见 experiments/thermosphere_independent_event_production_v62/。

## 2026-11-27 V63 静稳与扰动原生事件封存

activate_tiegcm.sh 下使用 run_independent_events_v63.py 串行积分，静稳 9438b5d05e764dcc8cc8c37cb7a89e97，扰动 3d4514d73a864f3d9aab5fc1475aed81。分别约 2603/2754 秒，四 rank 全正常退出。verify_index_independent_events_v63.py 复核 72 卷 SHA、840 整点、全部 GPI 标量及 21 个标签位置。uid 65534 打开原生文件返回 EACCES，输出只读保管。运行目录、日志、原始 NetCDF 保留服务器。无 DEN 数组读取、GPU、Restart、额外积分、模型训练、评分。V55 staging 无新增。两阶段 V64 申请和独立事件局限见报告。

## 2026-11-27 V64-B 条件授权核查

检查 HEAD、origin/main、远端分支、本地引用、近期 reflog、V64 成果及预测锁定候选，均无可核实的 V64-A 交付。V55 staging 为空。未读取目标 DEN 或 Swarm，未执行评价。续办需要锁定预测、程序及隔离收据。

## 2026-11-28 V64-A 真实预测和锁定

activate_tiegcm.sh 下用 run_independent_predictions_v64.py 逐截点隔离执行，4.53 秒、144660880 工作字节。最初编译宏冲突在实际数据提取前修复。verify_independent_predictions_v64.py 复核 168 个预测 SHA、9 个历史重合及 101 个非正原值线性格点。两类历史各 21，评分读取和训练、GPU、新积分、Swarm 为零。

## 2026-11-28 V64-B 冻结预测评价与路线

activate_tiegcm.sh 下运行 score_independent_events_v64.py 一次提取 21 个索引目标。诊断脚本只读授权缓存，修复 NumPy 整数 JSON 问题后生成九图。96 行全球指标、共同口径及层 SSE 独立复算通过。未读取 Swarm 或其他 DEN，未用 GPU、训练及新积分。

## 2026-11-28 V65 四事件 CPU 和数据集

activate_tiegcm.sh 下执行 run_training_events_v65.py、build_training_dataset_v65.py、verify_and_plot_training_v65.py 和 report_training_dataset_v65.py。4×MPI 串行 10,372.9 s。四组独立工程复核及 792 残差场复算通过。训练集无无效 DEN。无 GPU、训练、封存标签访问或非授权积分。原生文件、全精度结果和训练数组留服务器。

## 2026-11-28 V66 CPU 对照、验证积分及补值候选

run_validation_events_v66.py 执行两次冷启动，独立检查 68 卷、792 整点及 36 个位置关联。train_matched_residual_v66.py 顺序完成双臂 CPU，各 200 更新，恢复一致。诊断只用 V65 TRAIN。build_gfz_gap_fill_v66.py 对六套候选逐分钟复算；GFZ 原表不改、2021 夏季未启动。无 GPU、Swarm、验证/测试 DEN 或额外积分。

## 2026-11-28 V67 冻结预测、归因与两次积分

activate_tiegcm.sh 下执行 evaluate_matched_validation_v67.py 与诊断、推理/能量独立复核。首轮舍入容差预检无目标读取，正式预测锁后仅开 12 个目标。run_summer_2021_v67.py 串行完成 A1/A2，94 卷、1,104 小时，V51 内部字段 38,934 项复算。无训练、GPU、Swarm、额外积分或重试。


## 2026-11-30 V68 收缩、强扰动扩训与固定初态 A/B

从 56d2ec5e783eca2996466c5d68f8a43a900ac91f 起步。以项目 .venv310 与 TIE-GCM MPI 环境运行 produce_events_v68.py、train_shrinkage_v68.py、verify_training_v68.py 和 evaluate_shrinkage_v68.py。S1 33,120 步，VAL3 24,480 步，VAL4 段错误退出。四个 rank 最后记录 20,540 步，日志与只读元数据留存，全组未进入标签评价。B2 独立预检后由 run_b2_v68.py 一次启动，33,120 步与运行时 GPI 独立通过，analyze_driver_sensitivity_v68.py 按 79 时次开展 A2/B2、A1/A2 对照。

10 次正式训练启动，9 次完成共 1,800 个可核实更新。D4 首折 log_stall，无可确认更新数，未重跑。D5 三时效 alpha 原始估计均为负，冻结 alpha=0。VAL3 108 场先锁定再评价，6 条重合日周期历史只在较早预测锁定后读取。2,475 行残差收益恒等式最大差 9.97e-18。M3 静稳主指标小幅优于 LT，但低密度区及部分原生层仍退化，强扰动独立泛化未建立。

四次积分尝试共 12,043.38 s、12.766 核小时、15.143 GiB 原生卷（含 VAL4 部分卷）。GPU、额外积分、自动重试、未授权标签、最终测试及 Swarm 数值读取均为零。V55 受控目录仅既有 GFZ 摘要。原 20Z 观测未恢复，A/B 敏感性不解除历史物理 FAIL。两份报告与两套 V68 实验目录含图表、配置及独立核验。后续先诊断 VAL4 查表故障，再按新授权验证地方时对齐的输入表示。


## 2026-11-30 V69 对齐残差、VAL4 调试及 2×2 物理敏感性

从 628d3b7ab36b0429692874c5fb01ae4378844f22 接续，项目 .venv310 与冻结 MPI 环境执行 produce_events_v69.py、train_aligned_v69.py、evaluate_aligned_v69.py、analyze_factorial_v69.py、debug_val4_v69.py 及基于锁定缓存的 finalize_evaluation_v69.py。三次生产冷启动分别 27,360、24,480、33,120 步。一次 DEBUG_ONLY 在第 20,542 步捕获两 rank 非有限高度并终止。四次积分合计 11,313.97 s、11.949 核小时、14.362 GiB 原生输出，含调试部分卷。CPU 训练 63.74 s、0.0457 核小时，六次各 200 步，初始权重与采样按种子匹配。

首次预约放置导致训练预检拒绝，未创建子进程。预测预检捕获方法顺序错误，未打开标签。更正并锁定 324 场后仅解码 27 个获准原生目标。序列化故障用相同缓存收尾，独立复算 432 个全域指标和 7,623 项残差收益关系。训练与 DEBUG 时段意外重叠，核心亲和范围分离。三次生产积分与训练无重叠，后续入口增加共享锁。无重训练、额外积分、GPU、最终测试或 Swarm 标签读取。

对齐改善 +1h 交叉收益但败于零参数趋势，底层超过 5% 退化阈值，未准入。夏季四臂 79 时次全域、逐层与共同高度对照复核。B 在 475 km 的末期斜率仍为正，完整物理状态与有限密度均 FAIL。原 GFZ 与外部门禁保持。成果分布于三个 V69 实验目录及 V69 报告。后续首先定位 zpot_mag 非有限值起点，保留强基线和最终独立测试。


## 2026-12-01 V70 地方时趋势残差、VAL4 上游追踪及历史地磁条件

在冻结提交 `4497c10556d05a20d4984f7fa8f6b4ff89e84569` 接续。使用 `scripts/activate_tiegcm.sh`、项目 .venv310 和共享执行锁。三次 TrendResidual 训练各 200 步，共 28.116 s 墙钟、81.604 CPU s，最大采样 RSS 763,224,064 字节。通过初始权重、采样、checkpoint 恢复和隔离 C / 独立 PyTorch 合成验证。

VAL4 唯一 DEBUG_ONLY 积分在 2025-11-12 06:22Z、第 20,542 步以 `GEO_INPUT` 捕获 rank 2/3 已非有限的地理位势高度，时间与 V69 一致。运行 2167.683 s、6503.799 CPU s，保留现场。无生产物理公式变更。首次调试编译列宽错误在启动前修复。VAL7 完成 33,120 步，父目录 0755 导致后处理保管检查拒绝。更正至 0700 后在原输出离线验收通过，未重启 VAL7。VAL8 整段只允许已启动的一次冷启动。

历史 Kp/ap 检查覆盖 D5 的 285 窗口与 15 个候选截点。余弦面积加权 TRAIN 趋势残差 RMS 与活动水平有描述性关联，带符号修正的关联较弱；档案发布时间未核实。入口见三份 V70 报告及对应实验目录。无夏季新增积分、GPU、最终测试或 Swarm 标签解码。

VAL8 24,480 步工程通过。VAL7/VAL8 共 82 卷、960 个整点场；两次生产和一次调试累计 8266.766 s、8.583 核小时及 10.637 GiB 原生输出。15 个截点锁定 11 方法、495 场后精确提取 45 个目标。33 条日周期重合输入仅在对应较早预测锁定后提取。独立缓存复算 2,376 指标，未重开原生标签。TrendResidual +1h 强扰动改善 0.019%，静稳恶化 1.289%，底部严重超过门槛，候选未准入。V71 最有价值的是单独将 `addiag` 高度积分与地理边界交换的非有限值探针前移，需新授权。未启动 V71。


## 2026-12-01 V71 VAL4 地理高度逐层追踪

从 `6f4e7830b8674174986cd8ae40c46be1949217ea` 接续。项目 .venv310、原 GNU Fortran 和 Open MPI 下执行 `scripts/trace_val4_v71.py build/run` 与 `scripts/analyze_val4_v71.py`。两次启动前差异检查拒绝只修正检查器，调试版通过公式保留、固定格式编译及有限/非有限合成检查后唯一启动。2200.642 s 墙钟、6602.093 CPU s、975,474,688 字节采样 RSS、30 卷和 3,000,439,764 字节原生输出。四 rank 共一次 MPI 启动，未重试。

20542 步两柱 TN/组分输入已非有限，首个高度异常为 k=1 产生 Z(2)。同一步在 addiag 内停止。复算 1,288 个有限增量，345 组实际交换配对后最大差 0 cm。初次离线配对包含无关方向的槽，按真实通信写入区过滤后保留结果，未重积分。上游 TN/组分异常来源仍未知。V70 科研结论、生产源码和二进制均保持，无新 AI、DEN 解码或其他事件。V72 建议探测前一步的物理更新、时间槽及周期地理通信。


## 2026-12-01 V72 VAL4 动力学、周期通信及双槽追踪

从 `804e1512a40361b620231a6673e0c55e3ff418be` 接续。读取 V71 报告、现场 CSV、公开清单、源码差异和收据。项目 .venv310、GNU Fortran 12.4/Open MPI 5.0.8、O2、8 字节默认实数。首个编译预检缺少调试槽号导入，未启动 MPI。补齐后静态和有限/NaN 合成检查通过，`scripts/trace_val4_v72.py build/run` 启动唯一冷启动 `ba8695adfa5e4aef9b1a54eab627e8e9`。生产源码、ELF、输入与历史产物保持。分析仅使用诊断日志。

实测 3188.575 s 墙钟、6377.828 CPU s、1,044,652,032 字节采样峰值 RSS，30 卷共 3,000,439,764 字节。20541 步先在 rank 2 的 (34,31,27) 捕获 `qji_tn=NaN` 与总加热 NaN，TN、分子扩散加热和已记录热方程输入有限。按源码第 173 行传入总加热，第 204 行之后停止。V71 的下一步故障未重达，未直接观测四状态新槽写入 NaN。实际 232 组经度 halo 和 116 组周期复制的发送/接收差为零，464 项轮换后物理槽和值保持。独立通过源身份、一次启动、日志和证据 SHA 核对。V73 建议在同一层位对 qjoule_tn 的速度差及导电/拖曳系数逐句取证，未启动后续工作。

## 2026-12-01 V73 VAL4 中性焦耳加热逐句追踪

从 `499d5eab1d7dd9ba4080b8d4fdbc052b297f0fad` 接续并核对 V72 公开清单。原 qjoule.F 用生产命令独立编译，所得对象 SHA 与生产 qjoule.o 完全一致。在 GNU Fortran 12.4/Open MPI 5.0.8 与原 O2/8 字节实数配置下，`scripts/trace_val4_v73.py build/run` 完成固定格式、公式保留与有限/NaN 检查，并启动唯一冷启动 `b97134336fed436ab2f769db4eec9873`。独立解析脚本为 `scripts/analyze_val4_v73.py`，不读取 DEN。

实测 3145.683 s 墙钟、9435.919 CPU s、985,923,584 字节采样峰值 RSS、30 卷 3,000,439,764 字节。20541 步层 27 的 18 项输入只有 lam1(28) 非有限，先于正式热量运算停止。44 项实际及诊断量独立复算一致。qjoule.F:168–170 的 NaN 由输入和公式推得；V72 同步同点确实观测到原热量 NaN。隔离重建 lamdas.o 逐字节匹配生产，锁定 lamdas.F:358 的本地生产表达式；两个中点值及被开方数尚待直接观测。无生产改动、DEN 解码、重试或其他实验。V74 建议精查 lamdas 中点到接口的计算链，未启动。

## 2026-12-02 V74 VAL4 中点拖曳系数上游

从 `31de2d72d606402a4e53b0e41ee3de0a3f39d11f` 接续。用 `source scripts/activate_tiegcm.sh` 和 `scripts/trace_val4_v74.py build/run` 在 V72 副本仅插桩 lamdas.F。GNU Fortran 12.4 / Open MPI 5.0.8，O2、默认 8 字节实数。固定格式修正后通过，原对象逐字节独立重建。单次冷启动 `ae18c5aed01749f0ac8d65a71459a3ee`，四 rank 各一线程，3078.098 s 墙钟、6157.943 CPU s、1,088,974,848 字节采样峰值、30 卷 3,000,439,764 字节。无重试或 DEN 解码。

`scripts/analyze_val4_v74.py` 从现场日志独立复算 8 项，最大差为零。20540 步两个中点为 3.3710916113818957e−7、1.0419821923689960e−7 s⁻¹，乘积 3.5126174279044391e−14 s⁻²，第 28 接口开方与 V73 一致。20541 步同列第 28 层 `nop` 已为 NaN，停在中点公式前；源码追到 elden.F:218–221，先定位 NO⁺ 赋值的电子密度根和分母，未启动 V75。

## 2026-12-02 V75 VAL4 电子密度求根与 NO⁺ 生产

从 `dd4977626f4ac93dc1b78010254ff339af4eb877` 接续。用现有 `activate_tiegcm.sh` 和 `scripts/trace_val4_v75.py build/run`，在 V74 副本仅插桩包含 vquart 的 elden.F，独立重建原对象逐字节相同，保留 GNU Fortran 12.4、Open MPI 5.0.8、O2 和原精度。正常根、负根、零分母、NaN、Inf 合成检查通过。唯一冷启动 `8eaf082ff6994136b881200bfbcde3c2`，3140.713 s 墙钟、12562.912 CPU s、1,064,689,664 字节采样 RSS、30 卷共 3,000,439,764 字节。生产 ELF 未变，无重试或 DEN 读取。

`scripts/analyze_val4_v75.py` 复核 196 项与 V74 六项槽位对照。20538 步第 28 层 NO⁺/O₂⁺ 已为 −101.0535/−5.72306 cm⁻³。该层四个采样步电子密度多项式全正系数无正实根。20541 步捕获 elden.F:308 被开方数 −2.76058065737e−37，原 sqrt 前停止。负分子主导项来自界面 29 已负的离子生产率。下一步隔离 qrj/qinite/aurora 前后与极光上边界外推，未启动 V76。

## 2026-12-02 V76 VAL4 负离子生产率首发

从 `8e40eaf87dd0d1e678668c080b85d4361b20ad51` 接续。用 `source scripts/activate_tiegcm.sh` 和 `scripts/trace_val4_v76.py build/run` 在 V75 副本仅插桩 aurora/qrj/qinite；三个原生产对象独立重建逐字节一致。GNU Fortran 12.4、Open MPI 5.0.8、O2 和原精度。唯一冷启动 `4dd6ab1f05904b8099e1d4bc7bebb184`，4 rank 各一线程，3220.793 s 墙钟、12902.248 CPU s、1,394,245,632 字节采样 RSS、30 卷共 3,000,439,764 字节。无重试或 DEN 解码。

`scripts/analyze_val4_v76.py` 完成 1,745,985 项复算、36 项 V75 产率对照。界面 29 首次负 O₂⁺、N⁺、N₂⁺ 发生在第 1、352、354 步，极光上边界源项两个中点全正且下方超过上方三倍。第 20541 步复现 elden.F:308，被开方数 −2.76058065772e−37。生产公式和 ELF 未变。V77 仅建议先离线比较非负边界构造，未启动。

## 2026-12-02 V77 VAL4 非负外推离线比较

从 `b3f57717f11cdb64b7b4fcd77802e097012836b4` 接续。用 `source scripts/activate_tiegcm.sh` 及 `scripts/analyze_val4_boundary_counterfactual_v77.py` 从 V76 原 CSV 独立重建 A/B/C/D。标量复核脚本 `scripts/verify_val4_boundary_counterfactual_v77.py` 校验 61,623 条候选行、符号、分位、物种关系及几何求积。仅从原有历史卷读取目标列 342 个整点的原生 ZG，得到界面 28–29 部分柱，分钟缺失不补。无 DEN 读取、模型/MPI 启动或生产物理更改。

B/C/D 各移除界面 29 的 34,495 个负的物种-步记录。D 最接近原界面差但 N⁺/N₂⁺ 增量 80.67%、O₂⁺ 增量 99.48% 为零。C 保持正且连续的对数外推，原正样本尾部变化仍大。冻结配对数值门槛及可比较窗口，物理验收值待依据，未启动配对积分或 V78。

## 2026-12-02 V78 VAL4 独立物理依据与验收阈值

从 `58ef164de805224a592d32cec43dc278f258fe66` 接续。查阅 NCAR 2.0 手册、Roble/Ridley 书目摘要、Fang 2008/2010、Wu 2025 和 Bender 2021，结合生产源码核对电离分配、顶部模板与源项符号。历史论文正文和 DOI 未核实的条目明示。已有数据未定位到独立匹配的顶部种属生产率。保留 V77 工程门槛，七项物理容差均标待依据，选择 C 类 BLOCKED。C 只提名独立离线研究，D 作数值对照。

在 `source scripts/activate_tiegcm.sh` 后运行 `python scripts/verify_val4_physical_basis_audit_v78.py`，验证 V76/V77 文件 SHA、生产源码及 ELF、342 整点高度、61,623 条候选和证据矩阵一致性。报告与准入记录位于 V78 目录，更新 STATUS 顶部并保留全部历史段。无配对积分、MPI、DEN 标签、训练、下载大型资料、外部联系或生产改动。下一步只建议匹配独立沉降谱与输运化学参照并建立误差预算。


## 2026-12-02 V79 独立粒子沉降、输运与不确定性

通过 Git 基线核对、SPDF/文献 HTTPS 元数据查询、只读 Fortran 源码检查、Python -B 独立复算和 SHA256 核验，完成 F18 四日文件目录及另四个既有窗口的筛查。静稳和扰动各两日有 F18 文件，完整事件匹配为 0。核实 GLOW 公开提交和输入输出限制。qtef 是氮解离源项，20,541 个既有 N₂⁺ 增量离线复算显示 D 的零增量与 A 的 16,570 个负增量对应。O⁺操作数缺失，独立热预算未闭合。复核 36 项历史散列及生产 ELF，七项物理容差均空缺。无模型/MPI、科学数据样例下载、DEN 标签读取或环境变更。入口 reports/THERMOSPHERE_VAL4_INDEPENDENT_TRANSPORT_REFERENCE_V79.md 和 experiments/thermosphere_val4_independent_reference_v79/。后续先获得同过境粒子谱、角响应、星历及组分，优先完成少量可追溯的离线输运参考。配对积分继续 BLOCKED，本轮停止。


## 2026-12-03 V80 AURORA 多流输运准入审查

以 Git 和 SHA256 核对指定提交的 165 文件，保留独立 GPL 源码。用 Python -B 复算高度、能量网格并登记逐通道碰撞拟合与谱导入契约。800 km 请求最高节点 797.083 km，高空和全观测谱仍缺物理认证。FAST 1997-02-07 是真实角分辨候选，粒子文件 HEAD 核实 11,159,924 字节，论文过境、UTC、磁场姿态和完整损失锥未闭合。0 科学样例下载、0 Julia 运行、0 模型/MPI，生产 ELF 一致，未读取 DEN。无物种数值参考、能量闭合或 C/D 排名。报告 reports/THERMOSPHERE_VAL4_AURORA_MULTISTREAM_PILOT_V80.md。下轮优先完成历史过境和受支持范围的试算预检，配对积分保持 BLOCKED。


## 2026-12-03 V81 FAST UTC 配对与 AURORA 试算门槛

通过 SPDF 目录/CDAS 和项目既有 .venv310 cdflib 1.3.6 检查两候选、下载五份原始 CDF 共 72,471,755 字节。20:52:34 UTC 由 1843 文件直接夹住，V80 的 1844 排除。主窗 41 帧；图 1 图轴获取 HTTP 403，按正文地标做局部诊断。1859 有 628 帧、最大空档 13.136 s、磁场标志 32。磁场和位置共时，未闭合视轴姿态与损失锥。原件五份 SHA 复核通过。0 次安装 Julia 或 AURORA、TIE-GCM、MPI、DART、GPU、AI、轨道和 DEN 标签。能量预算无数值，C/D 及 VAL4 继续 BLOCKED。建议暂停搜索并回归获准的 +1/+3/+6h 主线。报告 reports/THERMOSPHERE_VAL4_FAST_EVENT_AURORA_PILOT_V81.md。V81 后停止。


## 2026-12-03 V82 Swarm-A 主线就绪性

接续 V81，核验 14 项发布 SHA 和 5 份 FAST 原件 SHA，不开展 FAST 后续。通过 .venv310 Python -B、ZIP/CDF/HDR SHA 与 CRC、字段白名单和独立复核查两日各 2880 个有效非密度点。历史八日期 16 截点已有 b_H，复用 V36 和 B14 历史冻结收据并核对三种 λ 的乘数。V62 年表与 V38 API 原件交叉一致，2022 101/101 Fobs 与 168/168 definitive Kp，2021 两日 Fobs 仍 −1。两 ESA 元数据目录 HTTP 200，仅匹配 0601；正式外部高度、精确 0504 与来源认证仍未闭合。初始 CRC 文本比较改为整数比较，成功主体 CPU 0.301 秒、峰 RSS 60596 KiB。无新科学数据下载、密度解码、积分、评分、训练或外部联系。报告 reports/THERMOSPHERE_MAINLINE_SWARM_READINESS_V82.md。V37 BLOCKED，后续推进独立控制点和冻结主线基准，本轮停止。


## 2026-12-03 V83 ESA 0504 实物核验与主线协议

显式检查根目录和一级目录，找到两份 0504 ZIP 与 11 月请求 PDF。Python -B 以现有轨道环境验六成员 ZIP CRC、SHA、HDR、EEF、SP3 和冻结时间数据。两轨 IGS08/GPS/L47，各 86,400 个完整 P/V 历元；0301 各 2,880 共时，参考点与 0301 精确地固实现缺失，空间配准未执行。两个 0301 HDR 均直接引用对应 0504，产品有共同处理血缘。12 月发件为用户转述，原文件留服务器。预检发现 EOF 补空格后修正审计器，成功 CPU 7.932 s、峰 RSS 265780 KiB。冻结原生 +1/+3/+6h、方法角色和指标。2021 官方 Fobs 两处缺测、2022 驱动完整；V37 与 ZG 外部登记仍阻断。无密度解封、积分、训练、预测、评分、传播或科学数据下载。报告 reports/THERMOSPHERE_ESA_0504_SP3_DELIVERY_AND_MAINLINE_PROTOCOL_V83.md。完成即停。

## 2026-12-03 V84 Swarm-A 密度与轨道产品血缘

使用项目轨道环境、Python -B、ESA 目录和 SHA/头部只读核验。两日 COM/VAL 0201、DNSAVAL 0301 有目录项，无同日 DNSAACC/TDAAVAL；五份 2023 0203 文件头与保护 SHA 一致，逐日质量资料待取。项目内独立复核和保护 V83 证据。交付见 reports/THERMOSPHERE_SWARM_DENSITY_REFERENCE_INDEPENDENCE_AND_PRODUCT_LINEAGE_V84.md 及 V84 实验目录。密度继续封存，无科学下载、模型运行、评分、轨道传播或对外发信。下一步优先验收同版数据和质量资料并闭合 ZG。

## 2026-12-03 V85 Swarm-A 轨道参考质量与 ZG 登记

项目轨道环境与 Python -B 执行 ESA 精确目录核对、无登录六份 ZIP 获取、独立 CRC/SHA/XML 和冻结 GPS 到 UTC 校验。两份 0201 COM 均 8640 个 10 s P/V；SP3AVAL 页 8 SLR 图注分别 −0.2±0.2 cm 与 −0.5±2.8 cm。DNSAVAL 只审结构和图例，历史目录无 DNSAACC/TDAAVAL 目标日配对。0504 输出点与 ZG 外部基准仍未验证，控制点 0；2022 单年仅设计。V37 和 V83 协议保持，未运行模型、评分、轨道传播或解封密度。入口 reports/THERMOSPHERE_SWARM_REFERENCE_QUALITY_AND_ZG_REGISTRATION_V85.md。

## 2026-12-03 V86 SLR 轨道证据与 ZG

核验 V85 文件和真实 SP3AVAL 页 6–9；公开 EDC 两日 CRD v1 共 56,073 字节，28/244 条正常点，经 SHA、系统编号及会话清单独立复核。项目轨道环境 Python -B 执行 0201 留点，无测距复算、密度解封、轨道传播或对外联系。ZG 未找到权威外部零面或合格控制点；V2.2 咨询包待人工审核。下一步闭合测距配置、SLR 星历对应和模型外部控制点。入口 reports/THERMOSPHERE_SLR_TO_COM_TRACEABILITY_AND_ZG_DATUM_V86.md。

## 2026-12-03 V87 Swarm-A 双程激光测距准入

在项目轨道环境独立解码两份 V86 CRD v1，核对 272 正常点、16 会话和光学气象条件。取得 ITRF2014/SLRF2020 与站点日志和精确两日 0601 姿态/动力学。完成原生 COM 发射历元插值方法差，未启用反射时刻物理复算。有效 O−C 均为 0。保留 V37/V83、ZG、密度封存，无传播、模型或外部发信。详见 reports/THERMOSPHERE_SLR_PHYSICAL_RANGE_VALIDATION_V87.md。

## 2026-12-03 V88 Swarm-A SLR 参考链闭合审查

检查 12 个 ESA 精确目录窗口和两日交付 HDR；获取 Circular T 402/414 与 ESA 算法说明。核验 16 会话时钟实现、18 行历元传播候选、272 点姿态/时间/气象准入。正式 O−C 未计算，0/8 历史系统点准入；同历元气象 192，双侧包围 61，缺包围 19。保留 V37/V83、ZG、密度封存，无传播、模型或对外联系。待 ESA/TU Delft 和 ILRS/站方补充确切星历、留出、钟偏、偏心与目标校准证据。详见 reports/THERMOSPHERE_SLR_REFERENCE_CHAIN_CLOSURE_V88.md。

## 2026-12-03 V89 ILRS 官方 UNE 与参考点审计

获取官方 UNE SINEX 113246 字节，按 SOD、DOMES、点代码和有效期完成 16 个站日匹配。运行 audit_ilrs_eccentricity_v89.py 和现有轨道环境 verify_ilrs_eccentricity_v89.py，独立复核 16 会话与 272 点，重建 8 站的静态轴交点。瞬时 IGb14 和会话光学、计时、SLR 独立性仍未闭合。O−C 0，未传播、积分、接触密度标签或外部联系。咨询草稿待人工审阅。详见 reports/THERMOSPHERE_ILRS_STATION_REFERENCE_REASSESSMENT_V89.md。

## 2026-12-03 V90 2022 单年主线工程

用项目轨道环境运行 run_native_forecast_v90.py 和 test_native_forecast_v90.py。复核 V51 资产及 V83 冻结 SHA，运行 18 个合成方法×时效输出、1188 指标行和 14 项测试。原 V69 worker 对照及独立指标、时间隔离和 ZG 拒绝验证通过。GFZ 两个日窗仍缺，人工交接见 V90 实验目录。未解封、评分、积分、训练、传播或对外发信。下一阶段仅可在单独授权下验证已暴露开发窗。

## 2026-12-03 V91 公司核心主线端到端实验

项目轨道环境 CPU 执行 scripts/run_end_to_end_orbit_v91.py 和 scripts/analyze_end_to_end_orbit_v91.py。Jan4 06:59:52–12:59:52 UTC 五组共同 H6/RK45 Tight，精确同 SP3 原生初态。前置真实 720 点独立固定 TIE 与 Direct 校正，两组全窗均恶化；未来 720 点与校正严格隔离。NRLMSIS 23.21 m、原始 TIE-GCM 33.42 m、Direct 35.47 m 轨道 RMS。主流程 3083.4 秒、332.2 MiB；SGP4 同期 TLE 缺。无新 TIE/AI 计算和封存读取。独立复核通过。已追加战略和科学遗留台账，后续优先第二日期和同任务效率对照。

## 2026-12-04 V92 第二日期真实观测校正与六小时轨道复验

项目轨道环境，CPU 单线程，执行 `scripts/run_end_to_end_orbit_v92.py`、`scripts/analyze_end_to_end_orbit_v92.py` 和 `tests/test_end_to_end_orbit_v92.py`。3 月 24 日 06:59:52–12:59:52 UTC 五组共同 H6/RK45 Tight 全窗完成，每组 8,666 次 RHS，361 个参考历元。历史和未来各 720 记录，冻结的 TIE/Direct 乘数 1.1007577843/1.1257872248。主流程 2,983.7 s，峰值 330.4 MiB，无重试。独立重读原始 SP3 和 CDF 许可切片，复核 60 行密度指标及五组轨道/RAC，7 项定向测试通过。首次测试入口缺 pytest，改用环境自带 unittest，未安装依赖。SGP4 无同日合法 TLE。

校正 TIE-GCM 的密度 RMSE 增 14.51%、轨道 RMS 降 13.89%；Direct 校正两者降 41.75% 和 12.93%。原始 NRLMSIS 全窗轨道 RMS 79.31 m，原始 TIE-GCM 82.81 m。两日期校正效果反转，工程 M2 第二日期复验完成。M3 同机同任务效率和 M5 正式验证待验收。V37/V83/ZG 和保护数据门禁维持。详见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V92.md。

## 2026-12-04 V93 多日期窗口和校正时效审查

V93 在 V91/V92 已保存轨迹与暴露结果上完成时效复算，120 行密度、60 行轨道，5 个测试通过。冻结三份 2023-03-21/22/23 候选，因匹配作者场和 Direct 时域缺口，完整准入 0/3。03-23 优先补齐 04–13 UTC 后经授权复验。M3 统计口径已登记，正式科学门禁维持。详见 reports/END_TO_END_CALIBRATION_HORIZON_STABILITY_V93.md。

使用项目轨道环境运行 `python -B scripts/audit_multidate_v93.py` 和 `python -B tests/test_audit_multidate_v93.py`。未新增传播或推理。校正全窗轨道收益跨日期反转，03-24 TIE-GCM 后段密度恶化与轨道改善并存。候选只读取非密度元数据，未开封标签。

## 2026-12-04 V94 Mar23 补齐作者场与 GPU 准入

V94 已获取并验收 2023-03-23 04–13 UTC 十个作者小时场，34 次 HTTP 206，共读取 20.73 MiB。Direct 原权重和前缀 SHA 已核验，当前会话 CUDA 设备数为 0，续推、校正和 B–F 均未启动，M2 第三日期未完成。参见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94.md。

项目 .venv310 运行 `python -Bu scripts/run_end_to_end_orbit_v94.py --acquire`、`python -B scripts/analyze_end_to_end_orbit_v94.py`、`python -B tests/test_end_to_end_orbit_v94.py`。下载与核验 74.95 s，峰值 RSS 1,196.52 MiB。5 项测试通过。未读取观测密度，未修改 V91–V93。

## 2026-12-04 V94-GPU-R1 续跑准入

V94-GPU-R1 复核：容器 CUDA 设备仍为 0，无已授权 4090D 通道。作者预处理、前缀及十个目标小时 CPU 输入毒化通过，4 项测试通过。正式推理、校正及 B–F 未启动，正式一次性锁未签发。见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94_GPU_R1.md。

在 .venv310 运行 `python -Bu scripts/resume_end_to_end_orbit_v94_gpu.py --preflight` 与 `python -B tests/test_end_to_end_orbit_v94_gpu_resume.py`。预检 3.23 s，峰值 RSS 1,136.01 MiB，未读取观测密度或下载数据。原始 V94 收据和报告保持逐字节不变。

## 2026-12-04 V94-GPU-R2 Direct 十步续推工程验收

V94-GPU-R2 已实现 Direct 十步正式续推入口。两套 CPU 模拟各 10 步，未来物理毒化结果逐元素一致，104 项测试通过。实际 GPU forward、观测读取和轨道传播均为零，正式锁未签发。第三日期仍等待授权 RTX 4090D。参见 reports/END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94_GPU_R2.md。

使用 .venv310 运行 `python -Bu scripts/run_fourcastden_direct_resume_v94.py --dry-run` 与两组 unittest discovery（`test_fourcastden*.py`、`test_end_to_end_orbit_v94*.py`）。Mock 3.54 s、804.27 MiB。沿用作者绝对状态反馈及目标小时辅助条件，保留前缀和所有历史产物。正式执行说明 docs/V94_DIRECT_RESUME_GPU_HANDOFF.md。

## 2026-12-10 V95 Swarm 观测密度回放

V95 已建立 DNSAPOD 沿轨回放与 NRLMSISE-00 同轨回放，722 条观测节点有效，四组各完成 RK45/DOP853 600 秒预检。E1–E1R 微米级配对敏感性为 37.49%，超过冻结 1% 门槛，六小时未启动。短窗 E3 较 E1R 轨道 RMS 增 0.01846%，不可外推。见 reports/SWARM_OBSERVED_DENSITY_RK45_REPLAY_V95.md。

执行 `python -Bu scripts/run_swarm_density_orbit_replay_v95.py`、`python -Bu scripts/analyze_swarm_density_orbit_replay_v95.py` 和 `python -B tests/test_swarm_density_orbit_replay_v95.py`。6 项测试及八条短轨独立复核通过，短弧和输出诊断合计 232.24 s、峰值 RSS 159.83 MiB。保留失败锁，不重试，未启动 GPU 或 TIE-GCM。

## 2026-12-10 V96 Swarm 密度回放六小时验证

V96 完成 3 月 24 日 E1/E1R/E3 与 1 月 4 日 E1R/E3 五条六小时 RK45，另完成 3 月 24 日两条 DOP853。E3 相比 E1R 的六小时 RMS 分别增 3.68% 和 89.93%，两日首小时有改善。V95 次要未分辨记录保留，正式门禁保持。见 reports/SWARM_OBSERVED_DENSITY_RK45_REPLAY_V96.md。

使用 .venv310，执行 `python -Bu scripts/run_swarm_density_orbit_replay_v96.py --long-dop853`、`python -Bu scripts/analyze_swarm_density_orbit_replay_v96.py` 和 `python -B tests/test_swarm_density_orbit_replay_v96.py`。主运行 6,001.24 s、峰值 RSS 157.47 MiB，独立复核七条轨迹和 21 行累计指标，五项测试通过。3 月配对 RK45/DOP853 敏感性 5.04 µm，保留锁和本地原始日志。

## 2026-12-10 V97 Swarm 轨道误差归因

V97 离线复算 V96 两日期轨迹及 722 个共同 SP3 状态。密度交换的近圆轨道线性响应复现实际六小时沿轨差：1 月 −29.50 对 −29.40 m，3 月 −6.65 对 −6.65 m。首小时抵消共同偏差，后段同向叠加；真实气动及遗漏力对绝对误差的贡献仍不可识别。无新增传播。报告 reports/SWARM_ORBIT_ERROR_ATTRIBUTION_V97.md。

运行 `python -Bu scripts/analyze_swarm_density_orbit_replay_v97.py` 和 `python -B tests/test_swarm_density_orbit_replay_v97.py`。离线约 20.9 s、四项解析测试通过。固定 SP3 阻力差、RAC、分段强迫、k_B 扫描及误差预算入库。保护 V95/V96 的数值门槛、执行锁和历史结果。

## 2026-12-10 V98 同一 TLE 初态的 SGP4／RK45 对比

.venv310 CPU 环境，执行 `python -Bu scripts/run_swarm_sgp4_rk45_comparison_v98.py DATE`（2023-03-24、2023-01-04 各一次）、`python -Bu scripts/analyze_swarm_sgp4_rk45_comparison_v98.py`、`python -Bm unittest discover -s tests -p test_swarm_sgp4_rk45_comparison_v98.py`。两项测试通过。两日六条迹线均覆盖 361 个 SP3 精确历元，三组同日初态逐元素一致。RK45 每组 8,666 次 RHS，571.62–606.60 s。两日 SGP4 六小时 RMS 分别为 1,761.88 和 673.87 m，均低于两组 RK45；Swarm 回放相比经验密度 RK45 在 3 月改善 2.34 m、1 月恶化 11.75 m。

TLE 历史发布时间未核实。C 使用起点后的观测，保留回放标签与全部正式门禁。轻量指标和图见 results/swarm_sgp4_rk45_comparison_v98/，本地大轨迹与日志保留于对应 data/raw 目录。报告 reports/SWARM_RK45_VS_SGP4_COMPARISON_V98.md。下一轮优先比较因果密度基线，不自动启动。

## 2026-12-10 V99 Swarm-A 时间因果密度预测

使用 .venv310 CPU，依次执行 `python -Bu scripts/run_swarm_causal_density_forecast_v99.py`、`python -Bu scripts/analyze_swarm_causal_density_forecast_v99.py`、`python -Bu scripts/diagnose_swarm_temporal_density_v99.py freeze` 和 `python -Bu scripts/diagnose_swarm_temporal_density_v99.py evaluate`。两日期仅以 360 个 t0 前密度点生成预测，封存 SHA 后独立评分；四项定向测试通过。两日首小时 Persistence 空间覆盖分别为 113/120、114/120；六小时 177/720、176/720。第二圈空间不支持两点外推。未新运行 RK45，V98 A/B/Oracle 只读作参考。探索性纯时间诊断两日六小时 Persistence 相对 RMS 分别 17.97%、44.21%，低于两个同口径趋势基线。

DNSAPOD 产品延迟约 21 天，起点实际可用性未核实。正式门禁不变。报告 reports/SWARM_CAUSAL_DENSITY_FORECAST_V99.md。后续建议冻结当时可用驱动并验收三维场覆盖，再开展传播；本轮停止。

## 2026-12-10 V100 三维冻结密度 RK45

.venv310 CPU，执行 `python -Bu scripts/run_swarm_3d_density_orbit_v100.py baseline`、`python -Bu scripts/run_swarm_3d_density_snapshot_v100.py METHOD`（C/D/E/F 各一次）、`python -Bu scripts/analyze_swarm_3d_density_orbit_v100.py` 及定向 unittest，四项通过。2023-03-22 18:00:02 UTC 两基线、四三维情景完成 21,600 秒。四组三维 2,161/2,161 参考探针有效，实际含诊断查询 36,108/36,108 有效。局部 120 秒 RK45/DOP853 位置最大差 2.913 µm。六小时 RMS 为 A 709.39、B 629.26、C 611.84、D 611.10、E 610.43、F 614.24 m。RK45 654.5–666.4 s，SGP4 0.177 s。

预测只使用获准单帧或两历史帧，未使用未来密度或启动 TIE-GCM，正式 ZG 与真实气动门禁保持。完整结果见 reports/SWARM_3D_DENSITY_ORBIT_V100.md。停止本轮。

## 2026-12-10 V101 S7 第二窗口和驱动审计

.venv310 CPU，运行 `scripts/run_swarm_3d_density_orbit_v101.py prepare/B/C`、`scripts/audit_swarm_3d_drivers_v101.py`、`scripts/analyze_swarm_3d_density_orbit_v101.py`（均 python -Bu）。四项定向测试通过。2023-03-21 06:59:52 UTC 同 TLE 初态三组六小时均完成，S7 仅用 06:50 record 16，9,027/9,027 查询有效，120 秒 RK45/DOP853 最大位置差 2.780 µm。六小时 RMS 为 A 618.11 m、B 1681.75 m、C 1659.78 m；相对 B 降 21.98 m（1.31%），相对 A 恶化。耗时 A 0.206 s、B 659.41 s、C 673.53 s。B/C 均有跨起点的归档驱动依赖，正式门禁保持。报告 reports/SWARM_3D_DENSITY_ORBIT_V101.md。实验停止，不启动下一轮。

## 2026-12-10 V102 FourCastDEN 同 TLE 初态联合对照

.venv310 CPU，执行 `scripts/run_swarm_ai_density_orbit_v102.py prepare/B/C/D/E`、`scripts/prepare_swarm_ai_fields_v102.py C/D`、`scripts/analyze_swarm_ai_density_orbit_v102.py`（均 python -Bu）和三项定向测试，通过。A 复用 V98，四个 RK45 各一次传播 21,600 s、8,666 次 RHS，覆盖全部 361 个历元。06:00 作者快照与 Direct 预测自身 ZG 通过2,161点；D 短例最大差 2.616 µm；以720条历史 DNSAPOD 复算校正乘数 1.12578722478176。720未来密度配对全部有效。

A–E 六小时累计 RMS 为 1761.88 / 2231.47 / 2214.21 / 2205.89 / 2216.45 m。校正使密度 RMSE 下降 41.75%，轨道 RMS 增 10.56 m。CPU 传播 659.90–674.97 s，GPU forward/TIE 积分均零。报告 reports/SWARM_AI_DENSITY_ORBIT_V102.md。正式门禁保持，停止本轮。

## 2026-12-10 V103 FourCastDEN 第二日期同初态复验

.venv310 CPU；运行 `scripts/run_swarm_ai_density_orbit_v103.py prepare/B/C/D/E`、`scripts/prepare_swarm_ai_fields_v103.py C/D`、`scripts/analyze_swarm_ai_density_orbit_v103.py`（均 python -Bu）和三项定向测试。A 复用 V98，B–E 各一次六小时 RK45，全部 8,666 RHS、361历元。720历史点复算校正量 0.9934046244395989，未来720密度共同样本有效。A–E六小时 RMS 673.87 / 1499.91 / 1514.97 / 1516.93 / 1517.23 m。CPU传播663.78–674.34 s，无GPU/TIE新运行。

四种已有初态情景的有符号分解完成。3月校正位移在 SP3 初态抵消旧沿轨误差，在 TLE 初态同向叠加；1月两种初态均叠加。报告 reports/SWARM_AI_DENSITY_ORBIT_V103.md 及公司摘要。正式门禁和历史记录保持，停止本轮。

## 2026-12-10 V104 TLE 历史短弧适配

- 目标与执行。使用固定 −90 至 −30 分钟历史 SGP4 伪观测拟合六维初态，−30 分钟至 t0 留出，两日期各新增 B1/D1 各一次 RK45 六小时传播。保留首条命令导入错误日志，修正前尚未计算。独立评分仅在轨迹完成后执行。
- 环境与命令。项目 .venv310 CPU。使用 `python -Bu scripts/run_swarm_orbit_initial_adaptation_v104.py DATE prepare|B1|D1`，及独立 `audit_swarm_orbit_forces_v104.py`、`analyze_swarm_orbit_initial_adaptation_v104.py`。完整参数见 experiments/swarm_orbit_initial_adaptation_v104/README.md。V104 定向 unittest 3 项通过。
- 实测。3 月 D0→D1 六小时 RMS 2205.89→2073.99 m，1 月 1516.93→3361.70 m。有效 RHS 34664/34664；单次适配与传播共 1067.73–1078.29 s。离线气动、质量和遗漏力预算见 results/swarm_orbit_initial_adaptation_v104/force_budget.csv。正式门禁保持。
- 结论与下一步。短弧拟合改善历史相容性，未来收益反转。保留 SGP4 与 TLE 瞬时初态，下一次经授权的实验优先选择高阶静态重力单因素对照。报告 reports/SWARM_ORBIT_INITIAL_ADAPTATION_V104.md。

## 2026-12-11 V105 EGM2008 高阶截断单因素复验

- 在原 TLE 瞬时初态、冻结 NRLMSISE-00 和 H6 其他设置不变的条件下，完成两条六小时 B90 轨迹。官方 Range 读至90阶末项，实际保留 440,120 字节。40阶回归、SHTOOLS、解析极点、120秒双积分器和4项定向测试通过。
- 项目 .venv310 CPU。运行 `scripts/prepare_high_degree_gravity_v105.py`、`scripts/run_swarm_high_degree_gravity_v105.py validate/short/DATE`、`scripts/analyze_swarm_high_degree_gravity_v105.py` 和 `scripts/audit_swarm_aerodynamics_v105.py`（均使用 python -Bu）。GCC 与环境见 experiments/swarm_high_degree_gravity_v105/README.md。首次预检气动对象参数错误已更正并保留日志，未影响正式传播。
- 3月和1月六小时累计 RMS 分别为 2233.55 m 和 1504.55 m，比40阶增加 2.08 m 和 4.64 m。两条 8,666 RHS 均通过完整性检查，传播 449.00–455.61秒，峰值 164.64 MiB。3月 ESA 两份 0601 文件已核验，质量 400.345–400.447 kg，原机动码和实际气动仍待落实。
- 保留现有40阶对照及SGP4，后续优先独立核验起点轨道信息和同期气动、机动证据。M5 门禁保持。本轮停止。报告 reports/SWARM_HIGH_DEGREE_GRAVITY_V105.md。

## 2026-12-11 V106 独立初态准入及统一传播

- 下载两日期的官方 MOD 0601 并验证 CRC 与 SHA，实际 ZIP 共 8,667,745 字节。两份是 2025 年重处理，且精确文件名均为评价 SP3 HDR 所列输入。未取得合格 I1；本轮没有运行 B1/D1，采用原生 SP3 t0 的 I2 诊断。
- .venv310 CPU。运行 `scripts/acquire_swarm_initial_sources_v106.py`、`scripts/run_swarm_initial_state_comparison_v106.py prepare`、`scripts/audit_swarm_initial_sources_v106.py`、两日期 `scripts/run_swarm_initial_state_comparison_v106.py DATE B2|D2` 和 `scripts/analyze_swarm_initial_state_comparison_v106.py`（均 python -Bu）。编译40阶完整力与120秒回归通过，Hill 定向测试3项通过。
- 3月 I2 B/D 六小时 RMS 66.43/97.12 m，1月14.82/35.47 m；仅改变初态带来 95.60%–99.01% 改善，但 Direct 在两日六小时均落后经验密度。四条合计34,664次有效RHS，单条443.0–449.5秒，峰值192.73 MiB。
- 初态提升是两窗高收益方向，理想诊断无法证明业务优于 SGP4。下一步优先核验独立起点 P/V 的截止可用性及误差证据。保持正式门禁，V106 到此结束。报告 reports/SWARM_INITIAL_STATE_COMPARISON_V106.md。

## 2026-12-11 V107 FAST 产品准入与质量灵敏度

- 实际发现 ESA FAST GPSxNAV 和 MOD，核验 2026-06-13/14 两对原件和最终 SP3，均有361个参考历元及同期辅助数据。发布凭证与坐标和参考点缺口保持。两窗 GFZ 2026-05-09 Fobs=-1，未补值。业务/条件导航六小时传播均未准入。
- `.venv310` CPU 实际运行七个入口，包含目录审计、档案获取、GFZ、产品及气动审计、新质量传播和独立复算。完整命令见 experiments/swarm_operational_initial_state_v107/README.md，3项定向测试通过。
- 新 2023-03-24 六小时质量试验在原始 TLE 状态上以固定400.4 kg对照400 kg，合计8,666 RHS，工作进程447.43 s、峰值163.05 MiB。六小时 RMS 2231.46654→2231.35673 m，沿轨终点变化−0.29096 m。逐时实测质量门禁不变，固体潮延期。
- 下一步优先前瞻保存 FAST 到达与可用驱动证据，正式门禁保持。报告 reports/SWARM_OPERATIONAL_INITIAL_STATE_V107.md。本轮停止。

## 2026-12-11 V108 FAST 前瞻接收及因果冻结构建

- 实际接收覆盖 12 月 10 日 19:28:21 至 12 月 11 日 03:24:21 UTC 的最新共同切片 NAV/MOD 0602。核验 28,561+28,561 原生 P/V、CRC/SHA、GPS/HDR 时间及 HTTP 证据，原件共 11,375,317 字节，接收目录处理 131.53 s。时钟内核两次 TIME_ERROR，发布时间继续为空。
- .venv310 CPU 实际执行 collect_swarm_operational_inputs_v108.py、audit_swarm_driver_sources_v108.py、verify_swarm_prospective_intake_v108.py（均 python -Bu）及9项定向测试。逐分钟跨日因果驱动、时钟/初态冻结和完整速度回转通过。第一次 ZIP 核验缺 Path 导入，修正后用原下载体继续。命令见 experiments/swarm_operational_initial_state_v108/README.md。
- NOAA 当期45日报告实测时间覆盖，短期三小时为 Kp，当前无已验收未来 ap 和 Fobs 约定。GFZ 旧缺测日期复核，17 UTC 加拿大观测未代入原协议。EOP 至 2026-09-11，参考点及最终 SP3 未闭合。
- 仅冻结协议 SHA，无正式 t0、B0–B3 或轨道结果，正式 RHS=0。后续优先具备 UTC 误差界的前瞻 FAST/TLE 接收，以及同时冻结 EOP 和因果天气。报告 reports/SWARM_OPERATIONAL_INITIAL_STATE_V108.md。

## 2026-12-11：V109 FAST 输入准入与因果驱动

- 目标：在继承 V108 的条件下闭合共同起点输入。
- 执行：两次只读 adjtimex 查询，官方 NOAA Kp 对照、IERS EOP 和 ESA 最终 SP3 目录核验。
- 结果：两次 TIME_ERROR，未接收新 FAST/TLE。24 个预报桶完成 ap 换算，EOP 数值覆盖诊断区间，最终 SP3 未发布到相应窗口。B0–B3 未运行，RHS 0。
- 环境及验证：.venv310，单线程 CPU；python -B -m unittest discover -s tests，筛选 test_swarm_operational*，15 项通过，约 1.90 秒与 210316 KiB 峰值 RSS。
- 入口：experiments/swarm_operational_orbit_v109/、scripts/audit_swarm_operational_orbit_v109.py、reports/SWARM_OPERATIONAL_ORBIT_V109.md。
- 下一步：在已授权、可信授时主机上同步接收并记录各输入的最迟可信可用时间。

## 2026-12-11：V110 可信 UTC 接收链

- 目标：闭合统一起点输入。实现 Linux 只读授时预检、接收误差界、60 秒余量检查与完整预报桶验证。
- 实际：当前主机未通过预检，FAST/TLE 未下载。NOAA 两种 45 天载荷逐日一致，EOP 状态标记复核，ESA SP3 目录仅查尾页。未冻结 t0，无轨道传播，RHS 0。
- 验证：.venv310、单线程 CPU，python -B -m unittest discover -s tests 筛选 test_swarm_operational*；结果和资源见 experiments/swarm_operational_orbit_v110/verification.json。
- 后续：需要已授权、具有可信 UTC 参考源的主机；详细阻塞见 reports/SWARM_OPERATIONAL_ORBIT_V110.md。

## 2026-12-11：V111 授时成功路径与接收事务

- 修复真实 14 列 tracking 及 10 列 sources，增加事务授时与完整性收据和主机运行手册。
- 主机身份与 V110 相同，无授时接入授权，未重复无效预检或请求新输入，t0 未冻结。
- .venv310 单线程，python -B -m unittest discover -s tests 筛选 test_swarm_operational*，31 项通过。V108 两份已有 FAST P/V 离线复核通过，含验证约 4.33 秒。传播与 RHS 均为 0。
- 下一步由授权主机提供可信源和预算，参见 docs/TRUSTED_INTAKE_V111_RUNBOOK.md。

## 2026-12-11：V112 Swarm-A 历史工程窗口

- 按五候选最早合格规则冻结 2026-06-21 04:33:02 UTC，使用归档 TLE、definitive GFZ、冻结 IERS-B、同日 SP3COM。
- 保留两个 FAST 产品的原件及 P/V 审计；框架和参考点门禁未闭合，B1/B2 未运行。B4 未运行。正式业务路线等待外部证据。
- .venv310、单线程 CPU。按独立 prepare、B0、B3、analyze 入口执行，见 experiments/swarm_historical_fast_orbit_v112/README.md。
- 两次六小时正式传播完成。RK45 六小时 RMS 684.50 m，SGP4 773.55 m；终点分别 1116.45 m 和 404.66 m。独立指标复算与三项定向测试通过，详见 reports/SWARM_HISTORICAL_FAST_ORBIT_V112.md。

## 2026-12-11：V113 Swarm 历史密度校正增量

- 继承 V112 六小时窗、共同初态、驱动、参考和存量 B0/B3。下载同日 DNSAPOD 0301，预登记 3 小时标定，360 对冻结倍率 0.948357。
- B4 单次六小时正式传播和独立评分：密度 RMSE 下降 13.22%，累计轨道 RMS 681.92 m（比 B0 低 0.376%），终点 1109.51 m；命令与时间隔离记录见 experiments/swarm_density_initial_increment_v113/README.md。环境 .venv310 单线程。
- FAST MOD 实物和官方产品定义未闭合输出物理点和六维桥，B2 未运行。ESOC 英文询证稿已留档，未发送。
- 解读和资源见 reports/SWARM_DENSITY_INITIAL_INCREMENT_V113.md，正式前瞻门禁保留。

## 2026-12-11：V114 两日重复验证

- 继承 V112 的两个预登记起点、V113 密度校正规则及统一动力学。新增两日 B0/B3/B4，共六次正式传播，同日 SP3 独立评分；6 月 21 日只读复用。
- 两新窗密度 RMSE 分别降低 43.78% 和 33.53%，B4 相对 B0 六小时累计 RMS 分别降低 3.21 m 和 3.20 m。校正 RK45 仅在 22 日六小时累计和终点均优于 SGP4。
- .venv310 单线程顺序执行，四条 RK45 各 8666 RHS；10 项定向/回归测试及独立评分复算通过。修复启动前配置接口和 UTC 解析问题，并修复事后评分收据变量名；没有正式传播重试。
- 命令、资产业绩和限制见 experiments/swarm_multiday_density_orbit_v114/README.md、reports/SWARM_MULTIDAY_DENSITY_ORBIT_V114.md。建议优先闭合高质量初态，再用非相邻窗口复验。


## 2026-12-12 V115

核验九条历史轨迹 SHA，核查 FAST MOD 产品级参考点及替代导航源，按归档收集时间审查历史 TLE。使用 .venv310 单线程，经 run_swarm_initial_efficiency_v115.py 完成 600 s 预检及 P0/P1 各一次六小时传播，后以 analyze_swarm_initial_efficiency_v115.py 核验并评分。RHS 8666→7448，完整耗时下降 12.85%，最大位置差 2.406 mm，保留 15 s 基线。10 项定向与回归测试通过。初态未准入，07-07 和 07-21 仅登记。复现命令、环境、数据和验证收据见 experiments/swarm_initial_efficiency_v115/README.md。下一轮优先完成独立初态证据及完整流程计时。


## 2026-12-12 V116 非相邻历史窗口与坐标变换复用

核验两日 ESA SP3COM/DNSAPOD、预起点归档 TLE、GFZ、IERS-B 与闰秒，两个窗口均精确匹配 361 个 SP3 历元。执行 7 月 7 日 B0/B3/B4 和 7 月 21 日 B0/B3。后者 B4 只有 59/360 有效样本、跨度 1,740 秒，按冻结门槛跳过。7 月 7 日密度 RMSE 降 37.17%，轨道累计 RMS 增 1.72 m；7 月 21 日共同初始位置残差 14.04 km。六月时间协议及既有结果未修改。

在 .venv310 单线程执行 run_swarm_nonadjacent_validation_v116.py 的 probe、short、P0、P2 及独立分析。配对轨迹、RHS 日志 SHA 完全相同；RHS 完整变换 17,332→8,666，完整耗时 452.697→243.127 s。47 项定向与回归测试通过。保留 UTC 后缀预检失败收据。命令、资源、摘要和数值门槛见 experiments/swarm_nonadjacent_validation_v116/README.md 及 V116 报告。后续优先用新窗口复核缓存，并取得高质量初始状态证据。


## 2026-12-12 V117 初态溯源与缓存跨窗口复验

在 .venv310 核对两日冻结轨迹、SatChecker、原始 SP3 与 EOP/闰秒。以 run_swarm_initial_state_diagnosis_v117.py 只读复算 07-21 初始 RAC、元素、时间和独立坐标转换。两日 TLE 龄期约 10 小时，07-21 使用同一 TLE 在 04:20 初始残差约 498 m，06:00 达 14.04 km。取得当日 ESA SC_ADYN/STRAATT 0602，名义推力记录与相位漂移相符，机动类型与净冲量待官方事件证据。

在逻辑 CPU 30 单线程，swarm_frame_benchmark_v117.py 顺序完成两次短弧及两条六小时性能轨迹，450.192→242.088 s，完整耗时降 46.23%，全轨迹与逐 RHS 日志 SHA 对齐 V116 B0。原 47 项与新 6 项全部通过。保留 V116 历史结果和 B4 阻塞，不新增科学六小时轨迹。更新 FAST 双产品询证稿，未发送。复现入口和验证见 experiments/swarm_initial_state_diagnosis_v117/README.md。下一步先取得事件与 FAST 产品级证据。


## 2026-12-12 V118 Swarm-A 机动证据和参考血缘

核查 ESA DISS 公开根目录、L1B 全任务和最新基线、HIGHWAY Native STAC。未找到 STRAATT 明确引用的 AUXAORBMAN 0732 原件或版本配套代码字典，正式事件及净冲量保持未知。已准备 ESOC 询证稿，未发送。复核两份 0602 平台产品，21601 对 UTC 严格起点前匹配，配对非零名义力 5576 条均对应原码 2。原码段延续至 06:15:14，但未作为机动结束时间。

下载并校验同日 KIN/VAL，精确 UTC 对齐 2100 个历元，COM/KIN 三维差 RMS 2.41 cm，主名义推力时段 4.19 cm；起点两解对原 TLE 的沿轨残差均约 13.81 km。VAL SLR 图日标注 −14.6±11.9 mm，图上未见主活动窗覆盖。初次 UTC 导出亚微秒误差和平台时间戳实际抖动均完成只读修正，保留失败及中间产物。环境 .venv310 单线程，V116/V117 原 53 项与 V118 新 7 项通过，无新增传播、实际 Δv 或事件参数估算。入口见 experiments/swarm_maneuver_evidence_v118/README.md。下一步由 ESA/ESOC 提供 0732/AD05、确切执行记录和校准矢量。

## 2026-12-12 V119 Swarm-A 机动外部证据

- 沿官方目录链接核对 53 个 DISS 分支和 HIGHWAY Native STAC，保留原始响应 SHA，目标 AUXAORBMAN 0732 及 AD05 适用编码表未取得。核对 0602 CDF、CPF 归档和两条 SLR 法向点收据。官方事件、力矢量和 Δv 未确认。
- 命令与环境：使用 .venv310 和 CPU，执行 scripts/audit_swarm_maneuver_catalogue_v119.py、scripts/assess_swarm_maneuver_evidence_v119.py、unittest discover 和 V116–V119 定向回归。
- 验证：定向 67 项通过，旧全量 1,013 项有 10 个环境或夹具错误，V118 已发布哈希清单通过。新增传播 0 次。结果与收据见 experiments/swarm_maneuver_external_evidence_v119/。
- 决策：机动重建保留 BLOCKED，准备未发送的英文询证稿及附件，等待 ESA/ESOC 补齐执行记录、标定和独立六维状态。

## 2026-12-12 V120 Swarm 轨道预测主线

- 在 .venv310 单线程用 scripts/diagnose_swarm_mainline_v120.py 重算两日冻结起点 GCRS/RAC，核验原始 TLE、SP3 与初态 SHA、GPS 原生历元和 EOP。07-21 残差 14.042 km，沿轨占平方范数 96.67%，实际机动归因保持 UNKNOWN。
- 提交来源和窗口准入矩阵。无合格新窗口，未开展正式轨道对照。V119、FAST、B4 门禁保留。
- unittest discover 全量 1,022 项，复现 V119 同一组 10 个历史错误，V120 定向 2 项通过。MPI 独立编译探针确认包装器在当前 PATH 找不到配置编译器。V118/V119 哈希均通过。执行入口、收据与最小输入见 V120 报告和实验目录。

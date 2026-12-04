# V94 2023-03-23 六小时复验准备与执行门禁

**状态 `BLOCKED_GPU_UNAVAILABLE`。** 2023-03-23 04–13 UTC 十个作者小时场已验收。当前进程不可访问 CUDA 设备，Direct 续算和端到端第三日期复验未启动。

## 作者场与前缀验收

使用 [Zenodo 21859635 官方记录](https://zenodo.org/records/21859635) 对应的 18,149,758,909 字节 `2023.zip` 内容端点。Range 读取目录，与已保存中央目录逐个核对名字、压缩大小、解压大小、压缩方法和 CRC32，并记录成员偏移。只取授权的 04–13 UTC 十个成员。34 段请求全部 HTTP 206，逐条 Content-Range 和长度一致，共读取 **21,738,364 字节（20.73 MiB）**，预留上限计数 21,738,398 字节，低于 32 MiB。解压 CRC32、落盘 SHA256 和独立复核全部通过。原件保存在 V94 的项目数据目录。

04–13 UTC 十个新场分别验证 14 个变量及数组维度、单位契约、有限值、正 DEN/TN/TLBC 和严格递增的 ZG。00–03 UTC 四个既有作者场只读复用，也通过同一检查。NPZ 的 UTC 来自官方命名。三维物理字段的单位取作者 `utils/YParams.py` 中的 `UNIT_VARS`，其余取既有下边界和空间天气合同。作者场的文件及物理数组完整性已通过，Map A 沿轨插值适用性仍待第三日期检查。 [小时场表](../results/end_to_end_orbit_prediction_v94/author_hourly_acceptance.csv) · [Range 收据](../experiments/end_to_end_orbit_prediction_v94/range_receipt.json)

Direct checkpoint、配置、三状态预测前缀和 03 UTC 作者场 SHA 全部匹配。旧预测前缀形状为 `(1,3,171,36,72)`，归一化状态有限，解码 DEN 为正。03 UTC 保存的预测状态已锁定为未来续算的起点。不得使用 03 UTC 作者物理状态替换它。对照作者推理与既有反馈审计，171 个物理通道从上一状态反馈，目标小时供应 6 个辅助通道和 4 个条件标量，仍是 CONDITIONAL_HINDCAST。新增十步的逐步反馈、未来物理真值毒化和 01–13 UTC 全序列验收尚未执行。 [输入身份](../experiments/end_to_end_orbit_prediction_v94/input_identity.json)

## 传播与评价准入

- 用户列出的 SP3 目录没有 3 月 23 日那一天。实际使用 V93 登记的 `data/raw/orbits/swarm_a/extracted` 下同名文件，SP3/HDR 的 SHA 与指定值完全一致。冻结 GPS→UTC 和 HDR 锚点复核通过，原生起点 **06:59:52 UTC**，终点 **12:59:52 UTC**，有 361 个精确参考历元。H6 配置 SHA 和冻结 GFZ 驱动 SHA 与指定值一致。A 缺合法同期 TLE。
- 0301 文件 SHA、UTC 时间轴、kg/m³ 单位和两段各 720 个 flag=0 已复核。密度数组未读取，正有限观测数和实际模型有效配对数尚不可用。校正乘数、未来密度指标、轨道误差和 RAC 指标均无 V94 数值。
- PyTorch 2.4.1+cu121 返回 `cuda_available=false`、设备数 0，当前进程的 `/dev` 无 NVIDIA 设备节点。GPU 显存耗用无法测量。未切换到 CPU 或其他网络。新增 forward 0，B–F 启动及完成均为 0。既有 V91/V92 条件性结果仍是跨日期比较的全部证据。
- 核验及下载墙钟 **74.95 s**，峰值 RSS **1,196.52 MiB**。独立复查十个本地成员的大小、CRC32、SHA256 和网络预算。5 项测试通过，覆盖精确小时清单、HTTP 200 不读取响应体、错误 Content-Range 不读取响应体、预留预算及成员身份检查。没有本轮轨道或推理耗时，也没有第三日期结果图。

## 恢复条件

在可访问且符合显存限制的既有 GPU 环境中，复用十个通过验收的小时场。以 03 UTC 保存的预测状态继续十步，保留逐步反馈收据并完成独立真值毒化。完整 Direct 序列、沿轨几何和历史有效配对通过以后，再按 V93 冻结协议执行 B–F。同口径复验优先检查后段密度收益与轨道收益是否同向。现阶段仍只有 V91/V92 两日证据，无法给出三日排名或三日期结论。

V94 交付为资产补齐、下载和准入验证。两个入口分别是取得和验证资产的 `scripts/run_end_to_end_orbit_v94.py` 与只读复核的 `scripts/analyze_end_to_end_orbit_v94.py`。本轮未完成可执行的续推、传播或密度分析入口。正式 V37、V83、外部 ZG、气动和独立参考门禁保持。 [资源和执行收据](../experiments/end_to_end_orbit_prediction_v94/stage_receipt.json) · [复现说明](../experiments/end_to_end_orbit_prediction_v94/reproduction.md)

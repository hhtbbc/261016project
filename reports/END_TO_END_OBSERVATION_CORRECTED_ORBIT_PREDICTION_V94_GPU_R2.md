# V94-GPU-R2 Direct 十步续推实现与 CPU 逻辑验收

**CPU 模拟通过，正式 GPU 代码已实现且未执行。** 第三日期端到端实验和正式科学验证尚未通过。本轮没有调用真实神经网络、读取 Swarm 密度、拟合校正或传播轨道。

## 作者接口与实现

核对作者 `TGCMForecast.inference`、`forecast`、`AFNONet.forward` 和 `TGCMDataset.get_data`。H=0 Direct 使用上一状态的 171 个物理通道、目标小时的 6 个辅助通道与 4 个条件标量。作者代码仅在 `flow=true` 时累加输入，本配置 `flow=false`，171 个输出是下一小时绝对归一化状态。新程序从保存的 03 UTC 状态递归，原前三帧逐元素保留。续推循环只接受已切出的未来辅助和条件，不持有未来真实物理数组。

正式入口具备 SHA 验收、授权和设备准入、作者严格加载、FP32 与 TF32 关闭、一次性锁、逐步输入输出 SHA、CUDA 计时、资源检测、失败 traceback、进度日志与独占产物发布。正式路径保留 600 秒和 4 GiB RSS/GPU 的预算，下一轮须在获授权 RTX 4090D 上实际验收。 [续推入口](../scripts/run_fourcastden_direct_resume_v94.py) · [GPU 交接说明](../docs/V94_DIRECT_RESUME_GPU_HANDOFF.md)

## CPU 验收

- 用真实作者预处理数据运行确定性 MockModel。原始和未来物理 NaN 毒化场景各恰好 10 次 Mock forward，两套输入、状态、输出及步骤记录逐元素一致。完整模拟数组形状为 `(1,13,171,36,72)`，01–03 UTC 原前缀未改，DEN 在原统计反归一化后为正。Mock 逻辑不能评价 FourCastDEN 精度。
- 对 60 个输入资产及代码项记录 SHA256。模拟墙钟约 **3.54 s**，峰值 RSS **804.27 MiB**。没有 GPU 显存或推理耗时。
- 运行 FourCastDEN 相关 **95 项**测试，其中 R2 新增 10 项；V94 既有门禁另 **9 项**通过，合计 **104 项**。覆盖绝对状态反馈、辅助条件索引、毒化不变、异常形状、NaN、负密度、SHA 不符、GPU 拒绝和资源超限中止。正式锁、正式收据及正式输出不存在。
- 没有重新推算 01–03 UTC，也没有下载资产。V91–V94 和 R1 历史清单校验通过。 [Mock 收据](../results/end_to_end_orbit_prediction_v94/gpu_resume_r2/mock_validation.json) · [FourCastDEN 测试](../results/end_to_end_orbit_prediction_v94/gpu_resume_r2/fourcastden_tests.txt)

## 实际执行命令

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bu scripts/run_fourcastden_direct_resume_v94.py --dry-run
python -B -m unittest discover -s tests -p 'test_fourcastden*.py'
python -B -m unittest discover -s tests -p 'test_end_to_end_orbit_v94*.py'
```

目前所缺的是获授权 GPU 会话和十次真实 forward 的验证证据。下一轮优先按交接文档启用 4090D，在已保存 03 UTC 状态上执行一次正式续推，验证 01–13 UTC 序列后再单独执行密度校正和轨道准入。本轮未进入 V95。

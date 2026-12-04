# V94-GPU-R1 Mar 23 续跑准入复核

本轮状态为 **BLOCKED_NO_APPROVED_GPU**。原 [V94 报告](END_TO_END_OBSERVATION_CORRECTED_ORBIT_PREDICTION_V94.md) 及其完整性清单保留，本文是续跑记录。

## 设备与授权

当前执行进程位于 Kubernetes 容器。找不到 `nvidia-smi`，`/dev` 不含 NVIDIA 设备节点，项目环境 PyTorch 2.4.1+cu121 报告 CUDA 12.1、`cuda_available=false`、设备数 0。宿主内核设备清单仅显示 A100-SXM4-80GB，容器无可用设备，本轮也禁止使用 A100。项目连接配置检查未找到可验证的已授权 4090D 通道。没有尝试猜测远程地址、传输项目、安装驱动或重装环境。 [设备收据](../results/end_to_end_orbit_prediction_v94/gpu_resume/gpu_resume_preflight.json)

## 已通过的 CPU 预检

- SHA256 复核了原始权重、配置、已保存 Direct 01–03 UTC 前缀及 V94 已验收小时场。没有重下数据或执行原始下载入口。V91–V94 原始已发布资产的四份 SHA 清单逐一复查通过。
- 复用作者 `TGCMDataset.get_data(..., inference=True)`，加载 01–13 UTC 的 13 个作者时间点。归一化均值和标准差与历史前缀逐元素一致。前缀的 01 UTC 初态与作者加载输入精确一致，保存的 03 UTC 预测状态与 03 UTC 作者真值不同，已保存预测状态的数组 SHA。
- 依据作者 `TGCMForecast.inference` 组装 Direct 输入。上一预测状态的 171 通道与目标小时的 6 个辅助通道拼成物理张量，目标小时的 4 个条件标量保持原样。对 04–13 UTC 的十个目标小时逐一将未来真实物理通道替换为 NaN，使用同一已保存 03 UTC 状态作控制输入。每个输入张量和标量组逐元素不变。该检查是 **CPU 输入组装毒化测试**，未执行 GPU forward 和输出毒化对照。
- 预检墙钟 3.23 s，峰值 RSS 1,136.01 MiB。4 项自动测试通过。未新增模型加载或推理耗时，也无显存使用数值。 [测试记录](../results/end_to_end_orbit_prediction_v94/gpu_resume/tests.txt)

## 未执行和恢复步骤

新增 `scripts/resume_end_to_end_orbit_v94_gpu.py` 当前提供独立 `--preflight` 入口，完成资产、设备和作者输入预检。实际十步 GPU 续算与下游传播入口尚未完成，正式 GPU 一次性锁 `experiments/end_to_end_orbit_prediction_v94/gpu_resume_once.json` 未签发。预检结果使用独占文件保存。

恢复时先把此项目会话接到**已有授权的 4090D**，确认设备对同一 Python 进程可用、空闲显存及资源门限。复用本地资产和 03 UTC 保存预测起点，接通正式十步入口后，启动前再签发独占锁，并按 600 秒、4 GiB RSS 和 4 GiB 显存门限监控。完成真实反馈链、输出毒化及 01–13 UTC 预测验收后，再打开历史观测密度并冻结两组乘数。几何准入通过后才执行 B–F。

实际追加推理 **0/10**、历史观测密度读取 **0**、校正拟合 **0**、轨道传播 **0/5**。历史和未来各 720 条 flag=0 是此前时标和质量标记证据。有效正密度与模型配对数、校正参数、第三日期密度/轨道/RAC 指标均不可用。V91/V92 仍是仅有的两日期工程对照。正式 V37、V83、外部 ZG、真实气动及独立参考门禁保持。

## 实际命令

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -Bu scripts/resume_end_to_end_orbit_v94_gpu.py --preflight
python -B tests/test_end_to_end_orbit_v94_gpu_resume.py
```

预检采用独占收据，如需再次执行，先为新的获授权会话建立独立输出位置并保留当前收据。没有启动 V95。

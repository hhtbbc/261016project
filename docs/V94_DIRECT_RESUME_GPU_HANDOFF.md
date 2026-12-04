# V94 Direct 续推 GPU 交接

## 执行环境

R1 的 Kubernetes 容器缺少 NVIDIA 设备节点，PyTorch 2.4.1+cu121 报告可见 CUDA 数量为 0。宿主内核清单只能证明宿主登记了 A100，不能向当前容器提供受权的设备访问。项目未发现获授权的远程 4090D 连接，需要用户配置或提供既有授权环境。在该环境中将单张 RTX 4090D 暴露给项目进程，并至少保留 4 GiB 可用显存。运行前用 `nvidia-smi` 和项目 PyTorch 两种方式检查设备及占用；保持原项目目录、现有环境和原始数据身份。本程序拒绝 A100、零设备、多可见设备和显存不足。

原始资产须保持只读。正式入口会核验以下 SHA256，以及 V94 收据记录的 01–13 UTC 作者场、历史受保护作者源码与静态统计。

| 资产 | SHA256 |
|---|---|
| `models/checkpoints/author/Direct_ckpt.tar` | `212187479c2df3ead151ec339683198f9e0632e23b892ac4d829ce1048724efb` |
| `experiments/fourcastden_four_model_multidate_v1/Direct.yaml` | `6c7d18b7b3604ff88b982095d6a6109bc76e5f8662bcb55f6862efe2095c1978` |
| `data/processed/fourcastden_four_model_multidate_v1/2023-03-23_Direct.npz` | `049c9ffbb4156f25f69c200282134bcf9d5496be661e0d9da08ba1450f0999d7` |
| `data/raw/fourcastden_four_model_multidate_v1/2023_03_23_030000.npz` | `39509750dacb5e2e25e3f8d2239fd4df5f06e448624b5c28618fd83c9bbfd51a` |

## 预检与正式启动

以下命令中的正式执行步骤须等待下一轮单独 GPU 授权。R2 已有 Mock 收据，可就地验证 SHA；需另做 CPU dry-run 时，应在独立复现实例执行，保留现有收据。GPU 正式入口使用已存在的 R2 局部目录创建临时作者数据视图，退出后移除该视图。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv
python -B - <<'PY'
import torch
from run_fourcastden_direct_resume_v94 import hardware_gate
print(hardware_gate(torch, True))
PY
sha256sum --quiet -c results/end_to_end_orbit_prediction_v94/gpu_resume_r2/artifact_sha256.txt
```

获授权后的一次性正式命令：

```bash
timeout --signal=TERM --kill-after=15s 600s \
  python -Bu scripts/run_fourcastden_direct_resume_v94.py --execute --authorize-rtx4090d
```

作者构造器按原配置建立 AFNONet，并用 `load_state_dict` 的默认严格模式加载权重。前向调用作者 `TGCMForecast.forecast`，`flow=false`，使用 FP32 并关闭 TF32。GPU 阶段包含模型加载和十次 forward，设内部 600 秒闹钟，外层 `timeout` 保护整个进程。PyTorch 分配器限制为 3.5 GiB，另按 4 GiB 检查 CUDA 预留峰值、设备占用变化和 RSS 高水位。应避免共享卡上的其他负载；设备占用差受并发进程影响，高水位检查也不能瞬时截断所有驱动或本地库分配。任何被测超限均失败退出。未通过准入时不消耗正式锁，签发锁后任何失败均保留锁。

## 正式产物复核

仅接受 `gpu_resume_runtime.json` 为 PASS、正式 forward 数恰为 10、输出及步骤 SHA 匹配的结果。正式文件由 V94 目录保存，另有追加式进度日志，每次开始和验证成功后落盘。复核建议使用以下只读命令：

```bash
python -B - <<'PY'
import json
import numpy as np
from run_fourcastden_direct_resume_v94 import PUBLISHED, PREFIX, RUNTIME, STEPS, TARGETS, sha
from fourcastden.logden import decode_physical
r=json.loads(RUNTIME.read_text())
assert r['status']=='PASS' and r['formal_forwards']==r['completed_steps']==10
assert sha(PUBLISHED)==r['result_SHA256'] and sha(STEPS)==r['steps_SHA256']
with np.load(PUBLISHED,allow_pickle=False) as full, np.load(PREFIX,allow_pickle=False) as prefix:
    assert full['pred'].shape==(1,13,171,36,72)
    assert full['UTC'][3:].tolist()==list(TARGETS)
    np.testing.assert_array_equal(full['pred'][:,:3],prefix['pred'])
    np.testing.assert_array_equal(full['inputs'][:,:171],full['pred'][0,2:12])
    np.testing.assert_array_equal(full['raw_network'],full['pred'][0,3:])
    np.testing.assert_array_equal(full['means'],prefix['means'])
    np.testing.assert_array_equal(full['stds'],prefix['stds'])
    physical=decode_physical(full['pred'],full['means'][:171],full['stds'][:171])
    assert (physical[:,:,142:]>0).all()
PY
```

结果仍标记 CONDITIONAL_HINDCAST。真实 GPU 输出毒化若需要对照执行，须另行授权；本正式入口只调用十次网络。CPU 完整链毒化验证已完成。该入口不会读取 Swarm 或传播轨道。

## 失败审计

保留 `gpu_resume_once.json`、`gpu_resume_progress.jsonl` 和 `gpu_resume_failure.json`。异常收据汇总 traceback、尝试次数与通过步数。若被强制终止，以已落盘的进度为证。只有带 PASS 运行收据和正确 SHA 的文件才允许下游使用。不得删除锁重试，不把中间步补造成完整预测，后续重跑须另行授权并登记新实验身份。

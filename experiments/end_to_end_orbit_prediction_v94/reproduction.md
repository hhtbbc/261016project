# V94 下载和准入复核

在项目轨道 Python 环境内，使用固定 V93 资产身份和冻结时间表。现有 V94 目录保持原样，原始 NPZ 只读。下列下载命令用于新的、另获授权的复现实例，独占收据在已有目录内会拒绝重复获取。已验收的十个成员可直接复用，后续 GPU 会话无需重下。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -Bu scripts/run_end_to_end_orbit_v94.py --acquire
python -B scripts/analyze_end_to_end_orbit_v94.py
python -B tests/test_end_to_end_orbit_v94.py
```

下载程序的输出位置为 V94 专用目录。复核程序生成独占 CSV 和独立收据。若只验收当前已发布小型产物，可运行 `sha256sum --quiet -c experiments/end_to_end_orbit_prediction_v94/artifact_sha256.txt`。实际 GPU 检测不启动网络 forward。本轮流程截至资产准入与 GPU 检测。

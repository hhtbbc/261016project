# V93 复现

使用仓库既有的 .venv310 和冻结时间表。本地需有 V91/V92 已暴露的点级密度结果、轨迹和历史拟合记录，以及候选元数据所列资产。原件保持只读。对已有 V93 结果复核时，先使用完整性清单。分析入口采用独占创建，只用于尚无 V93 产物的复现实例。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -B scripts/audit_multidate_v93.py
python -B tests/test_audit_multidate_v93.py
sha256sum --quiet -c experiments/multidate_window_preregistration_v93/artifact_sha256.txt
```

候选 CDF 只读取 time 和 validity_flag，并审计 density 的单位属性。候选样本数是时间和 flag 通过数，完整密度配对样本数待验。SHA256 为容器字节身份。分析从十条已保存轨迹、原始 SP3 和已暴露密度时间序列复算，不执行传播或模型推理。

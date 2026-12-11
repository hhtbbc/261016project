# V114 已登记历史窗重复验证

协议位于 protocol.json。两个子目录的 config.json、calibration.json 和方法一次性收据分别冻结。2026-06-21 只读取 V113 已有评分。原始轨迹、逐 RHS 日志、DNSAPOD 及最终 SP3 留在 data/raw。

对同一独立空运行目录恢复本轮 download.json 与 V112 收据所列原始资产，按 SHA 核验，复用 .venv310。命令如下，已完成的实验保留一次性收据。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for day in 20260622 20260623; do
  python -B scripts/run_swarm_multiday_density_orbit_v114.py "$day" prepare
done
for day in 20260622 20260623; do
  for method in B0 B3 B4; do
    python -B scripts/run_swarm_multiday_density_orbit_v114.py "$day" "$method"
  done
done
python -B scripts/analyze_swarm_multiday_density_orbit_v114.py
python -B -m unittest discover -s tests -p 'test_swarm_multiday_density_orbit_v114.py'
```

准备阶段只对 SP3 读取身份、历元网格和加密摘要，对 DNSAPOD 则直接读取授权历史密度记录。评分阶段验证所有已完成的轨迹与冻结资产，再解析最终 SP3 P/V 和留出密度。只有在授权传播全部停止后才可对有实际失败记录的运行使用 --allow-partial。

# V104 可复现入口

在独立完整项目副本建立同名实验、结果及本地数据目录，保留原 V98/V102/V103 资产。先运行各日期 `prepare` 冻结 t0 适配状态。正式 B1/D1 可在不同进程并行，但每个各一次。两日期拟合也可并行。所有一次性收据和原始误差保存在本地实验目录。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bm unittest discover -s tests -p test_swarm_orbit_initial_adaptation_v104.py
for date in 2023-03-24 2023-01-04; do
    timeout --signal=INT 950 python -Bu scripts/run_swarm_orbit_initial_adaptation_v104.py "$date" prepare
    timeout --signal=INT 10800 python -Bu scripts/run_swarm_orbit_initial_adaptation_v104.py "$date" B1
    timeout --signal=INT 10800 python -Bu scripts/run_swarm_orbit_initial_adaptation_v104.py "$date" D1
done
python -Bu scripts/audit_swarm_orbit_forces_v104.py
python -Bu scripts/analyze_swarm_orbit_initial_adaptation_v104.py
```

拟合只有同一冻结 TLE 在 t0 前生成的 61 个伪观测位置，没有速度残差权重。历史留出只在拟合状态冻结后查看，最终评价模块才读取未来 SP3。离线预算在各日期已保存 B0 的共同状态上计算。新轨迹、每次密度查询、完整运行日志保存在 `data/raw/swarm_orbit_initial_adaptation_v104/`，报告收据提供 SHA256。

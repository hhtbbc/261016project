# V100 复现

保留原有一次性运行收据。用独立完整副本、新结果目录和本地 V98/S3/S7 资产复现。每个方法在本轮各执行一次，D/C/E/F 的 SP3 预检完成后使用自身 RK45 轨迹的在线空间查询。完整轨迹和每次查询明细位于本地 `data/raw/swarm_3d_density_orbit_v100/`。公开收据保留其 SHA256。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bm unittest discover -s tests -p test_swarm_3d_density_orbit_v100.py
timeout --signal=INT 10800 python -Bu scripts/run_swarm_3d_density_orbit_v100.py baseline
for method in C D E F; do
    timeout --signal=INT 10800 python -Bu scripts/run_swarm_3d_density_snapshot_v100.py "$method"
done
python -Bu scripts/analyze_swarm_3d_density_orbit_v100.py
```

本轮 B 在单进程运行，四个三维情景在独立进程并行。每组传播耗时为该进程各阶段的墙钟观测，数值不可视为单进程顺序的总延迟。C 的120秒 RK45/DOP853 对照发生在六小时前。该短例只验证局部数值稳定性。

读取原 NetCDF 的文件级历史 SHA 来自受保护的模型审计清单。本次计算读取并哈希获准的转换后 ZG、DEN 快照，避免为重新计算文件级 SHA 读取同文件中的未来场。合成测试借助原生双帧 Provider 做相同时刻的数值对照并毒化相邻未来帧。真实情景中的查询只用单帧空间内核以及 D 显式调用的第二个历史快照。

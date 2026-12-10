# V101 复现

在独立项目副本保留历史资产和现有依赖，创建新的同名实验、结果和本地原始目录。原目录的一次性收据留存。正式传播可并行，阶段耗时是各进程实测墙钟。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bu scripts/run_swarm_3d_density_orbit_v101.py prepare
python -Bu scripts/audit_swarm_3d_drivers_v101.py
python -Bu scripts/run_swarm_3d_density_orbit_v101.py B
python -Bu scripts/run_swarm_3d_density_orbit_v101.py C
python -Bu scripts/analyze_swarm_3d_density_orbit_v101.py
python -Bm unittest discover -s tests -p test_swarm_3d_density_orbit_v101.py
```

完整轨迹、查询明细和执行日志在本地 `data/raw/swarm_3d_density_orbit_v101/`。快照只读取 record 16 的 DEN 和 ZG 作为数值输入。用户指定的 S7 全文件 SHA 核验按流式原始字节进行，无未来场数组的解析或预测调用。B 的单次密度计时来自已保存计算状态的隔离重放，C 来自正式传播的在线测量。A 的峰值是含准入准备的进程峰值，SGP4 本身的独立峰值未测。

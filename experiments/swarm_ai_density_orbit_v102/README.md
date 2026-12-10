# V102 复现

在独立项目副本复用已登记的 V98/V92 与 FourCastDEN 实物。创建同名实验、结果及本地数据目录，保留本次一次性锁和诊断结果。四个 RK45 worker 可以在资源允许时并行运行。SGP4 优先复用 V98 的已核实轨迹，B 使用本轮冻结的起点驱动。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bu scripts/run_swarm_ai_density_orbit_v102.py prepare
python -Bu scripts/prepare_swarm_ai_fields_v102.py C
python -Bu scripts/prepare_swarm_ai_fields_v102.py D
for method in B C D E; do
    timeout --signal=INT 10800 python -Bu scripts/run_swarm_ai_density_orbit_v102.py "$method"
done
python -Bu scripts/analyze_swarm_ai_density_orbit_v102.py
python -Bm unittest discover -s tests -p test_swarm_ai_density_orbit_v102.py
```

镜像数据和全量查询明细保存在本地 `data/raw/swarm_ai_density_orbit_v102/`，不提交大型资产。密度样本只读取每个阶段被授权的 CDF 记录字节范围。计算初态、物理场、AI 几何、校正乘数和一次性传播收据独立留存。原始仿真或 GPU 推理的历史运行资源与本次 CPU 工程增量分列。

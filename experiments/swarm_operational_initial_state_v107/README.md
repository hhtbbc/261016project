# V107 复现入口

在未执行过的本轮目录运行。已取得的产品、独立收据和一次性执行锁保留在原处，避免覆盖和重复正式计算。V107 使用旧实验中已验收的 EGM2008 40 阶编译内核和冻结动力学。所有新档案优先保留项目本地，仅轻量目录索引、SHA 和结果入库。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
mkdir -p data/raw/swarm_operational_initial_state_v107 results/swarm_operational_initial_state_v107
python -Bu scripts/audit_swarm_operational_sources_v107.py
python -Bu scripts/acquire_swarm_operational_products_v107.py
python -Bu scripts/prepare_swarm_operational_drivers_v107.py
python -Bu scripts/analyze_swarm_operational_products_v107.py
python -Bu scripts/audit_swarm_operational_auxiliary_v107.py
python -Bu scripts/run_swarm_mass_sensitivity_v107.py
python -Bu scripts/analyze_swarm_mass_sensitivity_v107.py
```

目录先从 ESA 实际父节点发现再沿返回路径向下访问。实验窗口在读取载荷和误差前用最早同一切片的 FAST 产品交集排序。两个窗口用服务器时间和切片停止时间向上取整至 SP3 网格，仅用于诊断，可用性字段独立保留为空。GFZ 缺测不补值。没有运营导航轨道传播授权准入。质量对照为既有 V102 原始 TLE 窗口上的固定工程扰动，与实际逐秒质量采用门禁分开。没有重复理想 SP3 初始化实验。

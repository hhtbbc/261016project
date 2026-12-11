# V106 复现

复用 V98/V102/V103 的原始工件和报告中的冻结资产。工作站上的原始目录保留新的传播轨迹、密度查询日志、ESA 下载和一次性收据。下列命令用于未执行过本轮的环境；已验收目录不删除锁、不覆盖轨迹。候选调查与传播并行，独立来源未准入时不启动 I1 传播。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
mkdir -p data/raw/swarm_initial_state_comparison_v106 results/swarm_initial_state_comparison_v106
python -Bu scripts/acquire_swarm_initial_sources_v106.py
python -Bm unittest discover -s tests -p test_swarm_initial_state_comparison_v106.py
python -Bu scripts/run_swarm_initial_state_comparison_v106.py prepare
python -Bu scripts/audit_swarm_initial_sources_v106.py
for date in 2023-03-24 2023-01-04; do
  for method in B2 D2; do
    timeout --signal=INT 1800 python -Bu scripts/run_swarm_initial_state_comparison_v106.py "$date" "$method"
  done
done
python -Bu scripts/analyze_swarm_initial_state_comparison_v106.py
```

正式实验用两日期四个单线程进程并行。高阶源和本地内核来自 V105，`prepare` 只选经回归通过的 40 阶内核，否则保留原40阶。原始 SP3 仅计算一个精确 t0 状态用于 I2，未来历元的坐标与残差由最后的分析程序使用。MOD 档案身份与 Fast 目录有限探测见 `initial_state_availability.json`。下载原件、编译二进制及查询日志不进入 Git。

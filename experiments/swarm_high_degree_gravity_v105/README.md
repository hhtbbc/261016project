# V105 复现入口

在未执行过的 V105 输出目录运行以下命令。复用本地 V98、V102、V103 的已验收资产及 `configs/spherical_reference.json` 对应的独立 SHTOOLS 二进制。已保留的 V105 全部一次性收据、原始轨迹和完整 RHS 日志用于审计。重现摘要时先核验原始轨迹，不删除锁以重跑正式实验。以同一收据核验系数原件；只有系数原件和收据均尚未创建时才执行前缀获取。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
mkdir -p data/raw/swarm_high_degree_gravity_v105 results/swarm_high_degree_gravity_v105
python -Bu scripts/prepare_high_degree_gravity_v105.py
gcc -O3 -std=c11 -Wall -Wextra -Werror -fPIC -shared src/orbit/gravity_high_degree.c \
    -o data/raw/swarm_high_degree_gravity_v105/gravity_high_degree.so -lm
python -Bm unittest discover -s tests -p test_swarm_high_degree_gravity_v105.py
python -Bu scripts/run_swarm_high_degree_gravity_v105.py validate
python -Bu scripts/run_swarm_high_degree_gravity_v105.py short
timeout --signal=INT 1800 python -Bu scripts/run_swarm_high_degree_gravity_v105.py 2023-03-24
timeout --signal=INT 1800 python -Bu scripts/run_swarm_high_degree_gravity_v105.py 2023-01-04
python -Bu scripts/analyze_swarm_high_degree_gravity_v105.py
# 同期证据入口可单独执行，需能访问 ESA 公开分发服务
python -Bu scripts/audit_swarm_aerodynamics_v105.py
```

本轮两日期进程在短窗验收后并行启动；单条计时为进程墙钟，仅阶次微基准在同进程、同一组状态上比较。复用的 40 阶及 SGP4 耗时为历史值。源码、配置、结果表和图入库，编译二进制、官方重力前缀、ESA 原始产品和传播进程日志留在 `data/raw/swarm_high_degree_gravity_v105/`。

# V103 复现

在独立项目副本复用已登记的 V98、V91/V92、V102 和 FourCastDEN 实物。创建同名实验、结果和本地数据目录。保留本次一次性运行收据。可以将正式 B–E 阶段放在不同进程并行运行。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bu scripts/run_swarm_ai_density_orbit_v103.py prepare
python -Bu scripts/prepare_swarm_ai_fields_v103.py C
python -Bu scripts/prepare_swarm_ai_fields_v103.py D
for method in B C D E; do
    timeout --signal=INT 10800 python -Bu scripts/run_swarm_ai_density_orbit_v103.py "$method"
done
python -Bu scripts/analyze_swarm_ai_density_orbit_v103.py
python -Bm unittest discover -s tests -p test_swarm_ai_density_orbit_v103.py
```

V103 在进程内绑定日期和资产路径，复用既有插值、传播、密度评分和轨道核验。V102 代码及输出保持原字节。分析阶段另外读取已暴露的 V91/V92/V102 轨迹做离线对照和有符号 RAC 分解，全量实际查询日志和原始轨迹位于本地 `data/raw/swarm_ai_density_orbit_v103/`。

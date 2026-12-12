# V115 运行与复核

同机、同环境、同日志，按 P0→P1；已完成的实验保留一次性收据，不重新执行。需要恢复 V114 收据登记的本地 6 月 23 日原始资产。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
{ python -B scripts/run_swarm_initial_efficiency_v115.py freeze &&
  python -B scripts/run_swarm_initial_efficiency_v115.py short &&
  time python -B scripts/run_swarm_initial_efficiency_v115.py P0 &&
  time python -B scripts/run_swarm_initial_efficiency_v115.py P1; } 2>&1 | tee data/raw/swarm_initial_efficiency_v115/propagation.log
python -B scripts/analyze_swarm_initial_efficiency_v115.py
python -B -m unittest discover -s tests -p 'test_swarm_initial_efficiency_v115.py'
```

两个 shell real 计时用于全进程比较，worker 计时另外保存。逐 RHS 日志为两个方法共用的原流程，核心积分数字包含这些写入。候选清单只使用目录、时间、TLE 和天气数据。候选源请求与摘要见 candidate_source_receipts.json；未下载两日期的 SP3 或 DNSAPOD 数值载荷。

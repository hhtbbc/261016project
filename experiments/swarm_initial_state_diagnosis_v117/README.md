# V117 初态诊断与跨窗口缓存复验

本轮继承 V116 7 月 7 日和 21 日轨迹、SP3COM、已保存 TLE 及冻结时间数据。SC_ADYN/STRAATT 0602 仅用于事后诊断。以下命令为首次执行顺序，活跃或已完成的运行保留原始一次性收据。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH="$PWD/src:$PWD/scripts" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python scripts/collect_swarm_maneuver_evidence_v117.py
python scripts/run_swarm_initial_state_diagnosis_v117.py
python scripts/analyze_swarm_initial_state_diagnosis_v117.py platform
python scripts/analyze_swarm_initial_state_diagnosis_v117.py phase

raw=data/raw/swarm_frame_cache_v117
for step in freeze probe short P0 P2; do
  (time taskset -c 30 python scripts/swarm_frame_benchmark_v117.py "$step") >"$raw/$step.log" 2>&1 || break
done
python scripts/analyze_swarm_initial_state_diagnosis_v117.py pair
python -m unittest discover -s tests -p test_swarm_initial_state_diagnosis_v117.py
```

实际性能入口使用同一逻辑 CPU 30，P0→P2 顺序，未并行执行其他科学轨迹。独立的数据整理及短时诊断不构成科学轨迹重算。运行须在项目内预建 V117 实验、原始和结果目录。原始平台 ZIP/CDF 和性能轨迹 NPZ、逐 RHS 日志保留在 data/raw。数据收据保留官方下载记录和 SHA256，实际推力、姿态旋转、事件语义不作为预测输入。

诊断初始化的一次只读运行在写出结果前遇到 Astropy Quantity 的弧度接口形态差异。修正为显式 to_value(rad) 后完整通过。未修改任何 V116 文件或重启任何长轨。回归测试完整输出见 regression.txt。

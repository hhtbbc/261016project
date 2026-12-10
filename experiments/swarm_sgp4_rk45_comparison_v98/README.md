# V98 复现

两日均为 Swarm-A（NORAD 39452），从 06:59:52 UTC 开始传播 21,600 秒，每 60 秒输出一次。A 用原始 TLE 和 SGP4/WGS72。B/C 用 A 在起点的 TEME 完整 P/V，经冻结时间配置转至 GCRS。B 沿自身轨迹在线查询 NRLMSISE-00，C 用 DNSAPOD 沿参考轨迹的时间回放。两组 RK45 共用 V96 H6、零地固风、400 kg、2.2、1 m² 和 Tight 设置。SP3 0203 只参与精确历元校验及残差评价。TLE 发布可用性未核实。

本地归档响应、经解析的原始 TLE、逐方法轨迹、密度调用日志和原始传播收据在 `data/raw/swarm_sgp4_rk45_comparison_v98/`。`tle_archive_receipts.json` 给出查询入口、范围和响应 SHA256。各日初态收据记录选中 TLE 的 SHA、历元和完整 P/V。复现时复用 V96 两日收据和确定的已验收源文件，保留原一次性执行锁，在独立的完整项目副本运行。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
timeout --signal=INT 10800 python -Bu scripts/run_swarm_sgp4_rk45_comparison_v98.py 2023-03-24
timeout --signal=INT 10800 python -Bu scripts/run_swarm_sgp4_rk45_comparison_v98.py 2023-01-04
python -Bu scripts/analyze_swarm_sgp4_rk45_comparison_v98.py
python -Bm unittest discover -s tests -p test_swarm_sgp4_rk45_comparison_v98.py
```

C 组为 `OBSERVED_DENSITY_HINDCAST / RETROSPECTIVE_ORACLE`。各组均属条件性 SP3 残差比较。C 的观测含起点后数据，且 DNSAPOD 为 POD 反演产品，与 SP3 存在处理依赖。

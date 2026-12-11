# V113 密度单因素增量

V112 原始配置、共同初态、参考轨道和 B0/B3 轨迹按 SHA 核验复用。B4 只改变冻结 NRLMSISE-00 的密度乘数。B2 因 FAST MOD 产品级框架和参考点证据不足而未执行。

用 dnsapod_download.json 中 ESA URL 恢复同日期 ZIP，核对 SHA 后放入 data/raw/swarm_density_initial_increment_v113。独立运行依次执行以下命令。已有 V113 的一次性收据必须保留。独立评分只有在轨迹与校正哈希通过后才读取未来密度和最终 SP3 的位置速度。原始载荷和逐 RHS 日志留在本地。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B scripts/run_swarm_density_initial_increment_v113.py freeze
python -B scripts/run_swarm_density_initial_increment_v113.py B4
python -B scripts/analyze_swarm_density_initial_increment_v113.py
python -B -m unittest discover -s tests -p 'test_swarm_density_initial_increment_v113.py'
```

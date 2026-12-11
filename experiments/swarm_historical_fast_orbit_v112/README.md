# V112 历史 Swarm-A 轨道传播

使用 V107 本地 ESA 目录。candidate_windows.json 登记五个候选及原生数据资产。source_receipts.json、tle_remaining_receipts.json、selected_assets_receipts.json 保留精确请求地址、字节数和 SHA256。服务端 mtime 用作历史窗口筛选代理。SatChecker 的 date_collected 保留为归档元数据，历史发布状态为 AVAILABILITY_UNVERIFIED。

在项目根目录恢复收据记录的本地源文件，核对 SHA256 后激活轨道环境。以下入口适用于新建且带同配置的独立运行目录。已完成的 V112 保留一次性收据，分析时直接读取现存轨迹。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B scripts/run_swarm_historical_fast_orbit_v112.py prepare
python -B scripts/run_swarm_historical_fast_orbit_v112.py B0
python -B scripts/run_swarm_historical_fast_orbit_v112.py B3
python -B scripts/analyze_swarm_historical_fast_orbit_v112.py
python -B -m unittest discover -s tests -p 'test_swarm_historical_fast_orbit_v112.py'
```

prepare 仅用参考产品身份、时间元数据和哈希冻结窗口，记录共同 GCRS 初态及 definitive GFZ 驱动。正式传播进程不解析或读取参考 SP3 P/V。评价入口同时要求 B0/B3 实际轨迹及哈希收据，然后读取最终 SP3。原始轨迹、逐 RHS 日志和授权范围内的原始载荷留在 data/raw 对应目录。

FAST 产品经 V111 原生数据验证器核对 CRC、HDR、P/V 及 GPS 时间，产品级坐标及参考点仍阻塞，不运行 B1/B2。未启动 B4。V108–V111 正式前瞻验证保持 PAUSED_PENDING_EXTERNAL_EVIDENCE。

# V108 复现说明

从项目根目录激活已有 .venv310。原始接收日志、HTTP 头和载荷项目本地保留。历史轮次和同一次接收的文件不覆盖。新接收使用独立空目录及新快照编号，不能把回放称为新接收。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
python -Bu scripts/collect_swarm_operational_inputs_v108.py
python -Bu scripts/audit_swarm_driver_sources_v108.py
python -Bu scripts/verify_swarm_prospective_intake_v108.py
python -Bm unittest discover -s tests -p test_swarm_operational_state_v108.py -v
sha256sum -c experiments/swarm_operational_initial_state_v108/artifact_sha256.txt
```

验收脚本独立解析一次原始接收所下载的 ZIP/HDR/SP3。额外的 GFZ 近实时 ASCII 快照与出处见 gfz_nowcast_snapshot_receipt.json。测试仅使用合成驱动及合成轨道状态，包括版本0密度查询。正式运行尚未准入。统一冻结及评分协议见 initial_state_and_evaluation_protocol.md。

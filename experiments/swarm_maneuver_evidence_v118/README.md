# V118 复核

使用项目 .venv310 和已冻结时间数据。无需重跑 V116/V117 传播。目录、原始 ZIP/PDF/SP3、渲染复核页和逐秒对齐表留在 data/raw/swarm_maneuver_evidence_v118。V116/V117 原件按各自收据复核。公开成果只含摘要、分析结果和 SHA。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH="$PWD/src:$PWD/scripts" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python scripts/acquire_swarm_aux_orbman_v118.py
python scripts/analyze_swarm_orbman_v118.py
python scripts/audit_swarm_orbit_reference_lineage_v118.py
python scripts/analyze_swarm_maneuver_reconstruction_readiness_v118.py
python -m unittest discover -s tests -p test_swarm_maneuver_evidence_v118.py
```

获取入口复用已归档的 ESA 官网父目录响应 root/l1/entire/latest/pod/kin/val.json。只有由公开 Sat_A 目录精确匹配目标 UTC 日期的 KIN/VAL 文件才提交下载请求。原件和正式收据为一次性产物，复核时先验证 SHA，避免重复下载。VAL 的比较和 SLR 图为嵌入图像，应逐页目视复核，不依据 PDF 文字层判定无数据。

平台产品保留各自 CDF UTC 时间。起点前窗口为半开区间，只有双方原始时间均严格早于起点才允许配对。120 秒阈值仅分组观测显示，不作为事件切分或实际持续时间。轨道比较用原生 GPS 整秒标签换算为已核实偏移 18 秒的 UTC 网格，并用冻结 Astropy 时间独立交叉核对，未做插值。

执行记录包括两处只读修正。SC_ADYN 一秒采样存在最高 4 ms 的实际抖动，首次严格 3 ms 检查失败后分别保留时间戳和以 5 ms 限制验证。第一次轨道对照的 Astropy UTC datetime64 序列在 05:00:02 出现 238 ns 表示误差，导致锚点显示缺失。该次产物移入本地 pre_grid_fix，复核以整秒 GPS 标签连接和校验 UTC 后恢复精确锚点。没有改动源资产或重复下载。

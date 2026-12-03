# V91 复现入口

实际运行使用项目轨道环境，冻结时间数据由 `orbit.frames.configure_time_data()` 加载。原始 0301、0203、作者 NPZ、Direct 权重执行产物和 GFZ 输入由资产清单定位。三个 GFZ 小文件的检索区间和请求 URL 记录于 `msis_driver_frozen.json`。ETH 查询收据见 `ancillary_receipt.json`。对比只涉及已暴露的 Jan 4。

原始实验目录为写入一次。保留本轮目录。今后若另获授权复跑，可在项目内新建独立标签，只把四份小型下载输入复制进去，然后用相同程序：

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
timeout 10800 python -B - <<'PY'
import shutil
from pathlib import Path
import run_end_to_end_orbit_v91 as v
original = v.RAW
tag = 'end_to_end_orbit_v91_authorized_replay'
v.EX, v.RES, v.RAW = (v.ROOT / parent / tag for parent in ('experiments','results','data/raw'))
for path in (v.EX, v.RES, v.RAW):
    assert path.resolve() == path and path.is_relative_to(v.ROOT)
    path.mkdir(exist_ok=False)
for name in ('gfz_Fobs.json','gfz_ap.json','gfz_Ap.json','tle_archive.json'):
    shutil.copyfile(original / name, v.RAW / name)
v.main()
PY
```

正式封存和科学门禁覆盖一切新数据访问。未经额外授权不得把上述重放改到其他日期。本轮分析命令为 `python -B scripts/analyze_end_to_end_orbit_v91.py`，它只读实存轨迹和表，重算校正、位置/速度/RAC 和密度误差，生成十张图。

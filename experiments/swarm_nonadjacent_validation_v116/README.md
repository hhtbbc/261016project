# V116 运行与复核

使用 V115 两个已登记窗口和 2026-06-23 B4 性能对照。原件、轨迹 NPZ 和逐 RHS 日志保存在项目的同名 data/raw 目录。一次性收据存在时保留原产物。下列命令是首次执行顺序。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH="$PWD/src:$PWD/scripts" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
entry=scripts/run_swarm_nonadjacent_validation_v116.py
analysis=scripts/analyze_swarm_nonadjacent_validation_v116.py
raw=data/raw/swarm_nonadjacent_validation_v116
mkdir -p "$raw"/{20260707,20260721,frame_cache} {experiments,results}/swarm_nonadjacent_validation_v116/{20260707,20260721,frame_cache}
python "$entry" freeze
for day in 20260707 20260721; do
  python "$entry" download "$day"
  python "$entry" prepare "$day"
done
python "$entry" probe
python "$entry" short
# 各方法单线程。可按同样 CPU 亲和运行具体方法，保存 shell real。
for pair in '20260707 B0 24' '20260707 B3 25' '20260707 B4 26' '20260721 B0 27' '20260721 B3 28'; do
  read -r day method cpu <<< "$pair"
  (time taskset -c "$cpu" python "$entry" "$method" "$day") > "$raw/$day/${method}_process.log" 2>&1 &
done
for method in P0 P2; do
  (time taskset -c 30 python "$entry" "$method") > "$raw/frame_cache/${method}_process.log" 2>&1
done
wait
python "$analysis" science
python "$analysis" performance
python -m unittest discover -s tests -p test_shared_frame_cache.py
```

CPU 编号用于本机复现实测，其他机器应选用可用核。实际科学方法并行启动，核心性能对照顺序在相同逻辑核进行，且与部分科学传播重叠。科学方法间计时受 CPU 调度和共享物理核影响；方法间耗时只作资源记录。完整方法计时为 shell real。RK45 核心时间包含逐 RHS 日志。坐标变换重复比例以两条路径逻辑调用总数为分母，P2 的命中率采用同一分母。

准备阶段首次使用 V115 ISO 字符串时缺少显式 UTC 后缀，触发 V113 校正接口防护。原收据以 preflight_utc_failure 后缀保存。补上 +00:00 后保持同一物理历元，再独立执行准入，期间未开始任何六小时传播，未读取留出密度或 SP3 P/V 数值。正式 TLE、SP3、GFZ 与冻结时间文件的 SHA 见各窗口 config，DNSAPOD 原件及内部成员身份见 download 和 dns_history_audit。

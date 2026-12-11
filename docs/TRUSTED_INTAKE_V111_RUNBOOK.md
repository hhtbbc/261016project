# V111 可信 UTC 接收运行手册

## 主机和授权

使用已经授权的 Linux 主机，保持项目在 /workspace/data/20261016。主机管理员须提供 Chrony 版本、已批准 UTC 参考源的实际地址或 refclock 名称、溯源依据、最大样本龄期及允许的 UTC 误差。接收事务另外需要批准的最大时长、振荡器与有效时钟速率误差上界（ppm）及墙钟跳变检测容差。不得以 HTTP Date 代替授时，不需要自行修改系统服务。

```bash
cd /workspace/data/20261016
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B scripts/preflight_trusted_intake_v110.py \
  --approved-source "$APPROVED_SOURCE" --max-age-s "$APPROVED_AGE_S" \
  --max-error-s "$APPROVED_ERROR_S"
```

每个实际参与合并的源均需单独重复填写 --approved-source。退出 0 表示 PASS_PREFLIGHT，退出 2 表示阻塞。预检不会发起任何输入下载。

## 选择与逐件接收

通过预检后，使用已有授权 ESA 目录入口取得 GPSxNAV 和 MODx_SC 的 Sat_A 清单。保存完整覆盖候选的目录响应，随后离线选取最新共同原生开始与结束时间。

```bash
python -B scripts/collect_swarm_trusted_inputs_v111.py --select-fast \
  "$AUTHORIZED_NAV_CATALOG" "$AUTHORIZED_MOD_CATALOG"
python -B scripts/collect_swarm_trusted_inputs_v111.py "$AUTHORIZED_INPUT_MANIFEST"
```

每个清单对应一个输入。含以下字段。

| 字段 | 内容 |
|---|---|
| url、approved_host、authorization_reference | 已授权的精确 HTTPS URL、源主机和不含秘密的授权记录引用。禁止重定向。ESA FAST 下载另填写 esa_path，必须与批准 URL 的公开查询参数完全一致。 |
| product、filename、version | product 为 GPSxNAV、FAST_MOD、TLE 或 ancillary。文件名限单个 basename。 |
| issue_utc、valid_start_utc、valid_end_utc | 带时区的原始时间证据。官方签发未提供时 issue_utc 为 null，不能用 HDR 创建时间、TLE epoch 或 HTTP Date 补写。 |
| expected_sha256、max_bytes | 有可信源摘要时填写 expected_sha256，否则为 null。每次仍逐字节核对在线摘要与关闭后文件摘要。 |
| approved_sources、max_age_s、max_error_s | 实际准入来源清单、龄期和误差预算。 |
| max_duration_s、approved_max_utc_drift_ppm、clock_jump_tolerance_s | 主机管理员批准的连续误差模型参数，不能把 Chrony 的单次 skew 当成整个传输期间的确定性上界。 |

事务保存在 data/raw/swarm_operational_orbit_v111。文件和收据采用独占写入，失败或不匹配的载荷留在 quarantine。原始 HTTP 响应头可能含敏感信息，原始收据和授权清单留在本地。FAST 检查 ZIP CRC、HDR、Swarm-A 完整 P/V 与 GPS 时间，TLE 检查 NORAD、校验位、历元并登记 SGP4 版本。ancillary 档只做传输完整性检查，另需对 NOAA、GFZ、IERS 的签发、格式、覆盖及量纲审核。

RECEIVED_WITH_CLOCK_EVIDENCE_PENDING_PRODUCT_ADMISSION 表示接收链有证据，仍需核验 FAST 六维框架和参考点、TLE 来源、完整因果天气与 EOP、对应最终 SP3 及八项门禁。使用原协议和至少 60 秒边界，全部准入前不冻结正式 t0。

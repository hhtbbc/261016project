# V90 2022 单年工程分支和统一密度评价

**2022_SUMMER_ENGINEERING_ONLY_V90 已完成元数据和合成工程验证。** 2022-06-21 保持独立候选角色，未读取目标日模型 DEN 或 Swarm 密度。V37 保持 BLOCKED，V83 冻结，SLR 转入 PAUSED_PENDING_EXTERNAL_EVIDENCE。

## 可复用资产

V51 实际运行 A 为 mareqx smax，B 为 junsol smax，运行 ID 为 ecd582e923ed4568a7d0be442eda445e 和 0e237fee82cf4b9e809e08bbde51cc31。核对既有发布清单、运行声明、初态和 GPI 的实物 SHA，登记 ELF 收据 SHA。A/B 各 33,120 步、47 卷、552 条暖态整点记录，相同积分窗从 2022-05-31 00Z 至 2022-06-23 00Z。

94 卷核对存在、文件大小和冻结的逐卷 SHA 记录。目标窗口仅四卷检查 time/ilev/lat/lon 数组及 DEN/ZG 维度和单位属性。未逐卷重新计算内容 SHA。DEN 和 ZG 均为 time×ilev×lat×lon，分别使用 g/cm³ 和 cm。V51 的有限密度初态不敏感结论保留，V52 的 118 个 N2 失败单元仍阻断完整物理状态通过。无 28 天续跑。详见 [资产清单](../experiments/thermosphere_mainline_engineering_v90/v51_existing_asset_inventory.csv)。

## 接口和实际执行

t−3、t−2、t−1 为输入，t+1、t+3、t+6 为目标。因此距最后输入实际为 2、4、7 小时。依照 V83 采用 29×36×72 原生对数压力接口，g/cm³ 乘 1000。固定 ilev 无固定几何高度含义。地方时预测的东向源索引为 j+3(h+1) mod 72，V69 阻尼趋势保留 tau=3 h。预测层与评价层分离，合成命令没有真实密度加载器。Native TIE-GCM 作为标签时排除自比排名。

六种基线统一调用成功。实测路径使用 V69 原始 C worker 的五种兼容输出和 TwoFrameLinear 的 NumPy 实现，并与通用 NumPy 接口核对。V69 逐格比较 1,127,520 个值，最大相对差 2.87×10⁻¹⁴。可移植分支也完成同一流程。评分复用 V64/V67 的核，覆盖全球、29 层、冻结 P5 和双极区，按各方法和共同样本掩码输出覆盖率、有效数和缺失分类。先计算事件内纬度加权 log RMSE，再等权汇总事件。当前示例只有一个合成事件。

14 项测试通过。标量独立复算覆盖五项误差统计、事件等权聚合和覆盖率。对照两条实现路径的 1,188 行指标，最大 log RMSE 差为 3.33×10⁻¹⁵。毒化三个未来标签后全部 18 个预测数组逐元素一致。对 WGS84、GRS80、ITRS 的拒绝在任何原生列读取之前发生。测试环境导入 NetCDF 扩展时出现已有的 NumPy ABI 尺寸提示，本次头部和时间读取、拒绝测试均通过。 [测试日志](../experiments/thermosphere_mainline_engineering_v90/tests.txt) · [独立复核](../experiments/thermosphere_mainline_engineering_v90/independent_verification.json)

## 目标日时间配准

使用 V82、V83、V85 的已验收收据筛选目标日 24 个整点，生成 72 条目标×时效元数据行。两组 V51 均具备所需整点时刻。0301 全日 2,880 条 30 秒坐标记录和 0504 同历元匹配沿用原收据。0201 质心轨道相对于整点的支撑区间为左侧 8 秒、右侧 2 秒。未进行轨道插值或空间配准，未发布正式沿轨覆盖率。 [时间表](../experiments/thermosphere_mainline_engineering_v90/2022_metadata_time_alignment.csv)

## 正式门禁和人工交接

GFZ API 两个日窗仍返回 −1.0 sfu，年表 HTTPS 请求超时，未取得新年表。V66、V82 冻结证据保留。未采用 Fadj、其他观测时刻或插值，未生成新 GPI。V70 Trend-CNN 的不准入结论继续有效。 [GFZ 数据入口](https://kp.gfz.de/en/data) · [GFZ 复查](../experiments/thermosphere_mainline_engineering_v90/gfz_2021_revision_status.json)

P0 优先确认 NCAR 高度登记定义和独立控制点，以及 GFZ 2021 正式修订。P1 处理轨道参考点和产品血缘。P2 等待 SLR 外部证据。后续经独立授权可用明确暴露的开发窗做一次原生内部 HINDCAST 兼容性复核。正式 Swarm 验证还需 ZG、驱动、观测质量和封存标签准入。真实轨道比较另需统一轨道与气动条件、受力、初态和传播验收。 [人工交接](../experiments/thermosphere_mainline_engineering_v90/external_evidence_manual_handoff.md) · [关键路径](../experiments/thermosphere_mainline_engineering_v90/project_critical_path.csv)

## 重放

在项目根目录运行。可为重放指定 V90 下新目录。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1
python -B -m unittest discover -s tests -p test_native_forecast_v90.py -v
python -B scripts/run_native_forecast_v90.py \
  --output experiments/thermosphere_mainline_engineering_v90/local/replay
```

支持 chroot 的现有环境可附加 `--v69-worker-parity`。入口默认读取本目录的 [合成参数示例](../experiments/thermosphere_mainline_engineering_v90/synthetic_input_example.json)，现有元数据通过后，只在内存构造它的预测输入和标签。未来真实数据接入需另设授权读口、独立身份冻结和隔离复核，本入口仅接受合成角色。

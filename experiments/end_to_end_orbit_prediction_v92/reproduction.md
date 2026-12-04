# V92 复现说明

使用项目内轨道环境和资产清单。日期固定为 2023-03-24。程序会校验 0203 SP3、HDR、0301 CDF、冻结 H6 源码和资产、小时场、Direct 结果及精确前缀收据。现有 V92 是单次执行，目录有写入一次保护。以下命令仅适用于另获授权、在原路径恢复完整资产且没有 V92 产物的复现实例。现有实验目录和原始资产须保留。

```bash
source scripts/activate_orbit.sh
export PYTHONPATH=src:.:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
tag=end_to_end_orbit_prediction_v92
mkdir "experiments/$tag" "results/$tag" "data/raw/$tag"
set -o noclobber
timeout 10800 python -Bu scripts/run_end_to_end_orbit_v92.py > "experiments/$tag/run_log.txt" 2>&1
python -B tests/test_end_to_end_orbit_v92.py
python -B scripts/analyze_end_to_end_orbit_v92.py
```

执行入口共用 V91 计算内核，日期、文件和时间切片由 V92 审计。在参考时刻独立转换一个原生 SP3 P/V。后续轨迹检验再提取 SP3 参考位置速度。各组查询失败即终止该组。校正观测的记录号为 120–839，评价记录号为 840–1559。校正收据在读取未来数据前写入，读取时校验收据 SHA。独立分析以只读方式重开两段 CDF 和原生 SP3，复核归约指标、相对误差、速度及 RAC。轨道与密度的点级中间文件及状态轨迹按项目数据规则留在本地。

所有结果属于 ENGINEERING_REPLICATION、CONDITIONAL_HINDCAST、EXPOSED_HISTORICAL_DEVELOPMENT_DATE 和 PROVISIONAL_SP3_REFERENCED_ORBIT_RESIDUAL。近似 Map A、演示气动和不完整受力限制适用。SVG 使用可选择的中文字体，查看端需要系统 CJK 字体。

# V90 外部证据人工交接

状态为 MANUAL_REVIEW_REQUIRED / NOT_SENT。对本地原始证据目录和已登记回复清单的定向检查未发现新增 NCAR 正式回复。邮箱中的未登记回复未核验。

## P0 影响密度验证

- **NCAR/HAO**。复用 [V2.2 正文](../thermosphere_slr_zg_reference_v86/TIEGCM_ZG_EXTERNAL_REGISTRATION_REQUEST_V2_2.md)，只附 [脱敏配置](../thermosphere_slr_zg_reference_v86/zg_v2_2_public_attachment.md)。核对发件人和机构占位符，人工确认发送政策。官方 HAO 首页仍列出 TGCM moderated list，2.0 官方 contact 页也列出同一路由。订阅页面本轮未能打开，发送资格待人工确认。验收需明示 2.0 原生地理纬度定义、ZG 外部零面和垂向、zbound 与动态 z_lbc 的参考面、外部地固 XYZ 到原生 lon/lat/ZG 的版本明确算法，以及可独立复算的控制点和误差界。仅确认定义的回信须按证据范围归档。 [HAO 主站](https://www.hao.ucar.edu/modeling/tgcm/) · [2.0 联络页](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/contact.html)
- **GFZ**。沿用 [V55 咨询稿](../../docs/V55_GFZ_INQUIRY_EN.md)，附件只需两条缺测日期、当前和历史响应 SHA，以及 [V66 回复登记](../thermosphere_gfz_gap_fill_v66/gfz_reply_evidence.json)。验收要求官方发布的同定义 observed 修订值、UTC 时刻、发布日期和可复核来源。若考虑异源 observed，先独立审批并冻结新政策。

## P1 影响正式轨道比较

- **ESA/TU Delft**。复用 [V84 ESA 问题稿](../thermosphere_swarm_product_independence_v84/esa_followup_questions.md) 和 [V89 咨询更新](../thermosphere_slr_ilrs_eccentricity_v89/external_request_update_v89.md) 中的轨道部分。验收要求明确参考点、观测历元、实物版本和 0301/0504/0201 血缘。条件性质心参考可用于时间和接口工程。

## P2 厘米级 SLR 专项

- **ILRS / 测站运营方 / ESA/TU Delft**。保留 [V89 咨询更新](../thermosphere_slr_ilrs_eccentricity_v89/external_request_update_v89.md)。待取得历史站端校准、目标光学修正、0402 实物、有效质心参考关系和独立留出证明后再恢复。当前为 PAUSED_PENDING_EXTERNAL_EVIDENCE。

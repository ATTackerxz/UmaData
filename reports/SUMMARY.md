# UmaData 数据总览

- 生成时间：2026-12-02 13:41:04 +0800
- 数据库：`UmaData.db`（本文件由 `scripts/report.py` 自动生成）
- 数据源：7 个；原始文件：176 个；表：43 张

- 最近导入：run_id=1 状态=ok 完成于 2026-12-02T13:33:38+0800

## 核心统计（任务要求口径）

| 指标 | 数值 |
|---|---|
| 马娘数量（角色本体 uma） | 146 |
| 马娘数量（育成卡变体 uma_variant） | 276 |
|   育成卡·国服来源 | 198 |
|   育成卡·日服来源 | 78 |
| 支援卡数量（support_card） | 568 |
|   支援卡·国服来源 | 434 |
|   支援卡·日服来源 | 134 |
|   已回填 card_type | 568 |
| 事件数量（event） | 21340 |
| 事件选项数量（event_choice） | 24179 |
| 事件奖励数量（event_reward） | 27968 |
|   已结构化（structured） | 25470 |
|   部分结构化（partial） | 2377 |
|   无法解析（unparsed） | 121 |
| State Delta 条数（state_delta） | 74977 |
| 无法解析奖励占比 | 0.43% |
| 奖励结构化率 | 91.07% |
| 技能数量（skill） | 2194 |
| 赛事数量（race） | 376 |
| 赛道数量（course） | 137 |
| 育成目标数量（uma_goal） | 1615 |
| 国服名称映射覆盖率（含上游未翻译） | 63.80% |
| 国服名称映射覆盖率（仅真实简中） | 55.22% |
| 跨源冲突数量（data_conflict） | 781 |
| 已知数据缺口（data_gap） | 15 |
| 溯源行数 / 已交叉验证 | 47351 / 9215（19.46%） |

## 剧本覆盖率

| 剧本 | 来源 | 总回合 | 马娘变体 | 变体覆盖率 | 支援卡 | 卡覆盖率 | 剧本事件 | 机制常量 |
|---|---|---|---|---|---|---|---|---|
| larc | umaai-larc | 67 | 159 | 57.61% | 362 | 63.73% | 20 | 23 |
| uaf | umaai-uaf | 78 | 171 | 61.96% | 387 | 68.13% | 18 | 18 |
| mecha | umaai-master | 78 | 198 | 71.74% | 434 | 76.41% | 0 | 16 |

## 名称映射覆盖率（简中）

`cn_coverage` 含上游未翻译的日文原文；`cn_native_coverage` 只统计经 `crossval.classify_name_scripts` 判定为真实简中的条目。

| 实体 | 总数 | 日文 | 简中(含未翻译) | 简中覆盖率 | 真实简中 | 真实简中覆盖率 |
|---|---|---|---|---|---|---|
| uma | 136 | 136 | 104 | 76.47% | 104 | 76.47% |
| uma_variant | 276 | 276 | 156 | 56.52% | 156 | 56.52% |
| support_card | 568 | 557 | 419 | 73.77% | 419 | 73.77% |
| race | 376 | 376 | 362 | 96.28% | 167 | 44.41% |
| skill | 2194 | 2194 | 1229 | 56.02% | 1124 | 51.23% |
| track | 17 | 17 | 11 | 64.71% | 4 | 23.53% |
| friend_chara | 8 | 8 | 0 | 0.00% | 0 | 0.00% |

> 分母为 `name_entry` 中出现过的实体数，可能小于对应表的行数（例如 `uma` 表 146 行，其中 136 个 chara_id 有名称记录）。

## 事件结构化程度

| 类别 | 事件数 |
|---|---|
| character | 17012 |
| support_card | 2015 |
| random_common | 1650 |
| support_card_chain | 490 |
| friend_outing | 48 |
| scenario_fixed | 38 |
| scenario_after_action | 36 |
| scenario_before_action | 15 |
| friend_after_training | 8 |
| friend_final | 8 |
| friend_new_year | 8 |
| automation_policy | 6 |
| scenario_before_simulation | 3 |
| scenario_after_simulation | 2 |
| scenario_before_predict | 1 |

| 奖励类型 | 数量 |
|---|---|
| conditional | 4526 |
| deterministic | 16749 |
| random | 6693 |

| 解析状态 | 数量 |
|---|---|
| partial | 2377 |
| structured | 25470 |
| unparsed | 121 |

State Delta 字段使用频次（前 25）：

| 字段 | 条数 |
|---|---|
| skill_pt | 10308 |
| hp | 8594 |
| relation | 6707 |
| speed | 5813 |
| power | 5719 |
| random_status | 5499 |
| guts | 5370 |
| skill_hint | 5152 |
| stamina | 5059 |
| motivation | 5032 |
| wisdom | 4921 |
| status_effect | 3952 |
| unknown | 1695 |
| skill | 446 |
| max_hp | 258 |
| fan_count | 239 |
| scenario_resource | 85 |
| outing_step | 81 |
| refresh_turn | 16 |
| training_level | 11 |
| aptitude_pt | 9 |
| next_turn_specialty_rate | 8 |
| factor | 3 |

## 完整性

| 检查项 | 结果 |
|---|---|
| PRAGMA quick_check | ok |
| 外键违例 | 0 |
| 孤儿行合计 | 0 |

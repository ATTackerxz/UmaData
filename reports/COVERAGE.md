# 数据覆盖率报告

- 生成时间：2026-12-02 21:51:14 +0800
- 覆盖率同时给出「含上游未翻译」与「仅真实简中」两个口径，避免虚高。

## 1. 实体覆盖

| 表 | 行数 |
|---|---|
| source | 7 |
| raw_file | 176 |
| import_run | 1 |
| row_provenance | 47351 |
| name_entry | 18732 |
| uma | 146 |
| uma_variant | 276 |
| uma_variant_status | 4823 |
| uma_growth | 4823 |
| uma_aptitude | 143 |
| uma_goal | 1615 |
| uma_turn_flag | 4575 |
| uma_free_race | 189 |
| uma_skill_hint | 21475 |
| support_card | 568 |
| support_card_level | 2780 |
| support_card_level_cn | 5915 |
| support_card_skill | 4094 |
| support_card_hint_status | 1198 |
| skill | 2194 |
| skill_invoke | 2745 |
| skill_info_text | 2917 |
| track | 17 |
| course | 137 |
| race | 376 |
| race_variant | 738 |
| training_base | 25 |
| scenario | 16 |
| scenario_constant | 58 |
| score_table | 8403 |
| event | 21340 |
| event_choice | 24179 |
| event_reward | 27968 |
| state_delta | 74977 |
| status_effect | 49 |
| factor | 1 |
| id_mapping | 19234 |
| doc_note | 16 |
| factor_value | 1360 |
| enum_term | 58 |
| data_conflict | 781 |
| data_gap | 15 |
| coverage_stat | 429 |

## 2. 国服（简中）名称覆盖

| 实体 | 总数 | 日文 | 简中(含未翻译) | 真实简中 | 双语(日+简中) | cn_coverage | cn_native_coverage |
|---|---|---|---|---|---|---|---|
| uma | 136 | 136 | 104 | 104 | 104 | 76.47% | 76.47% |
| uma_variant | 276 | 276 | 156 | 156 | 156 | 56.52% | 56.52% |
| support_card | 568 | 557 | 419 | 419 | 408 | 73.77% | 73.77% |
| race | 376 | 376 | 362 | 167 | 362 | 96.28% | 44.41% |
| skill | 2194 | 2194 | 1229 | 1124 | 1229 | 56.02% | 51.23% |
| track | 17 | 17 | 11 | 4 | 11 | 64.71% | 23.53% |
| friend_chara | 8 | 8 | 0 | 0 | 0 | 0.00% | 0.00% |
| _overall | 3575 | — | 2281 | 1974 | — | 63.80% | 55.22% |

> `_overall` 行为全部实体合计口径；各实体分母为 `name_entry` 中出现过的实体数，可能小于对应表行数。

## 3. 剧本覆盖（LArc / UAF / mecha）

| 剧本 | 来源 | 总回合 | 马娘变体 | 变体覆盖率 | 支援卡 | 卡覆盖率 | 剧本事件 | 事件回合 | 评分表行 | 机制常量 |
|---|---|---|---|---|---|---|---|---|---|---|
| larc | umaai-larc | 67 | 159 | 0.5761 | 362 | 0.6373 | 20 | 16 | 2801 | 23 |
| uaf | umaai-uaf | 78 | 171 | 0.6196 | 387 | 0.6813 | 18 | 13 | 2801 | 18 |
| mecha | umaai-master | 78 | 198 | 0.7174 | 434 | 0.7641 | 0 | 0 | 2801 | 16 |

> 「机制常量」按 `source_key` 统计（该剧本 UmaAi 侧常量数）。`UmaDataClient.scenario_constants(key)` 返回全部来源，例如 larc 另有 1 条来自 umasim 的 `larc.raceList`，API 共返回 24 条。

## 4. 事件奖励结构化覆盖

| 指标 | 数值 |
|---|---|
| 事件总数 | 21340 |
| 选项总数 | 24179 |
| 奖励总数 | 27968 |
| structured | 25470（91.07%） |
| partial | 2377（8.50%） |
| unparsed | 121（0.43%） |
| State Delta 总数 | 74977 |
| 无奖励的选项数 | 32 |
| 条件型奖励 | 6503 |
| 概率型奖励 | 391 |

## 5. 交叉验证覆盖

| 对象 | 比对单元 | 一致 | 不一致 | 跳过(NULL) | row_provenance 已验证行 |
|---|---|---|---|---|---|
| 马娘初始五维 `uma_variant_status` | 528 | 528 | 0 | 0 | 726 / 726（100.00%） |
| 马娘成长率 `uma_growth` | 528 | 528 | 0 | 0 | 726 / 726（100.00%） |
| 支援卡等级效果 `support_card_level(_cn)`（按字段） | 22910 | 22205 | 705 | 5815 | 7030 / 7910（88.87%） |

支援卡 `hint_level` 不做等值比对：两侧语义不同，详见 `VERSION_DIFF.md` 与 `data_conflict` 中 `entity_type='convention:support_card_hint_level'` 的记录。

| 表 | 溯源行 | 已交叉验证 | 验证率 |
|---|---|---|---|
| enum_term | 7 | 7 | 100.00% |
| event | 21334 | 0 | 0.00% |
| name_entry | 11671 | 0 | 0.00% |
| race | 738 | 0 | 0.00% |
| scenario_constant | 58 | 0 | 0.00% |
| skill | 2194 | 0 | 0.00% |
| support_card | 1183 | 0 | 0.00% |
| support_card_level | 2780 | 1900 | 68.35% |
| support_card_level_cn | 5130 | 5130 | 100.00% |
| uma_growth | 726 | 726 | 100.00% |
| uma_variant | 804 | 726 | 90.30% |
| uma_variant_status | 726 | 726 | 100.00% |

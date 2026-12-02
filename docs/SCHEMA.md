# 数据库 Schema

`UmaData.db`：**43 张表 / 4 个视图 / 13 个索引**，由 `umadata/schema.py` 的
`SCHEMA_SQL` 单一来源定义，`apply_schema()` 幂等（可重复调用）。

设计约定：

- **稳定 ID 优先**：跨源关联一律走游戏内 ID（`card_id`、`variant_id`、`chara_id`、
  `skill_id`），**不依赖翻译名称**。无稳定 ID 的实体（赛事）用本库合成
  `race_uid`，并在 `race_variant` / `id_mapping` 中保留各源的外部编号。
- **原始数据与清洗结果分离**：`raw/` 存原文（含 sha256 清单），库内只存清洗后的
  结构化数据 + 指向原文的 `raw_locator`。同一实体的多源数值**分表并存**
  （如 `support_card_level` 日服 / `support_card_level_cn` 国服），不互相覆盖。
- **不确定即保留**：无法解析的表达式进 `event_reward.raw_text` +
  `parse_status='unparsed'` + `parse_note`；无法求值的标量进
  `state_delta.op='unknown'` + `value_text`。从不猜测数值。
- **溯源三件套**：绝大多数业务表都带 `source_key` / `raw_file_id` / `raw_locator`
  / `server` / `fetched_at`；行级溯源另存 `row_provenance`（主键
  `(table_name, row_key, source_key)`）。
- **外键开启**：`db.connect()` 执行 `PRAGMA foreign_keys = ON`，构建后
  `PRAGMA foreign_key_check` 为空（有测试守护）。

## 表分组

### 1. 溯源、冲突与指标（7）

| 表 | 行数 | 用途 |
| --- | --- | --- |
| `source` | 7 | 数据源清单：upstream_url、branch、commit_sha、version_tag、license、license_notes、server、data_version、fetched_at、notes(JSON) |
| `raw_file` | 175 | 每个原始文件的 rel_path、**sha256**、bytes、探测到的 encoding |
| `import_run` | 1 | 每次构建一行：started_at / finished_at / script / args_json / status / message |
| `row_provenance` | 46383 | 行级溯源，含 **cross_validated** 标记（9215 行为 1） |
| `data_conflict` | 766 | 跨源数值冲突：entity_type、entity_id、field、values_json（各源原值）、severity(error/warn/info)、**resolution**、note |
| `data_gap` | 15 | 已知缺口：priority(P0/P1/P2)、area、description、reason、suggested_source |
| `coverage_stat` | 429 | 全部统计指标（扁平 `stat_key` → `value` / `value_text` / `detail_json`），报告脚本只读此表即可复述结论 |

### 2. 名称与 ID 映射（2）

| 表 | 行数 | 用途 |
| --- | --- | --- |
| `name_entry` | 17764 | 多语言名称。`lang` 保留上游标注（zh-CN/ja/en），**`script` 是本库判定的真实书写系统**（zh-Hans/ja/latin）。唯一键 `(entity_type, entity_id, lang, name, source_key)` |
| `id_mapping` | 19234 | 跨服 ID 映射：entity_type、cn_id、jp_id、global_id、confidence(high/medium)、method、note |

`id_mapping` 当前构成：

| entity_type | 条数 | confidence | method |
| --- | --- | --- | --- |
| `event` | **16916** | high | `bwiki_story_id`——国服 Wiki 的真实游戏内 `story_id`，按 `story_id` 显式去重（同一 story_id 可挂多个归属） |
| `skill` | 1229 | high | `identical_game_id`——两服及以上给出同一 `skill_id` 才写入，`note` 列留证据源 |
| `support_card` | 422 | high | `identical_game_id` |
| `uma_variant` | 198 | high | `identical_game_id` |
| `uma` | 107 | high | `variant_id//100` 推导 |
| `race` | 362 | medium | 按 turn+distance+ground+grade 匹配 UAT `race.csv` |

### 3. 马娘（9）

| 表 | 行数 | 关键列 |
| --- | --- | --- |
| `uma` | 146 | chara_id（角色本体）、data_status |
| `uma_variant` | 276 | variant_id、chara_id、rarity、max_star、image_color、server |
| `uma_variant_status` | 4823 | variant_id、**star**、**awakening**、speed/stamina/power/guts/wisdom |
| `uma_growth` | 4823 | variant_id、star、awakening、五维成长率（`*_bonus`） |
| `uma_aptitude` | 143 | subject_type(uma/support_card)、subject_id、距离/场地/跑法适性（`*_rank` 数值 + `*_rank_text` 字母） |
| `uma_goal` | 1615 | chara_id、goal_index、turn、race_uid、race_name、need_fan、get_fan、grade、distance、ground |
| `uma_turn_flag` | 4575 | variant_id、turn、raw_turn、flag |
| `uma_free_race` | 189 | variant_id、start_turn、end_turn、required_count |
| `uma_skill_hint` | 21475 | variant_id、star、awakening、skill_name、lang |

`uma_variant_status` / `uma_growth` 以 `(variant_id, star, awakening)` 为粒度，
同一育成卡在 1~5 星、0~5 觉醒下各有一行，因此行数远大于 `uma_variant`。

### 4. 支援卡（5）

| 表 | 行数 | 关键列 |
| --- | --- | --- |
| `support_card` | 568 | card_id、chara_id、rarity、**card_type**、**card_type_raw**、max_level_min/max、unique_effect_* |
| `support_card_level` | 2780 | **日服**逐上限解放档（limit_break 0~4）效果，含 `friend`、`motivation`、五维加成、`initial_*`、`race_bonus`、`fan_bonus`、`hint_level`、`hint_frequency`、`specialty_rate`、`event_recovery`、`event_effect`、`failure_rate`、`hp_cost`、`skill_pt_bonus` 等；`u_*` 前缀列为该字段的「上限解放后追加值」 |
| `support_card_level_cn` | 5915 | **国服**逐档效果，列名沿用上游拼音：`you_qing`(友情)、`gan_jing`(干劲)、`initial_jiban`(初始羁绊)、`hint_prob_increase`(提示概率提升)、`de_yi_lv`(得意率)、`sai_hou`(赛后)、`wiz_vital_bonus`、`event_recovery_amount_up`、`event_effect_up`；另有 `bonus_json` / `initial_bonus_json` / `hint_bonus_json` 三个数组列 |
| `support_card_skill` | 4094 | card_id、skill_name、lang |
| `support_card_hint_status` | 1198 | card_id、status_type、value（提示涉及的属性） |

**两张等级表并存是刻意的**：中日数值确有差异（见 `docs/DATA_DICTIONARY.md`），
国服育成决策应读 `support_card_level_cn`，`support_card_level` 供交叉验证。

### 5. 技能（3）

| 表 | 行数 | 关键列 |
| --- | --- | --- |
| `skill` | 2194 | skill_id、group_id、rarity、skill_type、**sp_cost**、activate_lot、holder、description、info_json |
| `skill_invoke` | 2745 | skill_id、invoke_index、conditions_json、effects_json、duration |
| `skill_info_text` | 2917 | skill_name、holder、description、rating_text、condition_expr、detail_text |

`sp_cost`（技能价格）已入库，并与国际服 `skills.json` 的 `cost` 交叉验证：
643 个共有技能中 430 个一致、213 个不一致（属版本差，`info` 级留档，不覆盖既有值）。
`skill_info_text` 另存国际服的 `description` / `rating_text` / `condition_expr` /
`detail_text` 原文。**技能提示折扣规则与前置树仍缺失**（`data_gap` P1）。

### 6. 比赛与场地（4）

| 表 | 行数 | 关键列 |
| --- | --- | --- |
| `track` | 17 | track_id、name、name_lang |
| `course` | 137 | course_id、track_id、distance、distance_type、surface、turn_direction、lane_max、finish_time_min/max、corners_json、straights_json、slopes_json、course_set_status_json、tight_track、run_up |
| `race` | 376 | race_uid（**本库合成**）、turn、grade_code、grade、distance、distance_type、ground、ground_code、course_name、need_fan、get_fan、id_synthesized |
| `race_variant` | 738 | race_uid、source_key、**external_id**、time_label、direction、inner_outer |

赛事无跨服稳定的游戏内 ID，因此 `race_uid` 为合成键，各源的原始编号保存在
`race_variant.external_id`，并映射进 `id_mapping(entity_type='race', confidence='medium')`。

### 7. 剧本与育成机制（4）

| 表 | 行数 | 关键列 |
| --- | --- | --- |
| `scenario` | 16 | scenario_key、total_turn、source_key、notes |
| `scenario_constant` | 58 | scenario_key、name、kind、**value_json**、shape、comment |
| `score_table` | 8403 | status_value → score（育成评分换算表） |
| `training_base` | 25 | status_type、level、五维基础上升量、skill_pt、hp_cost、failure_rate |

`scenario_constant` 承载剧本的数值级常量（LArc 23 条国服 + 1 条日服、UAF 18 条、
mecha 16 条）。⚠️ `coverage_stat` 中 `scenarios.<key>.scenario_constants`
**只统计该剧本主来源（国服 UmaAi）的条数**，日服补充的常量不计入，
因此可能小于 `SELECT COUNT(*) FROM scenario_constant WHERE scenario_key=?`。

### 8. 事件与 State Delta（4）

四层结构，是本库最重要的部分：

```
event (21340)
  └─ event_choice (24179)          -- 多选项；可带 condition_json 与 probability
       └─ event_reward (27968)     -- kind: deterministic / random / conditional
            └─ state_delta (74977) -- field / op / value_num / value_text / target / note
```

| 表 | 关键列 |
| --- | --- |
| `event` | event_uid、**category**、owner_type(chara / chara_variant / support_card / support_chara / scenario / generic)、owner_id、owner_name、title、title_lang、**chain_uid**、**chain_index**、turn、phase、scenario_key、**is_approximation**、description |
| `event_choice` | event_id、choice_index、label、condition_json、probability |
| `event_reward` | choice_id、**kind**、**probability**、condition_json、**raw_text**、**parse_status**、parse_note |
| `state_delta` | reward_id、**field**、**op**(add/set/multiply/unknown)、value_num、value_text、target、note |

- 一个选项可以有多条 reward（确定性 + 随机分支 + 条件分支并存）。
- `event_reward.probability` 支持随机奖励与条件概率（由上游
  `Random.nextDouble() < p` / `Random.nextInt(n) < k` 解析得到）。
- **事件链**通过 `chain_uid` + `chain_index` 表达；日服源用 `state_delta` 里的
  `outing_step`（op=`set`）记录链推进到的步数，国际服源用
  `value_text='Event chain ended'` 标记链尾（共 178 条链 / 490 个事件）。
- `event_uid` 的前缀标明来源与索引方式（`bwiki-story:` / `uaa-` / `uaa-chain:` /
  `umasim-` / `uat-policy:`），完整约定见 `docs/DATA_DICTIONARY.md` §4.8。
- `is_approximation=1` 标记「本库根据上游语义近似还原」的事件，供下游谨慎使用。
- `state_delta.target` 用于羁绊（支援卡/角色名）与技能提示（技能名）等定向变化。
- `field='scenario_resource'` 承载剧本特殊资源变化（LArc 技能点/海外远征等）。

`event.category` 取值（括号为当前条数）：`character`(17012)、`support_card`(2015)、
`random_common`(1650)、`support_card_chain`(490)、`friend_outing`(48)、
`scenario_fixed`(38)、`scenario_after_action`(36)、`scenario_before_action`(15)、
`friend_after_training`(8)、`friend_final`(8)、`friend_new_year`(8)、
`automation_policy`(6)、`scenario_before_simulation`(3)、
`scenario_after_simulation`(2)、`scenario_before_predict`(1)。

按来源拆分：国服 Wiki 17376（`character` / `support_card` / `random_common`）、
国际服 3829（`character` / `support_card` / `support_card_chain` / `scenario_fixed`）、
日服 umasim 129（友人事件与剧本事件）、国服自动化策略 6。

国服 Wiki 的事件行由两个导入器分工写入，**都是同一批 `event` 行**（详情页不新建事件）：

- `umadata/ingest/biliwiki.py` — `模块:事件数据库` 注册表，给出真实 `story_id`、
  四类归属、`category` 与简中标题（`event.raw_locator` 指向 `modules/event_db*.lua`）。
- `umadata/ingest/biliwiki_events.py` — 正文事件详情页的 `{{事件}}` 模板，给出
  逐选项文本与效果（`event_reward.raw_locator` 指向 `event_pages/chunk_*.json`）。
  当前 17376 行中 **9843 行**带选项与 State Delta；其余 7533 行是 Wiki 尚未建
  详情页的事件（`data_gap` P1「国服事件详情页覆盖不全」）。
  同一 `story_id` 会按「事件 × 归属」展开成多行，选项对**每一行都写一份**，
  使下游无论按角色、育成卡还是支援卡取事件都能拿到完整效果。

⚠️ 跨服事件对齐仍是 P0：详情页给出的 `story_id ↔ 日文标题 ↔ 简中标题`
（`name_entry(entity_type='event')`）是目前唯一可靠的桥，
国际服上游不含任何游戏内 ID，故不做臆测匹配。

### 9. 状态效果、因子与文档（4）

| 表 | 行数 | 关键列 |
| --- | --- | --- |
| `status_effect` | 49 | effect_key、effect_id、category、name_ja、name_cn |
| `factor` | 1 | factor_key、kind、name、lang、grade、description |
| `factor_value` | 1360 | variant_id、variant_name、status_type、value、lang（继承因子相关） |
| `enum_term` | 58 | term_key、**term_group**、code、name_cn、name_ja（枚举术语字典） |
| `doc_note` | 16 | scope、scope_key、title、lang、**content**（剧本机制备忘录的**摘要 + 原文指针**；umasim 为 AGPL-3.0-or-later，正文不入本库，见 `docs/SOURCES.md` 第 4 节） |

## 视图（4）

| 视图 | 用途 |
| --- | --- |
| `v_event_delta` | 事件 → 选项 → 奖励 → State Delta 的一体化扁平视图，**UmaEngine 适配器的首选读取入口** |
| `v_uma_variant_cn` | 育成卡 + 中日名称 + 成长率 + 五维（按 star/awakening 展开） |
| `v_support_card_cn` | 支援卡 + 中日名称 + 逐档效果（友情/干劲/初始羁绊/提示等级/得意率/赛后加成等） |
| `v_race_bilingual` | 赛事 + 中日双语名 |

## 索引（13）

`ix_name_lookup`(name_entry 查询)、`ix_name_text`(名称模糊搜索)、
`ix_event_category`、`ix_event_owner`、`ix_event_chain`、`ix_reward_parse`、
`ix_delta_reward`、`ix_delta_field`、`ix_variant_chara`、`ix_goal_chara`、
`ix_race_turn`、`ix_conflict_entity`、`ix_enum_group`。

## 枚举取值

全部枚举在 `umadata/schema.py` 中集中定义，`scripts/validate_db.py` 会逐表校验
库内取值不越界：

- `SERVERS` = cn / jp / global / unknown
- `LANGS` = zh-CN / ja / en / unknown
- `NAME_SCRIPTS` = zh-Hans / ja / latin / unknown
- `PARSE_STATUS` = structured / partial / unparsed
- `REWARD_KINDS` = deterministic / random / conditional
- `DELTA_OPS` = add / set / multiply / unknown
- `DELTA_FIELDS`（24 个）= speed / stamina / power / guts / wisdom / skill_pt / hp /
  max_hp / motivation / relation / outing_step / skill_hint / skill / scenario_resource /
  refresh_turn / fan_count / aptitude_pt / training_level / next_turn_specialty_rate /
  status_effect / random_status / factor / race_result / unknown
- `SUPPORT_CARD_TYPES` = 0 speed / 1 stamina / 2 power / 3 guts / 4 wisdom /
  **5 friend** / **6 group**（已修正上游注释错误）
- `SUPPORT_CARD_RARITY` = 1 R / 2 SR / 3 SSR
- `APTITUDE_RANK` = 7 A / 6 B / 5 C / 4 D / 3 E / 2 F / 1 G
- `RACE_GRADE_BY_CODE` = 100 G1 / 200 G2 / 300 G3 / 400 OP / 700 Pre-OP / 900 DEBUT
- `ENTITY_TYPES` = uma / uma_variant / support_card / skill / race / track / course /
  scenario / event / status_effect / factor / training / other
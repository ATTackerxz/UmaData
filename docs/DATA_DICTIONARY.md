# 数据字典：列语义与跨服口径

本文解释 UmaData 中容易误读的列语义、量纲与跨服口径。表结构清单见 `docs/SCHEMA.md`。

## 1. 通用溯源列

几乎所有业务表都带这五列，含义一致：

| 列 | 含义 |
| --- | --- |
| `source_key` | 该行来自哪个数据源（`umasim` / `umaai-master` / `umaai-larc` / `umaai-uaf` / `umamusume-auto-trainer`） |
| `raw_file_id` | 指向 `raw_file.raw_file_id`，可回查原文件与其 sha256 |
| `raw_locator` | 原始记录位置，如 `umasim/data/chara.txt#L354`、`UmaAi-LArc/db/cardDB.json#10001/cardValue[0]`、`.../manifest.py#L18` |
| `server` | 该行的服务器归属：`cn` / `jp`（`global` 本轮无数据） |
| `fetched_at` | 采集时间（ISO 8601 带时区） |

⚠️ `server` 记录的是**该行入库来源的归属**，不是实体的服务器可用性。
两服共用的 ID 只保留一行，因此按 `server` 分组统计不等于「该服有多少实体」；
共用/独有口径请以 `crossval.shared_entities.*`（`coverage_stat`）或 `id_mapping` 为准。

## 2. 名称：`lang` 与 `script` 的区别

`name_entry` 有两个语言相关列，**含义不同，不可混用**：

| 列 | 来源 | 含义 |
| --- | --- | --- |
| `lang` | **上游标注**，本库不修改 | 上游认为该名称属于哪种语言 |
| `script` | **本库判定**（`crossval.classify_name_scripts`） | 该文本**实际**是什么书写系统 |

判定规则：

- `lang='zh-CN'` 且（含假名 **或** 与同实体的日文名逐字相同）→ `script='ja'`（上游未翻译）
- `lang='zh-CN'` 且不含假名且与日文名不同 → `script='zh-Hans'`（真实简中译名）
- `lang='ja'` → `script='ja'`
- `lang='en'` → `script='latin'`
- 其他 `lang` → `script=NULL`（不猜测）

**为什么重要**：上游 `UmamusumeAutoTrainer` 的 `race.csv` 只翻译了部分赛事名，
195/362 条仍是日文原文。若按 `lang='zh-CN'` 统计，赛事简中覆盖率会虚高到 96.28%；
按 `script='zh-Hans'` 统计才是真实的 **44.41%**。

因此覆盖率有**两个口径**（`stats.name_coverage`）：

| 指标 | 口径 | 用途 |
| --- | --- | --- |
| `cn_coverage` | `lang='zh-CN'` 的条目占比（含未翻译） | 与上游口径对齐 |
| `cn_native_coverage` | `script='zh-Hans'` 的条目占比 | **可用于生产的真实简中覆盖率** |
| `bilingual_coverage` | 同时具备真实简中与日文的占比 | 双语展示可用性 |

当前实测：

| 实体 | 总数 | ja | zh-CN | 其中真简中 | cn_coverage | cn_native_coverage |
| --- | --- | --- | --- | --- | --- | --- |
| `uma` | 136 | 136 | 104 | 104 | 76.47% | 76.47% |
| `uma_variant` | 276 | 276 | 156 | 156 | 56.52% | 56.52% |
| `support_card` | 568 | 557 | 419 | 419 | 73.77% | 73.77% |
| `race` | 376 | 376 | 362 | **167** | 96.28% | **44.41%** |
| `skill` | 2194 | 2194 | **1229** | **1124** | **56.02%** | **51.23%** |
| `track` | 17 | 17 | 11 | 4 | 64.71% | 23.53% |
| `friend_chara` | 8 | 8 | **0** | 0 | 0% | 0% |

⚠️ `lang='en'` 有两类来源，**可信度不同**：

- `uma_variant` 的 159 条来自 UmaAi 的**罗马音字段**，是转写而非国际服官方译名；
- `skill` 的 643 条来自国际服 `skills.json` 的**官方英文名**，可直接用于英文展示。

技能简中名的 1229 条来自国服 Wiki `模块:技能简中数据库内容`，其中 1124 条经字形判定
为真实简中（`script='zh-Hans'`），另 105 条与日文名逐字相同（`script='ja'`，上游未翻译）。
仍未覆盖的 965 条已登记 `data_gap`，**不做机器翻译填充**。

## 3. 支援卡

### 3.1 `card_type` 与 `card_type_raw`

| 列 | 含义 |
| --- | --- |
| `card_type_raw` | **上游原值**，两种形态并存：UmaAi 的数字码字符串（`'0'`~`'6'`）或 umasim 的类型标签（`スピード` / `友人` / `グループ` 等） |
| `card_type` | **交叉验证后回填的规范英文名**：speed / stamina / power / guts / wisdom / friend / group |

映射依据 `schema.SUPPORT_CARD_TYPES`（数字码）与 `schema.CARD_TYPE_BY_NAME`（多语种标签）。

⚠️ **上游注释错误已修正**：UmaAi `UmaSimulator/SupportCard/SupportCard.h:19`
注释写「0速1耐2力3根4智**5团队6友人**」，把 5/6 写反了。
经 422 张两服共用卡的日服类型列多数投票 + 简中卡名前缀（`[友]` / `[团]`）双重印证，
实际为 **5=friend（友人）、6=group（团队）**。全部 568 张卡已按此回填，
投票明细存于 `coverage_stat` 的 `crossval.card_type.vote_detail.*`，
冲突以 `error` 级留档（`data_conflict.entity_type='enum:support_card_type'`）。

当前分布：speed 128、guts 113、power 102、wisdom 101、stamina 98、friend 21、group 5。

### 3.2 `rarity` 量纲

实测 `support_card.rarity == card_id // 10000` 在**全部 568 张卡上成立（0 例外）**：

- `1` = R（card_id 1xxxx）
- `2` = SR（card_id 2xxxx）
- `3` = SSR（card_id 3xxxx）

中日两源取值口径一致，因此可直接用 `card_id` 前缀做粗校验。见 `schema.SUPPORT_CARD_RARITY`。

### 3.3 `limit_break`（上限解放档）

两张等级表都以 `(card_id, limit_break)` 为粒度，`limit_break` 取值 **0~4**（0 破~4 破）。
⚠️ 这**不是**支援卡等级（1~50）。逐等级效果表缺失，已登记为 P1 缺口。

### 3.4 日服表与国服表的列名对照

`support_card_level`（日服 umasim）与 `support_card_level_cn`（国服 UmaAi）
列名体系不同。**经交叉验证确认可直接对比的只有 5 组**
（`crossval.CARD_LEVEL_FIELD_MAP`，其余列只有一侧有值，不可比）：

| 国服列（拼音） | 国服含义 | 日服列 | 可比实例 | 不一致 |
| --- | --- | --- | --- | --- |
| `you_qing` | 友情加成 | `friend` | 5095 | **0** |
| `gan_jing` | 干劲效果 | `motivation` | 3815 | 380 |
| `initial_jiban` | 初始羁绊 | `initial_relation` | 5415 | 325 |
| `hint_prob_increase` | 提示概率提升 | `hint_frequency` | 4075 | **0** |
| `de_yi_lv` | 得意率 | `specialty_rate` | 4510 | **0** |

国服单侧列（日服无对应，不参与比对）：`hint_level`（语义不同，见 3.5）、
`sai_hou`（赛后加成）、`wiz_vital_bonus`、`event_recovery_amount_up`、
`event_effect_up`，以及三个数组列 `bonus_json` / `initial_bonus_json` / `hint_bonus_json`
（长度 6 的整数数组，按上游顺序对应各属性的追加值）。

日服单侧列：`max_level`、五维 `*_bonus`、`training_effect`、`initial_*`（五维）、
`race_bonus`、`fan_bonus`、`event_recovery`、`event_effect`、`failure_rate`、
`hp_cost`、`skill_pt_bonus`、`wisdom_friend_recovery`、`initial_skill_pt`，
以及全部 `u_*` 前缀列（该字段在上限解放后的**追加值**）。

**使用建议**：国服育成决策读 `support_card_level_cn`；
`support_card_level` 用于交叉验证，以及补齐国服未提供的字段（如五维加成、赛后/粉丝加成）。
两者不可混为一行使用，混用前必须确认字段语义一致。

⚠️ `support_card_level_cn` 对同一 `(card_id, limit_break)` **最多有 3 行**
（master / LArc / UAF 三个 UmaAi 分支，共 2170 组），且 `hint_level`（2170 行）、
`event_effect_up`（100 行）、`event_recovery_amount_up`（95 行）**只有 master 分支有值**。
统一读取请走 `UmaDataClient.level_effects(card_id)`：它按 `master → larc → uaf`
逐列 coalesce 合并为一行，并附 `cn_sources` / `cn_filled_from` / `cn_branch_conflicts`
（详见 `docs/INTEGRATION.md` 第 7 节）。自行 `SELECT ... LIMIT 1` 取行会丢掉 master 独有列。

### 3.5 `hint_level`：编码语义差，**不是数据错误**

| 来源 | 语义 |
| --- | --- |
| 国服 UmaAi `support_card_level_cn.hint_level` | **绝对提示等级**（0~5） |
| 日服 umasim `support_card_level.hint_level` | **提示等级加成量**（相对基础值的增量） |

实测 2110 个可比实例：

| 组合 | 实例数 | 说明 |
| --- | --- | --- |
| cn=0, jp=0 | 570 | 双方均为 0 → 该卡无提示能力 |
| cn=1, jp=0 | 99 | 恒差 1 |
| cn=2, jp=1 | 437 | 恒差 1 |
| cn=3, jp=2 | 875 | 恒差 1 |
| cn=4, jp=3 | 116 | 恒差 1 |
| cn=5, jp=4 | 13 | 恒差 1 |
| 无法解释 | **0** | — |

即：**加成 > 0 时两者恒差 1**。字段语义不同，**不可直接比等**，也不构成数据错误。
该结论以 `info` 级登记在 `data_conflict`
（`entity_type='convention:support_card_hint_level'`），
直方图存于 `coverage_stat` 的 `crossval.hint_level_convention.histogram.*`。

### 3.6 干劲效果与初始羁绊的中日差异（+15）

**差值域为 `{0, +15}`**，不存在其他差值：

| rarity | 档位 | 可比字段实例 | 不一致 | 说明 |
| --- | --- | --- | --- | --- |
| 1 | R | 2400 | **0** | 全部 R 卡两服完全一致 |
| 2 | SR | 780 | 330 | 部分 SR 卡国服高 15 |
| 3 | SSR | 1955 | 375 | 部分 SSR 卡国服高 15 |

（可比实例 = `motivation` 3815 + `initial_relation` 5415 中两服均非 NULL 的部分；
不一致合计 705，与 `crossval.support_card_level.fields_mismatched` 一致。）

补充事实：

- 对**确有差异**的卡，差值恒为 +15，且在该卡的**全部上限解放档（0~4）上一致**
  —— 因此冲突按 `(card_id, field)` 聚合登记，共 **48 组**（42 张卡），
  而非逐档登记产生成倍噪声。
- 受影响卡号完整列表存于 `coverage_stat` 的
  `crossval.support_card_level.mismatch_cards`。
- 国服三个分支（`umaai-master` / `umaai-larc` / `umaai-uaf`）之间**完全自洽**
  （实测 2170 组 × 14 个数值列，值级冲突 0；差异仅为「某分支 NULL 而 master 有值」），
  说明差异来自**国服与日服的版本区别**，而非数据源内部矛盾。
- 其余三个可比字段（`friend` / `hint_frequency` / `specialty_rate`）**零不一致**。

处置：双方原值均保留；`data_conflict` 以 `warn` 级登记 48 组，每组都带 `resolution`。

## 4. 事件与 State Delta

### 4.1 `event_reward.kind`

| 取值 | 含义 | 当前数量 |
| --- | --- | --- |
| `deterministic` | 确定性奖励，选择该选项必然获得 | 16749 |
| `random` | 随机奖励，值来自区间（`state_delta.value_text` 形如 `3~7`）或带触发概率 | 6693 |
| `conditional` | 条件性奖励，`condition_json` 记录触发条件表达式 | 4526 |

同一个选项可以同时挂多条 reward（确定性 + 随机 + 条件并存）。

`conditional` 与 `random` 的绝大多数来自国服事件详情页：上游用条件标签
（`成功时：` / `失败时：` / `G1：` / `共通：` / `op以下：` 等）把一个选项切成若干
**结果分支**，每个分支写一条 `event_reward`，标签原文存进 `condition_json`
（形如 `{"condition": "成功时"}`）；标签含「随机 / 概率 / ランダム」或
「或（二选一）」的分支记为 `random`。**这类分支的触发概率上游没有给出**，
`probability` 一律留 `NULL`，不臆造。

### 4.2 `event_reward.parse_status`

| 取值 | 含义 | 当前数量 | 占比 |
| --- | --- | --- | --- |
| `structured` | 已完全结构化，**至少有 1 条 `state_delta`** | 25470 | 91.07% |
| `partial` | 部分结构化：主体已解析，但仍有无法求值的子表达式（保留在 `raw_text`，并在 `parse_note` 说明） | 2377 | 8.50% |
| `unparsed` | 无法解析，原文保留在 `raw_text`，原因写在 `parse_note` | 121 | **0.43%** |

校验规则（有测试守护）：`structured` 必有 delta；`unparsed` 必无 delta；
`partial` / `unparsed` 必有非空 `parse_note`。

`unparsed` 的 121 条按来源拆分：**国服 Wiki 详情页 102 条**、日服 umasim 13 条、
国服自动化策略 6 条；国际服 8148 条奖励**无一 `unparsed`**。

- **国服 102 条**：上游标注「調査中」的条目、只写了条件标签而没有效果内容的分支
  （如 `成功时：、`、`大成功：`），以及没有数值的散文式效果
  （「团队综合评级上升」「无法参加考试」「加入新成员」等）。
  `DELTA_FIELDS` 无对应字段，**不臆造映射**，原文保留在 `raw_text`、
  原因写在 `parse_note`。
- **日服 13 条**：11 条是 Twinkle Legends 的 `getBuff()`（候补心得与概率取决于
  运行时 `buffGauge` / `buffList`，**不臆造概率**），其余 2 条为 Legend
  `getMastery()` / `deleteBuff()`。
- **国服自动化 6 条**：`automation_policy` 事件，上游 UmamusumeAutoTrainer
  只记录「选了第几个选项」，**不含任何奖励数值**。

**LArc 与 UAF 两个剧本的奖励均已无 `unparsed`**；剩余项已在 `data_gap` 登记
（国服侧为 P2「国服事件效果未能全部结构化」，日服侧集中在国服未实装的
Twinkle Legends）。

只构造或重算剧本状态、不产生育成马娘数值奖励的调用（`createLArcStatus()` /
`MemberState()` / `LegendStatus()` / `UafStatus()` / UAF `calcLevelUp()`）
**不再计为 `unparsed`**，而是写入 `event_choice.label` 的说明文本，
避免虚增「无法解析的奖励」比例。Legend `dreamFest()` 的参数完全确定，已展开为
`structured`（随机 5 项训练 +N、技能点、体力、训练等级、技能提示）。

LArc `turnUpdate()` 与 UAF `applyUaf()` 的祭典结算，其源码中的确定性阈值表已展开为
`structured`（`larc.member_supporter_pt_base`、`larc.supporter_pt_turn_factor`、
`larc.is_sss_match_rate`、`uaf.festival_win_count`、`uaf.festival_bonus`）；
随机区间按源码原样写入 `value_text`，**未做任何推断或概率臆造**。

`partial` 的 2377 条按来源拆：**国际服 1999 + 国服详情页 364 + 日服 14**。
国际服那 1999 条的 `parse_note` 逐条写明缺哪部分，主要是四类：

1. **`(random)` 前缀**——上游标注「该项为随机结果」但不给概率（1512 条技能提示因此
   既缺等级又缺概率）；
2. **多档取值**——如 `Energy -5/-20`，上游未标明取值条件，`value_text` 原样保留两档；
3. **技能提示等级未标注**——`Hint for a skill related to the race` 没有等级数字；
4. **相对字段**——`Last trained stat`（最近一次训练的项）无法映射到具体五维。

以上都属于**上游信息不足**，不是解析失败；本库不补算、不臆造。

国服详情页的 364 条中，**69 条被上游标注「该分支无任何效果」且 0 个 delta**（`raw_text`
为 `无效果` / `没有效果` / `効果なし` 等）——上游明确写了
该分支无任何效果，这类是**真 0 收益**，与「收益未知」不同，消费方可直接按 0 计；
其余是「团队综合评级上升」「根据选择产生衣装特有事件分歧」「※数值根据对战对手变化」
等离线无法求值的写法。日服 14 条各含 1 个 `op='unknown'` 的 delta（见 4.3）。

### 4.3 `state_delta.op`

| 取值 | 含义 | 当前数量 |
| --- | --- | --- |
| `add` | 增量（`value_num` 可正可负） | 68830 |
| `set` | 绝对赋值（获得状态效果、习得技能、`outing_step` 设为 2 等） | 4540 |
| `unknown` | **无法确定运算**：上游是未求值的表达式，或数值本身缺失；原文保留在 `value_text` | 1607 |
| `multiply` | 预留，当前无数据 | 0 |

`op='unknown'` 的 1607 条按来源与字段拆：

- **国际服 1593 条**：其中 **1512 条是 `field='skill_hint'` 且 `value_text='等级未标注'`**
  （上游只说「获得某技能提示」，不给等级）；另 81 条是 `field='unknown'` 的流程标记
  （`Event chain ended` 44、`Standard race rewards` 25、`Can start dating` 11、其他 1）。
- **日服 14 条**：Kotlin 侧未展开的表达式——`scenario_resource` 11 条
  （`MujintoActionParam(80)` 6、`addLowestDreamGauge()` 5）与 `factor` 3 条
  （`updateFactor()`）。

### 4.4 `state_delta.field` 词典

| field | 含义 | 条数 |
| --- | --- | --- |
| `hp` / `max_hp` | 体力 / 体力上限 | 8594 / 258 |
| `skill_pt` | 技能点 | 10308 |
| `skill_hint` | 技能提示，`target` = 技能名或技能描述，`value_num` = 提示等级（等级未标注时 `op='unknown'`） | 5331 |
| `relation` | 支援卡羁绊值变化，`target` = 角色/支援卡名 | 6707 |
| `random_status` | 随机属性提升，`target` = 随机项数（属性本身不确定；85 条 `target IS NULL`） | 5499 |
| `motivation` | 心情（干劲） | 5032 |
| `speed` / `stamina` / `power` / `guts` / `wisdom` | 五维属性 | 5813 / 5059 / 5719 / 5370 / 4922 |
| `status_effect` | 状态效果（获得/消除），**`target`** 记效果名，`op='set'` | 3952 |
| `unknown` | 上游字段无法映射到具体语义，原因写在 `note`（121 条另有 `value_text`） | 1515 |
| `fan_count` | 粉丝数 | 239 |
| `skill` | 习得技能，**`target`** 记技能名，`op='set'` | 446 |
| `scenario_resource` | **剧本特殊资源**（LArc 技能点、UAF 计量表、海外远征等），`target` 标注资源名 | 85 |
| `outing_step` | 外出事件链推进到的步数，`target` = 同行角色 | 81 |
| `refresh_turn` | 消除负面状态/回神 | 16 |
| `training_level` | 训练等级 | 11 |
| `aptitude_pt` | 适性点 | 9 |
| `next_turn_specialty_rate` | 下回合得意率提升 | 8 |
| `factor` | 因子相关 | 3 |
| `race_result` | 预留，当前无数据 | 0 |

`field='unknown'` 的 1515 条**不是解析失败**，而是上游字段本身无法归入上述任一语义，
`note` 已逐条写明原因。按来源拆：

- **国服详情页 1054 条**（全部 `op='add'`）：其中 **739 条**是「之前训练对应的属性」
  「当前训练」「上一次进行练习的属性」这类**指代最近一次训练项**的写法，
  映射到任何具体五维都属臆造；其余 **315 条**是「技能点Pt」「干劲」「5种属性随机4种」等
  `DELTA_FIELDS` 未收录的上游主体。
- **国际服 461 条**：`Last trained stat`（360 条，同为「最近一次训练的项」）、
  `Event chain ended`（44 条）→ 事件链结束标记，无数值；
  `Standard race rewards`（25 条）→ 上游未展开比赛奖励数值；
  `Can start dating`（11 条）→ 解锁约会（外出）事件链，属状态解锁而非数值变化；
  其余 21 条中 **17 条**是剧本目标赛事变更（`Takarazuka Kinen` / `Yasuda Kinen` 等，
  库内无对应 `race` 行，未做 ID 关联），4 条是「随机 4 种训练在本回合被禁用」
  「2 stats」这类流程/随机描述。

消费方应**跳过** `field='unknown'` 的 delta（不要当作 0，也不要当作未知属性加到五维上）。

### 4.5 概率语义

`event_reward.probability` 与 `event_choice.probability` 由上游 Kotlin 表达式解析：

- `Random.nextDouble() < 0.35` → `0.35`
- `Random.nextInt(3) < 2` → `0.666667`（= 2/3，保留 6 位）
- 嵌套随机条件概率**相乘**（`_mul_prob`）
- 无法识别为随机判定的条件 → `probability=NULL`，条件表达式完整保留在 `condition_json`
- **国际服英文文本**（`uaa.py`）：`Randomly either A ---------- or (~30%) B` 中的
  `or (~N%)` 概率附着到**其后**的分支，即 B 的触发概率为 0.30；上游把同一分支
  重复书写两遍时按文本去重，概率不重复计。
- **`(random)` 前缀**只表示「该项为随机结果」，上游**不给概率**，因此
  `probability=NULL`，说明写进 `parse_note`，奖励计为 `partial`。

⚠️ `probability=NULL` **不代表概率为 1**，而代表「非随机分支」或「概率未知」。
判断是否必然发生应看 `kind`（`deterministic` = 必然）。

### 4.6 `event.chain_uid` / `chain_index` 与 `is_approximation`

- 事件链：同一 `chain_uid` 的多条 event 按 `chain_index` 排序。
  - 日服源：链的推进由 `state_delta` 中 `field='outing_step'`、`op='set'` 记录。
  - 国际服源：**178 条链、覆盖 490 个事件**，`chain_uid` 形如
    `uaa-chain:supports:<归属>:<链序号>:<根事件标题>`，链内 `chain_index` 从 0 递增；
    链的结束由 `field='unknown'`、`value_text='Event chain ended'` 标记。
- `is_approximation=1`：该事件是本库根据上游语义**近似还原**的（例如上游用
  「35% 随机 + 20 近似」代替真实角色事件）。下游应谨慎使用或跳过。

### 4.7 `event.owner_type`

6 个取值（与 `umadata/schema.py` 中同名列的注释一致）：

| 取值 | 含义 | `owner_id` | 数量 |
| --- | --- | --- | --- |
| `chara` | 归属某个角色本体 | `uma.chara_id` | 16097 |
| `chara_variant` | 归属某个育成卡变体（换装 / 新剧本版本） | `uma_variant.variant_id` | 987 |
| `support_card` | 归属某张支援卡 | `support_card.card_id`；国际服上游未给 ID 时为 NULL | 1970 |
| `support_chara` | 归属支援卡**对应的角色**（而非具体某张卡） | `uma.chara_id` | 535 |
| `scenario` | 归属某个剧本 | NULL；剧本写在 `event.scenario_key` | 95 |
| `generic` | 通用/无归属（随机共通事件、自动化策略） | NULL | 1656 |

国服 Wiki 的归属判定**照抄上游 `模块:事件查询` 的优先级**，未自行发明：
`card_chara_id`（→ `chara_variant`）→ `card_id`（→ `chara`）→
`support_card_id`（→ `support_card`）→ `support_chara_id`（→ `support_chara`）→
四者皆 0/缺失（→ `generic`）。

⚠️ `owner_id` 的**取值形态因来源而异**：

- 国服 Wiki（17376 条）与国际服角色事件（3051 条）已解析为**数字 ID**，可直接 JOIN；
- 日服 umasim（129 条）仍是**角色名或剧本键**（上游没有稳定数字 ID）；
- 国际服支援卡事件（740 条）与剧本事件（38 条）`owner_id` 为 **NULL**
  （上游缺 `card_id`；剧本名写在 `owner_name`，仅 `Grand Live` 能映射到
  `scenario_key='grand_live'`，URA Finale / Trackblazer 无对应剧本行，留空而非猜测）。

跨源统计归属时请先看 `source_key`，**不要假设 `owner_id` 一定是数字**。
归属名统一放在 `owner_name`（国服 Wiki 12612 条、国际服 3829 条、日服 129 条已填充）。

### 4.8 `event_uid` 命名约定

`event_uid` 是**跨源唯一**的稳定键，前缀标明来源与索引方式：

| 前缀 | 形态 | 说明 |
| --- | --- | --- |
| `bwiki-story:` | `bwiki-story:<owner_type>:<owner_id>:<story_id>` | 国服 Wiki；末段是**真实游戏内 `story_id`** |
| `uaa-` | `uaa-<scope>:<owner>:c<链序号或0>:<英文标题>[#限定]` | 国际服；`scope` ∈ `characters` / `supports` / `scenarios`，`owner` 是上游角色英文名 slug |
| `uaa-chain:` | `uaa-chain:supports:<owner>:<链序号>:<根标题>` | 国际服事件链的 `chain_uid` |
| `umasim-` | `umasim-<category>:<角色名或剧本键>[:<序号>]` | 日服 Kotlin 源码解析 |
| `uat-policy:` | `uat-policy:<策略名>` | 国服自动化脚本的选项策略（无奖励数值） |

同一 `story_id` 可能对应多个归属（同一事件在不同角色/支援卡下重复登记），
因此 `id_mapping` 中的 event 映射按 `story_id` **显式去重**（16916 条），
不能依赖 SQLite 的 UNIQUE 约束——它对 NULL 不生效。

### 4.9 国际服英文效果文本的解析约定（`uaa.py`）

上游 `characters.json` / `supports.json` / `scenarios.json` 的效果是**自由英文文本**，
`uaa.py` 按以下约定切分；全部 21912 行效果文本均有归属（无法映射的 461 条落到
`field='unknown'`，`unparsed` 奖励 0 条）：

- **分支切分**：`Randomly either` / `----------` / `---` / 空行 / `pl None` 视为分支分隔符；
  分支末尾若只有条件标记而无效果文本，**仍保留一个空段**，以表达「该分支无效果」，
  不静默丢弃。
- **标签归属**：`※ <条件>` 与 `# N` 形式的标记附着到**其后**的分支；
  `# 1` 按上游原样保留（含空格），不做归一化。
- **多档取值**：`-5/-20` 这类未标明条件的多档值，**两档都保留在 `value_text`**，
  奖励计为 `partial`，不取平均、不选一档。
- **字段映射**：`Energy`→`hp`、`Maximum Energy`→`max_hp`、`Mood`→`motivation`、
  `Skill points`→`skill_pt`、`Fans`→`fan_count`、`All stats`→展开为五维、
  `N random stat(s)`→`random_status`（`target`=项数）、`X bond`→`relation`、
  `X hint`→`skill_hint`、`Get X status`/`Obtain X skill`→`status_effect`/`skill`、
  `Passion`/`Mental`/`Performance token`→`scenario_resource`。
- **不臆造**：没有对应字段的行写 `field='unknown'` + 原文语义说明；
  上游未给的数值（技能提示等级、随机概率）保持 NULL 并在 `parse_note` 说明。

## 5. 比赛与场地

- `race.race_uid` 是**本库合成**的合成键（`id_synthesized=1`），因为赛事没有跨服稳定的
  游戏内 ID。各源的原始编号保存在 `race_variant.external_id`。
- `race.grade_code` → `grade` 的换算见 `schema.RACE_GRADE_BY_CODE`
  （100 G1 / 200 G2 / 300 G3 / 400 OP / 700 Pre-OP / 900 DEBUT）。
- 场地名做了繁简/异体字归一（`track_aliases`），如 `函館`→`函馆`、`東京`→`东京`、
  `小倉`→`小倉`；⚠️ 上游存在 `松浪`→`福島` 这类**可疑别名**，已按上游原样保留，
  未做纠正（无权威对照表）。
- `race` 匹配方法记录在 `id_mapping.method`：
  `matched:turn+name_exact`(173)、`matched:turn+distance+ground_unique`(153)、
  `matched:turn+distance+ground+course`(32)、`matched:turn+distance+ground+grade`(4)，
  另有 **14 条 `unmatched:ambiguous`**（无法唯一确定，未强行匹配）。

## 6. 其他量纲

- **适性等级** `uma_aptitude.*_rank`：数值 **7=A、6=B、5=C、4=D、3=E、2=F、1=G**
  （数值越大越好）；`*_rank_text` 是对应字母。见 `schema.APTITUDE_RANK`。
- **`score_table`**：`status_value` → `score` 的育成评分换算表（8403 行，
  LArc / UAF 各 2801 行）。评分口径来自国服 UmaAi，**与日服评分公式不通用**。
- **`training_base`**：按 `status_type` + `level` 给出训练的基础上升量、
  技能点、体力消耗与失败率。
- **`uma_variant_status` / `uma_growth`**：粒度是 `(variant_id, star, awakening)`，
  `star` 1~5、`awakening` 0~5。`UmaDataClient.best_variant_status()` 返回最高档位。
- **`factor_value`**：`variant_id` 可为 NULL（按 `variant_name` 关联的通用因子），
  查询时两者都要考虑。

## 7. 使用时的常见坑

1. **不要用名称做跨源关联**。友人角色（`friend_chara`）仍只有日文名，赛事名一半未翻译，
   技能简中名只覆盖 1229/2194；一律用 `card_id` / `variant_id` / `chara_id` /
   `skill_id` / `race_uid`，事件用 `event_uid` 或国服 `story_id`。
2. **不要把 `support_card_level` 与 `support_card_level_cn` 当作同一口径互换**，
   尤其 `hint_level`（语义不同）与 `motivation` / `initial_relation`（部分卡差 15）。
3. **`cn_coverage` 会虚高**，报告简中覆盖率请用 `cn_native_coverage`。
4. **`probability=NULL` ≠ 必然发生**，看 `kind`。
5. **`op='unknown'` 的 delta 不能直接加到状态上**，它只是保留了上游表达式原文。
6. **`parse_status='partial'` 的奖励只应部分采信**，`parse_note` 里写明了缺哪部分。
7. **`automation_policy` 事件没有奖励数值**，只表示「上游自动选了第几个选项」，
   不能当作事件奖励使用。
8. **`scenario_constant` 计数口径**：`coverage_stat` 中
   `scenarios.<key>.scenario_constants` 只统计该剧本主来源（国服 UmaAi）的条数，
   日服补充的常量不计入。
9. **国服事件已带选项与奖励，但覆盖不全**。`模块:事件数据库` 只有归属注册表、
   **没有任何效果字段**，逐选项效果来自正文事件详情页的 `{{事件}}` 模板：
   17376 条国服 Wiki 事件中 **9843 条**已有 choice/reward/delta，其余 7533 条
   仍只有 `story_id`、归属与简中标题（Wiki 未建详情页，`data_gap` P1）。
   跨服仍**没有共享键**：详情页给出的 `story_id ↔ 日文标题 ↔ 简中标题`
   （`name_entry(entity_type='event')`）只够与日服源对照，国际服事件以
   「归属名 + 英文标题」索引，不能按标题硬凑。
10. **`field='unknown'` 与 `op='unknown'` 的 delta 一律跳过**，不要当作 0 参与结算。
11. **BWIKI 简中名不是 `name()` 的默认返回**。`UmaDataClient.CN_SOURCE_ORDER` 只含
    三个 UmaAi 分支，BWIKI 写法排在其后，需用 `names()` 取全部别名；
    两套写法的差异登记在 `data_conflict`（`field='name_zh_cn(text_data_6/75)'`）。

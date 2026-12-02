# UmaEngine 接入说明

面向 UmaEngine 侧（UmaAi 适配器 / Monte Carlo Search / 界面识别）的接入文档。
列语义见 `docs/DATA_DICTIONARY.md`，表结构见 `docs/SCHEMA.md`，数据源与许可证见 `docs/SOURCES.md`。

## 1. 接入边界

- **只读消费**：UmaEngine 只读 `UmaData.db`，不写库、不改 schema、不在使用侧修数据。
  发现数据问题请回到本仓库改导入器后重建（`scripts/build_db.py`），不要在 UmaEngine 侧打补丁。
- **只提供数据，不提供规则**：训练、评分、剧本机制的**计算规则**仍由 UmaAi（`UmaSimulator`）实现，
  本库不重复实现。`scenario_constant` / `score_table` / `training_base` 与 UmaAi 快照**同源**
  （`raw_locator` 形如 `UmaAi-LArc/UmaSimulator/GameDatabase/GameConstants.cpp#L7`），
  可用于核对，但**不要**用它们反向覆盖 UmaAi 的编译期常量。
- **零第三方依赖**：`umadata` 只用标准库（`sqlite3` / `json` / `os`）。
  已在 CPython 3.11.9 与 3.14.4（DaVinci ResolvePython 精简发行版，不含 `unittest`）上验证。
- **`NULL` = 上游未提供**：不是 0，不是默认值，也不是「不发生」。这条约定贯穿全库，
  尤其是 `event_reward.probability` 与 `state_delta.value_num`。

## 2. 三种接入方式

| 方式 | 做法 | 适用场景 |
| --- | --- | --- |
| 进程内 API | `sys.path.insert(0, r"E:\UmaData")` 后 `from umadata.query import UmaDataClient` | 推荐；UmaEngine 与 UmaData 同机 |
| 只拷贝数据库 | 复制 `UmaData.db`，自行 `sqlite3.connect(..., uri=True)` 写 SQL | 需要独立部署；失去 API 与校验层 |
| 视图直查 | `v_event_delta` / `v_support_card_cn` / `v_uma_variant_cn` / `v_race_bilingual` | 只跑几条固定 SQL |

最小骨架（`read_only=True` 内部以 `file:...?mode=ro` URI 打开，不写库、并发读安全）：

```python
import sys
sys.path.insert(0, r"E:\UmaData")
from umadata.query import UmaDataClient

with UmaDataClient(read_only=True) as cl:      # db_path 默认 umadata.paths.DB_PATH
    print(cl.summary()["entities"])            # 一页式规模概览
    print(cl.import_runs()[-1]["finished_at"]) # 数据版本，建议打进运行日志
```

线程模型：`UmaDataClient` 持有单个 `sqlite3.Connection`（默认 `check_same_thread=True`），
**多线程请每线程各建一个实例**，不要跨线程共享同一个 client。

只读打开的落盘副作用（已实测）：本库构建时设为 `journal_mode=WAL`
（`umadata/db.py:21`），因此即便以 `mode=ro` 打开，SQLite 仍会在 `UmaData.db`
同目录创建 `UmaData.db-wal`（0 字节）与 `UmaData.db-shm`（32 KB）。处置方式：

- `UmaData.db` 所在目录需对读取进程**可写**；若只能给只读目录，先把 `UmaData.db`
  复制到可写目录再打开（复制前确认构建已结束，即 `-wal` 为 0 字节）。
- 需要「零落盘」只读消费时，对**副本**执行 `PRAGMA journal_mode=DELETE`：实测切换后
  `mode=ro` 打开不再产生任何侧文件，`integrity_check=ok` 且读数与 WAL 下一致。
- 不要对 `scripts/build_db.py` 正在写入的库切换 journal mode。

## 3. API 导览

`UmaDataClient` 共 60+ 个方法，按领域分组（完整签名见 `umadata/query.py`）：

| 领域 | 方法 |
| --- | --- |
| 名称与 ID | `names` `name` `bilingual` `id_mappings` `resolve_id` |
| 马娘 | `list_umas` `get_uma` `find_uma` `list_variants` `get_variant` `variant_status` `best_variant_status` `growth` `aptitude` `goals` `skill_hints` `turn_flags` `free_races` `factor_values` |
| 支援卡 | `list_support_cards` `get_support_card` `find_support_card` `level_effects` `card_skills` `hint_status` |
| 技能 | `get_skill` `skill_by_name` `list_skills` `search_skills` `skill_invokes` `skill_info_texts` |
| 赛事与赛道 | `list_races` `get_race` `races_by_turn` `list_tracks` `get_track` `list_courses` |
| 事件 | `list_events` `get_event` `event_with_choices` `events_for_owner` `choices` `rewards` `reward_deltas` `event_deltas` `events_by_scenario` `unparsed_rewards` `delta_field_usage` |
| 剧本与机制 | `list_scenarios` `get_scenario` `scenario_constants` `scenario_notes` `training_bases` `score_table` `status_effects` `factors` `enum_terms` |
| 审计与自证 | `sources` `raw_files` `provenance` `import_runs` `coverage` `coverage_stat` `conflicts` `gaps` `summary` |

返回约定：

- 所有方法返回 `dict` / `list[dict]`（由 `sqlite3.Row` 转换），JSON 列已自动 `json.loads`
  （如 `condition_json` 解析为 `condition`、`bonus_json` 原地展开）。
- 单实体查询（`get_*`）未命中返回 `None`，**不抛异常**；列表查询未命中返回 `[]`。
- `limit=None` 表示不限制（内部传 `-1`）。只有数据库文件缺失才抛 `UmaDataError`。

## 4. 事件数据模型：event → choice → reward → state_delta

四层结构，一对多逐级展开：

```
event             事件本体（category / owner_type+owner_id / scenario_key / turn / phase / chain_uid+chain_index）
                  owner_type: chara | chara_variant | support_card | support_chara | scenario | generic
 └ event_choice   选项（choice_index 从 1 开始；label 为原文；probability；condition_json）
    └ event_reward   奖励（kind: deterministic|random|conditional；probability；condition_json；parse_status；raw_text）
       └ state_delta   结构化增量（field / op / value_num / value_text / target）
```

- **事件链**：同一 `chain_uid` 下按 `chain_index` 排序；日服外出事件用
  `state_delta.field='outing_step'`（`op='set'`，81 条）记录推进到第几步，
  国际服支援卡事件链用 `value_text='Event chain ended'`（44 条）标记链尾。
- **当前规模**：事件 21340、选项 24179、奖励 27968、State Delta 74977。
  其中 32 个选项没有任何奖励行（全部来自日服 `umasim-`；上游未给出数值，
  或该分支只做结构性状态构造），此时 `rewards` 为空列表，
  原因写在 `event_choice.label` 的括号说明里。
- **13807 个事件带选项**：国服 9843 条（`bwiki-story:` 前缀，来自 Wiki 事件详情页）、
  国际服 3829 条（`uaa-` 前缀）、日服 129 条（`umasim-` 前缀）、
  自动化策略 6 条（`uat-policy:` 前缀）。⚠️ 国服 17376 行里仍有 **7533 行没有对应的
  Wiki 详情页**（`data_gap` P1），这些行只有注册表信息（真实 `story_id`、归属、
  简中标题），没有选项与奖励。适配器按前缀区分即可，不要用
  「查不到选项 = 该事件无奖励」的假设。
- 国服事件的价值在于**稳定 ID + 双语标题桥**：`id_mapping(entity_type='event')` 给出
  16916 条 `story_id`，可作为 UmaEngine 侧实机识别到事件后的主键；
  `name_entry(entity_type='event')` 以 `story_id` 为 `entity_id` 存了 9686 条日文标题
  （覆盖 9671 个 `story_id`），其中 **7654** 个 `story_id` 同时有 `event.title`
  （简中），因此「实机简中标题 → `story_id` → 逐选项效果」这条链已经打通（见 8.4）。

三个消费入口，按用途选：

| 入口 | 形态 | 用途 |
| --- | --- | --- |
| `event_with_choices(uid)` | 嵌套树 `event["choices"][i]["rewards"][j]["deltas"][k]` | 展示、调试、逐层核对 |
| `event_deltas(uid)` | **展平**行，每行一条 delta，带选项/奖励的概率、条件、解析状态与 `combined_probability` | 推荐：UmaAi 适配器与期望收益计算 |
| `v_event_delta` 视图 | 纯 SQL 等价物（列较少，无 `combined_probability`） | 不想走 Python 层时 |

实测示例（`umasim-friend_outing:都留岐涼花:1`，标题「都留岐涼花｜外出事件（第 1 步）」，
1 选项 / 1 奖励 / 5 delta）：

```python
for d in cl.event_deltas("umasim-friend_outing:都留岐涼花:1"):
    print(d["choice_index"], d["reward_kind"], d["parse_status"],
          d["field"], d["op"], d["value_num"], d["target"], d["combined_probability"])
# 1 deterministic structured hp          add 20.0 None       1.0
# 1 deterministic structured max_hp      add  4.0 None       1.0
# 1 deterministic structured motivation  add  1.0 None       1.0
# 1 deterministic structured relation    add  5.0 都留岐涼花  1.0
# 1 deterministic structured outing_step set  2.0 都留岐涼花  1.0
```

## 5. State Delta 语义

### 5.1 `field` 词表

`umadata/schema.py` 的 `DELTA_FIELDS` 共 24 项（含 `unknown`）。括号内为当前库内该字段的 delta 条数：

| field | 含义 | 条数 |
| --- | --- | --- |
| `skill_pt` | 技能点 | 10308 |
| `hp` / `max_hp` | 体力 / 体力上限 | 8594 / 258 |
| `random_status` | 随机若干项属性提升：`value_num` 为单项数值，`target` 为随机项数 | 5499 |
| `speed` / `power` / `guts` / `stamina` / `wisdom` | 五维属性 | 5813 / 5719 / 5370 / 5059 / 4922 |
| `relation` | 支援卡羁绊变化，`target` 指向支援卡/角色 | 6707 |
| `motivation` | 心情/干劲（1~5） | 5032 |
| `skill_hint` | 技能提示，`target` 为技能名，`value_num` 为提示等级 | 5331 |
| `status_effect` | 获得/解除育成状态，`target` 为状态名（`op='set'`） | 3952 |
| `unknown` | 未识别字段，原文保留在 `note`（**不要当 0**，见 5.2） | 1515 |
| `skill` | 获得技能，`target` 为技能名（`op='set'`） | 446 |
| `fan_count` | 粉丝数 | 239 |
| `scenario_resource` | 剧本特殊资源，`target` 为资源名 | 85 |
| `outing_step` | 外出事件链推进到的步数（`op='set'`） | 81 |
| `refresh_turn` | 外出后清爽状态持续回合数 | 16 |
| `training_level` | 训练等级变化，`target` 指向训练项 | 11 |
| `aptitude_pt` | 剧本适性点（LArc） | 9 |
| `next_turn_specialty_rate` | 下回合得意率提升 | 8 |
| `factor` | 继承因子发动 | 3 |
| `race_result` | 词表保留，**当前库内 0 条** | 0 |

`field='unknown'` 的 1515 条按来源分为：国服详情页 **1054** 条（绝大多数是
「之前训练对应的属性-」「当前训练属性-10」这类**指代上一次训练属性**的写法，
无法映射到具体五维，按设计保留原文、不臆造）与国际服 **461** 条。

### 5.2 `op` 语义

| op | 含义 | 条数 |
| --- | --- | --- |
| `add` | 加到当前值，可为负（如 `hp add -20`） | 68830 |
| `set` | 直接赋值（`outing_step`、`status_effect`、`skill`、部分剧本资源开关） | 4540 |
| `unknown` | **表达式无法求值**，原文在 `value_text` | 1607 |
| `multiply` | 词表保留，当前库内 0 条 | 0 |

`op='unknown'` 的 1607 条按 `field` 拆：`skill_hint` **1512**（`value_text='等级未标注'`，
国际服只写了「与本次比赛相关的技能 hint」而没给等级）、`unknown` 81、
`scenario_resource` 11（`MujintoActionParam(80)`、`addLowestDreamGauge()`）、
`factor` 3（`updateFactor()`）。

`op='unknown'` 的行**不能当 0 处理**：要么跳过并在决策里标记「该事件收益未知」，
要么按 `value_text` 原文补规则。全库共 **4945** 条 delta 带 `value_text`，
除上述 1512 条外，其余多是**多档/区间取值的原文**（`-10/-30`、`35/45`、`5~8`），
数值本身已结构化进 `value_num`，`value_text` 只作留档。

### 5.3 `kind` 与 `probability`

- `event_reward.kind`：`deterministic` 16749 / `random` 6693 / `conditional` 4526。
- `conditional` 的触发条件在 `condition_json`（`event_deltas()` 已解析为 `reward_condition`），
  选项级条件在 `choice_condition`。
- **`probability IS NULL` 不等于必然发生**，只表示上游没给概率。
  `event_deltas()` 的 `combined_probability` 是「选项概率 × 奖励概率」，任一侧为 `NULL`
  就取另一侧，**两侧都为 `NULL` 时约定填 `1.0`** 以便计算。因此不能用
  `combined_probability == 1.0` 判定「确定发生」，必须先检查 `reward_probability is None`
  与 `reward_kind`。当前库内有 **391** 条 `random` 奖励带显式概率
  （例：`umasim-friend_after_training:都留岐涼花` 的 0.04 / 0.36 两档；
  国际服侧来自 `or (~N%)` 分支标注；国服详情页来自「有概率」类文本里写明的百分比）。
  其余 **6302** 条 `random` 奖励的概率上游未给出——国服详情页的随机分支大多只写
  「随机获得」而不给概率，**不要按等概率摊派**。

### 5.4 `parse_status` 三态与降级策略

| 状态 | 条数 | 接入方处理建议 |
| --- | --- | --- |
| `structured` | 25470（91.07%） | 直接消费 deltas |
| `partial` | 2377（8.50%） | 用已结构化部分 + 读 `parse_note`（说明缺什么）；期望收益会**系统性偏低**，应在搜索里标注不确定性 |
| `unparsed` | 121（**0.43%**） | **不要当 0 收益**。`raw_text` 可能为 `NULL`（如 `automation_policy` 类，上游只有自动选项策略、无数值），此时应把该事件从候选中剔除或按「收益未知」处理 |

`unparsed` 的 121 条按来源拆：**国服详情页 102 条**、日服 13 条、
国服自动化源（`umamusume-auto-trainer`）6 条；**国际服 8148 条奖励无一 `unparsed`**。

- 国服 102 条：上游未给出该选项的效果文本 31 条、`調査中` / `调查中` 共 19 条、
  该分支无可结构化内容 7 条，其余 45 条是长尾（各 1~2 条）——团队剧本类
  （`团队名变为＜キャロッツ＞`、`加入新团队成员`）、繁简/日中混写、
  含 `<br>` / `‹br›` 残留的复合句。原文全部保留在 `raw_text`。
- 日服 13 条：Twinkle Legends 心得/導き随机获取 11 条（候补与概率取决于运行时
  `buffGauge`/`buffList`，**不臆造概率**）、熟练度结算 1 条（`getMastery()`，
  在并列成员中随机取一）、未识别调用 `deleteBuff` 1 条。
- 自动化源 6 条：上游只有自动选项策略、无奖励数值（`raw_text` 为 `NULL`）。

**LArc / UAF 剧本奖励已无 `unparsed`**（按剧本结构化率：LArc 87.5%、UAF 100%）。

`partial` 的 2377 条 = 国际服 1999 + 国服详情页 364 + 日服 14，缺的部分都写在
`parse_note` 里：

- 国际服 1999 条：`(random)` 标注但无概率（1512 条技能提示因此缺等级）、
  多档取值未标条件（如 `Energy -5/-20`）、`Last trained stat` 无法映射到具体五维。
- 国服 364 条：其中 **69 条被上游标注「该分支无任何效果」且 0 个 delta**——上游明确写了
  该分支无效果，这类是**真 0 收益**，与「收益未知」不同，可以直接按 0 计。
  其余是团队综合评级上升、衣装事件分歧、「数值根据对战对手变化」等
  离线无法求值的写法。
- 日服 14 条：各含 1 个 `op='unknown'` 的 delta——`剧本行动参数`
  （`MujintoActionParam`，上游计算器不在离线快照内）6 条、
  `bc.dreamGauge`（`addLowestDreamGauge()`）5 条、`继承因子`（`updateFactor()`）3 条。

`cl.unparsed_rewards()` 可拉全量待补清单（含 `event_uid` / `parse_note` / `raw_text`）。

### 5.5 `target` 的取值形态

`target` 不是统一命名空间，需按 `field` 解释：

- `relation` / `outing_step` → **名称**，共 278 个不同取值，**三种形态**：
  1. **汉字写法** 178 个（国服详情页的简中名为主，也含 `都留岐涼花`、`秋川理事長`
     这类纯汉字日文名），其中 **118 个**能被 `name_entry` 精确命中（`name` 或
     `name_short`，见 8.2）。剩下 60 个命中不了，分四类：简日/繁简异写
     （`东海帝皇` vs 库内 `东海帝王`、`黃金城市` vs `黄金城市`、`美蒲波旁` vs
     `美浦波旁`）；上游的描述性写法（`剧本对应 NPC（上游未给出具体人名）`
     2496 条 delta、`理事长`、`大树快车的友情`）；**必须运行时求值**的动态表达式
     （`当前羁绊最低的支援卡`、`理事长外最低的支援卡`、`随机两张编成中支援卡`）；
     以及 5 个上游脏数据（`>鹤丸冈志`、`智力+10。气槽`、`羁`、`直線巧者』技能`、
     `积极对策』的技能hint+1剧本NPC`），**按脏数据处理，不要入映射表**。
  2. **英文名** 91 个（国际服源，如 `Special Week`、`Admire Vega`）——
     `state_delta.target` 保留上游原文，**未做名称替换**，因此对 `name_entry`
     做精确匹配是 **0 命中**。其中 **79 个**可经
     `name_entry(entity_type='uma_variant', lang='en')` 反查 `chara_id`，但该表存的是
     **slug 形式**（`special-week`）、且属 UmaAi **罗马音转写**而非国际服官方译名，
     比较前须按 `uaa.slug()` 归一化（转小写 + 非字母数字折叠为 `-` + 去首尾 `-`）。
     其余 **12 个反查不到**，原因分三类：
     - `Mr. C.B.` / `K.S.Miracle` 库内其实有别名 `mr-cb` / `ksmiracle`
       （chara_id 1057 / 1093），但 `slug()` 会得出 `mr-c-b` / `k-s-miracle`，
       属**归一化差异**而非缺数据；
     - `Tsurumaru Tsuyoshi` 在 `uma` 表内（chara_id 1073）却只有日文名
       `ツルマルツヨシ`，库内无英日对照；
     - 剩下 9 个是非育成角色：友人/记者/理事长 `Tazuna Hayakawa`、`Yayoi Akikawa`、
       `Etsuko Otonashi`、`Aoi Kiryuin`、`Riko Kashimoto`、`Sasami Anshinzawa`、
       `Light Hello`，以及队伍卡 `Team Sirius`、`Heirs to the Throne`。
       注意 `Team Sirius` 与角色 `シリウスシンボリ` **无关**，勿按子串匹配。

  3. **含假名的日文名** 9 个（日服源 4 个 + 国服详情页 5 个，如 `駿川たづな`、
     `カジノドライヴ`、`スピードシンボリ`），6 个可精确命中；剩下 3 个中
     `伝説の体現者` 是上游的描述性写法，`ツ鹤丸刚志`（片假名与简中混写）与
     `勢い任せ』的技能hint等级+1br]剧本NPC`（说明文字混进 target）是脏数据，
     **按脏数据处理，不要入映射表**。

  **切勿用 `event.owner_id` 顶替 target 的 ID**：`owner_id` 指的是**事件归属者**，
  与 target 常常不是同一实体。支援卡事件（`category='support_card'` /
  `support_card_chain`）的 3011 条 relation/outing_step delta 里，1345 条 target 与
  `owner_name` 同名，但其中 **1017 条 `owner_id` 为 NULL**——国际服那 1029 条的
  `owner_id` **全为 NULL**（见 `SOURCES.md` §3.3 与 P1 缺口「支援卡事件缺 `card_id`」）；
  国服详情页那 1982 条虽有 `owner_id`（615 条 `owner_type='support_chara'`、
  1367 条 `support_card`），但那是**事件归属者**，与 target 指的支援卡未必是同一张。
  3578 条角色事件的 target **从不等于** `owner_name`（只有 13 个不同取值，最高频是
  `剧本对应 NPC（上游未给出具体人名）` 2496 条；其中国际服那 982 条只有
  `Etsuko Otonashi` / `Yayoi Akikawa` / `Tazuna Hayakawa` 3 个），此时 `owner_id`
  是主角的 `chara_id`，套用即得到**错误 ID**；11 条剧本/通用事件
  （`scenario_fixed` 6 + `random_common` 5）的 `owner_id` 同样为 NULL。
  要 ID 请只对 target 本身做上述反查，查不到就按名称处理。
- `scenario_resource` → umasim 侧字段名。LArc：`larc.supporterPt` / `larc.strongHeart` /
  `larc.overseasExpedition` / `larc.mentalStrength` / `larc.hopeOfLArc` / `larc.frenchSkill` /
  `larc.consecutiveVictories`，以及 `turnUpdate()` 展开出的 4 个查表项
  `larc.member_supporter_pt_base` / `larc.supporter_pt_turn_factor` /
  `larc.member_supporter_pt` / `larc.is_sss_match_rate`；UAF：`uaf.festival_win_count` /
  `uaf.festival_bonus`；其他剧本：`legend.buffGauge` / `consultCount` / `ramen.hiddenTips` /
  `shuntaisai.level` / `onsen.*` / `cook.materials(全部食材)` / `bc.dreamGauge`；
  另有 6 条 `target='剧本行动参数'`（`op='unknown'`，`MujintoActionParam`）。
  查表类 target 的 `op='set'`、`value_text` 为 JSON 二维数组（阈值表 / 随机区间表），
  语义与源码行号写在同行 `note`，可 `json.loads` 后按「自上而下首个命中项生效」求值；
  区间表形如 `[键, 下限, 上限]`，末项键可能为字符串 `"else"`。
  Twinkle Legends 的 `LegendActionParam(member, gauge)` 已结构化为
  `target='legend.buffGauge.<成员名>'`（确定值）；`addMaterials(CookMaterial.entries
  .associateWith { N })` 已结构化为 `target='cook.materials(全部食材)'`（每种食材各 +N）。
- `aptitude_pt` → `L'Arc 适性Pt`。
- `training_level` → `uaf:全竞技项目` / `all`。
- `next_turn_specialty_rate` → `全体支援卡`。
- `skill_hint` / `skill` → 技能名，1103 个不同取值：219 个纯 ASCII（国际服英文名）、
  300 个含假名（日服日文名）、584 个纯汉字（国服详情页的简中或日文汉字写法）。
  按 `name_entry(entity_type='skill')` 反查，命中英文名 238 个、日文名 380 个、
  简中名 76 个（按 `lang` 计，可重叠），**完全对不上的 428 个**多是上游的描述性写法
  （`与本次比赛相关的技能` 1512 条 delta、`赛场/场地状况相关技能` 577 条、
  `赛马娘固有技能` 353 条、`负面技能` 116 条）或库内未收录的技能名。
  简中技能名已覆盖 1229/2194，可用 `name('skill', skill_id)` 反查（见 8.3）。
- `status_effect` → 育成状态名，118 个不同取值，**三语并存**：`Practice Poor`（国际服）/
  `練習ベタ`（日服）/ `不擅长练习`（国服）是同一个状态，`op` 恒为 `set`。
  ⚠️ 它与 `status_effect` 表（49 条）**不是同一命名空间**：后者存的是支援卡效果 /
  技能效果 / 剧本 buff 名（`友情ボーナス`、`やる気効果アップ`），实测与这 118 个
  target **0 命中**，不要拿它做 join；要落到 UmaAi 的布尔位需自建映射表（见 6）。
- `random_status` → **随机项数**（`1`~`5`，具体是哪几项属性由运行时决定；
  另有 85 条 `target IS NULL`，表示上游没写项数）。

## 6. UmaAi 适配器字段映射

`state_delta.field` 的命名取自 umasim 的 `Status`（Kotlin），而 UmaEngine 用的是 UmaAi（C++）。
下表按本机快照 `raw/UmaAi-LArc/UmaSimulator/Game/Game.h` 与
`raw/umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/Status.kt`
的**实际字段名**整理（`Game.cpp` 中确认羁绊字段为 `persons[i].friendship`）：

| UmaData `field` | umasim `Status` | UmaAi `Game` | 备注 |
| --- | --- | --- | --- |
| `speed` `stamina` `power` `guts` `wisdom` | 同名 | `fiveStatus[0..4]` | 上限见 `fiveStatusLimit[5]` |
| `skill_pt` | `skillPt` | `skillPt` | |
| `hp` | `hp` | `vital` | UmaAi 沿用游戏内叫法 vital |
| `max_hp` | `maxHp` | `maxVital` | |
| `motivation` | `motivation` | `motivation` | 1~5（绝不调~绝好调） |
| `relation` | `Person.friendship` | `persons[i].friendship` | 用 `persons[i].cardIdInGame` 定位下标 |
| `skill_hint` | `skillHint: Map<String,Int>` | `persons[i].isHint` | UmaAi 侧记录「谁给提示」，技能名→ID 需另行映射 |
| `training_level` | — | `trainLevelCount[5]` | 实际等级 `min(5, t/4+1)` |
| `aptitude_pt` | — | `larc_shixingPt` | LArc 适性 pt |
| `scenario_resource`（`larc.*`） | `LArcStatus.*` | `larc_levels[10]` / `larc_supportPtAll` / `larc_*` | 按 `target` 分派 |
| `scenario_resource`（`uaf.festival_win_count`） | `UafStatus.festivalWinCount` | `uaf_colorWinCount[3]` | 三种颜色各自累计的祭典胜场（`Game.h:74`） |
| `scenario_resource`（`uaf.festival_bonus`） | `UafStatus.festivalBonus` | `uaf_trainingBonus` | 剧本训练加成，由三色胜场查表求和（`Game.h:75`） |
| `scenario_resource`（`consultCount`） | `UafStatus.consultCount` | `uaf_xiangtanRemain` | 剩余相谈次数（`Game.h:55`）；每 12 回合重置为 3 |
| `training_level`（`uaf:全竞技项目`） | `UafStatus.athleticsLevel` | `uaf_trainingLevel[3][5]` | 三色×五训练的竞技等级（`Game.h:52`） |
| `status_effect` | — | `isAiJiao` / `isQieZhe` / `isPositiveThinking` 等布尔位 | 效果名→布尔位需自建映射表 |
| `factor` | — | `zhongMaBlueCount[5]` / `zhongMaExtraBonus[6]` | 当前 3 条均为 `op='unknown'` |
| `random_status` | — | 需展开为 `fiveStatus` 的随机若干项 | `target` 为随机项数 |
| `fan_count` | `fanCount` | 快照未见对应字段 | 需 UmaEngine 侧确认 |
| `outing_step` `refresh_turn` `next_turn_specialty_rate` | — | 快照未见对应字段 | 外出事件链 / 回合级临时状态 |

接入建议：适配器只做「`field` → UmaAi 状态写入」的**纯映射**，不要在 UmaData 侧重写 UmaAi
的数值规则；映射不到的字段应显式记日志，不要静默丢弃。

## 7. 支援卡数值：两套等级效果并存

同一张卡的等级效果**分表并存、互不覆盖**：

| 表 | 来源 | 行数 | 特点 |
| --- | --- | --- | --- |
| `support_card_level` | 日服 umasim | 2780 | 字段全（含 `u_*` 独有加成、`event_recovery`、`failure_rate` 等） |
| `support_card_level_cn` | 国服 UmaAi | 5915 | 简中口径，含 `bonus_json` / `initial_bonus_json` / `hint_bonus_json` |

`support_card_level_cn` 对每个 `(card_id, limit_break)` **最多有 3 行**（UmaAi 的
master / LArc / UAF 三个分支，共 2170 组），且各分支覆盖的卡集不同
（master 434 / uaf 387 / larc 362）。实测三分支在全部数值列上**不存在值级冲突**，
差异只表现为「某分支为 NULL 而 master 有值」——`hint_level`（master 2170 行、
另两分支 0）、`event_effect_up`（100 行）、`event_recovery_amount_up`（95 行）都是
master 独有列。

因此推荐统一走 `level_effects(card_id, limit_break=None)`，它会：

1. 按 `CN_SOURCE_ORDER = ("umaai-master", "umaai-larc", "umaai-uaf")` 对国服分支行
   **逐列 coalesce 合并为一行**（master 优先，与 `crossval` 的「采用 umaai-master 的值」
   约定一致），master 独有列不会丢失；
2. 合并结果附 `cn_sources`（参与合并的分支）、`cn_filled_from`（哪些列由非首选分支补上）、
   `cn_branch_conflicts`（值级冲突，当前全库 0 条，不会静默吞掉）；
3. 返回 `{"limit_break", "jp", "cn", "agreement", "semantic_diff", "all_match"}`。

`agreement` 只覆盖 `UmaDataClient.CARD_LEVEL_FIELD_MAP` 的 5 组同义字段
（`you_qing→friend`、`gan_jing→motivation`、`initial_jiban→initial_relation`、
`hint_prob_increase→hint_frequency`、`de_yi_lv→specialty_rate`），逐字段给出
`{"cn":…, "jp":…, "match":bool}`。`hint_level` **不在其中**（两侧语义不同，
等值比对会产生上千条伪冲突），改由 `semantic_diff` 只并列不判定，
与 `ingest/crossval.py` 的口径完全一致。

必须知道的口径差异（详见 `reports/VERSION_DIFF.md`）：

- **国服数值优先**：面向国服决策以 `support_card_level_cn` 为准；日服表用于交叉验证与补字段。
- **干劲效果 / 初始羁绊的中日差异**：差值域为 `{0, +15}`，仅**部分** SR/SSR 出现 +15
  （42 张卡、705 个字段实例），**全部 R 卡**两服一致；对确有差异的卡，差值恒为 +15
  且在该卡全部上限解放档（0~4）上一致。
- **`hint_level` 是编码语义差，不是数据错误**：国服存「绝对提示等级」，日服存「提示等级加成量」。
  2110 个可比实例中恒差 1 共 1540、双方均为 0 共 570、无法解释 0。
  不要把两侧 `hint_level` 直接相减当误差，也不要混用；`level_effects()`
  已把它放进 `semantic_diff` 而不是 `agreement`。
- `support_card.card_type` 存的是**字符串码**（`speed` / `stamina` / `power` / `guts` /
  `wisdom` / `friend` / `group`），不是上游整数。已修正 UmaAi `SupportCard.h:19` 把 5/6
  写反的注释：实际 **5=friend、6=group**（422 张两服共用卡多数投票 + 简中卡名前缀
  `[友]` / `[团]` 双重印证），568/568 全部回填。当前分布：speed 128、guts 113、power 102、
  wisdom 101、stamina 98、friend 21、group 5。
- `support_card.rarity == card_id // 10000` 在全部 568 张卡上成立（1=R、2=SR、3=SSR）。
- 支援卡 1~50 级的**逐等级**效果表缺失（P1 缺口）：现有两表都是「按上限解放档」的取值，
  不是每一级一行。

## 8. 名称与 ID：不要用名称做关联

### 8.1 关联一律走稳定 ID

`card_id` / `variant_id` / `chara_id` / `skill_id` 是跨源关联的唯一可靠键。
赛事没有稳定游戏内 ID，本库合成 `race_uid`，各源外部编号保留在 `race_variant` 与 `id_mapping`。

`id_mapping` 共 **19234** 行：

| entity_type | 条数 | cn_id | jp_id | global_id | confidence | method |
| --- | --- | --- | --- | --- | --- | --- |
| `event` | **16916** | ✔ | — | — | high | `bwiki_story_id`（国服真实 `story_id`） |
| `skill` | 1229 | ✔ | ✔ | 643 | high | `identical_game_id` |
| `support_card` | 422 | ✔ | ✔ | ✔ | high | `identical_game_id` |
| `race` | 362 | ✔ | ✔ | — | medium | turn+distance+ground+grade 匹配 |
| `uma_variant` | 198 | ✔ | ✔ | ✔ | high | `identical_game_id` |
| `uma` | 107 | ✔ | ✔ | ✔ | high | `variant_id//100` 推导 |

⚠️ `event` 映射**只有 `cn_id`**：它是国服 `story_id` 的稳定键登记，不是跨服对照表
（国际服事件不含游戏内 ID，见 `data_gap` P0）。`resolve_id('event', ...)` 因此只能
在国服 ID 空间内使用。

```python
cl.resolve_id("support_card", cn_id=30042)  # 任一服务器 ID → 跨服映射首条
cl.id_mappings("uma_variant", jp_id=1060)   # 列表形式，可按 entity_type / cn_id / jp_id / global_id 过滤
```

### 8.2 反查：`relation.target` 名称 → `card_id`

`state_delta.target` 里的羁绊对象是名称，适配器需要反查。用 `name_entry` 精确匹配即可
（当前 278 个不同取值命中 **124** 个：**112 个**命中 `support_card`，另 **12 个**
命中的是 `uma_variant`（角色名，如 `创升`、`スマートファルコン`），取 `card_id` 前
必须校验 `entity_type`；命中的只有汉字与假名写法，**英文名 0 命中**，必须先按
`uaa.slug()` 归一化，见 5.5）：

```python
row = cl._one("SELECT entity_type, entity_id FROM name_entry "
              "WHERE name=? OR name_short=? LIMIT 1", (target, target))
card_id = int(row["entity_id"]) if row and row["entity_type"] == "support_card" else None
```

命中不了的（如 `当前羁绊最低的支援卡`）必须在运行时按当前状态求值。

### 8.3 简中名称覆盖率现状（影响 UI 显示与 OCR 对齐）

| 实体 | 总数 | 日文 | 简中(含未翻译) | 真实简中 | cn_coverage | cn_native_coverage |
| --- | --- | --- | --- | --- | --- | --- |
| `uma` | 136 | 136 | 104 | 104 | 76.47% | 76.47% |
| `uma_variant` | 276 | 276 | 156 | 156 | 56.52% | 56.52% |
| `support_card` | 568 | 557 | 419 | 419 | 73.77% | 73.77% |
| `race` | 376 | 376 | 362 | 167 | 96.28% | **44.41%** |
| `skill` | 2194 | 2194 | **1229** | **1124** | **56.02%** | **51.23%** |
| `track` | 17 | 17 | 11 | 4 | 64.71% | 23.53% |
| `friend_chara` | 8 | 8 | **0** | 0 | 0% | 0% |
| 合计 | 3575 | — | **2281** | **1974** | **63.80%** | **55.22%** |

- 两个口径的差别在 `name_entry.script`：`zh-Hans`（**4172** 条）是真实简中，
  `ja`（**310** 条）是上游把日文原文塞进了 `lang='zh-CN'`。
  **判断是否真有简中译名要看 `script`，不要只看 `lang`。**
- `name(entity_type, entity_id, lang="zh-CN")` 默认按 `LANG_FALLBACK = ("zh-CN","ja","en")`
  回退，所以拿到的可能是日文；要严格区分用 `bilingual()`（缺失返回 `None`，不填充、不猜测）。
- **技能简中名已接入 1229 条**（国服 Wiki `模块:技能简中数据库内容`），
  界面识别拿到简中技能名可直接查库；剩余 965 条未覆盖（多为日服独有技能），
  已登记 `data_gap`，**不做机器翻译填充**。
- ⚠️ 同一实体可能存在**两套简中写法**：BWIKI 的写法与 UmaAi/UAT 的写法不同的共
  323 条（角色 23 / 支援卡 300，如 `[特雷森学园]特别周` vs `[根]特别周`）。
  `name()` 默认返回既有国服源（`CN_SOURCE_ORDER` 只含三个 UmaAi 分支），
  要拿全部别名用 `names()`；差异明细在 `data_conflict`（`field='name_zh_cn(text_data_6/75)'`）。
  做 OCR 对齐时建议**两套写法都进候选表**。

### 8.4 事件标题桥：简中 ↔ 日文 ↔ `story_id`

上表不含事件。国服事件有两个标题来源，**不要混用**：

| 位置 | 内容 | 规模 |
| --- | --- | --- |
| `event.title`（`title_lang='zh-CN'`） | 注册表（`模块:事件简中数据库内容`）给的简中标题 | 11495 行；另 5881 行上游未给出，为 `NULL` |
| `name_entry(entity_type='event', lang='ja')` | 详情页 `事件名` 字段的日文原标题，`entity_id` = `story_id` | 9686 条 / 9671 个 `story_id` |
| `name_entry(entity_type='event', lang='zh-CN')` | 详情页 `中文名` 字段（多数页留空） | 128 条 |

- `event_uid` 形如 `bwiki-story:<owner_type>:<owner_id>:<story_id>`，**末段就是
  `story_id`**，与 `name_entry.entity_id`、`id_mapping.cn_id` 同值，可直接字符串拼接互查。
- **7654** 个 `story_id` 同时有日文标题与简中标题，这是目前唯一的**跨服事件对齐锚点**。
  国际服（英文）事件上游不含任何游戏内 ID，只能靠标题相似度对齐，
  **不建议在生产里这么做**（`data_gap` P0「跨服事件对齐」）。
- 详情页的 `中文名` 只在注册表缺标题时才补写 `event.title`，**绝不覆盖**既有简中标题；
  本次构建补写 0 行（`reports/_build_report.json` 的 `biliwiki_events.titles_filled`）。
- 160 条选项存在中日数值差（如日文 `1/4/20` vs 简中 `1/4/30`），已按「国服口径优先」
  入 `state_delta`，双方原值留在
  `data_conflict(entity_type='event', field='option{N}_effect_values')`（`info` 级，不覆盖）。
- 15 个 `story_id` 对应多个 Wiki 详情页，入库时取权威页，
  冲突登记在 `data_conflict(field='event_pages')`；另有 3 页经 `short_story_id` 回退匹配。

## 9. 剧本常量、评分表与训练基础值

```python
sc = cl.get_scenario("larc")        # total_turn=67，含 constants / notes / events
len(cl.scenario_constants("larc"))  # 24（23 条来自 UmaAi LArc + 1 条 umasim 的 larc.raceList）
cl.score_table(source_key="umaai-larc")   # 2801 行：status_value 0..2800 → score
cl.training_bases(status_type="speed")    # 训练基础值（全库 25 行，均来自日服 umasim）
```

- `scenario` 表共 16 个 key：`larc` `uaf` `mecha` `aoharu` `climax` `cook` `dreams`
  `grand_live` `grand_masters` `mujinto` `onsen` `ramen` `run_up` `shuntaisai`
  `skill_popularity` `twinkle_legends`。**只有 `larc` / `uaf` / `mecha` 有 UmaAi 数值常量**，
  其余仅为名称占位。
- `reports/COVERAGE.md` 的「机制常量」列按 `source_key` 统计（larc 显示 23），
  与 `scenario_constants("larc")` 返回的 24 条口径不同，这不是数据不一致。
- LArc 关键常量示例：`BasicFiveStatusLimit=[2000,2000,1800,1800,1400]`
  （模拟器口径；游戏原值 1600/1600/1500/1500/1300，见该行 `comment`）、
  `EventStrengthDefault=20`、`LArcLinkCharas`（8 位 link 角色）、`LArcLinkEffect`（8 种效果）、
  `ScorePtRate`、`TrainingBasicValue`、`ZuoyueStatusBonusR/SSR`、`ZuoyueVitalBonusR/SSR`、
  `LArcIsRace`（逐回合是否比赛）。
- 剧本覆盖率（`cl.coverage()["scenarios"]`）：

| 剧本 | 总回合 | 育成卡 | 变体覆盖率 | 支援卡 | 卡覆盖率 | 剧本事件 | 事件回合 | 回合覆盖率 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `larc` | 67 | 159 | 57.61% | 362 | 63.73% | 20 | 16 | **23.88%** |
| `uaf` | 78 | 171 | 61.96% | 387 | 68.13% | 18 | 13 | **16.67%** |
| `mecha` | 78 | 198 | 71.74% | 434 | 76.41% | 0 | 0 | 0% |

「回合覆盖率」= 有剧本事件的回合数 / 总回合数。**这是当前最大的数据缺口**：
绝大多数回合的剧本事件尚未结构化，决策引擎不能假设「查不到 = 该回合无事件」。

## 10. 缺口、冲突与审计接口

```python
cl.gaps("P0")                        # 1 条：跨服事件对齐（国际服事件仍无共享键）
cl.conflicts(severity="error")       # 0 条：支援卡类型 5/6 的矛盾已排查完毕，降级为 warn 留档
cl.conflicts(severity="warn")        # 54 条：含 4 条简中译名异写（已裁决，落败写法保留为别名）
cl.coverage_stat("events.structured_ratio")     # 0.9093
cl.provenance("support_card", row_key="30042")  # 该行来源、原始文件、是否已交叉验证
cl.raw_files("umasim")               # 原始文件 sha256 清单（全库 175 个，可按来源过滤）
```

- `data_gap` 共 15 条（P0 1 / P1 8 / P2 6）；`data_conflict` 共 766 条
  （error 0 / warn 54 / info 712）。每条冲突都有 `resolution` 说明，`values_json` 保留双方原值。
  `info` 级 712 条的构成：323 条简中译名双写法（`name_zh_cn(text_data_75)` 300 +
  `text_data_6` 23）、213 条技能 SP 价格的跨服版本差、**160 条国服事件选项的中日数值差**
  （`option1~4_effect_values`，以简中入库、日文留档）、15 条一个 `story_id` 对应多个
  Wiki 详情页（`event_pages`）、1 条 `hint_level` 编码语义说明，**均不覆盖既有值**。
- 溯源：`row_provenance` 46383 行，其中 9215 行（19.87%）已完成跨源交叉验证。
  占比继续下降是分母扩大所致——`event` 21334 行与 `name_entry` 10703 行都是单源独有数据
  （`cross_validated=0`）。`cross_validated=0` 不代表数据错，只代表**只有一个来源**。
- 决策引擎侧建议：把 `parse_status != 'structured'` 与「该回合无事件数据」都视为
  **模型不确定性**，在搜索中降低该分支置信度或触发实机验证，而不是按 0 收益计算。
- 本库无法提供的数据一律能在 `data_gap` 里查到，接入方应据此决定降级策略，
  不要在使用侧硬编码补数。

## 11. 数据版本与回归

```powershell
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
cd E:\UmaData
python scripts\build_db.py --json reports\_build_report.json        # 整库重建，约 38s
python scripts\report.py --out reports                              # 5 份报告（md + json）
python scripts\validate_db.py --json reports\_validate_report.json  # 当前 PASS=40 WARN=0 FAIL=0 INFO=5
python scripts\run_tests.py -v                                      # 389 个用例，约 5 分钟

# 需要刷新在线源时（GitHub 系可能要走本机代理，wiki.biligame.com 可直连）：
python scripts\fetch_sources.py --refresh-online            # GitHub 系快照
python scripts\fetch_sources.py --refresh-event-pages       # 国服事件详情页（9702 页，耗时较长）
python scripts\fetch_sources.py --refresh-event-pages --event-pages-limit 50   # 只抓前 50 页，调试用
```

- 构建**可重复**：同一份 `raw/` 两次构建逐表内容指纹一致（`tests/test_build_validate.py`
  守护，时间戳类列已列入 `VOLATILE_COLUMNS` 白名单）。
- `validate_db.py` 会复核 175 个原始文件的 sha256；对不上说明 `raw/` 被改过，
  此时应重跑 `scripts/fetch_sources.py`（默认 `backend=local`，离线源从本机快照
  **只读**抽取、在线源复用 `raw/` 缓存，无需联网）。
- UmaEngine 侧建议在启动日志里记录 `import_run.finished_at` 与 `raw/_manifest.json`
  的文件数 / sha256 摘要，便于回溯「这局决策用的是哪一版数据」。

## 12. 反面清单（Don't）

- 不要用中文/日文名称做跨源关联或缓存键（`friend_chara` 简中名 0 条，`race` 真实简中
  仅 44.41%，`skill` 简中名只覆盖 56.02%）；事件用 `event_uid` 或国服 `story_id`。
- 不要把 `probability IS NULL` 或 `combined_probability == 1.0` 当成「必然发生」。
- 不要把 `parse_status='unparsed'` 的奖励当 0 收益（会让搜索系统性偏向这些选项）。
  唯一例外：国服 69 条被上游标注「该分支无任何效果」的 `partial` 奖励（`raw_text` 为 `无效果` / `没有效果` / `効果なし` 等），是上游明确写的**真 0 收益**。
- 不要把「国服 Wiki 事件查不到选项」当成「该事件无奖励」——17376 行里 **7533 行还没有
  详情页**（`data_gap` P1），那只是没抓到，不是没效果。
- 不要把 `op='unknown'` 的 delta 当 0（1607 条，其中 1512 条是「技能提示等级未标注」，
  原文在 `value_text`）；`field='unknown'` 的 1515 条（国服 1054 + 国际服 461）
  同样应直接跳过，多为「之前训练对应的属性」这类离线无法求值的指代写法。
- 不要拿 `status_effect` 表去 join `state_delta.field='status_effect'` 的 `target`
  （两者不是同一命名空间，实测 0 命中）。
- 不要用国际服事件去对齐国服 `story_id`（国际服上游无游戏内 ID）；跨服桥只有
  「国服简中标题 ↔ 日文标题」这一座（见 8.4）。
- 不要混用两侧 `hint_level`（编码语义不同）。
- 不要用 `lang='zh-CN'` 判断是否已翻译（要看 `script='zh-Hans'`）。
- 不要把 `server` 列当「该服是否实装」（它记录的是**该行入库来源**的归属）。
- 不要写库、不要在 UmaEngine 侧改数据；不要跨线程共享一个 `UmaDataClient`。
- 不要用本库常量覆盖 UmaAi 的编译期常量（同源，覆盖只会引入版本错配）。

## 13. 可运行示例

`examples/integration_demo.py` 串起上述要点（只读，不改库）：

```powershell
$env:PYTHONIOENCODING = 'utf-8'
python E:\UmaData\examples\integration_demo.py
```

输出内容：规模概览与数据版本、一个事件的完整 delta 展开、`relation.target` 反查
`card_id`、一张卡的国服三分支合并与中日口径差比对（含 `hint_level` 语义差）、
LArc 剧本常量与覆盖率、待补缺口与无法结构化的奖励清单。

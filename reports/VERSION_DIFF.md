# 国服 / 日服 / 国际服 版本差异报告

- 生成时间：2026-12-02 13:41:41 +0800
- 结论仅基于本库已导入的数据源（本机快照 + 联网抓取的国服 Wiki 与国际服数据文件），未核对官方公告；凡无法证实之处均标注为「未确认」。

## 1. 数据源与服务器归属

| source_key | 名称 | 服务器 | 许可证 | 分支 | commit/tag |
|---|---|---|---|---|---|
| biligame-wiki | 国服 Bilibili Wiki（赛马娘 WIKI）数据模块 | cn | unspecified |  | revid-159574 |
| uma-android-automation | uma-android-automation (steve1316) src/data | global | GPL-3.0 | master | 7eece8ee0141 |
| umaai-larc | UmaAi (hzyhhzy) LArc 分支 | cn | MIT | LArc | d69b0c815e7e |
| umaai-master | UmaAi (hzyhhzy) master 分支 | cn | MIT | master | e855d52e6bf7 |
| umaai-uaf | UmaAi (hzyhhzy) UAF 分支 | cn | MIT | UAF | 5c310ddc3d4a |
| umamusume-auto-trainer | UmamusumeAutoTrainer (shiokaze) | cn | unspecified | dev | 66d69ef73978 |
| umasim | umasim (mee1080) | jp | AGPL-3.0-or-later | main | 2ddc3fdb1fe3 |

> 国际服（global）数据源：uma-android-automation（3829 条事件 + 643 条技能英文名）；国际服事件与国服 `story_id` 之间没有共享键，未建立 event 级跨服映射（`data_gap` P0）。

## 2. 实体规模的服务器分布

| 实体 | 国服源 ID 数 | 日服源 ID 数 | 库内合计 | 两服共用 | 仅日服 | 仅国服 |
|---|---|---|---|---|---|---|
| 马娘育成卡 `uma_variant` | 198 | 276 | 276 | 198 | 78 | 0 |
| 支援卡 `support_card` | 434 | 556 | 568 | 422 | 134 | 12 |

- 「两服共用」以 `id_mapping` 为准，与 `crossval.shared_entities` 由原始 ID 集合求交的结果一致
- 育成卡：日服独有 78 个（国服尚未实装，或国服数据源未覆盖）
- 支援卡：共用 422 张构成数值交叉验证样本；日服独有 134 张、国服独有 12 张
- 表中「国服源/日服源 ID 数」按各来源原始 ID 集合统计，与 `support_card.server` / `uma_variant.server` 的归属列不完全等价（归属列只记录该行的入库来源，共用 ID 只保留一条）

## 3. 剧本实装与数据完整度

| 剧本 | 总回合 | 来源 | 说明 |
|---|---|---|---|
| larc | 67 | umaai-larc | 来自 UmaAi UmaAi-LArc（commit d69b0c815e7e9bad503a40f0783ebb24c2f981af），TOTAL_TURN=67，源文件编码 gb18030 |
| mecha | 78 | umaai-master | 来自 UmaAi UmaAi-master（commit e855d52e6bf7284269df84ab61aca4f687c19b26），TOTAL_TURN=78，源文件编码 utf-8 |
| uaf | 78 | umaai-uaf | 来自 UmaAi UmaAi-UAF（commit 5c310ddc3d4acccfdfbc6b94c2e53aa64907b33d），TOTAL_TURN=78，源文件编码 gb18030 |
| aoharu | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='aoharu')（umasim 为 AGPL，仅存摘要），原文 umasim/data/aoharu_memo.md |
| climax | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='climax')（umasim 为 AGPL，仅存摘要），原文 umasim/data/mnt_memo.md |
| cook | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='cook')（umasim 为 AGPL，仅存摘要），原文 umasim/data/cook_memo.md |
| dreams | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='dreams')（umasim 为 AGPL，仅存摘要），原文 umasim/data/dreams_memo.md |
| grand_live | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='grand_live')（umasim 为 AGPL，仅存摘要），原文 umasim/data/grand_live_memo.md |
| grand_masters | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='grand_masters')（umasim 为 AGPL，仅存摘要），原文 umasim/data/grand_masters_m |
| mujinto | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='mujinto')（umasim 为 AGPL，仅存摘要），原文 umasim/data/mujinto_memo.md |
| onsen | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='onsen')（umasim 为 AGPL，仅存摘要），原文 umasim/data/onsen_memo.md |
| ramen | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='ramen')（umasim 为 AGPL，仅存摘要），原文 umasim/data/ramen_memo.md |
| run_up | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='run_up')（umasim 为 AGPL，仅存摘要），原文 umasim/data/run_up_memo.md |
| shuntaisai | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='shuntaisai')（umasim 为 AGPL，仅存摘要），原文 umasim/data/shuntaisai_memo.md |
| skill_popularity | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='skill_popularity')（umasim 为 AGPL，仅存摘要），原文 umasim/data/skill_popula |
| twinkle_legends | — | umasim | 机制说明见 doc_note(scope='scenario', scope_key='twinkle_legends')（umasim 为 AGPL，仅存摘要），原文 umasim/data/twinkle_legen |

- 国服 UmaAi 提供**数值级**剧本数据的剧本：`larc, mecha, uaf`
- 日服 umasim 仅有**机制说明（memo）**、无数值常量的剧本（13 个）：`aoharu, climax, cook, dreams, grand_live, grand_masters, mujinto, onsen, ramen, run_up, shuntaisai, skill_popularity, twinkle_legends`
- 其中 `twinkle_legends`、`grand_masters`、`dreams`、`cook` 等属日服较新内容，国服是否实装**未确认**（离线源无对照表，已登记为 P2 缺口）

## 4. 已确认的跨服数值差异

### 4.1 部分支援卡 SR/SSR 的干劲效果与初始羁绊：国服比日服高 15

| 字段 | 受影响卡数 | 样例卡 |
|---|---|---|
| initial_relation | 22 | 20002 |
| motivation | 26 | 20002 |

- 差值域为 {0, +15}：仅部分 SR/SSR 卡出现 +15（数量见上表『不一致』列），其余实例与全部 R 卡两服完全一致；对确有差异的卡，差值恒为 +15，且在同一张卡的全部上限解放档（0~4）上一致
- 按稀有度拆分（仅统计「干劲效果」与「初始羁绊」两个字段的可比实例）：

| rarity | 档位 | 可比字段实例 | 不一致 | 不一致率 |
|---|---|---|---|---|
| 1 | R | 2400 | 0 | 0.00% |
| 2 | SR | 1880 | 330 | 17.55% |
| 3 | SSR | 4950 | 375 | 7.58% |

- `rarity` 量纲：实测 `support_card.rarity == card_id // 10000` 在全部 568 张卡上成立（0 例外），即 1=R、2=SR、3=SSR；中日两源取值口径一致
- 不一致全部落在 `rarity=2`(SR) 与 `rarity=3`(SSR)；`rarity=1`(R) 零不一致
- 国服三个剧本分支（master / LArc / UAF）之间**完全自洽**，说明差异来自国服与日服的版本区别，而非数据源内部矛盾
- 处置：双方原值均保留；国服育成决策应使用 `support_card_level_cn`，`support_card_level`（日服）仅供交叉验证

### 4.2 支援卡类型枚举：UmaAi 源码注释把 5 / 6 写反（已排查）

- `UmaAi SupportCard.h:19` 注释为「0速1耐2力3根4智**5团队6友人**」，与数据不符
- 两条互相独立的证据链一致给出 **5=friend（友人）、6=group（团队）**：
  - 证据链 A：日服 umasim `support_card.txt` 类型列多数投票（两服共用卡）
  - 证据链 B：国服 UmaAi **三分支全量卡名**的简中类型前缀（`[速]`/`[耐]`/`[力]`/`[根]`/`[智]`/`[友]`/`[团]`），0 例外、0 无法识别前缀

| cardType | 采用类型 | 证据（日服投票 ＋ 国服卡名前缀） |
|---|---|---|
| 0 | 速度 | umasim/data/support_card.txt 多数投票（92 张共用卡）＋国服卡名前缀印证（250 张卡） |
| 1 | 耐力 | umasim/data/support_card.txt 多数投票（76 张共用卡）＋国服卡名前缀印证（210 张卡） |
| 2 | 力量 | umasim/data/support_card.txt 多数投票（81 张共用卡）＋国服卡名前缀印证（223 张卡） |
| 3 | 毅力 | umasim/data/support_card.txt 多数投票（87 张共用卡）＋国服卡名前缀印证（235 张卡） |
| 4 | 智力 | umasim/data/support_card.txt 多数投票（78 张共用卡）＋国服卡名前缀印证（209 张卡） |
| 5 | 友人 | umasim/data/support_card.txt 多数投票（4 张共用卡）＋国服卡名前缀印证（44 张卡） |
| 6 | 团队 | umasim/data/support_card.txt 多数投票（4 张共用卡）＋国服卡名前缀印证（12 张卡） |

- cardType 5：已排查：上游注释有误、数据无误，本库采用 friend
- cardType 6：已排查：上游注释有误、数据无误，本库采用 group
- 影响面核实：UmaAi 自身消费 `cardType` 的代码不受该注释影响——`KnownSupportCards.cpp` 把 `cardTypeCount[5]` 与 `[6]` 合并计数后统一作用于 pt 词条，`Game.cpp:2120` 只把 `cardType` 与训练下标 0~4 比较
- 处置：`support_card.card_type` 已按验证结果回填（568/568），冲突由 `error` **降级为 `warn`** 留档：属上游注释缺陷，本库取值已双链确认，无残留风险

### 4.3 支援卡 hint_level：编码语义不同（非数据错误）

- 国服 UmaAi 的 hint_level 存『绝对提示等级』，日服 umasim 的 hintLevel 存『提示等级加成量』；加成 >0 时两者恒差 1，双方均为 0 表示该卡无提示能力。字段语义不同，不可直接比等，也不构成数据错误。 实测 2110 对：恒差 1 共 1540，相等（均为 0）共 570，其他 0。
- 处置：不做等值比对；查询层需按各自语义解释该列

## 5. 本地化完整度差异

`lang='zh-CN'` 的条目并不都是真简中：上游 UmamusumeAutoTrainer 的 race.csv 只翻译了部分赛事名。`script` 列由 `crossval.classify_name_scripts` 判定（含假名或与日文名逐字相同 → `ja`）。

| 实体 | script | 条数 |
|---|---|---|
| event | ja | 2 |
| event | zh-Hans | 126 |
| race | ja | 195 |
| race | zh-Hans | 167 |
| skill | ja | 105 |
| skill | zh-Hans | 1124 |
| support_card | zh-Hans | 2260 |
| track | ja | 8 |
| track | zh-Hans | 5 |
| uma | zh-Hans | 200 |
| uma_variant | zh-Hans | 295 |

- 因此本库同时给出两个覆盖率口径，`cn_native_coverage` 才是可用的「真实简中覆盖率」
- 技能简中名已由国服 Wiki 覆盖 1229/2194（其中判定为真实简中的 1124 条），剩余多为日服独有技能，已登记为 P1 缺口；友人/剧本角色（8 条）仍**只有日文名**；未做机器翻译填充

## 6. 国际服（global）现状

- 数据源：uma-android-automation（`src/data` 抓取产物，逐行标注 server='global'），提供 3829 条事件的选项与 State Delta，以及 643 条技能**官方英文名**
- `uma_variant` 的 159 条 `lang='en'` 名称来自 UmaAi 的罗马音字段，属**转写**而非国际服官方译名，与国际服技能英文名可信度不同
- `id_mapping.global_id` 仅在「跨服同 ID」时按同值填充，`confidence='high'` 的依据是 ID 相同，不是国际服数据比对结果
- 技能 SP 价格已与国际服 `cost` 逐条比对：213 条不一致（属版本差，`info` 级留档，`skill.sp_cost` 不被覆盖）
- 国际服事件以「归属名 + 英文标题」索引，**不含游戏内 story_id**，与国服事件无法逐条对齐（`data_gap` P0）

## 7. 国服三分支合并的版本漂移核实

UmaAi 的 master / LArc / UAF 三个分支 `commit_sha` 各不相同，合并入库前逐项核实是否存在版本差异风险（下列数字每次生成报告时实时重算）：

| 核实项 | 样本规模 | 结果 |
|---|---|---|
| 支援卡等级数值（14 列） | 2170 个 (card_id, limit_break) 组合 / 5915 行 | 值级冲突 0 处；master 为空而分支有值 0 处 |
| 支援卡 cardType | 568 张（三分支并集） | 跨分支冲突 0 条 |
| 简中译名 | 4 个实体存在多分支异写 | 已裁决并登记 warn，落败写法保留为别名 |

- **数值层面结论：安全。** 三分支在 14 个字段、2170 个等级组合上共 0 处值级冲突，master 缺失而分支有值 0 处（为 0 说明 master 是分支数据的严格超集）；分支之间只有「某分支为 NULL」的覆盖度差异，没有取值分歧，因此按 `CN_SOURCE_ORDER`（master 优先）做 coalesce 合并不会引入版本差异
- **名称层面结论：这是版本漂移的唯一实际影响面。** 4 个实体的简中译名在分支间存在异写，已由 `crossval.cross_validate_cn_name_variants` 按「多数分支印证 → 日服写法印证 → master 优先」裁决，并同步 `name_entry.is_primary`，落败写法降级为别名保留
- 其中 10060、30036 的落败方是**最新的 master 分支**（「㭴本理子」为 CJK 扩展 A 区异体字，LArc / UAF 分支与日服 umasim 均作「樫本理子」），说明分支新旧不能单独作为名称取舍依据
- 未核实项：三分支的提交日期不在本库数据内（`source` 只记录 `commit_sha`），因此「哪个分支更新」无法从库内数据判定，上述结论只基于实测数值/名称比对

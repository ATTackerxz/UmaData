# 数据源审计与复用条件

本文记录 UmaData 每个数据源的**真实内容、许可证、复用条件与风险**。
机器可读的完整清单（166 个文件的 sha256、字节数、编码）由构建自动生成，见
`reports/SOURCES.md` 与 `reports/SOURCES.json`；库内对应 `source` / `raw_file` 两张表。

## 1. 采集方式与合规声明

采集分两条通道，都由 `scripts/fetch_sources.py` 承担：

- **离线源**（umasim / UmaAi×3 / UmamusumeAutoTrainer）：`backend=local`，
  从本机既有快照目录 `E:\UmaEngine\references\snapshots` 抽取（**只读**，
  未修改 `E:\UmaEngine` 任何内容）。`backend=http` 分支走 GitHub codeload 归档下载，
  **默认关闭**；联网环境下可复现同一份 `raw/`。
- **在线源**（国服 Bilibili Wiki / 国际服 uma-android-automation）：
  `--refresh-online` 联网抓取；**不加该参数时复用 `raw/` 下已缓存的文件**，
  因此 `build_db.py` 始终可离线复现。
- 在线抓取只用标准库 `urllib`（尊重 `HTTPS_PROXY`），并做了限速：
  Wiki 每页间隔 1.0s，GitHub 每个文件间隔 0.5s。本环境实测
  `github.com` / `raw.githubusercontent.com` 需经本机 HTTP 代理
  （直连时 `raw.githubusercontent.com` 被重置，WinError 10054），
  `wiki.biligame.com` 与 `pypi.org` 可直连。
- 抓取结果逐文件记录 sha256 与 `fetched_at`；Wiki 侧另存
  `raw/biligame-wiki/_fetch_info.json`（每页 `revid` + 时间戳），
  使离线重建也能复述数据版本（写入 `source.version_tag`）。
- 采集时按 `include_patterns` 白名单只取数据相关文件，并记录归档 sha256：
  - `umasim-full.zip` → `9b6731cdb7567bfb6172aac5dafaf3cebe4586f1dcadd1cc2ed344e2f4955a7d`
  - `UmamusumeAutoTrainer-full.zip` → `d746322ee5a741cb6f2d11e498a4ee6b83bb36af92b6e336205910fd90bca27c`
- **未**修改游戏客户端、**未**读取游戏内存、**未**绕过任何授权或访问限制、
  **未**操作 MuMu / ADB / 游戏界面。
- **未**复制此前姬塔 APK 中的专有代码或资源。

## 2. 已使用的数据源

### 2.1 umasim（mee1080）— 日服数值与机制基准

| 项目 | 内容 |
| --- | --- |
| 上游 | https://github.com/mee1080/umasim |
| 分支 / commit | `main` / `2ddc3fdb1fe3ef7ad993dda83f49df4b0552e319` |
| 许可证 | **AGPL-3.0-or-later**（`raw/umasim/LICENSE`，GNU AFFERO GPL v3, 19 November 2007） |
| 服务器 | jp（日服） |
| 抽取文件数 | 75 |
| 入库文件数 | 见 `raw_file WHERE source_key='umasim'` |

**实际抽取内容**（`include_patterns`）：

- `data/*.txt` — 马娘五维/成长率/适性/技能提示（`chara.txt`，UTF-16）、支援卡（`support_card.txt`）
- `data/*.md` — 各剧本机制调查备忘录（`larc_memo.md`、`uaf_memo.md`、`aoharu_memo.md` 等）
- `data/simulation/list.json`
- `core/.../data/*.kt`、`scenario/{larc,uaf,legend}/*.kt`、`Scenario.kt`、`ScenarioCalculator.kt`
- `core/.../simulation2/{SimulationEvents,OutingEvents,SimulationStateUpdater}.kt` — **事件效果的一手来源**
- `race/.../race/data/{rawData,constants}.kt` — 赛道与赛事常量

**在库中的角色**：日服侧的**数值基准**，用于交叉验证国服数据（五维、成长率、支援卡等级效果），
以及事件效果 Kotlin 源码的解析输入（`umadata/ingest/events.py`）。

**复用条件与风险**：见第 4 节「AGPL 合规事项」——本项目**未复制、未改写、未分发 umasim 的代码**，
`events.py` 是独立实现的解析器，只读取其源码文本以提取数值语义；`doc_note` 表
**只保存本项目生成的摘要 + 原文指针**（16 条、合计约 1.35 万字符），不复制 memo 正文。

### 2.2 UmaAi（hzyhhzy）— 国服数值主源，三个分支

| 项目 | master | LArc | UAF |
| --- | --- | --- | --- |
| source_key | `umaai-master` | `umaai-larc` | `umaai-uaf` |
| 分支 / commit | `master` / `e855d52e…` | `LArc` / `d69b0c81…` | `UAF` / `5c310ddc…` |
| 许可证 | MIT | MIT | MIT |
| 服务器 | cn | cn | cn |
| 文件数 | 19 | 19 | 19 |
| 对应剧本 | `mecha` | `larc`（凯旋门） | `uaf` |

**实际抽取内容**：`db/*.json`（`umaDB.json`、`cardDB.json`、`factorDB.json` 等结构化数值表）、
`UmaSimulator/GameDatabase/*`、`UmaSimulator/Game/Game.{h,cpp}`、
`UmaSimulator/SupportCard/*`、`ConfigTemplate/*`、`LICENSE.txt`。

**注意**：`GameDatabase/*.cpp`、`SupportCard/*.h` 等文件为 **GBK/GB18030 编码**
（`raw_file.encoding` 已逐文件记录），由 `umadata/textutil.py` 统一探测解码。

**在库中的角色**：国服侧的**权威数值源**。育成卡变体、支援卡及其逐上限解放档效果、
技能、因子、训练基地、评分表、剧本常量均来自此处。

**复用条件**：MIT，允许复制/修改/再分发，**须保留版权声明与许可文本**。
⚠️ 上游 `LICENSE.txt` 的版权行是未填充的模板占位符
（`Copyright (c) [year] [fullname]`），即**版权人未具名**。
分发衍生库时建议按原文照录该 LICENSE，并注明上游 commit 与 URL 以便追溯。

**已修正的上游缺陷**：`UmaSimulator/SupportCard/SupportCard.h:19` 的注释把支援卡类型
5/6 写反（注释为「5团队6友人」）。经 422 张两服共用卡的日服类型列多数投票
+ 简中卡名前缀（`[友]`/`[团]`）双重印证，实际为 **5=friend、6=group**。
本库按验证结果回填，并以 `error` 级冲突留档（`data_conflict` 中
`entity_type='enum:support_card_type'`）。

### 2.3 UmamusumeAutoTrainer（shiokaze）— 国服赛事与本地化名称

| 项目 | 内容 |
| --- | --- |
| 上游 | https://github.com/shiokaze/UmamusumeAutoTrainer |
| 分支 / tag / commit | `dev` / `v2.2.5` / `66d69ef73978b3443e9afff512279d3eeb82c297` |
| 许可证 | **unspecified（仓库未提供任何 LICENSE 文件）** |
| 服务器 | cn（README 明确声明「只支持国服/简体中文版」） |
| 抽取文件数 | 19 |

**实际抽取内容**：`resource/umamusume/data/*.csv`（**`race.csv`：赛事简中名、回合、距离、
场地、等级、人气要求**）、`module/umamusume/asset/*.py`、`module/umamusume/define.py`、
`module/umamusume/types.py`、`module/umamusume/script/cultivate_task/event/*.py`
（**自动选项策略**）、`module/umamusume/scenario/*.py`、`bot/base/localization.py`、`README.md`。

**在库中的角色**：提供赛事（`race` / `race_variant`）、场地（`track`）、
以及**唯一的简体中文名称来源**（马娘、支援卡、赛事、场地的 `lang='zh-CN'` 名称），
外加 6 条 `automation_policy` 事件（只记录被选中的选项序号，**不含奖励数值**，
已按 `parse_status='unparsed'` + `parse_note` 如实标注）。

**已知数据质量问题**：`race.csv` 有 **195/362** 条赛事名仍是日文原文（未翻译）。
本库不做机器翻译填充，而是由 `crossval.classify_name_scripts` 判定
`name_entry.script`（含假名或与日文名逐字相同 → `ja`），并同时给出两个覆盖率口径：
`cn_coverage`（含未翻译，96.28%）与 `cn_native_coverage`（仅真实简中，44.41%）。

**复用条件与风险**：⚠️ **仓库无 LICENSE**，按著作权法默认「保留所有权利」。
本库仅提取其中的**事实性数据**（赛事编号、回合、距离、场地、译名），
未复制其可执行代码逻辑。但「事实数据不受著作权保护、译名可能受保护」
属于法律判断，**建议由用户确认**是否可继续在正式产物中使用该来源的简中译名；
如不可用，可退化为仅保留日文名 + 由国服 Wiki 补齐译名（见第 3 节）。
该来源在 `source.license` 中如实记为 `unspecified`，未做任何美化。

### 2.4 国服 Bilibili Wiki（wiki.biligame.com/umamusume）— 国服事件注册表与简中名

| 项目 | 内容 |
| --- | --- |
| 上游 | https://wiki.biligame.com/umamusume/ |
| 抓取方式 | MediaWiki API `action=query&prop=revisions&rvslots=main`（取 wikitext 原文） |
| 数据版本 | `revid-159574@2026-11-30`（逐页 revid 见 `raw/biligame-wiki/_fetch_info.json`） |
| 许可证 | **unspecified**（BWIKI 未通过 API 暴露 `siteinfo.rightsinfo`，实测返回为空） |
| 服务器 | cn（国服） |
| 抓取文件数 | 8（全部为 `模块:` 命名空间下的 Lua 数据模块） |

**实际抓取内容**（`raw/biligame-wiki/modules/`）：

| 文件 | Wiki 页面 | 在库中的用途 |
| --- | --- | --- |
| `event_db.lua` / `event_db2.lua` | 模块:事件数据库 / 事件数据库2 | `single_mode_story_data` 事件注册表：`story_id`、四类归属 ID、触发条件 |
| `event_text_zh_hans.lua` | 模块:事件简中数据库内容 | 事件简中标题（11495 条） |
| `event_query.lua` | 模块:事件查询 | **归属判定优先级**的依据（照抄其实现，不自行发明） |
| `skill_zh_hans.lua` | 模块:技能简中数据库内容 | 技能简中名 1229 条 |
| `skill_data.lua` / `skill_data2.lua` | 模块:技能数据库内容 / 2 | **已下载，但当前无任何导入器消费**；不含 `cost` 字段，无法用于 `sp_cost` 交叉验证（详见 §3.4） |
| `common_text_zh_hans.lua` | 模块:简中数据库内容 | 角色（`text_data_6`）与支援卡（`text_data_75`）简中名，用于归属名交叉验证 |

**在库中的角色**：国服事件的**权威注册表**——真实 `story_id`、归属关系与简中标题，
并补齐技能简中名。导入器 `umadata/ingest/biliwiki.py`。

**复用条件与风险**：⚠️ **许可证未明示**。本库只提取其中的**游戏数据事实**
（ID、名称、归属关系），不复制 Wiki 的说明性正文，也不对外二次分发页面内容；
逐页记录 `revid` 与抓取时间以便溯源。`source.license` 如实记为 `unspecified`，
判定依据写在 `source.license_notes`。这些译名能否用于对外分发的正式产物，
**建议由用户确认**。

### 2.5 uma-android-automation（steve1316）— 国际服事件选项与奖励

| 项目 | 内容 |
| --- | --- |
| 上游 | https://github.com/steve1316/uma-android-automation |
| 分支 / commit | `master` / `7eece8ee0141963edd6c67b3ffa9a6f0d28aae8e` |
| 数据版本 | 上游 `src/data/data_version.json` 的 `version`（`version_tag` = `2026-11-27`） |
| 许可证 | **GPL-3.0**（上游 `LICENSE` 原文完整保留在 `raw/uma-android-automation/LICENSE`） |
| 服务器 | global（国际服） |
| 抓取文件数 | 7 |

**实际抓取内容**（`raw/uma-android-automation/src/data/`）：`characters.json`（角色事件）、
`supports.json`（支援卡事件链）、`scenarios.json`（剧本固定事件）、
`skills.json`（技能英文名与 SP 价格）、`data_version.json`、`README.md`，
外加仓库根 `LICENSE`。

**在库中的角色**：**事件选项与奖励的一手来源**。英文效果文本由
`umadata/ingest/uaa.py` 解析为选项分支与 State Delta——3829 事件 / 7160 选项 /
8148 奖励 / 23060 条 delta，`unparsed` 为 0；`skills.json` 另提供 643 条技能英文名，
并与库内 `skill.sp_cost` 交叉验证。

**GPL-3.0 合规说明**：本库**只消费其抓取产出的 JSON 数据文件**，未复制、未改写、
未分发该仓库的任何代码；`uaa.py` 是独立实现的解析器。上游 `LICENSE` 原文完整保留于
`raw/` 下，`source.license` 与 `license_notes` 如实记录。若后续对外分发 `UmaData.db`，
这些数据文件仍受 GPL-3.0 约束，应随附上游 LICENSE 与 commit 信息。

**跨服口径提醒**：该源是国际服数据，与国服存在版本差，入库时逐行标注
`server='global'`。事件与国服 `story_id` 之间**没有共享键**，因此未建立 event 级
跨服映射（`data_gap` P0），也未做「英文标题 ↔ 简中标题」的臆测匹配。

### 2.6 各源贡献一览

| source_key | server | 文件数 | `row_provenance` 行数 |
| --- | --- | --- | --- |
| `biligame-wiki` | cn | 8 | 18605 |
| `umasim` | jp | 75 | 6159 |
| `uma-android-automation` | global | 7 | 4472 |
| `umaai-master` | cn | 19 | 2944 |
| `umaai-uaf` | cn | 19 | 2593 |
| `umaai-larc` | cn | 19 | 2417 |
| `umamusume-auto-trainer` | cn | 19 | 362 |

（数字随构建重算，权威值见 `coverage_stat` 中 `provenance.by_source.*`。）

## 3. 仍未取得的内容

以下缺口已登记到 `data_gap`，**未用任何猜测数据填充**。

### 3.1 国服事件的逐选项效果数值（P0）

国服 Wiki 的 `模块:事件数据库` 只提供 `single_mode_story_data` **注册表**
（`story_id`、四类归属 ID、触发条件），选项文本与效果数值**没有按 `story_id` 结构化对齐**。
因此库内 17376 条国服事件只有归属与简中标题，**没有 `event_choice` / `event_reward`**；
选项与奖励目前由国际服源（§2.5）提供，两侧无法逐条对应。

补齐路径：国服游戏内文本表（`story_id` → 选项/效果），或国服 Wiki 事件详情页逐页抓取。

### 3.2 跨服事件对齐（P0）

`steve1316/uma-android-automation` 以「归属名 + 英文标题」索引事件，**不含任何游戏内 ID**。
英文标题与国服简中标题之间不存在可靠的一对一对照，故**未建立 `event` 级跨服 `id_mapping`**。
`id_mapping` 中的 16916 条 event 映射是「国服 `story_id` → `cn_id`」的稳定键登记，
不是跨服对照表。

补齐路径：上游抓取器扩展出国际服 `story_id`，或人工双语标题对照表。

### 3.3 国际服支援卡事件缺 `card_id`（P1）

上游 `supports.json` 的键是支援卡对应角色的**英文名**，同名角色可能对应多张卡，
无法唯一定位 `support_card.card_id`。这类事件的 `owner_id` 留空并登记缺口，
`owner_type='support_card'` 保持不变（归属类型明确，只是缺具体 ID）。

### 3.4 其他残余缺口

- 国际服剧本 URA Finale / Unity Cup / Trackblazer **未映射**到库内 `scenario_key`
  （仅 `Grand Live` ↔ `grand_live` 名称完全对应，已建立映射），其余留空而非猜测（P2）。
- 技能简中名仍有 **965/2194** 未覆盖。已逐 ID 核对：这 965 个在国服 Wiki
  `模块:技能简中数据库内容` 中**完全不存在**（0/965 命中），属国服未实装或尚未翻译，
  不做机器翻译填充（P1）。
- 国服 Wiki 有 **60** 个技能 ID、国际服有 **54** 个技能 ID 在库内 `skill` 表中不存在，
  **未为其新建没有数值支撑的空技能行**（P1/P2）。
- 国服侧已额外核查 `skill_data.lua` / `skill_data2.lua`（模块:技能数据库内容 / 2）：
  两者虽收录了全部 60 个 ID（合计 2255 个，覆盖库内 2194 个并多出 61 个），但只有
  `rarity` / `skill_category` / `grade_value` / `condition_*` / `float_ability_*` /
  `target_type_*` 等 52 个**原始数值列**，**不含 `cost` 字段**。与库内 2194 个重叠技能
  逐条比对后确认，这些数值列**无法推导** `skill.rarity` / `skill_type` / `sp_cost`
  （同一 `rarity=1` 对应 normal / inherit / special / minus 四种取值；`grade_value`
  与 `sp_cost` 在 1853 条可比样本中 **0 条相等**），因此仍按「不臆造」留空，
  这 60 个技能的简中名也一并不入库。
- 国服事件简中标题仍有 **5881/17376** 行缺失，保留 `title=NULL`，
  不用日文或英文标题顶替（P2）。
- 赛事仍缺真实游戏内 ID（`race_uid` 为合成键），支援卡缺 1~50 级逐等级效果，
  技能缺提示折扣规则与完整前置树（P1）。

## 4. AGPL 合规事项（已处置：摘要 + 来源指针）

umasim 采用 **AGPL-3.0-or-later**，其 `data/*_memo.md` 是 16 份日文剧本调查备忘录，
合计约 195,684 字符，属上游受版权保护的说明性文本。

**处置方式：采用「摘要 + 指针」，已实施。** `doc_note.content`（`scope='scenario'`）
不再保存正文，改为由 `umadata/ingest/umasim.py::summarize_memo` 生成的结构化摘要，
每条包含：

- 许可证名与「本库不保存正文」的显式标注；
- 原文指针：`raw/<rel_path>`（本地快照）＋上游 URL、分支、`commit_sha`；
- 完整性信息：原文 `sha256`、字节数、字符数、行数（取自 `raw_file`）；
- 内容规模统计（标题数 / 表格行数 / 列表项数）与由原文标题构成的章节索引（最多 40 条）。

摘要合计约 13,525 字符，较原文减少约 93%；重建数据库时逐字可复现，
不含任何由模型补写的机制结论。

配套说明：

- 数值常量已单独结构化在 `scenario_constant`，剧本事件数值来自 Kotlin 源码解析
  （`umadata/ingest/events.py`），**均不依赖 memo 正文**，因此改为摘要不损失可用数据；
- `raw/umasim/` 下的原始文件与 `LICENSE` **全部保留**，满足 AGPL 的许可证留存要求，
  需要原文时按 `raw_locator` 查阅本地快照；
- `reports/SOURCES.md` 继续如实标注该来源许可证为 `AGPL-3.0-or-later`；
- 若后续对外分发 `UmaData.db`，库内已不含上游正文，但仍应保留 `source.license`
  字段与 `raw/umasim/LICENSE`。

## 5. 可追溯性机制

每条入库数据都可回溯到「哪个来源、哪个文件、哪一行」：

- `source` — 7 个来源的 upstream URL、分支、commit、tag、许可证、服务器、数据版本、获取时间
- `raw_file` — 166 个原始文件的 `rel_path`、`sha256`、`bytes`、探测到的 `encoding`
- `row_provenance` — 37552 行数据级溯源：`(table_name, row_key, source_key)` 为主键，
  附 `raw_file_id`、`raw_locator`（如 `umasim/data/chara.txt#L354`）、`server`、
  `cross_validated`
- `scripts/validate_db.py` — 每次校验都重算 `raw/` 全部文件的 sha256 并与库内比对，
  当前 **166/166 一致**，可及时发现上游快照漂移

## 6. 交叉验证覆盖

| 验证维度 | 可比实例 | 一致 | 不一致 | 结论 |
| --- | --- | --- | --- | --- |
| 育成卡五维 `uma_variant_status` | 528 | 528 | 0 | 完全一致 |
| 成长率 `uma_growth` | 528 | 528 | 0 | 完全一致 |
| 支援卡等级效果（按字段） | 22910 | 22205 | 705 | 差异集中在干劲效果与初始羁绊两字段 |
| `hint_level` 语义约定 | 2110 | — | — | 恒差 1 共 1540、双方为 0 共 570、无法解释 0 |
| 支援卡类型枚举 | 422 张共用卡 | — | — | 投票得出 5=friend / 6=group |
| 技能 SP 价格（国际服 vs 日服/国服） | 643 | 430 | 213 | 版本差而非量纲差（136 条恰为 2 倍），`info` 级留档，不覆盖既有值 |
| 简中名（BWIKI vs UmaAi/UAT） | 两侧都有名的实体 | — | **323**（角色 23 / 支援卡 300） | 两套写法并存于 `name_entry`，按 `source_key` 区分；例如 `[特雷森学园]特别周` vs `[根]特别周`、`目白莱恩` vs `目白赖恩` |
| 国际服事件角色归属 | 72 个角色 | 72 | 0 | 经 slug → `name_entry(lang='en')` → `chara_id` 全部解析成功 |

数据级交叉验证标记：`row_provenance.cross_validated=1` 共 **9215 / 37552 行（24.54%）**。
占比下降是**分母扩大**导致的：本轮新增的 23077 行溯源来自国服 Wiki 事件注册表与
国际服事件（两者都是单源独有数据，没有可对比的第二来源），属**无法交叉验证**
而非未验证；原有 14475 行的交叉验证标记与结论完全未变。

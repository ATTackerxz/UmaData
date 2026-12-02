# 数据源审计与复用条件

本文记录 UmaData 每个数据源的**真实内容、许可证、复用条件与风险**。
机器可读的完整清单（175 个文件的 sha256、字节数、编码）由构建自动生成，见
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
  - 国服 Wiki 另有一条**事件详情页**通道（`--refresh-event-pages`，
    可用 `--event-pages-limit` 限量试抓）：先用 `list=embeddedin` 枚举引用
    `模块:事件查询` 的正文页标题，再用 `titles=A|B|…` 每批 50 页取 wikitext，
    按标题排序后合并成 `raw/biligame-wiki/event_pages/chunk_*.json`
    （当前 9702 页 / 10 个块）。排序 + 合并使同一份上游状态永远产出同一份字节，
    因此这条通道同样离线可复现；上游页数减少时会清掉多余的旧块，
    避免离线重建读到过期数据。`embeddedin` 结果**不按标题形态过滤**：除主流的
    `<归属>/<事件名>` 外，另有 969 页标题是纯 `<事件名>`（日文原标题）；早期版本
    用 `"/" in title` 过滤会静默丢掉这批页，使对应事件只有标题、没有任何效果。
- 在线抓取只用标准库 `urllib`（尊重 `HTTPS_PROXY`），并做了限速：
  Wiki 每页间隔 1.0s，GitHub 每个文件间隔 0.5s。本环境实测
  `github.com` / `raw.githubusercontent.com` 需经本机 HTTP 代理
  （直连时 `raw.githubusercontent.com` 被重置，WinError 10054），
  `wiki.biligame.com` 与 `pypi.org` 可直连。
- 抓取结果逐文件记录 sha256 与 `fetched_at`；Wiki 侧另存
  `raw/biligame-wiki/_fetch_info.json`（每页 `revid` + 时间戳），
  使离线重建也能复述数据版本（写入 `source.version_tag`）；事件详情页另存
  `raw/biligame-wiki/event_pages/_fetch_info.json`（页数、`max_revid`、
  `max_timestamp` 与块清单）。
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

### 2.4 国服 Bilibili Wiki（wiki.biligame.com/umamusume）— 国服事件注册表、事件详情页与简中名

| 项目 | 内容 |
| --- | --- |
| 上游 | https://wiki.biligame.com/umamusume/ |
| 抓取方式 | MediaWiki API `action=query&prop=revisions&rvslots=main`（取 wikitext 原文）；事件详情页另用 `list=embeddedin` 枚举正文页后批量取正文 |
| 数据版本 | `模块:` 数据页 `revid-159574@2026-11-30`（逐页 revid 见 `raw/biligame-wiki/_fetch_info.json`）；事件详情页 `max_revid=147435`、最新页时间戳 `2026-11-09`（见 `raw/biligame-wiki/event_pages/_fetch_info.json`） |
| 许可证 | **unspecified**（BWIKI 未通过 API 暴露 `siteinfo.rightsinfo`，实测返回为空） |
| 服务器 | cn（国服） |
| 抓取文件数 | 17（8 个 `模块:` 命名空间下的 Lua 数据模块 + 9 个事件详情页 JSON 块） |

**实际抓取内容**（`raw/biligame-wiki/modules/` 与 `raw/biligame-wiki/event_pages/`）：

| 文件 | Wiki 页面 | 在库中的用途 |
| --- | --- | --- |
| `event_db.lua` / `event_db2.lua` | 模块:事件数据库 / 事件数据库2 | `single_mode_story_data` 事件注册表：`story_id`、四类归属 ID、触发条件 |
| `event_text_zh_hans.lua` | 模块:事件简中数据库内容 | 事件简中标题（11495 条） |
| `event_query.lua` | 模块:事件查询 | **归属判定优先级**的依据（照抄其实现，不自行发明） |
| `skill_zh_hans.lua` | 模块:技能简中数据库内容 | 技能简中名 1229 条 |
| `skill_data.lua` / `skill_data2.lua` | 模块:技能数据库内容 / 2 | **已下载，但当前无任何导入器消费**；不含 `cost` 字段，无法用于 `sp_cost` 交叉验证（详见 §3.4） |
| `common_text_zh_hans.lua` | 模块:简中数据库内容 | 角色（`text_data_6`）与支援卡（`text_data_75`）简中名，用于归属名交叉验证 |
| `event_pages/chunk_000..009.json` | 9702 个正文事件页（标题形如 `<归属>/<事件名>`，其中 969 页为纯 `<事件名>`） | 每页一个 `{{事件}}` 模板：真实 `story_id`、`事件名`（日文标题）、`中文名`（简中标题）、最多 8 组「选项 + 选项中文 + 效果 + 效果中文」，以及事件类型/关联技能/关联比赛等附加字段 |

**在库中的角色**：国服事件的**权威注册表**——真实 `story_id`、归属关系与简中标题，
并补齐技能简中名（导入器 `umadata/ingest/biliwiki.py`）。

事件详情页则补上**逐选项的文本与效果**：`umadata/ingest/biliwiki_events.py` 把
`{{事件}}` 模板解析进既有的 `event_choice` / `event_reward` / `state_delta`
（**不新增表、不改 DDL**），选项只挂到注册表已展开的 `event` 行上，**不新建事件**。
效果文本按 `<br>` / `<hr>` 拆行，条件标签（`成功时：`、`G1：`、`共通：`、`op以下：` 等，
白名单由 9702 页语料实证得出）把同一选项切成若干结果分支，分支内每个原子写一条
`state_delta`；简中效果文本是入库口径（`server='cn'`），缺失时回退日文并在
`parse_note` 标明，两侧数值不一致时**不互相覆盖**、登记 `data_conflict`（当前 175 处）。

当前 9702 页中 **9671 个 `story_id`** 成功挂载，产出 16828 选项 / 19611 奖励 /
50981 条 delta，`unparsed` 102 条（0.43%，原文全部保留在 `raw_text`）。
未能挂载的 12 页中 8 页缺 `ID`、4 页 `ID` 不在注册表中；17 页的 `ID` 填的是
`short_story_id`，按注册表**一对一**映射后挂载（一对多的别名不猜测），
并在 `event.description` 留痕；15 个 `story_id` 被多页共用，选项只取权威页
（`ID` 直接等于 `story_id` 的一页，其次选项更多者，最后按页名排序保证可复现），
其余页的日文标题作为 `name_entry` 别名保留，并登记
`data_conflict(field='event_pages')`。

**复用条件与风险**：⚠️ **许可证未明示**。本库只提取其中的**游戏数据事实**
（ID、名称、归属关系、逐选项效果数值），不复制 Wiki 的说明性正文，
也不对外二次分发页面内容；逐页记录 `revid` 与抓取时间以便溯源。
`source.license` 如实记为 `unspecified`，判定依据写在 `source.license_notes`。
这些译名能否用于对外分发的正式产物，**建议由用户确认**。

⚠️ **事件详情页与 `模块:` 数据页的合规差别**：`模块:` 页是纯数据表，
而事件详情页抓的是**正文命名空间的 wikitext**，其中含 Wiki 编辑者撰写的说明性文字
（`※` 脚注、「剧本 → NPC」枚举、事件说明等）。因此：

- 这些 wikitext 只作为**私有构建输入**留在 `raw/biligame-wiki/event_pages/`
  （本仓库为私有仓库），**不对外二次分发**；
- 入库时只保留结构化后的效果数值与必要的留档说明：脚注与 NPC 枚举进
  `event_reward.parse_note`，效果原文进 `event_reward.raw_text`，
  页面级附加字段合并进 `event.description`；
- 若后续要对外分发 `UmaData.db`，应先确认 BWIKI 正文内容的授权口径，
  或改为只分发结构化数值、剔除 `raw_text` / `parse_note` 中的说明性原文。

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
| `biligame-wiki` | cn | 17 | 27436 |
| `umasim` | jp | 75 | 6159 |
| `uma-android-automation` | global | 7 | 4472 |
| `umaai-master` | cn | 19 | 2944 |
| `umaai-uaf` | cn | 19 | 2593 |
| `umaai-larc` | cn | 19 | 2417 |
| `umamusume-auto-trainer` | cn | 19 | 362 |

（数字随构建重算，权威值见 `coverage_stat` 中 `provenance.by_source.*`。）

## 3. 仍未取得的内容

以下缺口已登记到 `data_gap`，**未用任何猜测数据填充**。

### 3.1 国服事件的逐选项效果数值（原 P0，本轮已补齐主体）

**这也是「为什么 bwiki 拿不到事件效果」的答案**：`模块:事件数据库` 导出的
`single_mode_story_data` 只有 `story_id` / `short_story_id` / 四类归属 ID 共六个字段，
**没有任何效果字段**；`模块:事件查询` 是 Wiki 前端代码，也只用到「归属类型」与「标题」。
国服的逐选项效果根本不在数据模块里，而是写在**正文命名空间**的事件详情页
（每页一个 `{{事件}}` 模板）中——只抓 `模块:` 页自然拿不到效果。

本轮已按 §2.4 的新通道抓取并解析入库：17376 行国服事件中 **9843 行已有
`event_choice` / `event_reward` / `state_delta`**，该 P0 缺口已消除。
剩余部分降级为两条**按库重算**的缺口（数字随每次构建更新，见 `data_gap`）：

- **P1「国服事件详情页覆盖不全」**：注册表 17376 行中 7533 行没有对应详情页。
  详情页按「正文页引用 `模块:事件查询`」枚举，Wiki 只为其中一部分 `story_id`
  建了页面；这属上游覆盖问题，不做臆造补齐。
- **P2「国服事件效果未能全部结构化」**：19611 条国服奖励中 102 条 `unparsed`、
  364 条 `partial`，原文保留在 `raw_text`，多为没有数值的散文式效果
  （「团队综合评级上升」「无法参加比赛」）与上游标注「調査中」的条目。
  另有 1234 条 delta 记为 `field='unknown'`（如「之前训练对应属性+10」），
  `DELTA_FIELDS` 无对应字段，**保留原文与数值、不臆造映射**。

### 3.2 跨服事件对齐（P0，国服侧的桥已建成）

**能否把不同服务器的事件关联起来**：国服 ↔ 日服**已经能**，国服 ↔ 国际服**还不能**。

- **已建成的桥**：事件详情页同时给出 `ID`（真实 `story_id`）、`事件名`（日文标题）
  与 `中文名`（简中标题）。日文标题写入 `name_entry(entity_type='event', lang='ja')`，
  简中标题由 `模块:事件简中数据库内容` 写进 `event.title`，因此同一 `story_id`
  下并存两种语言的标题（当前 9686 条日文标题，其中 7654 个 `story_id`
  同时有简中标题）。日服源（umasim）以「类别 + 日文角色名」索引事件，
  可经这座桥与国服 `story_id` 对照。
- **仍然缺失的一侧**：`steve1316/uma-android-automation` 以「归属名 + 英文标题」
  索引事件，**不含任何游戏内 ID**；英文标题与日文/简中标题之间不存在可靠的
  一对一对照，故**未建立 `event` 级跨服 `id_mapping`**，也不做臆测匹配。
  `id_mapping` 中的 16916 条 event 映射是「国服 `story_id` → `cn_id`」的稳定键登记，
  不是跨服对照表。

补齐路径：上游抓取器扩展出国际服 `story_id`，或官方/人工三语标题对照表。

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
  不用日文或英文标题顶替（P2）。详情页的 `中文名` 字段绝大多数为空
  （9702 页只写出 128 条简中标题名），且仅在注册表没给标题时才补写，
  **绝不覆盖既有简中标题**。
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
- `raw_file` — 175 个原始文件的 `rel_path`、`sha256`、`bytes`、探测到的 `encoding`
- `row_provenance` — 46383 行数据级溯源：`(table_name, row_key, source_key)` 为主键，
  附 `raw_file_id`、`raw_locator`（如 `umasim/data/chara.txt#L354`）、`server`、
  `cross_validated`
- `scripts/validate_db.py` — 每次校验都重算 `raw/` 全部文件的 sha256 并与库内比对，
  当前 **175/175 一致**，可及时发现上游快照漂移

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

数据级交叉验证标记：`row_provenance.cross_validated=1` 共 **9215 / 46383 行（19.87%）**。
占比下降是**分母扩大**导致的：本轮新增的 8831 行溯源来自国服事件详情页写入的标题桥
（`name_entry(entity_type='event')`），上一轮新增的 23077 行来自国服 Wiki 事件注册表
与国际服事件——这些都是单源独有数据，没有可对比的第二来源，属**无法交叉验证**
而非未验证；原有 14475 行的交叉验证标记与结论完全未变。

# UmaData — 国服《闪耀！优俊少女》统一基础数据库

UmaEngine 的数据底座：把 7 个公开数据源（日服 umasim、国服 UmaAi 三分支、国服
UmamusumeAutoTrainer、国服 Bilibili Wiki、国际服 uma-android-automation）清洗、去重、
交叉验证后，汇入单一 SQLite 库 `UmaData.db`，并把事件奖励统一转换为
结构化 **State Delta**，供 UmaAi 适配器与 Monte Carlo Search 决策引擎直接消费。

- 只依赖 **Python 标准库**（`sqlite3` / `json` / `hashlib` / `re` / `zipfile`），无第三方依赖。
- 构建**可重复执行**：同一份 `raw/` 两次构建，逐表内容指纹完全一致（有测试守护）。
- 每条数据都带溯源：来源、原始 ID、服务器、数据版本、获取时间、原始记录位置、是否交叉验证。
- 未知字段、未知概率、数据冲突**一律保留并登记**，不猜测、不编造。

## 交付清单

| 交付物 | 位置 |
| --- | --- |
| 统一 SQLite 数据库 | `UmaData.db`（43 表 / 4 视图 / 13 索引） |
| 原始数据与来源清单 | `raw/`（175 个文件）、`raw/_manifest.json`、`source` 表 |
| 采集脚本 | `scripts/fetch_sources.py` |
| 导入/构建脚本 | `scripts/build_db.py` |
| 校验脚本 | `scripts/validate_db.py` |
| 报告脚本 | `scripts/report.py` |
| 测试入口 | `scripts/run_tests.py` |
| 数据库 Schema | `umadata/schema.py`、`docs/SCHEMA.md` |
| Python 查询接口 | `umadata/query.py`（`UmaDataClient`） |
| 接入示例（可运行） | `examples/integration_demo.py` |
| 国服 Wiki 导入器（事件注册表 + 简中名） | `umadata/ingest/biliwiki.py` |
| 国际服事件导入器（选项 + 奖励 + 英文名） | `umadata/ingest/uaa.py` |
| 单元测试 | `tests/`（389 个用例） |
| 数据覆盖率报告 | `reports/SUMMARY.md`、`reports/COVERAGE.md` |
| 冲突与缺失报告 | `reports/CONFLICTS_AND_GAPS.md` |
| 版本差异报告 | `reports/VERSION_DIFF.md` |
| 数据源与许可证审计 | `reports/SOURCES.md`、`docs/SOURCES.md` |
| 字段语义与口径 | `docs/DATA_DICTIONARY.md` |
| UmaEngine 接入说明 | `docs/INTEGRATION.md` |

## 目录结构

```
UmaData/
├── UmaData.db               # 交付数据库
├── raw/                     # 原始数据（只读，含 sha256 清单）
│   ├── _manifest.json
│   ├── UmaAi-master/  UmaAi-LArc/  UmaAi-UAF/     # 国服模拟器数据
│   ├── umasim/                                    # 日服模拟器数据
│   ├── UmamusumeAutoTrainer/                      # 国服自动化脚本数据
│   ├── biligame-wiki/modules/                     # 国服 Wiki Lua 数据模块（8 个）
│   └── uma-android-automation/src/data/           # 国际服事件/技能 JSON（7 个）
├── umadata/                 # Python 包
│   ├── paths.py db.py textutil.py schema.py stats.py query.py
│   └── ingest/              # 各数据源导入器
│       ├── provenance.py cppconst.py umasim.py umaai.py uat.py
│       ├── events.py        # Kotlin 事件效果 → State Delta 解析器
│       ├── biliwiki.py      # 国服 Wiki Lua 模块 → 事件注册表 + 简中名
│       ├── uaa.py           # 国际服英文事件文本 → 选项 + State Delta 解析器
│       └── crossval.py      # 交叉验证、ID 映射、缺口登记
├── scripts/                 # 可重复执行的入口脚本
├── tests/                   # 单元测试（含精简解释器的 unittest 兼容层）
├── examples/                # 接入示例（只读演示 UmaDataClient 用法）
├── reports/                 # 5 份报告（md + json 双格式）
└── docs/                    # SOURCES / SCHEMA / DATA_DICTIONARY / INTEGRATION
```

## 环境要求

- **Python 3.10+，仅标准库**。已在 CPython 3.11.9 与 DaVinci ResolvePython
  （3.14.4 精简发行版，标准库**不含 `unittest`**）下验证通过。
- 精简解释器由仓库自带的兼容层 `tests/_unittest_shim.py` 支撑，
  `tests/_bootstrap.py` 按需装载：完整 CPython 可直接
  `python -m unittest discover -s tests`（兼容层不加载）；精简解释器请用
  `python scripts\run_tests.py`。
- PowerShell 控制台默认 GBK，执行任何命令前先设
  `$env:PYTHONIOENCODING='utf-8'; [Console]::OutputEncoding=[Text.Encoding]::UTF8`，
  否则中文输出乱码。
- 联网采集时 `github.com` / `raw.githubusercontent.com` 可能需要 HTTP 代理
  （`fetch_sources.py` 走 `urllib`，尊重标准的 `HTTPS_PROXY` 环境变量）；
  `wiki.biligame.com` 可直连。离线源始终从本机快照读取，不联网。

## 快速开始

```powershell
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

# 1) 采集原始数据（默认 local 后端，无需联网）
#    离线源从本机快照 E:\UmaEngine\references\snapshots 抽取（只读）；
#    两个联网源（国服 Wiki / 国际服 JSON）复用 raw/ 下已缓存的文件。
python scripts\fetch_sources.py

# 1b) 联网刷新两个在线源（GitHub 系需代理时先设 HTTPS_PROXY）
#     需要既有 raw\_manifest.json；离线源沿用清单，不会被清空。
python scripts\fetch_sources.py --refresh-online

# 1c) 联网刷新国服 Wiki 事件详情页（9702 个正文页；可单独执行）
#     加 --event-pages-limit N 可先小批量试抓
python scripts\fetch_sources.py --refresh-event-pages

# 2) 构建数据库（整库重建，可安全重复执行，约 38s）
python scripts\build_db.py --json reports\_build_report.json

# 3) 生成 5 份报告
python scripts\report.py --out reports

# 4) 校验（含 175 个原始文件 sha256 复核）
python scripts\validate_db.py --json reports\_validate_report.json

# 5) 运行单元测试（389 个用例，约 5 分钟；含一次临时库全量构建）
python scripts\run_tests.py -v
```

查询示例：

```python
from umadata.query import UmaDataClient

with UmaDataClient("UmaData.db") as cl:
    print(cl.summary()["entities"])       # 一页式规模概览
    print(cl.bilingual("support_card", 30042))
    # {'zh-CN': '[Head-on fight！]青竹回忆', 'ja': '[Head-on fight！]バンブーメモリー', 'en': None}

    for delta in cl.event_deltas("umasim-friend_outing:都留岐涼花:1"):
        print(delta["field"], delta["op"], delta["value_num"], delta["target"])
    # hp add 20 None / max_hp add 4 None / motivation add 1 None
    # relation add 5 都留岐涼花 / outing_step set 2 都留岐涼花

    print(len(cl.list_support_cards(card_type="friend")))   # 21 张友人卡
    print(cl.get_scenario("larc")["total_turn"])            # 67
    print(cl.resolve_id("support_card", cn_id=30042))       # 跨服 ID 映射
```

接口清单、State Delta 语义与 UmaAi 字段映射见 `docs/INTEGRATION.md`；
可直接运行 `examples/integration_demo.py` 查看完整示例输出。

## 数据规模总览

以 `reports/SUMMARY.md` 为权威来源，当前构建结果：

| 指标 | 数值 |
| --- | --- |
| 马娘（角色本体 `uma`） | 146 |
| 马娘（育成卡变体 `uma_variant`） | 276（国服来源 198 / 日服来源 78） |
| 支援卡（`support_card`） | 568（国服来源 434 / 日服来源 134，`card_type` 已回填 568/568） |
| 事件（`event`） | 21340（国服 Wiki 17376 / 国际服 3829 / 日服 umasim 129 / 自动化策略 6） |
| 事件选项（`event_choice`） | 24179（国服 Wiki 16828 / 国际服 7160 / 日服 185 / 自动化策略 6） |
| 事件奖励（`event_reward`） | 27968（structured 25470 / partial 2377 / unparsed 121） |
| 结构化 State Delta（`state_delta`） | 74977 |
| 奖励结构化率 / 无法解析占比 | 91.07% / **0.43%** |
| 事件奖励按来源 | 国服 Wiki 详情页 19611 / 国际服 8148 / 日服 umasim 203 / UAT 6 |
| 国服事件跨服标题桥（`name_entry`） | 9686 条日文标题，其中 7654 个 `story_id` 同时有简中标题 |
| LArc / UAF 剧本奖励结构化率 | 87.5% / 100%（两剧本均已无 `unparsed` 奖励） |
| 技能（`skill`） | 2194（简中名 1229 / 英文名 643） |
| 赛事（`race`）/ 赛道（`course`） | 376 / 137 |
| 育成目标（`uma_goal`） | 1615 |
| 简中名称覆盖率（含上游未翻译 / 仅真实简中） | 63.80% / 55.22% |
| 跨服 ID 映射（`id_mapping`） | 19234 条，其中**事件 16916 条**（国服真实 `story_id`） |
| 跨源冲突（`data_conflict`） | 766（error 0 / warn 54 / info 712） |
| 已知缺口（`data_gap`） | 15（P0 1 / P1 8 / P2 6） |
| 溯源行数 / 已交叉验证 | 46383 / 9215（19.87%） |

剧本覆盖率（详见 `reports/COVERAGE.md`）：

| 剧本 | 来源 | 总回合 | 育成卡变体 | 变体覆盖率 | 支援卡 | 卡覆盖率 | 剧本事件 | 机制常量 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `larc`（凯旋门） | `umaai-larc` | 67 | 159 | 57.61% | 362 | 63.73% | 20 | 23 |
| `uaf`（UAF） | `umaai-uaf` | 78 | 171 | 61.96% | 387 | 68.13% | 18 | 18 |
| `mecha`（大师） | `umaai-master` | 78 | 198 | 71.74% | 434 | 76.41% | 0 | 16 |

## 本轮交叉验证得到的关键结论

均已落库并有测试守护，详见 `reports/VERSION_DIFF.md`：

- **支援卡类型枚举**：UmaAi `SupportCard.h:19` 注释把 5/6 写反。经 422 张两服共用卡的
  日服类型列多数投票 + 简中卡名前缀（`[友]` / `[团]`）双重印证，实际为
  **5=friend（友人）、6=group（团队）**，已回填全部 568 张卡，冲突以 `error` 级留档。
- **干劲效果与初始羁绊的中日差异**：差值域为 `{0, +15}`。仅**部分** SR/SSR 卡出现 +15
  （42 张卡、705 个字段实例），其余实例与**全部 R 卡**两服完全一致；对确有差异的卡，
  差值恒为 +15 且在同一张卡的全部上限解放档（0~4）上一致。国服三个分支之间完全自洽。
- **`hint_level` 是编码语义差，不是数据错误**：国服 UmaAi 存「绝对提示等级」，
  日服 umasim 存「提示等级加成量」。2110 个可比实例中，恒差 1 共 1540、
  双方均为 0 共 570、无法解释 0。
- **`rarity` 量纲**：`support_card.rarity == card_id // 10000` 在全部 568 张卡上成立
  （0 例外），即 1=R、2=SR、3=SSR，中日两源口径一致。
- **赛事名部分未翻译**：上游 `race.csv` 有 195/362 条仍是日文原文。因此本库给出两个
  覆盖率口径，`cn_native_coverage`（44.41%）才是可用的「真实简中覆盖率」，
  含未翻译口径为 96.28%。
- **五维与成长率完全一致**：`uma_variant_status`、`uma_growth` 各 528 组中日对比，
  匹配 528/528，零不一致。
- **技能 SP 价格存在跨服版本差**：国际服 `skills.json` 的 `cost` 与库内
  `skill.sp_cost`（日服/国服口径）逐条比对，643 个共有技能中 430 个一致、
  **213 个不一致**（其中 136 条恰为 2 倍关系，其余为不同档位，说明是版本差
  而非量纲差）。全部以 `info` 级留档，`skill.sp_cost` **不被覆盖**。
- **国服简中译名存在两套写法**：BWIKI `text_data_75`（支援卡）与 `text_data_6`（角色）
  与既有国服源（UmaAi / UmamusumeAutoTrainer）写法不同的共 **323 条**
  （支援卡 300 + 角色 23），例如 `[特雷森学园]特别周` vs `[根]特别周`、
  `目白莱恩` vs `目白赖恩`。两套写法都写进 `name_entry`（按 `source_key` 区分），
  查询层仍按 `CN_SOURCE_ORDER` 优先返回既有国服源，BWIKI 写法可经 `names()` 取得。

## 本轮补齐的三项能力

1. **角色及支援卡事件数据库**：`event` 从 135 条增至 **21340** 条。
   - 国服侧 `umadata/ingest/biliwiki.py`：解析 Wiki 的 `模块:事件数据库` /
     `模块:事件数据库2` 注册表（17376 行「事件 × 归属」），按上游 `模块:事件查询`
     的优先级判定归属（`card_chara_id → card_id → support_card_id →`
     `support_chara_id → 通用`），并从 `模块:事件简中数据库内容` 回填
     **11495 条简中标题**。
   - 国际服侧 `umadata/ingest/uaa.py`：解析 `characters.json` / `supports.json` /
     `scenarios.json`，把英文事件文本切分为选项分支——3829 事件 / 7160 选项 /
     8148 奖励 / 23060 条 State Delta，**`unparsed` 为 0**；含事件链
     （`chain_uid` + `chain_index`）与 `or (~N%)` 随机分支概率。
   - 国服详情页侧 `umadata/ingest/biliwiki_events.py`：`模块:事件数据库` 只有
     `single_mode_story_data` 归属注册表、**没有任何效果字段**（`模块:事件查询`
     是 Wiki 前端代码，也只用归属与标题），国服的逐选项效果实际写在**正文命名空间**
     的事件详情页里。新增抓取通道按 `embeddedin` 枚举出 9702 个详情页，解析
     `{{事件}}` 模板得到 **16828 选项 / 19611 奖励 / 50981 条 State Delta**
     （`unparsed` 102 条 = 0.43%，原文全部保留在 `raw_text`），挂到既有 `event`
     行上——17376 行国服事件中 **9843 行**现已带选项与效果，
     **未新增表、未改 DDL、未新建事件行**。效果文本按 `<br>` / `<hr>` 拆行，
     条件标签（`成功时：` / `G1：` / `共通：` / `op以下：` 等白名单）切成结果分支；
     简中效果文本是入库口径，缺失时回退日文并在 `parse_note` 标明，
     两侧数值不一致时不互相覆盖、登记 `data_conflict`（175 处）。
   - 同时建立**跨服事件桥**：详情页的 `事件名`（日文）与 `中文名`（简中）写入
     `name_entry(entity_type='event')`，与注册表写进 `event.title` 的简中标题
     构成 `story_id ↔ 日文标题 ↔ 简中标题` 对照（9686 条日文标题，其中
     7654 个 `story_id` 同时有简中标题）。这是目前唯一可靠的一座桥；
     国际服上游不含任何游戏内 ID，故国服 ↔ 国际服仍无法对齐（保留为唯一一条 P0）。
2. **国服技能简中名称**：`name_entry` 新增 1229 条 `skill` 的 `lang='zh-CN'`
   （覆盖率 56.02%，其中经字形判定为真实简中的 1124 条），另新增 643 条国际服
   英文名（`lang='en'`）。上游未翻译的部分**不做机器翻译填充**，缺口已登记。
3. **事件奖励及稳定 ID 映射**：`id_mapping` 新增 **16916** 条 `entity_type='event'`
   （`cn_id` = 国服真实 `story_id`，`method='bwiki_story_id'`，`confidence='high'`，
   在 Python 侧按 `story_id` 显式去重——SQLite 的 UNIQUE 对 NULL 不生效），
   以及 1229 条 `skill` 映射（`identical_game_id`，两服及以上同 ID 才写入，
   `note` 列留证据源）。

Schema 与 `UmaDataClient` API **未发生任何变化**；新增数据全部落在既有表内。

## 已知缺口（不编造，已登记 `data_gap`）

15 条缺口全部落库，展开见 `reports/CONFLICTS_AND_GAPS.md`。要点：

- **P0（1 条）**：**跨服事件对齐**——国际服事件以「归属名 + 英文标题」索引，
  与国服 `story_id` 之间没有共享键，不做臆测匹配。国服侧的桥已建成
  （`story_id ↔ 日文标题 ↔ 简中标题`）；原「国服事件缺逐选项效果数值」这条 P0
  已由事件详情页补齐后消除，残留部分降级为下面两条按库重算的缺口。
- **P1（8 条）**：国服事件详情页覆盖不全（注册表 17376 行中 7533 行没有对应详情页，
  属上游未建页）；技能简中名仍有 965/2194 未覆盖；国服 Wiki 有 60 个技能 ID 在库内
  没有对应 `skill` 行；国际服支援卡事件缺 `card_id`；支援卡 1~50 级逐等级效果；
  技能提示折扣与前置树；赛事真实游戏 ID；赛事简中译名不完整。
- **P2（6 条）**：国服事件效果未能全部结构化（19611 条中 102 条 `unparsed`、
  364 条 `partial`，原文保留在 `raw_text`；另有 1054 条 delta 记 `field='unknown'`，
  如「之前训练对应属性+10」，`DELTA_FIELDS` 无对应字段故不臆造映射）；
  国际服有 54 个技能 ID 未入库；国际服剧本（URA Finale / Unity Cup /
  Trackblazer）未映射到 `scenario_key`（仅 `Grand Live` ↔ `grand_live` 已映射）；
  国服事件简中标题仍有 5881/17376 行缺失；跨服版本映射；部分剧本随机概率。

任务书此前「未取得」的两个来源本轮**已联网补齐**：
`steve1316/uma-android-automation`（GPL-3.0，国际服事件与技能英文名）与
国服 Bilibili Wiki（8 个 Lua 数据模块 + 9702 个正文事件详情页）。
合规说明见 `docs/SOURCES.md` §2.4，其中含「事件详情页 wikitext 只作私有构建输入、
不对外二次分发」的专门声明。

## 文档索引

- `docs/SOURCES.md` — 7 个数据源的审计、许可证与复用条件（含 BWIKI / GPL-3.0 合规说明）
- `docs/SCHEMA.md` — 43 张表 + 4 个视图的分组说明与设计约定
- `docs/DATA_DICTIONARY.md` — 关键列语义、枚举取值、跨服口径结论
- `docs/INTEGRATION.md` — UmaEngine / UmaAi 适配器接入方式
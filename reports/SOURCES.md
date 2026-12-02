# 原始数据与来源清单

- 生成时间：2026-12-02 21:51:14 +0800
- 数据源 7 个，原始文件 176 个，合计 26.22 MiB
- 原始文件完整保存在 `raw/`，与清洗后的数据库分离；清单同时存于 `raw/_manifest.json`（可由 `scripts/fetch_sources.py` 重建）。
- 每个文件的 `sha256` 在 `scripts/validate_db.py` 中会重新计算比对，确保原始数据未漂移。

## 数据源总览

| source_key | 名称 | 类型 | 服务器 | 上游 | 分支 | commit | 数据版本 | 许可证 | 文件数 |
|---|---|---|---|---|---|---|---|---|---|
| biligame-wiki | 国服 Bilibili Wiki（赛马娘 WIKI）数据模块 | mediawiki-data | cn | https://wiki.biligame.com/umamusume/ |  |  | revid-159574@2026-11-30 | unspecified | 18 |
| uma-android-automation | uma-android-automation (steve1316) src/data | github-data | global | https://github.com/steve1316/uma-android-automation | master | 7eece8ee0141 | 7eece8ee0141963edd6c67b3ffa9a6f0d28aae8e | GPL-3.0 | 7 |
| umaai-larc | UmaAi (hzyhhzy) LArc 分支 | simulator-data | cn | https://github.com/hzyhhzy/UmaAi | LArc | d69b0c815e7e | d69b0c815e7e9bad503a40f0783ebb24c2f981af | MIT | 19 |
| umaai-master | UmaAi (hzyhhzy) master 分支 | simulator-data | cn | https://github.com/hzyhhzy/UmaAi | master | e855d52e6bf7 | e855d52e6bf7284269df84ab61aca4f687c19b26 | MIT | 19 |
| umaai-uaf | UmaAi (hzyhhzy) UAF 分支 | simulator-data | cn | https://github.com/hzyhhzy/UmaAi | UAF | 5c310ddc3d4a | 5c310ddc3d4acccfdfbc6b94c2e53aa64907b33d | MIT | 19 |
| umamusume-auto-trainer | UmamusumeAutoTrainer (shiokaze) | automation-data | cn | https://github.com/shiokaze/UmamusumeAutoTrainer | dev | 66d69ef73978 | 66d69ef73978b3443e9afff512279d3eeb82c297 | unspecified | 19 |
| umasim | umasim (mee1080) | simulator-data | jp | https://github.com/mee1080/umasim | main | 2ddc3fdb1fe3 | 2ddc3fdb1fe3ef7ad993dda83f49df4b0552e319 | AGPL-3.0-or-later | 75 |

## biligame-wiki

- 名称：国服 Bilibili Wiki（赛马娘 WIKI）数据模块
- 上游：https://wiki.biligame.com/umamusume/
- 分支 / commit：None / `None`
- 服务器归属：cn（国服（简体中文，闪耀！优俊少女））
- 许可证：unspecified
- 许可证备注：BWIKI 未通过 API 暴露 rightsinfo（siteinfo.rightsinfo 返回空）。本库只提取其中的游戏数据事实（ID、名称、归属关系），逐页记录 revid 与抓取时间以便溯源；不复制 Wiki 的说明性正文，也不对外二次分发页面内容。
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：18 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| biligame-wiki/event_pages/chunk_000.json | 877883 | utf-16 | 99fa13b9d02d388d |
| biligame-wiki/event_pages/chunk_001.json | 825760 | utf-8 | b025ca17a3697251 |
| biligame-wiki/event_pages/chunk_002.json | 859271 | utf-16 | 06ec91658216f6d3 |
| biligame-wiki/event_pages/chunk_003.json | 790904 | utf-8 | 528fbe9a6f4dbd66 |
| biligame-wiki/event_pages/chunk_004.json | 834307 | utf-8 | e115a2d7f62af8c4 |
| biligame-wiki/event_pages/chunk_005.json | 857972 | utf-16 | 7d6c45c5559bb151 |
| biligame-wiki/event_pages/chunk_006.json | 846190 | utf-16 | 83e32115dec844ef |
| biligame-wiki/event_pages/chunk_007.json | 855824 | utf-8 | e141741311b73db1 |
| biligame-wiki/event_pages/chunk_008.json | 842099 | utf-16 | 4550a5fa3b73bbc0 |
| biligame-wiki/event_pages/chunk_009.json | 616706 | utf-16 | d3627190c6758f91 |
| biligame-wiki/modules/common_text_zh_hans.lua | 498255 | utf-8 | b884f00167087d89 |
| biligame-wiki/modules/event_db.lua | 1732484 | utf-8 | 1f0d26c3ee3ed4eb |
| biligame-wiki/modules/event_db2.lua | 744624 | utf-8 | e52a1d3ee527c6a2 |
| biligame-wiki/modules/event_query.lua | 1978 | utf-8 | b84229fb7cfdea8d |
| biligame-wiki/modules/event_text_zh_hans.lua | 750461 | utf-8 | 7265f8e3eb1bfdec |
| biligame-wiki/modules/skill_data.lua | 1565953 | utf-8 | 4a5ee811c4ae75c0 |
| biligame-wiki/modules/skill_data2.lua | 1165103 | utf-8 | 37a2ca16fc97b85d |
| biligame-wiki/modules/skill_zh_hans.lua | 1738030 | utf-8 | 5f4bce051693d8ed |

## uma-android-automation

- 名称：uma-android-automation (steve1316) src/data
- 上游：https://github.com/steve1316/uma-android-automation
- 分支 / commit：master / `7eece8ee0141963edd6c67b3ffa9a6f0d28aae8e`
- 服务器归属：global（国际服（Umamusume Pretty Derby））
- 许可证：GPL-3.0
- 许可证备注：GPL-3.0。本库只消费其抓取产出的 JSON 数据文件，未复制、未改写、未分发该仓库的任何代码；上游 LICENSE 原文已完整保留于 raw/ 下。数据为国际服（global）口径，与国服存在版本差，入库时逐条标注 server='global'。
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：7 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| uma-android-automation/LICENSE | 35149 | — | 3972dc9744f6499f |
| uma-android-automation/src/data/README.md | 1439 | utf-8 | a39c2ff58222c848 |
| uma-android-automation/src/data/characters.json | 625053 | utf-8 | 140dce303d4348cf |
| uma-android-automation/src/data/data_version.json | 636 | utf-8 | f1fe50e942ada6d3 |
| uma-android-automation/src/data/scenarios.json | 5081 | utf-8 | c0df59d58d62922c |
| uma-android-automation/src/data/skills.json | 342280 | utf-8 | eaf8d244336cab3d |
| uma-android-automation/src/data/supports.json | 130731 | utf-8 | c88d26e844e6166e |

## umaai-larc

- 名称：UmaAi (hzyhhzy) LArc 分支
- 上游：https://github.com/hzyhhzy/UmaAi
- 分支 / commit：LArc / `d69b0c815e7e9bad503a40f0783ebb24c2f981af`
- 服务器归属：cn（国服（简体中文，闪耀！优俊少女））
- 许可证：MIT
- 许可证备注：—
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：19 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| UmaAi-LArc/ConfigTemplate/testConfig.json | 302 | utf-8 | 4aba5c9e87b647b8 |
| UmaAi-LArc/LICENSE.txt | 1069 | utf-8 | 002c2696d92b5c8c |
| UmaAi-LArc/UmaSimulator/Game/Game.cpp | 52032 | gb18030 | f772134b1c377d8e |
| UmaAi-LArc/UmaSimulator/Game/Game.h | 8890 | gb18030 | 3c68c4de38606025 |
| UmaAi-LArc/UmaSimulator/GameDatabase/GameConfig.cpp | 2592 | utf-8 | 750db607d71a8674 |
| UmaAi-LArc/UmaSimulator/GameDatabase/GameConfig.h | 1296 | gb18030 | 9ac55328f275d844 |
| UmaAi-LArc/UmaSimulator/GameDatabase/GameConstants.cpp | 18134 | gb18030 | a854b73d381a5a8e |
| UmaAi-LArc/UmaSimulator/GameDatabase/GameConstants.h | 2118 | gb18030 | 6ba93f4b765ad967 |
| UmaAi-LArc/UmaSimulator/GameDatabase/GameDatabase.h | 643 | utf-8 | 6b8f90ce04c5c39e |
| UmaAi-LArc/UmaSimulator/GameDatabase/KnownSupportCards.cpp | 20028 | gb18030 | 10dd8c801fdd0960 |
| UmaAi-LArc/UmaSimulator/GameDatabase/KnownUmas.cpp | 2222 | gb18030 | d2dff2a2dd131075 |
| UmaAi-LArc/UmaSimulator/GameDatabase/SkillData.h | 194 | utf-8 | 56e48774e099992d |
| UmaAi-LArc/UmaSimulator/GameDatabase/UmaData.cpp | 0 | utf-8 | e3b0c44298fc1c14 |
| UmaAi-LArc/UmaSimulator/GameDatabase/UmaData.h | 2976 | gb18030 | a5e323e14d01b2c8 |
| UmaAi-LArc/UmaSimulator/SupportCard/CardEffect.cpp | 3239 | gb18030 | 32d40f8c5150bc24 |
| UmaAi-LArc/UmaSimulator/SupportCard/SupportCard.cpp | 3231 | gb18030 | 10debb6304da70d0 |
| UmaAi-LArc/UmaSimulator/SupportCard/SupportCard.h | 2892 | gb18030 | 9b649bddd3a376bd |
| UmaAi-LArc/db/cardDB.json | 1036658 | utf-8 | 3003af35975b3987 |
| UmaAi-LArc/db/umaDB.json | 70441 | utf-8 | 2dd715f0909f42fd |

## umaai-master

- 名称：UmaAi (hzyhhzy) master 分支
- 上游：https://github.com/hzyhhzy/UmaAi
- 分支 / commit：master / `e855d52e6bf7284269df84ab61aca4f687c19b26`
- 服务器归属：cn（国服（简体中文，闪耀！优俊少女））
- 许可证：MIT
- 许可证备注：—
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：19 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| UmaAi-master/LICENSE.txt | 1069 | utf-8 | 002c2696d92b5c8c |
| UmaAi-master/README.md | 9179 | utf-8 | dffbb5ff868530aa |
| UmaAi-master/UmaSimulator/Game/Game.cpp | 55748 | utf-8 | 94077bd7824a3991 |
| UmaAi-master/UmaSimulator/Game/Game.h | 12578 | utf-8 | 60d8674d61f149d7 |
| UmaAi-master/UmaSimulator/GameDatabase/GameConfig.cpp | 3633 | utf-8 | 9db099664300e539 |
| UmaAi-master/UmaSimulator/GameDatabase/GameConfig.h | 1948 | utf-8 | 44c23221b477cce7 |
| UmaAi-master/UmaSimulator/GameDatabase/GameConstants.cpp | 18986 | utf-8 | 16fec1e9d7ecba16 |
| UmaAi-master/UmaSimulator/GameDatabase/GameConstants.h | 3162 | utf-8 | fbbd1531f747d8bf |
| UmaAi-master/UmaSimulator/GameDatabase/GameDatabase.h | 643 | utf-8 | 6b8f90ce04c5c39e |
| UmaAi-master/UmaSimulator/GameDatabase/KnownSupportCards.cpp | 11344 | utf-8 | c0d58dca3e93c35e |
| UmaAi-master/UmaSimulator/GameDatabase/KnownUmas.cpp | 2395 | utf-8 | 8f8bb15ef9991b5a |
| UmaAi-master/UmaSimulator/GameDatabase/SkillData.h | 194 | utf-8 | 56e48774e099992d |
| UmaAi-master/UmaSimulator/GameDatabase/UmaData.cpp | 0 | utf-8 | e3b0c44298fc1c14 |
| UmaAi-master/UmaSimulator/GameDatabase/UmaData.h | 3159 | utf-8 | 74238cb449669a43 |
| UmaAi-master/UmaSimulator/SupportCard/CardEffect.cpp | 3343 | utf-8 | 4708ebd828b68270 |
| UmaAi-master/UmaSimulator/SupportCard/SupportCard.cpp | 3168 | utf-8 | b62cc7372c198511 |
| UmaAi-master/UmaSimulator/SupportCard/SupportCard.h | 3563 | utf-8 | 3acef813031de0af |
| UmaAi-master/db/cardDB.json | 1312504 | utf-8 | e85a937cc6f19361 |
| UmaAi-master/db/umaDB.json | 99877 | utf-8 | 8243e143ac3e82de |

## umaai-uaf

- 名称：UmaAi (hzyhhzy) UAF 分支
- 上游：https://github.com/hzyhhzy/UmaAi
- 分支 / commit：UAF / `5c310ddc3d4acccfdfbc6b94c2e53aa64907b33d`
- 服务器归属：cn（国服（简体中文，闪耀！优俊少女））
- 许可证：MIT
- 许可证备注：—
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：19 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| UmaAi-UAF/ConfigTemplate/testConfig.json | 301 | utf-8 | fdaaa6136ee77970 |
| UmaAi-UAF/LICENSE.txt | 1069 | utf-8 | 002c2696d92b5c8c |
| UmaAi-UAF/UmaSimulator/Game/Game.cpp | 41500 | gb18030 | eadcc64dc3f57582 |
| UmaAi-UAF/UmaSimulator/Game/Game.h | 9060 | gb18030 | 36c4119aecea4507 |
| UmaAi-UAF/UmaSimulator/GameDatabase/GameConfig.cpp | 2916 | utf-8 | 8e24087257915e57 |
| UmaAi-UAF/UmaSimulator/GameDatabase/GameConfig.h | 1557 | gb18030 | be420dc8d7b09a45 |
| UmaAi-UAF/UmaSimulator/GameDatabase/GameConstants.cpp | 18701 | gb18030 | 8c8cea811d977f25 |
| UmaAi-UAF/UmaSimulator/GameDatabase/GameConstants.h | 2213 | gb18030 | 4b0cb23367414af6 |
| UmaAi-UAF/UmaSimulator/GameDatabase/GameDatabase.h | 643 | utf-8 | 6b8f90ce04c5c39e |
| UmaAi-UAF/UmaSimulator/GameDatabase/KnownSupportCards.cpp | 10345 | gb18030 | 191a1a60f6ad813b |
| UmaAi-UAF/UmaSimulator/GameDatabase/KnownUmas.cpp | 2222 | gb18030 | d2dff2a2dd131075 |
| UmaAi-UAF/UmaSimulator/GameDatabase/SkillData.h | 194 | utf-8 | 56e48774e099992d |
| UmaAi-UAF/UmaSimulator/GameDatabase/UmaData.cpp | 0 | utf-8 | e3b0c44298fc1c14 |
| UmaAi-UAF/UmaSimulator/GameDatabase/UmaData.h | 2976 | gb18030 | a5e323e14d01b2c8 |
| UmaAi-UAF/UmaSimulator/SupportCard/CardEffect.cpp | 3239 | gb18030 | 32d40f8c5150bc24 |
| UmaAi-UAF/UmaSimulator/SupportCard/SupportCard.cpp | 2845 | gb18030 | ec0a386c82c456c8 |
| UmaAi-UAF/UmaSimulator/SupportCard/SupportCard.h | 2907 | gb18030 | cbf8d25a817faad6 |
| UmaAi-UAF/db/cardDB.json | 1111232 | utf-8 | 08607cb04820823b |
| UmaAi-UAF/db/umaDB.json | 86456 | utf-8 | 840431d49d8bbd14 |

## umamusume-auto-trainer

- 名称：UmamusumeAutoTrainer (shiokaze)
- 上游：https://github.com/shiokaze/UmamusumeAutoTrainer
- 分支 / commit：dev / `66d69ef73978b3443e9afff512279d3eeb82c297`
- 服务器归属：cn（国服（简体中文，闪耀！优俊少女））
- 许可证：unspecified
- 许可证备注：—
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：19 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| UmamusumeAutoTrainer/README.md | 5042 | utf-8 | 28e845244dc98088 |
| UmamusumeAutoTrainer/bot/base/localization.py | 2890 | utf-8 | 3ed4572b2f3d1bc1 |
| UmamusumeAutoTrainer/module/umamusume/asset/__init__.py | 46 | utf-8 | 3da66d086e0c9e47 |
| UmamusumeAutoTrainer/module/umamusume/asset/point.py | 11971 | utf-8 | ff7fa99aa57a4a8c |
| UmamusumeAutoTrainer/module/umamusume/asset/race_data.py | 860 | utf-8 | 8dd662b9f0e7d6f1 |
| UmamusumeAutoTrainer/module/umamusume/asset/template.py | 11805 | utf-8 | 957106be6c458ba2 |
| UmamusumeAutoTrainer/module/umamusume/asset/ui.py | 6574 | utf-8 | ba71c21d451dc689 |
| UmamusumeAutoTrainer/module/umamusume/define.py | 1646 | utf-8 | dfd1a2cfdbb909e9 |
| UmamusumeAutoTrainer/module/umamusume/scenario/__init__.py | 0 | utf-8 | e3b0c44298fc1c14 |
| UmamusumeAutoTrainer/module/umamusume/scenario/aoharuhai_scenario.py | 13032 | utf-8 | c50b16b136412f9f |
| UmamusumeAutoTrainer/module/umamusume/scenario/base_scenario.py | 1044 | utf-8 | 9dc69dc98390d31c |
| UmamusumeAutoTrainer/module/umamusume/scenario/configs.py | 2345 | utf-8 | a524e245f542bbd4 |
| UmamusumeAutoTrainer/module/umamusume/scenario/ura_scenario.py | 6381 | utf-8 | ccc6f9f3fe6875af |
| UmamusumeAutoTrainer/module/umamusume/script/cultivate_task/event/__init__.py | 0 | utf-8 | e3b0c44298fc1c14 |
| UmamusumeAutoTrainer/module/umamusume/script/cultivate_task/event/manifest.py | 1242 | utf-8 | 18431ae2bc789d4b |
| UmamusumeAutoTrainer/module/umamusume/script/cultivate_task/event/scenario_event.py | 2707 | utf-8 | 49ca2651fb8ac16b |
| UmamusumeAutoTrainer/module/umamusume/types.py | 5790 | utf-8 | 2b321fc8f79f2612 |
| UmamusumeAutoTrainer/resource/umamusume/data/race.csv | 27436 | utf-8 | 5fb4a5b3f203a21f |
| UmamusumeAutoTrainer/web/README.md | 632 | utf-8 | 92cfa1dcd371a1c8 |

## umasim

- 名称：umasim (mee1080)
- 上游：https://github.com/mee1080/umasim
- 分支 / commit：main / `2ddc3fdb1fe3ef7ad993dda83f49df4b0552e319`
- 服务器归属：jp（日服（ウマ娘 プリティーダービー））
- 许可证：AGPL-3.0-or-later
- 许可证备注：—
- 获取时间：2026-12-02T13:27:58+0800
- 原始文件：75 个

| rel_path | bytes | encoding | sha256(前16) |
|---|---|---|---|
| umasim/LICENSE | 34523 | — | 8486a10c4393cee1 |
| umasim/Library/UmasimCore/README.md | 846 | utf-8 | 3670d4c8185558b6 |
| umasim/Library/UmasimDesktop/README.md | 546 | utf-8 | eb2b552967ca5713 |
| umasim/Library/UmasimJvm/README.md | 698 | utf-8 | 6298b8ed981928ec |
| umasim/Library/UmasimWeb/README.md | 590 | utf-8 | de82e2eb57ff81b0 |
| umasim/README.md | 240 | utf-8 | d223bc22b0234da6 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/Chara.kt | 2357 | utf-8 | de244ab2bd137ba5 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/CharaLoader.kt | 2056 | utf-8 | 76a66fa80dae834a |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/ExpectedStatus.kt | 4528 | utf-8 | 7208bca1d175defb |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/GoalRace.kt | 836 | utf-8 | 827082d442ed9f24 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/GoalRaceLoader.kt | 2444 | utf-8 | 7aab94d332ea38a4 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/RaceEntry.kt | 1068 | utf-8 | dc8d5a3b35e1b2ab |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/RaceLoader.kt | 1642 | utf-8 | af705a7f540e193d |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/SpecialUniqueCondition.kt | 545 | utf-8 | bdbe2dad06908ce6 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/Status.kt | 5610 | utf-8 | cb8330f29ed5a80c |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/Store.kt | 4185 | utf-8 | 20a1d1d4f6327bed |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/SupportCard.kt | 7090 | utf-8 | b87f8942b91d37e1 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/SupportCardLoader.kt | 5852 | utf-8 | 07d3d986ab4c710b |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/SupportCardSpecialUnique.kt | 10344 | utf-8 | d89111609c502b05 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/TeamMemberData.kt | 944 | utf-8 | 39e086ae7b07cfac |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/TeamMemberLoader.kt | 1980 | utf-8 | df95b64fb5c8bf23 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/TrainingBase.kt | 1082 | utf-8 | 79654a3ef4a254a3 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/TrainingInfo.kt | 841 | utf-8 | 65c9dcd2942290a7 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/common.kt | 6585 | utf-8 | 9945788731aa5596 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/systemData.kt | 1422 | utf-8 | 9e0f991dbe5da639 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/Scenario.kt | 11838 | utf-8 | 4ecf93ef9e730c16 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/ScenarioCalculator.kt | 21383 | utf-8 | 89a56a9b7d03c028 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/larc/LArcCalculator.kt | 9828 | utf-8 | f1f6a494899d55ad |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/larc/LArcScenarioEvents.kt | 12362 | utf-8 | 2306d8851523e859 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/larc/LArcStatus.kt | 9362 | utf-8 | 7f391ef3a9908d75 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/larc/LArcStore.kt | 2561 | utf-8 | 18ca8051f1d65ada |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/legend/LegendCalculator.kt | 15319 | utf-8 | 7cb691b7668a0b65 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/legend/LegendScenarioEvents.kt | 6455 | utf-8 | 10cbe7d924c94384 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/legend/LegendStatus.kt | 10874 | utf-8 | 8efdd95925dd6aad |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/legend/LegendStore.kt | 17492 | utf-8 | 7f2494adab440123 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/uaf/UafAthleticsLevelCalculator.kt | 5852 | utf-8 | 75ef83991d922f67 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/uaf/UafCalculator.kt | 6331 | utf-8 | 4f50819076d14dc5 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/uaf/UafScenarioEvents.kt | 5497 | utf-8 | d9ed8d3957c6f57a |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/uaf/UafStatus.kt | 6339 | utf-8 | 6697aa1208498ad9 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/uaf/UafStore.kt | 6171 | utf-8 | bfbeb32e446a0218 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/simulation2/OutingEvents.kt | 29173 | utf-8 | 5a555fe8518de085 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/simulation2/SimulationEvents.kt | 8437 | utf-8 | 3c193ba725e72857 |
| umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/simulation2/SimulationStateUpdater.kt | 40389 | utf-8 | 1b76d506edbe4175 |
| umasim/data/all_skill_info.txt | 997166 | utf-8 | 423be2f668509b7e |
| umasim/data/aoharu_memo.md | 7500 | utf-8 | cc40d86cb5df66b1 |
| umasim/data/chara.txt | 888646 | utf-16 | a332795e45f9f5dc |
| umasim/data/cook_memo.md | 17662 | utf-8 | d7df05c3803f37a4 |
| umasim/data/dreams_memo.md | 21569 | utf-8 | e195aaca615b43f9 |
| umasim/data/event_track.txt | 82 | utf-8 | 67cd38382acf94e0 |
| umasim/data/goal_race.txt | 57996 | utf-8 | d41b43c552a94a54 |
| umasim/data/grand_live_memo.md | 63387 | utf-8 | 91e261030842309f |
| umasim/data/grand_masters_memo.md | 17325 | utf-8 | 93e1d3e7d37df42b |
| umasim/data/green_factor.md | 16462 | utf-8 | e0390b8a32365aa0 |
| umasim/data/larc_memo.md | 30021 | utf-8 | dcbd476a90ecbe90 |
| umasim/data/mecha_memo.md | 19778 | utf-8 | bf5f1235dd57488c |
| umasim/data/mnt_memo.md | 11684 | utf-8 | b530887e9554de4b |
| umasim/data/mujinto_memo.md | 23115 | utf-8 | 44444f4c9c8cf402 |
| umasim/data/new_skill_info.txt | 8981 | utf-8 | fa91b9c3c309f71c |
| umasim/data/onsen_memo.md | 17078 | utf-8 | e54a73fad1633017 |
| umasim/data/race.txt | 18113 | utf-8 | a1535da227fd4590 |
| umasim/data/ramen_memo.md | 28788 | utf-8 | c46b022c313e8227 |
| umasim/data/run_up_memo.md | 913 | utf-8 | 70000c92e08de590 |
| umasim/data/scenario_memo_template.md | 1092 | utf-8 | 20cdc08d4cedaefb |
| umasim/data/shuntaisai_ai.md | 20725 | utf-8 | 13b9513a58337e16 |
| umasim/data/shuntaisai_memo.md | 28099 | utf-8 | 8d2b8fcf8dd10b72 |
| umasim/data/simulation/list.json | 3222 | utf-8 | 2a0d16c9713ac4b2 |
| umasim/data/skill_data.txt | 1757570 | utf-8 | 1a34554cb4af1a05 |
| umasim/data/skill_popularity.md | 48786 | utf-8 | de6c94954b35205c |
| umasim/data/support_card.txt | 1051209 | utf-8 | 124690092d8347d8 |
| umasim/data/team_member.txt | 55190 | utf-8 | b1a06614a99dc310 |
| umasim/data/training.txt | 609 | utf-8 | 1f970ba3c69e0253 |
| umasim/data/twinkle_legends_memo.md | 42374 | utf-8 | 39c066012a2b0c26 |
| umasim/data/uaf_memo.md | 21427 | utf-8 | 054d7f369cf89c87 |
| umasim/race/src/commonMain/kotlin/io/github/mee1080/umasim/race/data/constants.kt | 11703 | utf-8 | 9960689d437059ae |
| umasim/race/src/commonMain/kotlin/io/github/mee1080/umasim/race/data/rawData.kt | 157610 | utf-8 | 4f87e7c197874163 |

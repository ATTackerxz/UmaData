# 数据冲突与缺失报告

- 生成时间：2026-12-02 02:52:10 +0800
- 冲突 591 条，缺口 14 项
- 原则：保留双方原值，不自动取舍、不臆造；每条冲突都必须给出 `resolution` 说明。

## 1. 冲突汇总

| 严重度 | 条数 |
|---|---|
| info | 537 |
| warn | 54 |

| 实体类型 | 字段 | 严重度 | 条数 |
|---|---|---|---|
| support_card | name_zh_cn(text_data_75) | info | 300 |
| skill | sp_cost | info | 213 |
| support_card_level | motivation | warn | 26 |
| uma | name_zh_cn(text_data_6) | info | 23 |
| support_card_level | initial_relation | warn | 22 |
| support_card | name_zh_cn | warn | 4 |
| enum:support_card_type | card_type_vs_upstream_comment | warn | 2 |
| convention:support_card_hint_level | encoding_semantics | info | 1 |

## 2. 冲突明细

### [WARN] enum:support_card_type / `5` / `card_type_vs_upstream_comment`

- 各方取值：`{"umaai SupportCard.h:19 注释": "group", "国服卡名样例": ["[友]骏川手纲", "[友]桐生院葵", "[友]樫本理子", "[友]㭴本理子"], "证据链A｜日服 umasim 类型列投票（4 张共用卡）": "friend", "证据链B｜国服简中卡名前缀（44 张卡 / 3 个分支，0 例外）": ["friend"]}`
- 取舍说明：已排查：上游注释有误、数据无误，本库采用 friend
- 备注：排查结论：UmaAi SupportCard.h:19 的注释把 5/6 写反（写成「5团队6友人」）。两条互相独立的证据链完全一致——(A) 日服 umasim support_card.txt 类型列投票；(B) 国服 UmaAi 三分支全量卡名简中前缀（[友]→friend、[团]→group），0 例外。且 UmaAi 自身消费该字段的代码不受此注释影响：KnownSupportCards.cpp 把 cardTypeCount[5] 与 [6] 合并计数后统一作用于 pt 词条，Game.cpp:2120 只把 cardType 与训练下标 0-4 比较。故由 error 降级为 warn：属上游注释缺陷，本库取值已确认正确，无残留风险。
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] enum:support_card_type / `6` / `card_type_vs_upstream_comment`

- 各方取值：`{"umaai SupportCard.h:19 注释": "friend", "国服卡名样例": ["[团]聚集于宝座的人们", "[团]团队＜天狼星＞", "[团]作为先祖的引导者们", "[团]留下印记的人们"], "证据链A｜日服 umasim 类型列投票（4 张共用卡）": "group", "证据链B｜国服简中卡名前缀（12 张卡 / 3 个分支，0 例外）": ["group"]}`
- 取舍说明：已排查：上游注释有误、数据无误，本库采用 group
- 备注：排查结论：UmaAi SupportCard.h:19 的注释把 5/6 写反（写成「5团队6友人」）。两条互相独立的证据链完全一致——(A) 日服 umasim support_card.txt 类型列投票；(B) 国服 UmaAi 三分支全量卡名简中前缀（[友]→friend、[团]→group），0 例外。且 UmaAi 自身消费该字段的代码不受此注释影响：KnownSupportCards.cpp 把 cardTypeCount[5] 与 [6] 合并计数后统一作用于 pt 词条，Game.cpp:2120 只把 cardType 与训练下标 0-4 比较。故由 error 降级为 warn：属上游注释缺陷，本库取值已确认正确，无残留风险。
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card / `10060` / `name_zh_cn`

- 各方取值：`{"umaai-larc": ["[友]樫本理子", "[特雷森学园]樫本理子"], "umaai-master": ["[友]㭴本理子", "[特雷森学园]㭴本理子"], "umaai-uaf": ["[友]樫本理子", "[特雷森学园]樫本理子"], "主体写法": ["㭴本理子", "樫本理子"]}`
- 取舍说明：采用 樫本理子（umaai-larc、umaai-uaf 印证）；umaai-master 的写法降级为别名保留
- 备注：国服 UmaAi 分支之间的简中译名异写（分支提交时间不同，非数值差异）；已按多数分支＋日服印证裁决，并同步 name_entry.is_primary；注意本次落败方是最新的 master 分支
- 发现时间：2026-12-02T02:51:26+0800

### [WARN] support_card / `10104` / `name_zh_cn`

- 各方取值：`{"umaai-larc": ["[友]都留岐涼花"], "umaai-master": ["[制作人]都留岐凉花", "[友]都留岐凉花"], "umaai-uaf": ["[制作人]都留岐凉花", "[友]都留岐凉花"], "主体写法": ["都留岐凉花", "都留岐涼花"]}`
- 取舍说明：采用 都留岐凉花（umaai-master、umaai-uaf 印证）；umaai-larc 的写法降级为别名保留
- 备注：国服 UmaAi 分支之间的简中译名异写（分支提交时间不同，非数值差异）；已按多数分支＋日服印证裁决，并同步 name_entry.is_primary
- 发现时间：2026-12-02T02:51:26+0800

### [WARN] support_card / `30036` / `name_zh_cn`

- 各方取值：`{"umaai-larc": ["[友]樫本理子", "[彻底管理主义]樫本理子"], "umaai-master": ["[友]㭴本理子", "[彻底管理主义]㭴本理子"], "umaai-uaf": ["[友]樫本理子", "[彻底管理主义]樫本理子"], "主体写法": ["㭴本理子", "樫本理子"]}`
- 取舍说明：采用 樫本理子（umaai-larc、umaai-uaf 印证）；umaai-master 的写法降级为别名保留
- 备注：国服 UmaAi 分支之间的简中译名异写（分支提交时间不同，非数值差异）；已按多数分支＋日服印证裁决，并同步 name_entry.is_primary；注意本次落败方是最新的 master 分支
- 发现时间：2026-12-02T02:51:26+0800

### [WARN] support_card / `30188` / `name_zh_cn`

- 各方取值：`{"umaai-larc": ["[友]都留岐涼花"], "umaai-master": ["[共同描绘的光芒]都留岐凉花", "[友]都留岐凉花"], "umaai-uaf": ["[共同描绘的光芒]都留岐凉花", "[友]都留岐凉花"], "主体写法": ["都留岐凉花", "都留岐涼花"]}`
- 取舍说明：采用 都留岐凉花（umaai-master、umaai-uaf 印证）；umaai-larc 的写法降级为别名保留
- 备注：国服 UmaAi 分支之间的简中译名异写（分支提交时间不同，非数值差异）；已按多数分支＋日服印证裁决，并同步 name_entry.is_primary
- 发现时间：2026-12-02T02:51:26+0800

### [WARN] support_card_level / `20002` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 37, 37, 37, 38, 38, 38, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 22, 22, 22, 23, 23, 23, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20002` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 47, 47, 47, 50, 50, 50, 52, 52, 52, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 32, 32, 32, 35, 35, 35, 37, 37, 37, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20004` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20010` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20013` / `motivation`

- 各方取值：`{"cn_umaai": [55, 55, 55, 57, 57, 57, 60, 60, 60, 62, 62, 62, 65, 65, 65], "delta": [15], "jp_umasim": [40, 40, 40, 42, 42, 42, 45, 45, 45, 47, 47, 47, 50, 50, 50]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20014` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20015` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 47, 47, 47, 50, 50, 50, 52, 52, 52, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 32, 32, 32, 35, 35, 35, 37, 37, 37, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20016` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 37, 37, 37, 38, 38, 38, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 22, 22, 22, 23, 23, 23, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20019` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20024` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 47, 47, 47, 50, 50, 50, 52, 52, 52, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 32, 32, 32, 35, 35, 35, 37, 37, 37, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20027` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 47, 47, 47, 50, 50, 50, 52, 52, 52, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 32, 32, 32, 35, 35, 35, 37, 37, 37, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20029` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 37, 37, 37, 38, 38, 38, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 22, 22, 22, 23, 23, 23, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20030` / `motivation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 25, 25, 25, 30, 30, 30, 35, 35, 35, 35, 35, 35], "delta": [15], "jp_umasim": [0, 0, 0, 10, 10, 10, 15, 15, 15, 20, 20, 20, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20031` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20034` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 47, 47, 47, 50, 50, 50, 52, 52, 52, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 32, 32, 32, 35, 35, 35, 37, 37, 37, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20035` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20037` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20059` / `initial_relation`

- 各方取值：`{"cn_umaai": [30, 30, 30, 31, 31, 31, 33, 33, 33, 35, 35, 35, 35, 35, 35], "delta": [15], "jp_umasim": [15, 15, 15, 16, 16, 16, 18, 18, 18, 20, 20, 20, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20063` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 25, 25, 25, 30, 30, 30, 35, 35, 35, 35, 35, 35], "delta": [15], "jp_umasim": [0, 0, 0, 10, 10, 10, 15, 15, 15, 20, 20, 20, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20063` / `motivation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20069` / `motivation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 25, 25, 25, 30, 30, 30, 35, 35, 35, 35, 35, 35], "delta": [15], "jp_umasim": [0, 0, 0, 10, 10, 10, 15, 15, 15, 20, 20, 20, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20077` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 25, 25, 30, 30, 35, 35, 35, 35], "delta": [15], "jp_umasim": [0, 0, 10, 10, 15, 15, 20, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 1, 1, 2, 2, 3, 3, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `20078` / `motivation`

- 各方取值：`{"cn_umaai": [55, 57, 60, 62, 65], "delta": [15], "jp_umasim": [40, 42, 45, 47, 50]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 1, 2, 3, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=2；涉及来源=['umaai-master']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30002` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 48, 48, 48, 51, 51, 51, 55, 55, 55, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 33, 33, 33, 36, 36, 36, 40, 40, 40, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30004` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 38, 38, 38, 40, 40, 40, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 23, 23, 23, 25, 25, 25, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30006` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 38, 38, 38, 40, 40, 40, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 23, 23, 23, 25, 25, 25, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30006` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 48, 48, 48, 51, 51, 51, 55, 55, 55, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 33, 33, 33, 36, 36, 36, 40, 40, 40, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30008` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 48, 48, 48, 51, 51, 51, 55, 55, 55, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 33, 33, 33, 36, 36, 36, 40, 40, 40, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30010` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30013` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 38, 38, 38, 40, 40, 40, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 23, 23, 23, 25, 25, 25, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30013` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30015` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 38, 38, 38, 40, 40, 40, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 23, 23, 23, 25, 25, 25, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30018` / `initial_relation`

- 各方取值：`{"cn_umaai": [40, 40, 40, 42, 42, 42, 45, 45, 45, 47, 47, 47, 50, 50, 50], "delta": [15], "jp_umasim": [25, 25, 25, 27, 27, 27, 30, 30, 30, 32, 32, 32, 35, 35, 35]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30018` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30026` / `motivation`

- 各方取值：`{"cn_umaai": [55, 55, 55, 60, 60, 60, 65, 65, 65, 70, 70, 70, 75, 75, 75], "delta": [15], "jp_umasim": [40, 40, 40, 45, 45, 45, 50, 50, 50, 55, 55, 55, 60, 60, 60]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30029` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 38, 38, 38, 40, 40, 40, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 23, 23, 23, 25, 25, 25, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30029` / `motivation`

- 各方取值：`{"cn_umaai": [45, 45, 45, 48, 48, 48, 51, 51, 51, 55, 55, 55, 55, 55, 55], "delta": [15], "jp_umasim": [30, 30, 30, 33, 33, 33, 36, 36, 36, 40, 40, 40, 40, 40, 40]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30033` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 37, 37, 37, 40, 40, 40, 42, 42, 42, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 22, 22, 22, 25, 25, 25, 27, 27, 27, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30040` / `motivation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 30, 30, 30, 45, 45, 45], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 15, 15, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30046` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30061` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 25, 25, 25, 35, 35, 35], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 10, 10, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30064` / `initial_relation`

- 各方取值：`{"cn_umaai": [30, 30, 30, 31, 31, 31, 33, 33, 33, 35, 35, 35, 35, 35, 35], "delta": [15], "jp_umasim": [15, 15, 15, 16, 16, 16, 18, 18, 18, 20, 20, 20, 20, 20, 20]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30068` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30070` / `initial_relation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 36, 36, 36, 38, 38, 38, 40, 40, 40, 40, 40, 40], "delta": [15], "jp_umasim": [20, 20, 20, 21, 21, 21, 23, 23, 23, 25, 25, 25, 25, 25, 25]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30071` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30072` / `initial_relation`

- 各方取值：`{"cn_umaai": [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15], "delta": [15], "jp_umasim": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30078` / `motivation`

- 各方取值：`{"cn_umaai": [35, 35, 35, 38, 38, 38, 41, 41, 41, 45, 45, 45, 45, 45, 45], "delta": [15], "jp_umasim": [20, 20, 20, 23, 23, 23, 26, 26, 26, 30, 30, 30, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [WARN] support_card_level / `30105` / `initial_relation`

- 各方取值：`{"cn_umaai": [40, 40, 40, 41, 41, 41, 42, 42, 42, 43, 43, 43, 45, 45, 45], "delta": [15], "jp_umasim": [25, 25, 25, 26, 26, 26, 27, 27, 27, 28, 28, 28, 30, 30, 30]}`
- 取舍说明：保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证
- 备注：上限解放档 [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] 全部不一致，差值恒定=[15]；卡稀有度 rarity=3；涉及来源=['umaai-larc', 'umaai-master', 'umaai-uaf']
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] convention:support_card_hint_level / `hint_level` / `encoding_semantics`

- 各方取值：`{"国服 UmaAi": "绝对提示等级", "日服 umasim": "提示等级加成量"}`
- 取舍说明：不做等值比对；查询层需按各自语义解释该列
- 备注：国服 UmaAi 的 hint_level 存『绝对提示等级』，日服 umasim 的 hintLevel 存『提示等级加成量』；加成 >0 时两者恒差 1，双方均为 0 表示该卡无提示能力。字段语义不同，不可直接比等，也不构成数据错误。 实测 2110 对：恒差 1 共 1540，相等（均为 0）共 570，其他 0。
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200011` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200014` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200021` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200031` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200041` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200051` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200061` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200064` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200071` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200081` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200091` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200101` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200111` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200121` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200131` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200141` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200151` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200154` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200161` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200171` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200174` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200181` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200184` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200191` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200194` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200201` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200211` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200221` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200231` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200241` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200251` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200261` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200271` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200281` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200291` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200301` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200331` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200341` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200351` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200361` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200371` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200381` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200431` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 280}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200441` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200451` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200461` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200471` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200481` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200491` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 300}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200501` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200511` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200531` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200541` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200551` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200561` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200571` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200581` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200591` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200601` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200611` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200621` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200631` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200641` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200651` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200671` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200681` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200691` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200701` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200711` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200721` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200731` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200741` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200751` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200761` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200951` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200961` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200963` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200971` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200981` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `200991` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201001` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 280}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201031` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201041` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201043` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201051` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201061` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201071` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201081` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201101` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201103` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201111` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201113` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201131` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 280}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201141` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201171` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201173` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201181` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 210}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201191` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201201` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201211` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201221` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201241` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201251` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201253` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 420}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201261` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 220}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201271` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201281` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201291` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201311` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201321` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201331` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201341` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201351` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201361` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201381` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201383` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 420}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201391` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201393` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 420}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201401` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201411` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201421` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201451` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201453` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 420}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201461` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 270}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201481` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201491` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201521` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201531` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201541` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201551` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201561` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 220}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201592` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201602` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 280}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201612` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 280}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201652` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201662` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201671` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201681` / `sp_cost`

- 各方取值：`{"uma-android-automation": 140, "umasim/umaai": 280}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201691` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201701` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `201901` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202001` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 380}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202011` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202021` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202031` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202041` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202071` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202081` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202091` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202101` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202111` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202121` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202131` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202151` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202171` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202191` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202201` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202211` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202221` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202231` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202241` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202251` / `sp_cost`

- 各方取值：`{"uma-android-automation": 90, "umasim/umaai": 160}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202261` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202271` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202281` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202291` / `sp_cost`

- 各方取值：`{"uma-android-automation": 150, "umasim/umaai": 300}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202301` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202311` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202321` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202331` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202341` / `sp_cost`

- 各方取值：`{"uma-android-automation": 130, "umasim/umaai": 330}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202342` / `sp_cost`

- 各方取值：`{"uma-android-automation": 110, "umasim/umaai": 200}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202371` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202381` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202391` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202401` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202411` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202421` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202431` / `sp_cost`

- 各方取值：`{"uma-android-automation": 170, "umasim/umaai": 340}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202441` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202451` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202461` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202471` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202481` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202491` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202501` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202521` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202531` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202541` / `sp_cost`

- 各方取值：`{"uma-android-automation": 190, "umasim/umaai": 380}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202551` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202561` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202581` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202591` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202601` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202621` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202641` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202651` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202661` / `sp_cost`

- 各方取值：`{"uma-android-automation": 180, "umasim/umaai": 360}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202671` / `sp_cost`

- 各方取值：`{"uma-android-automation": 160, "umasim/umaai": 320}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202681` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202691` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `202701` / `sp_cost`

- 各方取值：`{"uma-android-automation": 120, "umasim/umaai": 240}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210011` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210021` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210031` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210041` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210051` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210061` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210071` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210081` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210261` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210271` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] skill / `210281` / `sp_cost`

- 各方取值：`{"uma-android-automation": 200, "umasim/umaai": 400}`
- 取舍说明：两者都保留：skill.sp_cost 沿用既有日服/国服口径，国际服价格可经 data_conflict 查证
- 备注：技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10001` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]特别周", "umaai/uat": "[根]特别周"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10005` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]小栗帽", "umaai/uat": "[力]小栗帽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10007` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]伏特加", "umaai/uat": "[力]伏特加"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10009` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]草上飞", "umaai/uat": "[根]草上飞"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10011` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]神鹰", "umaai/uat": "[力]神鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10013` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]鲁道夫象征", "umaai/uat": "[智]鲁道夫象征"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10016` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]胜利奖券", "umaai/uat": "[根]胜利奖券"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10017` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]黄金城", "umaai/uat": "[特雷森学园]黄金城市"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10020` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]春乌菈菈", "umaai/uat": "[根]春丽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10021` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]骏川手纲", "umaai/uat": "[友]骏川手纲"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10022` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]桐生院葵", "umaai/uat": "[友]桐生院葵"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10023` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]大和赤骥", "umaai/uat": "[智]大和赤骥"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10024` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]菱亚马逊", "umaai/uat": "[力]菱亚马逊"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10025` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]气槽", "umaai/uat": "[根]气槽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10026` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]爱丽数码", "umaai/uat": "[力]爱丽数码"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10028` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]美妙姿势", "umaai/uat": "[智]美妙姿势"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10029` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]琵琶晨光", "umaai/uat": "[力]琵琶晨光"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10030` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]重炮", "umaai/uat": "[特雷森学园]摩耶重炮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10032` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]美浦波旁", "umaai/uat": "[力]美浦波旁"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10033` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]目白莱恩", "umaai/uat": "[力]目白赖恩"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10034` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]雪之美人", "umaai/uat": "[根]雪之美人"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10035` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]艾尼风神", "umaai/uat": "[根]艾尼斯风神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10036` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]爱丽速子", "umaai/uat": "[智]爱丽速子"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10037` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]空中神宫", "umaai/uat": "[智]空中神宫"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10039` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]醒目飞鹰", "umaai/uat": "[力]醒目飞鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10043` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]美丽周日", "umaai/uat": "[智]美丽周日"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10044` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]待兼福来", "umaai/uat": "[智]待兼福来"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10045` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]名将怒涛", "umaai/uat": "[根]名将怒涛"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10046` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]目白多伯", "umaai/uat": "[智]目白多伯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10047` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]优秀素质", "umaai/uat": "[根]优秀素质"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10048` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]帝王光辉", "umaai/uat": "[特雷森学园]圣王光环"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10049` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]富士奇石", "umaai/uat": "[智]富士奇石"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10052` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]大拓太阳神", "umaai/uat": "[力]大拓太阳神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10053` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]生野狄杜斯", "umaai/uat": "[智]生野狄杜斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10054` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]目白善信", "umaai/uat": "[根]目白善信"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10057` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]待兼唐怀瑟", "umaai/uat": "[根]待兼诗歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10058` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]八重无敌", "umaai/uat": "[力]八重无敌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10060` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]㭴本理子", "umaai/uat": "[友]㭴本理子"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10061` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]采珠", "umaai/uat": "[根]采珠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10064` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]菱曙", "umaai/uat": "[根]菱曙"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10065` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]青竹回忆", "umaai/uat": "[力]青竹回忆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10068` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]稻荷一", "umaai/uat": "[力]稻荷一"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10069` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]目白雅丹", "umaai/uat": "[智]目白阿尔丹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10070` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]岛川乔丹", "umaai/uat": "[特雷森学园]东瀛佐敦"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10071` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]天狼星象征", "umaai/uat": "[根]天狼星象征"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10073` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]真机伶", "umaai/uat": "[智]真机伶"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10074` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[针灸师]安心泽刺刺美", "umaai/uat": "[友]安心泽刺刺美"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10075` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]爱慕织姬", "umaai/uat": "[力]爱慕织姬"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10078` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]千明代表", "umaai/uat": "[智]千明代表"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10079` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]第一红宝", "umaai/uat": "[力]第一红宝石"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10080` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]喜嘉奇迹", "umaai/uat": "[根]凯斯奇迹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10081` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]鹤丸强志", "umaai/uat": "[根]鹤丸刚志"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10082` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]克里斯象征", "umaai/uat": "[特雷森学园]吉兆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10083` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[活动制作人]明亮光晕", "umaai/uat": "[友]轻柔致意"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10084` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]谷水琴蕾", "umaai/uat": "[力]谷野美酒"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10086` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]山人西风", "umaai/uat": "[根]也文摄辉"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10087` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]阿斯顿真弓", "umaai/uat": "[特雷森学园]真弓快车"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10088` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]目白拉莫娜", "umaai/uat": "[智]目白高峰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10089` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]森林宝袋", "umaai/uat": "[特雷森学园]森林宝穴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10090` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]北幸樽前", "umaai/uat": "[特雷森学园]北港火山"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10091` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]葛城荣主", "umaai/uat": "[特雷森学园]葛城王牌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10092` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]小林历奇", "umaai/uat": "[根]小林历奇"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10093` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]奇锐骏", "umaai/uat": "[力]奇锐骏"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10094` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[URA员工]佐岳鸣", "umaai/uat": "[URA职员]佐岳五月"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10095` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]跳舞城", "umaai/uat": "[根]跳舞城"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10097` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]极峰", "umaai/uat": "[根]极峰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10099` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]维普露斯", "umaai/uat": "[根]强击"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10100` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]莱斯莱斯", "umaai/uat": "[力]莱斯莱斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10101` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]鸣声雷动", "umaai/uat": "[特雷森学园]大鸣大放"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10102` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]北方飞翔", "umaai/uat": "[智]北方飞翔"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `10103` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[特雷森学园]黄金巨匠", "umaai/uat": "[根]黄金巨匠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20002` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[努力不会背叛自己！]大和赤骥", "umaai/uat": "[努力是不会背叛的！]大和赤骥"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20003` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[立于顶峰！]菱亚马逊", "umaai/uat": "[力]菱亚马逊"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20004` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[运筹帷幄副会长]气槽", "umaai/uat": "[副会长的一刺]气槽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20005` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[数码充电中+]爱丽数码", "umaai/uat": "[力]爱丽数码"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20006` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[验证，开始]琵琶晨光", "umaai/uat": "[力]琵琶晨光"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20007` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[可爱＋可爱等于？]重炮", "umaai/uat": "[可爱+可爱等于～？]摩耶重炮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20008` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[雨中独奏，我的独创]曼城茶座", "umaai/uat": "[耐]曼城茶座"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20009` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[充分锻炼的下肢]美浦波旁", "umaai/uat": "[力]美浦波旁"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20010` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[努力训练，积极回应！]目白莱恩", "umaai/uat": "[力]目白赖恩"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20011` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[城市少女入门♯]雪之美人", "umaai/uat": "[城市女孩入门♯]雪之美人"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20012` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[有关生物体A的实验研究]爱丽速子", "umaai/uat": "[关于生物A的实验研究]爱丽速子"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20013` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[0500，准时准点]荣进闪耀", "umaai/uat": "[速]荣进闪耀"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20014` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[心情起伏]成田大进", "umaai/uat": "[起伏的心情]成田大进"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20016` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[运气的走向]待兼福来", "umaai/uat": "[智]待兼福来"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20017` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[与幸福背靠背]名将怒涛", "umaai/uat": "[与幸福背对背]名将怒涛"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20019` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[这只是水滴啦……]优秀素质", "umaai/uat": "[……只是水滴而已]优秀素质"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20020` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[一流计划]帝王光辉", "umaai/uat": "[一流计划]圣王光环"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20021` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[并肩同行！]桐生院葵", "umaai/uat": "[共走同一条路！]桐生院葵"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20022` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[这就是咱们的烤鱿鱼！]玉藻十字", "umaai/uat": "[根]玉藻十字"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20023` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[见习魔女与漫漫长夜]东商变革", "umaai/uat": "[见习魔女和漫漫长夜]东商变革"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20024` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[派对人派对夜！]大拓太阳神", "umaai/uat": "[力]大拓太阳神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20025` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[热身运动决不可懈怠]生野狄杜斯", "umaai/uat": "[准备运动不可懈怠]生野狄杜斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20026` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[天真无邪]优秀素质", "umaai/uat": "[智]优秀素质"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20027` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[这是送给你的]西野花", "umaai/uat": "[力]西野花"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20028` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[推荐你读这本书！]荒漠英雄", "umaai/uat": "[耐]荒漠英雄"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20029` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[世界的珍珠，其名为]采珠", "umaai/uat": "[世界之珍珠，其名为]采珠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20030` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[给努力的你！]艾尼风神", "umaai/uat": "[智]艾尼斯风神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20032` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[泥泞中微笑前行]稻荷一", "umaai/uat": "[力]稻荷一"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20033` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[满身泥泞的伙伴]神鹰", "umaai/uat": "[尘土满身的Compañero]神鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20034` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[强风拂心]目白雅丹", "umaai/uat": "[呼啸于那颗心]目白阿尔丹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20035` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[nail on Turf]岛川乔丹", "umaai/uat": "[nail on Turf]东瀛佐敦"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20038` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[毫不动摇的一等星]天狼星象征", "umaai/uat": "[根]天狼星象征"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20039` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[啰嗦的监督员]伏特加", "umaai/uat": "[吵死人的监督者]伏特加"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20040` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[心跳加速的放松运动]目白莱恩", "umaai/uat": "[心跳加速的降温]目白赖恩"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20041` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[目标是一等星]爱慕织姬", "umaai/uat": "[以一等星为目标]爱慕织姬"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20042` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[响彻吧！模范式问候！]樱花进王", "umaai/uat": "[力]樱花进王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20043` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[一天结束之时]特别周", "umaai/uat": "[一天结束的时候]特别周"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20044` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[温馨♪可爱的回忆]真机伶", "umaai/uat": "[怦然心动的记忆♪]真机伶"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20045` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[极限？！优俊♡偶像]醒目飞鹰", "umaai/uat": "[勉勉强强！？UMA♡DOL]醒目飞鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20046` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[淘气魔女修行中]东商变革", "umaai/uat": "[智]东商变革"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20047` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Step！Smile！Wink！]东海帝王", "umaai/uat": "[Step! Smile! Wink!]东海帝王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20048` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[我真的很喜欢吃饭]小栗帽", "umaai/uat": "[我爱干饭]小栗帽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20049` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[金色志向]黄金城", "umaai/uat": "[以金色为目标]黄金城市"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20050` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[悠悠哉哉，顺其自然]青云天空", "umaai/uat": "[慢慢悠悠，顺其自然]青云天空"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20051` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[The 3rd MIRACLE]喜嘉奇迹", "umaai/uat": "[The 3rd MIRACLE]凯斯奇迹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20052` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[“加油加油，强志！”]鹤丸强志", "umaai/uat": "[『加油加油，刚志！』]鹤丸刚志"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20053` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[班长，快停下！]成田路", "umaai/uat": "[力]成田路"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20054` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[伟大的抓拍]好歌剧", "umaai/uat": "[伟大的摄影]好歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20055` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[附件，要热一下吗？]阿斯顿真弓", "umaai/uat": "[这段音频，还需附言吗？]真弓快车"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20056` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[DEAD·END【休想过去】]森林宝袋", "umaai/uat": "[速]森林宝穴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20057` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[柔顺飘逸]目白多伯", "umaai/uat": "[根]目白多伯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20058` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[放学后的莞尔一笑]鲁道夫象征", "umaai/uat": "[放学后，你展露笑颜]鲁道夫象征"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20059` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[啊，何等美妙的甘甜]爱丽速子", "umaai/uat": "[力]爱丽速子"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20060` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[享用甜～甜的游泳圈吧]菱曙", "umaai/uat": "[力]菱曙"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20061` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[小金船特制招牌菜]黄金船", "umaai/uat": "[小金船印拿手料理]黄金船"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20062` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[超有型！兜风喽♪]丸善斯基", "umaai/uat": "[智]丸善斯基"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20063` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[另一角度看骤雨]无声铃鹿", "umaai/uat": "[从暮雨的那边望去]无声铃鹿"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20064` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[幸运之神起得早]小林历奇", "umaai/uat": "[幸运之神会早起]小林历奇"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20065` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[佳茗回味无穷]草上飞", "umaai/uat": "[力]草上飞"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20066` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[助人大将与小小魔女]北部玄驹", "umaai/uat": "[助人大将与小魔女]北部玄驹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20068` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[最特别的金牌]优秀素质", "umaai/uat": "[最珍贵的奖牌]优秀素质"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20069` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[恶蛛退散？！]待兼唐怀瑟", "umaai/uat": "[恶灵退散！？]待兼诗歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20070` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[长女很辛苦？]极峰", "umaai/uat": "[做大姐好难？]极峰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20071` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[“最强”是可以打造的！]莱斯莱斯", "umaai/uat": "[『最强』可以做到！]莱斯莱斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20072` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[擦亮加拉尔号角吧]谷水琴蕾", "umaai/uat": "[擦亮加拉尔号角吧]谷野美酒"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20073` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Time flies]岛川乔丹", "umaai/uat": "[Time flies]东瀛佐敦"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `20074` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[应守护那纯真眼眸]八重无敌", "umaai/uat": "[理应守护的纯真双眼]八重无敌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30001` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[献上全国第一的演出]特别周", "umaai/uat": "[在日本第一的舞台]特别周"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30002` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[在耀眼景色的前方]无声铃鹿", "umaai/uat": "[速]无声铃鹿"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30003` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[有梦想就要大声说出来！]东海帝王", "umaai/uat": "[梦想就是要展示的！]东海帝王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30005` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[伏特加之路]伏特加", "umaai/uat": "[力]伏特加"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30006` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[万紫千红中一枝独秀]草上飞", "umaai/uat": "[千紫万红中一凛]草上飞"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30007` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[热情的冠军！]神鹰", "umaai/uat": "[力]神鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30008` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[期待已久的计谋]青云天空", "umaai/uat": "[期望已久的大谋略]青云天空"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30009` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[划破天空的闪电少女！]玉藻十字", "umaai/uat": "[撕裂天空的闪电娘！]玉藻十字"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30010` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[全身心的感谢]美妙姿势", "umaai/uat": "[智]美妙姿势"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30011` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[飞奔吧，闪耀吧]艾尼风神", "umaai/uat": "[根]艾尼斯风神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30012` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[B·N·Winner！]胜利奖券", "umaai/uat": "[根]胜利奖券"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30013` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[冲向前方7厘米之外]空中神宫", "umaai/uat": "[到7厘米的前方去]空中神宫"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30014` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Run（my）way]黄金城", "umaai/uat": "[Run(my)way]黄金城市"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30015` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[好快！好吃！好快！]樱花进王", "umaai/uat": "[快点！好吃！快点！]樱花进王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30016` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[一颗安心糖]超级溪流", "umaai/uat": "[一粒的安宁]超级溪流"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30017` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[这就是我的优俊偶像之道☆]醒目飞鹰", "umaai/uat": "[力]醒目飞鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30018` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[哪怕还不能独当一面]西野花", "umaai/uat": "[即使还是很小的花蕾]西野花"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30019` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[乌菈菈～的休息日]春乌菈菈", "umaai/uat": "[乌拉拉～样的休息日]春丽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30020` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[必杀技！双胡萝卜拳！]微光飞驹", "umaai/uat": "[必杀！W胡萝卜拳！]微光飞驹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30021` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[欢迎来到特雷森学园！]骏川手纲", "umaai/uat": "[友]骏川手纲"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30022` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[身为“王牌”]目白麦昆", "umaai/uat": "[作为『王牌』]目白麦昆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30023` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[“幸福”漫天飞舞的时刻]米浴", "umaai/uat": "[『幸福』飞舞之时] 米浴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30024` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[“要受人喜爱啊”]小栗帽", "umaai/uat": "[『要得到爱哟』]小栗帽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30025` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[夕阳是憧憬之色]特别周", "umaai/uat": "[晚霞是令人向往的颜色]特别周"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30026` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[涡轮引擎马力全开！]双涡轮", "umaai/uat": "[涡轮发动机全开宣言！]双涡轮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30027` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[尽管笑我傻吧]目白善信", "umaai/uat": "[和傻瓜一起笑]目白善信"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30028` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[身后迫近的热浪是动力]北部玄驹", "umaai/uat": "[在热量逼近的推动下]北部玄驹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30029` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[超越那前方的背影]里见光钻", "umaai/uat": "[耐]里见光钻"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30030` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Just keep going.]待兼唐怀瑟", "umaai/uat": "[Just keep going.]待兼诗歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30031` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[由故乡直达的助威！]雪之美人", "umaai/uat": "[智]雪之美人"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30032` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[心中的烈火无法抑制]八重无敌", "umaai/uat": "[力]八重无敌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30033` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[梦想真的可以实现！]胜利奖券", "umaai/uat": "[力]胜利奖券"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30034` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[幸福就在转角后]米浴", "umaai/uat": "[力]米浴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30036` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[彻底管理主义]㭴本理子", "umaai/uat": "[友]㭴本理子"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30037` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[绝对皇帝]鲁道夫象征", "umaai/uat": "[根]鲁道夫象征"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30038` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[樱花盛开之时]樱花千代王", "umaai/uat": "[正是樱花盛开时]樱花千代王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30039` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[身为新娘！]川上公主", "umaai/uat": "[作为新娘！！]川上公主"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30040` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[请品尝第一口！]菱曙", "umaai/uat": "[根]菱曙"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30041` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[心与心愿]目白多伯", "umaai/uat": "[思念，祈愿]目白多伯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30045` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[独享冰凉？]东商变革", "umaai/uat": "[冰冷的独占？]东商变革"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30046` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[全力嬉闹！]胜利奖券", "umaai/uat": "[全力！Tantrum！]胜利奖券"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30047` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Trifle☆Vacation]大和赤骥", "umaai/uat": "[TRIFLE☆VACATION]大和赤骥"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30048` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[爽快！决胜一击！]目白莱恩", "umaai/uat": "[根]目白赖恩"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30052` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[from the GROUND UP]明亮光晕", "umaai/uat": "[from the GROUND UP]轻柔致意"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30053` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[坏蛋，举起手来！]大树快车", "umaai/uat": "[Hands up, crook!]大树快车"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30054` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[即使满身泥土，也要追逐梦想]优秀素质", "umaai/uat": "[智]优秀素质"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30055` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[明天全国都会染红吧♪]青云天空", "umaai/uat": "[明天全国都会是红色吧♪]青云天空"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30056` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[起舞今宵]帝王光辉", "umaai/uat": "[今宵，起舞于圆舞曲吧]圣王光环"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30057` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[优俊王传说·登上最强宝座]黄金船", "umaai/uat": "[速]黄金船"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30058` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[两束高贵之光]东海帝王", "umaai/uat": "[两道崇高之光]东海帝王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30059` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[祝福宛如赋格]美浦波旁", "umaai/uat": "[祝福即为赋格]美浦波旁"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30060` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[新星齐聚]双涡轮", "umaai/uat": "[根]双涡轮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30063` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[内心双脚皆温暖]生野狄杜斯", "umaai/uat": "[心和脚边同样温暖]生野狄杜斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30064` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[大闹万圣夜！]玉藻十字", "umaai/uat": "[上吧万圣之夜！]玉藻十字"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30066` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[幽灵小姐与万圣节的魔法]美浦波旁", "umaai/uat": "[幽灵小姐与万圣魔法]美浦波旁"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30067` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[尊尚敬爱]聚于王座之人", "umaai/uat": "[团]聚集于宝座的人们"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30068` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[可爱的你，美丽的你]真机伶", "umaai/uat": "[可爱的你，华丽的你]真机伶"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30069` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[鸣箭嗤天]成田白仁", "umaai/uat": "[嗤笑于天的箭矢]成田白仁"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30070` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[点亮初宵的奉纳舞]雪之美人", "umaai/uat": "[根]雪之美人"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30071` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[舞动吧·躁动吧·狂欢吧！]大拓太阳神", "umaai/uat": "[力]大拓太阳神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30072` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[队形：PARTY]重炮", "umaai/uat": "[编队：PARTY]摩耶重炮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30073` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[倔强的集市]成田大进", "umaai/uat": "[固执的圣诞集市]成田大进"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30074` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[冰晶之日]美丽周日", "umaai/uat": "[力]美丽周日"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30075` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[独奏·螺旋卡农]曼城茶座", "umaai/uat": "[耐]曼城茶座"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30076` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[追寻未曾见过的景色]无声铃鹿", "umaai/uat": "[追寻未曾见过的风景]无声铃鹿"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30077` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[夜有黎明，天有祥星]爱慕织姬", "umaai/uat": "[力]爱慕织姬"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30078` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[萍水相逢即是福♪]待兼福来", "umaai/uat": "[相逢就会幸福♪]待兼福来"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30079` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[想要飞奔而出的心情]名将怒涛", "umaai/uat": "[想飞奔出去的心情]名将怒涛"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30080` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[要不赶紧扎一针？]安心泽刺刺美", "umaai/uat": "[友]安心泽刺刺美"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30081` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[共谱明日的回忆]＜天狼星＞队", "umaai/uat": "[团]团队＜天狼星＞"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30082` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[饱含心意的纸杯蛋糕]西野花", "umaai/uat": "[在小小的杯蛋糕中盛满思念]西野花"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30083` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[极快！最快！花之风暴！]樱花进王", "umaai/uat": "[根]樱花进王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30084` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[In my way]岛川乔丹", "umaai/uat": "[In my way]东瀛佐敦"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30085` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[“存在”于此的幸福]爱丽数码", "umaai/uat": "[力]爱丽数码"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30086` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[粉色背影]成田路", "umaai/uat": "[桃色音爆]成田路"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30087` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[一小步·又·一小步]目白光明", "umaai/uat": "[耐]目白光明"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30088` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[SPECIAL DREAMERS！！]里见光钻", "umaai/uat": "[SPECIAL DREAMERS!!]里见光钻"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30089` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[让世界更加☆marvelous]美丽周日", "umaai/uat": "[世界上更多的☆Marvelous]美丽周日"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30092` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[mag！c number]空中神宫", "umaai/uat": "[mag!c number]空中神宫"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30094` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[收下这份鼓励吧！]青竹回忆", "umaai/uat": "[传达吧，这份思念！]青竹回忆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30095` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[那声加油改变了世界]采珠", "umaai/uat": "[速]采珠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30096` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[加油加油☆公主！]川上公主", "umaai/uat": "[力]川上公主"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30098` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[乌菈菈的热情之歌♪]春乌菈菈", "umaai/uat": "[力]春丽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30099` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[可爱的金兰之交们]生野狄杜斯", "umaai/uat": "[珍爱之至契若金兰]生野狄杜斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30102` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[光芒四射地奔跑吧∞]神鹰", "umaai/uat": "[根]神鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30103` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[待兼唐☆大冒险]待兼唐怀瑟", "umaai/uat": "[智]待兼诗歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30104` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[《蔷薇辉石与梦之石》]荒漠英雄", "umaai/uat": "[『蔷薇辉石与梦之石』]荒漠英雄"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30105` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[和我们一起，实现梦想吧！]特别周", "umaai/uat": "[我们一起，去抓住梦想吧！]特别周"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30106` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[奔向理想的熏风]气槽", "umaai/uat": "[力]气槽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30107` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[小感伤预警♪]丸善斯基", "umaai/uat": "[感伤预警♪]丸善斯基"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30108` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[听凭骰运]中山庆典", "umaai/uat": "[委身于骰子]中山庆典"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30109` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[心怀超赞，终绽樱华]樱花千代王", "umaai/uat": "[有超赞心情的话心灵就能盛开]樱花千代王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30111` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[帝王！王！王！！！]东海帝王", "umaai/uat": "[智]东海帝王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30112` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[TT Ignition！]双涡轮", "umaai/uat": "[TT Ignition!]双涡轮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30113` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[乌托邦设计师]琵琶晨光", "umaai/uat": "[耐]琵琶晨光"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30114` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[啊，华丽一族]第一红宝", "umaai/uat": "[力]第一红宝石"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30115` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[月下小恶魔♪]目白善信", "umaai/uat": "[月下的小恶魔♪]目白善信"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30116` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[太阳小天使♪]大拓太阳神", "umaai/uat": "[日下的小天使♪]大拓太阳神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30117` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[出来吧！恐怖的魔王军]新光风", "umaai/uat": "[出击！恐怖的魔王军]新光风"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30118` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[A Win Foreshadowed]克里斯象征", "umaai/uat": "[A Win Foreshadowed]吉兆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30119` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[夜风中飞舞的祈愿之花]目白雅丹", "umaai/uat": "[舞于夜风的祈愿之花]目白阿尔丹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30120` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[燃至天际的祈祷之火]八重无敌", "umaai/uat": "[根]八重无敌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30124` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Are you merry？]气槽", "umaai/uat": "[Are you merry?]气槽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30125` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[从现在开始Don't stop！]樱花桂冠", "umaai/uat": "[从这里开始Don't stop!]樱花桂冠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30126` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[化为那无人知晓的风]山人西风", "umaai/uat": "[根]也文摄辉"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30127` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[平安喜乐寄于板羽球中]特别周", "umaai/uat": "[击羽祈福画墨驱魔]特别周"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30128` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[难以捉摸的绝世佳人]东商变革", "umaai/uat": "[任性的美丽]东商变革"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30129` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[源远流长冬夏青青]草上飞", "umaai/uat": "[力]草上飞"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30130` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[To you]喜嘉奇迹", "umaai/uat": "[To you]凯斯奇迹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30131` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Marvelous☆巧克力盛宴]美丽周日", "umaai/uat": "[Marvelous☆巧克力SHOW]美丽周日"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30132` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[变身！侍者形态！]微光飞驹", "umaai/uat": "[力]微光飞驹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30133` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[让笑容绽放的黑巧]菱曙", "umaai/uat": "[智]菱曙"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30134` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[璨烂]目白拉莫娜", "umaai/uat": "[智]目白高峰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30135` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[高举熊熊燃烧的灯火]葛城荣主", "umaai/uat": "[揭竿而起，让灯火熊熊燃烧]葛城王牌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30136` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Unyielding resolve]克里斯象征", "umaai/uat": "[Unyielding resolve]吉兆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30137` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[迈向永恒的荣光]引领众人的始祖", "umaai/uat": "[向着永无止境的荣光]作为先祖的引导者们"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30138` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[此刻请不要闭眼]优秀素质", "umaai/uat": "[力]优秀素质"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30139` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[夜风掳心]目白麦昆", "umaai/uat": "[心，随晚风远行]目白麦昆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30140` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[比翼的华尔兹]东海帝王", "umaai/uat": "[比翼华尔兹]东海帝王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30141` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[任务“为内心补充营养”]美浦波旁", "umaai/uat": "[Mission『心灵的营养补给』]美浦波旁"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30142` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[此刻，樱花烂漫]樱花桂冠", "umaai/uat": "[刻下，樱花烂漫]樱花桂冠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30143` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[终抵之处的风景]生野狄杜斯", "umaai/uat": "[力]生野狄杜斯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30145` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[优俊少女们的欢乐日常]谷水琴蕾", "umaai/uat": "[Welcome to Umayuru]谷野美酒"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30146` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[奔跑吧，奔跑吧，奔跑吧！！]小栗帽", "umaai/uat": "[智]小栗帽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30147` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[The frontier]森林宝袋", "umaai/uat": "[The frontier]森林宝穴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30149` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[与你定制的宝贵回忆]阿斯顿真弓", "umaai/uat": "[智]真弓快车"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30150` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[点燃心火！！]伏特加", "umaai/uat": "[耐]伏特加"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30151` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[Chill chill night*]重炮", "umaai/uat": "[Chill chill night*]摩耶重炮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30152` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[All'alba vincerò！]好歌剧", "umaai/uat": "[All'alba vincerò!]好歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30153` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[暖月]黄金城", "umaai/uat": "[根]黄金城市"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30154` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[宛如海鸥]目白善信", "umaai/uat": "[如海鸥一般]目白善信"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30155` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[#夏天 #全新的我]大拓太阳神", "umaai/uat": "[#夏 #崭新的自我]大拓太阳神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30156` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[坚持一生的奇迹]奇锐骏", "umaai/uat": "[力]奇锐骏"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30157` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[与你共赏的泡沫]曼城茶座", "umaai/uat": "[与你共见的泡沫]曼城茶座"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30158` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[在这火热的夏天飞奔吧！]森林宝袋", "umaai/uat": "[根]森林宝穴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30160` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[黎明将至]佐岳鸣", "umaai/uat": "[友]佐岳五月"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30161` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[志向远大，展翅高飞]神鹰", "umaai/uat": "[宏愿振翅]神鹰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30163` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[绽放于赛场的堇花]中山庆典", "umaai/uat": "[傲放于赌场的堇色兰]中山庆典"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30164` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[犹如烈炎，心怀斗志]菱亚马逊", "umaai/uat": "[力]菱亚马逊"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30165` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[福尔图娜的喝彩]谷水琴蕾", "umaai/uat": "[福尔图娜的喝彩]谷野美酒"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30166` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[高歌一曲YO-HO！]跳舞城", "umaai/uat": "[根]跳舞城"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30168` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[乘风破浪梦想远行]黄金船", "umaai/uat": "[乘风破浪]黄金船"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30169` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[上天馈赠的微笑]鹤丸强志", "umaai/uat": "[力]鹤丸刚志"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30170` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[我的舞蹈轮回不息]帝王光辉", "umaai/uat": "[吾之舞，巡回往复]圣王光环"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30171` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[啊啊，好开心，好开心啊！]春乌菈菈", "umaai/uat": "[力]春丽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30172` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[打飞出去吧——？！]目白麦昆", "umaai/uat": "[打飞它吧！Desuwa！？]目白麦昆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30174` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[圣夜，为了有所改变]目白多伯", "umaai/uat": "[在圣夜，为了改变]目白多伯"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30175` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[融化寒冬的炽火]目白拉莫娜", "umaai/uat": "[力]目白高峰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30176` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[精心挑选，饱含心意]目白莱恩", "umaai/uat": "[左挑右选，融入心意]目白赖恩"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30177` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[畅快满足的胜利微笑]维普露斯", "umaai/uat": "[得意的胜利笑容]强击"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30178` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[血脉初现]鸣声雷动", "umaai/uat": "[血脉的初现]大鸣大放"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30179` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[百花之愿铭记于心]里见光钻", "umaai/uat": "[智]里见光钻"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30180` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[今后也将延续！]不断缔造传奇的人们", "umaai/uat": "[今后也会！]留下印记的人们"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30181` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[齐唱万众之歌]双涡轮", "umaai/uat": "[大家一起唱]双涡轮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30182` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[衣锦还乡的雪白双翼]北幸樽前", "umaai/uat": "[白鸟振翅归来]北港火山"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30183` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[两抹小小的微笑]胜利奖券", "umaai/uat": "[力]胜利奖券"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30184` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[感谢感谢！樱吹雪！！]樱花进王", "umaai/uat": "[感谢感谢！樱花吹雪！！]樱花进王"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30185` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[冲吧，时尚达人！]北方飞翔", "umaai/uat": "[智]北方飞翔"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30187` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[唯有君临]黄金巨匠", "umaai/uat": "[唯吾，称霸。]黄金巨匠"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30188` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[共创闪耀时刻]都留岐凉花", "umaai/uat": "[共同描绘的光芒]都留岐凉花"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30189` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[属于两人的欢快舞步]北部玄驹", "umaai/uat": "[根]北部玄驹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] support_card / `30190` / `name_zh_cn(text_data_75)`

- 各方取值：`{"biligame-wiki": "[充满激情的双人舞]鸣声雷动", "umaai/uat": "[激情的皮茨卡]大鸣大放"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：支援卡简中名：BWIKI text_data_75 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1024` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "重炮", "umaai/uat": "摩耶重炮"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1027` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "目白莱恩", "umaai/uat": "目白赖恩"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1031` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "艾尼风神", "umaai/uat": "艾尼斯风神"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1040` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "黄金城", "umaai/uat": "黄金城市"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1048` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "岛川乔丹", "umaai/uat": "东瀛佐敦"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1052` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "春乌菈菈", "umaai/uat": "春丽"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1061` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "帝王光辉", "umaai/uat": "圣王光环"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1062` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "待兼唐怀瑟", "umaai/uat": "待兼诗歌剧"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1071` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "目白雅丹", "umaai/uat": "目白阿尔丹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1078` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "山人西风", "umaai/uat": "也文摄辉"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1083` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "克里斯象征", "umaai/uat": "吉兆"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1084` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "谷水琴蕾", "umaai/uat": "谷野美酒"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1085` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "第一红宝", "umaai/uat": "第一红宝石"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1086` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "目白拉莫娜", "umaai/uat": "目白高峰"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1087` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "阿斯顿真弓", "umaai/uat": "真弓快车"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1091` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "维普露斯", "umaai/uat": "强击"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1093` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "喜嘉奇迹", "umaai/uat": "凯斯奇迹"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1094` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "森林宝袋", "umaai/uat": "森林宝穴"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1099` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "北幸樽前", "umaai/uat": "北港火山"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1104` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "葛城荣主", "umaai/uat": "葛城王牌"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1106` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "菱奇宝", "umaai/uat": "菱钻奇宝"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1108` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "鸣声雷动", "umaai/uat": "大鸣大放"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

### [INFO] uma / `1110` / `name_zh_cn(text_data_6)`

- 各方取值：`{"biligame-wiki": "西萨里奥", "umaai/uat": "西沙里奥"}`
- 取舍说明：两者都保留：name_entry 中按 source_key 区分，查询层依 CN_SOURCE_ORDER 取既有国服源的写法，BWIKI 写法作为第二简中来源可经 names() 取得
- 备注：角色简中名：BWIKI text_data_6 与既有国服源写法不同
- 发现时间：2026-12-02T02:51:25+0800

## 3. 已知数据缺口

| 优先级 | 领域 | 描述 | 原因 | 建议数据源 |
|---|---|---|---|---|
| P0 | 国服事件选项与奖励 | 国服事件已入库真实 story_id、归属与简中标题，但缺少逐选项的效果数值 | 国服 Bilibili Wiki 的 模块:事件数据库 只提供 single_mode_story_data 注册表；选项与效果文本未在数据模块中按 story_id 结构化对齐 | 国服游戏内文本表（story_id → 选项/效果），或国服 Wiki 事件详情页逐页抓取 |
| P0 | 跨服事件对齐 | 国际服（英文）事件与国服 story_id 之间没有共享键，未建立 event 级 id_mapping | steve1316/uma-android-automation 以「归属名 + 英文标题」索引事件，不含任何游戏内 ID；英文标题与国服简中标题之间不存在可靠的一对一对照，不做臆测匹配 | 国际服游戏内 story_id（上游抓取器可扩展），或人工双语标题对照表 |
| P1 | 国服技能未入库 | 国服 Wiki 列出 60 个技能 ID 在库内 skill 表中不存在（样例：1000011, 1000012, 1000013, 1000014, 1000015, 1000016, 200771, 200772） | skill 表来自日服 umasim skill_data.txt 与国服 UmaAi cardDB/umaDB；国服已实装但两个离线源都未收录的技能无法建立 skill 行，其简中名也因此未入库（避免产生没有技能实体的孤立 name_entry）。已核查国服 Wiki 模块:技能数据库内容 / 2（本地 raw/biligame-wiki/modules/skill_data.lua、skill_data2.lua）：两者确实收录了这些 ID，但只提供 rarity / skill_category / grade_value / condition_* / float_ability_* / target_type_* 等原始数值列，没有 cost 字段；与库内重叠技能逐条比对后确认，这些数值列无法推导 skill.rarity / skill_type / sp_cost（同一 rarity=1 对应 normal、inherit、special、minus 四种取值，grade_value 与 sp_cost 在全部可比样本中无一相等），故未据此新建缺少数值口径的空技能行 | 带 rarity / type / sp 语义字段的技能表（如 umasim 上游后续版本），或游戏内技能表 |
| P1 | 技能提示折扣与前置树 | 技能 SP 价格、发动条件与前置字段已入库，但提示折扣规则与完整前置树仍缺失 | umasim skill_data.txt 不含提示折扣；国际服 skills.json 只给出单级 precondition 字符串 | 国服 Wiki 模块:技能简中数据库内容；或游戏内技能树数据 |
| P1 | 技能简中名称覆盖不全 | 库内 2194 个技能中仍有 965 个没有简体中文名（已覆盖 1229 个，来自国服 Wiki 模块:技能简中数据库内容） | 国服 Wiki 的简中技能名只覆盖国服已实装且已翻译的部分，其余多为日服独有技能；未翻译部分不做机器翻译填充 | 国服 Wiki 后续版本的 模块:技能简中数据库内容 |
| P1 | 支援卡事件缺 card_id | 国际服支援卡事件以角色/友人/队伍名索引，未提供 card_id，无法与 support_card 表连接 | 上游 supports.json 的键是支援卡所对应角色的英文名，同一名角色可能对应多张支援卡 | 上游 supportCards.json（含 card id），或国服 Wiki 支援卡事件页 |
| P1 | 支援卡等级效果 | 支援卡 1~50 级逐等级效果表缺失 | 现有数据按突破等级（0~4）给出，非逐等级；国服 UmaAi 提供 support_card_level_cn 已按突破档聚合 | 国服 Wiki 支援卡详情页；或游戏内数据表 |
| P1 | 赛事真实游戏 ID | 赛事仍缺少游戏内真实 race id | 离线源均以名称/回合定位赛事，本库 race_uid 为合成 ID。事件侧已具备真实 ID（国服 story_id），赛事侧尚无 | 国服 Wiki 模块:简中数据库内容 的赛事类别文本（已抓取到 raw/ 备用），或游戏内数据表 |
| P1 | 赛事简中译名不完整 | UmamusumeAutoTrainer 的 race.csv 仅翻译了部分赛事名，其余仍是日文原文 | 已按 name_entry.script 分级（zh-Hans / ja），覆盖率统计同时给出「含未翻译」与「仅真简中」两个口径，未翻译部分不做机器翻译填充 | 国服 Bilibili Wiki 赛事列表；或游戏内文本表 |
| P2 | 国服事件简中标题覆盖不全 | 国服事件注册表 17376 行（事件×归属）中 5881 行没有简中标题 | 模块:事件简中数据库内容 的 text_data_181 未覆盖全部 story_id / short_story_id，缺失部分保留 title=NULL，不用日文或英文标题顶替 | 国服 Wiki 后续版本的 模块:事件简中数据库内容 |
| P2 | 国际服剧本映射 | 国际服剧本 URA Finale / Unity Cup / Trackblazer 未映射到库内 scenario_key | 库内 scenario 表来自日服/国服离线源，没有能与这三个英文名一一对应的剧本行；仅 Grand Live 与 grand_live 名称完全对应，已建立映射，其余留空而非猜测 | 日服/国服剧本名与国际服英文名的官方对照表 |
| P2 | 国际服技能未入库 | 国际服 skills.json 有 54 个 skill_id 在库内 skill 表中不存在（样例：200771, 200772, 200781, 200791, 200801, 200811, 200821, 200831） | 国际服进度与日服/国服不同，部分技能只在国际服数据中出现；未为其新建 skill 行，以免引入没有日服/国服数值支撑的空技能 | 上游后续版本，或日服 skill_data 更新后重新构建 |
| P2 | 跨服版本映射 | 日服已实装、国服未实装内容（如 Twinkle Legends 剧本）的映射未建立 | 国服进度落后于日服，缺少权威对照表 | 国服公告 + 日服更新日志人工比对 |
| P2 | 随机事件概率 | 部分剧本机制的概率与随机区间未结构化 | 如 LArc turnUpdate() 的随机属性区间、Legend dreamFest() 参数，已按 unparsed 保留原文；国际服事件中标注 or (~N%) 的分支已结构化，另一分支的概率上游未给出，未做补算 | 游戏内实测统计或社区逆向数据 |

缺口均为「离线数据源客观不具备」，未用推测值填充。

"""UmaData.db 的 Schema 定义。

设计原则：
  1. 所有业务表都带溯源列（source_key / raw_file_id / server / data_version / fetched_at）。
  2. 不同数据源通过“稳定游戏 ID”关联（chara_id / variant_id / card_id / skill_id / track_id / course_id），
     不依赖翻译名称；名称统一放进 name_entry，按 (entity_type, entity_id, lang) 多语言并存。
  3. 事件奖励统一结构化为 state_delta；无法解析的原文保留在 event_reward.raw_text 并标记 parse_status。
  4. 数据冲突不静默覆盖，全部登记到 data_conflict。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 词表 ----

# 服务器版本
SERVERS = {
    "cn": "国服（简体中文，闪耀！优俊少女）",
    "jp": "日服（ウマ娘 プリティーダービー）",
    "global": "国际服（Umamusume Pretty Derby）",
    "unknown": "服务器归属未确认",
}

LANGS = {
    "zh-CN": "简体中文",
    "ja": "日语",
    "en": "英文/罗马音",
    "unknown": "未确认",
}

# 实体类型（name_entry.entity_type / data_conflict.entity_type）
ENTITY_TYPES = (
    "uma",              # 角色本体 chara_id，如 1001
    "uma_variant",      # 育成卡 variant_id，如 100101
    "support_card",     # 支援卡 card_id，如 10001 / 30207
    "skill",            # 技能 skill_id
    "race",             # 比赛（合成 race_uid）
    "track",            # 场地 raceTrackId，如 10001
    "course",           # 赛道 courseId，如 10101
    "scenario",         # 剧本，如 larc / uaf
    "event",            # 事件
    "status_effect",    # 支援卡效果/状态效果枚举
    "factor",           # 继承因子
    "training",         # 训练项
    "other",
)

# State Delta 字段词表（供未来 UmaAi 适配器直接消费）
DELTA_FIELDS = {
    "speed": "速度",
    "stamina": "耐力",
    "power": "力量",
    "guts": "毅力",
    "wisdom": "智力",
    "skill_pt": "技能点",
    "hp": "体力",
    "max_hp": "体力上限",
    "motivation": "心情/干劲",
    "fan_count": "粉丝数",
    "relation": "支援卡羁绊（target 指向支援卡/角色）",
    "aptitude_pt": "剧本适性点（LArc）",
    "scenario_resource": "剧本特殊资源（target 指向资源名）",
    "skill_hint": "技能提示（target 指向技能名，value_num 为提示等级）",
    "skill": "习得技能（target 指向技能名/ID）",
    "status_effect": "获得状态效果（target 指向效果名）",
    "training_level": "训练等级变化（target 指向训练项）",
    "race_result": "比赛结果（target 指向比赛）",
    "next_turn_specialty_rate": "下回合得意率提升",
    "outing_step": "外出事件链推进到的步数（value_num 为步数）",
    "refresh_turn": "外出后清爽状态持续回合数（value_num 为回合数）",
    "random_status": "随机若干项属性提升（value_num 为单项数值，target 为随机项数）",
    "factor": "继承因子发动（target 指向因子类型）",
    "unknown": "未识别字段",
}

DELTA_OPS = ("add", "set", "multiply", "unknown")

REWARD_KINDS = ("deterministic", "random", "conditional")
PARSE_STATUS = ("structured", "partial", "unparsed")

# event.category 允许取值。分两组：
# 1) 当前离线数据源已产出的类别（scripts/validate_db.py 会校验库内取值都在此表内）
# 2) 为后续数据源（国服 Wiki 事件库、支援卡剧情事件）预留的类别
EVENT_CATEGORIES = (
    # --- 已在库（umasim 友人/剧本角色事件）---
    "friend_outing",          # 外出事件链（chain_uid + chain_index 表示第几步）
    "friend_after_training",  # 训练后事件
    "friend_new_year",        # 新年事件
    "friend_final",           # 最终/结局事件
    # --- 已在库（umasim 剧本事件，按触发时机分类）---
    "scenario_before_action",      # 行动前
    "scenario_after_action",       # 行动后
    "scenario_before_simulation",  # 模拟前
    "scenario_after_simulation",   # 模拟后
    "scenario_before_predict",     # 预测前（UAF）
    # --- 已在库（UmamusumeAutoTrainer）---
    "automation_policy",      # 自动化脚本记录的「事件->选项」策略（非奖励数据）
    # --- 预留（待国服 Wiki / 游戏内数据接入后使用）---
    "scenario_fixed",         # 剧本固定事件（按回合触发）
    "scenario_random",        # 剧本随机事件
    "character",              # 育成马娘固有事件
    "support_card",           # 支援卡事件
    "support_card_chain",     # 支援卡连续事件
    "random_common",          # 通用随机事件
)

#: name_entry.script 允许取值（由 crossval.classify_name_scripts 写入）
NAME_SCRIPTS = ("zh-Hans", "ja", "latin", "unknown")

# UmaAi cardDB.json 的 cardType 数字编码 -> (规范 code, 简中名, 日文名)。
# 上游注释（UmaAi SupportCard.h:19「0速1耐2力3根4智5团队6友人」）把 5/6 写反了：
# 经 422 张日服·国服共用支援卡交叉验证（umasim support_card.txt 类型列多数投票）
# 以及简中卡名前缀（[友] / [团]）双重印证，实际为 5=友人、6=团队。
# 详见 reports/conflicts.md 与 data_conflict 表中 entity_type='enum:support_card_type' 的记录。
SUPPORT_CARD_TYPES = {
    0: ("speed", "速度", "スピード"),
    1: ("stamina", "耐力", "スタミナ"),
    2: ("power", "力量", "パワー"),
    3: ("guts", "毅力", "根性"),
    4: ("wisdom", "智力", "賢さ"),
    5: ("friend", "友人", "友人"),
    6: ("group", "团队", "グループ"),
}

# 日文/简中支援卡类型字面量 -> 规范 code
CARD_TYPE_BY_NAME = {
    "スピード": "speed", "速度": "speed", "S": "speed",
    "スタミナ": "stamina", "耐力": "stamina", "H": "stamina",
    "パワー": "power", "力量": "power", "P": "power",
    "根性": "guts", "毅力": "guts", "G": "guts",
    "賢さ": "wisdom", "智力": "wisdom", "W": "wisdom",
    "友人": "friend", "友情": "friend",
    "グループ": "group", "团队": "group",
    "スキルPt": "skill_pt",
}

# 支援卡稀有度：support_card.rarity 与 card_id // 10000 在全部 568 张卡上完全一致
# （0 例外），且国服 UmaAi 与日服 umasim 两侧取值口径相同。
SUPPORT_CARD_RARITY = {1: "R", 2: "SR", 3: "SSR"}

APTITUDE_RANK = {7: "A", 6: "B", 5: "C", 4: "D", 3: "E", 2: "F", 1: "G"}

RACE_GRADE_BY_CODE = {
    100: "G1", 200: "G2", 300: "G3", 400: "OP", 700: "Pre-OP", 900: "DEBUT",
}

# ---------------------------------------------------------------- DDL ----

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

-- ========== 溯源与元数据 ==========
CREATE TABLE IF NOT EXISTS source (
    source_key      TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    kind            TEXT,
    upstream_url    TEXT,
    branch          TEXT,
    commit_sha      TEXT,
    version_tag     TEXT,
    license         TEXT,
    license_notes   TEXT,
    server          TEXT,
    data_version    TEXT,
    fetched_at      TEXT,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS raw_file (
    raw_file_id  INTEGER PRIMARY KEY,
    source_key   TEXT NOT NULL REFERENCES source(source_key),
    rel_path     TEXT NOT NULL UNIQUE,
    sha256       TEXT NOT NULL,
    bytes        INTEGER,
    encoding     TEXT,
    fetched_at   TEXT
);

CREATE TABLE IF NOT EXISTS import_run (
    run_id       INTEGER PRIMARY KEY,
    started_at   TEXT NOT NULL,
    finished_at  TEXT,
    script       TEXT,
    args_json    TEXT,
    status       TEXT,
    message      TEXT
);

-- 每条业务记录写入时都会挂到一个 import_run，便于按批次回溯/回滚
CREATE TABLE IF NOT EXISTS row_provenance (
    table_name   TEXT NOT NULL,
    row_key      TEXT NOT NULL,
    run_id       INTEGER REFERENCES import_run(run_id),
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,           -- 原始记录位置，如 "data/chara.txt#L123"
    server       TEXT,
    fetched_at   TEXT,
    cross_validated INTEGER DEFAULT 0,
    PRIMARY KEY (table_name, row_key, source_key)
);

-- ========== 多语言名称 ==========
CREATE TABLE IF NOT EXISTS name_entry (
    name_id      INTEGER PRIMARY KEY,
    entity_type  TEXT NOT NULL,
    entity_id    TEXT NOT NULL,
    lang         TEXT NOT NULL,
    name         TEXT NOT NULL,
    name_short   TEXT,           -- 去掉 [前缀] 后的简称
    script       TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    is_primary   INTEGER DEFAULT 0,
    fetched_at   TEXT,
    UNIQUE (entity_type, entity_id, lang, name, source_key)
);
CREATE INDEX IF NOT EXISTS ix_name_lookup ON name_entry (entity_type, entity_id, lang);
CREATE INDEX IF NOT EXISTS ix_name_text ON name_entry (name);

-- ========== 马娘 ==========
CREATE TABLE IF NOT EXISTS uma (
    chara_id     INTEGER PRIMARY KEY,   -- 角色本体 ID，如 1001
    data_status  TEXT DEFAULT 'ok'
);

CREATE TABLE IF NOT EXISTS uma_variant (
    variant_id       INTEGER PRIMARY KEY,  -- 育成卡 ID，如 100101
    chara_id         INTEGER REFERENCES uma(chara_id),
    rarity           INTEGER,              -- 初始星级（观测到的最低星数）
    max_star         INTEGER,              -- 观测到的最高星数
    image_color      TEXT,
    source_key       TEXT REFERENCES source(source_key),
    raw_file_id      INTEGER REFERENCES raw_file(raw_file_id),
    server           TEXT,
    fetched_at       TEXT
);
CREATE INDEX IF NOT EXISTS ix_variant_chara ON uma_variant (chara_id);

-- 各星级(rank)的初始五维；rank 为空表示来源未按星级区分（UmaAi 记的是最高星）
CREATE TABLE IF NOT EXISTS uma_variant_status (
    variant_id   INTEGER NOT NULL REFERENCES uma_variant(variant_id),
    star         INTEGER NOT NULL DEFAULT 0,  -- 星数/上限解放，0 表示来源未区分
    awakening    INTEGER NOT NULL DEFAULT 0,  -- 覚醒レベル，0 表示来源未区分
    speed        INTEGER, stamina INTEGER, power INTEGER,
    guts         INTEGER, wisdom      INTEGER,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    PRIMARY KEY (variant_id, star, awakening, source_key)
);

-- 成长率（百分比加成，20 表示 +20%）
CREATE TABLE IF NOT EXISTS uma_growth (
    variant_id   INTEGER NOT NULL REFERENCES uma_variant(variant_id),
    star         INTEGER NOT NULL DEFAULT 0,
    awakening    INTEGER NOT NULL DEFAULT 0,
    speed_bonus  INTEGER, stamina_bonus INTEGER, power_bonus INTEGER,
    guts_bonus   INTEGER, wisdom_bonus  INTEGER,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    PRIMARY KEY (variant_id, star, awakening, source_key)
);

-- 适性（A~G，用 7..1 的原始档位存储，rank_text 为字母）
CREATE TABLE IF NOT EXISTS uma_aptitude (
    aptitude_id   INTEGER PRIMARY KEY,
    subject_type  TEXT NOT NULL,   -- 'uma' | 'team_member'
    subject_id    INTEGER NOT NULL,-- chara_id 或 team_member_id
    short_rank    INTEGER, short_rank_text  TEXT,
    mile_rank     INTEGER, mile_rank_text   TEXT,
    middle_rank   INTEGER, middle_rank_text TEXT,
    long_rank     INTEGER, long_rank_text   TEXT,
    turf_rank     INTEGER, turf_rank_text   TEXT,
    dirt_rank     INTEGER, dirt_rank_text   TEXT,
    nige_rank     INTEGER, nige_rank_text   TEXT,
    senko_rank    INTEGER, senko_rank_text  TEXT,
    sashi_rank    INTEGER, sashi_rank_text  TEXT,
    oikomi_rank   INTEGER, oikomi_rank_text TEXT,
    source_key    TEXT REFERENCES source(source_key),
    raw_file_id   INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator   TEXT,
    server        TEXT,
    fetched_at    TEXT,
    UNIQUE (subject_type, subject_id, source_key)
);

-- 育成目标（生涯/建议比赛），turn 为游戏回合（1=ジュニア1月前半）
CREATE TABLE IF NOT EXISTS uma_goal (
    goal_id      INTEGER PRIMARY KEY,
    chara_id     INTEGER REFERENCES uma(chara_id),
    goal_index   INTEGER,          -- 第几个目标，从 1 开始
    turn         INTEGER,
    race_uid     TEXT,             -- 关联 race.race_uid，可能为空
    race_name    TEXT,             -- 原始名称（通常为日文）
    need_fan     INTEGER,
    get_fan      INTEGER,
    grade_code   INTEGER,
    grade        TEXT,
    distance     INTEGER,
    distance_type TEXT,
    ground       TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    UNIQUE (chara_id, goal_index, source_key)
);
CREATE INDEX IF NOT EXISTS ix_goal_chara ON uma_goal (chara_id);

-- UmaAi 的回合标记：生涯比赛/建议比赛/红女神
CREATE TABLE IF NOT EXISTS uma_turn_flag (
    variant_id  INTEGER NOT NULL REFERENCES uma_variant(variant_id),
    turn        INTEGER NOT NULL,  -- 归一化回合（1 = ジュニア 1月前半）
    raw_turn    INTEGER,           -- 上游原始值，>1000 表示 年月半月 编码
    flag        TEXT NOT NULL,     -- 'race' | 'prefer_race' | 'red'
    source_key  TEXT REFERENCES source(source_key),
    raw_file_id INTEGER REFERENCES raw_file(raw_file_id),
    server      TEXT,
    fetched_at  TEXT,
    PRIMARY KEY (variant_id, turn, flag, source_key)
);

-- 自选比赛区间（UmaAi freeRaces）
CREATE TABLE IF NOT EXISTS uma_free_race (
    free_race_id INTEGER PRIMARY KEY,
    variant_id   INTEGER NOT NULL REFERENCES uma_variant(variant_id),
    start_turn   INTEGER, end_turn INTEGER, required_count INTEGER,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    server       TEXT,
    fetched_at   TEXT
);

-- 育成卡初始技能提示（umasim chara.txt 第 17 列）
CREATE TABLE IF NOT EXISTS uma_skill_hint (
    hint_id      INTEGER PRIMARY KEY,
    variant_id   INTEGER NOT NULL REFERENCES uma_variant(variant_id),
    star         INTEGER NOT NULL DEFAULT 0,
    awakening    INTEGER NOT NULL DEFAULT 0,
    skill_name   TEXT NOT NULL,
    lang         TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    UNIQUE (variant_id, star, awakening, skill_name, source_key)
);

-- ========== 支援卡 ==========
CREATE TABLE IF NOT EXISTS support_card (
    card_id       INTEGER PRIMARY KEY,
    chara_id      INTEGER REFERENCES uma(chara_id),
    rarity        INTEGER,
    card_type     TEXT,            -- speed/stamina/... 见 CARD_TYPE_BY_NAME
    card_type_raw TEXT,
    max_level_min INTEGER,         -- 各上限解放中的最低等级上限
    max_level_max INTEGER,
    unique_effect_type    INTEGER,
    unique_effect_summary TEXT,    -- UmaAi 中该字段为日文原文
    unique_effect_param   TEXT,
    server        TEXT,
    fetched_at    TEXT
);

-- 每个上限解放等级的完整参数（umasim 26+26 列，权威数值来源）
CREATE TABLE IF NOT EXISTS support_card_level (
    card_id       INTEGER NOT NULL REFERENCES support_card(card_id),
    limit_break   INTEGER NOT NULL,   -- 0..4
    max_level     INTEGER,
    rarity        INTEGER,
    -- 基础参数
    friend        INTEGER, motivation INTEGER,
    speed_bonus   INTEGER, stamina_bonus INTEGER, power_bonus INTEGER,
    guts_bonus    INTEGER, wisdom_bonus  INTEGER,
    training_effect INTEGER,
    initial_speed INTEGER, initial_stamina INTEGER, initial_power INTEGER,
    initial_guts  INTEGER, initial_wisdom  INTEGER,
    initial_relation INTEGER,
    race_bonus    INTEGER, fan_bonus  INTEGER,
    hint_level    INTEGER, hint_frequency INTEGER,
    specialty_rate INTEGER,
    event_recovery INTEGER, event_effect INTEGER,
    failure_rate  INTEGER, hp_cost    INTEGER,
    skill_pt_bonus INTEGER, wisdom_friend_recovery INTEGER,
    initial_skill_pt INTEGER,
    -- 固有加成（同名 26 列）
    u_friend      INTEGER, u_motivation INTEGER,
    u_speed_bonus INTEGER, u_stamina_bonus INTEGER, u_power_bonus INTEGER,
    u_guts_bonus  INTEGER, u_wisdom_bonus  INTEGER,
    u_training_effect INTEGER,
    u_initial_speed INTEGER, u_initial_stamina INTEGER, u_initial_power INTEGER,
    u_initial_guts  INTEGER, u_initial_wisdom  INTEGER,
    u_initial_relation INTEGER,
    u_race_bonus  INTEGER, u_fan_bonus INTEGER,
    u_hint_level  INTEGER, u_hint_frequency INTEGER,
    u_specialty_rate INTEGER,
    u_event_recovery INTEGER, u_event_effect INTEGER,
    u_failure_rate INTEGER, u_hp_cost INTEGER,
    u_skill_pt_bonus INTEGER, u_wisdom_friend_recovery INTEGER,
    u_initial_skill_pt INTEGER,
    source_key    TEXT REFERENCES source(source_key),
    raw_file_id   INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator   TEXT,
    server        TEXT,
    fetched_at    TEXT,
    PRIMARY KEY (card_id, limit_break, source_key)
);

-- UmaAi 的国服视角参数（友情/干劲/初始羁绊/提示概率/得意率），用于交叉验证
CREATE TABLE IF NOT EXISTS support_card_level_cn (
    card_id       INTEGER NOT NULL REFERENCES support_card(card_id),
    limit_break   INTEGER NOT NULL,
    filled        INTEGER,
    you_qing      INTEGER,   -- 友情加成
    gan_jing      INTEGER,   -- 干劲效果
    initial_jiban INTEGER,   -- 初始羁绊
    hint_prob_increase INTEGER,
    de_yi_lv      INTEGER,   -- 得意率
    hint_level    INTEGER,
    sai_hou       INTEGER,
    wiz_vital_bonus INTEGER,
    event_recovery_amount_up INTEGER,  -- 友人卡事件体力加成（SupportCard.cpp）
    event_effect_up          INTEGER,  -- 友人卡事件属性加成
    bonus_json         TEXT,
    initial_bonus_json TEXT,
    hint_bonus_json    TEXT,
    source_key    TEXT REFERENCES source(source_key),
    raw_file_id   INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator   TEXT,
    server        TEXT,
    fetched_at    TEXT,
    PRIMARY KEY (card_id, limit_break, source_key)
);

CREATE TABLE IF NOT EXISTS support_card_skill (
    id           INTEGER PRIMARY KEY,
    card_id      INTEGER NOT NULL REFERENCES support_card(card_id),
    skill_name   TEXT NOT NULL,
    lang         TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    UNIQUE (card_id, skill_name, source_key)
);

-- 提示时额外获得的属性（umasim baseHintStatus，如 スピード:1）
CREATE TABLE IF NOT EXISTS support_card_hint_status (
    id           INTEGER PRIMARY KEY,
    card_id      INTEGER NOT NULL REFERENCES support_card(card_id),
    status_type  TEXT NOT NULL,
    value        INTEGER,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    server       TEXT,
    fetched_at   TEXT,
    UNIQUE (card_id, status_type, source_key)
);

-- ========== 技能 ==========
CREATE TABLE IF NOT EXISTS skill (
    skill_id     TEXT PRIMARY KEY,
    group_id     INTEGER,
    rarity       TEXT,             -- unique/rare/normal/evo/inherit/special/minus/scenario
    skill_type   TEXT,             -- speed/acceleration/heal/passive/multi/other
    sp_cost      INTEGER,
    activate_lot INTEGER,
    holder       TEXT,
    description  TEXT,
    info_json    TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT
);

CREATE TABLE IF NOT EXISTS skill_invoke (
    invoke_id    INTEGER PRIMARY KEY,
    skill_id     TEXT NOT NULL REFERENCES skill(skill_id),
    invoke_index INTEGER,
    conditions_json TEXT,          -- 结构化发动条件（保留上游原文结构）
    effects_json    TEXT,          -- 结构化效果
    duration     REAL,
    source_key   TEXT REFERENCES source(source_key),
    fetched_at   TEXT
);

-- 技能自由文本说明（all_skill_info.txt / new_skill_info.txt），保留原文用于人工核对
CREATE TABLE IF NOT EXISTS skill_info_text (
    info_id      INTEGER PRIMARY KEY,
    skill_name   TEXT,
    holder       TEXT,
    description  TEXT,
    rating_text  TEXT,
    condition_expr TEXT,
    detail_text  TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT
);

-- ========== 比赛 / 场地 / 赛道 ==========
CREATE TABLE IF NOT EXISTS track (
    track_id     INTEGER PRIMARY KEY,   -- raceTrackId，如 10001=札幌
    name         TEXT,
    name_lang    TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    server       TEXT,
    fetched_at   TEXT
);

CREATE TABLE IF NOT EXISTS course (
    course_id      INTEGER PRIMARY KEY,
    track_id       INTEGER REFERENCES track(track_id),
    name           TEXT,
    distance       INTEGER,
    distance_type  INTEGER,
    surface        INTEGER,             -- 1=芝 2=ダート
    turn_direction INTEGER,
    lane_max       INTEGER,
    finish_time_min REAL, finish_time_max REAL,
    corners_json   TEXT, straights_json TEXT, slopes_json TEXT,
    course_set_status_json TEXT,
    tight_track    INTEGER, run_up INTEGER,
    source_key     TEXT REFERENCES source(source_key),
    raw_file_id    INTEGER REFERENCES raw_file(raw_file_id),
    server         TEXT,
    fetched_at     TEXT
);

-- 离线源均未提供游戏内部 race id，race_uid 为可复现的合成键
CREATE TABLE IF NOT EXISTS race (
    race_uid     TEXT PRIMARY KEY,
    turn         INTEGER,
    grade_code   INTEGER,
    grade        TEXT,
    distance     INTEGER,
    distance_type TEXT,
    ground       TEXT,
    ground_code  INTEGER,
    course_name  TEXT,
    need_fan     INTEGER,
    get_fan      INTEGER,
    id_synthesized INTEGER DEFAULT 1,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT
);
CREATE INDEX IF NOT EXISTS ix_race_turn ON race (turn);

CREATE TABLE IF NOT EXISTS race_variant (
    race_uid     TEXT NOT NULL REFERENCES race(race_uid),
    source_key   TEXT NOT NULL REFERENCES source(source_key),
    external_id  TEXT,          -- 该来源自己的编号，如 UAT 的 1401
    time_label   TEXT,          -- 如 "7月后"
    direction    TEXT,
    inner_outer  TEXT,
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    PRIMARY KEY (race_uid, source_key)
);

-- ========== 训练 / 评分 / 剧本常量 ==========
CREATE TABLE IF NOT EXISTS training_base (
    training_id  INTEGER PRIMARY KEY,
    status_type  TEXT NOT NULL,   -- speed/stamina/power/guts/wisdom
    level        INTEGER NOT NULL,
    speed        INTEGER, stamina INTEGER, power INTEGER,
    guts         INTEGER, wisdom  INTEGER,
    skill_pt     INTEGER, hp_cost INTEGER, failure_rate INTEGER,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    UNIQUE (status_type, level, source_key)
);

CREATE TABLE IF NOT EXISTS scenario (
    scenario_key TEXT PRIMARY KEY,   -- larc / uaf / ura / mecha ...
    total_turn   INTEGER,
    source_key   TEXT REFERENCES source(source_key),
    fetched_at   TEXT,
    notes        TEXT
);

-- UmaAi/UmaSimulator 的剧本级常量（训练基础值、评分表、剧本资源规则等）
CREATE TABLE IF NOT EXISTS scenario_constant (
    constant_id  INTEGER PRIMARY KEY,
    scenario_key TEXT REFERENCES scenario(scenario_key),
    source_key   TEXT NOT NULL REFERENCES source(source_key),
    name         TEXT NOT NULL,
    kind         TEXT,            -- 'int' | 'double' | 'array' | 'matrix' | 'bool' | 'string'
    value_json   TEXT,
    shape        TEXT,
    comment      TEXT,
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    server       TEXT,
    fetched_at   TEXT,
    UNIQUE (source_key, name)
);

-- 属性->评分映射表（FiveStatusFinalScore）
CREATE TABLE IF NOT EXISTS score_table (
    status_value INTEGER NOT NULL,
    score        REAL,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    fetched_at   TEXT,
    PRIMARY KEY (status_value, source_key)
);

-- ========== 事件 ==========
CREATE TABLE IF NOT EXISTS event (
    event_id      INTEGER PRIMARY KEY,
    event_uid     TEXT NOT NULL UNIQUE,
    category      TEXT NOT NULL,
    owner_type    TEXT,          -- 'chara' | 'chara_variant' | 'support_card' |
                                 -- 'support_chara' | 'scenario' | 'generic'
    owner_id      TEXT,          -- chara_id / card_id / scenario_key
    owner_name    TEXT,
    title         TEXT,
    title_lang    TEXT,
    chain_uid     TEXT,          -- 同一事件链共享
    chain_index   INTEGER,       -- 链内序号，从 1 开始
    turn          INTEGER,
    phase         TEXT,          -- 'before_action' | 'after_action' | 'after_race' ...
    scenario_key  TEXT REFERENCES scenario(scenario_key),
    is_approximation INTEGER DEFAULT 0,
    description   TEXT,
    source_key    TEXT REFERENCES source(source_key),
    raw_file_id   INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator   TEXT,
    server        TEXT,
    fetched_at    TEXT
);
CREATE INDEX IF NOT EXISTS ix_event_owner ON event (owner_type, owner_id);
CREATE INDEX IF NOT EXISTS ix_event_chain ON event (chain_uid);
CREATE INDEX IF NOT EXISTS ix_event_category ON event (category);

CREATE TABLE IF NOT EXISTS event_choice (
    choice_id     INTEGER PRIMARY KEY,
    event_id      INTEGER NOT NULL REFERENCES event(event_id),
    choice_index  INTEGER NOT NULL,
    label         TEXT,
    condition_json TEXT,
    probability   REAL,
    source_key    TEXT REFERENCES source(source_key),
    fetched_at    TEXT,
    UNIQUE (event_id, choice_index)
);

CREATE TABLE IF NOT EXISTS event_reward (
    reward_id     INTEGER PRIMARY KEY,
    choice_id     INTEGER NOT NULL REFERENCES event_choice(choice_id),
    kind          TEXT NOT NULL DEFAULT 'deterministic',  -- deterministic/random/conditional
    probability   REAL,
    condition_json TEXT,
    raw_text      TEXT,
    parse_status  TEXT NOT NULL DEFAULT 'structured',     -- structured/partial/unparsed
    parse_note    TEXT,
    source_key    TEXT REFERENCES source(source_key),
    raw_file_id   INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator   TEXT,
    fetched_at    TEXT
);
CREATE INDEX IF NOT EXISTS ix_reward_parse ON event_reward (parse_status);

CREATE TABLE IF NOT EXISTS state_delta (
    delta_id     INTEGER PRIMARY KEY,
    reward_id    INTEGER NOT NULL REFERENCES event_reward(reward_id),
    field        TEXT NOT NULL,   -- 见 DELTA_FIELDS
    op           TEXT NOT NULL DEFAULT 'add',
    value_num    REAL,
    value_text   TEXT,
    target       TEXT,            -- relation/skill_hint/scenario_resource 等的作用对象
    note         TEXT,
    CHECK (op IN ('add','set','multiply','unknown'))
);
CREATE INDEX IF NOT EXISTS ix_delta_reward ON state_delta (reward_id);
CREATE INDEX IF NOT EXISTS ix_delta_field ON state_delta (field);

-- ========== 状态效果 / 继承因子 ==========
CREATE TABLE IF NOT EXISTS status_effect (
    effect_key   TEXT PRIMARY KEY,
    effect_id    INTEGER,
    category     TEXT,            -- 'support_effect' | 'skill_effect' | 'scenario_buff'
    name_ja      TEXT,
    name_cn      TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    fetched_at   TEXT
);

CREATE TABLE IF NOT EXISTS factor (
    factor_key   TEXT PRIMARY KEY,
    kind         TEXT,            -- 'green' | 'blue' | 'red' | 'skill' | 'scenario'
    name         TEXT,
    lang         TEXT,
    grade        TEXT,
    description  TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    fetched_at   TEXT
);

-- ========== 跨服 ID / 名称映射 ==========
CREATE TABLE IF NOT EXISTS id_mapping (
    mapping_id   INTEGER PRIMARY KEY,
    entity_type  TEXT NOT NULL,
    cn_id        TEXT,
    jp_id        TEXT,
    global_id    TEXT,
    confidence   TEXT DEFAULT 'high',   -- high/medium/low
    method       TEXT,                  -- 映射依据，如 'identical_game_id' / 'turn+attrs'
    note         TEXT,
    UNIQUE (entity_type, cn_id, jp_id, global_id)
);

-- 上游以散文/表格形式提供的机制说明（剧本 memo 等），保留原文以便追溯
CREATE TABLE IF NOT EXISTS doc_note (
    note_id      INTEGER PRIMARY KEY,
    scope        TEXT NOT NULL,       -- 'scenario' | 'factor' | 'mechanic'
    scope_key    TEXT NOT NULL,
    title        TEXT,
    lang         TEXT,
    content      TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    fetched_at   TEXT,
    UNIQUE (scope, scope_key, source_key)
);

-- 绿因子（继承因子）数值表：按育成卡给出五维绿因子上限合计
CREATE TABLE IF NOT EXISTS factor_value (
    factor_value_id INTEGER PRIMARY KEY,
    variant_id   INTEGER,
    variant_name TEXT,
    status_type  TEXT NOT NULL,       -- speed/stamina/power/guts/wisdom
    value        INTEGER,
    lang         TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    fetched_at   TEXT,
    UNIQUE (variant_name, status_type, source_key)
);

-- 术语/枚举的本地化对照（支援卡类型、心情、跑法、操作类型等）
CREATE TABLE IF NOT EXISTS enum_term (
    term_key     TEXT PRIMARY KEY,   -- '<group>:<key>'
    term_group   TEXT NOT NULL,
    code         TEXT,
    name_cn      TEXT,
    name_ja      TEXT,
    source_key   TEXT REFERENCES source(source_key),
    raw_file_id  INTEGER REFERENCES raw_file(raw_file_id),
    raw_locator  TEXT,
    fetched_at   TEXT
);
CREATE INDEX IF NOT EXISTS ix_enum_group ON enum_term (term_group);

-- ========== 数据质量 ==========
CREATE TABLE IF NOT EXISTS data_conflict (
    conflict_id  INTEGER PRIMARY KEY,
    entity_type  TEXT NOT NULL,
    entity_id    TEXT NOT NULL,
    field        TEXT NOT NULL,
    values_json  TEXT NOT NULL,     -- {source_key: value}
    severity     TEXT DEFAULT 'info',  -- info/warn/error
    resolution   TEXT,              -- 采用的值与理由
    note         TEXT,
    detected_at  TEXT
);
CREATE INDEX IF NOT EXISTS ix_conflict_entity ON data_conflict (entity_type, entity_id);

CREATE TABLE IF NOT EXISTS data_gap (
    gap_id       INTEGER PRIMARY KEY,
    priority     TEXT NOT NULL,      -- P0/P1/P2
    area         TEXT NOT NULL,
    description  TEXT NOT NULL,
    reason       TEXT,
    suggested_source TEXT,
    detected_at  TEXT,
    UNIQUE (priority, area, description)
);

CREATE TABLE IF NOT EXISTS coverage_stat (
    stat_key     TEXT PRIMARY KEY,
    value        REAL,
    value_text   TEXT,
    detail_json  TEXT,
    computed_at  TEXT
);

-- ========== 视图 ==========
CREATE VIEW IF NOT EXISTS v_uma_variant_cn AS
SELECT v.variant_id, v.chara_id, v.rarity,
       ncn.name AS name_cn, nja.name AS name_ja,
       g.speed_bonus, g.stamina_bonus, g.power_bonus, g.guts_bonus, g.wisdom_bonus,
       s.speed, s.stamina, s.power, s.guts, s.wisdom, s.star, s.awakening
FROM uma_variant v
LEFT JOIN name_entry ncn ON ncn.entity_type='uma_variant' AND ncn.entity_id=CAST(v.variant_id AS TEXT) AND ncn.lang='zh-CN'
LEFT JOIN name_entry nja ON nja.entity_type='uma_variant' AND nja.entity_id=CAST(v.variant_id AS TEXT) AND nja.lang='ja'
LEFT JOIN uma_growth g ON g.variant_id=v.variant_id
LEFT JOIN uma_variant_status s ON s.variant_id=v.variant_id;

CREATE VIEW IF NOT EXISTS v_support_card_cn AS
SELECT c.card_id, c.chara_id, c.rarity, c.card_type,
       ncn.name AS name_cn, nja.name AS name_ja,
       l.limit_break, l.max_level, l.friend, l.motivation, l.initial_relation,
       l.hint_level, l.hint_frequency, l.specialty_rate, l.race_bonus, l.fan_bonus
FROM support_card c
LEFT JOIN name_entry ncn ON ncn.entity_type='support_card' AND ncn.entity_id=CAST(c.card_id AS TEXT) AND ncn.lang='zh-CN'
LEFT JOIN name_entry nja ON nja.entity_type='support_card' AND nja.entity_id=CAST(c.card_id AS TEXT) AND nja.lang='ja'
LEFT JOIN support_card_level l ON l.card_id=c.card_id;

CREATE VIEW IF NOT EXISTS v_race_bilingual AS
SELECT r.race_uid, r.turn, r.grade, r.distance, r.ground, r.course_name,
       nja.name AS name_ja, ncn.name AS name_cn
FROM race r
LEFT JOIN name_entry nja ON nja.entity_type='race' AND nja.entity_id=r.race_uid AND nja.lang='ja'
LEFT JOIN name_entry ncn ON ncn.entity_type='race' AND ncn.entity_id=r.race_uid AND ncn.lang='zh-CN';

CREATE VIEW IF NOT EXISTS v_event_delta AS
SELECT e.event_uid, e.category, e.title, e.owner_name, e.turn, e.phase,
       ch.choice_index, rw.kind, rw.probability, rw.parse_status,
       d.field, d.op, d.value_num, d.value_text, d.target
FROM event e
JOIN event_choice ch ON ch.event_id=e.event_id
JOIN event_reward rw ON rw.choice_id=ch.choice_id
LEFT JOIN state_delta d ON d.reward_id=rw.reward_id;
"""


def apply_schema(conn) -> None:
    conn.executescript(SCHEMA_SQL)
    conn.commit()


TABLES = (
    "source", "raw_file", "import_run", "row_provenance", "name_entry",
    "uma", "uma_variant", "uma_variant_status", "uma_growth", "uma_aptitude",
    "uma_goal", "uma_turn_flag", "uma_free_race", "uma_skill_hint",
    "support_card", "support_card_level", "support_card_level_cn",
    "support_card_skill", "support_card_hint_status",
    "skill", "skill_invoke", "skill_info_text",
    "track", "course", "race", "race_variant",
    "training_base", "scenario", "scenario_constant", "score_table",
    "event", "event_choice", "event_reward", "state_delta",
    "status_effect", "factor", "id_mapping",
    "doc_note", "factor_value", "enum_term", "data_conflict", "data_gap", "coverage_stat",
)

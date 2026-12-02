"""国服 Bilibili Wiki 事件详情页（``{{事件}}`` 模板）导入器。

``模块:事件数据库`` 只导出 ``single_mode_story_data`` 一张表，字段仅
``story_id`` / ``short_story_id`` / ``card_id`` / ``card_chara_id`` /
``support_card_id`` / ``support_chara_id``——**没有任何效果字段**；
``模块:事件查询`` 是 Wiki 前端代码，它也只用到「归属类型」与「标题」两类信息。
国服的逐选项效果实际写在**正文命名空间**的事件详情页里，每页一个 ``{{事件}}``
模板，形如::

    {{事件
    |ID=801001001
    |事件名=曲がり角には、気をつけます！
    |中文名=
    |所属=10001、30001、30025
    |关联技能=別腹タンク
    |事件类型=有分支
    |选项1=ここで全力を出さない方がいいぞ
    |选项1中文=那还是别把全力用在这会比较好喔
    |选项1效果=『別腹タンク』のヒントLv+1、スペシャルウィークの絆ゲージ+5
    |选项1效果中文=『第二體力條』hint等级+1、特别周的羁绊+5
    …最多到 选项8
    }}

抓取通道见 ``scripts/fetch_sources.py::fetch_wiki_event_pages``：按 ``embeddedin``
枚举引用 ``模块:事件查询`` 的正文页，再用 ``titles=A|B|…`` 批量取 wikitext，
合并成 ``raw/biligame-wiki/event_pages/chunk_*.json``。

本模块把这些页面解析进**既有表**——不新增表、不改 DDL：

1. ``ID`` 就是游戏内真实 ``story_id``，与 ``biliwiki.ingest_event_registry`` 写入的
   ``event_uid='bwiki-story:<owner_type>:<owner_id>:<story_id>'`` 末段一一对应，
   因此选项与奖励直接挂到既有 ``event`` 行上，**不新建事件**。
2. ``事件名``（日文标题）写入 ``name_entry(entity_type='event', lang='ja')``。
   它与 ``模块:事件简中数据库内容`` 来的简中标题一起，构成
   **国服 story_id ↔ 日文标题 ↔ 简中标题** 的对照，这是目前跨服事件对齐唯一
   可靠的一座桥：国际服上游（steve1316/uma-android-automation）不含任何游戏内 ID，
   日服上游（umasim）也只有合成的「类别＋日文角色名」键。
3. 效果文本按 ``<br>`` / ``<hr>`` 拆行；条件标签（``成功时：``、``G1：``、``共通：``、
   ``op以下：`` 等，白名单由 9702 页语料实证得出）把同一选项切成若干**结果分支**，
   每个分支写一条 ``event_reward``，分支内每个原子写一条 ``state_delta``。
   注意 ``获得状态：``、``随机获得状态：``、``获得技能：``、``移除状态：`` 虽含冒号，
   但它们是**效果标记而非条件**，已显式排除在白名单之外。
4. 优先解析简中效果文本（``选项N效果中文``，server=cn 的权威口径），
   缺失时回退日文（``选项N效果``）并在 ``parse_note`` 标明。
   同一选项的简中与日文数值不一致时（例如日文 ``スタミナ+18`` 对简中 ``耐力+15``）
   **不互相覆盖**，以简中值入库、把差异登记到 ``data_conflict``。
5. 词表无法覆盖的原子写 ``field='unknown'`` 并保留原文；整条无法识别时
   ``parse_status='unparsed'``。原文始终留在 ``event_reward.raw_text``。
6. ``※`` 开头的脚注、「剧本 → NPC」枚举等**本身不是效果**的说明行，收进
   ``event_reward.parse_note`` 留档，而不当作未识别原子，避免把说明文字算成解析失败。
"""
from __future__ import annotations

import collections
import glob
import json
import os
import re

from .. import db
from ..paths import RAW_DIR
from ..textutil import read_text_best
from . import biliwiki
from .provenance import Ctx

SRC = "biligame-wiki"

#: 事件详情页所在目录（相对 raw/）
EVENT_PAGES_REL = "biligame-wiki/event_pages"

TEMPLATE_RE = re.compile(r"\{\{\s*事件\s*(.*?)\}\}", re.S)
#: ``<br>`` 与 ``<hr>`` 都当作换行：语料里出现过 ``技能点+18<hr>失败时：`` 的写法
LINE_BREAK_RE = re.compile(r"<\s*(?:br|hr)\s*/?\s*>", re.I)
#: 原子分隔符：顿号 / 逗号 / 分号，以及语料里用来并列多个效果的「两个以上空格」。
#: 单个空格不切分——``URA 秋川理事長`` 这类「剧本 + NPC」写法里就带单空格。
ATOM_SPLIT_RE = re.compile(r"[、,，;；]|[ \t]{2,}")
#: 模板里最多 8 个选项
OPTION_RANGE = range(1, 9)

#: 事件级附加字段：合并进 event.description，避免信息丢失（不改 DDL）
PAGE_NOTE_FIELDS = ("事件类型", "关联技能", "关联比赛", "Cate", "顺序", "出行", "事件说明")

#: 简中/日文效果数值的版本标注，如 ``5种属性+3（日服）``
VERSION_NOTE_RE = re.compile(r"[（(]\s*(日服|繁中服/国服|繁中服/简中服|国服|简中服)\s*[)）]\s*$")

# ------------------------------------------------------------ 条件分支 --

#: 条件标签白名单（由语料实证：label-only 行 + 短内联前缀）。
#: ``获得状态：`` 等效果标记**不在**其中，避免把效果误判成分支头。
CONDITION_LABEL_RE = re.compile(
    r"^(?P<label>"
    r"G\d+(?:\s*~\s*G\d+)?"                              # 比赛名次档位 G1 / G2~G3
    r"|共通"
    r"|[oO][pP](?:以下|以上)?"                            # op / op以下
    r"|(?:大)?(?:成功|失败|失敗)(?:时|時)?"                 # 成功时 / 失敗時 / 大成功时
    r"|(?:パターン|模式|分岐|分支|情况)\s*\d+(?:\s*/\s*正常)?"
    r"|\d+\s*回目|第[一二三四五六七八九十]+次"
    r"|(?:アオハル爆発発動数|青春爆发数)\s*\d+(?:\s*~\s*\d+)?\s*回(?:以上)?"
    r"|[上下]\s*(?:選択肢|选项)|(?:分岐|分支)[上下](?:\s*/\s*正常)?"
    r"|非?編成時|未?编入时"
    r")\s*[：:]\s*(?P<rest>.*)$"
)

# ------------------------------------------------------------ 效果词表 --

#: 数值部分：单值 / 区间（``+5-8``、``+10~20``）/ 多档（``-15or-25or-35``、``+18或+15``）
VALUES = r"(?P<values>[+-]\d+(?:\.\d+)?(?:\s*(?:~|-|or|或)\s*[+-]?\d+(?:\.\d+)?)*)"

#: 主体名 -> state_delta.field（简中与日文并列，回退解析日文时复用）
STAT_SUBJECTS = {
    "速度": "speed", "スピード": "speed",
    "耐力": "stamina", "スタミナ": "stamina",
    "力量": "power", "パワー": "power",
    "毅力": "guts", "根性": "guts",
    "智力": "wisdom", "智慧": "wisdom", "賢さ": "wisdom", "贤さ": "wisdom",
    "体力": "hp",
    "体力最大值": "max_hp", "体力最大値": "max_hp", "体力の最大値": "max_hp",
    "技能点": "skill_pt", "技能点数": "skill_pt", "技能Pt": "skill_pt",
    "技能pt": "skill_pt", "スキルPt": "skill_pt", "スキルPT": "skill_pt",
    "スキルpt": "skill_pt", "PT": "skill_pt", "Pt": "skill_pt", "pt": "skill_pt",
    "粉丝数": "fan_count", "ファン数": "fan_count",
}

#: 「全部属性」类主体：展开为五维（与 uaa 的 All stats 处理一致）
ALL_STAT_SUBJECTS = {"全属性", "全基础属性", "全ステータス", "全能力"}
FIVE_STATS = ("speed", "stamina", "power", "guts", "wisdom")

#: 中文数词 -> 阿拉伯数字（``随机一种属性`` / ``随机两属性``）
CN_NUMERAL = {"一": "1", "二": "2", "两": "2", "兩": "2", "三": "3", "四": "4", "五": "5"}

RANDOM_STAT_RE = re.compile(
    r"^(?:随机|ランダムで)?\s*"
    r"(?:"
    r"(?P<a>\d+|[一二两兩三四五])\s*(?:种|種|个|個)?\s*"
    r"(?:基础)?(?:属性|ステータス|ステース)"
    r"(?:からランダムに\s*(?P<b>\d+)\s*種)?"
    r"|(?P<c>属性|ステータス)"
    r")\s*(?:を)?\s*" + VALUES + r"$"
)
RANDOM_STAT_JA_RE = re.compile(
    r"^(?P<a>\d+)\s*種ステータスからランダムに\s*(?P<b>\d+)\s*種\s*(?:を)?\s*"
    + VALUES + r"$"
)

#: 干劲（心情）：``干劲提升`` / ``干劲下降N阶段`` / ``やる気N段階アップ``
MOTIVATION_RE = re.compile(
    r"^(?:随机|概率|ランダムで)?\s*"
    r"(?:"
    r"(?P<subject>干劲|心情|やる気)\s*(?:随机|ランダムで)?\s*"
    r"(?P<dir>提升|上升|提高|アップ|下降|降低|ダウン|下がる)"
    r"|(?P<verb>提升|上升|提高|降低|下降)\s*(?:随机)?\s*(?P<subject2>干劲|心情|やる気)"
    r")\s*(?:(?P<n>\d+|[一二两兩三四五])\s*(?:个)?\s*"
    r"(?:阶段|段|段階|ステージ|レベル|等级|级))?\s*了?$"
)

#: 干劲以「等级」计量：``干劲等级-1``（与「段/阶段」是同一种东西的不同写法）
MOTIVATION_LEVEL_RE = re.compile(
    r"^(?:干劲|心情|やる気)\s*(?:等级|レベル|Lv|LV)\s*" + VALUES + r"$"
)

#: 羁绊：``剧本NPC羁绊+5`` / ``秋川理事长的羁绊+5`` / ``和秋川理事長的羁绊+5``
RELATION_RE = re.compile(
    r"^(?:和|與)?\s*(?P<target>.+?)\s*的?\s*(?:羁绊|絆ゲージ|绊|きずな)\s*" + VALUES + r"$"
)
RELATION_JA_RE = re.compile(r"^(?P<target>.+?)の絆ゲージ\s*" + VALUES + r"$")
#: 剧本 NPC 的泛指写法（无具体人名）
RELATION_NPC_RE = re.compile(
    r"^(?:シナリオに応じたNPCの絆ゲージ|シナリオNPCの絆ゲージ|剧本对应(?:的)?NPC的?羁绊|"
    r"剧本NPC的?羁绊|剧本npc羁绊|主线NPC羁绊)\s*" + VALUES + r"$"
)

#: 技能提示：``『伏兵○』hint等级+1`` / ``『X』的技能hint等级+1`` /
#: ``『X』のヒントLv+1`` / ``『X』的技能等级hint+1`` / ``ランダムで『X』のヒントLv+1``
SKILL_HINT_RE = re.compile(
    r"^(?:随机|概率|ランダムで)?\s*"
    r"[『「](?P<target>.+?)[』」]\s*(?:的|の)?\s*"
    r"(?:技能|スキル)?\s*(?:的|の)?\s*(?:等级|レベル)?\s*"
    r"(?:hint|ヒント|HINT)\s*(?:等级|Lv|LV|レベル)?\s*" + VALUES + r"$"
)
#: 固有技能等级：``赛马娘固有等级+1`` / ``赛马娘固有技能等级+1`` / ``ウマ娘固有スキルLv+1``
UNIQUE_SKILL_RE = re.compile(
    r"^(?:赛马娘|ウマ娘)?\s*固有(?:技能|スキル)?\s*"
    r"(?:Lv|LV|等级|レベル)\s*" + VALUES + r"$"
)
#: 随机获得赛场相关技能提示（上游未给出具体技能名）
RANDOM_HINT_PATTERNS = (
    "概率获得与赛场情况有关的技能hint",
    "随机获得参赛赛马场或场地状况相关技能hint",
    "概率获得参赛赛马场或场地状况相关技能hint",
    "ランダムで出走レースやバ場状態に関係するスキルヒントを獲得",
)

#: 「赛场/场地状况相关技能提示」的写法特征：整句被上游写成一个带引号的名称，
#: 形如 ``ランダムで『バ場状況や出場したレース場に関係するスキルのヒント』取得``。
#: 这类不是状态效果，必须记为 skill_hint，且不臆造具体技能名与提示等级。
RANDOM_HINT_NAME_RE = re.compile(r"スキルのヒント|技能ヒント|技能hint")

#: 状态效果：``获得状态：【懒惰】`` / ``随机获得状态『切れ者』`` / ``概率获得状态：X``
STATUS_EFFECT_RE = re.compile(
    r"^(?:随机|ランダムで|概率)?\s*(?:获得|取得|变成|になる)?\s*状态\s*[：:]?\s*"
    r"[【『「]?(?P<target>.+?)[】』」]?$"
)
STATUS_JA_RE = re.compile(
    r"^(?:ランダムで)?\s*[『「](?P<target>.+?)[』」]\s*(?:になる|取得)\s*$"
)
#: 裸「获得『X』」：X 是已知技能名则记为 skill，否则记为 status_effect
BARE_GAIN_RE = re.compile(r"^(?:随机|概率|ランダムで)?\s*(?:获得|取得)\s*[『「](?P<target>.+?)[』」]$")
SKILL_GAIN_RE = re.compile(r"^获得技能\s*[：:]\s*[『「]?(?P<target>.+?)[』」]?$")

#: 治疗 / 解除不良状态
HEAL_PATTERNS = {
    "治疗不良状态": "解除全部不良状态",
    "治疗负面状态": "解除全部负面状态",
    "バッドコンディションが治る": "解除全部不良状态",
}
#: 明确表示「无效果」：不写 delta，奖励记为 partial（与 uaa 的 NO_EFFECT 一致）
NO_EFFECT_NOTE = "上游标注该分支无任何效果"
NO_EFFECT = {key: NO_EFFECT_NOTE
             for key in ("无效果", "効果なし", "没有效果", "没有影响")}
#: 上游只写了条件标签、没有任何效果内容：不臆造，但必须说明为何非 structured
NO_CONTENT_NOTE = "上游该分支未给出可结构化的效果内容，原文保留在 raw_text"
#: 明确表示「尚无数据」：奖励记为 unparsed
NO_DATA = {"調査中": "上游标注调查中，未给出数据", "调查中": "上游标注调查中，未给出数据"}
#: 上游未指明具体属性的写法：不臆造映射，记为 unknown 并保留原文
LAST_TRAINED_RE = re.compile(
    r"^(?:"
    r"(?:之前|上一次|上次)(?:选择的|的)?训练(?:所)?(?:对应的|对应|的)?属性?"
    r"|当前训练(?:所)?(?:对应的|对应)?属性?"
    r"|直前のトレーニングに応じたステータス"
    r")\s*" + VALUES + r"$"
)
#: 随机负面技能
NEGATIVE_SKILL = {
    "随机获得负面技能": "随机获得一个负面技能（上游未给出具体技能名）",
    "ランダムでマイナススキルを獲得": "随机获得一个负面技能（上游未给出具体技能名）",
}

#: 含这些标记的分支记为 kind='random'
RANDOM_MARKERS = ("随机", "概率", "ランダム")

#: 全角正负号归一。语料里混用了 ``体力−10``（U+2212）与 ``耐力＋10``（U+FF0B），
#: 这是排版噪声而非语义，归一后再交给词表；不改动任何数值与名称本身。
SIGN_NORMALIZE = str.maketrans({"＋": "+", "－": "-", "−": "-", "―": "-"})

#: 分支头（整行就是标签、不带冒号）：``模式1`` / ``情况2`` / ``失败时``
BARE_CONDITION_RE = re.compile(
    r"^(?P<label>"
    r"G\d+(?:\s*~\s*G\d+)?"
    r"|共通"
    r"|[oO][pP](?:以下|以上)?"
    r"|(?:大)?(?:成功|失败|失敗)(?:时|時)"
    r"|(?:パターン|模式|分岐|分支|情况)\s*\d+"
    r"|\d+\s*回目|第[一二三四五六七八九十]+次"
    r")$"
)

#: 分支头（以「…时：」结尾的整行）：``『凸凹ネイル』治好时：``。
#: 只认「时/時 + 冒号 + 行尾」，因此 ``获得状态：`` 这类效果标记不会被误判。
SUFFIX_CONDITION_RE = re.compile(r"^(?P<label>.{1,40}?(?:时|時))\s*[：:]\s*$")

#: 分支分隔标记：上游用它们表示「以下是另一组结果」，本身不是效果。
ALT_CONDITION = "或（上游标注为二选一，未给出各自概率）"
BRANCH_HEADERS = {
    "或": ALT_CONDITION, "或：": ALT_CONDITION, "或:": ALT_CONDITION,
    "或者": ALT_CONDITION, "または": ALT_CONDITION,
    "随机获得以下效果:": "随机获得以下效果之一",
    "随机获得以下效果：": "随机获得以下效果之一",
    "随机获得一个以下hint：": "随机获得以下 hint 之一",
    "随机获得一个以下hint:": "随机获得以下 hint 之一",
}

#: ``※`` 开头是上游脚注（``※数值根据对战对手变化``），不是效果
FOOTNOTE_PREFIX = "※"

#: 「剧本 → NPC」枚举行，紧跟在「剧本对应 NPC 羁绊」之后说明各剧本的具体人选。
#: 只收录语料中实际出现过的剧本名，其余按未识别处理，不猜测。
SCENARIO_NPC_RE = re.compile(r"^(?P<scenario>URA|アオハル|青春杯)\s+(?P<npc>[^\s、，]+)$")

#: 并列连接词：``干劲随机下降并且获得『なまけ癖』``。只在**两侧都能各自解析出
#: 效果**时才拆分，拆不开就整体按未识别处理——避免把「A 或 B」这类二选一误当成
#: 两条都生效。
CONJUNCTION_RE = re.compile(r"\s*(?:并且|并|かつ|および)\s*")

#: 带引号的名称（状态名 / 技能名 / 乐曲名等）
QUOTED_NAME_RE = re.compile(r"[『「]([^』」]+)[』」]")
#: 「失去」类动词：出现在引号名前后都算
LOSE_WORDS = ("失去", "解除", "移除", "治疗", "消除", "治好", "が治る", "治る")
#: 「获得」类动词
GAIN_WORDS = ("获得", "取得", "学会", "习得", "变成", "变为", "になる", "获取")
#: 引号名之外只允许出现这些限定词，出现别的词就不猜（如 ``习得乐曲「X」`` 会被拒）
NAME_FILLER_WORDS = (
    "随机", "概率", "ランダムで", "状态", "ステータス", "buff", "debuff", "育成",
    "负面", "不良", "技能", "スキル", "只", "了", "的", "は", "を",
) + GAIN_WORDS + LOSE_WORDS

#: 二选一连接词。与 ``CONJUNCTION_RE`` 一样只在两侧都能各自解析时才拆，
#: 并打上 ``alternative`` 标记，使该分支的 kind 记为 random。
ALTERNATIVE_RE = re.compile(r"\s*(?:或者|或是|または|或)\s*")
#: 分支头前缀写法：``或:干劲提升``（冒号后还有内容，与整行 ``或：`` 不同）
HEADER_PREFIX_RE = re.compile(r"^(?:或者|または|或)\s*[：:]\s*(?P<rest>.+)$")


# ------------------------------------------------------------ 模板解析 --

def available() -> bool:
    """事件详情页是否已抓取到 ``raw/``。"""
    return bool(glob.glob(os.path.join(RAW_DIR, EVENT_PAGES_REL.replace("/", os.sep),
                                       "chunk_*.json")))


def load_event_pages() -> list[dict]:
    """读取全部 chunk，返回按标题排序的页面记录列表。"""
    pages: list[dict] = []
    pattern = os.path.join(RAW_DIR, EVENT_PAGES_REL.replace("/", os.sep), "chunk_*.json")
    for path in sorted(glob.glob(pattern)):
        payload = json.loads(read_text_best(path).lstrip("\ufeff"))
        for page in payload.get("pages", []):
            page["_rel"] = os.path.relpath(path, RAW_DIR).replace(os.sep, "/")
            pages.append(page)
    pages.sort(key=lambda p: p.get("title") or "")
    return pages


def parse_template(wikitext: str) -> dict | None:
    """把 ``{{事件 …}}`` 模板解析成 ``{参数名: 值}``；页面无该模板时返回 ``None``。"""
    found = TEMPLATE_RE.findall(wikitext or "")
    if not found:
        return None
    fields: dict[str, str] = {}
    for line in found[0].split("\n"):
        line = line.strip()
        if not line.startswith("|"):
            continue
        body = line[1:]
        if "=" not in body:
            continue
        key, _, value = body.partition("=")
        fields[key.strip()] = value.strip()
    return fields


# ------------------------------------------------------------ 数值解析 --

def numeric(value: float):
    return int(value) if float(value).is_integer() else float(value)


def parse_values(raw: str) -> tuple:
    """把 ``+10`` / ``+5-8`` / ``+10~20`` / ``-15or-25or-35`` 解析成
    ``(value_num, value_text, note)``。

    单值给 ``value_num``；区间与多档一律给 ``value_text`` 并在 ``note`` 说明，
    **不取平均、不挑一个值**，避免臆造。
    """
    text = raw.strip()
    if re.search(r"(?:or|或)", text):
        parts = [p.strip() for p in re.split(r"\s*(?:or|或)\s*", text) if p.strip()]
        joined = "/".join(p.lstrip("+") for p in parts)
        return None, joined, f"上游给出 {len(parts)} 档取值（{joined}），未标明取值条件"
    if "~" in text:
        low, _, high = text.partition("~")
        return None, f"{low.strip().lstrip('+')}~{high.strip().lstrip('+')}", \
               "上游给出区间，未标明具体取值"
    # ``+5-8``：首个带符号数值之后又出现「-数字」，是区间而非负值
    tail = re.match(r"^([+-]\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$", text)
    if tail:
        return None, f"{tail.group(1).lstrip('+')}~{tail.group(2)}", \
               "上游给出区间，未标明具体取值"
    try:
        return numeric(float(text)), None, None
    except ValueError:
        return None, text, "上游数值写法无法解析，原文保留"


def join_notes(*parts) -> str | None:
    joined = "；".join(p for p in parts if p)
    return joined or None


def split_atoms(text: str) -> list[str]:
    return [a.strip() for a in ATOM_SPLIT_RE.split(text) if a.strip()]


def split_branches(text: str) -> list[tuple]:
    """把一格效果文本按条件标签切成 ``[(condition, [atom, ...]), ...]``。

    标签独占一行时，它对**后续所有行**生效，直到出现下一个标签；
    标签与内容同行时（``失败时:体力+10``），只对该行生效并同时切换后续标签。
    独占一行的标签允许不带冒号（``模式1``），也允许带前缀（``『X』治好时：``）。
    """
    branches: list[tuple] = []
    condition = None
    current: list[str] | None = None
    for raw_line in LINE_BREAK_RE.split(text or ""):
        line = raw_line.strip()
        if not line:
            continue
        rest = line
        matched = CONDITION_LABEL_RE.match(line)
        if matched:
            label = matched.group("label").strip()
            rest = matched.group("rest").strip()
            if label != condition:
                condition = label
                current = None
        else:
            bare = BARE_CONDITION_RE.match(line) or SUFFIX_CONDITION_RE.match(line)
            if bare:
                label = bare.group("label").strip().rstrip("：:")
                if label != condition:
                    condition = label
                    current = None
                continue
        if not rest:
            continue
        if current is None:
            current = []
            branches.append((condition, current))
        current.extend(split_atoms(rest))
    return [(c, atoms) for c, atoms in split_headers(branches) if atoms]


def split_headers(branches: list[tuple]) -> list[tuple]:
    """按 ``BRANCH_HEADERS`` 把已切好的分支再断开（``…、或、干劲等级-1``）。"""
    out: list[tuple] = []
    for condition, atoms in branches:
        current_condition = condition
        current: list[str] | None = None
        pending = list(atoms)
        while pending:
            atom = pending.pop(0)
            header = BRANCH_HEADERS.get(atom)
            rest = None
            if header is None:
                matched = HEADER_PREFIX_RE.match(atom)
                if matched:
                    header, rest = ALT_CONDITION, matched.group("rest").strip()
            if header is not None:
                if current:
                    out.append((current_condition, current))
                current_condition, current = header, None
                if rest:
                    pending.insert(0, rest)
                continue
            if current is None:
                current = []
            current.append(atom)
        if current:
            out.append((current_condition, current))
    return out


#: 纯数值串（用于「主体 + 数值」判定）
VALUES_ONLY_RE = re.compile(
    r"^[+-]\d+(?:\.\d+)?(?:\s*(?:~|-|or|或)\s*[+-]?\d+(?:\.\d+)?)*$")
#: 主体 + 数值（兜底：主体不在词表内时记 unknown 并保留原文）
SUBJECT_VALUE_RE = re.compile(r"^(?P<subject>.+?)\s*" + VALUES + r"$")
#: 抽取全部数值，用于简中/日文效果文本的一致性比对
NUMBER_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")


def normalize_atom(text: str) -> str:
    """归一单个效果原子的书写噪声：全角正负号、上游误加的收尾双引号。"""
    return (text or "").strip().translate(SIGN_NORMALIZE).strip('"').strip()


def normalize_target(text: str) -> str:
    return text.strip().strip("【】『』「」").strip()


def make_delta(field: str, value_num=None, value_text=None, target=None,
               op: str = "add", note=None) -> dict:
    return {"field": field, "op": op, "value_num": value_num,
            "value_text": value_text, "target": target, "note": note}


def load_known_skill_names(ctx: Ctx) -> set:
    """库内已知技能名（各语言），用于把裸「获得『X』」判成技能还是状态效果。

    这是一个**证据驱动**的判定：命中 skill 表既有名称才记为 skill，
    否则按状态效果记录并在 note 中说明依据，不做猜测。
    """
    names = set()
    for row in ctx.conn.execute("SELECT name FROM name_entry WHERE entity_type='skill'"):
        raw = (row["name"] or "").strip()
        if not raw:
            continue
        names.add(raw)
        names.add(raw.replace("◯", "○"))
    return names


def _known(names, target: str) -> bool:
    return target in names or target.replace("◯", "○") in names


def classify_quoted(text: str) -> tuple:
    """识别「一个带引号名称 + 获得/失去类动词」的写法，返回 ``(target, gained)``。

    动词可在名称前（``学会『X』``）也可在后（``『X』解除``），中间还可能夹着
    ``状态`` / ``buff`` / ``育成状态`` 等限定词。名称不止一个、找不到明确动词、
    或引号外还有词表之外的字（``习得乐曲「X」``）时一律返回 ``(None, None)``，
    交给后续规则或按未识别保留原文——**不猜**。
    """
    names = QUOTED_NAME_RE.findall(text)
    if len(names) != 1:
        return None, None
    rest = QUOTED_NAME_RE.sub("", text)
    # 按长度倒序剥离：否则 "buff" 会先把 "debuff" 截成 "de"，导致整条被拒
    for word in sorted(NAME_FILLER_WORDS, key=len, reverse=True):
        rest = rest.replace(word, "")
    if rest.strip("：:、，,。 \t"):
        return None, None
    target = normalize_target(names[0])
    if not target:
        return None, None
    for word in LOSE_WORDS:
        if word in text:
            return target, False
    for word in GAIN_WORDS:
        if word in text:
            return target, True
    return target, True      # 裸名称：上游省略动词，按上下文记为获得


# ------------------------------------------------------------ 原子解析 --

def parse_atom(atom: str, known_skills: set, split_conjunction: bool = True) -> tuple:
    """把单个效果原子解析成 ``(deltas, unparsed, flags, notes)``。

    词表全部来自事件详情页语料的实证统计（头部约 175 种模式覆盖九成以上原子）；
    覆盖不到的一律走 ``field='unknown'`` 或 ``unparsed``，**保留原文、不臆造语义**。
    ``notes`` 收脚注、剧本 NPC 枚举等**不是效果但需要留档**的说明文字。
    """
    deltas: list[dict] = []
    unparsed: list[str] = []
    flags: set = set()
    notes: list[str] = []
    text = normalize_atom(atom)
    if not text:
        return deltas, unparsed, flags, notes

    if text.startswith(FOOTNOTE_PREFIX):
        flags.add("footnote")
        notes.append("上游脚注：" + text)
        return deltas, unparsed, flags, notes

    matched = SCENARIO_NPC_RE.match(text)
    if matched:
        flags.add("scenario_npc")
        notes.append("上游在此列出该剧本对应的 NPC：%s → %s"
                     % (matched.group("scenario"), matched.group("npc")))
        return deltas, unparsed, flags, notes

    version_note = None
    matched = VERSION_NOTE_RE.search(text)
    if matched:
        version_note = "上游标注该数值适用于「%s」" % matched.group(1)
        text = VERSION_NOTE_RE.sub("", text).strip()

    def emit(field, values_raw=None, target=None, op="add", note=None, value_num=None):
        if values_raw is None:
            num, txt, vnote = value_num, None, None
        else:
            num, txt, vnote = parse_values(values_raw)
        deltas.append(make_delta(field, value_num=num, value_text=txt, target=target,
                                 op=op, note=join_notes(note, vnote, version_note)))

    if text in NO_EFFECT:
        flags.add("no_effect")
        return deltas, unparsed, flags, notes
    if text in NO_DATA:
        flags.add("no_data")
        unparsed.append(text)
        return deltas, unparsed, flags, notes
    if text in HEAL_PATTERNS:
        emit("status_effect", target="不良状态", op="set", value_num=0,
             note=HEAL_PATTERNS[text])
        return deltas, unparsed, flags, notes
    if text in NEGATIVE_SKILL:
        emit("skill", target="负面技能", op="set", value_num=1, note=NEGATIVE_SKILL[text])
        return deltas, unparsed, flags, notes
    if text in RANDOM_HINT_PATTERNS:
        emit("skill_hint", target="赛场/场地状况相关技能",
             note="上游未给出具体技能名与提示等级：" + text)
        return deltas, unparsed, flags, notes
    # 句尾带数值时不走这条：``『…スキルのヒント』Lv+1`` 之类应交回常规技能提示规则
    if RANDOM_HINT_NAME_RE.search(text) and not SUBJECT_VALUE_RE.match(text):
        emit("skill_hint", target="赛场/场地状况相关技能",
             note="上游把整句写成一个带引号的名称，实际是随机技能提示而非状态效果；"
                  "未给出具体技能名与提示等级：" + text)
        return deltas, unparsed, flags, notes

    matched = MOTIVATION_LEVEL_RE.match(text)
    if matched:
        emit("motivation", values_raw=matched.group("values"),
             note="干劲（心情）变化，上游以「等级」计量")
        return deltas, unparsed, flags, notes

    matched = MOTIVATION_RE.match(text)
    if matched:
        groups = matched.groupdict()
        direction = groups.get("dir") or groups.get("verb")
        down = direction in ("下降", "降低", "ダウン", "下がる")
        stages = CN_NUMERAL.get(groups.get("n"), groups.get("n"))
        note = ("干劲（心情）变化，上游以「段/阶段/级」计量" if stages else
                "干劲（心情）%s，上游未给出段数，不臆造数值" % ("下降" if down else "提升"))
        if any(marker in text for marker in RANDOM_MARKERS):
            note = "上游标注为随机变化，未给出确定段数；" + note
        emit("motivation", note=note,
             value_num=(-int(stages) if down else int(stages)) if stages else None)
        return deltas, unparsed, flags, notes

    matched = SKILL_HINT_RE.match(text)
    if matched:
        emit("skill_hint", values_raw=matched.group("values"),
             target=normalize_target(matched.group("target")), note="技能提示等级提升")
        return deltas, unparsed, flags, notes

    matched = UNIQUE_SKILL_RE.match(text)
    if matched:
        emit("skill_hint", values_raw=matched.group("values"), target="赛马娘固有技能",
             note="上游写作「固有技能等级」，指该马娘固有技能等级提升而非技能提示；"
                  "DELTA_FIELDS 无更贴切字段，归入 skill_hint 并在此说明")
        return deltas, unparsed, flags, notes

    matched = SKILL_GAIN_RE.match(text)
    if matched:
        emit("skill", target=normalize_target(matched.group("target")), op="set",
             value_num=1, note="习得技能")
        return deltas, unparsed, flags, notes

    if ("状态" in text or "狀態" in text):
        matched = STATUS_EFFECT_RE.match(text)
        if matched and normalize_target(matched.group("target")):
            emit("status_effect", target=normalize_target(matched.group("target")),
                 op="set", value_num=1,
                 note=("随机/概率获得状态效果"
                       if text.startswith(("随机", "概率", "ランダム")) else "获得状态效果"))
            return deltas, unparsed, flags, notes

    matched = STATUS_JA_RE.match(text) or BARE_GAIN_RE.match(text)
    if matched:
        target = normalize_target(matched.group("target"))
        if target:
            is_skill = _known(known_skills, target)
            emit("skill" if is_skill else "status_effect", target=target, op="set",
                 value_num=1,
                 note=("习得技能（名称命中库内 skill 表）" if is_skill else
                       "获得状态效果；名称未命中库内 skill 表，故不按技能记录"))
            return deltas, unparsed, flags, notes

    target, gained = classify_quoted(text)
    if target:
        is_skill = _known(known_skills, target)
        field = "skill" if is_skill else "status_effect"
        if gained:
            note = ("习得技能（名称命中库内 skill 表）" if is_skill else
                    "获得状态效果；名称未命中库内 skill 表，故不按技能记录")
            if not any(word in text for word in GAIN_WORDS):
                note = "上游只给出名称、未写动词，" + note
        else:
            note = "上游标注失去/解除该%s" % ("技能" if is_skill else "状态效果")
        emit(field, target=target, op="set", value_num=1 if gained else 0, note=note)
        return deltas, unparsed, flags, notes

    for regex in (RELATION_NPC_RE, RELATION_JA_RE, RELATION_RE):
        matched = regex.match(text)
        if matched:
            target = matched.groupdict().get("target")
            emit("relation", values_raw=matched.group("values"),
                 target=("剧本对应 NPC（上游未给出具体人名）" if not target
                         else normalize_target(target)),
                 note="支援卡/角色羁绊值变化")
            return deltas, unparsed, flags, notes

    for subject in ALL_STAT_SUBJECTS:
        if text.startswith(subject):
            rest = text[len(subject):].strip()
            if VALUES_ONLY_RE.match(rest):
                num, txt, vnote = parse_values(rest)
                for field in FIVE_STATS:
                    deltas.append(make_delta(
                        field, value_num=num, value_text=txt,
                        note=join_notes("上游写作「%s」，展开为五维" % subject,
                                        vnote, version_note)))
                return deltas, unparsed, flags, notes

    matched = RANDOM_STAT_JA_RE.match(text) or RANDOM_STAT_RE.match(text)
    if matched:
        groups = matched.groupdict()
        count = groups.get("b") or groups.get("a")
        count = CN_NUMERAL.get(count, count) if count else None
        emit("random_status", values_raw=matched.group("values"), target=count,
             note="随机 %s 项属性，每项同值" % (count or "若干"))
        return deltas, unparsed, flags, notes

    matched = LAST_TRAINED_RE.match(text)
    if matched:
        emit("unknown", values_raw=matched.group("values"),
             note="上游指「最近一次训练对应的属性」，未映射到具体属性以免臆造：" + text)
        return deltas, unparsed, flags, notes

    for subject, field in STAT_SUBJECTS.items():
        if text.startswith(subject):
            rest = text[len(subject):].strip()
            if VALUES_ONLY_RE.match(rest):
                emit(field, values_raw=rest)
                return deltas, unparsed, flags, notes

    if split_conjunction:
        result = None
        for regex, flag, note in (
                (CONJUNCTION_RE, "conjunction",
                 "上游用「%s」把 %%d 个效果并列写在一格里，已逐条拆开"),
                (ALTERNATIVE_RE, "alternative",
                 "上游用「%s」标注 %%d 种结果随机发生其一（未给出各自概率）；"
                 "各结果都保留为 delta，实际只会发生其中一个")):
            joined = regex.search(text)
            if not joined:
                continue
            result = split_compound(text, known_skills, regex, flag,
                                    note % joined.group(0).strip())
            if result is not None:
                break
        if result is not None:
            return result

    matched = SUBJECT_VALUE_RE.match(text)
    if matched:
        emit("unknown", values_raw=matched.group("values"),
             note="上游主体「%s」在 DELTA_FIELDS 中无对应字段，保留原文"
             % matched.group("subject"))
        return deltas, unparsed, flags, notes

    unparsed.append(text)
    return deltas, unparsed, flags, notes


def split_compound(text: str, known_skills: set, regex, flag: str, note: str):
    """按连接词把一个原子拆成多条效果；**任一侧解析不出效果就整体放弃**。

    自校验是这条规则的安全边界：``技能点+35或45`` 拆出来的 ``45`` 无法独立解析，
    于是不会误拆，仍由 ``parse_values`` 按多档取值处理。
    """
    parts = [part.strip() for part in regex.split(text) if part.strip()]
    if len(parts) < 2:
        return None
    merged_deltas: list[dict] = []
    merged_notes: list[str] = []
    merged_flags: set = set()
    for part in parts:
        sub_deltas, sub_unparsed, sub_flags, sub_notes = parse_atom(
            part, known_skills, split_conjunction=False)
        if sub_unparsed or not sub_deltas:
            return None
        merged_deltas.extend(sub_deltas)
        merged_flags |= sub_flags
        merged_notes.extend(item for item in sub_notes if item not in merged_notes)
    merged_notes.append(note % len(parts))
    return merged_deltas, [], merged_flags | {flag}, merged_notes


def parse_effect_cell(text: str, known_skills: set) -> list:
    """把一格效果文本解析成若干结果分支。"""
    out = []
    for condition, atoms in split_branches(text):
        deltas, unparsed, flags, notes = [], [], set(), []
        for atom in atoms:
            sub_deltas, sub_unparsed, sub_flags, sub_notes = parse_atom(atom, known_skills)
            deltas.extend(sub_deltas)
            unparsed.extend(sub_unparsed)
            flags |= sub_flags
            notes.extend(item for item in sub_notes if item not in notes)
        out.append({"condition": condition, "atoms": atoms, "deltas": deltas,
                    "unparsed": unparsed, "flags": flags, "notes": notes})
    return out


def value_signature(branches: list) -> tuple:
    """从**已解析出的 delta** 收集数值集合（去重排序）。

    不直接比对原文里的数字：日文写法 ``5種ステータスを+3`` 会带进一个与效果无关的
    「5」，逐字比对原文会产生大量假冲突。
    """
    values = set()
    for branch in branches:
        for delta in branch["deltas"]:
            if delta["value_num"] is not None:
                values.add(str(delta["value_num"]))
            elif delta["value_text"]:
                values.update(NUMBER_RE.findall(delta["value_text"]))
    return tuple(sorted(values, key=float))


def fully_parsed(branches: list) -> bool:
    """两侧都完整解析出效果时才做数值比对，避免解析失败被误报成数值冲突。"""
    return bool(branches) and all(
        branch["deltas"] and not branch["unparsed"] and "no_data" not in branch["flags"]
        for branch in branches)


def status_of(branch: dict) -> str:
    """按分支的解析结果给出 ``event_reward.parse_status``。"""
    if "no_data" in branch["flags"]:
        return "unparsed"
    if branch["deltas"] and not branch["unparsed"]:
        return "structured"
    if branch["deltas"] or "no_effect" in branch["flags"]:
        return "partial"
    if branch.get("notes") and not branch["unparsed"]:
        # 只剩脚注 / 剧本 NPC 枚举这类留档说明、没有可结构化效果时记 partial
        return "partial"
    return "unparsed"


def kind_of(branch: dict) -> str:
    if branch["condition"]:
        return "conditional"
    if "alternative" in branch["flags"]:
        return "random"
    if any(marker in " ".join(branch["atoms"]) for marker in RANDOM_MARKERS):
        return "random"
    return "deterministic"


# ------------------------------------------------------------ 入库准备 --

#: 合并进 ``event.description`` 的附加说明整段以此起头，便于幂等重建时先剥离
PAGE_NOTE_MARKER = "国服事件详情页附加字段："
#: 事件标题写入 name_entry 时使用的 entity_type
NAME_ENTITY = "event"


def build_story_index(ctx: Ctx) -> dict:
    """``story_id`` -> 该 story_id 在 ``event`` 表中展开出的全部行。

    ``biliwiki.ingest_event_registry`` 按「事件 × 归属」展开，同一 story_id
    可能对应多行（实测最多 40 行）。选项与奖励对**每一行都写一份**，
    使 UmaEngine 无论按角色、育成卡还是支援卡取事件，都能拿到完整效果。
    """
    index: dict = {}
    rows = ctx.conn.execute(
        "SELECT event_id, event_uid, title, description FROM event WHERE source_key=?",
        (SRC,)).fetchall()
    for row in rows:
        index.setdefault(str(row["event_uid"]).rsplit(":", 1)[-1], []).append(
            {"event_id": row["event_id"], "event_uid": row["event_uid"],
             "title": row["title"], "description": row["description"]})
    for events in index.values():
        events.sort(key=lambda item: item["event_uid"])
    return index


def build_short_alias() -> dict:
    """``short_story_id`` -> {``story_id``}，取自国服事件注册表原始模块。

    少量事件详情页的 ``ID`` 填的是 ``short_story_id`` 而非 ``story_id``（实测 17 页）。
    只有一对一的别名才用于回退匹配；一对多的别名（如 ``400003460`` 对应 137 个
    story_id）不做猜测，直接计入未匹配。
    """
    alias: dict = {}
    for rel in (biliwiki.REL_EVENT_DB, biliwiki.REL_EVENT_DB2):
        for rec in biliwiki.load_module(rel).get("single_mode_story_data", []):
            story_id = (rec.get("story_id") or "").strip()
            short = (rec.get("short_story_id") or "").strip()
            if story_id and story_id != "0" and short and short != "0":
                alias.setdefault(short, set()).add(story_id)
    return alias


def resolve_story_id(raw_id: str, index: dict, alias: dict) -> tuple:
    """把详情页 ``ID`` 归一到注册表里的 ``story_id``，并给出匹配方式。"""
    if not raw_id:
        return None, "no_id"
    if raw_id in index:
        return raw_id, "story_id"
    matched = sorted((alias.get(raw_id) or set()) & set(index))
    if len(matched) == 1:
        return matched[0], "short_story_id"
    if len(matched) > 1:
        return None, "ambiguous_short_story_id"
    return None, "not_in_registry"


def page_options(fields: dict) -> list:
    """按 ``选项1``..``选项8`` 收集非空选项（日文与简中并存，入库时简中优先）。"""
    out = []
    for index in OPTION_RANGE:
        label_ja = (fields.get(f"选项{index}") or "").strip()
        label_cn = (fields.get(f"选项{index}中文") or "").strip()
        effect_ja = (fields.get(f"选项{index}效果") or "").strip()
        effect_cn = (fields.get(f"选项{index}效果中文") or "").strip()
        if not (label_ja or label_cn or effect_ja or effect_cn):
            continue
        out.append({"index": index, "label_ja": label_ja, "label_cn": label_cn,
                    "effect_ja": effect_ja, "effect_cn": effect_cn})
    return out


def pick_authoritative(records: list) -> dict:
    """同一 story_id 命中多个详情页时，选定写选项的那一页。

    优先取 ``ID`` 就是 ``story_id`` 的页（另一页填的可能是 short_story_id），
    其次取选项更多的页，最后按页名排序，保证结果稳定可复现。
    """
    return sorted(records, key=lambda r: (0 if r["matched_by"] == "story_id" else 1,
                                          -len(r["options"]), r["title"]))[0]


def page_note(fields: dict) -> str | None:
    parts = []
    for key in PAGE_NOTE_FIELDS:
        value = (fields.get(key) or "").strip()
        if value:
            parts.append(f"{key}={value}")
    return "；".join(parts) or None


def merge_notes(records: list, extra: list) -> str | None:
    """把各页的事件级附加字段拼成一段说明（整段以 ``PAGE_NOTE_MARKER`` 起头）。"""
    multi = len(records) > 1
    parts = []
    for record in records:
        note = page_note(record["fields"])
        if not note:
            continue
        if multi:
            note = f"[{record['title']}] {note}"
        if note not in parts:
            parts.append(note)
    parts.extend(item for item in extra if item and item not in parts)
    if not parts:
        return None
    return PAGE_NOTE_MARKER + "｜".join(parts)


def merge_description(existing: str | None, note: str | None) -> str | None:
    """幂等合并：先剥掉上次追加的整段，再重新追加，避免重复导入时叠加。"""
    base = existing or ""
    cut = base.find(PAGE_NOTE_MARKER)
    if cut >= 0:
        base = base[:cut].rstrip()
    if not note:
        return base or None
    return f"{base} {note}".strip() if base else note


def choice_label(option: dict) -> tuple:
    """选项文本：简中优先、日文回退；两种写法都在时日文留在 ``condition_json``。

    ``event_choice`` 既没有语言列也没有备注列，因此把非简中写法与语言标注放进
    ``condition_json``（自由 JSON 字段，``uaa`` 也用它承载 qualifier）。
    """
    extra: dict = {}
    if option["label_cn"]:
        label = option["label_cn"]
        if option["label_ja"] and option["label_ja"] != option["label_cn"]:
            extra["label_ja"] = option["label_ja"]
    elif option["label_ja"]:
        label = option["label_ja"]
        extra["label_lang"] = "ja"
    else:
        label = None
    return label, db.jdump(extra)


# ------------------------------------------------------------ 清理与写入 --

def _clear_previous(ctx: Ctx) -> None:
    """删除本模块上一次写入的选项 / 奖励 / delta，使重复导入幂等。

    ``event_choice`` 有 UNIQUE(event_id, choice_index)，但 ``event_reward`` 与
    ``state_delta`` 没有唯一键。整库重建时 ``db.reset`` 已经清库，这里只兜住
    「在同一个库上重复调用本模块」的情况。国服 Wiki 的 ``event`` 行只由
    ``biliwiki`` 写入且它不产生选项，因此按 ``source_key`` 限定即可精确圈定
    本模块的行，不会误删其他数据源的数据。
    """
    ctx.conn.execute(
        """DELETE FROM state_delta WHERE reward_id IN (
               SELECT rw.reward_id FROM event_reward rw
                 JOIN event_choice ch ON ch.choice_id = rw.choice_id
                 JOIN event e ON e.event_id = ch.event_id
               WHERE e.source_key = ? AND rw.source_key = ?)""", (SRC, SRC))
    ctx.conn.execute(
        """DELETE FROM event_reward WHERE source_key = ? AND choice_id IN (
               SELECT ch.choice_id FROM event_choice ch
                 JOIN event e ON e.event_id = ch.event_id
               WHERE e.source_key = ?)""", (SRC, SRC))
    ctx.conn.execute(
        """DELETE FROM event_choice WHERE source_key = ? AND event_id IN (
               SELECT event_id FROM event WHERE source_key = ?)""", (SRC, SRC))


def write_name_entries(ctx: Ctx, story_id: str, records: list, stats: dict) -> None:
    """把 ``事件名``（日文）与 ``中文名``（简中）写入 ``name_entry``。

    这就是**跨服事件桥**的落点：同一 ``story_id`` 下同时挂着日文标题与简中标题，
    与 ``模块:事件简中数据库内容`` 写进 ``event.title`` 的简中标题互为印证。
    """
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    for lang, key, stat in (("ja", "事件名", "names_ja"), ("zh-CN", "中文名", "names_cn")):
        primary_done = False
        for record in records:
            name = (record["fields"].get(key) or "").strip()
            if not name:
                continue
            rel = record["rel"]
            locator = f"{rel}#{record['title']}|{key}"
            db.upsert(ctx.conn, "name_entry", {
                "entity_type": NAME_ENTITY, "entity_id": story_id, "lang": lang,
                "name": name, "name_short": None, "script": None,
                "source_key": SRC, "raw_file_id": ctx.raw_id(rel),
                "raw_locator": locator, "server": server,
                "is_primary": 0 if primary_done else 1, "fetched_at": fetched,
            }, ["entity_type", "entity_id", "lang", "name", "source_key"])
            # 同一 story_id 同语言的多个别名共用一条溯源行（row_key 不含名称）
            ctx.mark("name_entry", f"event:{story_id}:{lang}", SRC, rel, locator)
            primary_done = True
            stats[stat] += 1


def update_event_rows(ctx: Ctx, events: list, records: list, extra: list,
                      stats: dict) -> None:
    """把页面级附加信息并进既有 ``event`` 行（不新建事件、不改 DDL）。"""
    note = merge_notes(records, extra)
    cn_title = next(((r["fields"].get("中文名") or "").strip() for r in records
                     if (r["fields"].get("中文名") or "").strip()), None)
    for event in events:
        sets = {"description": merge_description(event["description"], note)}
        if cn_title and not event["title"]:
            # 只在注册表没给出简中标题时补写，绝不覆盖既有简中标题
            sets["title"] = cn_title
            sets["title_lang"] = "zh-CN"
            stats["titles_filled"] += 1
        clause = ",".join(f"{column}=?" for column in sets)
        ctx.conn.execute(f"UPDATE event SET {clause} WHERE event_id=?",
                         (*sets.values(), event["event_id"]))


def write_rewards(ctx: Ctx, choice_id: int, story_id: str, option: dict, rel: str,
                  raw_file_id, locator: str, known_skills: set,
                  conflicts: db.ConflictLog, stats: dict) -> None:
    """把一格选项效果写成 ``event_reward`` + ``state_delta``。

    简中效果文本是入库口径（``server='cn'``）；缺失时回退日文并在 ``parse_note``
    说明。两者数值集合不同时**不互相覆盖**，以简中值入库、差异登记 ``data_conflict``。
    """
    fetched = ctx.fetched_at(SRC)
    cn_text = option["effect_cn"]
    ja_text = option["effect_ja"]
    cn_branches = parse_effect_cell(cn_text, known_skills) if cn_text else []
    ja_branches = parse_effect_cell(ja_text, known_skills) if ja_text else []
    fallback = None
    if cn_text:
        source_text, branches = cn_text, cn_branches
    elif ja_text:
        source_text, branches = ja_text, ja_branches
        fallback = "该选项缺少简中效果文本，已按日文效果文本解析"
    else:
        source_text, branches = None, []
        fallback = "上游未给出该选项的效果文本"

    if (fully_parsed(cn_branches) and fully_parsed(ja_branches)):
        cn_values = value_signature(cn_branches)
        ja_values = value_signature(ja_branches)
        if cn_values and cn_values != ja_values:
            stats["value_conflicts"] += 1
            conflicts.add(
                "event", story_id, f"option{option['index']}_effect_values",
                {f"{SRC}:zh-CN": "/".join(cn_values),
                 f"{SRC}:ja": "/".join(ja_values)},
                severity="info",
                resolution="以简中效果文本入库（国服的权威口径），日文数值不覆盖；"
                           "两种写法都保留在 data_conflict 中供查证",
                note="选项%d 的简中与日文效果数值集合不同（%s）\n简中：%s\n日文：%s"
                     % (option["index"], rel, cn_text, ja_text),
            )

    if not branches:
        # 整格文本切不出任何结果分支：语料里是「成功时：、」「大成功：」这类只写了
        # 条件标签、没有效果内容的写法。原文照留在 raw_text，并说明为何无法结构化。
        note = fallback if source_text is None else join_notes(fallback, NO_CONTENT_NOTE)
        db.insert(ctx.conn, "event_reward", {
            "choice_id": choice_id, "kind": "deterministic", "probability": None,
            "condition_json": None, "raw_text": source_text,
            "parse_status": "unparsed", "parse_note": note,
            "source_key": SRC, "raw_file_id": raw_file_id,
            "raw_locator": locator, "fetched_at": fetched,
        })
        stats["rewards"] += 1
        stats["by_status"]["unparsed"] += 1
        return

    for branch in branches:
        raw_text = "、".join(branch["atoms"])
        if branch["condition"]:
            raw_text = f"{branch['condition']}：{raw_text}"
        notes = [fallback] if fallback else []
        if "no_effect" in branch["flags"]:
            notes.append(NO_EFFECT_NOTE)
        notes.extend(item for item in branch.get("notes") or [] if item not in notes)
        if branch["unparsed"]:
            notes.append("未能识别、原文保留：" + "；".join(dict.fromkeys(branch["unparsed"])))
            stats["unparsed_atoms"].extend(branch["unparsed"])
        parse_status = status_of(branch)
        if parse_status != "structured" and not notes:
            notes.append(NO_CONTENT_NOTE)
        reward_id = db.insert(ctx.conn, "event_reward", {
            "choice_id": choice_id, "kind": kind_of(branch), "probability": None,
            "condition_json": (db.jdump({"condition": branch["condition"]})
                               if branch["condition"] else None),
            "raw_text": raw_text, "parse_status": parse_status,
            "parse_note": "；".join(notes) or None,
            "source_key": SRC, "raw_file_id": raw_file_id,
            "raw_locator": locator, "fetched_at": fetched,
        })
        stats["rewards"] += 1
        stats["by_status"][parse_status] += 1
        for delta in branch["deltas"]:
            db.insert(ctx.conn, "state_delta", {
                "reward_id": reward_id, "field": delta["field"], "op": delta["op"],
                "value_num": delta["value_num"], "value_text": delta["value_text"],
                "target": delta["target"], "note": delta["note"],
            })
            stats["deltas"] += 1
            stats["by_field"][delta["field"]] += 1


def write_choices(ctx: Ctx, events: list, record: dict, known_skills: set,
                  conflicts: db.ConflictLog, stats: dict) -> None:
    """把权威页的选项写到该 story_id 展开出的每一个 ``event`` 行上。"""
    rel = record["rel"]
    raw_file_id = ctx.raw_id(rel)
    fetched = ctx.fetched_at(SRC)
    for event in events:
        for option in record["options"]:
            label, condition_json = choice_label(option)
            locator = f"{rel}#{record['title']}|选项{option['index']}"
            db.upsert(ctx.conn, "event_choice", {
                "event_id": event["event_id"], "choice_index": option["index"],
                "label": label, "condition_json": condition_json,
                "probability": None, "source_key": SRC, "fetched_at": fetched,
            }, ["event_id", "choice_index"])
            # db.upsert 的回退查询只按首个键列取值，多列唯一键下不可靠，故显式回查
            row = ctx.conn.execute(
                "SELECT choice_id FROM event_choice WHERE event_id=? AND choice_index=?",
                (event["event_id"], option["index"])).fetchone()
            stats["choices"] += 1
            write_rewards(ctx, row["choice_id"], record["story_id"], option, rel,
                          raw_file_id, locator, known_skills, conflicts, stats)


# ------------------------------------------------------------------ 入口 --

def ingest_event_pages(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """导入国服事件详情页；``raw/`` 中缺失时返回跳过报告而不中断构建。"""
    if not available():
        return {"status": f"skipped: raw/{EVENT_PAGES_REL} 未抓取"}

    index = build_story_index(ctx)
    alias = build_short_alias()
    known_skills = load_known_skill_names(ctx)
    stats: dict = {
        "pages": 0, "choices": 0, "rewards": 0, "deltas": 0,
        "names_ja": 0, "names_cn": 0, "titles_filled": 0,
        "value_conflicts": 0, "multi_page_story_ids": 0,
        "matched_by_short_story_id": 0,
        "by_status": collections.Counter(), "by_field": collections.Counter(),
        "unparsed_atoms": [], "unmatched": collections.defaultdict(list),
    }
    _clear_previous(ctx)

    groups: dict = {}
    for page in load_event_pages():
        stats["pages"] += 1
        title = page.get("title") or ""
        fields = parse_template(page.get("wikitext"))
        if fields is None:
            stats["unmatched"]["no_template"].append(title)
            continue
        raw_id = (fields.get("ID") or "").strip()
        story_id, matched_by = resolve_story_id(raw_id, index, alias)
        if story_id is None:
            stats["unmatched"][matched_by].append(f"{title}#{raw_id or 'ID缺失'}")
            continue
        groups.setdefault(story_id, []).append(
            {"story_id": story_id, "matched_by": matched_by, "title": title,
             "rel": page.get("_rel"), "fields": fields,
             "options": page_options(fields)})

    for story_id in sorted(groups):
        records = groups[story_id]
        authoritative = pick_authoritative(records)
        records = [authoritative] + [r for r in records if r is not authoritative]
        events = index[story_id]
        extra = []
        if authoritative["matched_by"] != "story_id":
            stats["matched_by_short_story_id"] += 1
            extra.append("该页 ID=%s 是 short_story_id，已按注册表映射到 story_id=%s"
                         % ((authoritative["fields"].get("ID") or "").strip(), story_id))
        if len(records) > 1:
            stats["multi_page_story_ids"] += 1
            conflicts.add(
                "event", story_id, "event_pages",
                {f"{SRC}:{r['title']}": (r["fields"].get("事件名") or "").strip()
                 for r in records},
                severity="info",
                resolution="选项与奖励只取权威页（ID 直接等于 story_id 的一页，"
                           "其次选项更多者）；其余页的日文标题作为 name_entry 别名保留",
                note="同一 story_id 被多个事件详情页引用，未合并各页的选项语义",
            )
        write_name_entries(ctx, story_id, records, stats)
        update_event_rows(ctx, events, records, extra, stats)
        write_choices(ctx, events, authoritative, known_skills, conflicts, stats)

    ctx.conn.commit()
    unmatched = {key: list(values) for key, values in sorted(stats["unmatched"].items())}
    return {
        "status": "ok",
        "pages": stats["pages"],
        "matched_story_ids": len(groups),
        "matched_event_rows": sum(len(index[s]) for s in groups),
        "choices": stats["choices"],
        "rewards": stats["rewards"],
        "deltas": stats["deltas"],
        "by_parse_status": dict(sorted(stats["by_status"].items())),
        "by_field": dict(sorted(stats["by_field"].items(), key=lambda kv: (-kv[1], kv[0]))),
        "names": {"ja": stats["names_ja"], "zh-CN": stats["names_cn"]},
        "titles_filled": stats["titles_filled"],
        "multi_page_story_ids": stats["multi_page_story_ids"],
        "matched_by_short_story_id": stats["matched_by_short_story_id"],
        "value_conflicts": stats["value_conflicts"],
        "unmatched_pages": {key: len(values) for key, values in unmatched.items()},
        "unmatched_pages_sample": {key: values[:5] for key, values in unmatched.items()},
        "top_unparsed_atoms": [atom for atom, _ in collections.Counter(
            stats["unparsed_atoms"]).most_common(15)],
    }


def ingest_all(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """导入国服事件详情页（选项、效果、日文标题桥）。"""
    return ingest_event_pages(ctx, conflicts)

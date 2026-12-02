"""国际服（global）事件与技能导入器：steve1316/uma-android-automation。

上游用抓取脚本把国际服游戏内的事件、选项与效果整理成 JSON：

- ``src/data/characters.json``  育成马娘固有事件（72 名角色 / 3051 条事件）
- ``src/data/supports.json``    支援卡事件（89 张卡 / 740 条事件，含事件链）
- ``src/data/scenarios.json``   剧本事件（URA Finale / Unity Cup / Grand Live / Trackblazer）
- ``src/data/skills.json``      技能英文名、说明与 SP 价格（697 条，**带游戏内真实 skill_id**）

事件数据的形状是 ``{归属名: {事件 key: [选项效果文本, ...]}}``，效果文本是英文短句、
以换行分隔多条效果。本模块把它们解析进**既有四张表**——不新增表、不改 DDL：

1. 事件 key 由至多三行组成：链标记 ``(❯)``（``❯`` 个数即链内序号）、标题、
   触发限定行（如 ``1st`` / ``Dating starts``）。同一归属可以有多条事件链，
   因此 ``chain_uid`` 额外带上「本归属内第几条链」以保证唯一。
2. 选项效果文本里的 ``Randomly either``、``----------``、空行、``pl None``、
   ``or (~N%)``、``※ 条件``、``# N`` 把一条选项切成若干「结果分支」，
   **每个分支写一条 ``event_reward``**（分支＝玩家选这一项后实际得到的一组效果）。
3. 分支内每条效果行映射到 ``state_delta``（词表见 ``schema.DELTA_FIELDS``）。
   上游没有对应字段的效果（``Last trained stat``、剧本目标赛事变更、纯叙述行等）
   一律写成 ``field='unknown'`` 并在 ``note`` 中保留原文语义，**不臆造映射**。
4. 完全无法识别的行：分支内还有其它效果时记为 ``partial``，否则整条记为
   ``unparsed``，原文始终留在 ``event_reward.raw_text``。

国际服事件**没有游戏内 story_id**，与国服 ``bwiki-story:*`` 事件之间不存在可靠的
共享键，因此本模块不生成任何跨服事件 ID 映射（由 crossval 登记为缺口）。
``skills.json`` 是例外：它带真实 ``skill_id``，可直接用于技能英文名与 ID 映射。
"""
from __future__ import annotations

import json
import os
import re

from .. import db
from ..paths import RAW_DIR
from ..textutil import read_text_best
from .provenance import Ctx

SRC = "uma-android-automation"

REL_CHARACTERS = "uma-android-automation/src/data/characters.json"
REL_SUPPORTS = "uma-android-automation/src/data/supports.json"
REL_SCENARIOS = "uma-android-automation/src/data/scenarios.json"
REL_SKILLS = "uma-android-automation/src/data/skills.json"

#: scope -> (相对路径, owner_type, 非链式事件的 category, 中文说明)
SCOPES = (
    ("characters", REL_CHARACTERS, "chara", "character", "育成马娘固有事件"),
    ("supports", REL_SUPPORTS, "support_card", "support_card", "支援卡事件"),
    ("scenarios", REL_SCENARIOS, "scenario", "scenario_fixed", "剧本事件"),
)

#: 链式事件（带 (❯) 标记）使用的 category
CHAIN_CATEGORY = "support_card_chain"

#: 国际服剧本名 -> 库内 scenario_key。只在名称可一一对应时才映射，
#: 其余（URA Finale / Unity Cup / Trackblazer）库内无对应剧本行，留空并登记缺口。
SCENARIO_KEY_BY_EN = {"Grand Live": "grand_live"}

# ------------------------------------------------------------ 文本形状 --

RANDOM_HEADER = "Randomly either"
#: 分支分隔符（``pl None`` 是上游抓取残留的占位行，只起分隔作用）
SEPARATORS = frozenset({"----------", "---", "", "pl None"})

CHAIN_MARK_RE = re.compile(r"^\((?:❯)+\)$")
PROB_RE = re.compile(r"^or \(~(\d+(?:\.\d+)?)%\)$")
NOTE_RE = re.compile(r"^※\s*(.+)$")
LABEL_RE = re.compile(r"^#\s*(\d+)$")
RANDOM_PREFIX = "(random) "

#: 行尾数值：单值或多档（``+10`` / ``-5/-20`` / ``+45  /  +35  /  +30``）
VALUES_RE = r"(?P<values>[+-]\d+(?:\.\d+)?(?:\s*/\s*[+-]\d+(?:\.\d+)?)*)"
VALUE_TAIL_RE = re.compile(r"^(?P<subject>.+?)\s+" + VALUES_RE + r"$")
OR_HINT_RE = re.compile(r"^(?P<a>.+? hint " + VALUES_RE.replace("(?P<values>", "(?:")
                        + r")\s+or\s+(?P<b>.+? hint [+-]\d+(?:/[+-]\d+)*)$")
HINT_PAREN_RE = re.compile(r"^(?P<target>.+? hint)\s+(?P<values>[+-]\d+(?:\s*/\s*[+-]\d+)*)"
                           r"\s+\((?P<extra>.+)\)$")
OBJECTIVE_RACE_RE = re.compile(r"^Objective race changed to (.+)$")
NEXT_EVENT_RE = re.compile(r"^Event 「(.+)」 will occur next turn$")
TRAINING_DISABLED_RE = re.compile(r"^(\d+) random types of training will be disabled "
                                  r"for one turn$")

#: 主体名 -> state_delta.field（五维与通用资源）
STAT_SUBJECT = {
    "Speed": "speed",
    "Stamina": "stamina",
    "Power": "power",
    "Guts": "guts",
    "Wit": "wisdom",
    "Energy": "hp",
    "Maximum Energy": "max_hp",
    "Mood": "motivation",
    "Skill points": "skill_pt",
    "Fans": "fan_count",
}
FIVE_STATS = ("speed", "stamina", "power", "guts", "wisdom")
#: 剧本专有资源主体（Grand Live 的 Passion / Mental、Light Hello 的演出代币）
SCENARIO_RESOURCE_SUBJECTS = ("Passion", "Mental", "Performance token you have the least of")
RANDOM_STAT_RE = re.compile(r"^(\d+) random stats?$")

#: 纯叙述行：不产生数值，但确实是该分支的效果，写成 field='unknown' 保留语义
NARRATIVE = {
    "Event chain ended": "事件链在此结束",
    "Standard race rewards": "获得标准比赛奖励（上游未展开数值）",
    "Double race rewards": "比赛奖励翻倍",
    "Can start dating": "解锁约会（外出）事件链",
    "Increased difficulty and rewards of future training goals":
        "后续育成目标的难度与奖励同时提升",
}
#: 纯叙述行：明确表示「无效果」，不写 delta（奖励仍记为 partial）
NO_EFFECT = {"Nothing happens": "上游标注该分支无任何效果"}


# ------------------------------------------------------------ 基础工具 --

def available(rel: str = REL_CHARACTERS) -> bool:
    """国际服原始数据是否已抓取到 ``raw/``。"""
    return os.path.isfile(os.path.join(RAW_DIR, rel.replace("/", os.sep)))


def load_json(rel: str):
    """读取 ``raw/`` 下的 JSON；文件缺失返回 ``None``（构建仍可继续）。"""
    path = os.path.join(RAW_DIR, rel.replace("/", os.sep))
    if not os.path.isfile(path):
        return None
    return json.loads(read_text_best(path).lstrip("\ufeff"))


def slug(name: str) -> str:
    """把英文名规范化为 ``uma_variant`` 的 ``lang='en'`` 别名所用的短横线形式。"""
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")


def fmt_num(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else "%g" % value


def split_values(text: str) -> list[float]:
    """把 ``+45  /  +35  /  +30`` 形式的多档取值拆成浮点列表。"""
    return [float(part) for part in re.split(r"\s*/\s*", text.strip()) if part]


def numeric(value: float):
    return int(value) if float(value).is_integer() else float(value)


def value_fields(values: list[float]) -> tuple:
    """返回 ``(value_num, value_text, note)``：单值给数值，多档原文保留在 value_text。"""
    if len(values) == 1:
        return numeric(values[0]), None, None
    text = "/".join(fmt_num(v) for v in values)
    return None, text, f"上游给出 {len(values)} 档取值（{text}），未标明取值条件"


# ------------------------------------------------------------ 效果行解析 --

def join_notes(*parts) -> str | None:
    joined = "；".join(p for p in parts if p)
    return joined or None


def parse_effect_line(line: str) -> dict:
    """解析一行英文效果文本。

    返回 ``{"deltas": [...], "unparsed": [...], "notes": [...], "random": bool}``：

    - ``deltas``   可映射到 ``schema.DELTA_FIELDS`` 的结构化效果
    - ``unparsed`` 无法识别的原文（保留，不猜测语义）
    - ``notes``    不产生数值、但需要留档的说明（如「Nothing happens」）
    - ``random``   该行是否带 ``(random)`` 前缀
    """
    out: dict = {"deltas": [], "unparsed": [], "notes": [], "random": False}
    text = line.strip()
    if not text:
        return out
    if text.startswith(RANDOM_PREFIX):
        out["random"] = True
        text = text[len(RANDOM_PREFIX):].strip()
    if text == RANDOM_HEADER:
        return out

    random_line = out["random"]

    def emit(field: str, op: str = "add", value_num=None, value_text=None,
             target: str | None = None, note: str | None = None) -> None:
        out["deltas"].append({
            "field": field, "op": op, "value_num": value_num, "value_text": value_text,
            "target": target,
            "note": join_notes("上游标注 (random)：该项为随机结果" if random_line else None,
                               note),
        })

    if text in NO_EFFECT:
        out["notes"].append(NO_EFFECT[text])
        return out
    if text in NARRATIVE:
        emit("unknown", op="unknown", value_text=text, note=NARRATIVE[text])
        return out

    matched = OBJECTIVE_RACE_RE.match(text)
    if matched:
        race = matched.group(1)
        emit("unknown", op="set", value_text=race,
             note=f"剧本目标赛事变更为「{race}」；本库无对应 race 行，未做 ID 关联")
        return out
    matched = NEXT_EVENT_RE.match(text)
    if matched:
        emit("unknown", op="set", value_text=matched.group(1),
             note=f"下一回合触发事件「{matched.group(1)}」")
        return out
    matched = TRAINING_DISABLED_RE.match(text)
    if matched:
        emit("unknown", op="set", value_num=numeric(float(matched.group(1))),
             note=f"随机 {matched.group(1)} 种训练在本回合被禁用")
        return out

    if text == "Full energy recovery":
        emit("hp", op="set", value_text="上限", note="体力完全恢复（恢复到上限）")
        return out
    if text == "Heal all negative status effects":
        emit("status_effect", op="set", value_num=0, target="all_negative",
             note="解除全部负面状态效果")
        return out
    if text == "Heal a negative status effect":
        emit("status_effect", op="set", value_num=0, target="random_negative",
             note="随机解除一项负面状态效果")
        return out
    if text == "Hint for a skill related to the race":
        emit("skill_hint", op="unknown", value_text="等级未标注",
             target="与本次比赛相关的技能", note="上游未给出技能提示等级")
        return out

    matched = OR_HINT_RE.match(text)
    if matched:
        for side in (matched.group("a"), matched.group("b")):
            sub = parse_effect_line(side)
            for delta in sub["deltas"]:
                delta["note"] = join_notes(delta["note"], "上游以「A or B」给出二选一")
            out["deltas"].extend(sub["deltas"])
            out["unparsed"].extend(sub["unparsed"])
            out["notes"].extend(sub["notes"])
            out["random"] = out["random"] or sub["random"]
        return out

    matched = HINT_PAREN_RE.match(text)
    if matched:
        value_num, value_text, multi_note = value_fields(split_values(matched.group("values")))
        emit("skill_hint", value_num=value_num, value_text=value_text,
             target=re.sub(r"\s+hint$", "", matched.group("target")),
             note=join_notes(f"限定条件：{matched.group('extra')}", multi_note))
        return out

    matched = re.match(r"^Get (.+) status$", text)
    if matched:
        emit("status_effect", op="set", value_num=1, target=matched.group(1),
             note="获得状态效果")
        return out
    matched = re.match(r"^Obtain (.+) skill$", text)
    if matched:
        emit("skill", op="set", value_num=1, target=matched.group(1), note="习得技能")
        return out
    matched = re.match(r"^Heal (.+)$", text)
    if matched:
        emit("status_effect", op="set", value_num=0, target=matched.group(1),
             note="解除状态效果")
        return out

    matched = VALUE_TAIL_RE.match(text)
    if matched:
        emit_valued(out, emit, matched.group("subject").strip(),
                    split_values(matched.group("values")))
        return out

    out["unparsed"].append(text)
    return out


def emit_valued(out: dict, emit, subject: str, values: list[float]) -> None:
    """按「主体 + 数值」把效果行落到具体 field；无对应字段时写 unknown 并留原文。"""
    value_num, value_text, multi_note = value_fields(values)
    if subject in STAT_SUBJECT:
        emit(STAT_SUBJECT[subject], value_num=value_num, value_text=value_text,
             note=multi_note)
        return
    if subject == "All stats":
        for field in FIVE_STATS:
            emit(field, value_num=value_num, value_text=value_text,
                 note=join_notes("上游写作「All stats」，展开为五维", multi_note))
        return
    matched = RANDOM_STAT_RE.match(subject)
    if matched:
        emit("random_status", value_num=value_num, value_text=value_text,
             target=matched.group(1),
             note=join_notes(f"随机 {matched.group(1)} 项属性，每项同值", multi_note))
        return
    if subject.endswith(" bond"):
        emit("relation", value_num=value_num, value_text=value_text,
             target=subject[:-len(" bond")].strip(),
             note=join_notes("支援卡/角色羁绊值变化", multi_note))
        return
    if subject.endswith(" hint"):
        emit("skill_hint", value_num=value_num, value_text=value_text,
             target=subject[:-len(" hint")].strip(),
             note=join_notes("技能提示等级提升", multi_note))
        return
    if subject in SCENARIO_RESOURCE_SUBJECTS:
        emit("scenario_resource", value_num=value_num, value_text=value_text,
             target=subject, note=join_notes("剧本专有资源（上游未给出游戏内 ID）",
                                             multi_note))
        return
    if subject == "Last trained stat":
        emit("unknown", value_num=value_num, value_text=value_text,
             note=join_notes("上游字段「Last trained stat」指最近一次训练的项，"
                             "未映射到具体属性以免臆造", multi_note))
        return
    emit("unknown", value_num=value_num, value_text=value_text,
         note=join_notes(f"上游主体「{subject}」在 DELTA_FIELDS 中无对应字段，保留原文",
                         multi_note))


# ------------------------------------------------------------ 选项分支切分 --

def split_option(text: str) -> dict:
    """把一个选项的效果文本切成若干「结果分支」。

    分隔符：``Randomly either`` 头、``----------`` / ``---``、空行、``pl None``、
    ``or (~N%)``、``# N``。其中 ``or (~N%)`` 携带**紧随其后**那个分支的概率
    （上游会把同一概率连写两遍，这里只取一次）；``※ …`` 与 ``# N`` 是分支的
    前置条件/编号，附着到下一个分支上。
    """
    random_branch = False
    segments: list[dict] = []
    current: dict | None = None
    pending_prob = None
    pending_conds: list[str] = []
    pending_label = None

    def close() -> None:
        nonlocal current
        if current is not None:
            segments.append(current)
            current = None

    for raw in text.split("\n"):
        line = raw.strip()
        if line == RANDOM_HEADER:
            random_branch = True
            close()
            continue
        matched = PROB_RE.match(line)
        if matched:
            close()
            if pending_prob is None:
                pending_prob = round(float(matched.group(1)) / 100.0, 6)
            continue
        matched = NOTE_RE.match(line)
        if matched:
            condition = matched.group(1).strip()
            if condition and condition not in pending_conds:
                pending_conds.append(condition)
            continue
        matched = LABEL_RE.match(line)
        if matched:
            close()
            pending_label = "# " + matched.group(1)
            continue
        if line in SEPARATORS:
            close()
            continue
        if current is None:
            current = {"lines": [], "probability": pending_prob,
                       "conditions": list(pending_conds), "label": pending_label}
            pending_prob, pending_conds, pending_label = None, [], None
        current["lines"].append(line)
    close()
    # 分支标记之后没有任何效果行（如上游的 "# 3" + "---"）时也要留一条空分支，
    # 否则「该分支无效果」这一信息会被静默丢弃
    if pending_label is not None or pending_conds or pending_prob is not None:
        segments.append({"lines": [], "probability": pending_prob,
                         "conditions": list(pending_conds), "label": pending_label})
    return {"random_branch": random_branch, "segments": segments}


def parse_event_key(key: str) -> dict:
    """拆解事件 key：``[(❯)×N] / 标题 / [触发限定]``。"""
    lines = [part.strip() for part in key.split("\n")]
    chain_index = None
    offset = 0
    if lines and CHAIN_MARK_RE.match(lines[0]):
        chain_index = lines[0].count("❯")
        offset = 1
    title = lines[offset] if len(lines) > offset else ""
    qualifier = lines[offset + 1] if len(lines) > offset + 1 else None
    return {"chain_index": chain_index, "title": title, "qualifier": qualifier}


# ------------------------------------------------------------ 写库辅助 --

def new_stats() -> dict:
    return {"events": 0, "choices": 0, "rewards": 0, "deltas": 0, "unparsed": 0}


def parse_status_of(deltas: list[dict], unparsed: list[str]) -> str:
    """判定 ``event_reward.parse_status``。

    约定沿用 ``ingest/events.py``：出现 ``op='unknown'`` 即为 ``partial``；
    这里额外把 ``field='unknown'``（上游字段无对应词表项）也算作 ``partial``，
    保证标记为 ``structured`` 的奖励一定带有完整可计算的 delta。
    """
    if not deltas:
        return "unparsed" if unparsed else "partial"
    if unparsed:
        return "partial"
    for delta in deltas:
        if delta.get("op") == "unknown" or delta.get("field") == "unknown":
            return "partial"
    return "structured"


def kind_of(segment: dict, random_branch: bool, total: int, line_random: bool) -> str:
    if segment["probability"] is not None or random_branch or line_random:
        return "random"
    if segment["conditions"]:
        return "conditional"
    if total > 1:
        return "random"
    return "deterministic"


def condition_json_of(segment: dict, random_branch: bool) -> str | None:
    payload: dict = {}
    if segment["conditions"]:
        payload["expr"] = " && ".join(segment["conditions"])
    if segment["label"]:
        payload["label"] = segment["label"]
    if random_branch:
        payload["random_branch"] = True
    return db.jdump(payload) if payload else None


def raw_text_of(segment: dict) -> str:
    parts = ["※ " + c for c in segment["conditions"]]
    if segment["label"]:
        parts.append(segment["label"])
    parts.extend(segment["lines"])
    return "\n".join(parts)


def choice_label_of(index: int, segments: list[dict]) -> str:
    text = re.sub(r"\s+", " ", " / ".join(l for s in segments for l in s["lines"])).strip()
    if len(text) > 160:
        text = text[:160] + "…"
    head = f"选项 {index}"
    if len(segments) > 1:
        head += f"（{len(segments)} 种结果）"
    return head + (f"：{text}" if text else "（上游未给出效果文本）")


def description_of(scope: str, label: str, info: dict, owner_id, chain_index) -> str:
    parts = [f"国际服（英文）{label}"]
    if info["qualifier"]:
        parts.append(f"触发/结果限定：{info['qualifier']}")
    if chain_index:
        parts.append(f"事件链第 {chain_index} 步")
    if scope == "characters":
        parts.append("owner_id 由英文名与库内 name_entry(uma_variant, lang='en') 的"
                     "短横线别名匹配得到" if owner_id else
                     "英文名未匹配到库内角色，owner_id 留空")
    elif scope == "supports":
        parts.append("上游以支援卡对应的角色/友人/队伍名索引事件，未提供 card_id，"
                     "owner_id 留空")
    else:
        parts.append("上游以剧本英文名索引事件")
    parts.append("国际服事件无 story_id，未与国服 bwiki-story 事件建立映射")
    return "；".join(parts)


# ------------------------------------------------------------ 事件导入 --

def build_chara_index(ctx: Ctx) -> dict[str, str]:
    """英文角色名 slug -> 库内 ``chara_id``（仅保留 ``uma`` 表中真实存在的 ID）。"""
    known = {str(row[0]) for row in ctx.conn.execute("SELECT chara_id FROM uma")}
    index: dict[str, str] = {}
    rows = ctx.conn.execute("SELECT entity_id, name FROM name_entry "
                            "WHERE entity_type='uma_variant' AND lang='en'")
    for row in rows:
        chara_id = str(row["entity_id"])[:4]
        if chara_id in known:
            index.setdefault(slug(row["name"]), chara_id)
    return index


def write_segments(ctx: Ctx, choice_id: int, rel: str, locator: str, segments: list[dict],
                   random_branch: bool, stats: dict) -> None:
    total = len(segments)
    for position, segment in enumerate(segments):
        deltas: list[dict] = []
        unparsed: list[str] = []
        notes: list[str] = []
        line_random = False
        for line in segment["lines"]:
            parsed = parse_effect_line(line)
            deltas.extend(parsed["deltas"])
            unparsed.extend(parsed["unparsed"])
            notes.extend(parsed["notes"])
            line_random = line_random or parsed["random"]

        probability = segment["probability"]
        note_parts: list[str] = []
        if random_branch and total == 2 and probability is None:
            other = segments[1 - position]["probability"]
            if other is not None:
                note_parts.append("上游只标注了另一分支的概率（~%d%%），本分支概率未标注"
                                  % round(other * 100))
        if unparsed:
            note_parts.append("未识别行：" + " | ".join(unparsed))
        status = parse_status_of(deltas, unparsed)
        if not segment["lines"]:
            note_parts.append("上游仅给出分支标记（%s），未提供效果内容"
                              % (segment["label"] or "、".join(segment["conditions"]) or "空行"))
        note_parts.extend(notes)
        note_parts.extend(delta["note"] for delta in deltas if delta.get("note"))

        reward_id = db.insert(ctx.conn, "event_reward", {
            "choice_id": choice_id,
            "kind": kind_of(segment, random_branch, total, line_random),
            "probability": probability,
            "condition_json": condition_json_of(segment, random_branch),
            "raw_text": raw_text_of(segment),
            "parse_status": status,
            "parse_note": "；".join(dict.fromkeys(note_parts)) or None,
            "source_key": SRC,
            "raw_file_id": ctx.raw_id(rel),
            "raw_locator": locator,
            "fetched_at": ctx.fetched_at(SRC),
        })
        stats["rewards"] += 1
        if status == "unparsed":
            stats["unparsed"] += 1
        for delta in deltas:
            db.insert(ctx.conn, "state_delta", {
                "reward_id": reward_id, "field": delta["field"], "op": delta["op"],
                "value_num": delta["value_num"], "value_text": delta["value_text"],
                "target": delta["target"], "note": delta["note"],
            })
            stats["deltas"] += 1


def ingest_scope(ctx: Ctx, scope: str, rel: str, owner_type: str, category: str,
                 label: str, chara_index: dict[str, str], stats: dict) -> dict:
    """导入一个 scope（characters / supports / scenarios）的全部事件。"""
    data = load_json(rel)
    if data is None:
        return {"status": f"skipped: 缺少 {rel}"}
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    scenario_keys = {str(row[0]) for row in ctx.conn.execute("SELECT scenario_key FROM scenario")}
    owners = 0
    owner_resolved = 0
    chains = 0
    by_category: dict[str, int] = {}

    for owner in sorted(data):
        owners += 1
        owner_id = chara_index.get(slug(owner)) if scope == "characters" else None
        if owner_id:
            owner_resolved += 1
        scenario_key = None
        if scope == "scenarios":
            candidate = SCENARIO_KEY_BY_EN.get(owner)
            scenario_key = candidate if candidate in scenario_keys else None
        chain_uid = None
        chain_seq = 0
        previous_index = 0

        for key in data[owner]:
            info = parse_event_key(key)
            chain_index = info["chain_index"]
            if chain_index is None:
                chain_uid, previous_index = None, 0
            elif chain_index == 1 or chain_uid is None or chain_index != previous_index + 1:
                chain_seq += 1
                chain_uid = f"uaa-chain:{scope}:{owner}:{chain_seq}:{info['title']}"
                previous_index = chain_index
                if chain_index == 1:
                    chains += 1
            else:
                previous_index = chain_index

            event_uid = f"uaa-{scope}:{owner}:c{chain_index or 0}:{info['title']}"
            if info["qualifier"]:
                event_uid += "#" + info["qualifier"]
            locator = f"{rel}#{owner}|{key.replace(chr(10), '/')}"
            used_category = CHAIN_CATEGORY if chain_index else category
            db.upsert(ctx.conn, "event", {
                "event_uid": event_uid,
                "category": used_category,
                "owner_type": owner_type,
                "owner_id": owner_id,
                "owner_name": owner,
                "title": info["title"],
                "title_lang": "en",
                "chain_uid": chain_uid,
                "chain_index": chain_index,
                "turn": None,
                "phase": None,
                "scenario_key": scenario_key,
                "is_approximation": 0,
                "description": description_of(scope, label, info, owner_id, chain_index),
                "source_key": SRC,
                "raw_file_id": ctx.raw_id(rel),
                "raw_locator": locator,
                "server": server,
                "fetched_at": fetched,
            }, ["event_uid"])
            ctx.mark("event", event_uid, SRC, rel, locator)
            stats["events"] += 1
            by_category[used_category] = by_category.get(used_category, 0) + 1

            for option_index, option in enumerate(data[owner][key]):
                parsed = split_option(option if isinstance(option, str) else str(option))
                segments = parsed["segments"] or [{"lines": [], "probability": None,
                                                   "conditions": [], "label": None}]
                choice_id = db.insert(ctx.conn, "event_choice", {
                    "event_id": ctx.conn.execute(
                        "SELECT event_id FROM event WHERE event_uid=?",
                        (event_uid,)).fetchone()["event_id"],
                    "choice_index": option_index + 1,
                    "label": choice_label_of(option_index + 1, segments),
                    "condition_json": (db.jdump({"qualifier": info["qualifier"]})
                                       if info["qualifier"] else None),
                    "probability": None,
                    "source_key": SRC,
                    "fetched_at": fetched,
                })
                stats["choices"] += 1
                write_segments(ctx, choice_id, rel, locator, segments,
                               parsed["random_branch"], stats)
    ctx.conn.commit()
    return {"owners": owners, "events": sum(by_category.values()),
            "owner_id_resolved": owner_resolved, "chains": chains,
            "by_category": dict(sorted(by_category.items()))}


# ------------------------------------------------------------ 技能导入 --

def to_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def ingest_skills(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """写入技能英文名与英文说明，并用国际服 SP 价格与库内 ``skill.sp_cost`` 交叉验证。"""
    data = load_json(REL_SKILLS)
    if data is None:
        return {"status": f"skipped: 缺少 {REL_SKILLS}"}
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    known = {str(row["skill_id"]): row["sp_cost"]
             for row in ctx.conn.execute("SELECT skill_id, sp_cost FROM skill")}
    names = 0
    infos = 0
    cost_same = 0
    cost_differing = 0
    missing: list[str] = []

    for name_en in sorted(data):
        item = data[name_en]
        if not isinstance(item, dict):
            continue
        skill_id = to_int(item.get("id"))
        if skill_id is None:
            continue
        skill_id = str(skill_id)
        locator = f"{REL_SKILLS}#id={skill_id}"
        if skill_id not in known:
            missing.append(skill_id)
            continue
        official_name = item.get("name_en") or name_en
        db.upsert(ctx.conn, "name_entry", {
            "entity_type": "skill", "entity_id": skill_id, "lang": "en",
            "name": official_name, "name_short": None,
            "source_key": SRC, "raw_file_id": ctx.raw_id(REL_SKILLS),
            "raw_locator": locator, "server": server,
            "is_primary": 1, "fetched_at": fetched,
        }, ["entity_type", "entity_id", "lang", "name", "source_key"])
        ctx.mark("name_entry", f"skill:{skill_id}:en", SRC, REL_SKILLS, locator)
        names += 1
        db.insert_or_ignore(ctx.conn, "skill_info_text", {
            "skill_name": official_name,
            "holder": None,
            "description": item.get("desc_en"),
            "rating_text": (f"eval_pt={item['eval_pt']}"
                            if item.get("eval_pt") is not None else None),
            "condition_expr": item.get("condition") or None,
            "detail_text": db.jdump({
                "community_tier": item.get("community_tier"),
                "inherited": item.get("inherited"),
                "icon_id": item.get("icon_id"),
                "precondition": item.get("precondition") or None,
                "upgrade": item.get("upgrade"),
                "downgrade": item.get("downgrade"),
            }),
            "source_key": SRC, "raw_file_id": ctx.raw_id(REL_SKILLS),
            "raw_locator": locator, "server": server, "fetched_at": fetched,
        })
        infos += 1
        db_cost = to_int(known[skill_id])
        uaa_cost = to_int(item.get("cost"))
        if db_cost is None or uaa_cost is None:
            continue
        if db_cost == uaa_cost:
            cost_same += 1
            continue
        cost_differing += 1
        conflicts.add("skill", skill_id, "sp_cost",
                      {SRC: uaa_cost, "umasim/umaai": db_cost},
                      severity="info",
                      resolution="两者都保留：skill.sp_cost 沿用既有日服/国服口径，"
                                 "国际服价格可经 data_conflict 查证",
                      note="技能 SP 价格：国际服 skills.json 的 cost 与库内 sp_cost 不同")
    ctx.conn.commit()
    return {"module_skills": len(data), "names_inserted": names, "info_texts": infos,
            "skill_ids_not_in_db": len(missing), "skill_ids_not_in_db_sample": missing[:10],
            "sp_cost_same": cost_same, "sp_cost_differing": cost_differing}


# ------------------------------------------------------------------ 入口 --

def ingest_all(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """导入国际服事件与技能数据；``raw/`` 缺失时返回空报告而不中断构建。"""
    if not available():
        return {"status": "skipped: raw/uma-android-automation 未抓取"}
    stats = new_stats()
    chara_index = build_chara_index(ctx)
    scopes = {}
    for scope, rel, owner_type, category, label in SCOPES:
        scopes[scope] = ingest_scope(ctx, scope, rel, owner_type, category, label,
                                     chara_index, stats)
    skills = ingest_skills(ctx, conflicts)
    ctx.conn.commit()
    return {"status": "ok", "chara_index_size": len(chara_index),
            "scopes": scopes, "skills": skills, "totals": stats}

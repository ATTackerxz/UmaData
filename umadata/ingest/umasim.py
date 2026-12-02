"""导入 umasim（日服，AGPL-3.0）的结构化数据。

列语义来自上游 Kotlin loader（已随原始数据一并抽取到 raw/umasim/core/.../data/*.kt）：
  * chara.txt        -> CharaLoader.kt        18 列
  * support_card.txt -> SupportCardLoader.kt  62 列（26 基础 + 26 固有）
  * team_member.txt  -> TeamMemberLoader.kt   24 列（后 10 列为适性，上游未读取，语义为推断）
  * race.txt         -> RaceLoader.kt         12 列
  * goal_race.txt    -> GoalRaceLoader.kt
  * training.txt     -> TrainingBase/TrainingInfo
  * skill_data.txt   -> JSON 数组
  * rawData.kt       -> rawCourseData（真实 raceTrackId / courseId）
"""
from __future__ import annotations

import io
import json
import os
import re
import sqlite3

from .. import schema
from ..db import insert, insert_or_ignore, jdump, upsert
from ..paths import RAW_DIR
from ..textutil import read_text_best, to_float, to_int
from .provenance import Ctx

SRC = "umasim"
REL = {
    "chara": "umasim/data/chara.txt",
    "support": "umasim/data/support_card.txt",
    "skill": "umasim/data/skill_data.txt",
    "all_skill_info": "umasim/data/all_skill_info.txt",
    "new_skill_info": "umasim/data/new_skill_info.txt",
    "race": "umasim/data/race.txt",
    "goal_race": "umasim/data/goal_race.txt",
    "team_member": "umasim/data/team_member.txt",
    "training": "umasim/data/training.txt",
    "system_data": "umasim/core/src/commonMain/kotlin/io/github/mee1080/umasim/data/systemData.kt",
    "raw_course": "umasim/race/src/commonMain/kotlin/io/github/mee1080/umasim/race/data/rawData.kt",
    "green_factor": "umasim/data/green_factor.md",
}
SCENARIO_MEMOS = {
    "larc": "umasim/data/larc_memo.md",
    "uaf": "umasim/data/uaf_memo.md",
    "grand_live": "umasim/data/grand_live_memo.md",
    "aoharu": "umasim/data/aoharu_memo.md",
    "climax": "umasim/data/mnt_memo.md",
    "grand_masters": "umasim/data/grand_masters_memo.md",
    "cook": "umasim/data/cook_memo.md",
    "mecha": "umasim/data/mecha_memo.md",
    "mujinto": "umasim/data/mujinto_memo.md",
    "onsen": "umasim/data/onsen_memo.md",
    "ramen": "umasim/data/ramen_memo.md",
    "shuntaisai": "umasim/data/shuntaisai_memo.md",
    "twinkle_legends": "umasim/data/twinkle_legends_memo.md",
    "dreams": "umasim/data/dreams_memo.md",
    "run_up": "umasim/data/run_up_memo.md",
    "skill_popularity": "umasim/data/skill_popularity.md",
}

SUPPORT_STATUS_FIELDS = (
    "friend", "motivation", "speed_bonus", "stamina_bonus", "power_bonus",
    "guts_bonus", "wisdom_bonus", "training_effect",
    "initial_speed", "initial_stamina", "initial_power", "initial_guts", "initial_wisdom",
    "initial_relation", "race_bonus", "fan_bonus", "hint_level", "hint_frequency",
    "specialty_rate", "event_recovery", "event_effect", "failure_rate", "hp_cost",
    "skill_pt_bonus", "wisdom_friend_recovery", "initial_skill_pt",
)
assert len(SUPPORT_STATUS_FIELDS) == 26

# team_member.txt 尾部 10 列适性顺序（上游 loader 未使用，顺序由数据交叉推断得出，
# 详见 docs/DATA_DICTIONARY.md）
APTITUDE_ORDER = ("turf", "dirt", "short", "mile", "middle", "long",
                  "nige", "senko", "sashi", "oikomi")

GRADE_MAP = {100: "G1", 200: "G2", 300: "G3", 400: "OP", 700: "Pre-OP", 900: "DEBUT"}


def grade_from_code(code: int) -> str:
    if code < 100:
        return "UNKNOWN"
    if code < 200:
        return "G1"
    if code < 300:
        return "G2"
    if code < 400:
        return "G3"
    if code < 500:
        return "OP"
    if code < 800:
        return "Pre-OP"
    if code < 1000:
        return "DEBUT"
    return "UNKNOWN"


def ground_of(text: str) -> tuple[str, int | None]:
    if text == "芝":
        return "TURF", 1
    if text == "ダート":
        return "DIRT", 2
    return "UNKNOWN", None


def distance_type_of(distance: int) -> str:
    if distance <= 1400:
        return "short"
    if distance <= 1800:
        return "mile"
    if distance <= 2400:
        return "middle"
    return "long"


def _lines(ctx: Ctx, key: str) -> tuple[list[list[str]], str]:
    rel = REL[key]
    path = os.path.join(RAW_DIR, rel)
    text = read_text_best(path)
    rows = []
    for idx, line in enumerate(text.split("\n"), start=1):
        line = line.strip()
        if not line:
            continue
        rows.append((idx, line.split("\t")))
    return rows, rel


def _as_text(value):
    """上游部分字段可能是字符串或字符串列表，统一转为可入库文本。"""
    if value is None or isinstance(value, str):
        return value
    return jdump(value)


def add_name(ctx: Ctx, entity_type: str, entity_id, lang: str, name: str,
             rel_path: str | None, raw_locator: str | None, short: str | None = None) -> None:
    if not name:
        return
    from ..textutil import script_of
    insert_or_ignore(ctx.conn, "name_entry", {
        "entity_type": entity_type,
        "entity_id": str(entity_id),
        "lang": lang,
        "name": name,
        "name_short": short,
        "script": script_of(name),
        "source_key": SRC,
        "raw_file_id": ctx.raw_id(rel_path) if rel_path else None,
        "raw_locator": raw_locator,
        "server": ctx.server(SRC),
        "is_primary": 1 if lang == "ja" else 0,
        "fetched_at": ctx.fetched_at(SRC),
    })


def strip_bracket(name: str) -> str:
    m = re.match(r"^\[[^\]]*\]\s*(.*)$", name)
    return m.group(1) if m else name


# ------------------------------------------------------------------ 马娘 --

def ingest_chara(ctx: Ctx) -> dict:
    rows, rel = _lines(ctx, "chara")
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    variant_ids: set[int] = set()
    chara_ids: set[int] = set()
    name_to_variant: dict[str, int] = {}
    conn_star_range: dict[int, tuple[int, int]] = {}
    for lineno, cols in rows:
        if len(cols) < 18:
            continue
        variant_id = to_int(cols[0])
        chara_id = to_int(cols[2])
        if variant_id is None or chara_id is None:
            continue
        star = to_int(cols[4], 0)
        awakening = to_int(cols[5], 0)
        loc = f"{rel}#L{lineno}"
        variant_ids.add(variant_id)
        chara_ids.add(chara_id)
        insert_or_ignore(ctx.conn, "uma", {"chara_id": chara_id, "data_status": "ok"})
        prev = conn_star_range.get(variant_id)
        lo = star if prev is None else min(prev[0], star)
        hi = star if prev is None else max(prev[1], star)
        conn_star_range[variant_id] = (lo, hi)
        upsert(ctx.conn, "uma_variant", {
            "variant_id": variant_id, "chara_id": chara_id,
            "rarity": lo, "max_star": hi,
            "image_color": cols[17] or None,
            "source_key": SRC, "raw_file_id": rid, "server": server, "fetched_at": fetched,
        }, ["variant_id"])
        upsert(ctx.conn, "uma_variant_status", {
            "variant_id": variant_id, "star": star, "awakening": awakening,
            "speed": to_int(cols[11]), "stamina": to_int(cols[12]),
            "power": to_int(cols[13]), "guts": to_int(cols[14]), "wisdom": to_int(cols[15]),
            "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
            "server": server, "fetched_at": fetched,
        }, ["variant_id", "star", "awakening", "source_key"])
        upsert(ctx.conn, "uma_growth", {
            "variant_id": variant_id, "star": star, "awakening": awakening,
            "speed_bonus": to_int(cols[6]), "stamina_bonus": to_int(cols[7]),
            "power_bonus": to_int(cols[8]), "guts_bonus": to_int(cols[9]),
            "wisdom_bonus": to_int(cols[10]),
            "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
            "server": server, "fetched_at": fetched,
        }, ["variant_id", "star", "awakening", "source_key"])
        for skill_name in [s.strip() for s in cols[16].split(",") if s.strip()]:
            insert_or_ignore(ctx.conn, "uma_skill_hint", {
                "variant_id": variant_id, "star": star, "awakening": awakening,
                "skill_name": skill_name,
                "lang": "ja", "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            })
        add_name(ctx, "uma_variant", variant_id, "ja", cols[1], rel, loc,
                 short=strip_bracket(cols[1]))
        add_name(ctx, "uma", chara_id, "ja", cols[3], rel, loc)
        name_to_variant[cols[1]] = variant_id
        ctx.mark("uma_variant", variant_id, SRC, rel, loc)
    ctx.conn.commit()
    return {"variants": len(variant_ids), "charas": len(chara_ids),
            "rows": len(rows), "name_to_variant": name_to_variant, "rel": rel,
            "raw_file_id": rid}


# --------------------------------------------------------------- 支援卡 --

def ingest_support_card(ctx: Ctx, chara_name_to_id: dict[str, int]) -> dict:
    rows, rel = _lines(ctx, "support")
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    cards: set[int] = set()
    level_count = 0
    for lineno, cols in rows:
        if len(cols) < 60:
            continue
        card_id = to_int(cols[0])
        if card_id is None:
            continue
        loc = f"{rel}#L{lineno}"
        cards.add(card_id)
        type_name = cols[6]
        card_type = schema.CARD_TYPE_BY_NAME.get(type_name)
        chara_name = cols[2]
        chara_id = chara_name_to_id.get(chara_name)
        existing = ctx.conn.execute(
            "SELECT max_level_min, max_level_max, chara_id, card_type_raw FROM support_card WHERE card_id=?",
            (card_id,)).fetchone()
        max_level = to_int(cols[5])
        upsert(ctx.conn, "support_card", {
            "card_id": card_id,
            "chara_id": chara_id or (existing["chara_id"] if existing else None),
            "rarity": to_int(cols[3]),
            "card_type": card_type or (existing["card_type_raw"] if existing else None),
            "card_type_raw": type_name,
            "max_level_min": min(existing["max_level_min"], max_level) if existing and existing["max_level_min"] is not None else max_level,
            "max_level_max": max(existing["max_level_max"] or 0, max_level or 0) if existing else max_level,
            "server": server, "fetched_at": fetched,
        }, ["card_id"])
        base = cols[7:33]
        uniq = cols[33:59]
        row = {"card_id": card_id, "limit_break": to_int(cols[4], 0),
               "max_level": max_level, "rarity": to_int(cols[3]),
               "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
               "server": server, "fetched_at": fetched}
        for field, raw in zip(SUPPORT_STATUS_FIELDS, base):
            row[field] = to_int(raw)
        for field, raw in zip(SUPPORT_STATUS_FIELDS, uniq):
            row["u_" + field] = to_int(raw)
        upsert(ctx.conn, "support_card_level", row, ["card_id", "limit_break", "source_key"])
        level_count += 1
        for skill_name in [s.strip() for s in cols[59].split(",") if s.strip()]:
            insert_or_ignore(ctx.conn, "support_card_skill", {
                "card_id": card_id, "skill_name": skill_name, "lang": "ja",
                "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            })
        if len(cols) > 60 and cols[60].strip():
            for part in cols[60].split(","):
                if ":" not in part:
                    continue
                stype, sval = part.split(":", 1)
                insert_or_ignore(ctx.conn, "support_card_hint_status", {
                    "card_id": card_id,
                    "status_type": schema.CARD_TYPE_BY_NAME.get(stype.strip(), stype.strip()),
                    "value": to_int(sval),
                    "source_key": SRC, "raw_file_id": rid,
                    "server": server, "fetched_at": fetched,
                })
        add_name(ctx, "support_card", card_id, "ja", cols[1], rel, loc, short=chara_name)
        ctx.mark("support_card_level", f"{card_id}:{row['limit_break']}", SRC, rel, loc)
    ctx.conn.commit()
    return {"cards": len(cards), "levels": level_count, "rel": rel}


# ----------------------------------------------------------------- 技能 --

def ingest_skills(ctx: Ctx) -> dict:
    rel = REL["skill"]
    path = os.path.join(RAW_DIR, rel)
    data = json.loads(read_text_best(path))
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    for idx, item in enumerate(data):
        skill_id = str(item.get("id"))
        loc = f"{rel}#item{idx}"
        upsert(ctx.conn, "skill", {
            "skill_id": skill_id,
            "group_id": item.get("group"),
            "rarity": item.get("rarity"),
            "skill_type": item.get("type"),
            "sp_cost": item.get("sp"),
            "activate_lot": item.get("activateLot"),
            "holder": item.get("holder"),
            "description": _as_text(item.get("description")),
            "info_json": jdump(item.get("info")),
            "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
            "server": server, "fetched_at": fetched,
        }, ["skill_id"])
        add_name(ctx, "skill", skill_id, "ja", item.get("name") or "", rel, loc)
        for inv in item.get("invokes") or []:
            insert_or_ignore(ctx.conn, "skill_invoke", {
                "skill_id": skill_id,
                "invoke_index": inv.get("index"),
                "conditions_json": jdump(inv.get("conditions")),
                "effects_json": jdump(inv.get("effects")),
                "duration": to_float(inv.get("duration")),
                "source_key": SRC, "fetched_at": fetched,
            })
        ctx.mark("skill", skill_id, SRC, rel, loc)
    ctx.conn.commit()

    info_count = 0
    for key in ("all_skill_info", "new_skill_info"):
        rel2 = REL[key]
        path2 = os.path.join(RAW_DIR, rel2)
        if not os.path.isfile(path2):
            continue
        text = read_text_best(path2)
        blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]
        for bidx, block in enumerate(blocks):
            lines = [l for l in block.split("\n") if l.strip()]
            if len(lines) < 2:
                continue
            rating = next((l for l in lines if l.startswith("評価点")), None)
            cond = next((l for l in lines if l.startswith("->")), None)
            detail = next((l for l in lines if l.startswith("「")), None)
            insert_or_ignore(ctx.conn, "skill_info_text", {
                "skill_name": lines[0].strip(),
                "holder": lines[1].strip() if len(lines) > 1 else None,
                "description": lines[2].strip() if len(lines) > 2 else None,
                "rating_text": rating,
                "condition_expr": cond[2:].strip() if cond else None,
                "detail_text": detail or block,
                "source_key": SRC, "raw_file_id": ctx.raw_id(rel2),
                "raw_locator": f"{rel2}#block{bidx}",
                "server": server, "fetched_at": fetched,
            })
            info_count += 1
    ctx.conn.commit()
    return {"skills": len(data), "info_blocks": info_count, "rel": rel}


# ----------------------------------------------------------------- 比赛 --

def derive_race_rows(ctx: Ctx) -> tuple[list[dict], str]:
    """按上游 RaceLoader.kt 的公式把 race.txt 展开为 (年份, 回合) 粒度的比赛行。"""
    rows, rel = _lines(ctx, "race")
    out = []
    for lineno, cols in rows:
        if len(cols) < 12:
            continue
        turn_offset = to_int(cols[4], 0) * 2 + to_int(cols[5], 0) - 2
        for year in (1, 2, 3):
            if cols[year] != "1":
                continue
            turn = year * 24 - 24 + turn_offset
            ground, ground_code = ground_of(cols[10])
            distance = to_int(cols[9])
            grade_code = to_int(cols[8])
            out.append({
                "turn": turn, "year": year, "name_ja": cols[0],
                "need_fan": to_int(cols[6]), "get_fan": to_int(cols[7]),
                "grade_code": grade_code, "grade": grade_from_code(grade_code),
                "distance": distance, "distance_type": distance_type_of(distance or 0),
                "ground": ground, "ground_code": ground_code,
                "course_name_ja": cols[11],
                "raw_locator": f"{rel}#L{lineno}",
            })
    return out, rel


def ingest_races(ctx: Ctx) -> dict:
    rows, rel = derive_race_rows(ctx)
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    uid_by_key: dict[tuple, str] = {}
    per_turn_seq: dict[int, int] = {}
    for row in sorted(rows, key=lambda r: (r["turn"], r["name_ja"])):
        key = (row["turn"], row["name_ja"], row["distance"], row["ground"])
        if key in uid_by_key:
            continue
        per_turn_seq[row["turn"]] = per_turn_seq.get(row["turn"], 0) + 1
        race_uid = f"R{row['turn']:03d}-{per_turn_seq[row['turn']]:02d}"
        uid_by_key[key] = race_uid
        row["race_uid"] = race_uid
        upsert(ctx.conn, "race", {
            "race_uid": race_uid, "turn": row["turn"],
            "grade_code": row["grade_code"], "grade": row["grade"],
            "distance": row["distance"], "distance_type": row["distance_type"],
            "ground": row["ground"], "ground_code": row["ground_code"],
            "course_name": row["course_name_ja"],
            "need_fan": row["need_fan"], "get_fan": row["get_fan"],
            "id_synthesized": 1,
            "source_key": SRC, "raw_file_id": rid, "raw_locator": row["raw_locator"],
            "server": server, "fetched_at": fetched,
        }, ["race_uid"])
        insert_or_ignore(ctx.conn, "race_variant", {
            "race_uid": race_uid, "source_key": SRC,
            "external_id": None, "time_label": None,
            "direction": None, "inner_outer": None,
            "raw_locator": row["raw_locator"], "server": server, "fetched_at": fetched,
        })
        add_name(ctx, "race", race_uid, "ja", row["name_ja"], rel, row["raw_locator"])
        ctx.mark("race", race_uid, SRC, rel, row["raw_locator"])
    ctx.conn.commit()
    return {"races": len(uid_by_key), "rel": rel, "uid_by_key": uid_by_key}


def ingest_goal_races(ctx: Ctx, uid_by_key: dict[tuple, str]) -> dict:
    rows, rel = _lines(ctx, "goal_race")
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    total = linked = unlinked = 0
    for lineno, cols in rows:
        if len(cols) < 2:
            continue
        chara_id = to_int(cols[0])
        if chara_id is None:
            continue
        insert_or_ignore(ctx.conn, "uma", {"chara_id": chara_id, "data_status": "ok"})
        loc = f"{rel}#L{lineno}"
        for gidx, part in enumerate(cols[1].split(","), start=1):
            fields = part.split(":")
            turn = to_int(fields[0])
            if turn is None:
                continue
            total += 1
            if len(fields) == 1:
                name = {74: "URAファイナルズ予選", 76: "URAファイナルズ準決勝",
                        78: "URAファイナルズ決勝"}.get(turn)
                need, get = 0, {74: 7000, 76: 10000, 78: 30000}.get(turn, 0)
                grade_code, distance, ground = None, 1200, "UNKNOWN"
                ground_code = None
            else:
                name = fields[1]
                need = to_int(fields[2])
                get = to_int(fields[3])
                grade_code = to_int(fields[4])
                distance = to_int(fields[5])
                ground, ground_code = ground_of(fields[6]) if len(fields) > 6 else ("UNKNOWN", None)
            race_uid = uid_by_key.get((turn, name, distance, ground))
            if race_uid:
                linked += 1
            else:
                unlinked += 1
            insert_or_ignore(ctx.conn, "uma_goal", {
                "chara_id": chara_id, "goal_index": gidx, "turn": turn,
                "race_uid": race_uid, "race_name": name,
                "need_fan": need, "get_fan": get,
                "grade_code": grade_code, "grade": grade_from_code(grade_code) if grade_code else None,
                "distance": distance,
                "distance_type": distance_type_of(distance) if distance else None,
                "ground": ground,
                "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            })
    ctx.conn.commit()
    return {"goals": total, "linked": linked, "unlinked": unlinked, "rel": rel}


# ------------------------------------------------------- 适性（队伍成员） --

def ingest_team_members(ctx: Ctx, chara_ja_to_id: dict[str, int]) -> dict:
    rows, rel = _lines(ctx, "team_member")
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    count = with_chara = 0
    for lineno, cols in rows:
        if len(cols) < 24:
            continue
        member_id = to_int(cols[0])
        chara_name = cols[1]
        loc = f"{rel}#L{lineno}"
        apt = [to_int(v) for v in cols[14:24]]
        chara_id = chara_ja_to_id.get(chara_name)
        if chara_id:
            with_chara += 1
        row = {
            "subject_type": "uma" if chara_id else "team_member",
            "subject_id": chara_id or member_id,
            "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
            "server": server, "fetched_at": fetched,
        }
        for name, value in zip(APTITUDE_ORDER, apt):
            row[f"{name}_rank"] = value
            row[f"{name}_rank_text"] = schema.APTITUDE_RANK.get(value)
        upsert(ctx.conn, "uma_aptitude", row, ["subject_type", "subject_id", "source_key"])
        count += 1
    ctx.conn.commit()
    return {"rows": count, "matched_to_chara": with_chara, "rel": rel}


# ----------------------------------------------------------------- 训练 --

def ingest_training(ctx: Ctx) -> dict:
    rows, rel = _lines(ctx, "training")
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    type_map = {"S": "speed", "H": "stamina", "P": "power", "G": "guts", "W": "wisdom"}
    count = 0
    for lineno, cols in rows:
        if len(cols) < 10:
            continue
        stype = type_map.get(cols[0])
        if not stype:
            continue
        loc = f"{rel}#L{lineno}"
        insert_or_ignore(ctx.conn, "training_base", {
            "status_type": stype, "level": to_int(cols[1]),
            "speed": to_int(cols[3]), "stamina": to_int(cols[4]),
            "power": to_int(cols[5]), "guts": to_int(cols[6]), "wisdom": to_int(cols[7]),
            "skill_pt": to_int(cols[8]), "hp_cost": to_int(cols[9]),
            "failure_rate": None,
            "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
            "server": server, "fetched_at": fetched,
        })
        count += 1
    ctx.conn.commit()
    return {"rows": count, "rel": rel}


# --------------------------------------------------- 场地 / 赛道（真实ID） --

def ingest_courses(ctx: Ctx) -> dict:
    rel = REL["raw_course"]
    path = os.path.join(RAW_DIR, rel)
    text = read_text_best(path)
    m = re.search(r'rawCourseData\s*=\s*"""\s*(\{.*?\})\s*"""', text, re.S)
    if not m:
        return {"tracks": 0, "courses": 0, "rel": rel, "error": "rawCourseData not found"}
    data = json.loads(m.group(1))
    rid = ctx.raw_id(rel)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    tracks = courses = 0
    for track_id_str, track in data.items():
        track_id = to_int(track_id_str)
        upsert(ctx.conn, "track", {
            "track_id": track_id, "name": track.get("name"), "name_lang": "ja",
            "source_key": SRC, "raw_file_id": rid, "server": server, "fetched_at": fetched,
        }, ["track_id"])
        add_name(ctx, "track", track_id, "ja", track.get("name") or "", rel, f"{rel}#track{track_id}")
        tracks += 1
        for course_id_str, course in (track.get("courses") or {}).items():
            course_id = to_int(course_id_str)
            upsert(ctx.conn, "course", {
                "course_id": course_id, "track_id": track_id, "name": course.get("name"),
                "distance": course.get("distance"), "distance_type": course.get("distanceType"),
                "surface": course.get("surface"), "turn_direction": course.get("turn"),
                "lane_max": course.get("laneMax"),
                "finish_time_min": to_float(course.get("finishTimeMin")),
                "finish_time_max": to_float(course.get("finishTimeMax")),
                "corners_json": jdump(course.get("corners")),
                "straights_json": jdump(course.get("straights")),
                "slopes_json": jdump(course.get("slopes")),
                "course_set_status_json": jdump(course.get("courseSetStatus")),
                "tight_track": course.get("tightTrack"), "run_up": course.get("runUp"),
                "source_key": SRC, "raw_file_id": rid,
                "server": server, "fetched_at": fetched,
            }, ["course_id"])
            courses += 1
    ctx.conn.commit()
    return {"tracks": tracks, "courses": courses, "rel": rel}


# ------------------------------------------- 效果枚举 / 因子 / 剧本文档 --

_EFFECT_RE = re.compile(r"^\s*(\d+)\s+to\s+\"([^\"]+)\"")


def ingest_status_effects(ctx: Ctx) -> dict:
    rel = REL["system_data"]
    path = os.path.join(RAW_DIR, rel)
    if not os.path.isfile(path):
        return {"effects": 0, "rel": rel, "error": "missing"}
    text = read_text_best(path)
    rid = ctx.raw_id(rel)
    fetched = ctx.fetched_at(SRC)
    count = 0
    for block_name, category in (("supportEffectName", "support_effect"),
                                 ("skillEffectName", "skill_effect")):
        m = re.search(re.escape(block_name) + r"\s*=\s*mapOf\((.*?)\n\)", text, re.S)
        if not m:
            continue
        for line in m.group(1).split("\n"):
            em = _EFFECT_RE.match(line)
            if not em:
                continue
            eid, name = int(em.group(1)), em.group(2)
            key = f"{category}:{eid}"
            upsert(ctx.conn, "status_effect", {
                "effect_key": key, "effect_id": eid, "category": category,
                "name_ja": name, "name_cn": None,
                "source_key": SRC, "raw_file_id": rid, "fetched_at": fetched,
            }, ["effect_key"])
            count += 1
    ctx.conn.commit()
    return {"effects": count, "rel": rel}


def ingest_green_factors(ctx: Ctx, name_to_variant: dict[str, int]) -> dict:
    rel = REL["green_factor"]
    path = os.path.join(RAW_DIR, rel)
    if not os.path.isfile(path):
        return {"rows": 0, "rel": rel, "error": "missing"}
    text = read_text_best(path)
    rid = ctx.raw_id(rel)
    fetched = ctx.fetched_at(SRC)
    col_types = ("speed", "stamina", "power", "guts", "wisdom")
    count = variants = 0
    for lineno, line in enumerate(text.split("\n"), start=1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not cells[0] or cells[0].startswith(":") or "育成ウマ娘" in cells[0]:
            continue
        variant_name = cells[0]
        variant_id = name_to_variant.get(variant_name)
        if variant_id:
            variants += 1
        for col, value in zip(col_types, cells[1:6]):
            insert_or_ignore(ctx.conn, "factor_value", {
                "variant_id": variant_id, "variant_name": variant_name,
                "status_type": col, "value": to_int(value), "lang": "ja",
                "source_key": SRC, "raw_file_id": rid,
                "raw_locator": f"{rel}#L{lineno}", "fetched_at": fetched,
            })
            count += 1
    insert_or_ignore(ctx.conn, "factor", {
        "factor_key": "green_factor_max_total", "kind": "green",
        "name": "緑因子の最大値上昇性能", "lang": "ja", "grade": None,
        "description": "绿因子上限上升值（4 种模式按☆数加权随机），表中为 4 模式合计值。",
        "source_key": SRC, "raw_file_id": rid, "raw_locator": f"{rel}#L1",
        "fetched_at": fetched,
    })
    ctx.conn.commit()
    return {"rows": count, "variants_matched": variants, "rel": rel}


#: 摘要中保留的原文标题条数上限（只取标题文本，作为章节索引，不复制正文）
MEMO_SUMMARY_HEADING_LIMIT = 40

MEMO_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
MEMO_LIST_RE = re.compile(r"^\s*[-*+]\s+")


def summarize_memo(conn, text: str, title: str, rel: str, scope_key: str) -> str:
    """把 AGPL 剧本 memo 压成「摘要 + 来源指针」，数据库内不保存正文。

    umasim 采用 AGPL-3.0-or-later，``data/*_memo.md`` 是成体系的日文说明文档。
    这里只保留可溯源的结构性摘要：内容规模统计、章节标题索引、原文指针与
    许可证声明。正文仍在 ``raw/`` 快照内（含 sha256），需要时按指针查阅，
    避免把受 AGPL 约束的全文二次分发进数据库。
    """
    lines = text.split("\n")
    headings = []
    table_rows = 0
    list_items = 0
    for line in lines:
        m = MEMO_HEADING_RE.match(line)
        if m:
            headings.append("%s %s" % (m.group(1), m.group(2)))
            continue
        if line.lstrip().startswith("|"):
            table_rows += 1
        elif MEMO_LIST_RE.match(line):
            list_items += 1

    raw_row = conn.execute(
        "SELECT sha256, bytes FROM raw_file WHERE rel_path=?", (rel,)).fetchone()
    src_row = conn.execute(
        "SELECT upstream_url, branch, commit_sha, license FROM source "
        "WHERE source_key=?", (SRC,)).fetchone()
    sha = raw_row["sha256"] if raw_row else None
    size = raw_row["bytes"] if raw_row else len(text.encode("utf-8"))
    license_name = src_row["license"] if src_row else "AGPL-3.0-or-later"
    upstream = src_row["upstream_url"] if src_row else "https://github.com/mee1080/umasim"
    branch = src_row["branch"] if src_row else None
    commit = src_row["commit_sha"] if src_row else None

    shown = headings[:MEMO_SUMMARY_HEADING_LIMIT]
    more = len(headings) - len(shown)
    parts = [
        "【%s 摘要｜本库不保存正文】" % license_name,
        "主题：%s 剧本/机制说明（%s）" % (scope_key, title),
        "原文语言：日语",
        "原文指针：raw/%s（本地快照，未修改）" % rel,
        "上游来源：%s%s%s" % (
            upstream,
            "（分支 %s）" % branch if branch else "",
            "，commit %s" % commit if commit else ""),
        "许可证：%s —— 正文不在本库内复制或再分发；需要全文时请按上述指针"
        "查阅本地 raw/ 快照或上游仓库，并遵循该许可证。" % license_name,
        "完整性：sha256=%s，%d 字节，%d 字符，%d 行" % (sha, size, len(text), len(lines)),
        "内容规模：%d 个标题、%d 个表格行、%d 个列表项" % (
            len(headings), table_rows, list_items),
    ]
    if shown:
        parts.append("章节索引（原文标题，最多 %d 条）：" % MEMO_SUMMARY_HEADING_LIMIT)
        parts.extend("  - %s" % h for h in shown)
        if more > 0:
            parts.append("  - …（另有 %d 个标题见原文）" % more)
    else:
        parts.append("章节索引：原文无 Markdown 标题，内容以表格/正文为主，详见原文指针。")
    return "\n".join(parts)


def ingest_scenario_docs(ctx: Ctx) -> dict:
    root = RAW_DIR
    fetched = ctx.fetched_at(SRC)
    count = 0
    for scope_key, rel in SCENARIO_MEMOS.items():
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        text = read_text_best(path)
        title = os.path.basename(rel)
        upsert(ctx.conn, "scenario", {
            "scenario_key": scope_key, "total_turn": None,
            "source_key": SRC, "fetched_at": fetched,
            "notes": f"机制说明见 doc_note(scope='scenario', scope_key='{scope_key}')"
                     f"（{SRC} 为 AGPL，仅存摘要），原文 {rel}",
        }, ["scenario_key"])
        upsert(ctx.conn, "doc_note", {
            "scope": "scenario", "scope_key": scope_key,
            "title": title, "lang": "ja",
            "content": summarize_memo(ctx.conn, text, title, rel, scope_key),
            "source_key": SRC, "raw_file_id": ctx.raw_id(rel),
            "raw_locator": rel, "fetched_at": fetched,
        }, ["scope", "scope_key", "source_key"])
        count += 1
    ctx.conn.commit()
    return {"docs": count}


# ------------------------------------------------------------------ 入口 --

def ingest_all(ctx: Ctx) -> dict:
    chara = ingest_chara(ctx)
    chara_ja_to_id: dict[str, int] = {}
    for row in ctx.conn.execute(
            "SELECT entity_id, name FROM name_entry WHERE entity_type='uma' AND lang='ja'"):
        chara_ja_to_id[row["name"]] = int(row["entity_id"])
    cards = ingest_support_card(ctx, chara_ja_to_id)
    skills = ingest_skills(ctx)
    races = ingest_races(ctx)
    goals = ingest_goal_races(ctx, races["uid_by_key"])
    team = ingest_team_members(ctx, chara_ja_to_id)
    training = ingest_training(ctx)
    courses = ingest_courses(ctx)
    effects = ingest_status_effects(ctx)
    green = ingest_green_factors(ctx, chara["name_to_variant"])
    docs = ingest_scenario_docs(ctx)
    return {
        "chara": {k: v for k, v in chara.items() if k != "name_to_variant"},
        "support_card": cards, "skills": skills,
        "races": {k: v for k, v in races.items() if k != "uid_by_key"},
        "goals": goals, "team_members": team, "training": training,
        "courses": courses, "status_effects": effects,
        "green_factors": green, "scenario_docs": docs,
    }

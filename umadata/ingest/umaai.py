"""导入 UmaAi（国服视角，MIT）的 umaDB.json / cardDB.json / GameConstants。

三个分支覆盖不同剧本与数据版本：
  * UmaAi-LArc  -> 凯旋门（LArc）剧本，TOTAL_TURN=67，umaDB 名称为罗马音
  * UmaAi-UAF   -> UAF（Ready GO!）剧本，TOTAL_TURN=78，名称为简体中文
  * UmaAi-master-> 机械马娘（Mecha）剧本，TOTAL_TURN=78，名称为简体中文，数据量最大

语言判定不依赖分支，而是按字符串书写系统逐值判断（同一分支内也可能混用日/中）。
"""
from __future__ import annotations

import json
import os
import re
import sqlite3

from .. import schema
from ..db import insert_or_ignore, jdump, upsert
from ..paths import RAW_DIR
from ..textutil import read_text, script_of, to_float, to_int
from . import cppconst
from .provenance import Ctx

BRANCHES = (
    {"dir": "UmaAi-LArc", "source_key": "umaai-larc", "scenario_key": "larc"},
    {"dir": "UmaAi-UAF", "source_key": "umaai-uaf", "scenario_key": "uaf"},
    {"dir": "UmaAi-master", "source_key": "umaai-master", "scenario_key": "mecha"},
)

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
FIVE = ("speed", "stamina", "power", "guts", "wisdom")

CARD_VALUE_FIELDS = {
    "youQing": "you_qing",
    "ganJing": "gan_jing",
    "initialJiBan": "initial_jiban",
    "hintProbIncrease": "hint_prob_increase",
    "deYiLv": "de_yi_lv",
    "hintLevel": "hint_level",
    "saiHou": "sai_hou",
    "wizVitalBonus": "wiz_vital_bonus",
    "eventRecoveryAmountUp": "event_recovery_amount_up",
    "eventEffectUp": "event_effect_up",
}


def lang_of(text: str, source_server: str) -> str:
    script = script_of(text or "")
    if script == "kana":
        return "ja"
    if script == "han":
        return "zh-CN" if source_server == "cn" else "ja"
    if script == "latin":
        return "en"
    return "unknown"


def normalize_turn(value: int) -> int:
    """UmaAi 支持 >1000 的 年月半月 编码（见 UmaData.h），统一转成回合序号。"""
    if value is None:
        return value
    if value < 1000:
        return value
    year = value // 1000 - 1
    month = (value % 1000) // 10 - 1
    half = value % 10 - 1
    return year * 24 + month * 2 + half


def _add_name(ctx: Ctx, source_key: str, entity_type: str, entity_id, name: str,
              rel: str, loc: str, short: str | None = None) -> str | None:
    if not name:
        return None
    lang = lang_of(name, ctx.server(source_key))
    insert_or_ignore(ctx.conn, "name_entry", {
        "entity_type": entity_type, "entity_id": str(entity_id), "lang": lang,
        "name": name, "name_short": short, "script": script_of(name),
        "source_key": source_key, "raw_file_id": ctx.raw_id(rel), "raw_locator": loc,
        "server": ctx.server(source_key),
        "is_primary": 1 if lang == "zh-CN" else 0,
        "fetched_at": ctx.fetched_at(source_key),
    })
    return lang


def ingest_uma_db(ctx: Ctx, branch: dict) -> dict:
    source_key = branch["source_key"]
    rel = f"{branch['dir']}/db/umaDB.json"
    path = os.path.join(RAW_DIR, branch["dir"], "db", "umaDB.json")
    text, _enc = read_text(path)
    data = json.loads(text)
    rid = ctx.raw_id(rel)
    server = ctx.server(source_key)
    fetched = ctx.fetched_at(source_key)
    variants = 0
    flags = 0
    free_races = 0
    for key, item in sorted(data.items(), key=lambda kv: int(kv[0])):
        variant_id = to_int(item.get("gameId"), to_int(key))
        if variant_id is None:
            continue
        chara_id = variant_id // 100
        star = to_int(item.get("star"), 0)
        loc = f"{rel}#{key}"
        insert_or_ignore(ctx.conn, "uma", {"chara_id": chara_id, "data_status": "ok"})
        upsert(ctx.conn, "uma_variant", {
            "variant_id": variant_id, "chara_id": chara_id,
            "rarity": star, "max_star": star, "image_color": None,
            "source_key": source_key, "raw_file_id": rid,
            "server": server, "fetched_at": fetched,
        }, ["variant_id"])
        initial = item.get("fiveStatusInitial") or []
        if len(initial) == 5:
            upsert(ctx.conn, "uma_variant_status", {
                "variant_id": variant_id, "star": star, "awakening": 0,
                **{f: to_int(v) for f, v in zip(FIVE, initial)},
                "source_key": source_key, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            }, ["variant_id", "star", "awakening", "source_key"])
        bonus = item.get("fiveStatusBonus") or []
        if len(bonus) == 5:
            upsert(ctx.conn, "uma_growth", {
                "variant_id": variant_id, "star": star, "awakening": 0,
                **{f"{f}_bonus": to_int(v) for f, v in zip(FIVE, bonus)},
                "source_key": source_key, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            }, ["variant_id", "star", "awakening", "source_key"])
        for field, flag in (("races", "race"), ("preferRaces", "prefer_race"),
                            ("preferReds", "red")):
            for raw_turn in item.get(field) or []:
                turn = normalize_turn(to_int(raw_turn))
                if turn is None:
                    continue
                insert_or_ignore(ctx.conn, "uma_turn_flag", {
                    "variant_id": variant_id, "turn": turn, "raw_turn": to_int(raw_turn),
                    "flag": flag, "source_key": source_key, "raw_file_id": rid,
                    "server": server, "fetched_at": fetched,
                })
                flags += 1
        for fr in item.get("freeRaces") or []:
            insert_or_ignore(ctx.conn, "uma_free_race", {
                "variant_id": variant_id,
                "start_turn": normalize_turn(to_int(fr.get("startTurn"))),
                "end_turn": normalize_turn(to_int(fr.get("endTurn"))),
                "required_count": to_int(fr.get("count")),
                "source_key": source_key, "raw_file_id": rid,
                "server": server, "fetched_at": fetched,
            })
            free_races += 1
        name = item.get("name") or ""
        short = None
        m = re.match(r"^\[([^\]]*)\]\s*(.*)$", name)
        if m:
            short = m.group(2)
        _add_name(ctx, source_key, "uma_variant", variant_id, name, rel, loc, short=short)
        if short:
            _add_name(ctx, source_key, "uma", chara_id, short, rel, loc)
        ctx.mark("uma_variant", variant_id, source_key, rel, loc)
        variants += 1
    ctx.conn.commit()
    return {"variants": variants, "turn_flags": flags, "free_races": free_races, "rel": rel}


def ingest_card_db(ctx: Ctx, branch: dict) -> dict:
    source_key = branch["source_key"]
    rel = f"{branch['dir']}/db/cardDB.json"
    path = os.path.join(RAW_DIR, branch["dir"], "db", "cardDB.json")
    text, _enc = read_text(path)
    data = json.loads(text)
    rid = ctx.raw_id(rel)
    server = ctx.server(source_key)
    fetched = ctx.fetched_at(source_key)
    cards = levels = 0
    level_cn_columns = {row[1] for row in ctx.conn.execute(
        "SELECT 1, name FROM pragma_table_info('support_card_level_cn')").fetchall()}
    for key, item in sorted(data.items(), key=lambda kv: int(kv[0])):
        card_id = to_int(item.get("cardId"), to_int(key))
        if card_id is None:
            continue
        loc = f"{rel}#{key}"
        chara_id = to_int(item.get("charaId"))
        if chara_id is not None:
            insert_or_ignore(ctx.conn, "uma", {"chara_id": chara_id, "data_status": "ok"})
        upsert(ctx.conn, "support_card", {
            "card_id": card_id,
            "chara_id": chara_id,
            "rarity": to_int(item.get("rarity")),
            "card_type": None,
            "card_type_raw": str(item.get("cardType")),
            "unique_effect_type": to_int(item.get("uniqueEffectType")),
            "unique_effect_summary": item.get("uniqueEffectSummary"),
            "unique_effect_param": jdump(item.get("uniqueEffectParam")),
            "server": server, "fetched_at": fetched,
        }, ["card_id"])
        for idx, cv in enumerate(item.get("cardValue") or []):
            row = {
                "card_id": card_id, "limit_break": idx,
                "filled": 1 if cv.get("filled") else 0,
                "bonus_json": jdump(cv.get("bonus")),
                "initial_bonus_json": jdump(cv.get("initialBonus")),
                "hint_bonus_json": jdump(cv.get("hintBonus")),
                "source_key": source_key, "raw_file_id": rid, "raw_locator": f"{loc}/cardValue[{idx}]",
                "server": server, "fetched_at": fetched,
            }
            for src_field, dst_field in CARD_VALUE_FIELDS.items():
                if src_field in cv:
                    row[dst_field] = to_int(cv.get(src_field))
            row = {k: v for k, v in row.items() if k in level_cn_columns}
            upsert(ctx.conn, "support_card_level_cn", row,
                   ["card_id", "limit_break", "source_key"])
            levels += 1
        card_name = item.get("cardName") or ""
        full_name = item.get("fullName") or ""
        _add_name(ctx, source_key, "support_card", card_id, full_name or card_name, rel, loc,
                  short=(full_name.split("]")[-1].lstrip() if "]" in full_name else None))
        if full_name and card_name and full_name != card_name:
            _add_name(ctx, source_key, "support_card", card_id, card_name, rel, loc)
        ctx.mark("support_card", card_id, source_key, rel, loc)
        cards += 1
    ctx.conn.commit()
    return {"cards": cards, "levels": levels, "rel": rel}


SCENARIO_BY_CONST_PREFIX = {
    "LArc": "larc",
    "UAF_": "uaf",
    "Mecha_": "mecha",
}


def ingest_game_constants(ctx: Ctx, branch: dict) -> dict:
    source_key = branch["source_key"]
    scenario_key = branch["scenario_key"]
    rel_cpp = f"{branch['dir']}/UmaSimulator/GameDatabase/GameConstants.cpp"
    rel_h = f"{branch['dir']}/UmaSimulator/GameDatabase/GameConstants.h"
    cpp_path = os.path.join(RAW_DIR, branch["dir"], "UmaSimulator", "GameDatabase", "GameConstants.cpp")
    h_path = os.path.join(RAW_DIR, branch["dir"], "UmaSimulator", "GameDatabase", "GameConstants.h")
    if not os.path.isfile(cpp_path):
        return {"constants": 0, "rel": rel_cpp, "error": "missing"}
    cpp_text, cpp_enc = read_text(cpp_path)
    h_text, _ = read_text(h_path) if os.path.isfile(h_path) else ("", None)
    total_turn = cppconst.parse_total_turn(h_text)
    rid = ctx.raw_id(rel_cpp)
    server = ctx.server(source_key)
    fetched = ctx.fetched_at(source_key)

    upsert(ctx.conn, "scenario", {
        "scenario_key": scenario_key,
        "total_turn": total_turn,
        "source_key": source_key,
        "fetched_at": fetched,
        "notes": f"来自 UmaAi {branch['dir']}（commit {ctx.source(source_key).get('commit')}），"
                 f"TOTAL_TURN={total_turn}，源文件编码 {cpp_enc}",
    }, ["scenario_key"])

    constants = 0
    score_rows = 0
    buff_names = 0
    for const in cppconst.parse_constants(cpp_text):
        name = const["name"]
        value = const["value"]
        line_no = cpp_text.count("\n", 0, const["offset"]) + 1
        loc = f"{rel_cpp}#L{line_no}"
        upsert(ctx.conn, "scenario_constant", {
            "scenario_key": scenario_key,
            "source_key": source_key,
            "name": name,
            "kind": const["kind"],
            "value_json": cppconst.to_json(value),
            "shape": ",".join(str(s) for s in const["shape"]) or None,
            "comment": const["comment"],
            "raw_file_id": rid, "raw_locator": loc,
            "server": server, "fetched_at": fetched,
        }, ["source_key", "name"])
        constants += 1
        ctx.mark("scenario_constant", f"{source_key}:{name}", source_key, rel_cpp, loc)

        if name == "FiveStatusFinalScore" and isinstance(value, list):
            for status_value, score in enumerate(value):
                num = to_float(score)
                if num is None:
                    continue
                upsert(ctx.conn, "score_table", {
                    "status_value": status_value, "score": num,
                    "source_key": source_key, "raw_file_id": rid, "fetched_at": fetched,
                }, ["status_value", "source_key"])
                score_rows += 1

        if name.endswith("BuffNames") and isinstance(value, list):
            for idx, raw_name in enumerate(value):
                clean = ANSI_RE.sub("", str(raw_name)).strip()
                if not clean:
                    continue
                effect_key = f"scenario_buff:{scenario_key}:{idx}"
                upsert(ctx.conn, "status_effect", {
                    "effect_key": effect_key, "effect_id": idx,
                    "category": "scenario_buff",
                    "name_ja": None, "name_cn": clean,
                    "source_key": source_key, "raw_file_id": rid, "fetched_at": fetched,
                }, ["effect_key"])
                buff_names += 1
    ctx.conn.commit()
    return {"constants": constants, "score_rows": score_rows,
            "buff_names": buff_names, "total_turn": total_turn,
            "encoding": cpp_enc, "rel": rel_cpp}


def ingest_all(ctx: Ctx) -> dict:
    result = {}
    for branch in BRANCHES:
        result[branch["source_key"]] = {
            "uma_db": ingest_uma_db(ctx, branch),
            "card_db": ingest_card_db(ctx, branch),
            "game_constants": ingest_game_constants(ctx, branch),
        }
    return result

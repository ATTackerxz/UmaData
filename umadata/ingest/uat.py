"""导入 UmamusumeAutoTrainer（仅支持国服/简中）的数据。

该仓库不提供完整事件库，可用信息为：
  * resource/umamusume/data/race.csv —— 375+ 条赛程的简体中文名称、回合、等级、
    场地、地面、距离、方向、内外道、距离分类；用于给日服 race 数据补国服名称。
  * bot/base/localization.py —— 国服界面术语对照（支援卡类型/心情/跑法/操作类型等）。
  * module/.../event/manifest.py —— 少量事件名 -> 选项序号的自动化策略（非奖励数据）。

race.csv 没有游戏内部 race id，其编号为 `turn*100+序号`，因此以 (回合, 距离, 地面, 场地)
与日服 race 对齐，并记录匹配方法与置信度。
"""
from __future__ import annotations

import csv
import io
import os
import re
import sqlite3
from collections import Counter, defaultdict

from ..db import insert_or_ignore, jdump, upsert
from ..paths import RAW_DIR
from ..textutil import read_text, read_text_best, script_of, to_int
from .provenance import Ctx

SRC = "umamusume-auto-trainer"
RACE_REL = f"UmamusumeAutoTrainer/resource/umamusume/data/race.csv"
LOC_REL = "UmamusumeAutoTrainer/bot/base/localization.py"
EVENT_REL = "UmamusumeAutoTrainer/module/umamusume/script/cultivate_task/event/manifest.py"
SCENARIO_EVENT_REL = "UmamusumeAutoTrainer/module/umamusume/script/cultivate_task/event/scenario_event.py"

GROUND_CN_TO_CODE = {"草地": ("TURF", 1), "芝": ("TURF", 1),
                     "泥地": ("DIRT", 2), "ダート": ("DIRT", 2)}

# 国服跑法术语 <-> 日服（UAT localization.py + umasim common.kt RaceRunningStyle）
RUNNING_STYLE_PAIRS = (("nige", "逃げ", "领跑"), ("senko", "先行", "跟前"),
                       ("sashi", "差し", "居中"), ("oikomi", "追込", "后追"))

ENUM_PREFIXES = (
    "SCENARIO_TYPE_", "SUPPORT_CARD_TYPE_", "SUPPORT_CARD_FAVOR_LEVEL_",
    "TRAINING_TYPE_", "MOTIVATION_LEVEL_", "TURN_OPERATION_TYPE_",
    "RACE_TACTIC_TYPE_", "SUPPORT_CARD_UMA_",
)


def _group_code(const_name: str) -> tuple[str, str]:
    for prefix in ENUM_PREFIXES:
        if const_name.startswith(prefix):
            group = prefix.rstrip("_").lower()
            return group, const_name[len(prefix):].lower()
    return "misc", const_name.lower()


def read_race_csv() -> list[dict]:
    path = os.path.join(RAW_DIR, RACE_REL)
    text = read_text_best(path)
    rows = []
    for lineno, raw in enumerate(csv.reader(io.StringIO(text)), start=1):
        if len(raw) < 12 or not raw[0].strip().isdigit():
            continue
        ground, ground_code = GROUND_CN_TO_CODE.get(raw[7].strip(), ("UNKNOWN", None))
        rows.append({
            "lineno": lineno,
            "turn": to_int(raw[0]),
            "external_id": raw[1].strip(),
            "time_label": raw[2].strip() or None,
            "name": raw[3].strip(),
            "grade": raw[5].strip() or None,
            "course_cn": raw[6].strip() or None,
            "ground_raw": raw[7].strip(),
            "ground": ground,
            "ground_code": ground_code,
            "distance": to_int(raw[8]),
            "direction": raw[9].strip() or None,
            "inner_outer": raw[10].strip() or None,
            "distance_type_cn": raw[11].strip() or None,
        })
    return rows


def load_existing_races(conn: sqlite3.Connection) -> dict[str, dict]:
    out = {}
    for row in conn.execute(
            "SELECT r.race_uid, r.turn, r.distance, r.ground, r.course_name, r.grade, "
            "n.name AS name_ja FROM race r "
            "LEFT JOIN name_entry n ON n.entity_type='race' AND n.entity_id=r.race_uid AND n.lang='ja'"):
        out[row["race_uid"]] = dict(row)
    return out


def learn_track_aliases(races: dict[str, dict], uat_rows: list[dict]) -> tuple[dict[str, Counter], list[dict]]:
    """用 (回合,距离,地面) 唯一的配对，学习 日服场地名 -> 国服场地名 的对照。"""
    by_key: dict[tuple, list[str]] = defaultdict(list)
    for uid, r in races.items():
        by_key[(r["turn"], r["distance"], r["ground"])].append(uid)
    votes: dict[str, Counter] = defaultdict(Counter)
    ambiguous: list[dict] = []
    for row in uat_rows:
        key = (row["turn"], row["distance"], row["ground"])
        cands = by_key.get(key, [])
        if len(cands) != 1:
            if len(cands) > 1:
                ambiguous.append(row)
            continue
        jp_course = races[cands[0]]["course_name"]
        if jp_course and row["course_cn"]:
            votes[jp_course][row["course_cn"]] += 1
    return votes, ambiguous


def build_track_alias(votes: dict[str, Counter], min_votes: int = 2) -> dict[str, str]:
    alias: dict[str, str] = {}
    for jp, counter in votes.items():
        ranked = counter.most_common()
        best_name, best_count = ranked[0]
        if best_count < min_votes:
            continue
        if len(ranked) > 1 and ranked[1][1] == best_count:
            continue
        alias[jp] = best_name
    return alias


def build_reverse_track_alias(votes: dict[str, Counter], min_votes: int = 1) -> dict[str, str]:
    """国服场地名 -> 日服场地名。

    同一日服场地在国服可能有多个译名（例：福島 同时被译作 福岛 与 松浪），
    因此反向映射比正向映射更适合做候选筛选。
    """
    by_cn: dict[str, Counter] = defaultdict(Counter)
    for jp, counter in votes.items():
        for cn, votes_n in counter.items():
            by_cn[cn][jp] += votes_n
    reverse: dict[str, str] = {}
    for cn, counter in by_cn.items():
        ranked = counter.most_common()
        if ranked[0][1] < min_votes:
            continue
        if len(ranked) > 1 and ranked[1][1] == ranked[0][1]:
            continue
        reverse[cn] = ranked[0][0]
    return reverse


def match_races(conn: sqlite3.Connection, ctx: Ctx, conflicts) -> dict:
    races = load_existing_races(conn)
    uat_rows = read_race_csv()
    votes, _ambiguous = learn_track_aliases(races, uat_rows)
    alias = build_track_alias(votes)
    reverse_alias = build_reverse_track_alias(votes)

    by_key: dict[tuple, list[str]] = defaultdict(list)
    for uid, r in races.items():
        by_key[(r["turn"], r["distance"], r["ground"])].append(uid)
    by_name: dict[tuple, list[str]] = defaultdict(list)
    for uid, r in races.items():
        if r["name_ja"]:
            by_name[(r["turn"], r["name_ja"])].append(uid)

    rid = ctx.raw_id(RACE_REL)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    stats = Counter()
    used: set[str] = set()
    unmatched: list[dict] = []
    for row in uat_rows:
        loc = f"{RACE_REL}#L{row['lineno']}"
        uid = None
        method = None
        confidence = None
        exact = by_name.get((row["turn"], row["name"]))
        if exact and len(exact) == 1:
            uid, method, confidence = exact[0], "turn+name_exact", "high"
        else:
            key = (row["turn"], row["distance"], row["ground"])
            cands = [c for c in by_key.get(key, []) if c not in used]
            if len(cands) == 1:
                uid, method, confidence = cands[0], "turn+distance+ground_unique", "high"
            elif len(cands) > 1:
                jp_course_expected = reverse_alias.get(row["course_cn"])
                by_course = [c for c in cands
                             if jp_course_expected is None
                             or races[c]["course_name"] == jp_course_expected]
                if len(by_course) == 1:
                    uid, method, confidence = by_course[0], "turn+distance+ground+course", "high"
                elif row["grade"]:
                    by_grade = [c for c in (by_course or cands) if races[c]["grade"] == row["grade"]]
                    if len(by_grade) == 1:
                        uid, method, confidence = by_grade[0], "turn+distance+ground+grade", "medium"
                    else:
                        method, confidence = "ambiguous", "low"
                else:
                    method, confidence = "ambiguous", "low"
        if uid:
            used.add(uid)
            stats[f"matched:{method}"] += 1
            insert_or_ignore(conn, "race_variant", {
                "race_uid": uid, "source_key": SRC, "external_id": row["external_id"],
                "time_label": row["time_label"], "direction": row["direction"],
                "inner_outer": row["inner_outer"], "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            })
            insert_or_ignore(conn, "name_entry", {
                "entity_type": "race", "entity_id": uid, "lang": "zh-CN",
                "name": row["name"], "name_short": None, "script": script_of(row["name"]),
                "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "is_primary": 1, "fetched_at": fetched,
            })
            if row["course_cn"]:
                jp_course = races[uid]["course_name"]
                track_id = conn.execute(
                    "SELECT track_id FROM track WHERE name=?", (jp_course,)).fetchone()
                if track_id:
                    insert_or_ignore(conn, "name_entry", {
                        "entity_type": "track", "entity_id": str(track_id["track_id"]),
                        "lang": "zh-CN", "name": row["course_cn"], "name_short": None,
                        "script": script_of(row["course_cn"]),
                        "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
                        "server": server, "is_primary": 1, "fetched_at": fetched,
                    })
            if row["grade"] and races[uid]["grade"] and row["grade"] != races[uid]["grade"]:
                conflicts.add("race", uid, "grade",
                              {SRC: row["grade"], "umasim": races[uid]["grade"]},
                              severity="warn",
                              resolution="保留双方，race.grade 采用 umasim（日服权威数值）",
                              note=f"国服 race.csv 第 {row['lineno']} 行")
            ctx.mark("race", uid, SRC, RACE_REL, loc)
        else:
            stats[f"unmatched:{method or 'none'}"] += 1
            unmatched.append(row)
    conn.commit()
    return {"rows": len(uat_rows), "matched": sum(v for k, v in stats.items() if k.startswith("matched")),
            "unmatched": len(unmatched), "stats": dict(stats),
            "track_aliases": alias, "track_aliases_reverse": reverse_alias,
            "unmatched_rows": unmatched}


def ingest_localization(ctx: Ctx) -> dict:
    path = os.path.join(RAW_DIR, LOC_REL)
    if not os.path.isfile(path):
        return {"terms": 0, "error": "missing"}
    text = read_text_best(path)
    rid = ctx.raw_id(LOC_REL)
    fetched = ctx.fetched_at(SRC)
    count = 0
    for lineno, line in enumerate(text.split("\n"), start=1):
        m = re.match(r"\s*([A-Z][A-Z0-9_]+)\s*=\s*'([^']*)'", line)
        if not m:
            continue
        const_name, value = m.group(1), m.group(2)
        group, code = _group_code(const_name)
        name_ja = None
        if group == "race_tactic_type":
            name_ja = dict((c, j) for c, j, _cn in RUNNING_STYLE_PAIRS).get(code)
        if group == "support_card_type":
            name_ja = {"speed": "スピード", "stamina": "スタミナ", "power": "パワー",
                       "guts": None, "intelligence": "賢さ", "friend": "友人",
                       "group": "グループ", "npc": None}.get(code)
            if code == "will":
                name_ja = "根性"
        if group == "training_type":
            name_ja = {"speed": "スピード", "stamina": "スタミナ", "power": "パワー",
                       "will": "根性", "intelligence": "賢さ"}.get(code)
        upsert(ctx.conn, "enum_term", {
            "term_key": f"{group}:{code}", "term_group": group, "code": code,
            "name_cn": value, "name_ja": name_ja,
            "source_key": SRC, "raw_file_id": rid,
            "raw_locator": f"{LOC_REL}#L{lineno}", "fetched_at": fetched,
        }, ["term_key"])
        count += 1
    ctx.conn.commit()
    return {"terms": count, "rel": LOC_REL}


_EVENT_MAP_RE = re.compile(r'^\s*"([^"]+)"\s*:\s*(\w+)', re.M)


def ingest_event_policies(ctx: Ctx) -> dict:
    path = os.path.join(RAW_DIR, EVENT_REL)
    if not os.path.isfile(path):
        return {"events": 0, "error": "missing"}
    text = read_text_best(path)
    rid = ctx.raw_id(EVENT_REL)
    server = ctx.server(SRC)
    fetched = ctx.fetched_at(SRC)
    count = 0
    for m in _EVENT_MAP_RE.finditer(text):
        title, value = m.group(1), m.group(2)
        event_uid = f"uat-policy:{title}"
        line_no = text.count("\n", 0, m.start()) + 1
        loc = f"{EVENT_REL}#L{line_no}"
        existing = ctx.conn.execute(
            "SELECT event_id FROM event WHERE event_uid=?", (event_uid,)).fetchone()
        if existing:
            event_id = existing["event_id"]
        else:
            event_id = insert_or_ignore(ctx.conn, "event", {
                "event_uid": event_uid, "category": "automation_policy",
                "owner_type": "generic", "owner_id": None, "owner_name": None,
                "title": title, "title_lang": "zh-CN",
                "chain_uid": None, "chain_index": None, "turn": None, "phase": None,
                "scenario_key": None, "is_approximation": 0,
                "description": "UmamusumeAutoTrainer 的自动选项策略；仅记录被选中的选项序号，"
                               "不含奖励数值。",
                "source_key": SRC, "raw_file_id": rid, "raw_locator": loc,
                "server": server, "fetched_at": fetched,
            })
        if not event_id:
            continue
        is_callable = not value.isdigit()
        choice_index = to_int(value) if value.isdigit() else None
        insert_or_ignore(ctx.conn, "event_choice", {
            "event_id": event_id,
            "choice_index": choice_index if choice_index is not None else 0,
            "label": ("动态策略函数 " + value) if is_callable else f"固定选项 {value}",
            "condition_json": jdump({"dynamic": is_callable, "handler": value if is_callable else None}),
            "probability": None, "source_key": SRC, "fetched_at": fetched,
        })
        reward_id = insert_or_ignore(ctx.conn, "event_reward", {
            "choice_id": ctx.conn.execute(
                "SELECT choice_id FROM event_choice WHERE event_id=? ORDER BY choice_index LIMIT 1",
                (event_id,)).fetchone()["choice_id"],
            "kind": "deterministic", "probability": None, "condition_json": None,
            "raw_text": None, "parse_status": "unparsed",
            "parse_note": "上游未提供奖励数值，仅有自动选项策略",
            "source_key": SRC, "raw_file_id": rid, "raw_locator": loc, "fetched_at": fetched,
        })
        count += 1
    ctx.conn.commit()
    return {"events": count, "rel": EVENT_REL}


def ingest_all(ctx: Ctx, conflicts) -> dict:
    races = match_races(ctx.conn, ctx, conflicts)
    unmatched = races.pop("unmatched_rows")
    return {"races": races, "unmatched_sample": unmatched[:15],
            "localization": ingest_localization(ctx),
            "event_policies": ingest_event_policies(ctx)}

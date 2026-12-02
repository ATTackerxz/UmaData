"""覆盖率、缺失与冲突统计。

所有指标既作为返回值供报告脚本使用，也写入 ``coverage_stat`` 表，
使数据库本身可以自证其覆盖情况。
"""
from __future__ import annotations

import sqlite3

from . import db

TABLES = (
    "source", "raw_file", "import_run", "row_provenance", "name_entry",
    "uma", "uma_variant", "uma_variant_status", "uma_growth", "uma_aptitude",
    "uma_goal", "uma_turn_flag", "uma_free_race", "uma_skill_hint",
    "support_card", "support_card_level", "support_card_level_cn",
    "support_card_skill", "support_card_hint_status",
    "skill", "skill_invoke", "skill_info_text",
    "track", "course", "race", "race_variant", "training_base",
    "scenario", "scenario_constant", "score_table",
    "event", "event_choice", "event_reward", "state_delta",
    "status_effect", "factor", "factor_value",
    "id_mapping", "doc_note", "enum_term",
    "data_conflict", "data_gap", "coverage_stat",
)

NAME_ENTITIES = ("uma", "uma_variant", "support_card", "race", "skill",
                 "track", "friend_chara")

SCENARIO_SOURCE = {"larc": "umaai-larc", "uaf": "umaai-uaf", "mecha": "umaai-master"}


def _one(conn, sql, params=()):
    row = conn.execute(sql, params).fetchone()
    if row is None:
        return None
    return row[0]


def table_counts(conn: sqlite3.Connection) -> dict:
    return {table: _one(conn, f"SELECT COUNT(*) FROM {table}") for table in TABLES}


def entity_counts(conn: sqlite3.Connection) -> dict:
    """用户关注的核心实体数量。"""
    return {
        "uma_chara": _one(conn, "SELECT COUNT(*) FROM uma"),
        "uma_variant": _one(conn, "SELECT COUNT(*) FROM uma_variant"),
        "uma_variant_by_server": {
            row[0]: row[1] for row in conn.execute(
                "SELECT server, COUNT(*) FROM uma_variant GROUP BY server")
        },
        "support_card": _one(conn, "SELECT COUNT(*) FROM support_card"),
        "support_card_by_server": {
            row[0]: row[1] for row in conn.execute(
                "SELECT server, COUNT(*) FROM support_card GROUP BY server")
        },
        "support_card_with_type": _one(
            conn, "SELECT COUNT(*) FROM support_card WHERE card_type IS NOT NULL"),
        "skill": _one(conn, "SELECT COUNT(*) FROM skill"),
        "race": _one(conn, "SELECT COUNT(*) FROM race"),
        "course": _one(conn, "SELECT COUNT(*) FROM course"),
        "uma_goal": _one(conn, "SELECT COUNT(*) FROM uma_goal"),
        "event": _one(conn, "SELECT COUNT(*) FROM event"),
        "event_choice": _one(conn, "SELECT COUNT(*) FROM event_choice"),
        "event_reward": _one(conn, "SELECT COUNT(*) FROM event_reward"),
        "state_delta": _one(conn, "SELECT COUNT(*) FROM state_delta"),
    }


def name_coverage(conn: sqlite3.Connection) -> dict:
    """国服（简中）名称映射覆盖率。"""
    out = {}
    for entity in NAME_ENTITIES:
        total = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                           "WHERE entity_type=?", (entity,)) or 0
        cn = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                        "WHERE entity_type=? AND lang='zh-CN'", (entity,)) or 0
        ja = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                        "WHERE entity_type=? AND lang='ja'", (entity,)) or 0
        both = _one(conn, """SELECT COUNT(*) FROM (
                        SELECT entity_id FROM name_entry WHERE entity_type=? AND lang='ja'
                        INTERSECT
                        SELECT entity_id FROM name_entry WHERE entity_type=? AND lang='zh-CN')""",
                    (entity, entity)) or 0
        # 仅统计「真的是简体中文」的名称：script 由 crossval.classify_name_scripts 判定，
        # 排除上游未翻译、实为日文原文的条目，避免覆盖率虚高。
        native = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                            "WHERE entity_type=? AND lang='zh-CN' AND script='zh-Hans'",
                      (entity,)) or 0
        out[entity] = {
            "total": total, "ja": ja, "zh_cn": cn, "both": both, "zh_cn_native": native,
            "cn_coverage": round(cn / total, 4) if total else None,
            "cn_native_coverage": round(native / total, 4) if total else None,
            "bilingual_coverage": round(both / total, 4) if total else None,
        }
    total_all = sum(v["total"] for v in out.values())
    cn_all = sum(v["zh_cn"] for v in out.values())
    native_all = sum(v["zh_cn_native"] for v in out.values())
    out["_overall"] = {
        "total": total_all, "zh_cn": cn_all, "zh_cn_native": native_all,
        "cn_coverage": round(cn_all / total_all, 4) if total_all else None,
        "cn_native_coverage": round(native_all / total_all, 4) if total_all else None,
    }
    return out


def event_stats(conn: sqlite3.Connection) -> dict:
    """事件结构化程度统计。"""
    by_status = {row[0]: row[1] for row in conn.execute(
        "SELECT parse_status, COUNT(*) FROM event_reward GROUP BY parse_status")}
    by_kind = {row[0]: row[1] for row in conn.execute(
        "SELECT kind, COUNT(*) FROM event_reward GROUP BY kind")}
    total_rewards = sum(by_status.values())
    structured = by_status.get("structured", 0)
    partial = by_status.get("partial", 0)
    unparsed = by_status.get("unparsed", 0)
    by_category = {row[0]: row[1] for row in conn.execute(
        "SELECT category, COUNT(*) FROM event GROUP BY category ORDER BY 2 DESC")}
    choices_without_reward = _one(conn, """
        SELECT COUNT(*) FROM event_choice ch
        WHERE NOT EXISTS (SELECT 1 FROM event_reward rw WHERE rw.choice_id=ch.choice_id)""")
    return {
        "events": _one(conn, "SELECT COUNT(*) FROM event"),
        "event_choices": _one(conn, "SELECT COUNT(*) FROM event_choice"),
        "event_rewards": total_rewards,
        "state_deltas": _one(conn, "SELECT COUNT(*) FROM state_delta"),
        "reward_structured": structured,
        "reward_partial": partial,
        "reward_unparsed": unparsed,
        "structured_ratio": round(structured / total_rewards, 4) if total_rewards else None,
        "unparsed_ratio": round(unparsed / total_rewards, 4) if total_rewards else None,
        "choices_without_reward": choices_without_reward,
        "by_parse_status": by_status,
        "by_kind": by_kind,
        "by_category": by_category,
        "distinct_delta_fields": {row[0]: row[1] for row in conn.execute(
            "SELECT field, COUNT(*) FROM state_delta GROUP BY field ORDER BY 2 DESC")},
        "probabilistic_rewards": _one(
            conn, "SELECT COUNT(*) FROM event_reward WHERE probability IS NOT NULL"),
        "conditional_rewards": _one(
            conn, "SELECT COUNT(*) FROM event_reward WHERE condition_json IS NOT NULL"),
    }


def scenario_coverage(conn: sqlite3.Connection) -> dict:
    """LArc / UAF（以及作为参照的 mecha）数据覆盖率。"""
    out = {}
    for key, source_key in SCENARIO_SOURCE.items():
        total_turn = _one(conn, "SELECT total_turn FROM scenario WHERE scenario_key=?",
                          (key,))
        variants = _one(conn, """SELECT COUNT(DISTINCT row_key) FROM row_provenance
                                 WHERE table_name='uma_variant' AND source_key=?""",
                        (source_key,))
        cards = _one(conn, """SELECT COUNT(DISTINCT row_key) FROM row_provenance
                              WHERE table_name='support_card' AND source_key=?""",
                     (source_key,))
        constants = _one(conn, "SELECT COUNT(*) FROM scenario_constant WHERE source_key=?",
                         (source_key,))
        scenario_events = _one(conn, """SELECT COUNT(*) FROM event
                                        WHERE scenario_key=? AND category LIKE 'scenario_%'""",
                               (key,))
        turns = _one(conn, """SELECT COUNT(DISTINCT turn) FROM event
                              WHERE scenario_key=? AND category LIKE 'scenario_%'
                                AND turn IS NOT NULL""", (key,))
        score_rows = _one(conn, "SELECT COUNT(*) FROM score_table WHERE source_key=?",
                          (source_key,))
        out[key] = {
            "source_key": source_key,
            "total_turn": total_turn,
            "uma_variants": variants,
            "support_cards": cards,
            "scenario_constants": constants,
            "score_table_rows": score_rows,
            "scenario_events": scenario_events,
            "scenario_event_turns": turns,
            "turn_coverage": round(turns / total_turn, 4) if total_turn else None,
        }
    # 友人/剧本共用事件（不区分剧本）
    friend_events = _one(conn, "SELECT COUNT(*) FROM event WHERE category LIKE 'friend_%'")
    friend_charas = _one(conn, "SELECT COUNT(DISTINCT owner_name) FROM event "
                               "WHERE category LIKE 'friend_%'")
    out["_friend"] = {"events": friend_events, "charas": friend_charas}
    out["_uma_variant_total"] = _one(conn, "SELECT COUNT(*) FROM uma_variant")
    out["_support_card_total"] = _one(conn, "SELECT COUNT(*) FROM support_card")
    for key in SCENARIO_SOURCE:
        total = out["_uma_variant_total"] or 0
        out[key]["variant_coverage"] = (
            round(out[key]["uma_variants"] / total, 4) if total else None)
        total_cards = out["_support_card_total"] or 0
        out[key]["card_coverage"] = (
            round(out[key]["support_cards"] / total_cards, 4) if total_cards else None)
    return out


def conflict_stats(conn: sqlite3.Connection) -> dict:
    by_severity = {row[0]: row[1] for row in conn.execute(
        "SELECT severity, COUNT(*) FROM data_conflict GROUP BY severity")}
    by_entity = {row[0]: row[1] for row in conn.execute(
        "SELECT entity_type, COUNT(*) FROM data_conflict GROUP BY entity_type ORDER BY 2 DESC")}
    return {
        "total": _one(conn, "SELECT COUNT(*) FROM data_conflict"),
        "by_severity": by_severity,
        "by_entity_type": by_entity,
        "gaps": _one(conn, "SELECT COUNT(*) FROM data_gap"),
        "gaps_by_priority": {row[0]: row[1] for row in conn.execute(
            "SELECT priority, COUNT(*) FROM data_gap GROUP BY priority")},
    }


def provenance_stats(conn: sqlite3.Connection) -> dict:
    return {
        "sources": _one(conn, "SELECT COUNT(*) FROM source"),
        "raw_files": _one(conn, "SELECT COUNT(*) FROM raw_file"),
        "raw_bytes": _one(conn, "SELECT COALESCE(SUM(bytes),0) FROM raw_file"),
        "provenance_rows": _one(conn, "SELECT COUNT(*) FROM row_provenance"),
        "cross_validated_rows": _one(
            conn, "SELECT COUNT(*) FROM row_provenance WHERE cross_validated=1"),
        "by_source": {row[0]: row[1] for row in conn.execute(
            "SELECT source_key, COUNT(*) FROM row_provenance GROUP BY source_key")},
    }


def integrity_check(conn: sqlite3.Connection) -> dict:
    """外键完整性与孤儿行检查。"""
    fk_violations = [tuple(row) for row in conn.execute("PRAGMA foreign_key_check")]
    orphans = {
        "event_choice_without_event": _one(conn, """
            SELECT COUNT(*) FROM event_choice ch
            WHERE NOT EXISTS (SELECT 1 FROM event e WHERE e.event_id=ch.event_id)"""),
        "event_reward_without_choice": _one(conn, """
            SELECT COUNT(*) FROM event_reward rw
            WHERE NOT EXISTS (SELECT 1 FROM event_choice ch WHERE ch.choice_id=rw.choice_id)"""),
        "state_delta_without_reward": _one(conn, """
            SELECT COUNT(*) FROM state_delta d
            WHERE NOT EXISTS (SELECT 1 FROM event_reward rw WHERE rw.reward_id=d.reward_id)"""),
        "uma_variant_without_status": _one(conn, """
            SELECT COUNT(*) FROM uma_variant v
            WHERE NOT EXISTS (SELECT 1 FROM uma_variant_status s
                              WHERE s.variant_id=v.variant_id)"""),
        "support_card_without_level": _one(conn, """
            SELECT COUNT(*) FROM support_card c
            WHERE NOT EXISTS (SELECT 1 FROM support_card_level l WHERE l.card_id=c.card_id)
              AND NOT EXISTS (SELECT 1 FROM support_card_level_cn n WHERE n.card_id=c.card_id)"""),
        "race_without_name_ja": _one(conn, """
            SELECT COUNT(*) FROM race r
            WHERE NOT EXISTS (SELECT 1 FROM name_entry n
                              WHERE n.entity_type='race' AND n.entity_id=r.race_uid
                                AND n.lang='ja')"""),
    }
    quick_ok = _one(conn, "PRAGMA quick_check") == "ok"
    return {"foreign_key_violations": len(fk_violations),
            "foreign_key_sample": fk_violations[:10],
            "quick_check_ok": quick_ok, "orphans": orphans}


def compute_all(conn: sqlite3.Connection) -> dict:
    return {
        "tables": table_counts(conn),
        "entities": entity_counts(conn),
        "names": name_coverage(conn),
        "events": event_stats(conn),
        "scenarios": scenario_coverage(conn),
        "conflicts": conflict_stats(conn),
        "provenance": provenance_stats(conn),
        "integrity": integrity_check(conn),
    }


def store(conn: sqlite3.Connection, stats: dict) -> int:
    """把标量指标展平写入 coverage_stat。"""
    flat: dict[str, tuple] = {}

    def walk(prefix, value):
        if isinstance(value, dict):
            for key, sub in value.items():
                walk(f"{prefix}.{key}" if prefix else str(key), sub)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            flat[prefix] = (float(value), None)
        elif isinstance(value, bool):
            flat[prefix] = (1.0 if value else 0.0, None)
        elif value is not None:
            flat[prefix] = (None, str(value))

    walk("", stats)
    now = db.now_iso()
    for key, (value, text) in flat.items():
        db.upsert(conn, "coverage_stat", {
            "stat_key": key, "value": value, "value_text": text,
            "detail_json": None, "computed_at": now,
        }, ["stat_key"])
    conn.commit()
    return len(flat)

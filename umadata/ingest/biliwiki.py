"""国服 Bilibili Wiki（BWIKI）数据模块导入器。

上游把游戏主数据以 Lua 表的形式放在 MediaWiki 的「模块」命名空间中。本模块：

1. 用行级解析器把这些 Lua 表还原成 dict 列表（**不执行任何 Lua**，只读取文本）；
2. 按游戏内真实 ID 写入**既有表**——不新增表、不改 DDL：

   - ``模块:技能简中数据库内容`` 的 ``text_data_47`` → ``name_entry``（技能简中名）
   - ``模块:事件数据库`` / ``模块:事件数据库2`` 的 ``single_mode_story_data``
     → ``event``（国服事件注册表：真实 ``story_id`` + 归属角色/育成卡/支援卡）
   - ``模块:事件简中数据库内容`` 的 ``text_data_181`` → ``event.title``（简中标题）
   - ``模块:简中数据库内容`` 的 ``text_data_5/6/75`` → 事件归属名称，并与 UmaAi
     的简中名交叉验证（差异写入 ``data_conflict``，双方原值都保留）

事件归属类型的判定顺序严格照抄上游 ``模块:事件查询``（``card_chara_id`` →
``card_id`` → ``support_card_id`` → ``support_chara_id`` → 通用），
保证与 Wiki 前端的口径一致。

同一 ``story_id`` 可能被多个角色/支援卡共用（观测到 286 个），因此事件主键
``event_uid`` 采用 ``bwiki-story:<owner_type>:<owner_id>:<story_id>``，
按「事件 × 归属」展开，便于 UmaEngine 直接按角色或支援卡取事件列表。
"""
from __future__ import annotations

import os
import re

from .. import db
from ..paths import RAW_DIR
from ..textutil import read_text_best
from .provenance import Ctx

SRC = "biligame-wiki"

REL_EVENT_DB = "biligame-wiki/modules/event_db.lua"
REL_EVENT_DB2 = "biligame-wiki/modules/event_db2.lua"
REL_EVENT_TEXT = "biligame-wiki/modules/event_text_zh_hans.lua"
REL_SKILL_TEXT = "biligame-wiki/modules/skill_zh_hans.lua"
REL_COMMON_TEXT = "biligame-wiki/modules/common_text_zh_hans.lua"

#: 简中文本类别编号（上游 text_data_<N> 的 N），语义由 模块:事件查询 与各模块用法确定
TEXT_EVENT_TITLE = "text_data_181"
TEXT_SKILL_NAME = "text_data_47"
TEXT_SKILL_DESC = "text_data_48"
TEXT_VARIANT_COSTUME = "text_data_5"
TEXT_CHARA_NAME = "text_data_6"
TEXT_SUPPORT_CARD_NAME = "text_data_75"

_EXPORT_RE = re.compile(r"^p\.([A-Za-z_0-9]+)\s*=\s*\{", re.M)
_PAIR_RE = re.compile(r'([A-Za-z_0-9]+)\s*=\s*"((?:[^"\\]|\\.)*)"')
_LUA_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\"}
_BRACKET_RE = re.compile(r"^\s*[\[【]([^\]】]*)[\]】]")

#: 归属类型 -> event.category（取值必须在 schema.EVENT_CATEGORIES 内）
OWNER_CATEGORY = {
    "chara_variant": "character",
    "chara": "character",
    "support_card": "support_card",
    "support_chara": "support_card",
    "generic": "random_common",
}

#: 归属类型 -> name_entry.entity_type（用于回退查询库内已有简中名）
OWNER_NAME_ENTITY = {
    "chara_variant": "uma_variant",
    "chara": "uma",
    "support_card": "support_card",
    "support_chara": "uma",
}


# ------------------------------------------------------------ Lua 表解析 --

def unescape_lua(value: str) -> str:
    r"""还原 Lua 字符串转义（``\n``、``\"``、``\\`` 等）。

    未知转义（如 ``\q``）连同反斜杠原样保留：上游模块若真出现该写法，
    宁可原样落库也不做语义猜测。
    """
    return re.sub(r"\\(.)", lambda m: _LUA_ESCAPES.get(m.group(1), m.group(0)), value)


def parse_lua_tables(text: str) -> dict[str, list[dict[str, str]]]:
    """把 ``p.<name>={ {k="v",...}, ... }`` 形式的数据模块解析为 ``{name: [dict]}``。

    只支持 BWIKI 数据模块的固定写法：每条记录独占一行、字段值均为双引号字符串。
    不符合该形状的行直接跳过——不做任何语义猜测。
    """
    marks = [(m.group(1), m.start()) for m in _EXPORT_RE.finditer(text)]
    tables: dict[str, list[dict[str, str]]] = {}
    for i, (name, start) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
        rows: list[dict[str, str]] = []
        for line in text[start:end].split("\n"):
            line = line.strip()
            if not (line.startswith("{") and line.rstrip(",").endswith("}")):
                continue
            pairs = _PAIR_RE.findall(line.rstrip(",")[1:-1])
            if pairs:
                rows.append({k: unescape_lua(v) for k, v in pairs})
        tables[name] = rows
    return tables


def load_module(rel: str) -> dict[str, list[dict[str, str]]]:
    """读取 ``raw/`` 下已抓取的 Lua 模块；文件缺失时返回空表（构建仍可继续）。"""
    path = os.path.join(RAW_DIR, rel.replace("/", os.sep))
    if not os.path.isfile(path):
        return {}
    return parse_lua_tables(read_text_best(path))


def text_index(rows: list[dict[str, str]]) -> dict[str, str]:
    """把 ``{index=..., text=...}`` 记录列表压成 ``{index: text}``。"""
    out: dict[str, str] = {}
    for row in rows:
        index = row.get("index")
        if index:
            out[index] = row.get("text", "")
    return out


def available(rel: str = REL_EVENT_DB) -> bool:
    """BWIKI 原始数据是否已抓取到 ``raw/``。"""
    return os.path.isfile(os.path.join(RAW_DIR, rel.replace("/", os.sep)))


# ------------------------------------------------------------ 归属与名称 --

def classify_owner(rec: dict[str, str]) -> tuple[str, str | None]:
    """按 模块:事件查询 的顺序判定事件归属，返回 (owner_type, owner_id)。"""
    if rec.get("card_chara_id", "0") != "0":
        if rec.get("card_id", "0") != "0":
            return "chara_variant", rec["card_id"]
        return "chara", rec["card_chara_id"]
    if rec.get("support_card_id", "0") != "0":
        return "support_card", rec["support_card_id"]
    if rec.get("support_chara_id", "0") != "0":
        return "support_chara", rec["support_chara_id"]
    return "generic", None


def _db_cn_names(ctx: Ctx) -> dict[tuple[str, str], str]:
    """库内已有的简中名（按 is_primary 优先、名称次序稳定取一条）。"""
    out: dict[tuple[str, str], str] = {}
    rows = ctx.conn.execute(
        "SELECT entity_type, entity_id, name FROM name_entry WHERE lang='zh-CN' "
        "ORDER BY entity_type, entity_id, is_primary DESC, name").fetchall()
    for row in rows:
        out.setdefault((row["entity_type"], str(row["entity_id"])), row["name"])
    return out


def build_owner_names(ctx: Ctx, common: dict[str, list[dict[str, str]]]) -> dict:
    """组装事件归属的简中名称解析器：BWIKI 文本优先，库内既有简中名兜底。"""
    wiki_chara = text_index(common.get(TEXT_CHARA_NAME, []))
    wiki_card = text_index(common.get(TEXT_SUPPORT_CARD_NAME, []))
    wiki_variant = text_index(common.get(TEXT_VARIANT_COSTUME, []))
    db_names = _db_cn_names(ctx)

    def resolve(owner_type: str, owner_id: str | None) -> str | None:
        if not owner_id:
            return None
        if owner_type == "chara" or owner_type == "support_chara":
            return wiki_chara.get(owner_id) or db_names.get(("uma", owner_id))
        if owner_type == "support_card":
            return wiki_card.get(owner_id) or db_names.get(("support_card", owner_id))
        if owner_type == "chara_variant":
            return db_names.get(("uma_variant", owner_id)) or wiki_variant.get(owner_id)
        return None

    return {"resolve": resolve, "wiki_chara": wiki_chara, "wiki_card": wiki_card,
            "wiki_variant": wiki_variant, "db_names": db_names}


# ------------------------------------------------------------ 技能简中名 --

def ingest_skill_names(ctx: Ctx, skill_tables: dict[str, list[dict[str, str]]]) -> dict:
    """把 ``text_data_47`` 写入 ``name_entry(entity_type='skill', lang='zh-CN')``。

    只为库内已存在的 ``skill.skill_id`` 建名，避免产生无技能实体的孤立名称行；
    国服已实装但库内缺失的技能 ID 单独计数，由 crossval 登记为缺口。
    """
    known = {str(row[0]) for row in ctx.conn.execute("SELECT skill_id FROM skill")}
    names = text_index(skill_tables.get(TEXT_SKILL_NAME, []))
    descs = text_index(skill_tables.get(TEXT_SKILL_DESC, []))
    inserted = 0
    unknown_ids: list[str] = []
    for skill_id in sorted(names):
        name = names[skill_id].strip()
        if not name:
            continue
        if skill_id not in known:
            unknown_ids.append(skill_id)
            continue
        locator = f"{REL_SKILL_TEXT}#{TEXT_SKILL_NAME}:{skill_id}"
        db.upsert(ctx.conn, "name_entry", {
            "entity_type": "skill",
            "entity_id": skill_id,
            "lang": "zh-CN",
            "name": name,
            "name_short": None,
            "source_key": SRC,
            "raw_file_id": ctx.raw_id(REL_SKILL_TEXT),
            "raw_locator": locator,
            "server": ctx.server(SRC),
            "is_primary": 1,
            "fetched_at": ctx.fetched_at(SRC),
        }, ["entity_type", "entity_id", "lang", "name", "source_key"])
        ctx.mark("name_entry", f"skill:{skill_id}:zh-CN", SRC, REL_SKILL_TEXT, locator)
        inserted += 1
    ctx.conn.commit()
    return {
        "module_records": len(names),
        "descriptions_available": len(descs),
        "names_inserted": inserted,
        "skill_ids_not_in_db": len(unknown_ids),
        "skill_ids_not_in_db_sample": unknown_ids[:10],
        "skill_total_in_db": len(known),
        "coverage_of_db_skills": round(inserted / len(known), 4) if known else None,
    }


# ------------------------------------------------------------ 事件注册表 --

def _description_of(rec: dict[str, str], shorts: list[str]) -> str | None:
    """把未被 owner_type/owner_id 承载的原始 ID 字段如实留档。"""
    parts: list[str] = []
    if shorts:
        parts.append("short_story_id=" + "/".join(shorts))
    for field in ("card_chara_id", "card_id", "support_card_id", "support_chara_id"):
        value = rec.get(field, "0")
        if value and value != "0":
            parts.append(f"{field}={value}")
    if not parts:
        return None
    return "国服事件注册表原始归属字段：" + "；".join(parts)


def ingest_event_registry(ctx: Ctx, titles: dict[str, str], names: dict) -> dict:
    """把 ``single_mode_story_data`` 展开为「事件 × 归属」的 ``event`` 行。"""
    resolve = names["resolve"]
    grouped: dict[tuple[str, str, str], dict] = {}
    raw_records = 0
    for rel in (REL_EVENT_DB, REL_EVENT_DB2):
        for rec in load_module(rel).get("single_mode_story_data", []):
            story_id = (rec.get("story_id") or "").strip()
            if not story_id or story_id == "0":
                continue
            raw_records += 1
            owner_type, owner_id = classify_owner(rec)
            key = (story_id, owner_type, owner_id or "0")
            slot = grouped.get(key)
            if slot is None:
                slot = {"shorts": set(), "rec": rec, "rel": rel}
                grouped[key] = slot
            short = (rec.get("short_story_id") or "0").strip()
            if short and short != "0":
                slot["shorts"].add(short)

    resolve_ = resolve
    written = 0
    by_owner: dict[str, int] = {}
    titled = 0
    for (story_id, owner_type, owner_key) in sorted(grouped):
        slot = grouped[(story_id, owner_type, owner_key)]
        shorts = sorted(slot["shorts"])
        owner_id = None if owner_type == "generic" else owner_key
        title = titles.get(story_id)
        if title is None:
            for short in shorts:
                if short in titles:
                    title = titles[short]
                    break
        if title:
            titled += 1
        event_uid = f"bwiki-story:{owner_type}:{owner_key}:{story_id}"
        rel = slot["rel"]
        locator = f"{rel}#story_id={story_id}"
        row = {
            "event_uid": event_uid,
            "category": OWNER_CATEGORY[owner_type],
            "owner_type": owner_type,
            "owner_id": owner_id,
            "owner_name": resolve_(owner_type, owner_id),
            "title": title.strip() if title else None,
            "title_lang": "zh-CN" if title else None,
            "chain_uid": None,
            "chain_index": None,
            "turn": None,
            "phase": None,
            "scenario_key": None,
            "is_approximation": 0,
            "description": _description_of(slot["rec"], shorts),
            "source_key": SRC,
            "raw_file_id": ctx.raw_id(rel),
            "raw_locator": locator,
            "server": ctx.server(SRC),
            "fetched_at": ctx.fetched_at(SRC),
        }
        db.upsert(ctx.conn, "event", row, ["event_uid"])
        ctx.mark("event", event_uid, SRC, rel, locator)
        written += 1
        by_owner[owner_type] = by_owner.get(owner_type, 0) + 1
    ctx.conn.commit()
    return {
        "raw_records": raw_records,
        "events": written,
        "distinct_story_ids": len({k[0] for k in grouped}),
        "with_cn_title": titled,
        "by_owner_type": dict(sorted(by_owner.items())),
    }


# ------------------------------------------------------------ 简中名对照 --

def cross_validate_cn_names(ctx: Ctx, names: dict, conflicts: db.ConflictLog) -> dict:
    """BWIKI 简中名 vs UmaAi/UAT 简中名：不一致时双方原值都留档。"""
    checks = (
        ("uma", TEXT_CHARA_NAME, names["wiki_chara"], "角色简中名"),
        ("support_card", TEXT_SUPPORT_CARD_NAME, names["wiki_card"], "支援卡简中名"),
    )
    compared = 0
    differing = 0
    for entity_type, table_name, wiki_names, label in checks:
        for entity_id in sorted(wiki_names):
            wiki_name = wiki_names[entity_id].strip()
            db_name = names["db_names"].get((entity_type, entity_id))
            if not wiki_name or not db_name:
                continue
            compared += 1
            if wiki_name == db_name:
                continue
            differing += 1
            conflicts.add(
                entity_type, entity_id, f"name_zh_cn({table_name})",
                {SRC: wiki_name, "umaai/uat": db_name},
                severity="info",
                resolution="两者都保留：name_entry 中按 source_key 区分，"
                           "查询层依 CN_SOURCE_ORDER 取既有国服源的写法，"
                           "BWIKI 写法作为第二简中来源可经 names() 取得",
                note=f"{label}：BWIKI {table_name} 与既有国服源写法不同",
            )
    ctx.conn.commit()
    return {"compared": compared, "differing": differing,
            "chara_names": len(names["wiki_chara"]),
            "support_card_names": len(names["wiki_card"]),
            "variant_costume_names": len(names["wiki_variant"])}


# ------------------------------------------------------------------ 入口 --

def ingest_all(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """导入 BWIKI 数据模块；``raw/`` 中缺失时返回空报告而不中断构建。"""
    if not available():
        return {"status": "skipped: raw/biligame-wiki 未抓取"}

    skill_tables = load_module(REL_SKILL_TEXT)
    event_titles = text_index(load_module(REL_EVENT_TEXT).get(TEXT_EVENT_TITLE, []))
    common = load_module(REL_COMMON_TEXT)

    skills = ingest_skill_names(ctx, skill_tables)
    names = build_owner_names(ctx, common)
    events = ingest_event_registry(ctx, event_titles, names)
    cn_names = cross_validate_cn_names(ctx, names, conflicts)
    return {
        "status": "ok",
        "event_title_records": len(event_titles),
        "skill_names": skills,
        "events": events,
        "cn_names": cn_names,
    }

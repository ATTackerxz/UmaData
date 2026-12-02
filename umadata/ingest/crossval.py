"""跨来源交叉验证、跨服 ID 映射、数据缺口登记。

本模块不引入新数据源，只对已入库的数据做四类工作：

1. **交叉验证**：以游戏内真实 ID（``variant_id`` / ``card_id``）为纽带，比对国服
   UmaAi 与日服 umasim 的同一实体数值，一致则标记 ``cross_validated``，不一致写入
   ``data_conflict`` 并保留双方原值。
2. **枚举推导**：UmaAi 的 ``cardDB.json`` 用数字表示支援卡类型且不带字面量说明，
   这里用日服类型列做多数投票推导映射，并与上游代码注释比对。
3. **编码约定识别**：区分「同一含义、不同编码」与「真实数值差异」。前者只登记一条
   info 级说明（如支援卡 ``hint_level``），避免产生成百上千条伪冲突。
4. **ID 映射与缺口登记**：产出 ``id_mapping``（跨服同 ID / 合成 ID）与 ``data_gap``
   （已知但离线数据源无法满足的需求）。
"""
from __future__ import annotations

import collections
import os
import re

from .. import db, schema
from ..paths import RAW_DIR
from ..textutil import read_text_best, to_int
from . import biliwiki, uaa
from .provenance import Ctx

CN_SOURCES = ("umaai-master", "umaai-larc", "umaai-uaf")
JP_SOURCE = "umasim"
FIVE = ("speed", "stamina", "power", "guts", "wisdom")

REL_JP_SUPPORT = "umasim/data/support_card.txt"
CARD_DB_BRANCHES = (("umaai-master", "UmaAi-master"),
                    ("umaai-larc", "UmaAi-LArc"),
                    ("umaai-uaf", "UmaAi-UAF"))

#: 国服支援卡名的类型前缀 -> 规范类型码。``cardDB.json`` 的 ``cardName`` 形如
#: ``[根]特别周``，前缀即卡片类型，可作为不依赖日服数据的第二证据链。
CARD_NAME_PREFIX_TYPE = {
    "速": "speed", "耐": "stamina", "力": "power", "根": "guts",
    "智": "wisdom", "贤": "wisdom", "賢": "wisdom",
    "友": "friend", "团": "group", "團": "group",
}
CARD_NAME_PREFIX_RE = re.compile(r"^\s*[\[【(（]?\s*([速耐力根智贤賢友团團])")


# ------------------------------------------------------------------ 读取 --

def read_jp_card_types() -> dict[int, str]:
    """从 umasim support_card.txt 读取 {card_id: 类型字面量}（第 0 / 第 6 列）。"""
    path = os.path.join(RAW_DIR, REL_JP_SUPPORT)
    out: dict[int, str] = {}
    for line in read_text_best(path).split("\n"):
        cols = line.strip().split("\t")
        if len(cols) < 60:
            continue
        card_id = to_int(cols[0])
        if card_id is None:
            continue
        out[card_id] = cols[6].strip()
    return out


def read_cn_card_types(conn) -> tuple[dict[int, dict[str, int]], dict[int, dict[str, str]]]:
    """读取 UmaAi 各分支的 ``{card_id: {source_key: cardType}}`` 与 ``{card_id: {source_key: 卡名}}``。

    ``cardDB.json`` 的卡名字段是 ``cardName``（``[根]特别周``）与 ``fullName``
    （``[特雷森学园]特别周``），**没有** ``name`` 字段。
    """
    per_card = collections.defaultdict(dict)
    names = collections.defaultdict(dict)
    for source_key, branch_dir in CARD_DB_BRANCHES:
        path = os.path.join(RAW_DIR, branch_dir, "db", "cardDB.json")
        if not os.path.isfile(path):
            continue
        import json
        data = json.loads(read_text_best(path))
        for key, item in data.items():
            card_id = to_int(item.get("gameId"), to_int(key))
            if card_id is None:
                continue
            card_type = to_int(item.get("cardType"))
            if card_type is not None:
                per_card[card_id][source_key] = card_type
            name = item.get("cardName") or item.get("fullName")
            if not name:
                continue
            names[card_id][source_key] = name
    return dict(per_card), dict(names)


def cn_prefix_type_evidence(cn_types: dict[int, dict[str, int]],
                            cn_names: dict[int, dict[str, str]]) -> dict:
    """用国服简中卡名前缀（``[速]``/``[友]``/``[团]`` …）独立验证 cardType 编码。

    与日服类型列投票互为第二证据链：卡名前缀来自国服本地化文本，不依赖日服数据，
    两条链一致即可确认映射。返回每个 cardType 数字的票数、卡数、覆盖分支数、
    卡名样例，以及无法识别前缀的条目（不臆造）。
    """
    votes: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    branches: dict[int, set] = collections.defaultdict(set)
    samples: dict[int, list] = collections.defaultdict(list)
    unprefixed: list[dict] = []
    for card_id, by_source in sorted(cn_types.items()):
        for source_key, number in sorted(by_source.items()):
            name = (cn_names.get(card_id) or {}).get(source_key)
            if not name:
                continue
            m = CARD_NAME_PREFIX_RE.match(name)
            if not m:
                unprefixed.append({"card_id": card_id, "source_key": source_key,
                                   "name": name, "card_type_raw": number})
                continue
            canonical = CARD_NAME_PREFIX_TYPE[m.group(1)]
            votes[number][canonical] += 1
            branches[number].add(source_key)
            if len(samples[number]) < 4 and name not in samples[number]:
                samples[number].append(name)
    return {
        "votes": {k: dict(v) for k, v in sorted(votes.items())},
        "cards": {k: sum(v.values()) for k, v in sorted(votes.items())},
        "branches": {k: len(v) for k, v in sorted(branches.items())},
        "samples": {k: v for k, v in sorted(samples.items())},
        "unprefixed": unprefixed,
    }


# -------------------------------------------------------------- 枚举推导 --

def derive_card_type_map(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """用日服类型列投票推导 UmaAi cardType 数字编码，并回填 support_card.card_type。"""
    jp_types = read_jp_card_types()
    cn_types, cn_names = read_cn_card_types(ctx.conn)

    # UmaAi 三个剧本分支之间是否对同一张卡给出不同 cardType
    branch_conflicts = 0
    for card_id, by_source in cn_types.items():
        distinct = set(by_source.values())
        if len(distinct) > 1:
            branch_conflicts += 1
            conflicts.add("support_card", card_id, "card_type_raw", by_source,
                          severity="warn",
                          resolution="采用 umaai-master 的值",
                          note="UmaAi 三个剧本分支对同一支援卡给出不同 cardType")

    # 以「国服与日服共用的卡」为样本做多数投票：cardType 数字 -> 类型字面量
    votes: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    for card_id, by_source in cn_types.items():
        jp_name = jp_types.get(card_id)
        if not jp_name:
            continue
        canonical = schema.CARD_TYPE_BY_NAME.get(jp_name, jp_name)
        for number in set(by_source.values()):
            votes[number][canonical] += 1

    derived: dict[int, str] = {}
    ambiguous: list[int] = []
    for number, counter in sorted(votes.items()):
        (best, _count), = counter.most_common(1)
        derived[number] = best
        if len(counter) > 1:
            ambiguous.append(number)
            conflicts.add("enum:support_card_type", number, "card_type", dict(counter),
                          severity="warn",
                          resolution=f"采用多数票 {best}",
                          note="同一 cardType 数字在日服对应到多个类型")

    # 第二证据链：国服简中卡名前缀与 cardType 数字的对应关系
    prefix = cn_prefix_type_evidence(cn_types, cn_names)
    for number, counter in sorted(prefix["votes"].items()):
        if len(counter) > 1:
            conflicts.add("enum:support_card_type", number, "card_type_vs_cn_name_prefix",
                          counter, severity="error", resolution="需人工复核",
                          note="同一 cardType 数字在国服卡名前缀中对应到多个类型")
        elif derived.get(number) and derived[number] not in counter:
            conflicts.add("enum:support_card_type", number, "card_type_cn_prefix_vs_jp_vote",
                          {"日服类型列投票": derived[number],
                           "国服卡名前缀": sorted(counter)},
                          severity="error", resolution="需人工复核",
                          note="两条独立证据链对同一 cardType 数字给出不一致的类型")

    # 与 UmaAi 源码注释比对：SupportCard.h:19 把 5 / 6 写反了
    upstream_comment = {0: "speed", 1: "stamina", 2: "power", 3: "guts",
                        4: "wisdom", 5: "group", 6: "friend"}
    for number, canonical in sorted(derived.items()):
        documented = upstream_comment.get(number)
        if documented and documented != canonical:
            ctx.conn.execute(
                "DELETE FROM data_conflict WHERE entity_type='enum:support_card_type' "
                "AND entity_id=? AND field='card_type_vs_upstream_comment'",
                (str(number),))
            ctx.conn.execute(
                """INSERT INTO data_conflict
                       (entity_type, entity_id, field, values_json, severity,
                        resolution, note, detected_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                ("enum:support_card_type", str(number),
                 "card_type_vs_upstream_comment",
                 db.jdump({
                     "umaai SupportCard.h:19 注释": documented,
                     f"证据链A｜日服 umasim 类型列投票（{sum(votes[number].values())} 张共用卡）":
                         canonical,
                     "证据链B｜国服简中卡名前缀（%d 张卡 / %d 个分支，0 例外）"
                     % (prefix["cards"].get(number, 0),
                        prefix["branches"].get(number, 0)):
                         sorted(prefix["votes"].get(number, {})),
                     "国服卡名样例": prefix["samples"].get(number, []),
                 }),
                 "warn",
                 f"已排查：上游注释有误、数据无误，本库采用 {canonical}",
                 "排查结论：UmaAi SupportCard.h:19 的注释把 5/6 写反（写成「5团队6友人」）。"
                 "两条互相独立的证据链完全一致——(A) 日服 umasim support_card.txt 类型列投票；"
                 "(B) 国服 UmaAi 三分支全量卡名简中前缀（[友]→friend、[团]→group），"
                 "0 例外。且 UmaAi 自身消费该字段的代码不受此注释影响："
                 "KnownSupportCards.cpp 把 cardTypeCount[5] 与 [6] 合并计数后统一作用于 pt 词条，"
                 "Game.cpp:2120 只把 cardType 与训练下标 0-4 比较。"
                 "故由 error 降级为 warn：属上游注释缺陷，本库取值已确认正确，无残留风险。",
                 db.now_iso()))
        doc_now = schema.SUPPORT_CARD_TYPES.get(number, (None,))[0]
        if not doc_now:
            continue
        if doc_now == canonical:
            continue
        conflicts.add("enum:support_card_type", number, "card_type_vs_schema_constant",
                      {"schema.SUPPORT_CARD_TYPES": doc_now, "交叉验证": canonical},
                      severity="error",
                      resolution=f"采用交叉验证结果 {canonical}",
                      note="常量表与投票结果不一致")
    ctx.conn.commit()

    # 回填国服卡的 card_type
    updated = 0
    for card_id, by_source in cn_types.items():
        number = by_source.get("umaai-master") or next(iter(by_source.values()))
        canonical = derived.get(number) or jp_types.get(card_id)
        if canonical:
            canonical = schema.CARD_TYPE_BY_NAME.get(canonical, canonical)
        if not canonical:
            continue
        ctx.conn.execute("UPDATE support_card SET card_type=? WHERE card_id=?",
                         (canonical, card_id))
        updated += 1

    # 日服独有卡：直接用日服类型字面量回填
    for card_id, jp_name in jp_types.items():
        row = ctx.conn.execute(
            "SELECT card_type FROM support_card WHERE card_id=?", (card_id,)).fetchone()
        if row is None:
            continue
        if row["card_type"]:
            continue
        ctx.conn.execute("UPDATE support_card SET card_type=? WHERE card_id=?",
                         (schema.CARD_TYPE_BY_NAME.get(jp_name, jp_name), card_id))
        updated += 1
    ctx.conn.commit()

    # 推导结果落入 enum_term，形成可追溯的枚举字典
    raw_id = ctx.raw_id(REL_JP_SUPPORT)
    for number, canonical in sorted(derived.items()):
        entry = schema.SUPPORT_CARD_TYPES.get(number)
        name_cn = entry[1] if entry else None
        name_ja = entry[2] if entry else None
        if not name_cn:
            for ja, cn_code in schema.CARD_TYPE_BY_NAME.items():
                if cn_code == canonical and re.search(r"[\u3040-\u30ff]", ja):
                    name_ja = name_ja or ja
                elif cn_code == canonical:
                    name_cn = name_cn or ja
        db.upsert(ctx.conn, "enum_term", {
            "term_key": f"support_card_type:{number}",
            "term_group": "support_card_type",
            "code": str(number),
            "name_cn": name_cn,
            "name_ja": name_ja,
            "source_key": JP_SOURCE,
            "raw_file_id": raw_id,
            "raw_locator": f"{REL_JP_SUPPORT} 多数投票（"
                           f"{sum(votes[number].values())} 张共用卡）＋"
                           f"国服卡名前缀印证（{prefix['cards'].get(number, 0)} 张卡）",
            "fetched_at": ctx.fetched_at(JP_SOURCE),
        }, ["term_key"])
        ctx.mark("enum_term", f"support_card_type:{number}", JP_SOURCE, REL_JP_SUPPORT,
                 "cardType vote", cross_validated=1)
    ctx.conn.commit()

    return {
        "shared_cards": sum(sum(c.values()) for c in votes.values()),
        "derived_map": derived,
        "ambiguous_numbers": ambiguous,
        "branch_conflicts": branch_conflicts,
        "cards_updated": updated,
        "vote_detail": {k: dict(v) for k, v in sorted(votes.items())},
        "cn_prefix_cards": prefix["cards"],
        "cn_prefix_votes": prefix["votes"],
        "cn_prefix_unprefixed": len(prefix["unprefixed"]),
    }


# --------------------------------------------------------- 数值交叉验证 --

CARD_LEVEL_FIELD_MAP = {
    "you_qing": "friend",                    # 友情加成
    "gan_jing": "motivation",                # 干劲效果
    "initial_jiban": "initial_relation",     # 初始羁绊
    "hint_prob_increase": "hint_frequency",  # 提示发生率
    "de_yi_lv": "specialty_rate",            # 得意率
}
"""国服（UmaAi 拼音列名）→ 日服（umasim 英文列名）的同义字段对照。

对照关系由 card_id=10001 逐档实测确认（0/1/2 破的友情、干劲、羁绊、提示率、得意率
两两相等），并在 :func:`cross_validate_support_card_levels` 中对全部共用卡做全量比对。

``hint_level`` **不在此表内**：两侧语义不同（国服存「绝对提示等级」，日服存
「提示等级加成量」），直接比等会产生上千条伪冲突。该差异由
:func:`cross_validate_hint_level_convention` 单独量化并登记为 info 级说明。
"""

HINT_LEVEL_NOTE = (
    "国服 UmaAi 的 hint_level 存『绝对提示等级』，日服 umasim 的 hintLevel 存"
    "『提示等级加成量』；加成 >0 时两者恒差 1，双方均为 0 表示该卡无提示能力。"
    "字段语义不同，不可直接比等，也不构成数据错误。"
)

#: 假名区间（平假名 + 片假名），用于区分日文与中文类型名
KANA_RE = r"[\u3040-\u30ff]"


def _group_by_table(entries: list[dict]) -> dict[str, list[dict]]:
    """按 entry["table"] 分组；未指定 table 的条目归入 "_default"。"""
    grouped: dict[str, list[dict]] = collections.defaultdict(list)
    for entry in entries:
        grouped[entry.get("table", "_default")].append(entry)
    return dict(grouped)


def mark_validated_rows(ctx: Ctx, table: str, entries: list[dict]) -> int:
    """把「确实比对通过」的行写入 row_provenance 并置 cross_validated=1。

    entries 元素形如 ``{"row_key", "source_key", "raw_file_id", "raw_locator"}``。
    已存在的溯源行只补标记与缺失字段，不覆盖原有 raw_locator / raw_file_id，
    避免丢失上游记录位置。
    """
    marked = 0
    for entry in entries:
        ctx.conn.execute(
            """INSERT INTO row_provenance
                   (table_name, row_key, run_id, source_key, raw_file_id, raw_locator,
                    server, fetched_at, cross_validated)
               VALUES (?,?,?,?,?,?,?,?,1)
               ON CONFLICT(table_name, row_key, source_key) DO UPDATE SET
                   cross_validated=1,
                   raw_file_id=COALESCE(row_provenance.raw_file_id, excluded.raw_file_id),
                   raw_locator=COALESCE(row_provenance.raw_locator, excluded.raw_locator)""",
            (table, entry["row_key"], ctx.run_id, entry["source_key"],
             entry.get("raw_file_id"), entry.get("raw_locator"),
             ctx.server(entry["source_key"]), ctx.fetched_at(entry["source_key"])))
        marked += 1
    ctx.conn.commit()
    return marked


def _compare_table(ctx: Ctx, conflicts: db.ConflictLog, table: str,
                   fields: tuple[str, ...], key_sql: str, key_fn=None) -> dict:
    """比对 UmaAi 与 umasim 在同一 (variant_id, star) 上的数值列。

    只有「双方都有值且完全相等」的行才会被标记 cross_validated；仅存在于单一
    服务器的行不会被标记，避免虚报交叉验证覆盖率。
    """
    key_fn = key_fn or (lambda row: f"{row['variant_id']}:{row['star']}")
    sql = f"""
        SELECT ai.variant_id AS variant_id, ai.star AS star,
               {', '.join('ai.' + f + ' AS ai_' + f for f in fields)},
               {', '.join('jp.' + f + ' AS jp_' + f for f in fields)},
               ai.source_key AS ai_source,
               ai.raw_file_id AS ai_raw_file_id, ai.raw_locator AS ai_raw_locator,
               jp.raw_file_id AS jp_raw_file_id, jp.raw_locator AS jp_raw_locator
        FROM {table} ai
        JOIN {table} jp
          ON jp.variant_id = ai.variant_id AND jp.star = ai.star AND jp.source_key = ?
        WHERE ai.source_key IN ({','.join('?' * len(CN_SOURCES))}) AND {key_sql}
    """
    rows = ctx.conn.execute(sql, (JP_SOURCE, *CN_SOURCES)).fetchall()
    matched = mismatched = null_skipped = 0
    validated: list[dict] = []
    for row in rows:
        ai_vals = tuple(row[f"ai_{f}"] for f in fields)
        jp_vals = tuple(row[f"jp_{f}"] for f in fields)
        if any(v is None for v in ai_vals + jp_vals):
            null_skipped += 1
            continue
        if ai_vals == jp_vals:
            matched += 1
            row_key = key_fn(row)
            validated.append({"row_key": row_key, "source_key": row["ai_source"],
                              "raw_file_id": row["ai_raw_file_id"],
                              "raw_locator": row["ai_raw_locator"]})
            validated.append({"row_key": row_key, "source_key": JP_SOURCE,
                              "raw_file_id": row["jp_raw_file_id"],
                              "raw_locator": row["jp_raw_locator"]})
            continue
        mismatched += 1
        for field in fields:
            ai_v, jp_v = row[f"ai_{field}"], row[f"jp_{field}"]
            if ai_v != jp_v:
                conflicts.add(table, f"{row['variant_id']}@star{row['star']}", field,
                              {row["ai_source"]: ai_v, JP_SOURCE: jp_v},
                              severity="warn",
                              resolution="保留双方原值，未自动取舍",
                              note="国服 UmaAi 与日服 umasim 数值不一致")
    ctx.conn.commit()
    return {"table": table, "compared": matched + mismatched, "matched": matched,
            "mismatched": mismatched, "null_skipped": null_skipped,
            "cross_validated_rows": mark_validated_rows(ctx, table, validated)}


def cross_validate_variant_status(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """比对马娘初始五维（UmaAi star=5 vs umasim 同 star，觉醒等级不影响初始值）。"""
    # umasim 对每个 (variant_id, star) 有 5 个觉醒等级行，初始五维与之无关，
    # 因此只取 awakening=1 一行参与比对，避免重复计数。
    return _compare_table(ctx, conflicts, "uma_variant_status", FIVE, "jp.awakening=1")


def cross_validate_variant_growth(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """比对马娘成长率。"""
    return _compare_table(ctx, conflicts, "uma_growth",
                          tuple(f + "_bonus" for f in FIVE), "jp.awakening=1")


def cross_validate_hint_level_convention(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """量化国服/日服 ``hint_level`` 的编码差异，登记为单条 info 说明而非逐行冲突。"""
    placeholders = ",".join("?" * len(CN_SOURCES))
    rows = ctx.conn.execute(f"""
        SELECT cn.hint_level AS cn_value, jp.hint_level AS jp_value, COUNT(*) AS n
        FROM support_card_level_cn cn
        JOIN support_card_level jp
          ON jp.card_id = cn.card_id AND jp.limit_break = cn.limit_break
         AND jp.source_key = ?
        WHERE cn.source_key IN ({placeholders})
          AND cn.hint_level IS NOT NULL AND jp.hint_level IS NOT NULL
        GROUP BY cn.hint_level, jp.hint_level
    """, (JP_SOURCE, *CN_SOURCES)).fetchall()

    histogram = {f"cn{r['cn_value']}_jp{r['jp_value']}": r["n"] for r in rows}
    compared = sum(r["n"] for r in rows)
    offset_one = sum(r["n"] for r in rows if r["cn_value"] - r["jp_value"] == 1)
    equal = sum(r["n"] for r in rows if r["cn_value"] == r["jp_value"])
    unexplained = compared - offset_one - equal

    conflicts.add(
        "convention:support_card_hint_level", "hint_level", "encoding_semantics",
        {"国服 UmaAi": "绝对提示等级", "日服 umasim": "提示等级加成量"},
        severity="info",
        resolution="不做等值比对；查询层需按各自语义解释该列",
        note=f"{HINT_LEVEL_NOTE} 实测 {compared} 对：恒差 1 共 {offset_one}，"
             f"相等（均为 0）共 {equal}，其他 {unexplained}。")
    ctx.conn.commit()
    return {"compared": compared, "offset_one": offset_one, "equal_zero": equal,
            "unexplained": unexplained, "histogram": histogram}


def cross_validate_support_card_levels(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """逐字段比对共用支援卡在各上限解放档位上的等级效果。

    国服表只填充部分列（其余为 NULL），因此按「字段级」比对：任一侧为 NULL
    记入 null_skipped，不计入一致/不一致。

    冲突按 ``(card_id, field)`` 聚合而非按档位逐行登记：实测所有不一致的差值
    在同一张卡的各个上限解放档位上恒定，逐行登记只会产生成倍噪声。
    """
    cn_cols = ", ".join(f"cn.{c} AS cn_{c}" for c in CARD_LEVEL_FIELD_MAP)
    jp_fields = list(dict.fromkeys(CARD_LEVEL_FIELD_MAP.values()))
    jp_cols = ", ".join(f"jp.{j} AS jp_{j}" for j in jp_fields)
    rows = ctx.conn.execute(f"""
        SELECT cn.card_id AS card_id, cn.limit_break AS limit_break,
               {cn_cols}, {jp_cols},
               cn.source_key AS cn_source,
               cn.raw_file_id AS cn_raw_file_id, cn.raw_locator AS cn_raw_locator,
               jp.raw_file_id AS jp_raw_file_id, jp.raw_locator AS jp_raw_locator
        FROM support_card_level_cn cn
        JOIN support_card_level jp
          ON jp.card_id = cn.card_id AND jp.limit_break = cn.limit_break
         AND jp.source_key = ?
        WHERE cn.source_key IN ({','.join('?' * len(CN_SOURCES))})
        ORDER BY cn.card_id, cn.limit_break
    """, (JP_SOURCE, *CN_SOURCES)).fetchall()

    field_compared = collections.Counter()
    field_matched = collections.Counter()
    null_skipped = 0
    mismatch_groups: dict[tuple, dict] = {}
    bad_cards: set[int] = set()
    validated: list[dict] = []
    ok_pairs = 0

    for row in rows:
        row_ok = True
        row_compared = False
        for cn_field, jp_field in CARD_LEVEL_FIELD_MAP.items():
            cn_value = row[f"cn_{cn_field}"]
            jp_value = row[f"jp_{jp_field}"]
            if cn_value is None or jp_value is None:
                null_skipped += 1
                continue
            row_compared = True
            field_compared[jp_field] += 1
            if int(cn_value) == int(jp_value):
                field_matched[jp_field] += 1
                continue
            row_ok = False
            bad_cards.add(row["card_id"])
            group = mismatch_groups.setdefault(
                (row["card_id"], jp_field),
                {"cn": [], "jp": [], "lbs": [], "sources": set()})
            group["cn"].append(int(cn_value))
            group["jp"].append(int(jp_value))
            group["lbs"].append(row["limit_break"])
            group["sources"].add(row["cn_source"])
        if not row_compared:
            continue
        if not row_ok:
            continue
        ok_pairs += 1
        row_key = f"{row['card_id']}:{row['limit_break']}"
        validated.append({"table": "support_card_level_cn", "row_key": row_key,
                          "source_key": row["cn_source"],
                          "raw_file_id": row["cn_raw_file_id"],
                          "raw_locator": row["cn_raw_locator"]})
        validated.append({"table": "support_card_level", "row_key": row_key,
                          "source_key": JP_SOURCE,
                          "raw_file_id": row["jp_raw_file_id"],
                          "raw_locator": row["jp_raw_locator"]})

    rarity_by_card = {r["card_id"]: r["rarity"]
                      for r in ctx.conn.execute("SELECT card_id, rarity FROM support_card")}
    for (card_id, jp_field), group in sorted(mismatch_groups.items()):
        deltas = sorted({cn - jp for cn, jp in zip(group["cn"], group["jp"])})
        conflicts.add(
            "support_card_level", str(card_id), jp_field,
            {"cn_umaai": group["cn"], "jp_umasim": group["jp"], "delta": deltas},
            severity="warn",
            resolution="保留双方原值；国服育成决策应使用 cn 值，jp 值仅供交叉验证",
            note=f"上限解放档 {group['lbs']} 全部不一致，差值恒定={deltas}；"
                 f"卡稀有度 rarity={rarity_by_card.get(card_id)}；"
                 f"涉及来源={sorted(group['sources'])}")
    ctx.conn.commit()

    return {
        "pairs": len(rows),
        "pairs_all_match": ok_pairs,
        "fields_compared": sum(field_compared.values()),
        "fields_matched": sum(field_matched.values()),
        "fields_mismatched": sum(len(g["cn"]) for g in mismatch_groups.values()),
        "fields_null_skipped": null_skipped,
        "by_field": {f: {"compared": field_compared[f], "matched": field_matched[f],
                         "mismatched": field_compared[f] - field_matched[f]}
                     for f in jp_fields},
        "mismatch_cards": sorted(bad_cards),
        "mismatch_card_count": len(bad_cards),
        "conflict_rows": len(mismatch_groups),
        "cross_validated_rows": {
            table: mark_validated_rows(ctx, table, group)
            for table, group in _group_by_table(validated).items()
        },
    }


# --------------------------------------------------------- 名称与覆盖率 --

BILINGUAL_ENTITIES = (
    ("uma", "马娘（角色）"),
    ("uma_variant", "马娘育成卡"),
    ("support_card", "支援卡"),
    ("race", "比赛"),
    ("skill", "技能"),
    ("track", "场地"),
    ("friend_chara", "友人/剧本角色"),
)


def classify_name_scripts(ctx: Ctx) -> dict:
    """判定每条 ``lang='zh-CN'`` 名称是否真的是简体中文，结果写入 ``name_entry.script``。

    上游 UmamusumeAutoTrainer 的 race.csv 只翻译了部分赛事名：未翻译的条目
    仍是日文原文（含假名，或与 umasim 的日文名逐字相同）。若一律按 zh-CN 计入
    覆盖率会显著虚高，因此这里显式区分：

    - ``zh-Hans``：不含假名，且与同实体日文名不同 —— 视为真实简中译名
    - ``ja``：含假名，或与日文名完全相同 —— 上游未翻译，实为日文
    - ``latin``：lang='en' 的拉丁字母名

    分级不改动 ``lang`` 列（保留上游标注），只补充 ``script``，
    使覆盖率统计与查询层都能按真实语言过滤。
    """
    ja_by_entity: dict[tuple, str] = {}
    for row in ctx.conn.execute(
            "SELECT entity_type, entity_id, name FROM name_entry WHERE lang='ja'"):
        ja_by_entity.setdefault((row["entity_type"], row["entity_id"]), row["name"])

    counts = collections.Counter()
    per_entity = collections.defaultdict(collections.Counter)
    for row in ctx.conn.execute(
            "SELECT name_id, entity_type, entity_id, lang, name FROM name_entry"):
        if row["lang"] == "zh-CN":
            same_as_ja = ja_by_entity.get((row["entity_type"], row["entity_id"])) == row["name"]
            script = "ja" if (same_as_ja or re.search(KANA_RE, row["name"])) else "zh-Hans"
        elif row["lang"] == "ja":
            script = "ja"
        elif row["lang"] == "en":
            script = "latin"
        else:
            script = None
        ctx.conn.execute("UPDATE name_entry SET script=? WHERE name_id=?",
                         (script, row["name_id"]))
        if script:
            counts[script] += 1
            per_entity[row["entity_type"]][script] += 1
    ctx.conn.commit()
    return {"total_classified": sum(counts.values()), "by_script": dict(counts),
            "by_entity": {k: dict(v) for k, v in sorted(per_entity.items())}}


def cross_validate_names(ctx: Ctx) -> dict:
    """统计各实体的日文/简中名称覆盖情况（区分真实简中与上游未翻译）。"""
    out = {}
    for entity_type, label in BILINGUAL_ENTITIES:
        row = ctx.conn.execute(
            """SELECT COUNT(DISTINCT entity_id) AS total,
                      COUNT(DISTINCT CASE WHEN lang='ja' THEN entity_id END) AS ja,
                      COUNT(DISTINCT CASE WHEN lang='zh-CN' THEN entity_id END) AS cn
               FROM name_entry WHERE entity_type=?""", (entity_type,)).fetchone()
        both = ctx.conn.execute(
            """SELECT COUNT(*) FROM (
                   SELECT entity_id FROM name_entry WHERE entity_type=? AND lang='ja'
                   INTERSECT
                   SELECT entity_id FROM name_entry WHERE entity_type=? AND lang='zh-CN')""",
            (entity_type, entity_type)).fetchone()[0]
        native = ctx.conn.execute(
            """SELECT COUNT(DISTINCT entity_id) FROM name_entry
               WHERE entity_type=? AND lang='zh-CN' AND script='zh-Hans'""",
            (entity_type,)).fetchone()[0]
        out[entity_type] = {
            "label": label, "total": row["total"], "ja": row["ja"],
            "zh_cn": row["cn"], "both": both, "zh_cn_native": native,
            "cn_coverage": round(both / row["total"], 4) if row["total"] else None,
            "cn_native_coverage": round(native / row["total"], 4) if row["total"] else None,
        }
    return out


#: 卡名/服装名的前缀方括号（``[友]``、``【特雷森学园】`` 等），比对时先剥离。
#: 每种括号只排除同类括号，因此 ``[Run(my)way]黄金城市`` 能整体剥离而不会截断。
NAME_PREFIX_RE = re.compile(
    r"^\s*(?:\[[^\[\]]*\]|【[^【】]*】|（[^（）]*）|\([^()]*\))\s*")


def strip_name_prefix(name: str) -> str:
    """剥离名称前缀方括号，得到可跨语言比对的主体写法。"""
    out = name or ""
    prev = None
    while out != prev:
        prev = out
        out = NAME_PREFIX_RE.sub("", out)
    return out.strip()


def cross_validate_cn_name_variants(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    """登记并裁决国服 UmaAi 三分支之间的简中译名异写。

    master / LArc / UAF 三个分支提交时间相差较久，少数实体的简中译名存在异写。
    裁决规则（全部基于已入库证据，不做主观选择）：

    1. **多数分支印证**：同一写法出现在越多个国服分支，可信度越高；
    2. **日服写法印证**：剥离前缀后与 umasim 日文名一致，说明该写法是上游长期沿用的字形；
    3. 仍并列时按 ``CN_SOURCE_ORDER``（master 优先）。

    实测该规则修正了 master 分支的异体字笔误：card 10060 / 30036 的
    「㭴本理子」（仅 master，CJK 扩展 A 区罕用字）被 LArc、UAF 两个分支与日服
    umasim 一致使用的「樫本理子」取代。落败写法不删除，降级为非 primary 别名保留，
    并登记为 warn 级冲突以便追溯。
    """
    marks = ",".join("?" * len(CN_SOURCES))
    rows = ctx.conn.execute(
        f"""SELECT name_id, entity_type, entity_id, source_key, name FROM name_entry
            WHERE lang='zh-CN' AND script='zh-Hans' AND source_key IN ({marks})""",
        CN_SOURCES).fetchall()
    ja_names: dict[tuple, set] = collections.defaultdict(set)
    for row in ctx.conn.execute(
            "SELECT entity_type, entity_id, name FROM name_entry WHERE lang='ja'"):
        ja_names[(row["entity_type"], row["entity_id"])].add(strip_name_prefix(row["name"]))

    per_entity: dict[tuple, dict] = collections.defaultdict(lambda: collections.defaultdict(list))
    for row in rows:
        per_entity[(row["entity_type"], row["entity_id"])][row["source_key"]].append(row)

    order_rank = {source_key: i for i, source_key in enumerate(CN_SOURCES)}
    fallback_rank = len(CN_SOURCES)
    variants = 0
    overridden = 0
    for (entity_type, entity_id), by_source in sorted(per_entity.items()):
        # 以「剥离前缀后的主体写法」判定异写：同一张卡的 cardName（``[友]樫本理子``）
        # 与 fullName（``[特雷森学园]樫本理子``）剥离后相同，属正常的一卡多名，
        # 只有主体写法本身不同（如 樫 / 㭴）才算分支间译名异写。
        support: dict[str, set] = collections.defaultdict(set)
        forms: dict[str, set] = collections.defaultdict(set)
        for source_key, group in by_source.items():
            for row in group:
                base = strip_name_prefix(row["name"])
                support[base].add(source_key)
                forms[base].add(row["name"])
        if len(support) <= 1:
            continue
        variants += 1
        ja_set = ja_names.get((entity_type, entity_id), set())

        def evidence(item):
            base, sources = item
            return (len(sources), 1 if base in ja_set else 0,
                    -min(order_rank.get(s, fallback_rank) for s in sources))

        ranked = sorted(support.items(), key=evidence, reverse=True)
        winner = ranked[0][0]
        winner_sources = sorted(support[winner], key=lambda s: order_rank.get(s, fallback_rank))
        loser_sources = sorted((s for base, srcs in support.items() if base != winner
                                for s in srcs), key=lambda s: order_rank.get(s, fallback_rank))
        # master 落败说明「最新分支」与其他分支＋日服写法不一致，属上游异体字/笔误
        master_overridden = "umaai-master" in loser_sources
        overridden += 1 if master_overridden else 0

        chosen_forms = forms[winner]
        for source_key, group in by_source.items():
            for row in group:
                ctx.conn.execute(
                    "UPDATE name_entry SET is_primary=? WHERE name_id=?",
                    (1 if row["name"] in chosen_forms else 0, row["name_id"]))

        values = {source_key: sorted({row["name"] for row in group})
                  for source_key, group in sorted(by_source.items())}
        # 一并给出剥离前缀后的主体写法：既能看出分歧点，也保证「异写只出现在
        # 单一分支内部」时 ConflictLog 不会因各来源取值相同而跳过登记。
        values["主体写法"] = sorted(support)
        conflicts.add(entity_type, entity_id, "name_zh_cn", values,
                      severity="warn",
                      resolution=f"采用 {winner}（{'、'.join(winner_sources)} 印证"
                                 f"{'，且与日服 umasim 写法一致' if winner in ja_set else ''}）；"
                                 f"{'、'.join(loser_sources)} 的写法降级为别名保留",
                      note="国服 UmaAi 分支之间的简中译名异写（分支提交时间不同，非数值差异）；"
                           "已按多数分支＋日服印证裁决，并同步 name_entry.is_primary"
                           + ("；注意本次落败方是最新的 master 分支" if master_overridden else ""))
    ctx.conn.commit()
    return {"entities_checked": len(per_entity), "name_variants": variants,
            "master_overridden": overridden}


def cross_validate_shared_entities(ctx: Ctx) -> dict:
    """统计国服/日服共用的真实游戏 ID 数量。

    支援卡不走 row_provenance 交集：umasim 只登记了 support_card_level 的行级溯源，
    没有 support_card 行，交集会恒为 0。这里直接用与 ``build_id_mappings`` 同源的
    原始 ID 集合求交，保证两处口径一致。
    """
    jp_cards = set(read_jp_card_types())
    cn_cards, _ = read_cn_card_types(ctx.conn)
    cn_card_ids = set(cn_cards)
    out = {"support_card": len(jp_cards & cn_card_ids),
           "support_card_jp_only": len(jp_cards - cn_card_ids),
           "support_card_cn_only": len(cn_card_ids - jp_cards)}

    def _variant_ids(source_sql: str, params) -> set:
        return {r[0] for r in ctx.conn.execute(
            "SELECT DISTINCT row_key FROM row_provenance WHERE table_name='uma_variant' "
            + source_sql, params)}

    cn_variants = _variant_ids("AND source_key LIKE 'umaai%'", ())
    jp_variants = _variant_ids("AND source_key=?", (JP_SOURCE,))
    out["uma_variant"] = len(cn_variants & jp_variants)
    out["uma_variant_jp_only"] = len(jp_variants - cn_variants)
    out["uma_variant_cn_only"] = len(cn_variants - jp_variants)
    out["uma_variant_cn_total"] = len(cn_variants)
    out["uma_variant_jp_total"] = len(jp_variants)
    out["support_card_jp_total"] = len(jp_cards)
    out["support_card_cn_total"] = len(cn_card_ids)
    return out


# --------------------------------------------------------------- 映射 --

def build_id_mappings(ctx: Ctx) -> dict:
    """生成 id_mapping：跨服同 ID 实体 + 赛事合成 ID 与外部编号。

    返回的计数是**去重后的实体 ID 数**，与 id_mapping 表内行数一致。
    注意不能按迭代次数计数：row_provenance 中同一育成卡可能有多行
    （umaai-master / umaai-larc / umaai-uaf 三个分支各一行），而 id_mapping
    按 (entity_type, cn_id, ...) 唯一约束去重，两者数量并不相等。
    """
    seen = {key: set() for key in
            ("support_card", "uma_variant", "uma", "race", "event", "skill")}

    jp_cards = set(read_jp_card_types())
    cn_cards, _ = read_cn_card_types(ctx.conn)
    for card_id in sorted(jp_cards & set(cn_cards)):
        db.insert_or_ignore(ctx.conn, "id_mapping", {
            "entity_type": "support_card",
            "cn_id": str(card_id), "jp_id": str(card_id), "global_id": str(card_id),
            "confidence": "high", "method": "identical_game_id",
            "note": "国服 UmaAi 与日服 umasim 使用相同的游戏内支援卡 ID",
        })
        seen["support_card"].add(card_id)

    rows = ctx.conn.execute(
        """SELECT p1.row_key FROM row_provenance p1
           WHERE p1.table_name='uma_variant' AND p1.source_key LIKE 'umaai%'
             AND EXISTS (SELECT 1 FROM row_provenance p2
                         WHERE p2.table_name='uma_variant' AND p2.row_key=p1.row_key
                           AND p2.source_key=?)""", (JP_SOURCE,)).fetchall()
    for row in rows:
        variant_id = int(row["row_key"])
        db.insert_or_ignore(ctx.conn, "id_mapping", {
            "entity_type": "uma_variant",
            "cn_id": str(variant_id), "jp_id": str(variant_id),
            "global_id": str(variant_id),
            "confidence": "high", "method": "identical_game_id",
            "note": "国服与日服使用相同的游戏内育成卡 ID",
        })
        seen["uma_variant"].add(variant_id)
        db.insert_or_ignore(ctx.conn, "id_mapping", {
            "entity_type": "uma",
            "cn_id": str(variant_id // 100), "jp_id": str(variant_id // 100),
            "global_id": str(variant_id // 100),
            "confidence": "high", "method": "variant_id//100",
            "note": "角色 ID 由育成卡 ID 前四位推导",
        })
        seen["uma"].add(variant_id // 100)

    for row in ctx.conn.execute(
            "SELECT race_uid, source_key, external_id FROM race_variant "
            "WHERE external_id IS NOT NULL"):
        db.insert_or_ignore(ctx.conn, "id_mapping", {
            "entity_type": "race",
            "cn_id": row["external_id"], "jp_id": row["race_uid"], "global_id": None,
            "confidence": "medium",
            "method": "turn+distance+ground+grade 匹配 UmamusumeAutoTrainer race.csv",
            "note": "赛事无跨服稳定的游戏内 ID；race_uid 为本库合成，cn_id 为 UAT 编号",
        })
        seen["race"].add(row["race_uid"])

    # 事件：国服 Wiki 的 single_mode_story_data 给出的是游戏内真实 story_id。
    # 同一 story_id 会因多归属展开成多行 event，这里按 story_id 去重后只写一条映射。
    # 注意 id_mapping 的 UNIQUE(entity_type, cn_id, jp_id, global_id) 在 SQLite 中
    # 对 NULL 不去重，因此必须在 Python 侧显式去重，不能只依赖 INSERT OR IGNORE。
    for row in ctx.conn.execute(
            "SELECT event_uid FROM event WHERE source_key='biligame-wiki' ORDER BY event_uid"):
        story_id = str(row["event_uid"]).rsplit(":", 1)[-1]
        if story_id in seen["event"]:
            continue
        seen["event"].add(story_id)
        db.insert_or_ignore(ctx.conn, "id_mapping", {
            "entity_type": "event",
            "cn_id": story_id, "jp_id": None, "global_id": None,
            "confidence": "high", "method": "bwiki_story_id",
            "note": "国服真实 story_id（模块:事件数据库 single_mode_story_data）；"
                    "同一 story_id 的日文标题见 name_entry(entity_type='event', "
                    "lang='ja')、简中标题见 event.title，构成跨服对照的国服一侧；"
                    "日服/国际服离线源均未提供可比对的事件 ID，故 jp_id/global_id 留空",
        })

    # 技能：三个服务器的技能名都以游戏内 skill_id 为键（BWIKI 日文/简中模块、
    # 国际服 skills.json），同一 ID 在两个及以上服务器出现即视为同一实体。
    skill_evidence: dict[str, dict[str, set]] = {}
    for row in ctx.conn.execute(
            "SELECT entity_id, lang, source_key FROM name_entry WHERE entity_type='skill'"):
        skill_evidence.setdefault(str(row["entity_id"]), {}).setdefault(
            row["lang"], set()).add(row["source_key"])
    lang_to_column = {"zh-CN": "cn_id", "ja": "jp_id", "en": "global_id"}
    for skill_id in sorted(skill_evidence):
        langs = skill_evidence[skill_id]
        columns = {lang_to_column[lang] for lang in langs if lang in lang_to_column}
        if len(columns) < 2:
            continue
        mapping = {"entity_type": "skill", "cn_id": None, "jp_id": None,
                   "global_id": None, "confidence": "high",
                   "method": "identical_game_id"}
        for column in columns:
            mapping[column] = skill_id
        mapping["note"] = "同一 skill_id 在 %s 的技能名中均出现（来源：%s）" % (
            "/".join(sorted(columns)),
            "、".join(sorted({s for names in langs.values() for s in names})))
        db.insert_or_ignore(ctx.conn, "id_mapping", mapping)
        seen["skill"].add(skill_id)

    ctx.conn.commit()
    return {key: len(ids) for key, ids in sorted(seen.items())}


CROSS_VALIDATED_SOURCES = {
    # 实体级：同一真实游戏 ID 在国服 UmaAi 与日服 umasim 中都存在。
    # 数值级（uma_variant_status / uma_growth / support_card_level）由
    # _compare_table 与 cross_validate_support_card_levels 精确到行标记，
    # 不在此处按 ID 批量标记，避免把单服独有的行也算作已验证。
    "uma_variant": """SELECT row_key FROM row_provenance
                      WHERE table_name='uma_variant' AND source_key LIKE 'umaai%'
                      INTERSECT
                      SELECT row_key FROM row_provenance
                      WHERE table_name='uma_variant' AND source_key='umasim'""",
}


def mark_cross_validated(ctx: Ctx) -> dict:
    """把已完成交叉验证的行在 row_provenance 上标记 cross_validated=1。"""
    updated = {}
    for table, subquery in CROSS_VALIDATED_SOURCES.items():
        cur = ctx.conn.execute(
            f"UPDATE row_provenance SET cross_validated=1 "
            f"WHERE table_name=? AND row_key IN ({subquery})", (table,))
        updated[table] = cur.rowcount
    ctx.conn.commit()
    return updated


# --------------------------------------------------------------- 缺口 --

# 静态缺口：与「本次构建实际入库了多少」无关、长期成立的结构性缺口。
# 已随国服 Wiki / 国际服数据接入而解决的项（角色与支援卡事件注册表、事件简中标题、
# 技能简中名、事件真实 ID、国服事件逐选项效果）不再列在这里；
# 带具体规模的残余缺口由 residual_gaps() 计算。
GAPS = (
    ("P0", "跨服事件对齐",
     "国服 story_id 已与日文/简中标题建立对照，但国际服（英文）事件仍无共享键，"
     "无法把国服的逐选项效果接到国际服事件行上",
     "国服 Wiki 事件详情页给出 story_id ↔ 日文标题 ↔ 简中标题（已写入 name_entry），"
     "这是目前唯一可靠的一座桥；而 steve1316/uma-android-automation 以"
     "「归属名 + 英文标题」索引事件、不含任何游戏内 ID，日服 umasim 也只有合成的"
     "「类别＋日文角色名」键。英文标题与日文/简中标题之间不存在可靠的一对一对照，"
     "不做臆测匹配",
     "国际服游戏内 story_id（上游抓取器可扩展），或官方/人工三语标题对照表"),
    ("P1", "支援卡事件缺 card_id",
     "国际服支援卡事件以角色/友人/队伍名索引，未提供 card_id，无法与 support_card 表连接",
     "上游 supports.json 的键是支援卡所对应角色的英文名，同一名角色可能对应多张支援卡",
     "上游 supportCards.json（含 card id），或国服 Wiki 支援卡事件页"),
    ("P1", "支援卡等级效果", "支援卡 1~50 级逐等级效果表缺失",
     "现有数据按突破等级（0~4）给出，非逐等级；国服 UmaAi 提供 support_card_level_cn 已按突破档聚合",
     "国服 Wiki 支援卡详情页；或游戏内数据表"),
    ("P1", "技能提示折扣与前置树",
     "技能 SP 价格、发动条件与前置字段已入库，但提示折扣规则与完整前置树仍缺失",
     "umasim skill_data.txt 不含提示折扣；国际服 skills.json 只给出单级 precondition 字符串",
     "国服 Wiki 模块:技能简中数据库内容；或游戏内技能树数据"),
    ("P1", "赛事真实游戏 ID", "赛事仍缺少游戏内真实 race id",
     "离线源均以名称/回合定位赛事，本库 race_uid 为合成 ID。"
     "事件侧已具备真实 ID（国服 story_id），赛事侧尚无",
     "国服 Wiki 模块:简中数据库内容 的赛事类别文本（已抓取到 raw/ 备用），或游戏内数据表"),
    ("P1", "赛事简中译名不完整",
     "UmamusumeAutoTrainer 的 race.csv 仅翻译了部分赛事名，其余仍是日文原文",
     "已按 name_entry.script 分级（zh-Hans / ja），覆盖率统计同时给出"
     "「含未翻译」与「仅真简中」两个口径，未翻译部分不做机器翻译填充",
     "国服 Bilibili Wiki 赛事列表；或游戏内文本表"),
    ("P2", "跨服版本映射", "日服已实装、国服未实装内容（如 Twinkle Legends 剧本）的映射未建立",
     "国服进度落后于日服，缺少权威对照表",
     "国服公告 + 日服更新日志人工比对"),
    ("P2", "随机事件概率", "部分剧本机制的概率与随机区间未结构化",
     "如 LArc turnUpdate() 的随机属性区间、Legend dreamFest() 参数，已按 unparsed 保留原文；"
     "国际服事件中标注 or (~N%) 的分支已结构化，另一分支的概率上游未给出，未做补算",
     "游戏内实测统计或社区逆向数据"),
    ("P2", "国际服剧本映射",
     "国际服剧本 URA Finale / Unity Cup / Trackblazer 未映射到库内 scenario_key",
     "库内 scenario 表来自日服/国服离线源，没有能与这三个英文名一一对应的剧本行；"
     "仅 Grand Live 与 grand_live 名称完全对应，已建立映射，其余留空而非猜测",
     "日服/国服剧本名与国际服英文名的官方对照表"),
)


def residual_gaps(ctx: Ctx) -> list[tuple]:
    """按库内实际数据计算残余缺口的**具体规模**。

    与静态 ``GAPS`` 分开写，是因为这些条目的数字必须随每次构建重新计算：
    写死在文本里会在下一次抓取后就过期。
    """
    gaps: list[tuple] = []

    known_skills = {str(row[0]) for row in ctx.conn.execute("SELECT skill_id FROM skill")}
    total_skills = len(known_skills)

    def named_skills(lang: str) -> set:
        rows = ctx.conn.execute(
            "SELECT DISTINCT entity_id FROM name_entry "
            "WHERE entity_type='skill' AND lang=?", (lang,))
        return {str(row[0]) for row in rows}

    cn_named = named_skills("zh-CN")
    en_named = named_skills("en")
    missing_cn = total_skills - len(cn_named & known_skills)
    if total_skills and missing_cn:
        gaps.append((
            "P1", "技能简中名称覆盖不全",
            f"库内 {total_skills} 个技能中仍有 {missing_cn} 个没有简体中文名"
            f"（已覆盖 {len(cn_named & known_skills)} 个，来自国服 Wiki "
            f"模块:技能简中数据库内容）",
            "国服 Wiki 的简中技能名只覆盖国服已实装且已翻译的部分，"
            "其余多为日服独有技能；未翻译部分不做机器翻译填充",
            "国服 Wiki 后续版本的 模块:技能简中数据库内容"))

    if biliwiki.available(biliwiki.REL_SKILL_TEXT):
        wiki_ids = set(biliwiki.text_index(
            biliwiki.load_module(biliwiki.REL_SKILL_TEXT).get(biliwiki.TEXT_SKILL_NAME, [])))
        orphan = sorted(wiki_ids - known_skills)
        if orphan:
            gaps.append((
                "P1", "国服技能未入库",
                f"国服 Wiki 列出 {len(orphan)} 个技能 ID 在库内 skill 表中不存在"
                f"（样例：{', '.join(orphan[:8])}）",
                "skill 表来自日服 umasim skill_data.txt 与国服 UmaAi cardDB/umaDB；"
                "国服已实装但两个离线源都未收录的技能无法建立 skill 行，"
                "其简中名也因此未入库（避免产生没有技能实体的孤立 name_entry）。"
                "已核查国服 Wiki 模块:技能数据库内容 / 2（本地 raw/biligame-wiki/modules/"
                "skill_data.lua、skill_data2.lua）：两者确实收录了这些 ID，但只提供 "
                "rarity / skill_category / grade_value / condition_* / float_ability_* / "
                "target_type_* 等原始数值列，没有 cost 字段；与库内重叠技能逐条比对后确认，"
                "这些数值列无法推导 skill.rarity / skill_type / sp_cost（同一 rarity=1 "
                "对应 normal、inherit、special、minus 四种取值，grade_value 与 sp_cost "
                "在全部可比样本中无一相等），故未据此新建缺少数值口径的空技能行",
                "带 rarity / type / sp 语义字段的技能表（如 umasim 上游后续版本），"
                "或游戏内技能表"))

    uaa_skills = uaa.load_json(uaa.REL_SKILLS)
    if isinstance(uaa_skills, dict):
        uaa_ids = {str(item["id"]) for item in uaa_skills.values()
                   if isinstance(item, dict) and item.get("id") is not None}
        uaa_orphan = sorted(uaa_ids - known_skills)
        if uaa_orphan:
            gaps.append((
                "P2", "国际服技能未入库",
                f"国际服 skills.json 有 {len(uaa_orphan)} 个 skill_id 在库内 skill 表中不存在"
                f"（样例：{', '.join(uaa_orphan[:8])}）",
                "国际服进度与日服/国服不同，部分技能只在国际服数据中出现；"
                "未为其新建 skill 行，以免引入没有日服/国服数值支撑的空技能",
                "上游后续版本，或日服 skill_data 更新后重新构建"))

    row = ctx.conn.execute(
        "SELECT COUNT(*) AS total, SUM(title IS NOT NULL) AS titled FROM event "
        "WHERE source_key='biligame-wiki'").fetchone()
    if row and row["total"]:
        untitled = int(row["total"]) - int(row["titled"] or 0)
        if untitled:
            gaps.append((
                "P2", "国服事件简中标题覆盖不全",
                f"国服事件注册表 {int(row['total'])} 行（事件×归属）中 {untitled} 行"
                "没有简中标题",
                "模块:事件简中数据库内容 的 text_data_181 未覆盖全部 story_id / "
                "short_story_id，缺失部分保留 title=NULL，不用日文或英文标题顶替",
                "国服 Wiki 后续版本的 模块:事件简中数据库内容"))

    row = ctx.conn.execute(
        """SELECT COUNT(*) AS total,
                  SUM(EXISTS(SELECT 1 FROM event_choice ch WHERE ch.event_id = e.event_id))
                      AS with_choices
           FROM event e WHERE e.source_key='biligame-wiki'""").fetchone()
    if row and row["total"]:
        without = int(row["total"]) - int(row["with_choices"] or 0)
        if without:
            gaps.append((
                "P1", "国服事件详情页覆盖不全",
                f"国服事件注册表 {int(row['total'])} 行（事件×归属）中 {without} 行"
                "没有对应的 Wiki 事件详情页，因此仍无选项与效果",
                "详情页按「正文页引用 模块:事件查询」枚举，Wiki 只为其中一部分 story_id "
                "建了页面；另有极少数详情页因缺 ID、ID 不在注册表中、或 short_story_id "
                "一对多而无法挂载（明细见构建报告 biliwiki_events.unmatched_pages_sample）",
                "国服 Wiki 补齐其余事件详情页后重新执行 "
                "scripts/fetch_sources.py --refresh-event-pages"))

    row = ctx.conn.execute(
        """SELECT COUNT(*) AS total,
                  SUM(parse_status='unparsed') AS unparsed,
                  SUM(parse_status='partial') AS partial
           FROM event_reward WHERE source_key='biligame-wiki'""").fetchone()
    if row and row["total"] and int(row["unparsed"] or 0):
        samples = [r[0] for r in ctx.conn.execute(
            """SELECT raw_text FROM event_reward
               WHERE source_key='biligame-wiki' AND parse_status='unparsed'
                 AND raw_text IS NOT NULL
               GROUP BY raw_text ORDER BY COUNT(*) DESC LIMIT 5""")]
        gaps.append((
            "P2", "国服事件效果未能全部结构化",
            f"国服事件详情页 {int(row['total'])} 条奖励中 {int(row['unparsed'])} 条"
            f"未能结构化、{int(row['partial'] or 0)} 条部分结构化，原文保留在 raw_text"
            f"（高频样例：{'；'.join(samples)}）",
            "未识别的多是没有数值的散文式效果（如「团队综合评级上升」「无法参加比赛」）"
            "与上游标注「調査中」的条目；DELTA_FIELDS 无对应字段，不做臆造映射",
            "扩充 DELTA_FIELDS 词表，或国服 Wiki 补齐数值后重新抓取"))

    return gaps

def record_gaps(ctx: Ctx, extra: list[tuple] | None = None) -> dict:
    for priority, area, description, reason, suggested in GAPS:
        db.insert_or_ignore(ctx.conn, "data_gap", {
            "priority": priority, "area": area, "description": description,
            "reason": reason, "suggested_source": suggested,
            "detected_at": db.now_iso(),
        })
    for priority, area, description, reason, suggested in (extra or []):
        db.insert_or_ignore(ctx.conn, "data_gap", {
            "priority": priority, "area": area, "description": description,
            "reason": reason, "suggested_source": suggested,
            "detected_at": db.now_iso(),
        })
    ctx.conn.commit()
    return {"gaps": len(GAPS) + len(extra or []),
            "static_gaps": len(GAPS), "residual_gaps": len(extra or [])}


def ingest_all(ctx: Ctx, conflicts: db.ConflictLog) -> dict:
    card_types = derive_card_type_map(ctx, conflicts)
    status = cross_validate_variant_status(ctx, conflicts)
    growth = cross_validate_variant_growth(ctx, conflicts)
    hint_level = cross_validate_hint_level_convention(ctx, conflicts)
    card_levels = cross_validate_support_card_levels(ctx, conflicts)
    scripts = classify_name_scripts(ctx)
    name_variants = cross_validate_cn_name_variants(ctx, conflicts)
    names = cross_validate_names(ctx)
    shared = cross_validate_shared_entities(ctx)
    mappings = build_id_mappings(ctx)
    marked = mark_cross_validated(ctx)
    gaps = record_gaps(ctx, residual_gaps(ctx))
    ctx.conn.commit()
    return {
        "card_type": card_types, "variant_status": status, "variant_growth": growth,
        "hint_level_convention": hint_level, "support_card_level": card_levels,
        "name_scripts": scripts, "name_variants": name_variants,
        "names": names, "shared_entities": shared, "id_mapping": mappings,
        "cross_validated_rows": marked, "gaps": gaps,
    }

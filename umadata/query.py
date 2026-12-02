"""UmaData 只读查询接口。

供 UmaEngine 的决策引擎、UmaAi 适配器与 OpenCV 识别层调用：
所有方法都只做 SELECT，不修改数据库。返回值为 ``dict`` / ``list[dict]``，
便于直接 JSON 序列化。

典型用法::

    from umadata.query import UmaDataClient

    with UmaDataClient() as client:
        card = client.get_support_card(30019)
        deltas = client.event_deltas("larc:after_action:...")

设计约定：
- 名称查询统一走 ``name_entry``，支持 ``zh-CN`` → ``ja`` → ``en`` 回退，
  调用方永远拿到"当前最佳可用名称"，同时可用 ``names()`` 取全部语言。
- 事件奖励统一展平为 State Delta（见 ``event_deltas``），
  未知/无法解析的内容保留在 ``event_reward.raw_text`` 与 ``parse_status``，不臆造数值。
"""
from __future__ import annotations

import json
import os
import sqlite3
from typing import Any, Iterable, Sequence

from .paths import DB_PATH

LANG_FALLBACK = ("zh-CN", "ja", "en")
"""名称回退顺序：优先国服简中，其次日服日文，最后国际服英文。"""

STATUS_TYPES = ("speed", "stamina", "power", "guts", "wisdom")


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict]:
    return [dict(row) for row in rows]


def loads(value: Any) -> Any:
    """安全解析 JSON 列：非字符串或解析失败时原样返回。"""
    if not isinstance(value, str) or not value:
        return value
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return value


class UmaDataError(RuntimeError):
    """查询接口相关错误（如数据库缺失）。"""


class UmaDataClient:
    """``UmaData.db`` 的只读访问门面。"""

    def __init__(self, db_path: str | None = None, *, read_only: bool = False) -> None:
        path = db_path or DB_PATH
        if not os.path.isfile(path):
            raise UmaDataError(
                f"数据库不存在：{path}；请先运行 scripts/build_db.py")
        self.db_path = path
        if read_only:
            uri = "file:" + path.replace("\\", "/") + "?mode=ro"
            self._conn = sqlite3.connect(uri, uri=True)
        else:
            self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.text_factory = str

    # ------------------------------------------------------------------
    # 生命周期与底层查询工具
    # ------------------------------------------------------------------
    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "UmaDataClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    @property
    def connection(self) -> sqlite3.Connection:
        return self._conn

    def _all(self, sql: str, params: Sequence[Any] = ()) -> list[dict]:
        return rows_to_dicts(self._conn.execute(sql, tuple(params)).fetchall())

    def _one(self, sql: str, params: Sequence[Any] = ()) -> dict | None:
        row = self._conn.execute(sql, tuple(params)).fetchone()
        return dict(row) if row is not None else None

    def _scalar(self, sql: str, params: Sequence[Any] = (), default: Any = None) -> Any:
        row = self._conn.execute(sql, tuple(params)).fetchone()
        return row[0] if row is not None else default

    @staticmethod
    def _like(keyword: str) -> str:
        return "%" + keyword.replace("%", r"\%").replace("_", r"\_") + "%"

    # ------------------------------------------------------------------
    # 名称与 ID 映射
    # ------------------------------------------------------------------
    def names(self, entity_type: str, entity_id: Any) -> dict[str, list[str]]:
        """返回 ``{lang: [name, ...]}``，同一语言可能有多个别名。

        别名顺序是确定的：先 ``is_primary``，再按 ``CN_SOURCE_ORDER`` 的国服分支
        优先级（master > LArc > UAF > 其他来源），最后按名称。因此当三个分支对同一
        实体给出不同简中译名时，``name()`` 取到的是 master 的写法，与
        ``crossval.cross_validate_cn_name_variants`` 登记的取舍一致，
        不再依赖名称码点排序的偶然结果。
        """
        other = len(self.CN_SOURCE_ORDER)
        rank = " ".join("WHEN '%s' THEN %d" % (src_key, i)
                        for i, src_key in enumerate(self.CN_SOURCE_ORDER))
        sql = ("SELECT lang, name FROM name_entry WHERE entity_type=? AND entity_id=? "
               f"ORDER BY is_primary DESC, lang, CASE source_key {rank} "
               f"ELSE {other} END, name")
        rows = self._all(sql, (entity_type, str(entity_id)))
        out: dict[str, list[str]] = {}
        for row in rows:
            out.setdefault(row["lang"], []).append(row["name"])
        return out

    def name(self, entity_type: str, entity_id: Any, lang: str = "zh-CN",
             fallback: bool = True) -> str | None:
        """取单一名称，缺失时按 ``LANG_FALLBACK`` 回退。"""
        found = self.names(entity_type, entity_id)
        if found.get(lang):
            return found[lang][0]
        if fallback:
            for alt in LANG_FALLBACK:
                if found.get(alt):
                    return found[alt][0]
        return None

    def bilingual(self, entity_type: str, entity_id: Any) -> dict[str, str | None]:
        """同时给出简中与日文名称，缺失为 ``None``（不填充、不猜测）。"""
        found = self.names(entity_type, entity_id)
        return {"zh-CN": found.get("zh-CN", [None])[0],
                "ja": found.get("ja", [None])[0],
                "en": found.get("en", [None])[0]}

    def id_mappings(self, entity_type: str | None = None, cn_id: Any = None,
                    jp_id: Any = None, global_id: Any = None) -> list[dict]:
        clauses, params = [], []
        for column, value in (("entity_type", entity_type), ("cn_id", cn_id),
                              ("jp_id", jp_id), ("global_id", global_id)):
            if value is not None:
                clauses.append(f"{column}=?")
                params.append(str(value) if column != "entity_type" else value)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT * FROM id_mapping" + where +
                         " ORDER BY entity_type, cn_id, jp_id", params)

    def resolve_id(self, entity_type: str, *, cn_id: Any = None, jp_id: Any = None,
                   global_id: Any = None) -> dict | None:
        """按任一服务器 ID 解析跨服映射，返回首条匹配。"""
        rows = self.id_mappings(entity_type, cn_id=cn_id, jp_id=jp_id,
                                global_id=global_id)
        return rows[0] if rows else None

    # ------------------------------------------------------------------
    # 马娘（角色本体 / 育成卡变体）
    # ------------------------------------------------------------------
    def list_umas(self, server: str | None = None, keyword: str | None = None,
                  limit: int | None = None, offset: int = 0) -> list[dict]:
        """角色本体列表，附带简中/日文名称与各服务器变体数。"""
        sql = ("SELECT u.chara_id, u.data_status, "
               "  (SELECT COUNT(*) FROM uma_variant v WHERE v.chara_id=u.chara_id) AS variants, "
               "  (SELECT COUNT(*) FROM uma_variant v WHERE v.chara_id=u.chara_id AND v.server=?) AS variants_cn "
               "FROM uma u")
        params: list[Any] = [server or "cn"]
        if keyword:
            sql += (" WHERE EXISTS (SELECT 1 FROM name_entry n "
                    "  WHERE n.entity_type IN ('uma','uma_variant') "
                    "  AND n.entity_id IN (CAST(u.chara_id AS TEXT), "
                    "     (SELECT CAST(v.variant_id AS TEXT) FROM uma_variant v WHERE v.chara_id=u.chara_id)) "
                    "  AND n.name LIKE ? ESCAPE '\\')")
            params.append(self._like(keyword))
        sql += " ORDER BY u.chara_id LIMIT ? OFFSET ?"
        params += [limit if limit is not None else -1, offset]
        rows = self._all(sql, params)
        for row in rows:
            row["name"] = self.name("uma", row["chara_id"])
            row["names"] = self.bilingual("uma", row["chara_id"])
        return rows

    def get_uma(self, chara_id: int) -> dict | None:
        row = self._one("SELECT * FROM uma WHERE chara_id=?", (chara_id,))
        if row is None:
            return None
        row["names"] = self.bilingual("uma", chara_id)
        row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        row["aptitude"] = self.aptitude(chara_id)
        row["variants"] = self.list_variants(chara_id=chara_id)
        return row

    def list_variants(self, chara_id: int | None = None, server: str | None = None,
                      keyword: str | None = None, limit: int | None = None) -> list[dict]:
        """育成卡变体（同一角色的不同服装/星级版本）。"""
        clauses, params = [], []
        if chara_id is not None:
            clauses.append("v.chara_id=?")
            params.append(chara_id)
        if server:
            clauses.append("v.server=?")
            params.append(server)
        if keyword:
            clauses.append("EXISTS (SELECT 1 FROM name_entry n WHERE n.entity_type='uma_variant' "
                           "AND n.entity_id=CAST(v.variant_id AS TEXT) AND n.name LIKE ? ESCAPE '\\')")
            params.append(self._like(keyword))
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all(
            "SELECT v.variant_id, v.chara_id, v.rarity, v.max_star, v.image_color, "
            "v.source_key, v.server, v.fetched_at FROM uma_variant v" + where +
            " ORDER BY v.variant_id LIMIT ?",
            params + [limit if limit is not None else -1])
        for row in rows:
            row["names"] = self.bilingual("uma_variant", row["variant_id"])
            row["name"] = row["names"]["zh-CN"] or row["names"]["ja"] or row["names"]["en"]
        return rows

    def get_variant(self, variant_id: int) -> dict | None:
        row = self._one("SELECT * FROM uma_variant WHERE variant_id=?", (variant_id,))
        if row is None:
            return None
        row["names"] = self.bilingual("uma_variant", variant_id)
        row["name"] = row["names"]["zh-CN"] or row["names"]["ja"] or row["names"]["en"]
        row["status"] = self.best_variant_status(variant_id)
        row["growth"] = self.growth(variant_id)
        row["aptitude"] = self.aptitude(row["chara_id"]) if row["chara_id"] else None
        return row

    def find_uma(self, keyword: str) -> dict:
        """按名称模糊搜索，同时命中角色本体与育成卡变体。"""
        return {"uma": self.list_umas(keyword=keyword),
                "uma_variant": self.list_variants(keyword=keyword)}

    def variant_status(self, variant_id: int, star: int | None = None,
                       awakening: int | None = None,
                       source_key: str | None = None) -> list[dict]:
        """五维初始属性。``star``/``awakening`` 为 None 时返回全部档位。"""
        clauses, params = ["variant_id=?"], [variant_id]
        for column, value in (("star", star), ("awakening", awakening),
                              ("source_key", source_key)):
            if value is not None:
                clauses.append(f"{column}=?")
                params.append(value)
        return self._all(
            "SELECT * FROM uma_variant_status WHERE " + " AND ".join(clauses) +
            " ORDER BY star DESC, awakening DESC, source_key", params)

    def best_variant_status(self, variant_id: int) -> dict | None:
        """满破满觉（最高 star/awakening）的五维，缺档位时自动降级。"""
        rows = self.variant_status(variant_id)
        return rows[0] if rows else None

    def growth(self, variant_id: int, star: int | None = None,
               awakening: int | None = None) -> list[dict]:
        """成长率（加成）。同一 variant 的多来源行都会返回，便于交叉验证。"""
        clauses, params = ["variant_id=?"], [variant_id]
        for column, value in (("star", star), ("awakening", awakening)):
            if value is not None:
                clauses.append(f"{column}=?")
                params.append(value)
        return self._all(
            "SELECT * FROM uma_growth WHERE " + " AND ".join(clauses) +
            " ORDER BY star DESC, awakening DESC, source_key", params)

    def aptitude(self, subject_id: int, subject_type: str = "uma") -> dict | None:
        """场地/距离/跑法适性。``*_rank`` 为数值，``*_rank_text`` 为原始等级字符。"""
        return self._one("SELECT * FROM uma_aptitude WHERE subject_type=? AND subject_id=? "
                         "ORDER BY source_key LIMIT 1", (subject_type, subject_id))

    def goals(self, chara_id: int) -> list[dict]:
        """育成目标（按 goal_index 排序），附赛事解析结果。"""
        rows = self._all("SELECT * FROM uma_goal WHERE chara_id=? "
                         "ORDER BY goal_index, source_key", (chara_id,))
        for row in rows:
            row["race"] = self.get_race(row["race_uid"]) if row["race_uid"] else None
        return rows

    def skill_hints(self, variant_id: int, star: int | None = None,
                    awakening: int | None = None) -> list[dict]:
        clauses, params = ["variant_id=?"], [variant_id]
        for column, value in (("star", star), ("awakening", awakening)):
            if value is not None:
                clauses.append(f"{column}=?")
                params.append(value)
        return self._all("SELECT * FROM uma_skill_hint WHERE " + " AND ".join(clauses) +
                         " ORDER BY star, awakening, skill_name", params)

    def turn_flags(self, variant_id: int, flag: str | None = None) -> list[dict]:
        """回合标记：``race``（目标赛）/``prefer_race``（推荐赛）/``red``（红因子）。"""
        clauses, params = ["variant_id=?"], [variant_id]
        if flag:
            clauses.append("flag=?")
            params.append(flag)
        return self._all("SELECT * FROM uma_turn_flag WHERE " + " AND ".join(clauses) +
                         " ORDER BY turn, flag", params)

    def free_races(self, variant_id: int) -> list[dict]:
        return self._all("SELECT * FROM uma_free_race WHERE variant_id=? "
                         "ORDER BY start_turn", (variant_id,))

    def factor_values(self, variant_id: int | None = None,
                      variant_name: str | None = None) -> list[dict]:
        """继承因子（蓝因子）数值。"""
        clauses, params = [], []
        if variant_id is not None:
            clauses.append("variant_id=?")
            params.append(variant_id)
        if variant_name:
            clauses.append("variant_name=?")
            params.append(variant_name)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT * FROM factor_value" + where +
                         " ORDER BY variant_name, status_type", params)

    # ------------------------------------------------------------------
    # 支援卡
    # ------------------------------------------------------------------
    def list_support_cards(self, card_type: str | None = None, server: str | None = None,
                           rarity: int | None = None, chara_id: int | None = None,
                           keyword: str | None = None,
                           limit: int | None = None) -> list[dict]:
        """支援卡列表。``card_type`` 取值见 ``CARD_TYPE_BY_NAME``（friend/group 已修正）。"""
        clauses, params = [], []
        for column, value in (("card_type", card_type), ("server", server),
                              ("rarity", rarity), ("chara_id", chara_id)):
            if value is not None:
                clauses.append(f"c.{column}=?")
                params.append(value)
        if keyword:
            clauses.append("EXISTS (SELECT 1 FROM name_entry n WHERE n.entity_type='support_card' "
                           "AND n.entity_id=CAST(c.card_id AS TEXT) AND n.name LIKE ? ESCAPE '\\')")
            params.append(self._like(keyword))
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all("SELECT * FROM support_card c" + where +
                         " ORDER BY c.card_id LIMIT ?",
                         params + [limit if limit is not None else -1])
        for row in rows:
            row["names"] = self.bilingual("support_card", row["card_id"])
            row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        return rows

    def get_support_card(self, card_id: int, *, with_levels: bool = True) -> dict | None:
        row = self._one("SELECT * FROM support_card WHERE card_id=?", (card_id,))
        if row is None:
            return None
        row["names"] = self.bilingual("support_card", card_id)
        row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        row["uma_name"] = self.name("uma", row["chara_id"]) if row["chara_id"] else None
        if with_levels:
            row["levels"] = self.level_effects(card_id)
        row["skills"] = self.card_skills(card_id)
        row["hint_status"] = self.hint_status(card_id)
        return row

    def find_support_card(self, keyword: str) -> list[dict]:
        return self.list_support_cards(keyword=keyword)

    #: 国服（UmaAi）列名 → 日服（umasim）列名的对应关系，用于合并与交叉验证。
    #: 与 ``ingest/crossval.py`` 的同名表保持一致：``hint_level`` **不在表内**，
    #: 因为两侧编码语义不同（国服存「绝对提示等级」，日服存「提示等级加成量」），
    #: 等值比对会产生上千条伪冲突。该字段改由 ``CARD_LEVEL_SEMANTIC_DIFF_FIELDS``
    #: 单独并列返回，只展示不判定。
    CARD_LEVEL_FIELD_MAP = {
        "you_qing": "friend",                       # 友情加成
        "gan_jing": "motivation",                   # 干劲效果
        "initial_jiban": "initial_relation",        # 初始羁绊
        "hint_prob_increase": "hint_frequency",     # 提示发生率
        "de_yi_lv": "specialty_rate",               # 得意率
    }

    #: 两侧语义不同、不做等值比对的字段（仍原样返回，由调用方自行解释）。
    CARD_LEVEL_SEMANTIC_DIFF_FIELDS = ("hint_level",)

    #: 国服三个 UmaAi 分支的合并优先级。master 字段最全：``hint_level``、
    #: ``event_recovery_amount_up``、``event_effect_up`` 只有 master 分支有值。
    #: 与 ``crossval`` 的「采用 umaai-master 的值」约定一致。
    CN_SOURCE_ORDER = ("umaai-master", "umaai-larc", "umaai-uaf")

    #: 合并国服分支行时不参与 coalesce 的溯源列。
    CN_PROVENANCE_COLUMNS = ("source_key", "raw_file_id", "raw_locator",
                             "server", "fetched_at")

    def _merge_cn_branch_rows(self, rows: list[dict]) -> dict:
        """把同一 ``(card_id, limit_break)`` 的多个国服分支行合并为一行。

        ``support_card_level_cn`` 对每个 ``(card_id, limit_break)`` 最多有 3 行
        （UmaAi 的 master / LArc / UAF 三个分支）。实测三分支在全部数值列上
        不存在值级冲突，差异只表现为「某分支为 NULL 而 master 有值」，
        因此按 ``CN_SOURCE_ORDER`` 逐列 coalesce 是无损的。真出现值级冲突时，
        保留优先级最高的值并登记到 ``cn_branch_conflicts``，不静默吞掉。

        合并结果额外带三个键：``cn_sources``（参与合并的分支）、
        ``cn_filled_from``（哪些列由非首选分支补上）、``cn_branch_conflicts``。
        """
        order = self.CN_SOURCE_ORDER
        ordered = sorted(rows, key=lambda row: order.index(row["source_key"])
                         if row["source_key"] in order else len(order))
        merged = dict(ordered[0])
        filled_from: dict[str, str] = {}
        conflicts: list[dict] = []
        for row in ordered[1:]:
            for column, value in row.items():
                if column in self.CN_PROVENANCE_COLUMNS:
                    continue
                current = merged.get(column)
                if current is None and value is not None:
                    merged[column] = value
                    filled_from[column] = row["source_key"]
                elif (current is not None and value is not None
                        and str(current) != str(value)):
                    conflicts.append({"column": column,
                                      "values": {merged["source_key"]: current,
                                                 row["source_key"]: value}})
        merged["cn_sources"] = [row["source_key"] for row in ordered]
        merged["cn_filled_from"] = filled_from
        merged["cn_branch_conflicts"] = conflicts
        return merged

    def level_effects(self, card_id: int, limit_break: int | None = None) -> list[dict]:
        """按上限解放档位合并日服/国服两套等级效果。

        返回每个 ``limit_break`` 一条记录：

        - ``jp``：umasim 全字段；
        - ``cn``：UmaAi 简中字段，已把 master/LArc/UAF 三个分支合并为一行
          （见 :meth:`_merge_cn_branch_rows`），因此 master 独有的 ``hint_level``
          等列不会丢失；
        - ``agreement``：``CARD_LEVEL_FIELD_MAP`` 中两侧同义字段的一致性；
        - ``semantic_diff``：``hint_level`` 这类语义不同的字段，只并列不判定；
        - ``all_match``：``agreement`` 是否全部一致（无可比字段时为 ``None``）。
        """
        jp_rows = {row["limit_break"]: row for row in self._all(
            "SELECT * FROM support_card_level WHERE card_id=? ORDER BY limit_break",
            (card_id,))}
        cn_groups: dict[Any, list[dict]] = {}
        for row in self._all(
                "SELECT * FROM support_card_level_cn WHERE card_id=? "
                "ORDER BY limit_break, source_key", (card_id,)):
            cn_groups.setdefault(row["limit_break"], []).append(row)
        cn_rows = {lb: self._merge_cn_branch_rows(group)
                   for lb, group in cn_groups.items()}
        out: list[dict] = []
        for lb in sorted(set(jp_rows) | set(cn_rows)):
            if limit_break is not None and lb != limit_break:
                continue
            jp = jp_rows.get(lb)
            cn = cn_rows.get(lb)
            agreement: dict[str, dict] = {}
            semantic_diff: dict[str, dict] = {}
            if jp and cn:
                for cn_field, jp_field in self.CARD_LEVEL_FIELD_MAP.items():
                    cn_value, jp_value = cn.get(cn_field), jp.get(jp_field)
                    if cn_value is None or jp_value is None:
                        continue
                    agreement[jp_field] = {"cn": cn_value, "jp": jp_value,
                                           "match": int(cn_value) == int(jp_value)}
                for field in self.CARD_LEVEL_SEMANTIC_DIFF_FIELDS:
                    cn_value, jp_value = cn.get(field), jp.get(field)
                    if cn_value is None and jp_value is None:
                        continue
                    semantic_diff[field] = {"cn": cn_value, "jp": jp_value}
            if cn:
                for column in ("bonus_json", "initial_bonus_json", "hint_bonus_json"):
                    if cn.get(column):
                        cn[column] = loads(cn[column])
            out.append({"limit_break": lb, "jp": jp, "cn": cn,
                        "agreement": agreement,
                        "semantic_diff": semantic_diff,
                        "all_match": all(v["match"] for v in agreement.values())
                        if agreement else None})
        return out

    def card_skills(self, card_id: int) -> list[dict]:
        """支援卡可习得技能（持有名称，可能为日文）。"""
        rows = self._all("SELECT * FROM support_card_skill WHERE card_id=? "
                         "ORDER BY skill_name", (card_id,))
        for row in rows:
            matched = self.skill_by_name(row["skill_name"], lang=row["lang"] or "ja")
            row["skill_id"] = matched["skill_id"] if matched else None
        return rows

    def hint_status(self, card_id: int) -> list[dict]:
        return self._all("SELECT * FROM support_card_hint_status WHERE card_id=? "
                         "ORDER BY status_type", (card_id,))

    # ------------------------------------------------------------------
    # 技能
    # ------------------------------------------------------------------
    def get_skill(self, skill_id: str | int) -> dict | None:
        row = self._one("SELECT * FROM skill WHERE skill_id=?", (str(skill_id),))
        if row is None:
            return None
        row["name"] = self.name("skill", row["skill_id"], lang="ja")
        row["invokes"] = self.skill_invokes(row["skill_id"])
        return row

    def skill_by_name(self, name: str, lang: str = "ja") -> dict | None:
        """按名称精确匹配技能（技能表主键为 ID，名称存于 name_entry）。"""
        row = self._one(
            "SELECT s.* FROM skill s JOIN name_entry n "
            "ON n.entity_type='skill' AND n.entity_id=s.skill_id "
            "WHERE n.name=? AND n.lang=? LIMIT 1", (name, lang))
        if row is None:
            return None
        row["name"] = name
        return row

    def list_skills(self, rarity: str | None = None, skill_type: str | None = None,
                    holder: str | None = None, server: str | None = None,
                    limit: int | None = None, offset: int = 0) -> list[dict]:
        clauses, params = [], []
        for column, value in (("rarity", rarity), ("skill_type", skill_type),
                              ("holder", holder), ("server", server)):
            if value is not None:
                clauses.append(f"s.{column}=?")
                params.append(value)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all("SELECT s.* FROM skill s" + where +
                         " ORDER BY s.skill_id LIMIT ? OFFSET ?",
                         params + [limit if limit is not None else -1, offset])
        for row in rows:
            row["name"] = self.name("skill", row["skill_id"], lang="ja")
        return rows

    def search_skills(self, keyword: str, limit: int | None = None) -> list[dict]:
        """按技能名或持有者模糊搜索。"""
        like = self._like(keyword)
        rows = self._all(
            "SELECT DISTINCT s.* FROM skill s LEFT JOIN name_entry n "
            "ON n.entity_type='skill' AND n.entity_id=s.skill_id "
            "WHERE n.name LIKE ? ESCAPE '\\' OR s.holder LIKE ? ESCAPE '\\' "
            "ORDER BY s.skill_id LIMIT ?", (like, like, limit if limit is not None else -1))
        for row in rows:
            row["name"] = self.name("skill", row["skill_id"], lang="ja")
        return rows

    def skill_invokes(self, skill_id: str | int) -> list[dict]:
        rows = self._all("SELECT * FROM skill_invoke WHERE skill_id=? ORDER BY invoke_index",
                         (str(skill_id),))
        for row in rows:
            row["conditions"] = loads(row.get("conditions_json"))
            row["effects"] = loads(row.get("effects_json"))
        return rows

    def skill_info_texts(self, skill_name: str | None = None,
                         holder: str | None = None,
                         limit: int | None = None) -> list[dict]:
        clauses, params = [], []
        if skill_name:
            clauses.append("skill_name=?")
            params.append(skill_name)
        if holder:
            clauses.append("holder=?")
            params.append(holder)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT * FROM skill_info_text" + where +
                         " ORDER BY skill_name LIMIT ?",
                         params + [limit if limit is not None else -1])

    # ------------------------------------------------------------------
    # 赛事 / 场地
    # ------------------------------------------------------------------
    def list_races(self, turn: int | None = None, grade: str | None = None,
                   distance_type: str | None = None, ground: str | None = None,
                   server: str | None = None, limit: int | None = None) -> list[dict]:
        clauses, params = [], []
        for column, value in (("turn", turn), ("grade", grade),
                              ("distance_type", distance_type), ("ground", ground),
                              ("server", server)):
            if value is not None:
                clauses.append(f"r.{column}=?")
                params.append(value)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all("SELECT r.* FROM race r" + where + " ORDER BY r.turn, r.race_uid LIMIT ?",
                         params + [limit if limit is not None else -1])
        for row in rows:
            row["names"] = self.bilingual("race", row["race_uid"])
            row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        return rows

    def get_race(self, race_uid: str) -> dict | None:
        row = self._one("SELECT * FROM race WHERE race_uid=?", (race_uid,))
        if row is None:
            return None
        row["names"] = self.bilingual("race", race_uid)
        row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        row["variants"] = self._all(
            "SELECT * FROM race_variant WHERE race_uid=? ORDER BY source_key", (race_uid,))
        return row

    def races_by_turn(self, turn: int) -> list[dict]:
        return self.list_races(turn=turn)

    def list_tracks(self) -> list[dict]:
        rows = self._all("SELECT * FROM track ORDER BY track_id")
        for row in rows:
            row["names"] = self.bilingual("track", row["track_id"])
            row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        return rows

    def get_track(self, track_id: int) -> dict | None:
        row = self._one("SELECT * FROM track WHERE track_id=?", (track_id,))
        if row is None:
            return None
        row["names"] = self.bilingual("track", track_id)
        row["name"] = row["names"]["zh-CN"] or row["names"]["ja"]
        row["courses"] = self.list_courses(track_id=track_id)
        return row

    def list_courses(self, track_id: int | None = None,
                     limit: int | None = None) -> list[dict]:
        clauses, params = [], []
        if track_id is not None:
            clauses.append("track_id=?")
            params.append(track_id)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all("SELECT * FROM course" + where + " ORDER BY course_id LIMIT ?",
                         params + [limit if limit is not None else -1])
        for row in rows:
            for column in ("corners_json", "straights_json", "slopes_json",
                           "course_set_status_json"):
                if row.get(column):
                    row[column.replace("_json", "")] = loads(row[column])
        return rows

    # ------------------------------------------------------------------
    # 事件（UmaEngine 适配器的主要入口）
    # ------------------------------------------------------------------
    def list_events(self, category: str | None = None, owner_type: str | None = None,
                    owner_id: str | None = None, scenario_key: str | None = None,
                    parse_status: str | None = None,
                    limit: int | None = None) -> list[dict]:
        """事件列表。``parse_status`` 过滤到含该类奖励的事件。"""
        clauses, params = [], []
        for column, value in (("category", category), ("owner_type", owner_type),
                              ("owner_id", owner_id), ("scenario_key", scenario_key)):
            if value is not None:
                clauses.append(f"e.{column}=?")
                params.append(value)
        if parse_status:
            clauses.append(
                "EXISTS (SELECT 1 FROM event_choice ch JOIN event_reward rw "
                "ON rw.choice_id=ch.choice_id WHERE ch.event_id=e.event_id "
                "AND rw.parse_status=?)")
            params.append(parse_status)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT e.* FROM event e" + where +
                         " ORDER BY e.category, e.event_uid LIMIT ?",
                         params + [limit if limit is not None else -1])

    def get_event(self, event_uid: str) -> dict | None:
        row = self._one("SELECT * FROM event WHERE event_uid=?", (event_uid,))
        if row is None:
            return None
        row["choices"] = self.choices(row["event_id"])
        return row

    def event_with_choices(self, event_uid: str) -> dict | None:
        """完整事件树：事件 → 选项 → 奖励 → State Delta。"""
        event = self.get_event(event_uid)
        if event is None:
            return None
        for choice in event["choices"]:
            choice["rewards"] = self.rewards(choice["choice_id"])
        return event

    def events_for_owner(self, owner_type: str, owner_id: str) -> list[dict]:
        """某角色 / 支援卡 / 剧本名下的全部事件。"""
        return self.list_events(owner_type=owner_type, owner_id=str(owner_id))

    def choices(self, event_id: int) -> list[dict]:
        rows = self._all("SELECT * FROM event_choice WHERE event_id=? ORDER BY choice_index",
                         (event_id,))
        for row in rows:
            row["condition"] = loads(row.get("condition_json"))
        return rows

    def rewards(self, choice_id: int) -> list[dict]:
        rows = self._all("SELECT * FROM event_reward WHERE choice_id=? ORDER BY reward_id",
                         (choice_id,))
        for row in rows:
            row["condition"] = loads(row.get("condition_json"))
            row["deltas"] = self.reward_deltas(row["reward_id"])
        return rows

    def reward_deltas(self, reward_id: int) -> list[dict]:
        return self._all("SELECT * FROM state_delta WHERE reward_id=? ORDER BY delta_id",
                         (reward_id,))

    def event_deltas(self, event_uid: str) -> list[dict]:
        """把事件的全部奖励展平为 State Delta 列表，供 UmaAi 适配器直接消费。

        每条记录带上选项与奖励的概率、条件与解析状态；``combined_probability``
        为「选项概率 × 奖励概率」（任一为空则取另一个，都为空则为 1.0）。
        ``parse_status != 'structured'`` 的条目仍会返回，调用方应据 ``raw_text``
        自行处理，不要当作 0 收益。
        """
        rows = self._all("""
            SELECT e.event_uid, e.category, e.owner_type, e.owner_id, e.owner_name,
                   e.title, e.title_lang, e.turn, e.phase, e.scenario_key,
                   e.chain_uid, e.chain_index, e.is_approximation,
                   ch.choice_index, ch.label AS choice_label,
                   ch.probability AS choice_probability,
                   ch.condition_json AS choice_condition_json,
                   rw.reward_id, rw.kind AS reward_kind,
                   rw.probability AS reward_probability,
                   rw.condition_json AS reward_condition_json,
                   rw.parse_status, rw.parse_note, rw.raw_text,
                   d.delta_id, d.field, d.op, d.value_num, d.value_text, d.target, d.note
            FROM event e
            JOIN event_choice ch ON ch.event_id = e.event_id
            JOIN event_reward rw ON rw.choice_id = ch.choice_id
            LEFT JOIN state_delta d ON d.reward_id = rw.reward_id
            WHERE e.event_uid = ?
            ORDER BY ch.choice_index, rw.reward_id, d.delta_id
        """, (event_uid,))
        for row in rows:
            row["choice_condition"] = loads(row.pop("choice_condition_json", None))
            row["reward_condition"] = loads(row.pop("reward_condition_json", None))
            choice_probability = row["choice_probability"]
            reward_probability = row["reward_probability"]
            if choice_probability is None and reward_probability is None:
                row["combined_probability"] = 1.0
            elif choice_probability is None:
                row["combined_probability"] = reward_probability
            elif reward_probability is None:
                row["combined_probability"] = choice_probability
            else:
                row["combined_probability"] = round(
                    choice_probability * reward_probability, 10)
        return rows

    def events_by_scenario(self, scenario_key: str) -> list[dict]:
        return self.list_events(scenario_key=scenario_key)

    def unparsed_rewards(self, limit: int | None = None) -> list[dict]:
        """无法结构化的奖励原文（保留待人工/后续数据源补全，不臆造数值）。"""
        rows = self._all("""
            SELECT e.event_uid, e.category, e.title, ch.choice_index,
                   rw.reward_id, rw.kind, rw.parse_status, rw.parse_note, rw.raw_text
            FROM event_reward rw
            JOIN event_choice ch ON ch.choice_id = rw.choice_id
            JOIN event e ON e.event_id = ch.event_id
            WHERE rw.parse_status IN ('unparsed','partial')
            ORDER BY rw.parse_status DESC, e.event_uid, ch.choice_index
            LIMIT ?
        """, (limit if limit is not None else -1,))
        return rows

    def delta_field_usage(self) -> list[dict]:
        """各 State Delta 字段的使用频次，用于核对 ``schema.DELTA_FIELDS`` 覆盖度。"""
        return self._all("SELECT field, op, COUNT(*) AS n FROM state_delta "
                         "GROUP BY field, op ORDER BY n DESC, field")

    # ------------------------------------------------------------------
    # 剧本 / 机制常量
    # ------------------------------------------------------------------
    def list_scenarios(self) -> list[dict]:
        return self._all("SELECT * FROM scenario ORDER BY scenario_key")

    def get_scenario(self, scenario_key: str) -> dict | None:
        row = self._one("SELECT * FROM scenario WHERE scenario_key=?", (scenario_key,))
        if row is None:
            return None
        row["constants"] = self.scenario_constants(scenario_key=scenario_key)
        row["notes"] = self.scenario_notes(scenario_key)
        row["events"] = self.list_events(scenario_key=scenario_key)
        return row

    def scenario_constants(self, scenario_key: str | None = None,
                           source_key: str | None = None) -> list[dict]:
        clauses, params = [], []
        if scenario_key:
            clauses.append("scenario_key=?")
            params.append(scenario_key)
        if source_key:
            clauses.append("source_key=?")
            params.append(source_key)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all("SELECT * FROM scenario_constant" + where +
                         " ORDER BY scenario_key, name", params)
        for row in rows:
            row["value"] = loads(row.get("value_json"))
        return rows

    def scenario_notes(self, scenario_key: str) -> list[dict]:
        """剧本机制的中文说明（来自上游 memo 文档，非数值）。"""
        return self._all("SELECT * FROM doc_note WHERE scope='scenario' AND scope_key=? "
                         "ORDER BY note_id", (scenario_key,))

    def training_bases(self, status_type: str | None = None) -> list[dict]:
        clauses, params = [], []
        if status_type:
            clauses.append("status_type=?")
            params.append(status_type)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT * FROM training_base" + where +
                         " ORDER BY status_type, level", params)

    def score_table(self, source_key: str | None = None,
                    status_value: int | None = None) -> list[dict]:
        clauses, params = [], []
        if source_key:
            clauses.append("source_key=?")
            params.append(source_key)
        if status_value is not None:
            clauses.append("status_value=?")
            params.append(status_value)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT * FROM score_table" + where + " ORDER BY status_value",
                         params)

    def status_effects(self, category: str | None = None) -> list[dict]:
        clauses, params = [], []
        if category:
            clauses.append("category=?")
            params.append(category)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self._all("SELECT * FROM status_effect" + where + " ORDER BY effect_key",
                         params)

    def factors(self) -> list[dict]:
        return self._all("SELECT * FROM factor ORDER BY factor_key")

    def enum_terms(self, term_group: str | None = None) -> list[dict]:
        if term_group:
            return self._all("SELECT * FROM enum_term WHERE term_group=? ORDER BY term_key",
                             (term_group,))
        return self._all("SELECT * FROM enum_term ORDER BY term_group, term_key")

    # ------------------------------------------------------------------
    # 溯源 / 覆盖率 / 冲突（自证与审计）
    # ------------------------------------------------------------------
    def sources(self) -> list[dict]:
        rows = self._all("SELECT * FROM source ORDER BY source_key")
        for row in rows:
            row["notes"] = loads(row.get("notes"))
        return rows

    def raw_files(self, source_key: str | None = None) -> list[dict]:
        if source_key:
            return self._all("SELECT * FROM raw_file WHERE source_key=? ORDER BY rel_path",
                             (source_key,))
        return self._all("SELECT * FROM raw_file ORDER BY rel_path")

    def provenance(self, table_name: str, row_key: str | None = None,
                   source_key: str | None = None) -> list[dict]:
        clauses, params = ["table_name=?"], [table_name]
        if row_key is not None:
            clauses.append("row_key=?")
            params.append(str(row_key))
        if source_key:
            clauses.append("source_key=?")
            params.append(source_key)
        return self._all("SELECT * FROM row_provenance WHERE " + " AND ".join(clauses) +
                         " ORDER BY row_key, source_key", params)

    def import_runs(self) -> list[dict]:
        return self._all("SELECT * FROM import_run ORDER BY run_id")

    def coverage(self) -> dict[str, Any]:
        """``coverage_stat`` 全量指标，按点号层级还原为嵌套 dict。"""
        out: dict[str, Any] = {}
        for row in self._all("SELECT stat_key, value, value_text FROM coverage_stat"):
            value = row["value"] if row["value"] is not None else row["value_text"]
            node = out
            parts = row["stat_key"].split(".")
            for part in parts[:-1]:
                node = node.setdefault(part, {})
                if not isinstance(node, dict):
                    break
            if isinstance(node, dict):
                node[parts[-1]] = value
        return out

    def coverage_stat(self, stat_key: str) -> Any:
        row = self._one("SELECT value, value_text FROM coverage_stat WHERE stat_key=?",
                        (stat_key,))
        if row is None:
            return None
        return row["value"] if row["value"] is not None else row["value_text"]

    def conflicts(self, severity: str | None = None,
                  entity_type: str | None = None) -> list[dict]:
        clauses, params = [], []
        for column, value in (("severity", severity), ("entity_type", entity_type)):
            if value:
                clauses.append(f"{column}=?")
                params.append(value)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self._all("SELECT * FROM data_conflict" + where +
                         " ORDER BY severity DESC, entity_type, entity_id, field", params)
        for row in rows:
            row["values"] = loads(row.get("values_json"))
        return rows

    def gaps(self, priority: str | None = None) -> list[dict]:
        if priority:
            return self._all("SELECT * FROM data_gap WHERE priority=? "
                             "ORDER BY area, description", (priority,))
        return self._all("SELECT * FROM data_gap ORDER BY priority, area, description")

    # ------------------------------------------------------------------
    # 概览
    # ------------------------------------------------------------------
    def summary(self) -> dict:
        """一页式概览：实体规模、事件结构化程度、名称覆盖率、完整性。"""
        cov = self.coverage()
        return {
            "db_path": self.db_path,
            "entities": cov.get("entities", {}),
            "events": cov.get("events", {}),
            "names": cov.get("names", {}),
            "scenarios": cov.get("scenarios", {}),
            "conflicts": cov.get("conflicts", {}),
            "provenance": cov.get("provenance", {}),
            "integrity": cov.get("integrity", {}),
            "import_runs": self.import_runs(),
        }

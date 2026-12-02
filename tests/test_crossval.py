"""交叉验证层测试。

分两部分：
1. 用**合成数据**直接验证 ``classify_name_scripts`` 的判定规则与
   ``mark_validated_rows`` 的溯源写入契约（不依赖 raw/）；
2. 用**构建产物**复核交叉验证结论已正确落库（需要 raw/，缺失时 skip）。
"""
from __future__ import annotations

import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

import support  # noqa: E402
from umadata import schema  # noqa: E402
from umadata.query import loads  # noqa: E402
from umadata.ingest import crossval as cv  # noqa: E402
from umadata.ingest.provenance import Ctx  # noqa: E402

FAKE_SOURCES = {
    "umasim": {"server": "jp", "fetched_at": "2026-01-01T00:00:00+0800"},
    "umaai-master": {"server": "cn", "fetched_at": "2026-01-02T00:00:00+0800"},
}


def memory_ctx() -> Ctx:
    """构造一个只含 schema 与外键目标行的内存库上下文，用于纯逻辑测试。

    row_provenance 的 source_key / run_id 是外键，因此必须先预置
    source 与 import_run 记录，否则写入会触发 FOREIGN KEY constraint failed。
    """
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    schema.apply_schema(conn)
    for key, meta in FAKE_SOURCES.items():
        conn.execute(
            "INSERT INTO source (source_key, name, kind, server, license, fetched_at) "
            "VALUES (?,?,?,?,?,?)",
            (key, key, "repo", meta["server"], "test-only", meta["fetched_at"]))
    conn.execute(
        "INSERT INTO import_run (run_id, started_at, script, status) VALUES (1,?,?,?)",
        ("2026-01-01T00:00:00+0800", "tests/test_crossval.py", "running"))
    # raw_file_id 同为外键，预置 10 个占位文件供测试引用
    for file_id in range(1, 11):
        conn.execute(
            "INSERT INTO raw_file (raw_file_id, source_key, rel_path, sha256, bytes, "
            "encoding, fetched_at) VALUES (?,?,?,?,?,?,?)",
            (file_id, "umasim", f"fake/file_{file_id}.txt",
             f"{file_id:064x}", 100 + file_id, "utf-8", "2026-01-01T00:00:00+0800"))
    conn.commit()
    return Ctx(conn, 1, dict(FAKE_SOURCES), {f"fake/file_{i}.txt": i for i in range(1, 11)})


def add_name(ctx: Ctx, entity_type: str, entity_id, lang: str, name: str) -> None:
    ctx.conn.execute(
        "INSERT INTO name_entry (entity_type, entity_id, lang, name, server, is_primary) "
        "VALUES (?,?,?,?,?,1)",
        (entity_type, str(entity_id), lang, name, "cn" if lang == "zh-CN" else "jp"))


class GroupByTableTest(unittest.TestCase):
    def test_groups_by_table_key(self):
        entries = [{"table": "a", "row_key": "1"},
                   {"table": "a", "row_key": "2"},
                   {"table": "b", "row_key": "3"}]
        grouped = cv._group_by_table(entries)
        self.assertEqual({"a", "b"}, set(grouped))
        self.assertEqual(2, len(grouped["a"]))
        self.assertEqual(1, len(grouped["b"]))

    def test_missing_table_goes_to_default(self):
        grouped = cv._group_by_table([{"row_key": "x"}])
        self.assertEqual({"_default": [{"row_key": "x"}]}, grouped)

    def test_empty_input(self):
        self.assertEqual({}, cv._group_by_table([]))


class ClassifyNameScriptsTest(unittest.TestCase):
    def setUp(self):
        self.ctx = memory_ctx()

    def tearDown(self):
        self.ctx.conn.close()

    def classify(self):
        return cv.classify_name_scripts(self.ctx)

    def scripts(self):
        return {r["name"]: r["script"] for r in self.ctx.conn.execute(
            "SELECT name, script FROM name_entry")}

    def test_zh_cn_identical_to_ja_is_marked_as_ja(self):
        add_name(self.ctx, "race", 1, "ja", "日本ダービー")
        add_name(self.ctx, "race", 1, "zh-CN", "日本ダービー")
        self.classify()
        self.assertEqual("ja", self.scripts()["日本ダービー"])

    def test_zh_cn_containing_kana_is_marked_as_ja(self):
        add_name(self.ctx, "race", 2, "ja", "皐月賞")
        add_name(self.ctx, "race", 2, "zh-CN", "皐月赏スペシャル")
        self.classify()
        self.assertEqual("ja", self.scripts()["皐月赏スペシャル"])

    def test_translated_zh_cn_is_marked_as_zh_hans(self):
        add_name(self.ctx, "race", 3, "ja", "日本ダービー")
        add_name(self.ctx, "race", 3, "zh-CN", "日本德比")
        self.classify()
        self.assertEqual("zh-Hans", self.scripts()["日本德比"])

    def test_ja_and_en_rows(self):
        add_name(self.ctx, "uma", 4, "ja", "スペシャルウィーク")
        add_name(self.ctx, "uma", 4, "en", "Special Week")
        self.classify()
        got = self.scripts()
        self.assertEqual("ja", got["スペシャルウィーク"])
        self.assertEqual("latin", got["Special Week"])

    def test_unsupported_lang_gets_no_script_and_is_not_counted(self):
        add_name(self.ctx, "uma", 5, "unknown", "Something")
        result = self.classify()
        self.assertIsNone(self.scripts()["Something"])
        self.assertEqual(0, result["total_classified"])

    def test_returns_totals_and_per_entity_breakdown(self):
        add_name(self.ctx, "race", 6, "ja", "ダービー")
        add_name(self.ctx, "race", 6, "zh-CN", "德比")
        add_name(self.ctx, "uma", 7, "ja", "ウマ娘")
        result = self.classify()
        self.assertEqual(3, result["total_classified"])
        self.assertEqual({"ja": 2, "zh-Hans": 1}, result["by_script"])
        # 日文行同样计入分级，因此 race 下同时有 ja 与 zh-Hans
        self.assertEqual({"ja": 1, "zh-Hans": 1}, result["by_entity"]["race"])
        self.assertEqual({"ja": 1}, result["by_entity"]["uma"])

    def test_classification_is_idempotent(self):
        add_name(self.ctx, "race", 8, "ja", "ダービー")
        add_name(self.ctx, "race", 8, "zh-CN", "ダービー")
        first = self.classify()
        second = self.classify()
        self.assertEqual(first, second)

    def test_lang_column_is_not_modified(self):
        add_name(self.ctx, "race", 9, "ja", "ダービー")
        add_name(self.ctx, "race", 9, "zh-CN", "ダービー")
        self.classify()
        langs = sorted(r[0] for r in self.ctx.conn.execute(
            "SELECT lang FROM name_entry WHERE entity_id='9'"))
        self.assertEqual(["ja", "zh-CN"], langs,
                         "分级只补 script 列，不得改动上游的 lang 标注")


class MarkValidatedRowsTest(unittest.TestCase):
    def setUp(self):
        self.ctx = memory_ctx()

    def tearDown(self):
        self.ctx.conn.close()

    def rows(self):
        return list(self.ctx.conn.execute(
            "SELECT table_name, row_key, source_key, raw_file_id, raw_locator, "
            "server, cross_validated FROM row_provenance ORDER BY row_key, source_key"))

    def test_inserts_new_rows_marked_validated(self):
        marked = cv.mark_validated_rows(self.ctx, "uma_variant_status", [
            {"row_key": "1001:5:0", "source_key": "umasim",
             "raw_file_id": 7, "raw_locator": "a.txt#L1"},
            {"row_key": "1001:5:0", "source_key": "umaai-master",
             "raw_file_id": 9, "raw_locator": "b.json#x"},
        ])
        self.assertEqual(2, marked)
        rows = self.rows()
        self.assertEqual(2, len(rows))
        self.assertTrue(all(r["cross_validated"] == 1 for r in rows))
        servers = {r["source_key"]: r["server"] for r in rows}
        self.assertEqual({"umasim": "jp", "umaai-master": "cn"}, servers)

    def test_existing_locator_is_preserved_on_remark(self):
        self.ctx.mark("uma_growth", "k1", "umasim", raw_locator="原始位置#L9")
        cv.mark_validated_rows(self.ctx, "uma_growth", [
            {"row_key": "k1", "source_key": "umasim",
             "raw_file_id": 3, "raw_locator": "新位置"},
        ])
        rows = self.rows()
        self.assertEqual(1, len(rows), "重复标记不应新增溯源行")
        self.assertEqual(1, rows[0]["cross_validated"])
        self.assertEqual("原始位置#L9", rows[0]["raw_locator"],
                         "已存在的 raw_locator 不得被覆盖")
        self.assertEqual(3, rows[0]["raw_file_id"], "缺失的 raw_file_id 应被补齐")

    def test_missing_optional_fields_allowed(self):
        marked = cv.mark_validated_rows(self.ctx, "uma", [
            {"row_key": "1001", "source_key": "umasim"},
        ])
        self.assertEqual(1, marked)
        row = self.rows()[0]
        self.assertIsNone(row["raw_file_id"])
        self.assertIsNone(row["raw_locator"])

    def test_different_sources_for_same_row_key_coexist(self):
        cv.mark_validated_rows(self.ctx, "uma_variant", [
            {"row_key": "1001", "source_key": "umasim"},
            {"row_key": "1001", "source_key": "umaai-master"},
        ])
        self.assertEqual(2, len(self.rows()))


class CnNameEvidenceTest(unittest.TestCase):
    """国服侧独立证据链：卡名前缀印证 cardType、简中异写裁决（合成数据）。"""

    def test_strip_name_prefix_handles_all_bracket_kinds(self):
        for raw, base in (("[友]樫本理子", "樫本理子"),
                          ("[特雷森学园]樫本理子", "樫本理子"),
                          ("【チーム】シリウス", "シリウス"),
                          ("[Run(my)way]黄金城市", "黄金城市"),
                          ("樫本理子", "樫本理子")):
            self.assertEqual(base, cv.strip_name_prefix(raw))

    def test_prefix_evidence_votes_per_card_type(self):
        cn_types = {1: {"umaai-master": 5, "umaai-larc": 5}, 2: {"umaai-master": 6}}
        cn_names = {1: {"umaai-master": "[友]甲", "umaai-larc": "[友]甲"},
                    2: {"umaai-master": "[团]乙"}}
        out = cv.cn_prefix_type_evidence(cn_types, cn_names)
        self.assertEqual({5: {"friend": 2}, 6: {"group": 1}}, out["votes"])
        self.assertEqual({5: 2, 6: 1}, out["cards"])
        self.assertEqual({5: 2, 6: 1}, out["branches"])
        self.assertEqual([], out["unprefixed"])

    def test_prefix_evidence_reports_unprefixed_instead_of_guessing(self):
        out = cv.cn_prefix_type_evidence({1: {"umaai-master": 5}},
                                         {1: {"umaai-master": "无前缀卡名"}})
        self.assertEqual({}, out["votes"])
        self.assertEqual(1, len(out["unprefixed"]))
        self.assertEqual(5, out["unprefixed"][0]["card_type_raw"])


class BuiltCrossvalResultTest(unittest.TestCase):
    """复核交叉验证结论是否正确落库（需要一次成功构建）。"""

    @classmethod
    def setUpClass(cls):
        cls.conn = support.open_db()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def stat(self, key):
        row = self.conn.execute(
            "SELECT value, value_text FROM coverage_stat WHERE stat_key=?", (key,)).fetchone()
        if row is None:
            return None
        return row["value"] if row["value"] is not None else row["value_text"]

    def test_derived_card_type_map_corrects_upstream_comment(self):
        self.assertEqual("friend", self.stat("crossval.card_type.derived_map.5"))
        self.assertEqual("group", self.stat("crossval.card_type.derived_map.6"))
        for code, name in ((0, "speed"), (1, "stamina"), (2, "power"),
                           (3, "guts"), (4, "wisdom")):
            self.assertEqual(name, self.stat(f"crossval.card_type.derived_map.{code}"))

    def test_card_type_derivation_had_no_ambiguity(self):
        # ambiguous_numbers 以 JSON 文本存放（列表），需用 loads 解析
        self.assertEqual([], loads(self.stat("crossval.card_type.ambiguous_numbers")))
        self.assertEqual(0, int(self.stat("crossval.card_type.branch_conflicts")))
        # 422 张两服共用卡投票，434 张国服卡被回填类型
        self.assertLessEqual(int(self.stat("crossval.card_type.shared_cards")),
                             int(self.stat("crossval.card_type.cards_updated")))
        votes = sum(int(self.stat(f"crossval.card_type.vote_detail.{code}.{name}"))
                    for code, name in ((0, "speed"), (1, "stamina"), (2, "power"),
                                       (3, "guts"), (4, "wisdom"),
                                       (5, "friend"), (6, "group")))
        self.assertEqual(int(self.stat("crossval.card_type.shared_cards")), votes)

    def test_name_script_totals_match_name_entry(self):
        total = int(self.stat("crossval.name_scripts.total_classified"))
        recounted = self.conn.execute(
            "SELECT COUNT(*) FROM name_entry WHERE script IS NOT NULL").fetchone()[0]
        self.assertEqual(total, recounted)
        for script in ("zh-Hans", "ja", "latin"):
            stat_value = int(self.stat(f"crossval.name_scripts.by_script.{script}"))
            db_value = self.conn.execute(
                "SELECT COUNT(*) FROM name_entry WHERE script=?", (script,)).fetchone()[0]
            self.assertEqual(stat_value, db_value, f"script={script} 计数不一致")

    def test_variant_status_and_growth_matched_everything(self):
        for table in ("variant_status", "variant_growth"):
            compared = int(self.stat(f"crossval.{table}.compared"))
            matched = int(self.stat(f"crossval.{table}.matched"))
            mismatched = int(self.stat(f"crossval.{table}.mismatched"))
            self.assertGreater(compared, 0)
            self.assertEqual(compared, matched + mismatched)
            self.assertEqual(compared, matched, f"{table} 存在未匹配的数值")

    def test_support_card_level_conflicts_are_counted(self):
        compared = int(self.stat("crossval.support_card_level.fields_compared"))
        matched = int(self.stat("crossval.support_card_level.fields_matched"))
        mismatched = int(self.stat("crossval.support_card_level.fields_mismatched"))
        self.assertEqual(compared, matched + mismatched)
        self.assertGreater(mismatched, 0, "应存在中日支援卡数值差异")
        self.assertEqual(int(self.stat("crossval.support_card_level.conflict_rows")),
                         self.conn.execute(
                             "SELECT COUNT(*) FROM data_conflict "
                             "WHERE entity_type='support_card_level'").fetchone()[0])

    def test_only_motivation_and_relation_fields_differ(self):
        prefix = "crossval.support_card_level.by_field."
        fields = {r[0][len(prefix):].split(".")[0] for r in self.conn.execute(
            "SELECT stat_key FROM coverage_stat WHERE stat_key LIKE ?",
            (prefix + "%.compared",))}
        self.assertTrue(fields)
        differing = [f for f in sorted(fields)
                     if int(self.stat(f"{prefix}{f}.mismatched")) > 0]
        self.assertEqual(["initial_relation", "motivation"], differing,
                         "支援卡等级差异应只出现在干劲效果与初始羁绊两个字段")

    def test_hint_level_histogram_explains_all_pairs(self):
        compared = int(self.stat("crossval.hint_level_convention.compared"))
        offset_one = int(self.stat("crossval.hint_level_convention.offset_one"))
        equal_zero = int(self.stat("crossval.hint_level_convention.equal_zero"))
        unexplained = int(self.stat("crossval.hint_level_convention.unexplained"))
        self.assertEqual(0, unexplained, "hint_level 差异应能被语义约定完全解释")
        self.assertEqual(compared, offset_one + equal_zero + unexplained)

    def test_id_mapping_counts_match_table(self):
        # 计数口径为去重后的实体 ID 数，必须与 id_mapping 表行数一致
        for entity in ("uma", "uma_variant", "support_card", "race"):
            stat_value = int(self.stat(f"crossval.id_mapping.{entity}"))
            db_value = self.conn.execute(
                "SELECT COUNT(*) FROM id_mapping WHERE entity_type=?", (entity,)).fetchone()[0]
            self.assertEqual(stat_value, db_value, f"{entity} 映射数不一致")

    def test_cn_prefix_evidence_covers_every_card(self):
        """国服三分支全量卡名都带类型前缀，且与日服投票逐编码一致。"""
        self.assertEqual(0, int(self.stat("crossval.card_type.cn_prefix_unprefixed")))
        total = 0
        for code, expected in ((0, "speed"), (1, "stamina"), (2, "power"),
                               (3, "guts"), (4, "wisdom"), (5, "friend"), (6, "group")):
            cards = int(self.stat(f"crossval.card_type.cn_prefix_cards.{code}"))
            votes = int(self.stat(f"crossval.card_type.cn_prefix_votes.{code}.{expected}"))
            total += cards
            self.assertEqual(cards, votes, f"cardType {code} 的前缀印证出现例外")
            self.assertEqual(expected, self.stat(f"crossval.card_type.derived_map.{code}"))
        self.assertGreater(total, 1000, "三分支卡名前缀印证应有足够样本量")

    def test_read_cn_card_types_returns_card_names(self):
        """回归：cardDB.json 的字段是 cardName/fullName，误读 name 会让前缀印证恒为空。"""
        if not support.RAW_READY:
            self.skipTest("raw/ 未就绪")
        _types, names = cv.read_cn_card_types(self.conn)
        self.assertTrue(names)
        self.assertTrue(all(per_source for per_source in names.values()))

    def test_enum_conflicts_downgraded_after_investigation(self):
        rows = self.conn.execute(
            "SELECT severity, values_json, resolution FROM data_conflict "
            "WHERE field='card_type_vs_upstream_comment' ORDER BY entity_id").fetchall()
        self.assertEqual(2, len(rows))
        for row in rows:
            self.assertEqual("warn", row["severity"], "排查后应降级为 warn")
            self.assertIn("证据链B", row["values_json"], "必须保留国服卡名前缀这条独立证据")
            self.assertIn("已排查", row["resolution"])

    def test_name_variant_metrics_match_conflicts(self):
        logged = self.conn.execute(
            "SELECT COUNT(*) FROM data_conflict WHERE field='name_zh_cn'").fetchone()[0]
        self.assertGreater(logged, 0)
        self.assertEqual(logged, int(self.stat("crossval.name_variants.name_variants")),
                         "登记的异写实体数必须与冲突条数一致")
        self.assertEqual(2, int(self.stat("crossval.name_variants.master_overridden")),
                         "card 10060 / 30036 的 master 异体字应被多数分支写法取代")

    def test_jp_card_types_readable_from_raw(self):
        if not support.RAW_READY:
            self.skipTest("raw/ 未就绪")
        types = cv.read_jp_card_types()
        self.assertGreater(len(types), 100)
        allowed = {v[0] for v in schema.SUPPORT_CARD_TYPES.values()} | \
            set(schema.CARD_TYPE_BY_NAME)
        unknown = {v for v in types.values() if v not in allowed}
        self.assertEqual(set(), unknown, "日服类型标签出现无法识别的取值")


if __name__ == "__main__":
    unittest.main()
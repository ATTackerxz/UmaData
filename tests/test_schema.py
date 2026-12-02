"""基础层测试：schema 建表与常量、db 访问层、textutil 编码工具。

这些用例不依赖 raw/ 数据，任何环境下都应可运行。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import sqlite3  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402

import support  # noqa: E402,F401  （负责把仓库根加入 sys.path）
from umadata import db, schema, textutil  # noqa: E402

EXPECTED_VIEWS = ("v_event_delta", "v_race_bilingual",
                  "v_support_card_cn", "v_uma_variant_cn")


def fresh_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    schema.apply_schema(conn)
    return conn


class ApplySchemaTest(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_conn()

    def test_declared_tables_all_created(self):
        created = {r[0] for r in self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'")}
        self.assertEqual([], [t for t in schema.TABLES if t not in created])
        self.assertEqual(len(schema.TABLES), len(set(schema.TABLES)),
                         "schema.TABLES 不应含重复表名")

    def test_apply_schema_is_idempotent(self):
        schema.apply_schema(self.conn)
        schema.apply_schema(self.conn)
        count = self.conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'").fetchone()[0]
        self.assertEqual(len(schema.TABLES), count)

    def test_empty_schema_has_no_foreign_key_violation(self):
        self.assertEqual([], self.conn.execute("PRAGMA foreign_key_check").fetchall())

    def test_integration_views_created(self):
        views = {r[0] for r in self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='view'")}
        for name in EXPECTED_VIEWS:
            self.assertIn(name, views)

    def test_indexes_created(self):
        count = self.conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='index' "
            "AND name NOT LIKE 'sqlite_%'").fetchone()[0]
        self.assertGreaterEqual(count, 10)


class SchemaConstantsTest(unittest.TestCase):
    def test_support_card_type_mapping_corrects_upstream_comment(self):
        # UmaAi SupportCard.h:19 注释把 5/6 写反，本库以交叉验证结果为准
        self.assertEqual("friend", schema.SUPPORT_CARD_TYPES[5][0])
        self.assertEqual("group", schema.SUPPORT_CARD_TYPES[6][0])
        names = {v[0] for v in schema.SUPPORT_CARD_TYPES.values()}
        self.assertEqual({"speed", "stamina", "power", "guts", "wisdom",
                          "friend", "group"}, names)

    def test_card_type_by_name_covers_three_scripts(self):
        for key in ("スピード", "速度", "S"):
            self.assertEqual("speed", schema.CARD_TYPE_BY_NAME[key])
        self.assertEqual("friend", schema.CARD_TYPE_BY_NAME["友人"])
        self.assertEqual("group", schema.CARD_TYPE_BY_NAME["团队"])

    def test_rarity_scale(self):
        self.assertEqual({1: "R", 2: "SR", 3: "SSR"}, schema.SUPPORT_CARD_RARITY)

    def test_aptitude_rank_is_descending(self):
        self.assertEqual("A", schema.APTITUDE_RANK[7])
        self.assertEqual("G", schema.APTITUDE_RANK[1])

    def test_race_grade_by_code(self):
        self.assertEqual("G1", schema.RACE_GRADE_BY_CODE[100])
        self.assertEqual("DEBUT", schema.RACE_GRADE_BY_CODE[900])

    def test_enum_tuples(self):
        self.assertEqual(("structured", "partial", "unparsed"), schema.PARSE_STATUS)
        self.assertEqual(("deterministic", "random", "conditional"), schema.REWARD_KINDS)
        self.assertIn("unknown", schema.DELTA_OPS)
        self.assertEqual(("zh-Hans", "ja", "latin", "unknown"), schema.NAME_SCRIPTS)

    def test_delta_fields_cover_observed_usage(self):
        for field in ("speed", "stamina", "power", "guts", "wisdom", "skill_pt",
                      "hp", "max_hp", "motivation", "relation", "outing_step",
                      "skill_hint", "scenario_resource", "factor", "unknown"):
            self.assertIn(field, schema.DELTA_FIELDS)

    def test_servers_and_langs(self):
        for key in ("cn", "jp", "global"):
            self.assertIn(key, schema.SERVERS)
        for key in ("zh-CN", "ja", "en"):
            self.assertIn(key, schema.LANGS)

    def test_event_categories_include_reserved_groups(self):
        for key in ("friend_outing", "scenario_fixed", "scenario_random",
                    "character", "support_card", "support_card_chain"):
            self.assertIn(key, schema.EVENT_CATEGORIES)


class DbLayerTest(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_conn()

    def test_qmark(self):
        self.assertEqual("?,?,?", db.qmark(["a", "b", "c"]))
        self.assertEqual("", db.qmark([]))

    def test_jdump_is_stable_and_utf8(self):
        self.assertIsNone(db.jdump(None))
        self.assertEqual('{"a": 1, "b": 2}', db.jdump({"b": 2, "a": 1}))
        self.assertIn("速度", db.jdump({"type": "速度"}))

    def test_insert_and_upsert_roundtrip(self):
        row = {"source_key": "t1", "name": "测试源", "kind": "repo",
               "server": "cn", "license": "MIT"}
        first = db.insert(self.conn, "source", row)
        self.assertGreater(first, 0)
        changed = dict(row, name="测试源2")
        db.upsert(self.conn, "source", changed, ["source_key"])
        names = [r[0] for r in self.conn.execute(
            "SELECT name FROM source WHERE source_key='t1'")]
        self.assertEqual(["测试源2"], names)

    def test_insert_or_ignore_keeps_first(self):
        base = {"source_key": "t2", "name": "A", "kind": "repo", "server": "cn"}
        db.insert_or_ignore(self.conn, "source", base)
        db.insert_or_ignore(self.conn, "source", dict(base, name="B"))
        got = self.conn.execute(
            "SELECT name FROM source WHERE source_key='t2'").fetchone()[0]
        self.assertEqual("A", got)

    def test_conflict_log_skips_identical_values_and_dedups(self):
        log = db.ConflictLog()
        log.add("support_card", 1, "motivation", {"jp": 20, "cn": 20})  # 相同值不记录
        self.assertEqual(0, len(log))
        log.add("support_card", 2, "motivation", {"jp": 20, "cn": 35}, severity="warn")
        log.add("support_card", 2, "motivation", {"jp": 20, "cn": 99})  # 同键去重
        self.assertEqual(1, len(log))
        written = log.flush(self.conn)
        self.assertEqual(1, written)
        row = self.conn.execute(
            "SELECT entity_id, field, severity, values_json FROM data_conflict"
        ).fetchone()
        self.assertEqual("2", row["entity_id"])
        self.assertEqual("warn", row["severity"])
        self.assertIn('"cn": 35', row["values_json"])

    def test_reset_removes_wal_sidecars(self):
        tmp = os.path.join(tempfile.gettempdir(), "umadata_reset_probe.db")
        conn = db.reset(tmp)
        db.insert(conn, "source", {"source_key": "x", "name": "x",
                                   "kind": "repo", "server": "cn"})
        conn.commit()
        conn.close()
        self.assertTrue(os.path.isfile(tmp))
        conn2 = db.reset(tmp)
        self.assertEqual(0, conn2.execute("SELECT COUNT(*) FROM source").fetchone()[0])
        conn2.close()
        for suffix in ("", "-wal", "-shm"):
            if os.path.exists(tmp + suffix):
                os.remove(tmp + suffix)


class TextUtilTest(unittest.TestCase):
    def test_detect_encoding_prefers_utf8(self):
        self.assertEqual("utf-8", textutil.detect_encoding("速度".encode("utf-8")))

    def test_detect_encoding_gb18030_for_gbk_source(self):
        # UmaAi 的 C++ 注释是 GBK/GB18030，必须能被正确识别
        self.assertEqual("gb18030", textutil.detect_encoding("速度".encode("gb18030")))

    def test_detect_encoding_candidate_precedence(self):
        # 候选顺序为 utf-8 -> gb18030 -> cp932 -> utf-16 -> latin-1。
        # gb18030 能解码大量 cp932 字节序列，因此纯日文文本可能被判为 gb18030；
        # 本项目 raw/ 实测只出现 utf-8 / gb18030 / utf-16 三种编码，无 cp932 文件，
        # 故该优先级不影响入库结果。此处固化行为，便于上游编码变化时被发现。
        self.assertEqual(("utf-8", "gb18030", "cp932", "utf-16", "latin-1"),
                         textutil._CANDIDATE_ENCODINGS)
        self.assertEqual("gb18030", textutil.detect_encoding("スピード".encode("cp932")))
        self.assertEqual("utf-16", textutil.detect_encoding("スピード".encode("utf-16")))

    def test_detect_encoding_falls_back_to_latin1(self):
        # b"\x81" 在 utf-8 / gb18030 / cp932 / utf-16 下均无法解码
        self.assertEqual("latin-1", textutil.detect_encoding(b"\x81"))

    def test_read_text_strips_bom(self):
        tmp = os.path.join(tempfile.gettempdir(), "umadata_bom_probe.txt")
        with open(tmp, "wb") as fp:
            fp.write(b"\xef\xbb\xbfhello")
        text, enc = textutil.read_text(tmp)
        self.assertEqual("hello", text)
        self.assertEqual("utf-8", enc)
        os.remove(tmp)

    def test_sha256_helpers_agree(self):
        payload = "赛马娘".encode("utf-8")
        tmp = os.path.join(tempfile.gettempdir(), "umadata_sha_probe.txt")
        with open(tmp, "wb") as fp:
            fp.write(payload)
        self.assertEqual(textutil.sha256_bytes(payload), textutil.sha256_file(tmp))
        self.assertEqual(64, len(textutil.sha256_bytes(payload)))
        os.remove(tmp)

    def test_script_of(self):
        self.assertEqual("unknown", textutil.script_of(""))
        self.assertEqual("kana", textutil.script_of("スピード"))
        self.assertEqual("han", textutil.script_of("速度"))
        self.assertEqual("latin", textutil.script_of("Special Week"))

    def test_to_int_and_to_float(self):
        self.assertEqual(12, textutil.to_int(" 12 "))
        self.assertEqual(-3, textutil.to_int(-3))
        self.assertIsNone(textutil.to_int("abc"))
        self.assertEqual(7, textutil.to_int("abc", 7))
        self.assertEqual(1.5, textutil.to_float("1.5"))
        self.assertIsNone(textutil.to_float("x"))

    def test_write_text_creates_parent_dirs(self):
        tmp = os.path.join(tempfile.gettempdir(), "umadata_wt", "a", "b.txt")
        textutil.write_text(tmp, "内容")
        self.assertEqual("内容", textutil.read_text_best(tmp))
        os.remove(tmp)
        os.removedirs(os.path.dirname(tmp))


if __name__ == "__main__":
    unittest.main()
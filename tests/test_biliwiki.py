"""国服 Bilibili Wiki 导入测试：Lua 数据模块解析、事件归属判定与入库结果。

纯函数部分不依赖 ``raw/``；数据库部分对构建产物做自洽校验（库内重算 vs 复述），
不硬编码总量，避免上游 Wiki 修订后测试失效。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

import support  # noqa: E402
from umadata import schema  # noqa: E402
from umadata.ingest import biliwiki  # noqa: E402

LUA_SAMPLE = "\n".join([
    "local p = {}",
    "p.text_data_47={",
    '{id="100011", text="加速"},',
    '{id="100012", text="逃げ切り"},',
    "这一行不是记录，应被跳过",
    '{id="100013", text="含转义 \\" 引号"},',
    "}",
    "p.text_data_181={",
    '{index="50001", text="新年の抱負"},',
    '{index="50002", text=""},',
    "}",
    "return p",
])


class LuaParseTest(unittest.TestCase):
    def test_parse_lua_tables_groups_by_export_name(self):
        tables = biliwiki.parse_lua_tables(LUA_SAMPLE)
        self.assertEqual({"text_data_47", "text_data_181"}, set(tables))
        self.assertEqual(3, len(tables["text_data_47"]))
        self.assertEqual(2, len(tables["text_data_181"]))

    def test_non_record_lines_are_skipped_not_guessed(self):
        tables = biliwiki.parse_lua_tables(LUA_SAMPLE)
        ids = [row["id"] for row in tables["text_data_47"]]
        self.assertEqual(["100011", "100012", "100013"], ids)

    def test_lua_escapes_are_unescaped(self):
        tables = biliwiki.parse_lua_tables(LUA_SAMPLE)
        self.assertEqual('含转义 " 引号', tables["text_data_47"][2]["text"])

    def test_unescape_lua_known_sequences(self):
        self.assertEqual("a\nb\tc", biliwiki.unescape_lua("a\\nb\\tc"))
        self.assertEqual('say "hi"', biliwiki.unescape_lua('say \\"hi\\"'))
        self.assertEqual("back\\slash", biliwiki.unescape_lua("back\\\\slash"))
        self.assertEqual("未知\\q保留原字符", biliwiki.unescape_lua("未知\\q保留原字符"))

    def test_text_index_compresses_and_keeps_empty_text(self):
        tables = biliwiki.parse_lua_tables(LUA_SAMPLE)
        index = biliwiki.text_index(tables["text_data_181"])
        self.assertEqual({"50001": "新年の抱負", "50002": ""}, index)

    def test_text_index_ignores_rows_without_index(self):
        self.assertEqual({}, biliwiki.text_index([{"text": "无 index"}, {"index": "", "text": "空"}]))

    def test_load_module_missing_file_returns_empty(self):
        self.assertEqual({}, biliwiki.load_module("biligame-wiki/modules/definitely_missing.lua"))
        self.assertFalse(biliwiki.available("biligame-wiki/modules/definitely_missing.lua"))


class OwnerClassificationTest(unittest.TestCase):
    def test_priority_order_matches_upstream_query_module(self):
        # 照抄 模块:事件查询：card_chara_id → card_id → support_card_id
        #                   → support_chara_id → 通用
        self.assertEqual(("chara_variant", "2001"),
                         biliwiki.classify_owner({"card_chara_id": "1001", "card_id": "2001"}))
        self.assertEqual(("chara", "1001"),
                         biliwiki.classify_owner({"card_chara_id": "1001", "card_id": "0"}))
        self.assertEqual(("support_card", "30001"),
                         biliwiki.classify_owner({"support_card_id": "30001",
                                                  "support_chara_id": "1001"}))
        self.assertEqual(("support_chara", "1001"),
                         biliwiki.classify_owner({"support_chara_id": "1001"}))

    def test_zero_and_missing_ids_mean_generic(self):
        self.assertEqual(("generic", None), biliwiki.classify_owner({}))
        self.assertEqual(("generic", None),
                         biliwiki.classify_owner({"card_chara_id": "0", "card_id": "0",
                                                  "support_card_id": "0",
                                                  "support_chara_id": "0"}))

    def test_owner_categories_are_within_schema(self):
        for owner_type, category in biliwiki.OWNER_CATEGORY.items():
            self.assertIn(category, schema.EVENT_CATEGORIES, owner_type)
        self.assertEqual({"chara", "chara_variant", "support_card", "support_chara",
                          "generic"}, set(biliwiki.OWNER_CATEGORY))

    def test_generic_maps_to_random_common(self):
        self.assertEqual("random_common", biliwiki.OWNER_CATEGORY["generic"])


class DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = support.open_db()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def count(self, sql: str, params=()) -> int:
        return self.conn.execute(sql, params).fetchone()[0]

    def rows(self, sql: str, params=()):
        return self.conn.execute(sql, params).fetchall()

    def bwiki_story_ids(self) -> list[str]:
        """取 BWIKI 事件的 story_id（``event_uid`` 末段）。

        SQLite 的 ``instr()`` 只有两参形式，无法定位第 N 个分隔符，
        因此切分放在 Python 侧，避免把 uid 约定硬编码进 SQL。
        """
        return [row["event_uid"].rsplit(":", 1)[-1]
                for row in self.rows("SELECT event_uid FROM event WHERE source_key=?",
                                     (biliwiki.SRC,))]

    def test_registry_events_present_with_valid_categories(self):
        rows = self.rows("SELECT DISTINCT category FROM event WHERE source_key=?",
                         (biliwiki.SRC,))
        got = {row["category"] for row in rows}
        self.assertTrue(got)
        self.assertTrue(got.issubset(set(schema.EVENT_CATEGORIES)),
                        f"越界类别：{got - set(schema.EVENT_CATEGORIES)}")

    def test_event_uid_encodes_owner_and_story_id(self):
        rows = self.rows("SELECT event_uid, owner_type, owner_id FROM event "
                         "WHERE source_key=? LIMIT 500", (biliwiki.SRC,))
        self.assertTrue(rows)
        for row in rows:
            parts = row["event_uid"].split(":")
            self.assertEqual("bwiki-story", parts[0])
            self.assertEqual(row["owner_type"], parts[1])
            self.assertTrue(parts[-1].isdigit(), f"story_id 应为数字：{row['event_uid']}")
            if row["owner_type"] == "generic":
                self.assertIsNone(row["owner_id"])
            else:
                self.assertEqual(row["owner_id"], parts[2])

    def test_category_follows_owner_type(self):
        for row in self.rows("SELECT owner_type, category, COUNT(*) n FROM event "
                             "WHERE source_key=? GROUP BY owner_type, category",
                             (biliwiki.SRC,)):
            self.assertEqual(biliwiki.OWNER_CATEGORY[row["owner_type"]], row["category"],
                             f"{row['owner_type']} 应归入该类别")

    def test_same_story_id_may_have_several_owners(self):
        story_ids = self.bwiki_story_ids()
        shared = len(story_ids) - len(set(story_ids))
        self.assertGreater(shared, 0, "应存在被多角色/多支援卡共用的 story_id")

    def test_story_id_mapping_is_deduplicated(self):
        distinct = len(set(self.bwiki_story_ids()))
        mapped = self.count("SELECT COUNT(*) FROM id_mapping WHERE entity_type='event'")
        self.assertEqual(distinct, mapped,
                         "event 映射必须按 story_id 去重（UNIQUE 对 NULL 不生效）")
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM id_mapping WHERE entity_type='event' "
            "AND (cn_id IS NULL OR method <> 'bwiki_story_id' OR confidence <> 'high')"))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM (SELECT cn_id FROM id_mapping WHERE entity_type='event' "
            "GROUP BY cn_id HAVING COUNT(*) > 1)"), "同一 story_id 不得出现多条映射")

    def test_cn_titles_only_from_event_text_module(self):
        titled = self.count("SELECT COUNT(*) FROM event WHERE source_key=? "
                            "AND title IS NOT NULL", (biliwiki.SRC,))
        self.assertGreater(titled, 0)
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? AND title IS NOT NULL "
            "AND title_lang <> 'zh-CN'", (biliwiki.SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? AND title IS NULL "
            "AND title_lang IS NOT NULL", (biliwiki.SRC,)))

    def test_skill_cn_names_only_for_known_skills(self):
        named = self.count("SELECT COUNT(*) FROM name_entry WHERE entity_type='skill' "
                           "AND lang='zh-CN' AND source_key=?", (biliwiki.SRC,))
        self.assertGreater(named, 0)
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM name_entry n WHERE n.entity_type='skill' "
            "AND n.lang='zh-CN' AND NOT EXISTS "
            "(SELECT 1 FROM skill s WHERE s.skill_id=n.entity_id)"),
            "不应产生没有技能实体的孤立名称行")
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM name_entry WHERE entity_type='skill' AND lang='zh-CN' "
            "AND source_key=? AND is_primary <> 1", (biliwiki.SRC,)))

    def test_cn_name_conflicts_keep_both_values(self):
        rows = self.rows("SELECT values_json, resolution FROM data_conflict "
                         "WHERE field LIKE 'name_zh_cn(text_data_%'")
        self.assertTrue(rows, "BWIKI 与既有国服源的简中名差异应被登记")
        for row in rows:
            self.assertTrue(row["resolution"], "每条冲突都要说明取舍")
            self.assertIn(biliwiki.SRC, row["values_json"])

    def test_detail_page_choices_are_traced_and_unique(self):
        # 注册表本身不含选项；选项与奖励来自事件详情页，逐条可溯源、不重复、不臆造
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM event_choice ch JOIN event e ON e.event_id=ch.event_id "
            "WHERE e.source_key=?", (biliwiki.SRC,)), 0,
            "事件详情页已接入：国服事件应带逐选项数据")
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM (SELECT ch.event_id, ch.choice_index FROM event_choice ch "
            "JOIN event e ON e.event_id=ch.event_id WHERE e.source_key=? "
            "GROUP BY 1, 2 HAVING COUNT(*) > 1)", (biliwiki.SRC,)),
            "同一事件的选项序号不得重复")
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward rw JOIN event_choice ch "
            "ON ch.choice_id=rw.choice_id JOIN event e ON e.event_id=ch.event_id "
            "WHERE e.source_key=? AND (rw.raw_locator IS NULL "
            "OR rw.raw_locator NOT LIKE 'biligame-wiki/event_pages/%')", (biliwiki.SRC,)),
            "国服奖励必须溯源到事件详情页 chunk")
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_choice ch WHERE ch.source_key=? AND NOT EXISTS "
            "(SELECT 1 FROM event_reward rw WHERE rw.choice_id=ch.choice_id)",
            (biliwiki.SRC,)), "每个选项都要有效果行，未识别的也要留 unparsed 记录")

    def test_every_event_is_traced_to_a_raw_file(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? "
            "AND (raw_file_id IS NULL OR raw_locator IS NULL)", (biliwiki.SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event e WHERE e.source_key=? AND NOT EXISTS "
            "(SELECT 1 FROM row_provenance p WHERE p.table_name='event' "
            "AND p.row_key=e.event_uid AND p.source_key=?)",
            (biliwiki.SRC, biliwiki.SRC)))


if __name__ == "__main__":
    unittest.main()

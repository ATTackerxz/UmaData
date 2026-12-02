"""查询接口测试：``umadata.query.UmaDataClient`` 的公开 API 契约。

这些是 UmaEngine 侧将要使用的接口，因此重点校验返回结构、
名称回退规则、ID 解析与筛选参数，而不是具体业务数值。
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
from umadata.query import UmaDataClient, UmaDataError, loads, rows_to_dicts  # noqa: E402


class ClientTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = support.build_db()
        cls.cl = UmaDataClient(cls.db_path)

    @classmethod
    def tearDownClass(cls):
        cls.cl.close()


class ModuleHelperTest(unittest.TestCase):
    def test_rows_to_dicts(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE t (a INTEGER, b TEXT)")
        conn.execute("INSERT INTO t VALUES (1, 'x')")
        self.assertEqual([{"a": 1, "b": "x"}], rows_to_dicts(conn.execute("SELECT * FROM t")))
        conn.close()

    def test_loads_parses_json_and_passes_through(self):
        self.assertEqual({"a": 1}, loads('{"a": 1}'))
        self.assertEqual([1, 2], loads("[1, 2]"))
        self.assertIsNone(loads(None))
        self.assertEqual("不是 JSON", loads("不是 JSON"))


class ClientLifecycleTest(unittest.TestCase):
    def test_missing_database_raises(self):
        with self.assertRaises(UmaDataError):
            UmaDataClient(os.path.join(support.temp_dir(), "definitely_missing.db"))

    def test_context_manager(self):
        with UmaDataClient(support.build_db()) as cl:
            self.assertGreater(len(cl.sources()), 0)

    def test_read_only_mode(self):
        with UmaDataClient(support.build_db(), read_only=True) as cl:
            self.assertGreater(int(cl.coverage_stat("entities.support_card")), 0)

    def test_connection_exposed(self):
        # connection 是 property，便于 UmaEngine 侧直接执行自定义 SQL
        with UmaDataClient(support.build_db()) as cl:
            self.assertIsInstance(cl.connection, sqlite3.Connection)
            self.assertEqual(1, cl.connection.execute("SELECT 1").fetchone()[0])


class OverviewTest(ClientTestCase):
    def test_summary_shape(self):
        summary = self.cl.summary()
        for key in ("db_path", "entities", "events", "names", "scenarios",
                    "conflicts", "provenance", "integrity", "import_runs"):
            self.assertIn(key, summary)
        self.assertEqual(summary["db_path"], self.db_path)
        self.assertEqual(1, len(summary["import_runs"]))

    def test_summary_entities_are_positive(self):
        entities = self.cl.summary()["entities"]
        for key in ("uma_chara", "uma_variant", "support_card", "skill",
                    "race", "event", "event_choice", "event_reward", "state_delta"):
            self.assertGreater(int(entities[key]), 0, f"entities.{key} 应为正数")

    def test_coverage_keys(self):
        cov = self.cl.coverage()
        self.assertEqual(
            {"conflicts", "crossval", "entities", "events", "integrity",
             "names", "provenance", "scenarios", "tables"},
            set(cov))

    def test_coverage_stat_returns_text_when_numeric_absent(self):
        self.assertEqual("umaai-larc", self.cl.coverage_stat("scenarios.larc.source_key"))
        self.assertIsNone(self.cl.coverage_stat("no.such.key"))

    def test_integrity_reported_clean(self):
        integrity = self.cl.summary()["integrity"]
        self.assertEqual(0, int(integrity["foreign_key_violations"]))
        self.assertTrue(integrity["quick_check_ok"])


class NameAndIdTest(ClientTestCase):
    def test_names_grouped_by_lang(self):
        names = self.cl.names("uma", 1001)
        self.assertIn("ja", names)
        self.assertIsInstance(names["ja"], list)

    def test_bilingual_never_fabricates(self):
        both = self.cl.bilingual("uma", 1001)
        self.assertEqual({"zh-CN", "ja", "en"}, set(both))
        self.assertEqual("スペシャルウィーク", both["ja"])

    def test_name_falls_back_when_lang_missing(self):
        # 日服独有技能仍无简中名；请求 zh-CN 时应按回退链返回日文而非 None
        row = self.cl.connection.execute(
            "SELECT s.skill_id FROM skill s WHERE NOT EXISTS ("
            "SELECT 1 FROM name_entry n WHERE n.entity_type='skill' "
            "AND n.entity_id=s.skill_id AND n.lang='zh-CN') "
            "ORDER BY s.skill_id LIMIT 1").fetchone()
        self.assertIsNotNone(row, "应存在没有简中名的技能")
        skill_id = row["skill_id"]
        self.assertIsNotNone(self.cl.name("skill", skill_id, lang="ja"))
        self.assertIsNotNone(self.cl.name("skill", skill_id, lang="zh-CN"))
        self.assertIsNone(self.cl.name("skill", skill_id, lang="zh-CN", fallback=False))

    def test_name_unknown_entity_returns_none(self):
        self.assertIsNone(self.cl.name("uma", -1))

    def test_resolve_id_roundtrip(self):
        rows = self.cl.id_mappings("support_card")
        self.assertTrue(rows)
        sample = rows[0]
        by_cn = self.cl.resolve_id("support_card", cn_id=sample["cn_id"])
        by_jp = self.cl.resolve_id("support_card", jp_id=sample["jp_id"])
        self.assertIsNotNone(by_cn)
        self.assertIsNotNone(by_jp)
        self.assertEqual(sample["cn_id"], by_cn["cn_id"])
        self.assertEqual(sample["jp_id"], by_jp["jp_id"])

    def test_resolve_id_missing_returns_none(self):
        self.assertIsNone(self.cl.resolve_id("support_card", cn_id=-12345))

    def test_id_mappings_filter_by_entity_type(self):
        for entity in ("uma_variant", "support_card", "race", "uma"):
            rows = self.cl.id_mappings(entity)
            self.assertTrue(rows, f"{entity} 应有映射")
            self.assertTrue(all(r["entity_type"] == entity for r in rows))


class UmaTest(ClientTestCase):
    def test_list_and_get_uma(self):
        rows = self.cl.list_umas(limit=5)
        self.assertEqual(5, len(rows))
        first = rows[0]
        self.assertIn("names", first)
        detail = self.cl.get_uma(first["chara_id"])
        self.assertEqual(first["chara_id"], detail["chara_id"])
        self.assertIn("aptitude", detail)

    def test_get_uma_missing_returns_none(self):
        self.assertIsNone(self.cl.get_uma(-1))

    def test_list_umas_filters_by_keyword(self):
        self.assertTrue(self.cl.list_umas(keyword="特别周"))
        self.assertEqual([], self.cl.list_umas(keyword="不存在的角色名XYZ"))

    def test_list_variants_filters_by_server(self):
        # server 过滤在育成卡（variant）层级；uma 本体不带 server 列
        for server in ("cn", "jp"):
            rows = self.cl.list_variants(server=server, limit=5)
            self.assertTrue(rows, f"server={server} 应有育成卡")
            self.assertTrue(all(r["server"] == server for r in rows))

    def test_find_uma_returns_both_scopes(self):
        found = self.cl.find_uma("特别周")
        self.assertEqual({"uma", "uma_variant"}, set(found))
        self.assertTrue(found["uma"])

    def test_variants_and_status(self):
        uma = self.cl.list_umas(limit=1)[0]
        variants = self.cl.list_variants(chara_id=uma["chara_id"])
        self.assertTrue(variants)
        variant = self.cl.get_variant(variants[0]["variant_id"])
        self.assertEqual(variants[0]["variant_id"], variant["variant_id"])
        status_rows = self.cl.variant_status(variant["variant_id"])
        self.assertTrue(status_rows)
        best = self.cl.best_variant_status(variant["variant_id"])
        self.assertIsNotNone(best)
        self.assertEqual(status_rows[0]["star"], best["star"])

    def test_growth_and_aptitude_and_goals(self):
        variant = self.cl.list_variants(limit=1)[0]
        self.assertTrue(self.cl.growth(variant["variant_id"]))
        uma = self.cl.list_umas(limit=1)[0]
        apt = self.cl.aptitude(uma["chara_id"])
        self.assertIsNotNone(apt)
        self.assertEqual("uma", apt["subject_type"])
        self.assertTrue(self.cl.goals(uma["chara_id"]))

    def test_skill_hints_turn_flags_free_races_factor_values(self):
        variant = self.cl.list_variants(limit=1)[0]
        vid = variant["variant_id"]
        self.assertIsInstance(self.cl.skill_hints(vid), list)
        self.assertIsInstance(self.cl.turn_flags(vid), list)
        self.assertIsInstance(self.cl.free_races(vid), list)
        self.assertIsInstance(self.cl.factor_values(variant_id=vid), list)


class SupportCardTest(ClientTestCase):
    def test_list_filters(self):
        friends = self.cl.list_support_cards(card_type="friend")
        self.assertTrue(friends)
        self.assertTrue(all(c["card_type"] == "friend" for c in friends))
        for rarity in (1, 2, 3):
            rows = self.cl.list_support_cards(rarity=rarity, limit=5)
            self.assertTrue(all(r["rarity"] == rarity for r in rows))

    def test_get_support_card_with_and_without_levels(self):
        card = self.cl.list_support_cards(limit=1)[0]
        full = self.cl.get_support_card(card["card_id"], with_levels=True)
        light = self.cl.get_support_card(card["card_id"], with_levels=False)
        self.assertEqual(card["card_id"], full["card_id"])
        self.assertIn("levels", full)
        self.assertNotIn("levels", light)
        self.assertIn("names", full)

    def test_get_support_card_missing_returns_none(self):
        self.assertIsNone(self.cl.get_support_card(-1))

    def test_find_support_card_by_keyword(self):
        self.assertTrue(self.cl.find_support_card("[友]"))

    def test_level_effects_and_hint_status(self):
        card = self.cl.list_support_cards(limit=1)[0]
        effects = self.cl.level_effects(card["card_id"])
        self.assertTrue(effects)
        limited = self.cl.level_effects(card["card_id"], limit_break=0)
        self.assertTrue(all(e["limit_break"] == 0 for e in limited))
        self.assertIsInstance(self.cl.hint_status(card["card_id"]), list)

    def test_level_effects_merges_cn_branches(self):
        """国服三分支（master/LArc/UAF）应合并为一行，且按 CN_SOURCE_ORDER 取首选来源。"""
        rows = self.cl._all(
            "SELECT card_id, COUNT(DISTINCT source_key) AS branches "
            "FROM support_card_level_cn GROUP BY card_id "
            "HAVING branches > 1 LIMIT 1")
        if not rows:
            self.skipTest("没有跨多个国服分支的支援卡")
        card_id = rows[0]["card_id"]
        effects = self.cl.level_effects(card_id)
        self.assertTrue(effects)
        order = UmaDataClient.CN_SOURCE_ORDER
        for item in effects:
            cn = item["cn"]
            if cn is None:
                continue
            self.assertIn("cn_sources", cn)
            self.assertTrue(cn["cn_sources"])
            self.assertTrue(set(cn["cn_sources"]) <= set(order),
                            f"出现未知国服分支：{cn['cn_sources']}")
            self.assertEqual([], cn["cn_branch_conflicts"],
                             "国服三分支之间不应存在值级冲突")
            self.assertEqual(order[0], cn["source_key"],
                             "master 分支字段最全，应作为合并后的首选来源")
            self.assertEqual(sorted(cn["cn_sources"], key=order.index),
                             cn["cn_sources"])

    def test_level_effects_keeps_master_only_hint_level(self):
        """回归守护：hint_level 仅 master 分支有值，合并后不能丢失。"""
        expected = self.cl._all(
            "SELECT card_id, limit_break, hint_level FROM support_card_level_cn "
            "WHERE hint_level IS NOT NULL AND source_key='umaai-master'")
        self.assertTrue(expected, "master 分支应存在非空 hint_level")
        by_card = {}
        for row in expected:
            by_card.setdefault(row["card_id"], {})[row["limit_break"]] = row["hint_level"]
        checked = 0
        for card_id in list(by_card)[:40]:
            for item in self.cl.level_effects(card_id):
                want = by_card[card_id].get(item["limit_break"])
                if want is None:
                    continue
                self.assertIsNotNone(item["cn"], "master 有值时 cn 行必须存在")
                self.assertEqual(want, item["cn"]["hint_level"],
                                 f"card_id={card_id} lb={item['limit_break']} 的 "
                                 "hint_level 在合并后丢失")
                checked += 1
        self.assertGreater(checked, 0)

    def test_hint_level_excluded_from_agreement(self):
        """hint_level 两侧语义不同：只并列到 semantic_diff，不参与 agreement 判定。"""
        self.assertNotIn("hint_level", UmaDataClient.CARD_LEVEL_FIELD_MAP)
        self.assertIn("hint_level", UmaDataClient.CARD_LEVEL_SEMANTIC_DIFF_FIELDS)
        comparable = set(UmaDataClient.CARD_LEVEL_FIELD_MAP.values())
        seen_diff = 0
        for row in self.cl._all(
                "SELECT DISTINCT card_id FROM support_card_level_cn LIMIT 30"):
            for item in self.cl.level_effects(row["card_id"]):
                self.assertTrue(set(item["agreement"]) <= comparable)
                self.assertNotIn("hint_level", item["agreement"])
                diff = item["semantic_diff"].get("hint_level")
                if diff:
                    seen_diff += 1
                    self.assertIn("cn", diff)
                    self.assertIn("jp", diff)
                    self.assertNotIn("match", diff,
                                     "语义不同的字段不应给出一致性判定")
        self.assertGreater(seen_diff, 0)

    def test_cn_branch_merge_is_lossless(self):
        """合并不得丢值：任一分支的非空列，合并行必须非空且等于最高优先级分支的值。"""
        columns = [row["name"] for row in self.cl._all(
            "PRAGMA table_info(support_card_level_cn)")]
        skip = set(UmaDataClient.CN_PROVENANCE_COLUMNS) | {
            "card_id", "limit_break", "cn_sources", "cn_filled_from",
            "cn_branch_conflicts"}
        data_columns = [c for c in columns if c not in skip]
        order = UmaDataClient.CN_SOURCE_ORDER
        raw = {}
        for row in self.cl._all("SELECT * FROM support_card_level_cn"):
            raw.setdefault((row["card_id"], row["limit_break"]), []).append(row)
        checked = 0
        for card_id in sorted({key[0] for key in raw})[:60]:
            for item in self.cl.level_effects(card_id):
                cn = item["cn"]
                if cn is None:
                    continue
                group = sorted(raw[(card_id, item["limit_break"])],
                               key=lambda r: order.index(r["source_key"])
                               if r["source_key"] in order else len(order))
                for column in data_columns:
                    present = [r[column] for r in group if r[column] is not None]
                    if not present:
                        self.assertIsNone(cn.get(column),
                                          f"{column} 各分支均为空，合并后不应有值")
                        continue
                    self.assertIsNotNone(cn.get(column),
                                         f"{column} 有分支给出值，合并后不应为空")
                    self.assertEqual(str(present[0]), str(cn[column]),
                                     f"{column} 应取最高优先级分支的值")
                checked += 1
        self.assertGreater(checked, 0)

    def test_card_skills_resolvable(self):
        cards = self.cl.list_support_cards(limit=40)
        with_skill = None
        for card in cards:
            skills = self.cl.card_skills(card["card_id"])
            if skills:
                with_skill = (card, skills)
                break
        self.assertIsNotNone(with_skill, "前 40 张卡应至少有一张带技能")
        card, skills = with_skill
        self.assertTrue(all(s["card_id"] == card["card_id"] for s in skills))


class SkillTest(ClientTestCase):
    def test_get_skill_and_search(self):
        rows = self.cl.list_skills(limit=5)
        self.assertEqual(5, len(rows))
        detail = self.cl.get_skill(rows[0]["skill_id"])
        self.assertEqual(rows[0]["skill_id"], detail["skill_id"])
        found = self.cl.search_skills(rows[0]["skill_id"], limit=5)
        self.assertIsInstance(found, list)

    def test_skill_by_name_uses_japanese(self):
        rows = self.cl.list_skills(limit=1)
        name_row = self.cl.names("skill", rows[0]["skill_id"]).get("ja")
        if name_row:
            self.assertIsNotNone(self.cl.skill_by_name(name_row[0], lang="ja"))
        self.assertIsNone(self.cl.skill_by_name("絶対に存在しないスキル名"))

    def test_skill_invokes_and_info_texts(self):
        rows = self.cl.list_skills(limit=200)
        invoked = [r for r in rows if self.cl.skill_invokes(r["skill_id"])]
        self.assertTrue(invoked, "技能应存在 invoke 效果记录")
        self.assertIsInstance(self.cl.skill_info_texts(limit=5), list)


class RaceAndTrackTest(ClientTestCase):
    def test_list_races_and_get(self):
        races = self.cl.list_races(limit=5)
        self.assertEqual(5, len(races))
        detail = self.cl.get_race(races[0]["race_uid"])
        self.assertEqual(races[0]["race_uid"], detail["race_uid"])
        self.assertIsNone(self.cl.get_race("no-such-race"))

    def test_races_by_turn_matches_filter(self):
        races = self.cl.list_races(limit=1)
        turn = races[0]["turn"]
        if turn is None:
            self.skipTest("首条赛事无 turn，无法校验")
        by_turn = self.cl.races_by_turn(turn)
        self.assertTrue(by_turn)
        self.assertTrue(all(r["turn"] == turn for r in by_turn))

    def test_race_filters(self):
        for kwargs in ({"grade": "G1"}, {"distance_type": "短距離"}, {"ground": "turf"}):
            rows = self.cl.list_races(limit=5, **kwargs)
            self.assertIsInstance(rows, list)

    def test_tracks_and_courses(self):
        tracks = self.cl.list_tracks()
        self.assertTrue(tracks)
        track = self.cl.get_track(tracks[0]["track_id"])
        self.assertEqual(tracks[0]["track_id"], track["track_id"])
        courses = self.cl.list_courses(track_id=tracks[0]["track_id"])
        self.assertIsInstance(courses, list)


class EventTest(ClientTestCase):
    def test_list_events_by_category(self):
        rows = self.cl.list_events(category="friend_outing")
        self.assertTrue(rows)
        self.assertTrue(all(r["category"] == "friend_outing" for r in rows))

    def test_get_event_and_choices_and_rewards(self):
        rows = self.cl.list_events(category="friend_outing", limit=1)
        event = self.cl.get_event(rows[0]["event_uid"])
        self.assertEqual(rows[0]["event_uid"], event["event_uid"])
        choices = self.cl.choices(event["event_id"])
        self.assertTrue(choices)
        rewards = self.cl.rewards(choices[0]["choice_id"])
        self.assertIsInstance(rewards, list)

    def test_event_with_choices_nests_children(self):
        rows = self.cl.list_events(category="friend_outing", limit=1)
        full = self.cl.event_with_choices(rows[0]["event_uid"])
        self.assertIn("choices", full)
        self.assertTrue(full["choices"])

    def test_event_deltas_join_chain(self):
        rows = self.cl.event_deltas("umasim-friend_outing:都留岐涼花:1")
        self.assertTrue(rows, "标杆事件应能取到 delta")
        fields = {r["field"] for r in rows}
        self.assertEqual({"hp", "max_hp", "motivation", "relation", "outing_step"}, fields)
        self.assertTrue(all(r["event_uid"] == "umasim-friend_outing:都留岐涼花:1"
                            for r in rows))

    def test_events_by_scenario_and_filters(self):
        self.assertIsInstance(self.cl.events_by_scenario("larc"), list)
        self.assertIsInstance(self.cl.list_events(parse_status="unparsed", limit=5), list)

    def test_unparsed_rewards_are_inspectable(self):
        rows = self.cl.unparsed_rewards(limit=5)
        self.assertTrue(rows)
        self.assertTrue(all(r["parse_status"] == "unparsed" for r in rows))
        self.assertTrue(all(r["parse_note"] for r in rows),
                        "未解析奖励必须带原因，便于后续补齐")

    def test_delta_field_usage_sorted_desc(self):
        usage = self.cl.delta_field_usage()
        self.assertTrue(usage)
        counts = [u["n"] for u in usage]
        self.assertEqual(sorted(counts, reverse=True), counts)

    def test_events_for_owner_by_scenario(self):
        got = self.cl.events_for_owner("scenario", "larc")
        self.assertTrue(got)
        self.assertTrue(all(e["owner_id"] == "larc" for e in got))

    def test_events_for_owner_by_chara(self):
        rows = self.cl.list_events(owner_type="chara", limit=1)
        self.assertTrue(rows)
        owner_id = rows[0]["owner_id"]
        got = self.cl.events_for_owner("chara", owner_id)
        self.assertTrue(got)
        self.assertTrue(all(e["owner_id"] == owner_id for e in got))

    def test_owner_type_vocabulary(self):
        # chara_variant / support_chara 由国服 Wiki 事件注册表引入，
        # 用于区分「角色本体事件」与「某张育成卡/支援卡角色事件」
        types = {e["owner_type"] for e in self.cl.list_events()}
        self.assertEqual({"chara", "chara_variant", "support_card", "support_chara",
                          "scenario", "generic"}, types)


class ScenarioTest(ClientTestCase):
    def test_larc_and_uaf_both_present(self):
        keys = {s["scenario_key"] for s in self.cl.list_scenarios()}
        self.assertIn("larc", keys)
        self.assertIn("uaf", keys)

    def test_get_scenario_and_constants(self):
        larc = self.cl.get_scenario("larc")
        self.assertEqual("larc", larc["scenario_key"])
        self.assertEqual(67, larc["total_turn"])
        constants = self.cl.scenario_constants("larc")
        self.assertTrue(constants)
        self.assertTrue(all(c["scenario_key"] == "larc" for c in constants))
        self.assertIsNone(self.cl.get_scenario("no_such_scenario"))

    def test_scenario_notes_present(self):
        notes = self.cl.scenario_notes("larc")
        self.assertIsInstance(notes, list)

    def test_uaf_has_own_constants(self):
        self.assertTrue(self.cl.scenario_constants("uaf"))


class MechanicsTest(ClientTestCase):
    def test_training_bases(self):
        rows = self.cl.training_bases()
        self.assertTrue(rows)
        speed = self.cl.training_bases(status_type="speed")
        self.assertTrue(all(r["status_type"] == "speed" for r in speed))

    def test_score_table(self):
        rows = self.cl.score_table(status_value=600)
        self.assertTrue(rows)
        self.assertTrue(all(r["status_value"] == 600 for r in rows))

    def test_status_effects_and_factors_and_enums(self):
        self.assertTrue(self.cl.status_effects())
        self.assertIsInstance(self.cl.factors(), list)
        self.assertTrue(self.cl.enum_terms())


class ProvenanceQueryTest(ClientTestCase):
    def test_sources_have_license(self):
        sources = self.cl.sources()
        self.assertEqual(7, len(sources))
        self.assertTrue(all(s["license"] for s in sources))

    def test_raw_files_filter_by_source(self):
        rows = self.cl.raw_files("umasim")
        self.assertTrue(rows)
        self.assertTrue(all(r["source_key"] == "umasim" for r in rows))

    def test_provenance_lookup(self):
        rows = self.cl.provenance("support_card")
        self.assertTrue(rows)
        self.assertTrue(all(r["table_name"] == "support_card" for r in rows))

    def test_import_runs(self):
        runs = self.cl.import_runs()
        self.assertEqual(1, len(runs))
        self.assertEqual("ok", runs[0]["status"])

    def test_conflicts_and_gaps_filters(self):
        # 原有 2 条 error 级冲突（enum:support_card_type 5/6）已排查完毕：
        # 属上游 SupportCard.h:19 注释缺陷，双证据链确认本库取值正确，降级为 warn 留档。
        self.assertEqual([], self.cl.conflicts(severity="error"))
        warns = self.cl.conflicts(severity="warn")
        self.assertTrue(all(c["severity"] == "warn" for c in warns))
        enum_rows = [c for c in warns
                     if c["entity_type"] == "enum:support_card_type"
                     and c["field"] == "card_type_vs_upstream_comment"]
        self.assertEqual(2, len(enum_rows))
        for row in enum_rows:
            self.assertIn("证据链B", row["values_json"], "必须保留国服卡名前缀这条独立证据")
            self.assertIn("已排查", row["resolution"])
        p0 = self.cl.gaps(priority="P0")
        self.assertTrue(p0)
        self.assertTrue(all(g["priority"] == "P0" for g in p0))

    def test_cn_name_variant_uses_corroborated_form(self):
        """分支间简中异写按「多数分支印证」裁决，落败写法保留为别名。"""
        variants = [c for c in self.cl.conflicts() if c["field"] == "name_zh_cn"]
        self.assertTrue(variants, "已知存在分支间简中异写，应登记为冲突")
        for conflict in variants:
            entity_id = conflict["entity_id"]
            names = self.cl.names(conflict["entity_type"], entity_id).get("zh-CN", [])
            self.assertGreaterEqual(len(names), 2, "落败写法必须保留为别名而不是被删除")
            chosen = self.cl.name(conflict["entity_type"], entity_id)
            self.assertIn(chosen, names)
            self.assertIn("印证", conflict["resolution"])

    def test_master_typo_variant_is_overridden(self):
        """card 10060 的 master 分支异体字「㭴本理子」应被多数分支的「樫本理子」取代。"""
        name = self.cl.name("support_card", 10060)
        self.assertIsNotNone(name)
        self.assertIn("樫本理子", name)
        self.assertNotIn("㭴", name)
        aliases = self.cl.names("support_card", 10060)["zh-CN"]
        self.assertTrue(any("㭴本理子" in alias for alias in aliases),
                        "master 的写法仍应作为别名可查，实际：%r" % (aliases,))

    def test_scenario_notes_are_summary_not_full_text(self):
        """AGPL 剧本 memo 只存摘要 + 来源指针，不复制正文。"""
        notes = self.cl.scenario_notes("larc")
        self.assertEqual(1, len(notes))
        content = notes[0]["content"]
        self.assertIn("本库不保存正文", content)
        self.assertIn("AGPL-3.0-or-later", content)
        self.assertIn("raw/umasim/data/larc_memo.md", content, "必须给出原文指针")
        self.assertIn("sha256=", content, "必须给出完整性校验值")
        self.assertIn("github.com/mee1080/umasim", content, "必须给出上游来源")
        self.assertLess(len(content), 5000, "摘要不应退化为全文")
        self.assertEqual("umasim/data/larc_memo.md", notes[0]["raw_locator"])


if __name__ == "__main__":
    unittest.main()
"""国际服数据导入测试：英文效果文本 → 结构化 state_delta 的解析行为与入库结果。

前半部分是纯函数测试（不依赖 ``raw/``），后半部分对构建产物做自洽校验：
断言尽量采用「库内重算」而不是硬编码总量，避免上游数据更新后失效。
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

import support  # noqa: E402
from umadata import schema  # noqa: E402
from umadata.ingest import uaa  # noqa: E402


def parse(line: str):
    return uaa.parse_effect_line(line)


def only(line: str) -> dict:
    """解析一行并断言恰好产出一条 delta，返回该 delta。"""
    result = parse(line)
    assert len(result["deltas"]) == 1, (line, result)
    assert not result["unparsed"], (line, result)
    return result["deltas"][0]


def summary(line: str):
    delta = only(line)
    return (delta["field"], delta["op"], delta["value_num"], delta["value_text"],
            delta["target"])


class ValueParsingTest(unittest.TestCase):
    def test_split_values_single_and_multi(self):
        self.assertEqual([10.0], uaa.split_values("+10"))
        self.assertEqual([-5.0, -20.0], uaa.split_values("-5/-20"))
        self.assertEqual([45.0, 35.0, 30.0], uaa.split_values("+45  /  +35  /  +30"))

    def test_value_fields_keeps_every_tier_verbatim(self):
        self.assertEqual((10, None, None), uaa.value_fields([10.0]))
        num, text, note = uaa.value_fields([-5.0, -20.0])
        self.assertIsNone(num, "多档取值不得压成单个数值")
        self.assertEqual("-5/-20", text)
        self.assertIn("未标明取值条件", note)

    def test_fmt_num_and_numeric(self):
        self.assertEqual("10", uaa.fmt_num(10.0))
        self.assertEqual("2.5", uaa.fmt_num(2.5))
        self.assertEqual(10, uaa.numeric(10.0))
        self.assertEqual(2.5, uaa.numeric(2.5))

    def test_slug_matches_upstream_en_alias_style(self):
        self.assertEqual("special-week", uaa.slug("Special Week"))
        self.assertEqual("k-s-miracle", uaa.slug("K.S.Miracle"))
        self.assertEqual("admire-vega", uaa.slug(" Admire  Vega! "))


class EffectLineTest(unittest.TestCase):
    def test_five_stats_and_energy_mood_points_fans(self):
        self.assertEqual(("speed", "add", 10, None, None), summary("Speed +10"))
        self.assertEqual(("stamina", "add", -5, None, None), summary("Stamina -5"))
        self.assertEqual(("power", "add", 15, None, None), summary("Power +15"))
        self.assertEqual(("guts", "add", 10, None, None), summary("Guts +10"))
        self.assertEqual(("wisdom", "add", 10, None, None), summary("Wit +10"))
        self.assertEqual(("hp", "add", -15, None, None), summary("Energy -15"))
        self.assertEqual(("max_hp", "add", 12, None, None), summary("Maximum Energy +12"))
        self.assertEqual(("motivation", "add", 1, None, None), summary("Mood +1"))
        self.assertEqual(("skill_pt", "add", 45, None, None), summary("Skill points +45"))
        self.assertEqual(("fan_count", "add", 500, None, None), summary("Fans +500"))

    def test_all_stats_expands_to_five(self):
        deltas = parse("All stats +20")["deltas"]
        self.assertEqual(list(uaa.FIVE_STATS), [d["field"] for d in deltas])
        self.assertTrue(all(d["value_num"] == 20 for d in deltas))

    def test_random_stat_uses_random_status_with_count_as_target(self):
        self.assertEqual(("random_status", "add", 10, None, "1"),
                         summary("1 random stat +10"))
        self.assertEqual(("random_status", "add", -10, None, "2"),
                         summary("2 random stats -10"))

    def test_relation_and_skill_hint_targets(self):
        self.assertEqual(("relation", "add", 5, None, "Admire Vega"),
                         summary("Admire Vega bond +5"))
        self.assertEqual(("skill_hint", "add", 2, None, "End Closer Straightaways ○"),
                         summary("End Closer Straightaways ○ hint +2"))

    def test_scenario_resource_subjects(self):
        self.assertEqual(("scenario_resource", "add", 20, None, "Passion"),
                         summary("Passion +20"))
        self.assertEqual(("scenario_resource", "add", 20, None, "Mental"),
                         summary("Mental +20"))

    def test_status_effect_and_skill_acquisition(self):
        self.assertEqual(("status_effect", "set", 1, None, "Practice Perfect ○"),
                         summary("Get Practice Perfect ○ status"))
        self.assertEqual(("status_effect", "set", 1, None, "Pure Passion: Team Sirius"),
                         summary("Get Pure Passion: Team Sirius status"))
        self.assertEqual(("skill", "set", 1, None, "Corner Recovery ○"),
                         summary("Obtain Corner Recovery ○ skill"))
        self.assertEqual(("skill", "set", 1, None, "Gonna Be Ur #1 FRFR"),
                         summary("Obtain Gonna Be Ur #1 FRFR skill"))

    def test_heal_variants(self):
        self.assertEqual(("status_effect", "set", 0, None, "all_negative"),
                         summary("Heal all negative status effects"))
        self.assertEqual(("status_effect", "set", 0, None, "random_negative"),
                         summary("Heal a negative status effect"))
        self.assertEqual(("status_effect", "set", 0, None, "Practice Poor"),
                         summary("Heal Practice Poor"))

    def test_full_energy_recovery_is_a_set_to_max(self):
        self.assertEqual(("hp", "set", None, "上限", None), summary("Full energy recovery"))

    def test_random_prefix_marks_line_random(self):
        result = parse("(random) Mood +1")
        self.assertTrue(result["random"])
        self.assertEqual("motivation", result["deltas"][0]["field"])
        self.assertIn("(random)", result["deltas"][0]["note"])

    def test_race_related_hint_without_level_is_partial_not_invented(self):
        delta = only("(random) Hint for a skill related to the race")
        self.assertEqual("skill_hint", delta["field"])
        self.assertEqual("unknown", delta["op"], "等级未知时不得伪造成 add")
        self.assertIsNone(delta["value_num"])

    def test_or_hint_splits_into_two_alternatives(self):
        deltas = parse("Sixth Sense hint +3 or Dodging Danger hint +3")["deltas"]
        self.assertEqual([("Sixth Sense", "Dodging Danger")],
                         [(deltas[0]["target"], deltas[1]["target"])])
        self.assertTrue(all(d["field"] == "skill_hint" for d in deltas))
        self.assertTrue(all("二选一" in d["note"] for d in deltas))

    def test_hint_with_parenthesised_condition_keeps_condition(self):
        delta = only("Rosy Outlook hint +1 (Trackblazer if Silence Suzuka is scenario-linked)")
        self.assertEqual("Rosy Outlook", delta["target"])
        self.assertIn("Trackblazer if Silence Suzuka is scenario-linked", delta["note"])

    def test_unmapped_subjects_become_unknown_with_original_wording(self):
        delta = only("Last trained stat -10")
        self.assertEqual("unknown", delta["field"])
        self.assertEqual(-10, delta["value_num"])
        self.assertIn("Last trained stat", delta["note"])
        self.assertEqual("unknown", only("2 stats +10")["field"])

    def test_narrative_lines_keep_semantics_without_inventing_fields(self):
        for line in ("Event chain ended", "Standard race rewards", "Can start dating"):
            delta = only(line)
            self.assertEqual("unknown", delta["field"])
            self.assertEqual("unknown", delta["op"])
            self.assertEqual(line, delta["value_text"])
        delta = only("Objective race changed to Yasuda Kinen")
        self.assertEqual("Yasuda Kinen", delta["value_text"])
        self.assertIn("目标赛事", delta["note"])

    def test_nothing_happens_yields_no_delta_but_a_note(self):
        result = parse("Nothing happens")
        self.assertEqual([], result["deltas"])
        self.assertEqual([], result["unparsed"])
        self.assertTrue(result["notes"])

    def test_multi_value_line_keeps_both_tiers(self):
        self.assertEqual(("hp", "add", None, "-5/-20", None), summary("Energy -5/-20"))
        self.assertEqual(("relation", "add", None, "-5/5", "Symboli Rudolf"),
                         summary("Symboli Rudolf bond -5/+5"))

    def test_blank_and_header_lines_produce_nothing(self):
        for line in ("", "   ", "Randomly either"):
            result = parse(line)
            self.assertEqual([], result["deltas"])
            self.assertEqual([], result["unparsed"])


class OptionSplitTest(unittest.TestCase):
    def test_plain_option_is_one_deterministic_segment(self):
        parsed = uaa.split_option("Speed +10\nAdmire Vega bond +5")
        self.assertFalse(parsed["random_branch"])
        self.assertEqual(1, len(parsed["segments"]))
        self.assertEqual(["Speed +10", "Admire Vega bond +5"],
                         parsed["segments"][0]["lines"])
        self.assertEqual("deterministic",
                         uaa.kind_of(parsed["segments"][0], False, 1, False))

    def test_randomly_either_with_separators_yields_two_branches(self):
        text = ("Randomly either\n----------\nPower +5\nWit +15\n----------\n\n"
                "----------\nPower +5\nWit +10")
        parsed = uaa.split_option(text)
        self.assertTrue(parsed["random_branch"])
        self.assertEqual([["Power +5", "Wit +15"], ["Power +5", "Wit +10"]],
                         [s["lines"] for s in parsed["segments"]])
        self.assertTrue(all(uaa.kind_of(s, True, 2, False) == "random"
                            for s in parsed["segments"]))

    def test_probability_marker_attaches_to_following_branch_and_is_deduped(self):
        text = ("Randomly either\n----------\nAll stats +20\n"
                "or (~70%)\nor (~70%)\nMood -2\nAll stats -15")
        parsed = uaa.split_option(text)
        segments = parsed["segments"]
        self.assertEqual(2, len(segments))
        self.assertIsNone(segments[0]["probability"], "上游只标注了后一分支的概率")
        self.assertEqual(0.70, segments[1]["probability"])

    def test_note_lines_become_conditions_of_the_following_branch(self):
        text = "※ 8+\nSpeed +15\n\n※ 6-7\nSpeed +10\n\n※ 0-5\nPower +10"
        parsed = uaa.split_option(text)
        self.assertEqual([["8+"], ["6-7"], ["0-5"]],
                         [s["conditions"] for s in parsed["segments"]])
        self.assertEqual("conditional", uaa.kind_of(parsed["segments"][0], False, 3, False))

    def test_repeated_condition_marker_is_not_duplicated(self):
        parsed = uaa.split_option("※ race_w2\n※ race_w2\n※ use_strategy\nRunaway hint +1")
        self.assertEqual(["race_w2", "use_strategy"], parsed["segments"][0]["conditions"])

    def test_hash_labels_are_branch_markers_not_effects(self):
        parsed = uaa.split_option("# 1\nEnergy +10\n\n# 2\nEnergy +15\n\n# 3\n---")
        self.assertEqual(["# 1", "# 2", "# 3"],
                         [s["label"] for s in parsed["segments"]])
        self.assertEqual([], parsed["segments"][2]["lines"], "空分支也要留档，不能静默丢弃")

    def test_pl_none_separator_keeps_both_variants(self):
        parsed = uaa.split_option("pl None\nMood +2\nAll stats +7\n\npl None\nMood +2\nAll stats +6")
        self.assertEqual(2, len(parsed["segments"]))
        self.assertEqual("random", uaa.kind_of(parsed["segments"][0], False, 2, False))

    def test_condition_json_and_raw_text_round_trip(self):
        parsed = uaa.split_option("※ Mood Good or better\nWit +5")
        segment = parsed["segments"][0]
        self.assertEqual('{"expr": "Mood Good or better"}',
                         uaa.condition_json_of(segment, False))
        self.assertEqual("※ Mood Good or better\nWit +5", uaa.raw_text_of(segment))
        self.assertIsNone(uaa.condition_json_of({"conditions": [], "label": None}, False))


class EventKeyTest(unittest.TestCase):
    def test_title_only(self):
        self.assertEqual({"chain_index": None, "title": "Awkward Triangulum",
                          "qualifier": None}, uaa.parse_event_key("Awkward Triangulum"))

    def test_title_with_qualifier(self):
        info = uaa.parse_event_key("Victory! (G1)\n1st")
        self.assertEqual("Victory! (G1)", info["title"])
        self.assertEqual("1st", info["qualifier"])
        self.assertIsNone(info["chain_index"])

    def test_chain_marker_gives_index(self):
        info = uaa.parse_event_key("(❯❯)\nToward the Brightest Star")
        self.assertEqual(2, info["chain_index"])
        self.assertEqual("Toward the Brightest Star", info["title"])
        info = uaa.parse_event_key("(❯)\nThe Search for a Hobby\nDating starts")
        self.assertEqual(1, info["chain_index"])
        self.assertEqual("Dating starts", info["qualifier"])

    def test_non_chain_marker_is_not_treated_as_chain(self):
        self.assertIsNone(uaa.parse_event_key("(G1)\nVictory")["chain_index"])


class ParseStatusTest(unittest.TestCase):
    def test_structured_requires_complete_deltas(self):
        good = [{"field": "speed", "op": "add"}]
        self.assertEqual("structured", uaa.parse_status_of(good, []))
        self.assertEqual("partial", uaa.parse_status_of([{"field": "unknown", "op": "add"}], []))
        self.assertEqual("partial", uaa.parse_status_of([{"field": "skill_hint",
                                                          "op": "unknown"}], []))
        self.assertEqual("partial", uaa.parse_status_of(good, ["奇怪的一行"]))
        self.assertEqual("unparsed", uaa.parse_status_of([], ["奇怪的一行"]))
        self.assertEqual("partial", uaa.parse_status_of([], []))

    def test_kind_precedence(self):
        segment = {"probability": None, "conditions": [], "label": None}
        self.assertEqual("random", uaa.kind_of(dict(segment, probability=0.3), False, 1, False))
        self.assertEqual("random", uaa.kind_of(segment, True, 1, False))
        self.assertEqual("random", uaa.kind_of(segment, False, 1, True))
        self.assertEqual("conditional",
                         uaa.kind_of(dict(segment, conditions=["x"]), False, 1, False))
        self.assertEqual("random", uaa.kind_of(segment, False, 2, False))
        self.assertEqual("deterministic", uaa.kind_of(segment, False, 1, False))


class UpstreamCoverageTest(unittest.TestCase):
    """对整份上游数据做全量解析：任何效果行都不允许被静默丢弃。"""

    @classmethod
    def setUpClass(cls):
        cls.payloads = {}
        for scope, rel, _owner_type, _category, _label in uaa.SCOPES:
            payload = uaa.load_json(rel)
            if payload is None:
                raise unittest.SkipTest(f"缺少 raw/{rel}")
            cls.payloads[scope] = payload

    def test_every_effect_line_is_recognised(self):
        unparsed = collections.Counter()
        lines = 0
        for payload in self.payloads.values():
            for events in payload.values():
                for options in events.values():
                    for option in options:
                        for segment in uaa.split_option(option)["segments"]:
                            for line in segment["lines"]:
                                lines += 1
                                unparsed.update(uaa.parse_effect_line(line)["unparsed"])
        self.assertGreater(lines, 1000)
        self.assertEqual([], unparsed.most_common(10), "存在未识别的效果行")

    def test_chain_markers_are_contiguous_per_owner(self):
        for scope, payload in self.payloads.items():
            for owner, events in payload.items():
                previous = 0
                for key in events:
                    index = uaa.parse_event_key(key)["chain_index"]
                    if index is None:
                        previous = 0
                        continue
                    self.assertIn(index, (1, previous + 1),
                                  f"{scope}/{owner} 的事件链序号不连续：{key!r}")
                    previous = index

    def test_scopes_and_categories_are_within_schema(self):
        self.assertEqual({"characters", "supports", "scenarios"}, set(self.payloads))
        for _scope, _rel, _owner_type, category, _label in uaa.SCOPES:
            self.assertIn(category, schema.EVENT_CATEGORIES)
        self.assertIn(uaa.CHAIN_CATEGORY, schema.EVENT_CATEGORIES)
        for _scope, _rel, owner_type, _category, _label in uaa.SCOPES:
            self.assertIn(owner_type, ("chara", "support_card", "scenario"))


class DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = support.open_db()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def count(self, sql: str, params=()) -> int:
        return self.conn.execute(sql, params).fetchone()[0]

    def test_all_four_scope_categories_present(self):
        rows = self.conn.execute(
            "SELECT category, COUNT(*) n FROM event WHERE source_key=? GROUP BY category",
            (uaa.SRC,)).fetchall()
        got = {row["category"]: row["n"] for row in rows}
        self.assertEqual({"character", "support_card", "support_card_chain",
                          "scenario_fixed"}, set(got))
        self.assertTrue(all(n > 0 for n in got.values()))

    def test_chain_events_have_uid_and_index(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? "
            "AND category='support_card_chain' "
            "AND (chain_uid IS NULL OR chain_index IS NULL OR chain_index < 1)",
            (uaa.SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM (SELECT chain_uid, chain_index FROM event "
            "WHERE source_key=? AND chain_uid IS NOT NULL "
            "GROUP BY chain_uid, chain_index HAVING COUNT(*) > 1)", (uaa.SRC,)),
            "同一事件链内序号不得重复")

    def test_non_chain_events_have_no_chain_uid(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? "
            "AND category <> 'support_card_chain' AND chain_uid IS NOT NULL",
            (uaa.SRC,)))

    def test_character_owner_id_points_to_real_chara(self):
        total = self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? AND owner_type='chara'",
            (uaa.SRC,))
        resolved = self.count(
            "SELECT COUNT(*) FROM event e WHERE e.source_key=? AND e.owner_type='chara' "
            "AND EXISTS (SELECT 1 FROM uma u WHERE u.chara_id=e.owner_id)", (uaa.SRC,))
        self.assertGreater(total, 0)
        self.assertEqual(total, resolved, "国际服角色事件的 owner_id 必须是库内真实 chara_id")

    def test_support_events_do_not_fabricate_card_id(self):
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? AND owner_type='support_card'",
            (uaa.SRC,)), 0)
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? "
            "AND owner_type='support_card' AND owner_id IS NOT NULL", (uaa.SRC,)),
            "上游未提供 card_id，留空而不是猜测")

    def test_scenario_key_only_used_when_row_exists(self):
        rows = self.conn.execute(
            "SELECT DISTINCT scenario_key FROM event WHERE source_key=? "
            "AND owner_type='scenario' AND scenario_key IS NOT NULL",
            (uaa.SRC,)).fetchall()
        for row in rows:
            self.assertEqual(1, self.count(
                "SELECT COUNT(*) FROM scenario WHERE scenario_key=?",
                (row["scenario_key"],)))

    def test_reward_and_delta_accounting(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward WHERE source_key=? "
            "AND parse_status='unparsed'", (uaa.SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward rw WHERE rw.source_key=? "
            "AND rw.parse_status='structured' AND NOT EXISTS "
            "(SELECT 1 FROM state_delta d WHERE d.reward_id=rw.reward_id)", (uaa.SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward WHERE source_key=? "
            "AND parse_status <> 'structured' AND (parse_note IS NULL OR parse_note='')",
            (uaa.SRC,)), "非 structured 奖励必须说明原因")
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM event_reward WHERE source_key=? "
            "AND parse_status='structured'", (uaa.SRC,)), 0)

    def test_delta_fields_within_vocabulary(self):
        rows = self.conn.execute(
            "SELECT DISTINCT d.field FROM state_delta d JOIN event_reward rw "
            "ON rw.reward_id=d.reward_id WHERE rw.source_key=?", (uaa.SRC,)).fetchall()
        fields = {row["field"] for row in rows}
        self.assertTrue(fields)
        self.assertTrue(fields.issubset(set(schema.DELTA_FIELDS)),
                        f"越界字段：{fields - set(schema.DELTA_FIELDS)}")

    def test_probabilities_within_unit_interval(self):
        rows = self.conn.execute(
            "SELECT probability FROM event_reward WHERE source_key=? "
            "AND probability IS NOT NULL", (uaa.SRC,)).fetchall()
        self.assertTrue(rows, "or (~N%) 分支应产出带概率的奖励")
        self.assertTrue(all(0 <= row["probability"] <= 1 for row in rows))

    def test_en_skill_names_only_for_known_skills(self):
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM name_entry WHERE entity_type='skill' AND lang='en' "
            "AND source_key=?", (uaa.SRC,)), 0)
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM name_entry n WHERE n.entity_type='skill' "
            "AND n.lang='en' AND NOT EXISTS "
            "(SELECT 1 FROM skill s WHERE s.skill_id=n.entity_id)"))

    def test_skill_id_mapping_covers_multiserver_ids(self):
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM id_mapping WHERE entity_type='skill' "
            "AND method='identical_game_id' AND global_id IS NOT NULL"), 0)

    def test_every_event_is_traced_to_a_raw_file(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? "
            "AND (raw_file_id IS NULL OR raw_locator IS NULL)", (uaa.SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event e WHERE e.source_key=? AND NOT EXISTS "
            "(SELECT 1 FROM row_provenance p WHERE p.table_name='event' "
            "AND p.row_key=e.event_uid AND p.source_key=?)", (uaa.SRC, uaa.SRC)))


if __name__ == "__main__":
    unittest.main()

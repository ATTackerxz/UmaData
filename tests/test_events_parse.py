"""事件解析层测试：Kotlin 源码 → 结构化 State Delta 的纯函数行为。

覆盖 umaai/umasim 上游 Kotlin 效果表达式的词法工具、标量解析、
条件概率合并，以及 DISPATCH 分派后的 delta 产出。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

import support  # noqa: E402,F401
from umadata.ingest import events as ev  # noqa: E402


def collect(text: str, chara: str | None = None, mod: dict | None = None):
    """扫描一段效果表达式，返回 (deltas, unparsed)。"""
    col = ev.Collected()
    ctx = {"chara": chara} if chara is not None else {}
    ev.scan_calls(text, col, ctx, mod if mod is not None else ev._m({}))
    return col.deltas, col.unparsed


def field_summary(deltas) -> list:
    return [(d["field"], d["op"], d["value_num"], d["value_text"], d["target"])
            for d in deltas]


class LexicalToolTest(unittest.TestCase):
    def test_strip_comments_preserves_length_and_line_numbers(self):
        text = 'val a = 1 // 注释\nval b = "x // y"\n/* 多行\n注释 */val c = 2'
        clean, comments = ev.strip_comments(text)
        self.assertEqual(len(text), len(clean), "注释必须替换为等长空格以保持列号")
        self.assertNotIn("// 注释", clean)
        self.assertIn('"x // y"', clean, "字符串内的 // 不是注释")
        self.assertEqual({0: ["注释"], 2: ["多行 注释"]}, comments)
        self.assertEqual(text.count("\n"), clean.count("\n"), "块注释需保留换行")

    def test_find_matching_handles_nesting_and_strings(self):
        self.assertEqual(9, ev.find_matching("f(a, g(b))", 1))
        self.assertEqual(5, ev.find_matching('f(")")', 1), "字符串内的闭括号应被跳过")
        self.assertEqual(-1, ev.find_matching("f(a", 1))

    def test_split_top_args_respects_depth_and_strings(self):
        self.assertEqual(["a", '"b,c"', "f(1,2)"], ev.split_top_args('a, "b,c", f(1,2), '))
        self.assertEqual([], ev.split_top_args(""))
        self.assertEqual(["x"], ev.split_top_args("  x  "))

    def test_find_top_keyword_ignores_nested_occurrences(self):
        self.assertEqual(2, ev.find_top_keyword("a else f(else)", "else"))
        self.assertEqual(-1, ev.find_top_keyword("f(else)", "else"))

    def test_line_of(self):
        self.assertEqual(0, ev.line_of("a\nb\nc", 0))
        self.assertEqual(2, ev.line_of("a\nb\nc", 4))

    def test_unwrap_only_strips_matching_outer_parens(self):
        self.assertEqual("1+2", ev._unwrap("((1+2))"))
        self.assertEqual("(1)+(2)", ev._unwrap("(1)+(2)"))


class ScalarParseTest(unittest.TestCase):
    def test_numbers_and_bools(self):
        self.assertEqual(12, ev._parse_scalar("12"))
        self.assertEqual(-7, ev._parse_scalar("-7"))
        self.assertEqual(-3.5, ev._parse_scalar("-3.5"))
        self.assertIs(True, ev._parse_scalar("true"))
        self.assertIs(False, ev._parse_scalar("false"))

    def test_inline_conditional_becomes_cond_marker(self):
        self.assertEqual({"__cond__": ("x>1", 5, 3)},
                         ev._parse_scalar("if (x>1) 5 else 3"))

    def test_random_range_becomes_range_marker(self):
        self.assertEqual({"__range__": "random(1, 3)"}, ev._parse_scalar("random(1, 3)"))

    def test_unknown_expression_is_preserved_not_guessed(self):
        self.assertEqual({"__expr__": "foo()"}, ev._parse_scalar("foo()"))
        self.assertEqual({"__expr__": "state.speed * 2"},
                         ev._parse_scalar("state.speed * 2"))

    def test_map_of(self):
        self.assertEqual({"技能A": 1, "技能B": 2},
                         ev._parse_map_of('mapOf("技能A" to 1, "技能B" to 2)'))
        self.assertEqual({}, ev._parse_scalar("emptyMap()"))
        self.assertEqual({"__expr__": "foo()"}, ev._parse_map_of("foo()"))


class StatusParseTest(unittest.TestCase):
    def test_named_arguments(self):
        self.assertEqual({"hp": 20, "motivation": 1},
                         ev.parse_status_args("hp = 20, motivation = 1"))

    def test_positional_arguments_follow_kotlin_order(self):
        self.assertEqual({"speed": 1, "stamina": 2, "power": 3, "guts": 4, "wisdom": 5},
                         ev.parse_status_args("1, 2, 3, 4, 5"))

    def test_unknown_field_kept_as_unparsed(self):
        self.assertEqual({"__unparsed__": ["foo = 1"]}, ev.parse_status_args("foo = 1"))

    def test_status_expr_variants(self):
        self.assertEqual([(None, {"hp": 20})], ev.parse_status_expr("Status(hp = 20)"))
        self.assertEqual([(None, {})], ev.parse_status_expr("this"))
        self.assertEqual([(None, {"__expr__": "foo()"})], ev.parse_status_expr("foo()"))

    def test_status_expr_inline_if_else_splits_both_branches(self):
        got = ev.parse_status_expr("if (a) Status(hp=1) else Status(hp=2)")
        self.assertEqual([("a", {"hp": 1}), ("!(a)", {"hp": 2})], got)

    def test_split_if_else_chains_negate_previous_conditions(self):
        self.assertEqual([("a", " 1 "), ("!(a)", " 2 ")],
                         ev._split_if_else("if (a) { 1 } else { 2 }"))
        self.assertEqual([("a", " 1 "), ("!(a) && b", " 2 "), ("!(a) && !(b)", " 3 ")],
                         ev._split_if_else("if (a) { 1 } else if (b) { 2 } else { 3 }"))
        self.assertEqual([(None, "1 + 2")], ev._split_if_else("1 + 2"))


class ProbabilityTest(unittest.TestCase):
    def test_cond_prob_next_double(self):
        self.assertEqual(0.5, ev._cond_prob("Random.nextDouble() < 0.5"))

    def test_cond_prob_next_int_becomes_ratio(self):
        self.assertEqual(0.666667, ev._cond_prob("Random.nextInt(3) < 2"))

    def test_cond_prob_non_random_returns_none(self):
        self.assertIsNone(ev._cond_prob("state.turn > 5"))
        self.assertIsNone(ev._cond_prob(""))
        self.assertIsNone(ev._cond_prob(None))

    def test_mul_prob_treats_none_as_identity(self):
        self.assertEqual(0.5, ev._mul_prob(None, 0.5))
        self.assertEqual(0.5, ev._mul_prob(0.5, None))
        self.assertEqual(0.25, ev._mul_prob(0.5, 0.5))

    def test_cond_entry_alias(self):
        self.assertTrue(ev._cond_entry("isFirst")["is_first_outing"])
        self.assertEqual({"expr": "x"}, ev._cond_entry("x"))


class ConditionHelperTest(unittest.TestCase):
    def test_int_or_raw(self):
        self.assertEqual(3, ev._int_or_raw("3"))
        self.assertEqual([1, 2, 3], ev._int_or_raw("1, 2, 3"))
        self.assertEqual("x", ev._int_or_raw("x"))

    def test_when_cond_subjects(self):
        self.assertEqual({"step": 0}, ev._when_cond("step", "0"))
        self.assertEqual({"turn": 5}, ev._when_cond("turn", "5"))
        self.assertEqual({"turn": 5}, ev._when_cond("state.turn", "5"))
        self.assertEqual({"else": True}, ev._when_cond("turn", "else"))
        self.assertEqual({"expr": "x>1"}, ev._when_cond("", "x>1"))
        self.assertEqual({"foo": 2}, ev._when_cond("foo", "2"))

    def test_modifier_merging(self):
        self.assertEqual({"cond": "a", "kind": "conditional", "prob": None},
                         ev._m({}, cond="a"))
        self.assertEqual({"cond": "a && b", "kind": "conditional", "prob": None},
                         ev._m({"cond": "a"}, cond="b"))
        self.assertEqual({"cond": None, "kind": None, "prob": 0.3}, ev._m({}, prob=0.3))
        self.assertEqual({"cond": "a", "kind": "random", "prob": 0.5},
                         ev._m({}, cond="a", kind="random", prob=0.5))

    def test_num_rejects_bool_and_text(self):
        self.assertEqual(3, ev._num(3))
        self.assertIsNone(ev._num(True))
        self.assertIsNone(ev._num("x"))


class CollectedTest(unittest.TestCase):
    def test_add_records_modifier_fields(self):
        col = ev.Collected()
        col.add("speed", ev._m({}, cond="c", kind="random", prob=0.5), value_num=5)
        self.assertEqual(1, len(col.deltas))
        delta = col.deltas[0]
        self.assertEqual("speed", delta["field"])
        self.assertEqual("add", delta["op"])
        self.assertEqual(5, delta["value_num"])
        self.assertEqual("c", delta["cond"])
        self.assertEqual("random", delta["kind"])
        self.assertEqual(0.5, delta["prob"])

    def test_add_unparsed_keeps_raw_text(self):
        col = ev.Collected()
        col.add_unparsed("  weirdCall(1)  ", ev._m({}), note="未识别")
        self.assertEqual(1, len(col.unparsed))
        self.assertEqual("weirdCall(1)", col.unparsed[0]["raw"])
        self.assertEqual("未识别", col.unparsed[0]["note"])

    def test_note_dedups(self):
        col = ev.Collected()
        col.note("同一条")
        col.note("同一条")
        col.note("另一条")
        self.assertEqual(["同一条", "另一条"], col.notes)

    def test_structural_note_is_not_unparsed(self):
        col = ev.Collected()
        col.structural_note("结构性操作")
        col.structural_note("结构性操作")
        self.assertEqual(["结构性操作"], col.structural)
        self.assertEqual([], col.unparsed)
        self.assertEqual([], col.deltas)


class ScenarioResourceParseTest(unittest.TestCase):
    """剧本专属资源的结构化：确定值必须落库，未知语义必须保留原文。"""

    def test_cook_materials_full_enum_is_structured(self):
        deltas, unparsed = collect(
            "updateCookStatus { addMaterials(CookMaterial.entries.associateWith { 40 }) }")
        self.assertEqual([], unparsed)
        self.assertEqual([("scenario_resource", "add", 40, None, "cook.materials(全部食材)")],
                         field_summary(deltas))

    def test_cook_materials_unknown_expression_stays_unknown(self):
        deltas, _ = collect("updateCookStatus { addMaterials(someExpr()) }")
        self.assertEqual(1, len(deltas))
        self.assertEqual("unknown", deltas[0]["op"], "无法确定的表达式不得臆造数值")
        self.assertIn("someExpr()", deltas[0]["value_text"])

    def test_legend_action_param_gauge_is_structured(self):
        col = ev.Collected()
        ev._emit_scenario_action_param(
            col, "LegendActionParam(LegendMember.Green, 8)", ev._m({}))
        self.assertEqual([("scenario_resource", "add", 8, None,
                           "legend.buffGauge.スピードシンボリ")],
                         field_summary(col.deltas))

    def test_unknown_action_param_stays_unknown(self):
        col = ev.Collected()
        ev._emit_scenario_action_param(col, "MujintoActionParam(80)", ev._m({}))
        self.assertEqual("unknown", col.deltas[0]["op"],
                         "MujintoCalculator 不在离线快照内，不得臆造语义")
        self.assertIn("MujintoActionParam(80)", col.deltas[0]["value_text"])

    def test_dream_fest_expands_to_deterministic_deltas(self):
        deltas, unparsed = collect('dreamFest(35, 45, 210, true, skill = "時代を変える者")')
        self.assertEqual([], unparsed)
        self.assertEqual(
            [("random_status", "add", 45, None, "5"),
             ("skill_pt", "add", 210, None, None),
             ("hp", "add", 35, None, None),
             ("training_level", "add", 1, None, "all"),
             ("skill_hint", "add", 1, None, "時代を変える者")],
            field_summary(deltas))

    def test_dream_fest_without_level_up_or_skill(self):
        deltas, unparsed = collect("dreamFest(25, 30, 125, true)")
        self.assertEqual([], unparsed)
        self.assertNotIn("skill_hint", [d["field"] for d in deltas])

    def test_structural_calls_do_not_create_unparsed_rewards(self):
        col = ev.Collected()
        ev.scan_calls("base.createLArcStatus()", col, {}, ev._m({}))
        self.assertEqual([], col.unparsed, "结构性调用不应计入无法解析的奖励")
        self.assertEqual([], col.deltas)
        self.assertTrue(col.structural)
        self.assertIn("无数值奖励", col.structural[0])

    def test_turn_update_structures_deterministic_tables(self):
        col = ev.Collected()
        ev.scan_calls("state.turnUpdate()", col, {}, ev._m({}))
        self.assertEqual([], col.unparsed,
                         "turnUpdate 的确定性查表部分已结构化，不应再计入无法解析的奖励")
        self.assertEqual(
            ["larc.member_supporter_pt_base", "larc.supporter_pt_turn_factor",
             "larc.member_supporter_pt", "larc.is_sss_match_rate"],
            [d["target"] for d in col.deltas])
        self.assertTrue(all(d["op"] == "set" for d in col.deltas))
        by_target = {d["target"]: d["value_text"] for d in col.deltas}
        self.assertEqual("[[8, 100], [4, 50], [0, 10]]", by_target["larc.is_sss_match_rate"],
                         "SSS 赛判定概率表须与 LArcScenarioEvents.kt#L205-L211 一致")
        self.assertEqual("[[49, 12], [25, 10], [0, 4]]",
                         by_target["larc.supporter_pt_turn_factor"])
        self.assertIn('"else", 0, 14', by_target["larc.member_supporter_pt_base"],
                      "初始排名 else 分支的随机区间须原样保留")
        self.assertIn("L'Arc 成员而非育成马娘", col.deltas[0]["note"],
                      "须说明作用对象不是育成马娘，避免被误用为属性奖励")

    def test_calc_level_up_is_structural_not_unparsed(self):
        col = ev.Collected()
        ev.scan_calls(
            "UafAthleticsLevelCalculator.calcLevelUp(base.member, uafStatus.levelUpBonus)",
            col, {}, ev._m({}))
        self.assertEqual([], col.unparsed,
                         "calcLevelUp 只重算剧本内部状态，不应计入无法解析的奖励")
        self.assertEqual([], col.deltas)
        self.assertTrue(col.structural)
        self.assertIn("UafAthleticsLevelCalculator.kt", col.structural[0],
                      "须保留公式所在的源码指针")

    def test_apply_uaf_festival_values_are_deterministic(self):
        deltas, unparsed = collect("base.applyUaf(10, 5, 40, 1000, 3, 30, 100)")
        self.assertEqual([], unparsed)
        self.assertTrue(all(d["op"] != "unknown" for d in deltas),
                        "祭典胜场/加成取自源码确定性阈值表，不应再记为 unknown")
        by_target = {d["target"]: d["value_text"] for d in deltas
                     if d["field"] == "scenario_resource"}
        self.assertEqual("[[20, 17], [15, 12], [10, 7], [5, 3], [1, 1], [0, 0]]",
                         by_target["uaf.festival_bonus"],
                         "祭典加成阈值表须与 UafScenarioEvents.kt#L100-L108 一致")
        self.assertIn(">=10", by_target["uaf.festival_win_count"],
                      "累计口径须引用本次 needWinCount 参数")


class ScanCallsTest(unittest.TestCase):
    def test_apply_friend_event_produces_full_delta_set(self):
        # 对应库内真实事件 umasim-friend_outing:都留岐涼花:1
        deltas, unparsed = collect(
            'applyFriendEvent("都留岐涼花", Status(hp = 20, maxHp = 4, motivation = 1), 5, 2)',
            chara="都留岐涼花")
        self.assertEqual([], unparsed)
        self.assertEqual(
            [("hp", "add", 20, None, None),
             ("max_hp", "add", 4, None, None),
             ("motivation", "add", 1, None, None),
             ("relation", "add", 5, None, "都留岐涼花"),
             ("outing_step", "set", 2, None, "都留岐涼花")],
            field_summary(deltas))
        self.assertTrue(all(d["kind"] == "deterministic" for d in deltas))

    def test_apply_friend_event_with_too_few_args_is_unparsed(self):
        deltas, unparsed = collect('applyFriendEvent("X", Status(hp = 1))', chara="X")
        self.assertEqual([], deltas)
        self.assertEqual(1, len(unparsed))
        self.assertIn("参数不足", unparsed[0]["note"])

    def test_add_relation_defaults_to_context_chara(self):
        deltas, _ = collect("addRelation(5)", chara="X")
        self.assertEqual([("relation", "add", 5, None, "X")], field_summary(deltas))

    def test_add_relation_target_alias(self):
        deltas, _ = collect("addRelation(3, relationTarget)", chara="X")
        self.assertEqual([("relation", "add", 3, None, "当前羁绊最低的支援卡")],
                         field_summary(deltas))

    def test_add_status_maps_camel_case_to_delta_fields(self):
        deltas, _ = collect("addStatus(Status(speed = 5, skillPt = 10))")
        self.assertEqual([("speed", "add", 5, None, None),
                          ("skill_pt", "add", 10, None, None)], field_summary(deltas))

    def test_add_status_inline_condition_yields_two_conditional_deltas(self):
        deltas, _ = collect("addStatus(Status(speed = if (state.turn < 10) 5 else 3))")
        self.assertEqual(2, len(deltas))
        self.assertEqual({5, 3}, {d["value_num"] for d in deltas})
        self.assertTrue(all(d["kind"] == "conditional" for d in deltas))
        conds = sorted(d["cond"] for d in deltas)
        self.assertEqual(["!(state.turn < 10)", "state.turn < 10"], conds)

    def test_add_status_random_range_keeps_span_as_text(self):
        deltas, _ = collect("addStatus(Status(speed = random(3, 7)))")
        self.assertEqual([("speed", "add", None, "3~7", None)], field_summary(deltas))
        self.assertEqual("random", deltas[0]["kind"])

    def test_skill_hint_map_expands_one_delta_per_skill(self):
        deltas, _ = collect(
            'addStatus(Status(skillHint = mapOf("技能A" to 1, "技能B" to 2)))')
        self.assertEqual([("skill_hint", "add", 1, None, "技能A"),
                          ("skill_hint", "add", 2, None, "技能B")], field_summary(deltas))

    def test_unknown_call_is_recorded_as_unparsed(self):
        deltas, unparsed = collect("totallyUnknownCall(1, 2)")
        self.assertEqual([], deltas)
        self.assertEqual(1, len(unparsed))
        self.assertIn("未识别", unparsed[0]["note"] or "")

    def test_super_call_is_ignored(self):
        deltas, unparsed = collect("super.applyFriendEvent(1, 2, 3)")
        self.assertEqual([], deltas)
        self.assertEqual([], unparsed)

    def test_noise_call_with_lambda_scans_inner_body(self):
        deltas, _ = collect("apply { addStatus(Status(speed = 1)) }")
        self.assertEqual([("speed", "add", 1, None, None)], field_summary(deltas))

    def test_call_regex_captures_name_and_delimiter(self):
        self.assertEqual(("addStatus", "("), ev.CALL_RE.match("addStatus(", 0).groups())
        self.assertEqual(("apply", "{"), ev.CALL_RE.match("apply {", 0).groups())

    def test_dispatch_covers_documented_effect_calls(self):
        for name in ("applyFriendEvent", "addStatus", "addAllStatus", "addRelation",
                     "addRelationAll", "addAptitudePt", "raceStatus", "friendlyMatch"):
            self.assertIn(name, ev.DISPATCH)


if __name__ == "__main__":
    unittest.main()
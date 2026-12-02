"""国服 Bilibili Wiki 事件详情页导入测试：``{{事件}}`` 模板、效果结构化与跨服标题桥。

纯函数部分不依赖 ``raw/``；数据库部分对构建产物做自洽校验（库内重算 vs 复述），
不硬编码总量，避免上游 Wiki 修订后测试失效。
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

import support  # noqa: E402
from umadata import schema  # noqa: E402
from umadata.ingest import biliwiki_events  # noqa: E402

SRC = biliwiki_events.SRC
NAME_ENTITY = biliwiki_events.NAME_ENTITY

WIKI_SAMPLE = "\n".join([
    "这一行在模板之外，不该被解析",
    "{{事件",
    "|ID=801001001",
    "|事件名=曲がり角には、気をつけます！",
    "|中文名=拐角处要小心！",
    "|所属=10001、30001",
    "|关联技能=別腹タンク",
    "|事件类型=有分支",
    "这一行在模板内但不是参数，应被跳过",
    "|没有等号的一行",
    "|选项1=ここで全力を出さない方がいいぞ",
    "|选项1中文=那还是别把全力用在这会比较好喔",
    "|选项1效果=スタミナ+18",
    "|选项1效果中文=耐力+15",
    "|选项2中文=只有简中写法的选项",
    "|选项2效果中文=成功时：体力+30<br>失败时：体力-20、干劲下降一段",
    "|选项4中文=跳号也要保住原序号",
    "|选项3=",
    "}}",
    "{{其他模板|a=1}}",
])

#: 解析技能名时需要「已知技能」集合来区分 skill / status_effect
KNOWN_SKILLS = {"別腹タンク", "加速"}


def cells(text: str, known=KNOWN_SKILLS) -> list:
    """解析一格效果文本，返回全部结果分支。"""
    return biliwiki_events.parse_effect_cell(text, known)


class TemplateParseTest(unittest.TestCase):
    def setUp(self):
        self.fields = biliwiki_events.parse_template(WIKI_SAMPLE)

    def test_missing_template_returns_none(self):
        self.assertIsNone(biliwiki_events.parse_template("没有模板的页面"))
        self.assertIsNone(biliwiki_events.parse_template(None))

    def test_only_the_event_template_is_read(self):
        self.assertEqual("801001001", self.fields["ID"])
        self.assertNotIn("a", self.fields, "其他模板的参数不该混进来")

    def test_non_parameter_lines_are_skipped(self):
        self.assertNotIn("这一行在模板之外，不该被解析", self.fields)
        self.assertNotIn("这一行在模板内但不是参数，应被跳过", self.fields)
        self.assertNotIn("没有等号的一行", self.fields)

    def test_ja_and_cn_titles_are_kept_apart(self):
        self.assertEqual("曲がり角には、気をつけます！", self.fields["事件名"])
        self.assertEqual("拐角处要小心！", self.fields["中文名"])

    def test_absent_keys_are_not_invented(self):
        self.assertNotIn("选项1条件", self.fields)
        self.assertEqual("", self.fields["选项3"], "留空的参数保持空串而非缺键")


class PageOptionTest(unittest.TestCase):
    def setUp(self):
        self.options = biliwiki_events.page_options(biliwiki_events.parse_template(WIKI_SAMPLE))

    def test_option_index_follows_the_template(self):
        # 选项3 留空、选项4 有内容：序号必须原样保留，否则会错位
        self.assertEqual([1, 2, 4], [option["index"] for option in self.options])

    def test_all_four_texts_are_collected(self):
        first = self.options[0]
        self.assertEqual("ここで全力を出さない方がいいぞ", first["label_ja"])
        self.assertEqual("那还是别把全力用在这会比较好喔", first["label_cn"])
        self.assertEqual("スタミナ+18", first["effect_ja"])
        self.assertEqual("耐力+15", first["effect_cn"])

    def test_ja_only_or_cn_only_options_survive(self):
        second = self.options[1]
        self.assertEqual("", second["label_ja"])
        self.assertEqual("只有简中写法的选项", second["label_cn"])
        self.assertEqual("", second["effect_ja"])

    def test_fully_empty_page_has_no_options(self):
        self.assertEqual([], biliwiki_events.page_options({}))
        self.assertEqual([], biliwiki_events.page_options({"选项3": "  ", "选项3效果": ""}))


class ValueParseTest(unittest.TestCase):
    def test_single_value_becomes_number(self):
        self.assertEqual((10, None, None), biliwiki_events.parse_values("+10"))
        self.assertEqual((-15, None, None), biliwiki_events.parse_values("-15"))
        self.assertEqual((10.5, None, None), biliwiki_events.parse_values("+10.5"))

    def test_integer_valued_float_is_stored_as_int(self):
        self.assertEqual(10, biliwiki_events.parse_values("+10.0")[0])

    def test_range_is_never_averaged(self):
        for raw, expected in (("+5-8", "5~8"), ("+10~20", "10~20")):
            num, text, note = biliwiki_events.parse_values(raw)
            self.assertIsNone(num, raw)
            self.assertEqual(expected, text)
            self.assertIn("区间", note)

    def test_negative_value_is_not_read_as_range(self):
        self.assertEqual((-10, None, None), biliwiki_events.parse_values("-10"))

    def test_every_tier_is_kept(self):
        num, text, note = biliwiki_events.parse_values("-15or-25or-35")
        self.assertIsNone(num)
        self.assertEqual("-15/-25/-35", text)
        self.assertIn("3 档取值", note)
        self.assertEqual("10/20", biliwiki_events.parse_values("+10或+20")[1])

    def test_unparsable_value_keeps_raw_text(self):
        num, text, note = biliwiki_events.parse_values("abc")
        self.assertIsNone(num)
        self.assertEqual("abc", text)
        self.assertTrue(note)


class BranchSplitTest(unittest.TestCase):
    def test_inline_label_scopes_its_own_line(self):
        self.assertEqual([("成功时", ["体力+30"]), ("失败时", ["体力-20", "干劲下降一段"])],
                         biliwiki_events.split_branches(
                             "成功时：体力+30<br>失败时：体力-20、干劲下降一段"))

    def test_label_only_line_scopes_following_lines(self):
        self.assertEqual([("模式1", ["体力+10"]), ("模式2", ["体力+20"])],
                         biliwiki_events.split_branches("模式1<br>体力+10<br>模式2<br>体力+20"))

    def test_half_width_colon_and_japanese_labels(self):
        self.assertEqual([("失败时", ["体力+10"])], biliwiki_events.split_branches("失败时:体力+10"))
        self.assertEqual([("大成功時", ["体力+10"])], biliwiki_events.split_branches("大成功時：体力+10"))

    def test_grade_op_and_common_labels(self):
        for text, label in (("G1~G3：技能点+30", "G1~G3"), ("op以下：干劲提升一段", "op以下"),
                            ("共通：体力+10", "共通")):
            self.assertEqual([(label, [text.split("：", 1)[1]])],
                             biliwiki_events.split_branches(text), text)

    def test_hr_counts_as_line_break(self):
        self.assertEqual([(None, ["技能点+18"]), ("失败时", ["耐力-10"])],
                         biliwiki_events.split_branches("技能点+18<hr>失败时：耐力-10"))

    def test_quoted_suffix_label_is_a_condition(self):
        self.assertEqual([("『凸凹ネイル』治好时", ["体力+10"])],
                         biliwiki_events.split_branches("『凸凹ネイル』治好时：<br>体力+10"))

    def test_effect_markers_are_not_conditions(self):
        # 这些写法带冒号，但是效果标记而非分支头，切开就会丢语义
        for text in ("获得状态：『加速』", "获得技能：『加速』", "移除状态：『加速』"):
            self.assertEqual([(None, [text])], biliwiki_events.split_branches(text), text)

    def test_label_without_content_yields_no_branch(self):
        self.assertEqual([], biliwiki_events.split_branches("成功时：、"))
        self.assertEqual([], biliwiki_events.split_branches("大成功："))
        self.assertEqual([], biliwiki_events.split_branches(""))

    def test_or_starts_an_alternative_branch(self):
        branches = biliwiki_events.split_branches("体力+10、或、干劲等级-1")
        self.assertEqual(2, len(branches))
        self.assertEqual(biliwiki_events.ALT_CONDITION, branches[1][0])

    def test_alternative_block_header(self):
        self.assertEqual([("随机获得以下效果之一", ["体力+10", "耐力+10"])],
                         biliwiki_events.split_branches(
                             "随机获得以下效果：<br>体力+10<br>耐力+10"))

    def test_single_space_is_not_an_atom_separator(self):
        # ``URA 秋川理事長`` 这类「剧本 + NPC」写法里就带单空格
        self.assertEqual(["URA 秋川理事長"], biliwiki_events.split_atoms("URA 秋川理事長"))
        self.assertEqual(["体力+10", "耐力+10"], biliwiki_events.split_atoms("体力+10、耐力+10"))
        self.assertEqual(["体力+10", "耐力+10"], biliwiki_events.split_atoms("体力+10  耐力+10"))


class AtomParseTest(unittest.TestCase):
    def only(self, text: str, known=KNOWN_SKILLS) -> dict:
        got = cells(text, known)
        self.assertEqual(1, len(got), f"应只切出一个分支：{got}")
        return got[0]

    def test_stat_subjects_cover_cn_and_ja(self):
        for text, field in (("耐力+15", "stamina"), ("スタミナ+18", "stamina"),
                            ("速度+10", "speed"), ("パワー+10", "power"),
                            ("根性+10", "guts"), ("賢さ+10", "wisdom"),
                            ("智慧+20", "wisdom"),
                            ("体力-10", "hp"), ("体力最大值+4", "max_hp"),
                            ("技能点+35", "skill_pt"), ("粉丝数+100", "fan_count")):
            deltas = self.only(text)["deltas"]
            self.assertEqual([field], [d["field"] for d in deltas], text)

    def test_value_sign_is_preserved(self):
        self.assertEqual(-10, self.only("体力-10")["deltas"][0]["value_num"])
        self.assertEqual(15, self.only("耐力+15")["deltas"][0]["value_num"])

    def test_full_width_and_unicode_signs_are_normalized(self):
        for text in ("体力－10", "体力−10"):
            self.assertEqual(-10, self.only(text)["deltas"][0]["value_num"], text)
        self.assertEqual(15, self.only("耐力＋15")["deltas"][0]["value_num"])

    def test_all_stats_expand_to_five_fields(self):
        for text in ("全属性+3", "全ステータス+3"):
            deltas = self.only(text)["deltas"]
            self.assertEqual(list(biliwiki_events.FIVE_STATS), [d["field"] for d in deltas], text)
            self.assertTrue(all(d["value_num"] == 3 for d in deltas), text)
            self.assertTrue(all("展开为五维" in d["note"] for d in deltas), text)

    def test_random_n_stats_keeps_count_without_guessing(self):
        delta = self.only("5种属性+3")["deltas"][0]
        self.assertEqual(("random_status", "5", 3),
                         (delta["field"], delta["target"], delta["value_num"]))

    def test_motivation_stages_are_signed(self):
        self.assertEqual(1, self.only("干劲提升一段")["deltas"][0]["value_num"])
        self.assertEqual(-2, self.only("干劲下降二段")["deltas"][0]["value_num"])
        self.assertEqual(-1, self.only("干劲等级-1")["deltas"][0]["value_num"])

    def test_motivation_without_stage_count_is_not_invented(self):
        delta = self.only("干劲提升")["deltas"][0]
        self.assertEqual("motivation", delta["field"])
        self.assertIsNone(delta["value_num"])
        self.assertIn("不臆造数值", delta["note"])

    def test_relation_target_is_kept_verbatim(self):
        for text, target in (("スペシャルウィークの絆ゲージ+5", "スペシャルウィーク"),
                             ("特别周的羁绊+5", "特别周")):
            delta = self.only(text)["deltas"][0]
            self.assertEqual(("relation", target, 5),
                             (delta["field"], delta["target"], delta["value_num"]), text)

    def test_skill_hint_keeps_skill_name_and_level(self):
        for text, target, level in (("『別腹タンク』のヒントLv+1", "別腹タンク", 1),
                                    ("『伏兵○』hint等级+1", "伏兵○", 1),
                                    ("『栄養補給』技能的hint等级+2", "栄養補給", 2),
                                    ("『冬賽馬娘◯』技能的hint等级+2", "冬賽馬娘◯", 2),
                                    ("『直线巧者』技能的等级hint+1", "直线巧者", 1),
                                    ("『随机应变』技能的hint+1", "随机应变", 1)):
            delta = self.only(text)["deltas"][0]
            self.assertEqual(("skill_hint", target, level),
                             (delta["field"], delta["target"], delta["value_num"]), text)

    def test_skill_gain_uses_set_op(self):
        delta = self.only("获得技能：『加速』")["deltas"][0]
        self.assertEqual(("skill", "set", "加速", 1),
                         (delta["field"], delta["op"], delta["target"], delta["value_num"]))

    def test_negative_skill_says_the_name_is_unspecified(self):
        delta = self.only("随机获得负面技能")["deltas"][0]
        self.assertEqual("负面技能", delta["target"])
        self.assertIn("未给出具体技能名", delta["note"])

    def test_heal_patterns_clear_status_effects(self):
        for text in ("治疗不良状态", "バッドコンディションが治る"):
            delta = self.only(text)["deltas"][0]
            self.assertEqual(("status_effect", "set", "不良状态", 0),
                             (delta["field"], delta["op"], delta["target"], delta["value_num"]), text)

    def test_no_effect_and_no_data_are_flags(self):
        branch = self.only("无效果")
        self.assertEqual([], branch["deltas"])
        self.assertIn("no_effect", branch["flags"])
        self.assertEqual("partial", biliwiki_events.status_of(branch))
        branch = self.only("調査中")
        self.assertEqual(["調査中"], branch["unparsed"])
        self.assertIn("no_data", branch["flags"])
        self.assertEqual("unparsed", biliwiki_events.status_of(branch))

    def test_unmapped_subject_is_unknown_not_guessed(self):
        delta = self.only("之前训练对应属性+10")["deltas"][0]
        self.assertEqual("unknown", delta["field"])
        self.assertEqual(10, delta["value_num"])
        self.assertIn("之前训练对应属性+10", delta["note"], "unknown 必须带上原文")

    def test_version_suffix_becomes_a_note(self):
        delta = self.only("耐力+15（日服）")["deltas"][0]
        self.assertEqual(("stamina", 15), (delta["field"], delta["value_num"]))
        self.assertIn("日服", delta["note"])

    def test_footnote_and_scenario_npc_are_notes_not_failures(self):
        for text, flag in (("※数值根据对战对手变化", "footnote"),
                           ("URA 秋川理事長", "scenario_npc")):
            branch = self.only(text)
            self.assertEqual([], branch["deltas"], text)
            self.assertEqual([], branch["unparsed"], f"{text} 是说明文字，不该算解析失败")
            self.assertIn(flag, branch["flags"])
            self.assertTrue(branch["notes"], text)
            self.assertEqual("partial", biliwiki_events.status_of(branch))

    def test_unrecognized_atom_is_kept_verbatim(self):
        branch = self.only("完全无法识别的东西")
        self.assertEqual(["完全无法识别的东西"], branch["unparsed"])
        self.assertEqual([], branch["deltas"])
        self.assertEqual("unparsed", biliwiki_events.status_of(branch))

    def test_conjunction_is_split_into_two_deltas(self):
        branch = self.only("体力+10并且干劲提升一段")
        self.assertEqual(["hp", "motivation"], [d["field"] for d in branch["deltas"]])
        self.assertIn("conjunction", branch["flags"])

    def test_compound_split_gives_up_when_one_side_fails(self):
        # ``35或45`` 是同一效果的两档取值，不是两个效果：拆开后 ``45`` 无法独立解析
        branch = self.only("技能点+35或45")
        self.assertEqual(1, len(branch["deltas"]))
        self.assertEqual("35/45", branch["deltas"][0]["value_text"])
        self.assertIsNone(branch["deltas"][0]["value_num"])
        self.assertNotIn("conjunction", branch["flags"])

    def test_partially_parsed_branch_is_partial(self):
        branch = self.only("耐力+15、完全无法识别")
        self.assertEqual(1, len(branch["deltas"]))
        self.assertEqual(["完全无法识别"], branch["unparsed"])
        self.assertEqual("partial", biliwiki_events.status_of(branch))


class StatusAndKindTest(unittest.TestCase):
    def test_status_covers_every_schema_value(self):
        got = {biliwiki_events.status_of(cells(text)[0]) for text in
               ("耐力+15", "无效果", "調査中", "耐力+15、完全无法识别")}
        self.assertTrue(got.issubset(set(schema.PARSE_STATUS)), got)
        self.assertEqual({"structured", "partial", "unparsed"}, got)

    def test_kind_is_conditional_when_a_label_exists(self):
        self.assertEqual("conditional", biliwiki_events.kind_of(cells("成功时：体力+10")[0]))
        self.assertEqual("conditional",
                         biliwiki_events.kind_of(cells("体力+10、或、耐力+10")[1]))

    def test_kind_is_random_only_for_random_markers(self):
        self.assertEqual("random", biliwiki_events.kind_of(cells("随机获得技能：『加速』")[0]))
        self.assertEqual("deterministic", biliwiki_events.kind_of(cells("耐力+15")[0]))
        for kind in ("conditional", "random", "deterministic"):
            self.assertIn(kind, schema.REWARD_KINDS)


class StoryResolveTest(unittest.TestCase):
    def setUp(self):
        self.index = {
            "801001001": [{"event_id": 1, "event_uid": "bwiki-story:chara:1001:801001001",
                           "title": "T", "description": None}],
            "801001002": [{"event_id": 2, "event_uid": "bwiki-story:chara:1002:801001002",
                           "title": "T2", "description": None}],
        }
        self.alias = {"400001": {"801001001"}, "400003460": {"801001001", "801001002"}}

    def test_direct_story_id_match(self):
        self.assertEqual(("801001001", "story_id"),
                         biliwiki_events.resolve_story_id("801001001", self.index, self.alias))

    def test_one_to_one_short_alias_falls_back(self):
        self.assertEqual(("801001001", "short_story_id"),
                         biliwiki_events.resolve_story_id("400001", self.index, self.alias))

    def test_ambiguous_short_alias_is_not_guessed(self):
        self.assertEqual((None, "ambiguous_short_story_id"),
                         biliwiki_events.resolve_story_id("400003460", self.index, self.alias))

    def test_unknown_or_missing_id(self):
        self.assertEqual((None, "not_in_registry"),
                         biliwiki_events.resolve_story_id("999", self.index, self.alias))
        self.assertEqual((None, "no_id"),
                         biliwiki_events.resolve_story_id("", self.index, self.alias))

    def test_authoritative_page_prefers_real_story_id(self):
        records = [
            {"matched_by": "short_story_id", "options": [1, 2, 3], "title": "b页"},
            {"matched_by": "story_id", "options": [1], "title": "a页"},
        ]
        self.assertEqual("a页", biliwiki_events.pick_authoritative(records)["title"])

    def test_authoritative_page_prefers_more_options_then_title(self):
        records = [
            {"matched_by": "story_id", "options": [1], "title": "c页"},
            {"matched_by": "story_id", "options": [1, 2], "title": "b页"},
            {"matched_by": "story_id", "options": [1, 2], "title": "a页"},
        ]
        self.assertEqual("a页", biliwiki_events.pick_authoritative(records)["title"])
        self.assertEqual("a页", biliwiki_events.pick_authoritative(list(reversed(records)))["title"])


class LabelAndNoteTest(unittest.TestCase):
    def test_choice_label_prefers_cn_and_keeps_ja(self):
        label, extra = biliwiki_events.choice_label(
            {"label_cn": "简中", "label_ja": "日文"})
        self.assertEqual("简中", label)
        self.assertEqual({"label_ja": "日文"}, json.loads(extra))

    def test_choice_label_marks_ja_only_options(self):
        label, extra = biliwiki_events.choice_label({"label_cn": "", "label_ja": "日文"})
        self.assertEqual("日文", label)
        self.assertEqual({"label_lang": "ja"}, json.loads(extra))

    def test_identical_labels_are_not_duplicated(self):
        label, extra = biliwiki_events.choice_label({"label_cn": "同", "label_ja": "同"})
        self.assertEqual("同", label)
        self.assertEqual({}, json.loads(extra))

    def test_page_note_only_keeps_known_fields(self):
        note = biliwiki_events.page_note(
            {"事件类型": "有分支", "关联技能": "別腹タンク", "中文名": "标题不该进附加字段"})
        self.assertEqual("事件类型=有分支；关联技能=別腹タンク", note)
        self.assertIsNone(biliwiki_events.page_note({"ID": "1", "中文名": "x"}))

    def test_merge_notes_marks_and_dedups(self):
        note = biliwiki_events.merge_notes(
            [{"title": "p1", "fields": {"事件类型": "有分支"}},
             {"title": "p2", "fields": {"顺序": "3"}}], [])
        self.assertTrue(note.startswith(biliwiki_events.PAGE_NOTE_MARKER))
        self.assertIn("[p1] 事件类型=有分支", note)
        self.assertIn("[p2] 顺序=3", note)
        single = biliwiki_events.merge_notes(
            [{"title": "p1", "fields": {"事件类型": "有分支"}}], [])
        self.assertNotIn("[p1]", single, "单页不需要标注页名")
        self.assertIsNone(biliwiki_events.merge_notes([{"title": "p", "fields": {}}], []))

    def test_merge_description_is_idempotent(self):
        marker = biliwiki_events.PAGE_NOTE_MARKER
        once = biliwiki_events.merge_description("原始说明", marker + "事件类型=有分支")
        twice = biliwiki_events.merge_description(once, marker + "事件类型=有分支｜顺序=3")
        self.assertEqual(1, twice.count(marker), "重复导入不得叠加附加段")
        self.assertIn("顺序=3", twice)
        self.assertTrue(twice.startswith("原始说明"))
        self.assertEqual("原始说明", biliwiki_events.merge_description(once, None))
        self.assertEqual(marker + "x", biliwiki_events.merge_description(None, marker + "x"))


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

    def bwiki_events(self):
        return self.rows("SELECT event_uid, title, title_lang, description FROM event "
                         "WHERE source_key=?", (SRC,))

    @staticmethod
    def story_id_of(event_uid: str) -> str:
        return event_uid.rsplit(":", 1)[-1]

    def test_detail_pages_add_choices_rewards_and_deltas(self):
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM event_choice WHERE source_key=?", (SRC,)), 0)
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM event_reward WHERE source_key=?", (SRC,)), 0)
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM state_delta d JOIN event_reward rw ON rw.reward_id=d.reward_id "
            "WHERE rw.source_key=?", (SRC,)), 0, "结构化效果必须落到 state_delta")

    def test_detail_pages_do_not_create_new_events(self):
        # 选项只挂到注册表已有的 event 行上：事件行仍全部溯源到 Lua 注册表模块
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event WHERE source_key=? "
            "AND raw_locator NOT LIKE 'biligame-wiki/modules/%'", (SRC,)))

    def test_rewards_trace_to_a_detail_page_chunk(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward rw WHERE rw.source_key=? AND NOT EXISTS "
            "(SELECT 1 FROM raw_file f WHERE f.raw_file_id=rw.raw_file_id "
            "AND f.rel_path LIKE 'biligame-wiki/event_pages/%')", (SRC,)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward WHERE source_key=? AND raw_locator IS NULL",
            (SRC,)))

    def test_label_only_effect_cells_explain_themselves(self):
        # 语料里存在「成功时：、」「大成功：」这类只有条件标签的写法
        rows = self.rows(
            "SELECT raw_text, parse_status, parse_note FROM event_reward WHERE parse_note LIKE ?",
            ("%" + biliwiki_events.NO_CONTENT_NOTE + "%",))
        self.assertTrue(rows, "应保留只写条件标签的分支并说明原因")
        for row in rows:
            self.assertEqual("unparsed", row["parse_status"])
            self.assertTrue(row["raw_text"], "原文必须留在 raw_text")

    def test_non_structured_rewards_all_carry_a_note(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM event_reward WHERE source_key=? "
            "AND parse_status <> 'structured' AND (parse_note IS NULL OR parse_note='')",
            (SRC,)), "非 structured 奖励必须说明原因")

    def test_ja_titles_form_a_cross_server_bridge(self):
        ja_ids = {row["entity_id"] for row in self.rows(
            "SELECT DISTINCT entity_id FROM name_entry WHERE entity_type=? AND lang='ja' "
            "AND source_key=?", (NAME_ENTITY, SRC))}
        self.assertTrue(ja_ids)
        events = self.bwiki_events()
        known = {self.story_id_of(row["event_uid"]) for row in events}
        self.assertEqual(ja_ids, ja_ids & known, "日文标题不得指向不存在的事件行")
        cn_ids = {self.story_id_of(row["event_uid"]) for row in events
                  if row["title"] and row["title_lang"] == "zh-CN"}
        self.assertTrue(ja_ids & cn_ids,
                        "应存在 story_id ↔ 日文标题 ↔ 简中标题 的完整对照")

    def test_title_bridge_rows_are_traced(self):
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM name_entry WHERE entity_type=? AND source_key=? "
            "AND (raw_file_id IS NULL OR raw_locator IS NULL)", (NAME_ENTITY, SRC)))
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM name_entry n WHERE n.entity_type=? AND n.source_key=? "
            "AND NOT EXISTS (SELECT 1 FROM row_provenance p WHERE p.table_name='name_entry' "
            "AND p.row_key='event:'||n.entity_id||':'||n.lang AND p.source_key=?)",
            (NAME_ENTITY, SRC, SRC)))

    def test_registry_cn_title_is_never_overwritten(self):
        langs = {row[0] for row in self.rows(
            "SELECT DISTINCT title_lang FROM event WHERE source_key=? AND title IS NOT NULL",
            (SRC,))}
        self.assertEqual({"zh-CN"}, langs)

    def test_description_merge_left_no_duplicate_marker(self):
        marker = biliwiki_events.PAGE_NOTE_MARKER
        rows = self.rows("SELECT description FROM event WHERE source_key=? AND description LIKE ?",
                         (SRC, "%" + marker + "%"))
        self.assertTrue(rows, "事件级附加字段应已并入 description")
        for row in rows:
            self.assertEqual(1, row["description"].count(marker))

    def test_short_story_id_fallback_is_documented(self):
        # 详情页把 short_story_id 当 ID 填时按注册表一对一回退，并在 description 留痕。
        # 匹配串要带上「已按注册表映射」：注册表自己也会写 short_story_id= 归属字段。
        rows = self.rows(
            "SELECT event_uid, description FROM event WHERE source_key=? AND description LIKE ?",
            (SRC, "%是 short_story_id，已按注册表映射到 story_id=%"))
        self.assertTrue(rows, "语料中存在用 short_story_id 当 ID 的详情页")
        for row in rows:
            self.assertIn(biliwiki_events.PAGE_NOTE_MARKER, row["description"])
            self.assertEqual(self.story_id_of(row["event_uid"]),
                             row["description"].rsplit("story_id=", 1)[-1],
                             "回退映射必须落在该事件自己的 story_id 上")

    def test_multi_page_story_ids_are_declared(self):
        rows = self.rows("SELECT values_json, resolution FROM data_conflict WHERE field='event_pages'")
        self.assertTrue(rows, "同一 story_id 被多页引用时应登记，不静默合并")
        for row in rows:
            values = json.loads(row["values_json"])
            self.assertGreater(len(values), 1)
            self.assertTrue(all(key.startswith(SRC + ":") for key in values))
            self.assertTrue(row["resolution"])

    def test_cn_ja_value_conflicts_keep_both_sides(self):
        rows = self.rows("SELECT values_json, resolution FROM data_conflict "
                         "WHERE field LIKE 'option%_effect_values'")
        self.assertTrue(rows, "简中与日文数值差异应被登记")
        for row in rows:
            self.assertEqual({SRC + ":zh-CN", SRC + ":ja"}, set(json.loads(row["values_json"])))
            self.assertIn("简中", row["resolution"])

    def test_delta_fields_stay_within_schema(self):
        got = {row[0] for row in self.rows(
            "SELECT DISTINCT d.field FROM state_delta d "
            "JOIN event_reward rw ON rw.reward_id=d.reward_id WHERE rw.source_key=?", (SRC,))}
        self.assertTrue(got)
        self.assertTrue(got.issubset(set(schema.DELTA_FIELDS)),
                        f"越界字段：{got - set(schema.DELTA_FIELDS)}")

    def test_unknown_deltas_keep_the_original_wording(self):
        self.assertGreater(self.count(
            "SELECT COUNT(*) FROM state_delta d JOIN event_reward rw ON rw.reward_id=d.reward_id "
            "WHERE rw.source_key=? AND d.field='unknown'", (SRC,)), 0)
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM state_delta d JOIN event_reward rw ON rw.reward_id=d.reward_id "
            "WHERE rw.source_key=? AND d.field='unknown' AND (d.note IS NULL OR d.note='')",
            (SRC,)), "unknown 必须带上原文说明")

    def test_reward_kinds_and_status_stay_within_schema(self):
        kinds = {row[0] for row in self.rows(
            "SELECT DISTINCT kind FROM event_reward WHERE source_key=?", (SRC,))}
        status = {row[0] for row in self.rows(
            "SELECT DISTINCT parse_status FROM event_reward WHERE source_key=?", (SRC,))}
        self.assertTrue(kinds.issubset(set(schema.REWARD_KINDS)), kinds)
        self.assertTrue(status.issubset(set(schema.PARSE_STATUS)), status)


if __name__ == "__main__":
    unittest.main()

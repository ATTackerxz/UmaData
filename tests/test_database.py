"""数据库层测试：对构建产物做完整性、枚举合法性、跨源一致性与溯源校验。

这些用例需要 ``raw/`` 与一次成功构建；``raw/`` 缺失时整组 skip。
断言尽量采用「库内重算 vs coverage_stat/stats 复述」的自洽校验，
而非硬编码总量，避免上游数据更新后测试失去意义。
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
from umadata import schema, stats  # noqa: E402

CORE_TABLES = ("uma", "uma_variant", "support_card", "support_card_level",
               "support_card_level_cn", "skill", "race", "course", "uma_goal",
               "event", "event_choice", "event_reward", "state_delta",
               "source", "raw_file", "row_provenance", "name_entry",
               "id_mapping", "coverage_stat")


class DatabaseTestCase(unittest.TestCase):
    """共享一份构建好的临时库。"""

    @classmethod
    def setUpClass(cls):
        cls.conn = support.open_db()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def count(self, sql: str, params=()) -> int:
        return self.conn.execute(sql, params).fetchone()[0]

    def stat(self, key: str):
        row = self.conn.execute(
            "SELECT value FROM coverage_stat WHERE stat_key=?", (key,)).fetchone()
        return None if row is None else row[0]


class IntegrityTest(DatabaseTestCase):
    def test_quick_check_and_foreign_keys_clean(self):
        self.assertEqual("ok", self.conn.execute("PRAGMA quick_check").fetchone()[0])
        self.assertEqual([], self.conn.execute("PRAGMA foreign_key_check").fetchall())

    def test_no_orphan_rows(self):
        orphans = stats.integrity_check(self.conn)["orphans"]
        bad = {k: v for k, v in orphans.items() if v}
        self.assertEqual({}, bad)

    def test_core_tables_non_empty(self):
        empty = [t for t in CORE_TABLES if not self.count(f"SELECT COUNT(*) FROM {t}")]
        self.assertEqual([], empty)

    def test_declared_tables_all_present(self):
        created = {r[0] for r in self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'")}
        self.assertEqual([], [t for t in schema.TABLES if t not in created])


class EnumValidityTest(DatabaseTestCase):
    def assert_enum(self, sql: str, allowed, label: str):
        """执行带 NOT IN (?, ?, ...) 的查询，断言没有非法取值。"""
        bad = [r[0] for r in self.conn.execute(sql, tuple(allowed))]
        self.assertEqual([], bad, f"{label} 出现非法取值：{bad[:10]}")

    def test_support_card_type_names(self):
        allowed = {v[0] for v in schema.SUPPORT_CARD_TYPES.values()}
        self.assert_enum(
            f"SELECT DISTINCT card_type FROM support_card "
            f"WHERE card_type IS NOT NULL AND card_type NOT IN "
            f"({','.join('?' * len(allowed))})", allowed, "support_card.card_type")

    def test_card_type_fully_backfilled(self):
        total = self.count("SELECT COUNT(*) FROM support_card")
        typed = self.count("SELECT COUNT(*) FROM support_card WHERE card_type IS NOT NULL")
        self.assertEqual(total, typed)
        for name in ("friend", "group"):
            self.assertGreater(
                self.count("SELECT COUNT(*) FROM support_card WHERE card_type=?", (name,)),
                0, f"缺少 card_type={name}")

    def test_card_type_raw_matches_derived_name(self):
        # card_type_raw 有两种形态：UmaAi 的数字码（'0'~'6'）与 umasim 的类型标签
        # （如 'スピード' / '友人'）。两者都必须能解析到同一个 card_type。
        rows = self.conn.execute(
            "SELECT card_id, card_type_raw, card_type FROM support_card "
            "WHERE card_type_raw IS NOT NULL").fetchall()
        self.assertTrue(rows)
        seen_numeric = seen_label = 0
        mismatched = []
        unresolved = []
        for row in rows:
            raw = str(row["card_type_raw"]).strip()
            if raw.lstrip("-").isdigit():
                seen_numeric += 1
                expected = schema.SUPPORT_CARD_TYPES.get(int(raw), (None,))[0]
            else:
                seen_label += 1
                expected = schema.CARD_TYPE_BY_NAME.get(raw)
            if expected is None:
                unresolved.append((row["card_id"], raw))
            elif expected != row["card_type"]:
                mismatched.append((row["card_id"], raw, row["card_type"], expected))
        self.assertGreater(seen_numeric, 0, "应存在数字码形态的 card_type_raw")
        self.assertGreater(seen_label, 0, "应存在类型标签形态的 card_type_raw")
        self.assertEqual([], unresolved, "card_type_raw 无法解析")
        self.assertEqual([], mismatched, "card_type_raw 与 card_type 不一致")

    def test_event_enums(self):
        self.assert_enum(
            f"SELECT DISTINCT category FROM event WHERE category NOT IN "
            f"({','.join('?' * len(schema.EVENT_CATEGORIES))})",
            schema.EVENT_CATEGORIES, "event.category")
        self.assert_enum(
            f"SELECT DISTINCT parse_status FROM event_reward WHERE parse_status NOT IN "
            f"({','.join('?' * len(schema.PARSE_STATUS))})",
            schema.PARSE_STATUS, "event_reward.parse_status")
        self.assert_enum(
            f"SELECT DISTINCT kind FROM event_reward WHERE kind NOT IN "
            f"({','.join('?' * len(schema.REWARD_KINDS))})",
            schema.REWARD_KINDS, "event_reward.kind")

    def test_state_delta_enums(self):
        self.assert_enum(
            f"SELECT DISTINCT op FROM state_delta WHERE op NOT IN "
            f"({','.join('?' * len(schema.DELTA_OPS))})",
            schema.DELTA_OPS, "state_delta.op")
        allowed = set(schema.DELTA_FIELDS)
        used = [r[0] for r in self.conn.execute("SELECT DISTINCT field FROM state_delta")]
        self.assertTrue(used)
        self.assertEqual([], [f for f in used if f not in allowed],
                         "state_delta.field 出现 schema.DELTA_FIELDS 之外的取值")

    def test_name_entry_enums(self):
        self.assert_enum(
            f"SELECT DISTINCT lang FROM name_entry WHERE lang NOT IN "
            f"({','.join('?' * len(schema.LANGS))})", schema.LANGS, "name_entry.lang")
        scripts = [r[0] for r in self.conn.execute(
            "SELECT DISTINCT script FROM name_entry WHERE script IS NOT NULL")]
        self.assertTrue(scripts)
        self.assertEqual([], [s for s in scripts if s not in schema.NAME_SCRIPTS])

    def test_source_server_enum(self):
        self.assert_enum(
            f"SELECT DISTINCT server FROM source WHERE server NOT IN "
            f"({','.join('?' * len(schema.SERVERS))})", schema.SERVERS, "source.server")

    def test_rarity_scale_consistent_with_card_id(self):
        # 实测规律：rarity == card_id // 10000（1=R, 2=SR, 3=SSR）
        bad = self.count(
            "SELECT COUNT(*) FROM support_card WHERE rarity IS NOT NULL "
            "AND rarity <> card_id / 10000")
        self.assertEqual(0, bad)
        self.assertEqual([], [r[0] for r in self.conn.execute(
            "SELECT DISTINCT rarity FROM support_card "
            "WHERE rarity NOT IN (1, 2, 3)")])


class EventAccountingTest(DatabaseTestCase):
    def test_parse_status_partition_sums_to_total(self):
        total = self.count("SELECT COUNT(*) FROM event_reward")
        parts = dict(self.conn.execute(
            "SELECT parse_status, COUNT(*) FROM event_reward GROUP BY 1").fetchall())
        self.assertEqual(total, sum(parts.values()))
        self.assertEqual(set(schema.PARSE_STATUS), set(parts))

    def test_every_structured_reward_has_at_least_one_delta(self):
        bad = self.count("""
            SELECT COUNT(*) FROM event_reward rw
            WHERE rw.parse_status = 'structured'
              AND NOT EXISTS (SELECT 1 FROM state_delta d WHERE d.reward_id = rw.reward_id)""")
        self.assertEqual(0, bad, "structured 奖励必须至少产出一条 state_delta")

    def test_no_delta_points_to_unparsed_reward(self):
        bad = self.count("""
            SELECT COUNT(*) FROM state_delta d
            JOIN event_reward rw ON rw.reward_id = d.reward_id
            WHERE rw.parse_status = 'unparsed'""")
        self.assertEqual(0, bad)

    def test_partial_rewards_carry_parse_note(self):
        bad = self.count("""
            SELECT COUNT(*) FROM event_reward
            WHERE parse_status IN ('partial', 'unparsed')
              AND (parse_note IS NULL OR parse_note = '')""")
        self.assertEqual(0, bad, "非 structured 奖励必须说明原因")

    def test_probability_within_unit_interval(self):
        bad = self.count(
            "SELECT COUNT(*) FROM event_reward WHERE probability IS NOT NULL "
            "AND (probability < 0 OR probability > 1)")
        self.assertEqual(0, bad)

    def test_choice_index_unique_per_event(self):
        bad = self.count("""
            SELECT COUNT(*) FROM (SELECT event_id, choice_index FROM event_choice
                                  GROUP BY 1, 2 HAVING COUNT(*) > 1)""")
        self.assertEqual(0, bad)

    def test_event_uid_unique(self):
        total = self.count("SELECT COUNT(*) FROM event")
        distinct = self.count("SELECT COUNT(DISTINCT event_uid) FROM event")
        self.assertEqual(total, distinct)

    def test_stats_recount_matches_coverage_stat(self):
        events = stats.event_stats(self.conn)
        self.assertEqual(events["events"], self.count("SELECT COUNT(*) FROM event"))
        self.assertEqual(events["event_choices"], self.count("SELECT COUNT(*) FROM event_choice"))
        self.assertEqual(events["event_rewards"], self.count("SELECT COUNT(*) FROM event_reward"))
        self.assertEqual(events["state_deltas"], self.count("SELECT COUNT(*) FROM state_delta"))
        self.assertEqual(
            events["reward_structured"] + events["reward_partial"] + events["reward_unparsed"],
            events["event_rewards"])
        self.assertEqual(int(events["reward_unparsed"]), int(self.stat("events.reward_unparsed")))

    def test_friend_outing_event_has_full_delta_chain(self):
        # 库内标杆样例：都留岐涼花 外出事件应同时含体力/体力上限/干劲/羁绊/外出步数
        rows = self.conn.execute("""
            SELECT d.field, d.op, d.value_num FROM state_delta d
            JOIN event_reward rw ON rw.reward_id = d.reward_id
            JOIN event_choice ch ON ch.choice_id = rw.choice_id
            JOIN event e ON e.event_id = ch.event_id
            WHERE e.event_uid LIKE '%friend_outing%都留岐涼花%'
            ORDER BY d.field""").fetchall()
        fields = {r["field"] for r in rows}
        self.assertTrue(rows, "未找到都留岐涼花外出事件样例")
        for expected in ("hp", "max_hp", "motivation", "relation", "outing_step"):
            self.assertIn(expected, fields)


class CrossServerDifferenceTest(DatabaseTestCase):
    """固化本轮交叉验证得到的跨服数值结论（可被上游更新推翻，届时测试会报警）。"""

    DIFF_SQL = """
        SELECT sc.rarity AS rarity,
               (cn.gan_jing - jp.motivation) AS diff
        FROM support_card_level_cn cn
        JOIN support_card_level jp
          ON jp.card_id = cn.card_id AND jp.limit_break = cn.limit_break
         AND jp.source_key = 'umasim'
        JOIN support_card sc ON sc.card_id = cn.card_id
        WHERE cn.source_key LIKE 'umaai%'
          AND cn.gan_jing IS NOT NULL AND jp.motivation IS NOT NULL
    """

    def relation_diff_sql(self):
        return self.DIFF_SQL.replace("cn.gan_jing", "cn.initial_jiban") \
                            .replace("jp.motivation", "jp.initial_relation")

    def test_motivation_difference_domain_is_zero_or_fifteen(self):
        diffs = {r["diff"] for r in self.conn.execute(self.DIFF_SQL)}
        self.assertEqual({0, 15}, diffs,
                         "干劲效果的中日差值应只出现 0 或 15，出现其他值说明上游语义变化")

    def test_r_cards_have_no_motivation_difference(self):
        bad = self.count(self.DIFF_SQL.replace("SELECT sc.rarity AS rarity,",
                                               "SELECT COUNT(*) AS n,")
                         + " AND sc.rarity = 1 AND cn.gan_jing <> jp.motivation")
        self.assertEqual(0, bad)

    def test_initial_relation_difference_domain_is_zero_or_fifteen(self):
        diffs = {r["diff"] for r in self.conn.execute(self.relation_diff_sql())}
        self.assertEqual({0, 15}, diffs)

    def test_differences_confined_to_sr_and_ssr(self):
        rarities = {r["rarity"] for r in self.conn.execute(self.DIFF_SQL) if r["diff"] != 0}
        self.assertTrue(rarities.issubset({2, 3}),
                        f"+15 差异只应出现在 SR/SSR，实际 rarity={sorted(rarities)}")

    def test_hint_level_offset_domain(self):
        diffs = {r[0] for r in self.conn.execute("""
            SELECT (cn.hint_level - jp.hint_level)
            FROM support_card_level_cn cn
            JOIN support_card_level jp
              ON jp.card_id = cn.card_id AND jp.limit_break = cn.limit_break
             AND jp.source_key = 'umasim'
            WHERE cn.source_key LIKE 'umaai%'
              AND cn.hint_level IS NOT NULL AND jp.hint_level IS NOT NULL""")}
        self.assertEqual({0, 1}, diffs,
                         "hint_level 为编码语义差（国服绝对等级 / 日服加成量），差值只应是 0 或 1")

    def test_hint_level_convention_recorded_as_info_conflict(self):
        rows = self.conn.execute(
            "SELECT severity, note FROM data_conflict "
            "WHERE entity_type='convention:support_card_hint_level'").fetchall()
        self.assertEqual(1, len(rows))
        self.assertEqual("info", rows[0]["severity"])
        self.assertIn("提示等级加成量", rows[0]["note"])
        self.assertIn("字段语义不同", rows[0]["note"])

    def test_card_type_enum_conflict_recorded_as_error(self):
        rows = self.conn.execute(
            "SELECT entity_id FROM data_conflict "
            "WHERE entity_type='enum:support_card_type' ORDER BY entity_id").fetchall()
        self.assertEqual(["5", "6"], [r["entity_id"] for r in rows])

    def test_variant_status_and_growth_fully_cross_validated(self):
        for key in ("crossval.variant_status.compared", "crossval.variant_status.matched",
                    "crossval.variant_growth.compared", "crossval.variant_growth.matched"):
            self.assertIsNotNone(self.stat(key), f"缺少 coverage_stat.{key}")
        self.assertEqual(self.stat("crossval.variant_status.compared"),
                         self.stat("crossval.variant_status.matched"))
        self.assertEqual(self.stat("crossval.variant_growth.compared"),
                         self.stat("crossval.variant_growth.matched"))
        self.assertGreater(self.stat("crossval.variant_status.compared"), 0)

    def test_shared_entity_counts_consistent_with_id_mapping(self):
        for entity in ("uma_variant", "support_card"):
            shared = self.stat(f"crossval.shared_entities.{entity}")
            mapped = self.count(
                "SELECT COUNT(*) FROM id_mapping WHERE entity_type=?", (entity,))
            self.assertEqual(shared, mapped, f"{entity} 共用数与 id_mapping 不一致")


class ProvenanceTest(DatabaseTestCase):
    def test_every_raw_file_has_valid_sha256(self):
        bad = self.count("SELECT COUNT(*) FROM raw_file WHERE LENGTH(sha256) <> 64")
        self.assertEqual(0, bad)

    def test_raw_file_paths_unique(self):
        total = self.count("SELECT COUNT(*) FROM raw_file")
        distinct = self.count("SELECT COUNT(DISTINCT rel_path) FROM raw_file")
        self.assertEqual(total, distinct)

    def test_every_source_has_license_and_commit_or_tag(self):
        rows = self.conn.execute(
            "SELECT source_key, license, commit_sha, version_tag FROM source").fetchall()
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(row["license"], f"{row['source_key']} 缺少许可证信息")
            self.assertTrue(row["commit_sha"] or row["version_tag"],
                            f"{row['source_key']} 缺少 commit 或 tag，无法追溯数据版本")

    def test_row_provenance_references_existing_run_and_file(self):
        dangling = self.count("""
            SELECT COUNT(*) FROM row_provenance p
            WHERE NOT EXISTS (SELECT 1 FROM import_run r WHERE r.run_id = p.run_id)
               OR (p.raw_file_id IS NOT NULL AND NOT EXISTS
                   (SELECT 1 FROM raw_file f WHERE f.raw_file_id = p.raw_file_id))""")
        self.assertEqual(0, dangling)

    def test_cross_validated_flag_is_boolean(self):
        bad = self.count(
            "SELECT COUNT(*) FROM row_provenance WHERE cross_validated NOT IN (0, 1)")
        self.assertEqual(0, bad)

    def test_cross_validated_rows_cover_both_servers(self):
        validated = self.count(
            "SELECT COUNT(*) FROM row_provenance WHERE cross_validated = 1")
        self.assertGreater(validated, 0)
        self.assertEqual(validated, self.stat("provenance.cross_validated_rows"))
        servers = {r[0] for r in self.conn.execute(
            "SELECT DISTINCT server FROM row_provenance WHERE cross_validated = 1")}
        self.assertTrue({"cn", "jp"}.issubset(servers),
                        f"交叉验证应同时覆盖中日两源，实际 {sorted(servers)}")

    def test_import_run_recorded_ok(self):
        runs = self.conn.execute(
            "SELECT status, started_at, finished_at FROM import_run").fetchall()
        self.assertEqual(1, len(runs))
        self.assertEqual("ok", runs[0]["status"])
        self.assertTrue(runs[0]["started_at"] and runs[0]["finished_at"])


class ConflictAndGapTest(DatabaseTestCase):
    def test_conflict_severity_values_known(self):
        severities = {r[0] for r in self.conn.execute(
            "SELECT DISTINCT severity FROM data_conflict")}
        self.assertTrue(severities.issubset({"error", "warn", "info"}))

    def test_every_conflict_has_resolution(self):
        bad = self.count(
            "SELECT COUNT(*) FROM data_conflict WHERE resolution IS NULL OR resolution = ''")
        self.assertEqual(0, bad, "每条冲突必须给出处置方式")

    def test_conflict_values_json_is_parseable(self):
        import json
        for row in self.conn.execute("SELECT conflict_id, values_json FROM data_conflict"):
            self.assertIsNotNone(row["values_json"], f"conflict_id={row['conflict_id']}")
            json.loads(row["values_json"])

    def test_gap_priorities_known(self):
        priorities = {r[0] for r in self.conn.execute("SELECT DISTINCT priority FROM data_gap")}
        self.assertTrue(priorities.issubset({"P0", "P1", "P2"}))
        self.assertIn("P0", priorities)

    def test_known_p0_gaps_are_declared(self):
        # 角色/支援卡事件的注册表、选项与奖励已分别由国服 Wiki 与国际服数据接入，
        # 剩余 P0 缺口是「跨服事件无法对齐」：国际服上游不含任何游戏内 story_id
        areas = {r[0] for r in self.conn.execute(
            "SELECT area FROM data_gap WHERE priority = 'P0'")}
        self.assertIn("跨服事件对齐", areas)
        self.assertNotIn("国服事件选项与奖励", areas,
                         "国服逐选项效果已由事件详情页接入，该缺口应已消除")


class NameCoverageTest(DatabaseTestCase):
    def test_two_coverage_metrics_present_and_ordered(self):
        names = stats.name_coverage(self.conn)
        for entity in ("uma", "support_card", "race", "skill"):
            self.assertIn(entity, names)
            row = names[entity]
            self.assertLessEqual(row["cn_native_coverage"], row["cn_coverage"] + 1e-9,
                                 f"{entity} 真实简中覆盖率不应高于含未翻译口径")

    def test_race_names_partly_untranslated_is_recorded(self):
        # 上游 race.csv 只翻译了部分赛事名；zh-CN 中 script='ja' 的即为未翻译
        untranslated = self.count(
            "SELECT COUNT(*) FROM name_entry "
            "WHERE entity_type='race' AND lang='zh-CN' AND script='ja'")
        self.assertGreater(untranslated, 0, "应保留未翻译赛事名的判定结果")
        native = self.count(
            "SELECT COUNT(*) FROM name_entry "
            "WHERE entity_type='race' AND lang='zh-CN' AND script='zh-Hans'")
        self.assertEqual(native, stats.name_coverage(self.conn)["race"]["zh_cn_native"])

    def test_skills_have_partial_simplified_chinese_names(self):
        # 国服 Wiki 模块:技能简中数据库内容 已接入：技能简中名不再为 0，
        # 但只覆盖国服已实装且已翻译的部分，剩余缺口必须显式登记而不是留白
        named = self.count(
            "SELECT COUNT(*) FROM name_entry WHERE entity_type='skill' AND lang='zh-CN'")
        total = self.count("SELECT COUNT(*) FROM skill")
        coverage = stats.name_coverage(self.conn)["skill"]
        self.assertGreater(named, 0)
        self.assertEqual(named, coverage["zh_cn"])
        self.assertGreater(coverage["cn_native_coverage"], 0)
        self.assertLess(named, total, "日服独有技能仍无简中名")
        areas = {r[0] for r in self.conn.execute("SELECT area FROM data_gap")}
        self.assertIn("技能简中名称覆盖不全", areas)
        self.assertEqual(0, self.count(
            "SELECT COUNT(*) FROM name_entry n WHERE n.entity_type='skill' "
            "AND NOT EXISTS (SELECT 1 FROM skill s WHERE s.skill_id=n.entity_id)"),
            "不应产生没有技能实体的孤立名称行")


if __name__ == "__main__":
    unittest.main()
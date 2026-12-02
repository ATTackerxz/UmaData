"""端到端测试：构建 → 校验 → 报告 → 可重复性。

覆盖交付物的最后一环：``scripts/build_db.py`` 产出的库必须通过
``scripts/validate_db.py``（零 FAIL），``scripts/report.py`` 必须生成全部 5 份报告，
且报告数字要与库内重算一致；同一份 ``raw/`` 两次构建结果必须逐表一致（可重复执行）。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

import support  # noqa: E402
from umadata import paths, schema  # noqa: E402

REPORT_STEMS = ("SUMMARY", "COVERAGE", "CONFLICTS_AND_GAPS", "VERSION_DIFF", "SOURCES")
# 不参与可重复性比对的列：
# - 各类时间戳列
# - import_run.message：内含 elapsed_seconds（构建耗时），天然每次不同
#   （message 列仅 import_run 使用，故可安全地全局排除）
VOLATILE_COLUMNS = {"fetched_at", "detected_at", "computed_at",
                    "started_at", "finished_at", "message"}


def fingerprint(conn: sqlite3.Connection, table: str) -> str:
    """对一张表做「排除时间戳列」后的内容指纹。"""
    cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]
    keep = [c for c in cols if c not in VOLATILE_COLUMNS]
    if not keep:
        return ""
    select = ", ".join(f'"{c}"' for c in keep)
    rows = conn.execute(f'SELECT {select} FROM "{table}" ORDER BY {select}').fetchall()
    payload = json.dumps([list(r) for r in rows], ensure_ascii=False,
                         sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


class BuildAndValidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = support.build_db("e2e")
        cls.validate = support.load_script("validate_db")

    def test_validate_reports_no_failure(self):
        rep = self.validate.validate(self.db_path, skip_hash=True)
        counts = rep.counts()
        self.assertTrue(rep.ok, f"校验未通过：{counts}")
        self.assertEqual(0, counts[self.validate.FAIL])
        self.assertGreater(counts[self.validate.PASS], 20)

    def test_validate_with_full_hash_check(self):
        # 不跳过 sha256：确认 raw/ 未被改动，且库内记录的哈希可复现
        rep = self.validate.validate(self.db_path, skip_hash=False)
        self.assertTrue(rep.ok, f"含哈希复核的校验未通过：{rep.counts()}")
        names = {i["check"] for i in rep.items if i["area"] == "provenance"}
        self.assertIn("原始文件均存在", names)
        self.assertIn("原始文件 sha256 一致", names)
        for item in rep.items:
            if item["check"].startswith("原始文件"):
                self.assertNotEqual(self.validate.FAIL, item["level"], item["detail"])

    def test_skip_hash_marks_the_check_as_skipped(self):
        rep = self.validate.validate(self.db_path, skip_hash=True)
        skipped = [i for i in rep.items if i["check"] == "原始文件哈希复核"]
        self.assertEqual(1, len(skipped))
        self.assertEqual(self.validate.INFO, skipped[0]["level"])

    def test_validate_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            self.validate.validate(os.path.join(support.temp_dir(), "no_such.db"))

    def test_report_items_are_serialisable(self):
        rep = self.validate.validate(self.db_path, skip_hash=True)
        payload = rep.to_dict()
        self.assertIn("summary", payload)
        self.assertIn("checks", payload)
        json.dumps(payload, ensure_ascii=False, default=str)

    def test_manifest_matches_raw_file_table(self):
        manifest = json.load(io.open(paths.MANIFEST_PATH, encoding="utf-8"))
        entries = {f["rel_path"]: f for f in manifest["files"]}
        conn = connect(self.db_path)
        rows = {r["rel_path"]: r for r in conn.execute(
            "SELECT rel_path, sha256, bytes FROM raw_file")}
        conn.close()
        self.assertEqual(set(entries), set(rows),
                         "raw/_manifest.json 与 raw_file 表的文件集合不一致")
        mismatched = [p for p in entries
                      if entries[p]["sha256"] != rows[p]["sha256"]
                      or entries[p]["bytes"] != rows[p]["bytes"]]
        self.assertEqual([], mismatched)


class ReportGenerationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = support.build_db("e2e")
        cls.report = support.load_script("report")
        cls.out_dir = os.path.join(support.temp_dir(), "reports_e2e")
        cls.written = cls.report.generate(cls.db_path, cls.out_dir)

    def test_all_report_stems_generated(self):
        self.assertEqual(set(REPORT_STEMS), set(self.written))
        for stem, files in self.written.items():
            self.assertTrue(files, f"{stem} 未产出文件")
            for path in files:
                self.assertTrue(os.path.isfile(path), f"缺少 {path}")
                self.assertGreater(os.path.getsize(path), 0, f"{path} 为空")

    def test_markdown_and_json_paired(self):
        for stem in REPORT_STEMS:
            md = os.path.join(self.out_dir, stem + ".md")
            js = os.path.join(self.out_dir, stem + ".json")
            self.assertTrue(os.path.isfile(md), f"缺少 {md}")
            self.assertTrue(os.path.isfile(js), f"缺少 {js}")
            with io.open(js, encoding="utf-8") as fp:
                json.load(fp)

    def test_summary_headline_covers_required_statistics(self):
        with io.open(os.path.join(self.out_dir, "SUMMARY.json"), encoding="utf-8") as fp:
            payload = json.load(fp)
        headline = payload["headline"]
        joined = "\n".join(headline)
        for keyword in ("马娘数量", "支援卡数量", "事件数量", "事件选项数量",
                        "State Delta", "无法解析奖励占比", "奖励结构化率",
                        "国服名称映射覆盖率", "跨源冲突数量", "已知数据缺口"):
            self.assertIn(keyword, joined, f"SUMMARY 头条缺少「{keyword}」")

    def test_summary_numbers_match_database(self):
        with io.open(os.path.join(self.out_dir, "SUMMARY.json"), encoding="utf-8") as fp:
            payload = json.load(fp)
        entities = payload["stats"]["entities"]
        conn = connect(self.db_path)
        expected = {
            "support_card": conn.execute("SELECT COUNT(*) FROM support_card").fetchone()[0],
            "event": conn.execute("SELECT COUNT(*) FROM event").fetchone()[0],
            "event_choice": conn.execute("SELECT COUNT(*) FROM event_choice").fetchone()[0],
            "event_reward": conn.execute("SELECT COUNT(*) FROM event_reward").fetchone()[0],
            "state_delta": conn.execute("SELECT COUNT(*) FROM state_delta").fetchone()[0],
            "skill": conn.execute("SELECT COUNT(*) FROM skill").fetchone()[0],
        }
        conn.close()
        for key, value in expected.items():
            self.assertEqual(int(entities[key]), value, f"报告与库内 {key} 数量不一致")

    def test_coverage_report_lists_every_table(self):
        with io.open(os.path.join(self.out_dir, "COVERAGE.json"), encoding="utf-8") as fp:
            payload = json.load(fp)
        listed = set(payload["tables"])
        self.assertEqual(set(schema.TABLES), listed,
                         "COVERAGE 报告应覆盖 schema.TABLES 中全部表")

    def test_version_diff_records_confirmed_differences(self):
        with io.open(os.path.join(self.out_dir, "VERSION_DIFF.json"),
                     encoding="utf-8") as fp:
            payload = json.load(fp)
        self.assertTrue(payload["card_level_conflicts"], "应记录支援卡等级字段的中日差异")
        self.assertIsNotNone(payload["hint_level_convention"])
        self.assertIn("shared_ids", payload)

    def test_conflicts_report_matches_database(self):
        with io.open(os.path.join(self.out_dir, "CONFLICTS_AND_GAPS.json"),
                     encoding="utf-8") as fp:
            payload = json.load(fp)
        conn = connect(self.db_path)
        total = conn.execute("SELECT COUNT(*) FROM data_conflict").fetchone()[0]
        gaps = conn.execute("SELECT COUNT(*) FROM data_gap").fetchone()[0]
        conn.close()
        self.assertEqual(total, sum(payload["by_severity"].values()))
        self.assertEqual(gaps, len(payload["gaps"]))

    def test_sources_report_lists_license_for_each_source(self):
        with io.open(os.path.join(self.out_dir, "SOURCES.json"), encoding="utf-8") as fp:
            payload = json.load(fp)
        self.assertEqual(7, len(payload["sources"]))
        for source in payload["sources"]:
            self.assertTrue(source["license"], f"{source['source_key']} 缺少许可证")
        self.assertGreater(payload["file_count"], 100)
        self.assertGreater(payload["total_bytes"], 0)


class RepeatabilityTest(unittest.TestCase):
    """同一份 raw/ 两次独立构建必须得到完全一致的库内容。"""

    def test_two_builds_produce_identical_content(self):
        first = support.build_db("e2e")
        second = support.build_db("repeat")
        self.assertNotEqual(first, second)
        conn_a, conn_b = connect(first), connect(second)
        try:
            differing = []
            for table in schema.TABLES:
                fa, fb = fingerprint(conn_a, table), fingerprint(conn_b, table)
                if fa != fb:
                    differing.append(table)
            self.assertEqual([], differing, f"两次构建结果不一致的表：{differing}")
            self.assertEqual(
                conn_a.execute("SELECT COUNT(*) FROM row_provenance").fetchone()[0],
                conn_b.execute("SELECT COUNT(*) FROM row_provenance").fetchone()[0])
        finally:
            conn_a.close()
            conn_b.close()

    def test_rebuild_over_existing_file_succeeds(self):
        # build_db 必须可重复执行：覆盖已有库而不残留旧数据
        target = support.build_db("repeat")
        conn = connect(target)
        before = conn.execute("SELECT COUNT(*) FROM support_card").fetchone()[0]
        conn.close()  # 必须先释放文件句柄，Windows 下否则无法删除重建
        support.load_script("build_db").build(target, verbose=False)
        conn = connect(target)
        try:
            after = conn.execute("SELECT COUNT(*) FROM support_card").fetchone()[0]
            runs = conn.execute("SELECT COUNT(*) FROM import_run").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(before, after)
        self.assertEqual(1, runs, "重建后应只有一条 import_run 记录")


if __name__ == "__main__":
    unittest.main()
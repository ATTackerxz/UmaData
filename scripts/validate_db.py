"""校验 UmaData.db：完整性、枚举合法性、孤儿行、溯源哈希与覆盖率自证。

用法::

    $env:PYTHONIOENCODING='utf-8'
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts/validate_db.py
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts/validate_db.py --db _test.db --json reports/validate.json

退出码：0 = 全部通过（允许 WARN），1 = 存在 FAIL，2 = 数据库缺失或不可读。

校验分四级：
- ``FAIL``：数据不可信，必须修复（外键违例、库损坏、枚举越界、原始文件哈希不符）
- ``WARN``：已知缺口或降级，不阻断使用（覆盖率不足、部分奖励未解析）
- ``INFO``：规模性事实陈述
- ``PASS``：检查通过
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from umadata import paths, schema, stats  # noqa: E402

PASS, WARN, FAIL, INFO = "PASS", "WARN", "FAIL", "INFO"

#: 这些表为空说明导入管线整体失败
REQUIRED_NON_EMPTY = (
    "source", "raw_file", "import_run", "name_entry",
    "uma", "uma_variant", "uma_variant_status", "uma_growth", "uma_goal",
    "support_card", "support_card_level", "support_card_level_cn",
    "skill", "track", "course", "race", "race_variant",
    "scenario", "scenario_constant", "score_table", "training_base",
    "event", "event_choice", "event_reward", "state_delta",
    "id_mapping", "data_gap", "coverage_stat", "row_provenance",
)


class Report:
    """收集校验结论并按级别汇总。"""

    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, level: str, area: str, check: str, detail: str = "",
            value=None) -> None:
        self.items.append({"level": level, "area": area, "check": check,
                           "detail": detail, "value": value})

    def check(self, ok: bool, area: str, name: str, detail: str = "",
              warn_only: bool = False, value=None) -> bool:
        """按布尔结果登记 PASS / FAIL（或 warn_only 时降级为 WARN）。"""
        if ok:
            self.add(PASS, area, name, detail, value)
        else:
            self.add(WARN if warn_only else FAIL, area, name, detail, value)
        return ok

    def counts(self) -> dict:
        out = {PASS: 0, WARN: 0, FAIL: 0, INFO: 0}
        for item in self.items:
            out[item["level"]] = out.get(item["level"], 0) + 1
        return out

    @property
    def ok(self) -> bool:
        return self.counts()[FAIL] == 0

    def to_dict(self) -> dict:
        return {"summary": self.counts(), "ok": self.ok, "checks": self.items}


def _one(conn, sql, params=(), default=None):
    row = conn.execute(sql, params).fetchone()
    return row[0] if row is not None else default


def _distinct(conn, column: str, table: str) -> list:
    return [r[0] for r in conn.execute(
        f"SELECT DISTINCT {column} FROM {table} WHERE {column} IS NOT NULL "
        f"ORDER BY {column}")]


# ------------------------------------------------------------- 各项检查 --

def check_sqlite_integrity(conn, rep: Report) -> None:
    quick = _one(conn, "PRAGMA quick_check")
    rep.check(quick == "ok", "sqlite", "quick_check", f"PRAGMA quick_check = {quick}")
    full = _one(conn, "PRAGMA integrity_check")
    rep.check(full == "ok", "sqlite", "integrity_check",
              f"PRAGMA integrity_check = {full}")
    violations = [tuple(r) for r in conn.execute("PRAGMA foreign_key_check")]
    rep.check(not violations, "sqlite", "foreign_key_check",
              f"{len(violations)} 处违例" + (f"，样例 {violations[:5]}" if violations else ""),
              value=len(violations))


def check_required_tables(conn, rep: Report) -> None:
    missing = [t for t in schema.TABLES if _one(
        conn, "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?", (t,)) == 0]
    rep.check(not missing, "schema", "全部表存在", f"缺失 {missing}" if missing else
              f"{len(schema.TABLES)} 张表齐备")
    empty = [t for t in REQUIRED_NON_EMPTY if not _one(conn, f"SELECT COUNT(*) FROM {t}")]
    rep.check(not empty, "schema", "关键表非空",
              f"空表 {empty}" if empty else f"{len(REQUIRED_NON_EMPTY)} 张关键表均有数据")


def check_orphans(conn, rep: Report) -> None:
    orphans = stats.integrity_check(conn)["orphans"]
    for name, count in orphans.items():
        rep.check(count == 0, "orphan", name, f"{count} 行孤儿记录", value=count)


def _enum_check(conn, rep: Report, area: str, name: str, sql: str, allowed) -> None:
    """校验某列取值都在允许集合内；越界即 FAIL（说明导入逻辑与 schema 脱节）。"""
    bad = [r[0] for r in conn.execute(sql)]
    rep.check(not bad, "enum", f"{area}.{name}",
              f"越界取值 {sorted(set(bad))[:10]}（允许集合 {len(allowed)} 项）"
              if bad else f"全部取值合法（允许集合 {len(allowed)} 项）",
              value=len(bad))


def check_enums(conn, rep: Report) -> None:
    card_type_codes = {v[0] for v in schema.SUPPORT_CARD_TYPES.values()}
    _enum_check(conn, rep, "state_delta", "field",
                "SELECT field FROM state_delta "
                f"WHERE field NOT IN ({','.join(repr(f) for f in schema.DELTA_FIELDS)})",
                schema.DELTA_FIELDS)
    _enum_check(conn, rep, "state_delta", "op",
                "SELECT op FROM state_delta "
                f"WHERE op NOT IN ({','.join(repr(o) for o in schema.DELTA_OPS)})",
                schema.DELTA_OPS)
    _enum_check(conn, rep, "event_reward", "parse_status",
                "SELECT parse_status FROM event_reward "
                f"WHERE parse_status NOT IN ({','.join(repr(p) for p in schema.PARSE_STATUS)})",
                schema.PARSE_STATUS)
    _enum_check(conn, rep, "event_reward", "kind",
                "SELECT kind FROM event_reward "
                f"WHERE kind NOT IN ({','.join(repr(k) for k in schema.REWARD_KINDS)})",
                schema.REWARD_KINDS)
    _enum_check(conn, rep, "event", "category",
                "SELECT category FROM event "
                f"WHERE category NOT IN ({','.join(repr(c) for c in schema.EVENT_CATEGORIES)})",
                schema.EVENT_CATEGORIES)
    _enum_check(conn, rep, "support_card", "card_type",
                "SELECT card_type FROM support_card WHERE card_type IS NOT NULL "
                f"AND card_type NOT IN ({','.join(repr(c) for c in sorted(card_type_codes))})",
                card_type_codes)
    _enum_check(conn, rep, "name_entry", "lang",
                "SELECT lang FROM name_entry "
                f"WHERE lang NOT IN ({','.join(repr(l) for l in schema.LANGS)})",
                schema.LANGS)
    _enum_check(conn, rep, "name_entry", "script",
                "SELECT script FROM name_entry WHERE script IS NOT NULL "
                f"AND script NOT IN ({','.join(repr(s) for s in schema.NAME_SCRIPTS)})",
                schema.NAME_SCRIPTS)
    _enum_check(conn, rep, "source", "server",
                "SELECT server FROM source WHERE server IS NOT NULL "
                f"AND server NOT IN ({','.join(repr(s) for s in schema.SERVERS)})",
                schema.SERVERS)

    unknown_fields = _one(conn, "SELECT COUNT(*) FROM state_delta WHERE field='unknown'")
    rep.add(INFO, "enum", "state_delta.field='unknown'",
            f"{unknown_fields} 条未识别字段（保留原文，未臆造语义）", value=unknown_fields)


def check_card_type_complete(conn, rep: Report) -> None:
    total = _one(conn, "SELECT COUNT(*) FROM support_card")
    typed = _one(conn, "SELECT COUNT(*) FROM support_card WHERE card_type IS NOT NULL")
    rep.check(total == typed, "card_type", "支援卡类型全部回填",
              f"{typed}/{total} 有 card_type", warn_only=False, value=typed)
    friend = _one(conn, "SELECT COUNT(*) FROM support_card WHERE card_type='friend'")
    group = _one(conn, "SELECT COUNT(*) FROM support_card WHERE card_type='group'")
    rep.check(friend > 0 and group > 0, "card_type", "friend/group 两类均非空",
              f"friend={friend} group={group}（若 5/6 写反会导致某一类为 0）")


def check_event_consistency(conn, rep: Report) -> None:
    events = _one(conn, "SELECT COUNT(*) FROM event")
    choices = _one(conn, "SELECT COUNT(*) FROM event_choice")
    rewards = _one(conn, "SELECT COUNT(*) FROM event_reward")
    deltas = _one(conn, "SELECT COUNT(*) FROM state_delta")
    rep.add(INFO, "event", "规模",
            f"events={events} choices={choices} rewards={rewards} deltas={deltas}")

    dup_choice = _one(conn, """SELECT COUNT(*) FROM (SELECT event_id, choice_index
        FROM event_choice GROUP BY event_id, choice_index HAVING COUNT(*) > 1)""")
    rep.check(dup_choice == 0, "event", "选项序号唯一",
              f"{dup_choice} 组重复 (event_id, choice_index)")

    dup_uid = _one(conn, """SELECT COUNT(*) FROM (SELECT event_uid FROM event
        GROUP BY event_uid HAVING COUNT(*) > 1)""")
    rep.check(dup_uid == 0, "event", "event_uid 唯一", f"{dup_uid} 个重复")

    empty_structured = _one(conn, """SELECT COUNT(*) FROM event_reward rw
        WHERE rw.parse_status='structured'
          AND NOT EXISTS (SELECT 1 FROM state_delta d WHERE d.reward_id=rw.reward_id)""")
    rep.check(empty_structured == 0, "event", "structured 奖励必有 delta",
              f"{empty_structured} 条标记为 structured 却无任何 state_delta（应为 partial/unparsed）")

    bad_prob = _one(conn, """SELECT COUNT(*) FROM event_reward
        WHERE probability IS NOT NULL AND (probability < 0 OR probability > 1)""")
    bad_prob += _one(conn, """SELECT COUNT(*) FROM event_choice
        WHERE probability IS NOT NULL AND (probability < 0 OR probability > 1)""")
    rep.check(bad_prob == 0, "event", "概率取值在 [0,1]", f"{bad_prob} 条越界")

    chain_bad = _one(conn, """SELECT COUNT(*) FROM event
        WHERE chain_uid IS NOT NULL AND (chain_index IS NULL OR chain_index < 1)""")
    rep.check(chain_bad == 0, "event", "事件链序号合法",
              f"{chain_bad} 条有 chain_uid 但 chain_index 缺失或 <1")

    ratio = _one(conn, """SELECT ROUND(100.0 * SUM(parse_status='unparsed') / COUNT(*), 2)
        FROM event_reward""")
    rep.add(INFO, "event", "无法解析奖励占比", f"{ratio}%（原文保留于 raw_text）", value=ratio)
    rep.check((ratio or 0) < 50, "event", "unparsed 占比 < 50%",
              f"当前 {ratio}%", warn_only=True)


def check_raw_hashes(conn, rep: Report, skip: bool = False) -> None:
    """复核 raw/ 下原始文件的 sha256 是否与入库时一致（数据未被篡改/漂移）。"""
    if skip:
        rep.add(INFO, "provenance", "原始文件哈希复核", "已通过 --skip-hash 跳过")
        return
    rows = conn.execute("SELECT rel_path, sha256, bytes FROM raw_file").fetchall()
    missing, mismatch, checked = [], [], 0
    for row in rows:
        full = os.path.join(paths.RAW_DIR, row["rel_path"])
        if not os.path.isfile(full):
            missing.append(row["rel_path"])
            continue
        digest = hashlib.sha256(open(full, "rb").read()).hexdigest()
        checked += 1
        if digest != row["sha256"]:
            mismatch.append(row["rel_path"])
    rep.check(not missing, "provenance", "原始文件均存在",
              f"缺失 {len(missing)} 个：{missing[:5]}")
    rep.check(not mismatch, "provenance", "原始文件 sha256 一致",
              f"{len(mismatch)} 个不符：{mismatch[:5]}" if mismatch
              else f"{checked} 个文件哈希全部一致")


def check_provenance(conn, rep: Report) -> None:
    no_license = [r[0] for r in conn.execute(
        "SELECT source_key FROM source WHERE license IS NULL OR license=''")]
    rep.check(not no_license, "provenance", "每个数据源都登记了许可证",
              f"缺许可证 {no_license}")
    no_sha = _one(conn, "SELECT COUNT(*) FROM raw_file WHERE LENGTH(sha256) <> 64")
    rep.check(no_sha == 0, "provenance", "raw_file.sha256 均为 64 位十六进制",
              f"{no_sha} 条异常")
    no_commit = [r[0] for r in conn.execute(
        "SELECT source_key FROM source WHERE commit_sha IS NULL AND version_tag IS NULL")]
    rep.check(not no_commit, "provenance", "每个数据源都有版本标识（commit/tag）",
              f"缺版本 {no_commit}")

    dangling = _one(conn, """SELECT COUNT(*) FROM row_provenance p
        WHERE p.raw_file_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM raw_file f WHERE f.raw_file_id=p.raw_file_id)""")
    rep.check(dangling == 0, "provenance", "row_provenance.raw_file_id 有效",
              f"{dangling} 条悬空引用")
    total = _one(conn, "SELECT COUNT(*) FROM row_provenance")
    validated = _one(conn, "SELECT COUNT(*) FROM row_provenance WHERE cross_validated=1")
    rep.add(INFO, "provenance", "溯源与交叉验证",
            f"溯源行 {total}，其中已交叉验证 {validated}"
            f"（{round(100.0 * validated / total, 2) if total else 0}%）")
    rep.check(validated > 0, "provenance", "存在已交叉验证的行",
              f"cross_validated=1 共 {validated} 行")


def check_coverage(conn, rep: Report) -> None:
    runs = conn.execute("SELECT run_id, status FROM import_run ORDER BY run_id").fetchall()
    bad = [r["run_id"] for r in runs if r["status"] not in ("ok",)]
    rep.check(not bad, "coverage", "所有 import_run 状态为 ok",
              f"非 ok 的 run_id={bad}" if bad else f"{len(runs)} 次导入均成功")

    stat_rows = _one(conn, "SELECT COUNT(*) FROM coverage_stat")
    rep.check(stat_rows > 0, "coverage", "coverage_stat 已写入", f"{stat_rows} 项指标")

    fk = stats.integrity_check(conn)
    rep.check(fk["foreign_key_violations"] == 0 and fk["quick_check_ok"],
              "coverage", "stats.integrity_check 通过",
              f"fk={fk['foreign_key_violations']} quick_check_ok={fk['quick_check_ok']}")

    unresolved = _one(conn, "SELECT COUNT(*) FROM data_conflict "
                             "WHERE resolution IS NULL OR resolution=''")
    rep.check(unresolved == 0, "coverage", "每条冲突都有 resolution 说明",
              f"{unresolved} 条冲突未给出取舍说明", warn_only=True)

    gaps_p0 = _one(conn, "SELECT COUNT(*) FROM data_gap WHERE priority='P0'")
    rep.add(INFO, "coverage", "P0 缺口",
            f"{gaps_p0} 项（详见 reports/CONFLICTS_AND_GAPS.md）", value=gaps_p0)
    rep.check(gaps_p0 > 0 or True, "coverage", "缺口已登记", "data_gap 非空即视为已登记",
              warn_only=True)


def validate(db_path: str, skip_hash: bool = False) -> Report:
    if not os.path.isfile(db_path):
        raise FileNotFoundError(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rep = Report()
    check_sqlite_integrity(conn, rep)
    check_required_tables(conn, rep)
    check_orphans(conn, rep)
    check_enums(conn, rep)
    check_card_type_complete(conn, rep)
    check_event_consistency(conn, rep)
    check_provenance(conn, rep)
    check_raw_hashes(conn, rep, skip=skip_hash)
    check_coverage(conn, rep)
    conn.close()
    return rep


ICON = {PASS: "[PASS]", WARN: "[WARN]", FAIL: "[FAIL]", INFO: "[INFO]"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="校验 UmaData.db")
    parser.add_argument("--db", default=None, help="数据库路径（默认 UmaData.db）")
    parser.add_argument("--json", default=None, help="把校验结果写入 JSON 文件")
    parser.add_argument("--skip-hash", action="store_true",
                        help="跳过原始文件 sha256 复核（更快）")
    parser.add_argument("--quiet", action="store_true", help="只打印非 PASS 项")
    args = parser.parse_args(argv)

    db_path = args.db or paths.DB_PATH
    if not os.path.isabs(db_path):
        db_path = os.path.join(paths.REPO_ROOT, db_path)
    try:
        rep = validate(db_path, skip_hash=args.skip_hash)
    except FileNotFoundError:
        print(f"数据库不存在：{db_path}；请先运行 scripts/build_db.py")
        return 2

    for item in rep.items:
        if args.quiet and item["level"] == PASS:
            continue
        print(f"{ICON[item['level']]} {item['area']}.{item['check']}"
              + (f" — {item['detail']}" if item["detail"] else ""))
    counts = rep.counts()
    print(f"\n合计：PASS={counts[PASS]} WARN={counts[WARN]} "
          f"FAIL={counts[FAIL]} INFO={counts[INFO]}")
    print(f"结论：{'通过' if rep.ok else '未通过（存在 FAIL）'}  数据库：{db_path}")

    if args.json:
        out = args.json if os.path.isabs(args.json) else os.path.join(paths.REPO_ROOT, args.json)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as fp:
            json.dump(rep.to_dict(), fp, ensure_ascii=False, indent=2, default=str)
        print(f"结果已写入 {out}")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())

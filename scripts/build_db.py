"""构建 UmaData.db：按固定顺序执行全部导入步骤。

用法（受限解释器需显式指定路径）::

    $env:PYTHONIOENCODING='utf-8'
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts/build_db.py
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts/build_db.py --db _test.db

前置条件：已执行 ``scripts/fetch_sources.py`` 生成 ``raw/`` 与 ``raw/_manifest.json``。
默认整库重建（删除旧库后重新导入），因此可以安全地重复执行。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from umadata import db, paths, stats  # noqa: E402
from umadata.ingest import (  # noqa: E402
    biliwiki, biliwiki_events, crossval, events, provenance, umaai, umasim,
    uaa, uat,
)


def build(db_path: str, verbose: bool = True) -> dict:
    started = time.time()
    conn = db.reset(db_path)
    conflicts = db.ConflictLog()

    run_id, source_by_key, rawfile_by_path = provenance.register(conn)
    ctx = provenance.Ctx(conn, run_id, source_by_key, rawfile_by_path)
    if verbose:
        print(f"[1/8] provenance: run_id={run_id} sources={len(source_by_key)} "
              f"raw_files={len(rawfile_by_path)}")

    report: dict = {"run_id": run_id}

    report["umasim"] = umasim.ingest_all(ctx)
    if verbose:
        print(f"[2/8] umasim(日服) 完成：chara={report['umasim']['chara']} "
              f"support={report['umasim']['support_card']['cards']}")

    report["umaai"] = umaai.ingest_all(ctx)
    if verbose:
        summary = {k: v["uma_db"]["variants"] for k, v in report["umaai"].items()}
        print(f"[3/8] UmaAi(国服) 完成：variants={summary}")

    report["uat"] = uat.ingest_all(ctx, conflicts)
    if verbose:
        print(f"[4/8] UmamusumeAutoTrainer(国服) 完成：races={report['uat']['races']}")

    report["events"] = events.ingest_all(ctx)
    if verbose:
        ev = report["events"]
        print(f"[5/8] 事件解析完成：events={ev['events']} choices={ev['choices']} "
              f"rewards={ev['rewards']} deltas={ev['deltas']} unparsed={ev['unparsed']}")

    report["biliwiki"] = biliwiki.ingest_all(ctx, conflicts)
    if verbose:
        bw = report["biliwiki"]
        if bw.get("status") == "ok":
            print(f"[6/8] BWIKI(国服) 完成：事件注册表={bw['events']['events']} "
                  f"(distinct story_id={bw['events']['distinct_story_ids']}，"
                  f"带简中标题={bw['events']['with_cn_title']}) "
                  f"技能简中名={bw['skill_names']['names_inserted']}"
                  f"/{bw['skill_names']['skill_total_in_db']}")
        else:
            print(f"[6/8] BWIKI(国服) 跳过：{bw.get('status')}")

    # 国服事件详情页（{{事件}} 模板）：选项、逐分支效果、以及 story_id↔日文标题桥。
    # 必须排在 biliwiki 之后（依赖它写入的 event 注册表行），crossval 之前
    # （依赖 name_entry 里的日文标题做跨服对照与 script 分级）。
    report["biliwiki_events"] = biliwiki_events.ingest_all(ctx, conflicts)
    if verbose:
        bwe = report["biliwiki_events"]
        if bwe.get("status") == "ok":
            print(f"      国服事件详情页：story_id={bwe['matched_story_ids']} "
                  f"choices={bwe['choices']} rewards={bwe['rewards']} "
                  f"deltas={bwe['deltas']} "
                  f"unparsed={bwe['by_parse_status'].get('unparsed', 0)} "
                  f"日文标题={bwe['names']['ja']} 简日数值差异={bwe['value_conflicts']}")
        else:
            print(f"      国服事件详情页跳过：{bwe.get('status')}")

    report["uaa"] = uaa.ingest_all(ctx, conflicts)
    if verbose:
        ua = report["uaa"]
        if ua.get("status") == "ok":
            tot = ua["totals"]
            print(f"[7/8] 国际服事件完成：events={tot['events']} choices={tot['choices']} "
                  f"rewards={tot['rewards']} deltas={tot['deltas']} "
                  f"unparsed={tot['unparsed']} 技能英文名={ua['skills']['names_inserted']}")
        else:
            print(f"[7/8] 国际服事件跳过：{ua.get('status')}")

    report["crossval"] = crossval.ingest_all(ctx, conflicts)
    conflicts.flush(conn)
    # crossval.derive_card_type_map 会以 SQL 直接补写 card_type_vs_upstream_comment 留档，
    # 不经 ConflictLog，故以库内实际行数为准，保证构建日志与 data_conflict 一致
    conflict_rows = conn.execute("SELECT COUNT(*) FROM data_conflict").fetchone()[0]
    if verbose:
        cv = report["crossval"]
        print(f"[8/8] 交叉验证完成：card_type={cv['card_type']['derived_map']} "
              f"status={cv['variant_status']} growth={cv['variant_growth']}")
        print(f"      冲突 {conflict_rows} 条，缺口 {cv['gaps']['gaps']} 条")

    stats_data = stats.compute_all(conn)
    # 交叉验证结论一并入库，报告脚本无需依赖构建期返回值即可复述验证覆盖
    stats_data["crossval"] = report["crossval"]
    stats.store(conn, stats_data)
    report["stats"] = stats_data

    elapsed = round(time.time() - started, 2)
    report["elapsed_seconds"] = elapsed
    integrity = stats_data["integrity"]
    status = "ok" if (integrity["foreign_key_violations"] == 0
                      and integrity["quick_check_ok"]) else "integrity_warning"
    provenance.finish_run(conn, run_id, status,
                          json.dumps({"elapsed_seconds": elapsed,
                                      "events": report["events"]["events"],
                                      "events_cn_registry": (report["biliwiki"]
                                                             .get("events", {})
                                                             .get("events")),
                                      "events_cn_choices": (report["biliwiki_events"]
                                                            .get("choices")),
                                      "events_global": (report["uaa"]
                                                        .get("totals", {})
                                                        .get("events")),
                                      "conflicts": conflict_rows},
                                     ensure_ascii=False))
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.execute("VACUUM")
    conn.commit()
    conn.close()
    if verbose:
        print(f"完成：{db_path} 用时 {elapsed}s 状态={status}")
        print(f"      外键违例={integrity['foreign_key_violations']} "
              f"quick_check={'ok' if integrity['quick_check_ok'] else 'FAIL'}")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="构建 UmaData 统一数据库")
    parser.add_argument("--db", default=None, help="输出数据库路径（默认 UmaData.db）")
    parser.add_argument("--json", default=None, help="把构建报告写入指定 JSON 文件")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    db_path = args.db or paths.DB_PATH
    if not os.path.isabs(db_path):
        db_path = os.path.join(paths.REPO_ROOT, db_path)
    if not os.path.isfile(paths.MANIFEST_PATH):
        print(f"缺少 {paths.MANIFEST_PATH}，请先运行 scripts/fetch_sources.py")
        return 2

    report = build(db_path, verbose=not args.quiet)
    if args.json:
        out = args.json if os.path.isabs(args.json) else os.path.join(paths.REPO_ROOT, args.json)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8") as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2, default=str)
        print(f"报告已写入 {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

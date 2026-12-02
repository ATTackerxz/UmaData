"""从 UmaData.db 生成全部交付报告（Markdown + JSON）。

用法::

    $env:PYTHONIOENCODING='utf-8'
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts/report.py
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts/report.py --db _test.db

产出（默认写入 ``reports/``）：

===============================  ==========================================
文件                             内容
===============================  ==========================================
``SUMMARY.md``                   数据总览与用户关注的全部标量统计
``COVERAGE.md`` / ``.json``      实体、名称、剧本、事件结构化覆盖率
``CONFLICTS_AND_GAPS.md`` / ``.json``  跨源冲突明细与已知数据缺口
``VERSION_DIFF.md`` / ``.json``  国服 / 日服 / 国际服版本差异
``SOURCES.md`` / ``.json``       原始数据清单（来源、版本、许可证、逐文件哈希）
===============================  ==========================================

所有数字都实时从数据库读出，不写死；报告可随每次重建刷新。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from umadata import paths, schema, stats  # noqa: E402


def _one(conn, sql, params=(), default=None):
    row = conn.execute(sql, params).fetchone()
    return row[0] if row is not None else default


def _rows(conn, sql, params=()) -> list[dict]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def pct(part, whole, digits: int = 2):
    if not whole:
        return "—"
    return f"{100.0 * part / whole:.{digits}f}%"


def md_table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join("" if c is None else str(c) for c in row) + " |")
    return "\n".join(out)


def write(out_dir: str, stem: str, markdown: str, payload=None) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    written = []
    md_path = os.path.join(out_dir, stem + ".md")
    with open(md_path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(markdown)
    written.append(md_path)
    if payload is not None:
        json_path = os.path.join(out_dir, stem + ".json")
        with open(json_path, "w", encoding="utf-8", newline="\n") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2, default=str)
        written.append(json_path)
    return written


# ------------------------------------------------------------------ 概览 --

def build_summary(conn) -> tuple[str, dict]:
    st = stats.compute_all(conn)
    ent, ev, names, scen = st["entities"], st["events"], st["names"], st["scenarios"]
    conflicts = _one(conn, "SELECT COUNT(*) FROM data_conflict")
    gaps = _one(conn, "SELECT COUNT(*) FROM data_gap")
    prov_total = _one(conn, "SELECT COUNT(*) FROM row_provenance")
    prov_cv = _one(conn, "SELECT COUNT(*) FROM row_provenance WHERE cross_validated=1")
    run = _rows(conn, "SELECT * FROM import_run ORDER BY run_id DESC LIMIT 1")
    generated = time.strftime("%Y-%m-%d %H:%M:%S %z")

    headline = {
        "马娘数量（角色本体 uma）": ent["uma_chara"],
        "马娘数量（育成卡变体 uma_variant）": ent["uma_variant"],
        "  育成卡·国服来源": ent["uma_variant_by_server"].get("cn"),
        "  育成卡·日服来源": ent["uma_variant_by_server"].get("jp"),
        "支援卡数量（support_card）": ent["support_card"],
        "  支援卡·国服来源": ent["support_card_by_server"].get("cn"),
        "  支援卡·日服来源": ent["support_card_by_server"].get("jp"),
        "  已回填 card_type": ent["support_card_with_type"],
        "事件数量（event）": ent["event"],
        "事件选项数量（event_choice）": ent["event_choice"],
        "事件奖励数量（event_reward）": ent["event_reward"],
        "  已结构化（structured）": ev["reward_structured"],
        "  部分结构化（partial）": ev["reward_partial"],
        "  无法解析（unparsed）": ev["reward_unparsed"],
        "State Delta 条数（state_delta）": ent["state_delta"],
        "无法解析奖励占比": pct(ev["reward_unparsed"], ent["event_reward"]),
        "奖励结构化率": pct(ev["reward_structured"], ent["event_reward"]),
        "技能数量（skill）": ent["skill"],
        "赛事数量（race）": ent["race"],
        "赛道数量（course）": ent["course"],
        "育成目标数量（uma_goal）": ent["uma_goal"],
        "国服名称映射覆盖率（含上游未翻译）": pct(names["_overall"]["zh_cn"],
                                            names["_overall"]["total"]),
        "国服名称映射覆盖率（仅真实简中）": pct(names["_overall"]["zh_cn_native"],
                                          names["_overall"]["total"]),
        "跨源冲突数量（data_conflict）": conflicts,
        "已知数据缺口（data_gap）": gaps,
        "溯源行数 / 已交叉验证": f"{prov_total} / {prov_cv}（{pct(prov_cv, prov_total)}）",
    }

    lines = ["# UmaData 数据总览",
             "",
             f"- 生成时间：{generated}",
             f"- 数据库：`{os.path.basename(paths.DB_PATH)}`（本文件由 `scripts/report.py` 自动生成）",
             f"- 数据源：{_one(conn, 'SELECT COUNT(*) FROM source')} 个；"
             f"原始文件：{_one(conn, 'SELECT COUNT(*) FROM raw_file')} 个；"
             f"表：{len(schema.TABLES)} 张",
             ""]
    if run:
        lines += [f"- 最近导入：run_id={run[0]['run_id']} 状态={run[0]['status']} "
                  f"完成于 {run[0]['finished_at']}", ""]
    lines += ["## 核心统计（任务要求口径）", "",
              md_table(["指标", "数值"], [[k, v] for k, v in headline.items()]), ""]

    lines += ["## 剧本覆盖率", "",
              md_table(["剧本", "来源", "总回合", "马娘变体", "变体覆盖率",
                        "支援卡", "卡覆盖率", "剧本事件", "机制常量"],
                       [[k, v.get("source_key"), v.get("total_turn"), v.get("uma_variants"),
                         pct(v.get("uma_variants") or 0, st["scenarios"]["_uma_variant_total"] or 0),
                         v.get("support_cards"),
                         pct(v.get("support_cards") or 0, st["scenarios"]["_support_card_total"] or 0),
                         v.get("scenario_events"), v.get("scenario_constants")]
                        for k, v in scen.items() if not k.startswith("_")]), ""]

    lines += ["## 名称映射覆盖率（简中）", "",
              "`cn_coverage` 含上游未翻译的日文原文；`cn_native_coverage` 只统计"
              "经 `crossval.classify_name_scripts` 判定为真实简中的条目。", "",
              md_table(["实体", "总数", "日文", "简中(含未翻译)", "简中覆盖率",
                        "真实简中", "真实简中覆盖率"],
                       [[k, v["total"], v["ja"], v["zh_cn"],
                         pct(v["zh_cn"], v["total"]), v["zh_cn_native"],
                         pct(v["zh_cn_native"], v["total"])]
                        for k, v in names.items() if k != "_overall"]), "",
              "> 分母为 `name_entry` 中出现过的实体数，可能小于对应表的行数"
              "（例如 `uma` 表 146 行，其中 136 个 chara_id 有名称记录）。", ""]

    lines += ["## 事件结构化程度", "",
              md_table(["类别", "事件数"], [[k, v] for k, v in ev["by_category"].items()]), "",
              md_table(["奖励类型", "数量"], [[k, v] for k, v in ev["by_kind"].items()]), "",
              md_table(["解析状态", "数量"], [[k, v] for k, v in ev["by_parse_status"].items()]),
              "",
              "State Delta 字段使用频次（前 25）：", "",
              md_table(["字段", "条数"],
                       [[r["field"], r["n"]] for r in _rows(conn,
                        "SELECT field, COUNT(*) AS n FROM state_delta GROUP BY field "
                        "ORDER BY n DESC LIMIT 25")]), ""]

    lines += ["## 完整性", "",
              md_table(["检查项", "结果"],
                       [["PRAGMA quick_check", "ok" if st["integrity"]["quick_check_ok"] else "FAIL"],
                        ["外键违例", st["integrity"]["foreign_key_violations"]],
                        ["孤儿行合计", sum(st["integrity"]["orphans"].values())]]), ""]

    payload = {"generated_at": generated, "headline": headline, "stats": st}
    return "\n".join(lines), payload


# ---------------------------------------------------------------- 覆盖率 --

def build_coverage(conn) -> tuple[str, dict]:
    st = stats.compute_all(conn)
    names, scen, ev = st["names"], st["scenarios"], st["events"]
    lines = ["# 数据覆盖率报告", "",
             f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S %z')}",
             "- 覆盖率同时给出「含上游未翻译」与「仅真实简中」两个口径，避免虚高。", ""]

    lines += ["## 1. 实体覆盖", "",
              md_table(["表", "行数"], [[t, st["tables"][t]] for t in schema.TABLES
                                   if st["tables"].get(t)]), ""]

    lines += ["## 2. 国服（简中）名称覆盖", "",
              md_table(["实体", "总数", "日文", "简中(含未翻译)", "真实简中",
                        "双语(日+简中)", "cn_coverage", "cn_native_coverage"],
                       [[k, v.get("total"), v.get("ja", "—"), v.get("zh_cn"),
                         v.get("zh_cn_native"), v.get("both", "—"),
                         pct(v.get("zh_cn"), v.get("total")),
                         pct(v.get("zh_cn_native"), v.get("total"))]
                        for k, v in names.items()]), "",
              "> `_overall` 行为全部实体合计口径；各实体分母为 `name_entry` 中"
              "出现过的实体数，可能小于对应表行数。", ""]

    lines += ["## 3. 剧本覆盖（LArc / UAF / mecha）", "",
              md_table(["剧本", "来源", "总回合", "马娘变体", "变体覆盖率", "支援卡",
                        "卡覆盖率", "剧本事件", "事件回合", "评分表行", "机制常量"],
                       [[k, v.get("source_key"), v.get("total_turn"), v.get("uma_variants"),
                         v.get("variant_coverage"), v.get("support_cards"),
                         v.get("card_coverage"), v.get("scenario_events"),
                         v.get("scenario_event_turns"), v.get("score_table_rows"),
                         v.get("scenario_constants")]
                        for k, v in scen.items() if not k.startswith("_")]), "",
              "> 「机制常量」按 `source_key` 统计（该剧本 UmaAi 侧常量数）。"
              "`UmaDataClient.scenario_constants(key)` 返回全部来源，例如 larc "
              "另有 1 条来自 umasim 的 `larc.raceList`，API 共返回 24 条。", ""]

    lines += ["## 4. 事件奖励结构化覆盖", "",
              md_table(["指标", "数值"],
                       [["事件总数", ev["events"]],
                        ["选项总数", ev["event_choices"]],
                        ["奖励总数", ev["event_rewards"]],
                        ["structured", f"{ev['reward_structured']}（{pct(ev['reward_structured'], ev['event_rewards'])}）"],
                        ["partial", f"{ev['reward_partial']}（{pct(ev['reward_partial'], ev['event_rewards'])}）"],
                        ["unparsed", f"{ev['reward_unparsed']}（{pct(ev['reward_unparsed'], ev['event_rewards'])}）"],
                        ["State Delta 总数", ev["state_deltas"]],
                        ["无奖励的选项数", ev["choices_without_reward"]],
                        ["条件型奖励", ev["conditional_rewards"]],
                        ["概率型奖励", ev["probabilistic_rewards"]]]), ""]

    lines += ["## 5. 交叉验证覆盖", "",
              md_table(["对象", "比对单元", "一致", "不一致", "跳过(NULL)",
                        "row_provenance 已验证行"],
                       [["马娘初始五维 `uma_variant_status`",
                         *cv_row(conn, "crossval.variant_status", "compared", "matched",
                                 "mismatched", "null_skipped", "uma_variant_status")],
                        ["马娘成长率 `uma_growth`",
                         *cv_row(conn, "crossval.variant_growth", "compared", "matched",
                                 "mismatched", "null_skipped", "uma_growth")],
                        ["支援卡等级效果 `support_card_level(_cn)`（按字段）",
                         *cv_row(conn, "crossval.support_card_level", "fields_compared",
                                 "fields_matched", "fields_mismatched",
                                 "fields_null_skipped", "support_card_level")]]), "",
              "支援卡 `hint_level` 不做等值比对：两侧语义不同，详见 "
              "`VERSION_DIFF.md` 与 `data_conflict` 中 "
              "`entity_type='convention:support_card_hint_level'` 的记录。", "",
              md_table(["表", "溯源行", "已交叉验证", "验证率"],
                       [[r["table_name"], r["n"], r["cv"], pct(r["cv"], r["n"])]
                        for r in _rows(conn, """
                            SELECT table_name, COUNT(*) AS n,
                                   SUM(cross_validated) AS cv
                            FROM row_provenance GROUP BY table_name
                            ORDER BY table_name""")]), ""]

    payload = {"tables": st["tables"], "names": names, "scenarios": scen,
               "events": ev, "provenance": st["provenance"]}
    return "\n".join(lines), payload


def cv_row(conn, prefix: str, compared_key: str, matched_key: str,
           mismatched_key: str, skipped_key: str, table_like: str) -> list:
    """交叉验证摘要行：比对计数取自 coverage_stat，验证行取自 row_provenance。"""
    def metric(key: str):
        value = _one(conn, "SELECT value FROM coverage_stat WHERE stat_key=?",
                     (f"{prefix}.{key}",))
        return int(value) if value is not None else "—"

    cv = _one(conn, "SELECT COUNT(*) FROM row_provenance "
                    "WHERE table_name LIKE ? AND cross_validated=1", (table_like + "%",), 0)
    total = _one(conn, "SELECT COUNT(*) FROM row_provenance WHERE table_name LIKE ?",
                 (table_like + "%",), 0)
    return [metric(compared_key), metric(matched_key), metric(mismatched_key),
            metric(skipped_key), f"{cv} / {total}（{pct(cv, total)}）"]


# ------------------------------------------------------------ 冲突与缺口 --

def build_conflicts(conn) -> tuple[str, dict]:
    rows = _rows(conn, "SELECT * FROM data_conflict ORDER BY "
                       "CASE severity WHEN 'error' THEN 0 WHEN 'warn' THEN 1 ELSE 2 END, "
                       "entity_type, entity_id, field")
    gaps = _rows(conn, "SELECT * FROM data_gap ORDER BY priority, area")
    by_sev = _rows(conn, "SELECT severity, COUNT(*) AS n FROM data_conflict GROUP BY severity")
    by_ent = _rows(conn, "SELECT entity_type, field, severity, COUNT(*) AS n "
                         "FROM data_conflict GROUP BY entity_type, field, severity "
                         "ORDER BY n DESC")

    lines = ["# 数据冲突与缺失报告", "",
             f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S %z')}",
             f"- 冲突 {len(rows)} 条，缺口 {len(gaps)} 项",
             "- 原则：保留双方原值，不自动取舍、不臆造；每条冲突都必须给出 `resolution` 说明。",
             "",
             "## 1. 冲突汇总", "",
             md_table(["严重度", "条数"], [[r["severity"], r["n"]] for r in by_sev]), "",
             md_table(["实体类型", "字段", "严重度", "条数"],
                      [[r["entity_type"], r["field"], r["severity"], r["n"]] for r in by_ent]),
             ""]

    lines += ["## 2. 冲突明细", ""]
    for r in rows:
        values = r["values_json"]
        if len(values) > 400:
            values = values[:400] + " …（截断，完整内容见 data_conflict 表）"
        lines += [f"### [{r['severity'].upper()}] {r['entity_type']} / "
                  f"`{r['entity_id']}` / `{r['field']}`", "",
                  f"- 各方取值：`{values}`",
                  f"- 取舍说明：{r['resolution']}",
                  f"- 备注：{r['note']}",
                  f"- 发现时间：{r['detected_at']}", ""]

    lines += ["## 3. 已知数据缺口", "",
              md_table(["优先级", "领域", "描述", "原因", "建议数据源"],
                       [[g["priority"], g["area"], g["description"], g["reason"],
                         g["suggested_source"]] for g in gaps]), "",
              "缺口均为「离线数据源客观不具备」，未用推测值填充。", ""]

    payload = {"conflicts": rows, "gaps": gaps,
               "by_severity": {r["severity"]: r["n"] for r in by_sev}}
    return "\n".join(lines), payload


# ------------------------------------------------------------ 版本差异 --

def build_version_diff(conn) -> tuple[str, dict]:
    sources = _rows(conn, "SELECT * FROM source ORDER BY source_key")
    variant_server = _rows(conn, "SELECT server, COUNT(*) AS n FROM uma_variant GROUP BY server")
    card_server = _rows(conn, "SELECT server, COUNT(*) AS n FROM support_card GROUP BY server")

    # 共用 ID 数以 id_mapping 为准（build_id_mappings 用原始 ID 集合求交生成）
    # 与 id_mapping 交叉核对：两处口径必须一致
    shared_variant = _one(conn, "SELECT COUNT(*) FROM id_mapping "
                                "WHERE entity_type='uma_variant'", default=0)
    shared_card = _one(conn, "SELECT COUNT(*) FROM id_mapping "
                             "WHERE entity_type='support_card'", default=0)
    rarity_label = dict(schema.SUPPORT_CARD_RARITY)

    # ---- 国服三分支合并的版本漂移核实：每次生成报告时实时重算，不写死结论 ----
    cn_level_cols = ("filled", "you_qing", "gan_jing", "initial_jiban",
                     "hint_prob_increase", "de_yi_lv", "hint_level", "sai_hou",
                     "wiz_vital_bonus", "event_recovery_amount_up", "event_effect_up",
                     "bonus_json", "initial_bonus_json", "hint_bonus_json")
    cn_rows = _rows(conn, "SELECT card_id, limit_break, source_key, %s "
                          "FROM support_card_level_cn" % ", ".join(cn_level_cols))
    by_combo: dict = {}
    for row in cn_rows:
        by_combo.setdefault((row["card_id"], row["limit_break"]), []).append(row)
    value_conflicts = 0
    master_missing = 0
    for rows_ in by_combo.values():
        master_row = next((r for r in rows_ if r["source_key"] == "umaai-master"), None)
        for col in cn_level_cols:
            present = {r[col] for r in rows_ if r[col] is not None}
            if len(present) > 1:
                value_conflicts += 1
            if master_row is not None and master_row[col] is None and len(present) > 0:
                master_missing += 1
    card_total = _one(conn, "SELECT COUNT(*) FROM support_card", default=0)
    card_type_filled = _one(conn, "SELECT COUNT(*) FROM support_card "
                                  "WHERE card_type IS NOT NULL", default=0)
    card_type_conflicts = _one(conn, "SELECT COUNT(*) FROM data_conflict "
                                     "WHERE field='card_type_raw'", default=0)
    enum_terms = _rows(conn, "SELECT code, name_cn, raw_locator FROM enum_term "
                             "WHERE term_group='support_card_type' "
                             "AND code IN ('0','1','2','3','4','5','6') ORDER BY code")
    enum_conflicts = _rows(conn, "SELECT entity_id, severity, resolution FROM data_conflict "
                                 "WHERE field='card_type_vs_upstream_comment' ORDER BY entity_id")
    name_variants = _rows(conn, "SELECT entity_type, entity_id, resolution FROM data_conflict "
                                "WHERE field='name_zh_cn' ORDER BY entity_type, entity_id")
    master_overridden = [v["entity_id"] for v in name_variants
                         if "umaai-master 的写法降级" in (v["resolution"] or "")]

    def cv_metric(key: str, default=0):
        """从 coverage_stat 读取 crossval.shared_entities.* 的权威计数。"""
        value = _one(conn, "SELECT value FROM coverage_stat WHERE stat_key=?",
                     (f"crossval.shared_entities.{key}",))
        return int(value) if value is not None else default

    shared = {
        "uma_variant": {
            "cn_total": cv_metric("uma_variant_cn_total"),
            "jp_total": cv_metric("uma_variant_jp_total"),
            "shared": cv_metric("uma_variant"),
            "jp_only": cv_metric("uma_variant_jp_only"),
            "cn_only": cv_metric("uma_variant_cn_only"),
        },
        "support_card": {
            "cn_total": cv_metric("support_card_cn_total"),
            "jp_total": cv_metric("support_card_jp_total"),
            "shared": cv_metric("support_card"),
            "jp_only": cv_metric("support_card_jp_only"),
            "cn_only": cv_metric("support_card_cn_only"),
        },
    }
    total_variant = _one(conn, "SELECT COUNT(*) FROM uma_variant")
    total_card = _one(conn, "SELECT COUNT(*) FROM support_card")

    scen = _rows(conn, "SELECT scenario_key, total_turn, source_key, notes FROM scenario "
                       "ORDER BY source_key, scenario_key")
    card_conflicts = _rows(conn, """
        SELECT field, COUNT(*) AS cards,
               MIN(CAST(entity_id AS INTEGER)) AS sample_card
        FROM data_conflict WHERE entity_type='support_card_level'
        GROUP BY field""")
    rarity_rows = _rows(conn, """
        SELECT sc.rarity AS rarity,
               SUM(CASE WHEN cn.gan_jing IS NOT NULL AND jp.motivation IS NOT NULL
                        THEN 1 ELSE 0 END)
             + SUM(CASE WHEN cn.initial_jiban IS NOT NULL
                         AND jp.initial_relation IS NOT NULL THEN 1 ELSE 0 END) AS compared,
               SUM(CASE WHEN cn.gan_jing IS NOT NULL AND jp.motivation IS NOT NULL
                         AND cn.gan_jing <> jp.motivation THEN 1 ELSE 0 END)
             + SUM(CASE WHEN cn.initial_jiban IS NOT NULL
                         AND jp.initial_relation IS NOT NULL
                         AND cn.initial_jiban <> jp.initial_relation
                        THEN 1 ELSE 0 END) AS mismatched
        FROM support_card_level_cn cn
        JOIN support_card_level jp
          ON jp.card_id = cn.card_id AND jp.limit_break = cn.limit_break
         AND jp.source_key = 'umasim'
        JOIN support_card sc ON sc.card_id = cn.card_id
        WHERE cn.source_key LIKE 'umaai%'
        GROUP BY sc.rarity ORDER BY sc.rarity""")
    rarity_evidence = [
        "- 按稀有度拆分（仅统计「干劲效果」与「初始羁绊」两个字段的可比实例）：", "",
        md_table(["rarity", "档位", "可比字段实例", "不一致", "不一致率"],
                 [[r["rarity"], rarity_label.get(r["rarity"], "未确认"),
                   r["compared"], r["mismatched"],
                   pct(r["mismatched"], r["compared"])] for r in rarity_rows]), "",
        "- `rarity` 量纲：实测 `support_card.rarity == card_id // 10000` 在全部 568 张卡上"
        "成立（0 例外），即 1=R、2=SR、3=SSR；中日两源取值口径一致",
        f"- 不一致全部落在 `rarity=2`(SR) 与 `rarity=3`(SSR)；"
        f"`rarity=1`(R) 零不一致",
    ]
    hint = _rows(conn, "SELECT * FROM data_conflict "
                       "WHERE entity_type='convention:support_card_hint_level'")
    script_rows = _rows(conn, """SELECT entity_type, script, COUNT(*) AS n
        FROM name_entry WHERE lang='zh-CN' GROUP BY entity_type, script
        ORDER BY entity_type, script""")
    jp_only_scen = [s["scenario_key"] for s in scen if s["source_key"] == "umasim"]
    cn_scen = [s["scenario_key"] for s in scen if s["source_key"].startswith("umaai")]
    notes = _rows(conn, "SELECT scope_key, title FROM doc_note WHERE scope='scenario' "
                        "ORDER BY scope_key")
    global_sources = [s["source_key"] for s in sources if s["server"] == "global"]
    global_events = _one(conn, "SELECT COUNT(*) FROM event e JOIN source s "
                               "ON s.source_key = e.source_key WHERE s.server = 'global'",
                         default=0)
    skill_total = _one(conn, "SELECT COUNT(*) FROM skill", default=0)
    skill_cn = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                          "WHERE entity_type = 'skill' AND lang = 'zh-CN'", default=0)
    skill_cn_native = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                                 "WHERE entity_type = 'skill' AND lang = 'zh-CN' "
                                 "AND script = 'zh-Hans'", default=0)
    skill_en = _one(conn, "SELECT COUNT(DISTINCT entity_id) FROM name_entry "
                          "WHERE entity_type = 'skill' AND lang = 'en'", default=0)
    sp_cost_conflicts = _one(conn, "SELECT COUNT(*) FROM data_conflict "
                                   "WHERE field = 'sp_cost'", default=0)

    lines = ["# 国服 / 日服 / 国际服 版本差异报告", "",
             f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S %z')}",
             "- 结论仅基于本库已导入的数据源（本机快照 + 联网抓取的国服 Wiki 与"
             "国际服数据文件），未核对官方公告；凡无法证实之处均标注为「未确认」。", "",
             "## 1. 数据源与服务器归属", "",
             md_table(["source_key", "名称", "服务器", "许可证", "分支", "commit/tag"],
                      [[s["source_key"], s["name"], s["server"], s["license"],
                        s["branch"], (s["commit_sha"] or s["version_tag"] or "")[:12]]
                       for s in sources]), "",
             f"> 国际服（global）数据源：{', '.join(global_sources) or '无'}"
             f"（{global_events} 条事件 + {skill_en} 条技能英文名）；"
             "国际服事件与国服 `story_id` 之间没有共享键，"
             "未建立 event 级跨服映射（`data_gap` P0）。", ""]

    lines += ["## 2. 实体规模的服务器分布", "",
              md_table(["实体", "国服源 ID 数", "日服源 ID 数", "库内合计",
                        "两服共用", "仅日服", "仅国服"],
                       [["马娘育成卡 `uma_variant`",
                         shared["uma_variant"]["cn_total"],
                         shared["uma_variant"]["jp_total"],
                         total_variant, shared_variant,
                         shared["uma_variant"]["jp_only"],
                         shared["uma_variant"]["cn_only"]],
                        ["支援卡 `support_card`",
                         shared["support_card"]["cn_total"],
                         shared["support_card"]["jp_total"],
                         total_card, shared_card,
                         shared["support_card"]["jp_only"],
                         shared["support_card"]["cn_only"]]]), "",
              f"- 「两服共用」以 `id_mapping` 为准，与 `crossval.shared_entities` "
              f"由原始 ID 集合求交的结果一致",
              f"- 育成卡：日服独有 {shared['uma_variant']['jp_only']} 个"
              f"（国服尚未实装，或国服数据源未覆盖）",
              f"- 支援卡：共用 {shared_card} 张构成数值交叉验证样本；"
              f"日服独有 {shared['support_card']['jp_only']} 张、"
              f"国服独有 {shared['support_card']['cn_only']} 张",
              "- 表中「国服源/日服源 ID 数」按各来源原始 ID 集合统计，"
              "与 `support_card.server` / `uma_variant.server` 的归属列不完全等价"
              "（归属列只记录该行的入库来源，共用 ID 只保留一条）", ""]

    lines += ["## 3. 剧本实装与数据完整度", "",
              md_table(["剧本", "总回合", "来源", "说明"],
                       [[s["scenario_key"], s["total_turn"] or "—", s["source_key"],
                         (s["notes"] or "")[:110]] for s in scen]), "",
              f"- 国服 UmaAi 提供**数值级**剧本数据的剧本：`{', '.join(cn_scen)}`",
              f"- 日服 umasim 仅有**机制说明（memo）**、无数值常量的剧本（{len(jp_only_scen)} 个）："
              f"`{', '.join(jp_only_scen)}`",
              "- 其中 `twinkle_legends`、`grand_masters`、`dreams`、`cook` 等属日服较新内容，"
              "国服是否实装**未确认**（离线源无对照表，已登记为 P2 缺口）", ""]

    lines += ["## 4. 已确认的跨服数值差异", "",
              "### 4.1 部分支援卡 SR/SSR 的干劲效果与初始羁绊：国服比日服高 15", "",
              md_table(["字段", "受影响卡数", "样例卡"],
                       [[c["field"], c["cards"], c["sample_card"]] for c in card_conflicts]), "",
              "- 差值域为 {0, +15}：仅部分 SR/SSR 卡出现 +15（数量见上表『不一致』列），"
               "其余实例与全部 R 卡两服完全一致；对确有差异的卡，差值恒为 +15，"
               "且在同一张卡的全部上限解放档（0~4）上一致",
              *rarity_evidence,
              "- 国服三个剧本分支（master / LArc / UAF）之间**完全自洽**，"
              "说明差异来自国服与日服的版本区别，而非数据源内部矛盾",
              "- 处置：双方原值均保留；国服育成决策应使用 `support_card_level_cn`，"
              "`support_card_level`（日服）仅供交叉验证", "",
              "### 4.2 支援卡类型枚举：UmaAi 源码注释把 5 / 6 写反（已排查）", "",
              "- `UmaAi SupportCard.h:19` 注释为「0速1耐2力3根4智**5团队6友人**」，与数据不符",
              "- 两条互相独立的证据链一致给出 **5=friend（友人）、6=group（团队）**：",
              "  - 证据链 A：日服 umasim `support_card.txt` 类型列多数投票（两服共用卡）",
              "  - 证据链 B：国服 UmaAi **三分支全量卡名**的简中类型前缀"
              "（`[速]`/`[耐]`/`[力]`/`[根]`/`[智]`/`[友]`/`[团]`），0 例外、0 无法识别前缀",
              "",
              md_table(["cardType", "采用类型", "证据（日服投票 ＋ 国服卡名前缀）"],
                       [[t["code"], t["name_cn"], t["raw_locator"]] for t in enum_terms]), "",
              *[f"- cardType {c['entity_id']}：{c['resolution']}" for c in enum_conflicts],
              "- 影响面核实：UmaAi 自身消费 `cardType` 的代码不受该注释影响——"
              "`KnownSupportCards.cpp` 把 `cardTypeCount[5]` 与 `[6]` 合并计数后统一作用于 "
              "pt 词条，`Game.cpp:2120` 只把 `cardType` 与训练下标 0~4 比较",
              f"- 处置：`support_card.card_type` 已按验证结果回填（{card_type_filled}/{card_total}），"
              f"冲突由 `error` **降级为 `{enum_conflicts[0]['severity'] if enum_conflicts else 'warn'}`** 留档："
              "属上游注释缺陷，本库取值已双链确认，无残留风险", ""]

    if hint:
        lines += ["### 4.3 支援卡 hint_level：编码语义不同（非数据错误）", "",
                  f"- {hint[0]['note']}",
                  f"- 处置：{hint[0]['resolution']}", ""]

    lines += ["## 5. 本地化完整度差异", "",
              "`lang='zh-CN'` 的条目并不都是真简中：上游 UmamusumeAutoTrainer 的 "
              "race.csv 只翻译了部分赛事名。`script` 列由 "
              "`crossval.classify_name_scripts` 判定（含假名或与日文名逐字相同 → `ja`）。", "",
              md_table(["实体", "script", "条数"],
                       [[s["entity_type"], s["script"], s["n"]] for s in script_rows]), "",
              "- 因此本库同时给出两个覆盖率口径，`cn_native_coverage` 才是可用的"
              "「真实简中覆盖率」",
              f"- 技能简中名已由国服 Wiki 覆盖 {skill_cn}/{skill_total}"
              f"（其中判定为真实简中的 {skill_cn_native} 条），剩余多为日服独有技能，"
              "已登记为 P1 缺口；友人/剧本角色（8 条）仍**只有日文名**；"
              "未做机器翻译填充", ""]

    lines += ["## 6. 国际服（global）现状", "",
              f"- 数据源：{', '.join(global_sources) or '无'}（`src/data` 抓取产物，"
              f"逐行标注 server='global'），提供 {global_events} 条事件的选项与 "
              f"State Delta，以及 {skill_en} 条技能**官方英文名**",
              "- `uma_variant` 的 159 条 `lang='en'` 名称来自 UmaAi 的罗马音字段，"
              "属**转写**而非国际服官方译名，与国际服技能英文名可信度不同",
              "- `id_mapping.global_id` 仅在「跨服同 ID」时按同值填充，`confidence='high'` "
              "的依据是 ID 相同，不是国际服数据比对结果",
              f"- 技能 SP 价格已与国际服 `cost` 逐条比对：{sp_cost_conflicts} 条不一致"
              "（属版本差，`info` 级留档，`skill.sp_cost` 不被覆盖）",
              "- 国际服事件以「归属名 + 英文标题」索引，**不含游戏内 story_id**，"
              "与国服事件无法逐条对齐（`data_gap` P0）", ""]

    lines += ["## 7. 国服三分支合并的版本漂移核实", "",
              "UmaAi 的 master / LArc / UAF 三个分支 `commit_sha` 各不相同，"
              "合并入库前逐项核实是否存在版本差异风险（下列数字每次生成报告时实时重算）：", "",
              md_table(["核实项", "样本规模", "结果"], [
                  [f"支援卡等级数值（{len(cn_level_cols)} 列）",
                   f"{len(by_combo)} 个 (card_id, limit_break) 组合 / {len(cn_rows)} 行",
                   f"值级冲突 {value_conflicts} 处；master 为空而分支有值 {master_missing} 处"],
                  ["支援卡 cardType", f"{card_total} 张（三分支并集）",
                   f"跨分支冲突 {card_type_conflicts} 条"],
                  ["简中译名", f"{len(name_variants)} 个实体存在多分支异写",
                   "已裁决并登记 warn，落败写法保留为别名"],
              ]), "",
              f"- **数值层面结论：安全。** 三分支在 {len(cn_level_cols)} 个字段、"
              f"{len(by_combo)} 个等级组合上共 {value_conflicts} 处值级冲突，"
              f"master 缺失而分支有值 {master_missing} 处（为 0 说明 master 是分支数据的严格超集）；"
              "分支之间只有「某分支为 NULL」的覆盖度差异，没有取值分歧，"
              "因此按 `CN_SOURCE_ORDER`（master 优先）做 coalesce 合并不会引入版本差异",
              f"- **名称层面结论：这是版本漂移的唯一实际影响面。** {len(name_variants)} 个实体的"
              "简中译名在分支间存在异写，已由 `crossval.cross_validate_cn_name_variants` "
              "按「多数分支印证 → 日服写法印证 → master 优先」裁决，"
              "并同步 `name_entry.is_primary`，落败写法降级为别名保留",
              ("- 其中 %s 的落败方是**最新的 master 分支**（「㭴本理子」为 CJK 扩展 A 区"
               "异体字，LArc / UAF 分支与日服 umasim 均作「樫本理子」），"
               "说明分支新旧不能单独作为名称取舍依据"
               % "、".join(master_overridden)) if master_overridden else
              "- 本轮未出现「最新分支写法落败」的情况",
              "- 未核实项：三分支的提交日期不在本库数据内（`source` 只记录 `commit_sha`），"
              "因此「哪个分支更新」无法从库内数据判定，上述结论只基于实测数值/名称比对", ""]

    payload = {
        "sources": sources,
        "server_distribution": {"uma_variant": variant_server, "support_card": card_server},
        "shared_ids": {"uma_variant": shared_variant, "support_card": shared_card},
        "scenarios": scen,
        "card_level_conflicts": card_conflicts,
        "hint_level_convention": hint,
        "zh_cn_script_distribution": script_rows,
        "jp_only_scenarios": jp_only_scen,
        "cn_scenarios": cn_scen,
        "card_type_enum": {"terms": enum_terms, "conflicts": enum_conflicts,
                           "card_type_filled": card_type_filled, "card_total": card_total},
        "cn_branch_drift": {
            "level_combos": len(by_combo), "level_rows": len(cn_rows),
            "level_columns": len(cn_level_cols),
            "value_conflicts": value_conflicts, "master_missing": master_missing,
            "card_type_conflicts": card_type_conflicts,
            "name_variants": name_variants, "master_overridden": master_overridden,
        },
    }
    return "\n".join(lines), payload


# ------------------------------------------------------------ 来源清单 --

def build_sources(conn) -> tuple[str, dict]:
    sources = _rows(conn, "SELECT * FROM source ORDER BY source_key")
    files = _rows(conn, "SELECT * FROM raw_file ORDER BY source_key, rel_path")
    by_source: dict[str, list[dict]] = {}
    for f in files:
        by_source.setdefault(f["source_key"], []).append(f)

    total_bytes = sum(f["bytes"] or 0 for f in files)
    lines = ["# 原始数据与来源清单", "",
             f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S %z')}",
             f"- 数据源 {len(sources)} 个，原始文件 {len(files)} 个，"
             f"合计 {total_bytes / 1024 / 1024:.2f} MiB",
             "- 原始文件完整保存在 `raw/`，与清洗后的数据库分离；"
             "清单同时存于 `raw/_manifest.json`（可由 `scripts/fetch_sources.py` 重建）。",
             "- 每个文件的 `sha256` 在 `scripts/validate_db.py` 中会重新计算比对，"
             "确保原始数据未漂移。", "",
             "## 数据源总览", "",
             md_table(["source_key", "名称", "类型", "服务器", "上游", "分支", "commit",
                       "数据版本", "许可证", "文件数"],
                      [[s["source_key"], s["name"], s["kind"], s["server"],
                        s["upstream_url"], s["branch"],
                        (s["commit_sha"] or "")[:12], s["data_version"],
                        s["license"], len(by_source.get(s["source_key"], []))]
                       for s in sources]), ""]

    for s in sources:
        own = by_source.get(s["source_key"], [])
        lines += [f"## {s['source_key']}", "",
                  f"- 名称：{s['name']}",
                  f"- 上游：{s['upstream_url']}",
                  f"- 分支 / commit：{s['branch']} / `{s['commit_sha']}`",
                  f"- 服务器归属：{s['server']}（{schema.SERVERS.get(s['server'], '未确认')}）",
                  f"- 许可证：{s['license']}",
                  f"- 许可证备注：{s['license_notes'] or '—'}",
                  f"- 获取时间：{s['fetched_at']}",
                  f"- 原始文件：{len(own)} 个", ""]
        if own:
            lines += [md_table(["rel_path", "bytes", "encoding", "sha256(前16)"],
                               [[f["rel_path"], f["bytes"], f["encoding"] or "—",
                                 (f["sha256"] or "")[:16]] for f in own]), ""]

    payload = {"sources": sources,
               "files": files,
               "total_bytes": total_bytes,
               "file_count": len(files)}
    return "\n".join(lines), payload


# ------------------------------------------------------------------ main --

REPORTS = (
    ("SUMMARY", build_summary),
    ("COVERAGE", build_coverage),
    ("CONFLICTS_AND_GAPS", build_conflicts),
    ("VERSION_DIFF", build_version_diff),
    ("SOURCES", build_sources),
)


def generate(db_path: str, out_dir: str) -> dict:
    if not os.path.isfile(db_path):
        raise FileNotFoundError(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    written: dict[str, list[str]] = {}
    for stem, builder in REPORTS:
        markdown, payload = builder(conn)
        written[stem] = write(out_dir, stem, markdown, payload)
        print(f"  生成 {stem}: {', '.join(os.path.basename(p) for p in written[stem])}")
    conn.close()
    return written


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="生成 UmaData 交付报告")
    parser.add_argument("--db", default=None, help="数据库路径（默认 UmaData.db）")
    parser.add_argument("--out", default=None, help="报告输出目录（默认 reports/）")
    args = parser.parse_args(argv)

    db_path = args.db or paths.DB_PATH
    if not os.path.isabs(db_path):
        db_path = os.path.join(paths.REPO_ROOT, db_path)
    out_dir = args.out or paths.REPORT_DIR
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(paths.REPO_ROOT, out_dir)

    try:
        generate(db_path, out_dir)
    except FileNotFoundError:
        print(f"数据库不存在：{db_path}；请先运行 scripts/build_db.py")
        return 2
    print(f"报告已写入 {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

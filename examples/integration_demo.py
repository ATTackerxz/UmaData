"""UmaData 接入示例：UmaEngine 侧只读消费 UmaData.db 的典型用法。

运行（建议先设置 PYTHONIOENCODING=utf-8，否则中文输出可能乱码）：

    python examples/integration_demo.py

脚本全程只读，不修改数据库，也不依赖任何第三方包。
配套说明见 docs/INTEGRATION.md。
"""
from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from umadata.query import UmaDataClient  # noqa: E402

SAMPLE_EVENT_UID = "umasim-friend_outing:都留岐涼花:1"


def section(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def show_summary(cl: UmaDataClient) -> None:
    section("1. 规模概览（cl.summary()）")
    summary = cl.summary()
    entities = summary["entities"]
    for key in ("uma_chara", "uma_variant", "support_card", "skill", "race",
                "uma_goal", "event", "event_choice", "event_reward", "state_delta"):
        print(f"  {key:<16} {int(entities[key])}")
    events = summary["events"]
    print(f"  奖励结构化率      {events['structured_ratio']:.2%}"
          f"（structured {int(events['reward_structured'])} / "
          f"partial {int(events['reward_partial'])} / "
          f"unparsed {int(events['reward_unparsed'])}）")
    print(f"  简中名称覆盖率    含未翻译 {summary['names']['_overall']['cn_coverage']:.2%}"
          f" / 仅真实简中 {summary['names']['_overall']['cn_native_coverage']:.2%}")
    run = cl.import_runs()[-1]
    print(f"  数据版本          run_id={run['run_id']} status={run['status']} "
          f"finished_at={run['finished_at']}")


def show_event_deltas(cl: UmaDataClient) -> None:
    section(f"2. 事件展平为 State Delta（{SAMPLE_EVENT_UID}）")
    event = cl.get_event(SAMPLE_EVENT_UID)
    if event is None:
        print("  示例事件不存在，跳过")
        return
    print(f"  标题：{event['title']}")
    print(f"  类别：{event['category']}  归属：{event['owner_type']}={event['owner_id']}"
          f"  剧本：{event['scenario_key']}")
    print(f"  事件链：{event['chain_uid']}#{event['chain_index']}")
    print("  --- deltas ---")
    for delta in cl.event_deltas(SAMPLE_EVENT_UID):
        print(f"  选项{delta['choice_index']} [{delta['reward_kind']}/{delta['parse_status']}] "
              f"{delta['field']} {delta['op']} {delta['value_num']} "
              f"target={delta['target']} p={delta['combined_probability']}")
    print("  提示：probability 为 NULL 表示上游未给出概率，不等于必然发生；")
    print("        combined_probability 在两侧均缺失时约定填 1.0，不能据此判定确定性。")


def show_relation_lookup(cl: UmaDataClient) -> None:
    section("3. relation.target 名称反查 card_id")
    targets = [row["target"] for row in cl._all(
        "SELECT DISTINCT target FROM state_delta "
        "WHERE field='relation' AND target IS NOT NULL ORDER BY target")]
    hit, dynamic, english = [], [], []
    for target in targets:
        row = cl._one("SELECT entity_type, entity_id FROM name_entry "
                      "WHERE name=? OR name_short=? LIMIT 1", (target, target))
        if row and row["entity_type"] == "support_card":
            hit.append((target, row["entity_id"]))
        elif target.isascii():
            english.append(target)
        else:
            dynamic.append(target)
    for target, card_id in hit[:5]:
        print(f"  OK   {target} -> card_id={card_id}")
    for target in dynamic:
        print(f"  MISS {target} -> 动态表达式，须在运行时按当前状态求值")
    for target in english[:5]:
        print(f"  MISS {target} -> 国际服英文名，改用 event.owner_id 取 chara_id")
    print(f"  合计 {len(targets)} 个：命中 support_card {len(hit)}，"
          f"动态表达式 {len(dynamic)}，国际服英文名 {len(english)}")
    print("  提示：国际服 state_delta.target 保留上游英文原文、未做名称替换，")
    print("        库内也没有对应的英文角色名，按名称反查必然 MISS；")
    print("        需要 ID 时读同事件的 owner_id（已解析为 chara_id）。")

def show_support_card(cl: UmaDataClient) -> None:
    section("4. 支援卡双侧等级效果（国服三分支合并 / 日服）")
    row = cl._one("""SELECT cn.card_id FROM support_card_level_cn cn
                     JOIN support_card_level jp
                       ON jp.card_id = cn.card_id AND jp.limit_break = cn.limit_break
                     WHERE cn.gan_jing IS NOT NULL AND jp.motivation IS NOT NULL
                       AND cn.gan_jing <> jp.motivation
                     GROUP BY cn.card_id ORDER BY cn.card_id LIMIT 1""")
    if row is None:
        row = cl._one("""SELECT cn.card_id FROM support_card_level_cn cn
                         JOIN support_card_level jp
                           ON jp.card_id = cn.card_id
                          AND jp.limit_break = cn.limit_break
                         GROUP BY cn.card_id ORDER BY cn.card_id LIMIT 1""")
    if row is None:
        print("  没有两侧都有的支援卡，跳过")
        return
    card_id = row["card_id"]
    card = cl.get_support_card(card_id, with_levels=False)
    print(f"  card_id={card_id}  type={card['card_type']}  rarity={card['rarity']}"
          f"  server={card['server']}")
    print(f"  名称：{card['names']['zh-CN']} / {card['names']['ja']}")
    levels = cl.level_effects(card_id)
    print(f"  上限解放档：{[item['limit_break'] for item in levels]}")
    for item in levels:
        cn, jp = item["cn"], item["jp"]
        if cn is None or jp is None:
            continue
        print(f"  --- limit_break={item['limit_break']} all_match={item['all_match']} ---")
        print(f"      cn 分支={cn['cn_sources']} 首选={cn['source_key']} "
              f"跨分支冲突={len(cn['cn_branch_conflicts'])}")
        print(f"      cn  友情={cn.get('you_qing')} 干劲={cn.get('gan_jing')} "
              f"初始羁绊={cn.get('initial_jiban')} 提示等级={cn.get('hint_level')} "
              f"得意率={cn.get('de_yi_lv')}")
        print(f"      jp  friend={jp.get('friend')} motivation={jp.get('motivation')} "
              f"initial_relation={jp.get('initial_relation')} "
              f"hint_level={jp.get('hint_level')} specialty_rate={jp.get('specialty_rate')}")
        for field, verdict in sorted(item["agreement"].items()):
            if not verdict["match"]:
                print(f"      差异 {field}: cn={verdict['cn']} jp={verdict['jp']}")
        for field, pair in sorted(item["semantic_diff"].items()):
            print(f"      语义差 {field}: cn={pair['cn']} jp={pair['jp']}（只并列，不判定）")
    print("  提示：hint_level 两侧编码语义不同（国服为绝对等级、日服为加成量），")
    print("        故不在 agreement 内；干劲/初始羁绊的 +15 是已知中日口径差。")



def show_scenario(cl: UmaDataClient) -> None:
    section("5. LArc 剧本常量与覆盖率")
    scenario = cl.get_scenario("larc")
    print(f"  total_turn={scenario['total_turn']}  常量={len(scenario['constants'])}  "
          f"剧本事件={len(scenario['events'])}")
    for const in scenario["constants"][:8]:
        value = const.get("value_json") or ""
        print(f"  - {const['name']:<44} kind={const.get('kind'):<7} {value[:34]}")
    coverage = cl.coverage()["scenarios"]
    for key in ("larc", "uaf", "mecha"):
        item = coverage.get(key)
        if not item:
            continue
        print(f"  {key:<6} 育成卡={int(item['uma_variants'])} 支援卡={int(item['support_cards'])} "
              f"回合覆盖率={item['turn_coverage']:.2%}")
    print("  提示：回合覆盖率低表示大量回合的剧本事件尚未结构化，查不到不等于无事件。")


def show_gaps(cl: UmaDataClient) -> None:
    section("6. 待补缺口与冲突（cl.gaps() / cl.conflicts()）")
    for gap in cl.gaps():
        print(f"  [{gap['priority']}] {gap['area']}：{gap['description']}")
    print("  --- 冲突按严重度 ---")
    for row in cl._all("SELECT severity, COUNT(*) AS n FROM data_conflict "
                       "GROUP BY severity ORDER BY severity"):
        print(f"  {row['severity']:<6} {row['n']}")
    print("  --- 无法结构化的奖励（前 5 条）---")
    for item in cl.unparsed_rewards(5):
        note = item["parse_note"] or ""
        raw = item["raw_text"] or "(上游未提供原文)"
        print(f"  {item['event_uid']} [{item['parse_status']}] {note} | {raw[:40]}")


def main() -> int:
    with UmaDataClient(read_only=True) as cl:
        print(f"数据库：{cl.db_path}")
        show_summary(cl)
        show_event_deltas(cl)
        show_relation_lookup(cl)
        show_support_card(cl)
        show_scenario(cl)
        show_gaps(cl)
    print("\n示例结束（全程只读）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
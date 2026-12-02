"""事件数据导入：解析 umasim 的 Kotlin 事件源码，产出结构化事件数据。

覆盖的数据来源（均为 umasim，AGPL-3.0-or-later，日服口径）：

- ``simulation2/OutingEvents.kt``
  友人/理事长角色的「训练后事件」「外出事件链」「新年事件」「最终事件」。
- ``scenario/larc/LArcScenarioEvents.kt``
  凯旋门（L'Arc）剧本按回合触发的固定事件。
- ``scenario/uaf/UafScenarioEvents.kt``
  UAF（U.A.F.  Ready GO!）剧本按回合触发的固定事件。
- ``scenario/legend/LegendScenarioEvents.kt``
  The Twinkle Legends 剧本事件（日服已实装、国服未实装，作为版本差异参照）。

解析策略
--------
上游没有机器可读的事件表，事件数值以 Kotlin 代码形式硬编码。本模块不实现完整的
Kotlin 语法分析，而是针对这些文件高度固定的书写风格做三层处理：

1. **文本层**：剥离注释（注释保留为事件标题/说明）、括号配平、顶层参数切分。
2. **条件层**：``decompose()`` 递归分解 ``when`` / ``if-else`` 结构，还原条件路径，
   并把 ``Random.nextDouble() < p`` 直接转换为概率。
3. **效果层**：``scan_calls()`` 识别已知效果调用（``applyFriendEvent`` / ``addStatus``
   / ``addRelation`` / ``addAptitudePt`` / ``updateLArcStatus`` 等），转换为
   ``state_delta`` 行。

任何无法识别的调用都会原样保存为 ``parse_status='unparsed'`` 的 ``event_reward``，
既不丢弃信息也不猜测数值。纯集合/选择器类调用（``filter`` / ``map`` / ``select`` 等）
列入 ``NOISE_CALLS`` 白名单忽略，该白名单在下方显式列出以便审计。
"""
from __future__ import annotations

import re

from .. import db
from .provenance import Ctx

SRC = "umasim"

REL_OUTING = ("umasim/core/src/commonMain/kotlin/io/github/mee1080/"
              "umasim/simulation2/OutingEvents.kt")
REL_SCENARIO_EVENTS = {
    "larc": ("umasim/core/src/commonMain/kotlin/io/github/mee1080/"
             "umasim/scenario/larc/LArcScenarioEvents.kt"),
    "uaf": ("umasim/core/src/commonMain/kotlin/io/github/mee1080/"
            "umasim/scenario/uaf/UafScenarioEvents.kt"),
    "legend": ("umasim/core/src/commonMain/kotlin/io/github/mee1080/"
               "umasim/scenario/legend/LegendScenarioEvents.kt"),
}

# Status 数据类的位置参数顺序，取自 data/Status.kt
STATUS_POSITIONAL_KT = ("speed", "stamina", "power", "guts", "wisdom",
                        "skillPt", "hp", "motivation", "maxHp")

# Kotlin Status 字段 -> state_delta.field
STATUS_FIELD = {
    "speed": "speed",
    "stamina": "stamina",
    "power": "power",
    "guts": "guts",
    "wisdom": "wisdom",
    "skillPt": "skill_pt",
    "hp": "hp",
    "motivation": "motivation",
    "maxHp": "max_hp",
    "fanCount": "fan_count",
    "skillHint": "skill_hint",
}

# LegendMember 枚举的 displayName，取自 scenario/legend/LegendStatus.kt
LEGEND_MEMBER_NAME = {
    "LegendMember.Blue": "セントライト",
    "LegendMember.Green": "スピードシンボリ",
    "LegendMember.Red": "ハイセイコー",
}

# LegendActionParam(legendMember, gauge)：第 2 个参数是该传说成员的计量表增加量，
# 语义见 LegendCalculator.applyScenarioActionParam()。
LEGEND_ACTION_PARAM_RE = re.compile(
    r"LegendActionParam\s*\(\s*(?:legendMember\s*=\s*)?([\w.]+)\s*,"
    r"\s*(?:gauge\s*=\s*)?(-?\d+)")

# addMaterials(CookMaterial.entries.associateWith { N })：每种食材各 +N。
COOK_ALL_MATERIALS_RE = re.compile(
    r"CookMaterial\.entries\.associateWith\s*\{\s*(-?\d+)\s*\}")

# selectRefreshTurn() 的随机结果，取自 OutingEvents.kt: randomSelect(3 to 45, ...)
REFRESH_TURN_WEIGHTS = ((3, 45), (4, 30), (5, 15), (6, 10))

# 纯集合操作/选择器调用，不产生游戏状态变化，显式忽略
NOISE_CALLS = frozenset({
    "filter", "filterNot", "map", "mapIf", "mapIndexed", "mapValues", "flatMap",
    "sortedBy", "sortedByDescending", "shuffled", "take", "takeWhile", "first",
    "firstOrNull", "minOf", "maxOf", "minBy", "maxBy", "sumOf", "sum", "count",
    "groupBy", "associateWith", "entries", "toMap", "toSet", "toList", "toIntArray",
    "toDoubleArray", "fold", "let", "also", "apply", "run", "applyIf", "applyIfNotNull",
    "select", "randomSelectResult", "randomOrNull", "random", "nextInt", "nextDouble",
    "contains", "values", "keys", "indices", "size", "isEmpty", "sumWith",
    "buildString", "append", "emptyMap", "emptyList", "Status", "Pair", "to",
    "rangeTo", "coerceAtLeast", "coerceAtMost", "applyAction", "randomSelectResult",
})

PAIRS = {"(": ")", "{": "}", "[": "]"}
CLOSERS = {")": "(", "}": "{", "]": "["}


# ---------------------------------------------------------------- 文本工具

def strip_comments(text: str) -> tuple[str, dict[int, list[str]]]:
    """把注释替换为等长空格（保留行号与列号），并返回 行号->注释文本 的映射。"""
    out: list[str] = []
    comments: dict[int, list[str]] = {}
    i = 0
    n = len(text)
    line = 0
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\" and i + 1 < n:
                nxt = text[i + 1]
                out.append(c)
                out.append(nxt)
                if nxt == "\n":
                    line += 1
                i += 2
                continue
            out.append(c)
            if c == '"':
                in_str = False
            elif c == "\n":
                line += 1
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            if j < 0:
                j = n
            body = text[i + 2:j].strip()
            if body:
                comments.setdefault(line, []).append(body)
            out.append(" " * (j - i))
            i = j
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            seg = text[i:j]
            body = " ".join(seg.strip("/* \n\t").split())
            if body:
                comments.setdefault(line, []).append(body)
            out.append("".join("\n" if ch == "\n" else " " for ch in seg))
            line += seg.count("\n")
            i = j
            continue
        out.append(c)
        if c == "\n":
            line += 1
        i += 1
    return "".join(out), comments


def find_matching(text: str, start: int) -> int:
    """``text[start]`` 为开括号，返回配对闭括号下标；找不到返回 -1。"""
    opener = text[start]
    closer = PAIRS[opener]
    depth = 0
    i = start
    n = len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
        elif c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _scan_depth(text: str, start: int = 0, end: int | None = None):
    """逐字符产出 (index, char, depth_before)，跳过字符串字面量。"""
    n = len(text) if end is None else min(end, len(text))
    depth = 0
    in_str = False
    i = start
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            i += 1
            continue
        yield i, c, depth
        if c in PAIRS:
            depth += 1
        elif c in CLOSERS:
            depth -= 1
        i += 1


def split_top_args(text: str) -> list[str]:
    """按顶层逗号切分参数列表。"""
    args: list[str] = []
    buf: list[str] = []
    depth = 0
    in_str = False
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if in_str:
            buf.append(c)
            if c == "\\" and i + 1 < n:
                buf.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            buf.append(c)
            i += 1
            continue
        if c in PAIRS:
            depth += 1
        elif c in CLOSERS:
            depth -= 1
        if c == "," and depth == 0:
            args.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        args.append(tail)
    return args


def find_top_keyword(text: str, keyword: str, start: int = 0) -> int:
    """在括号深度 0 处查找独立单词 ``keyword``，返回下标或 -1。"""
    pat = re.compile(r"\b" + re.escape(keyword) + r"\b")
    depth_positions = {}
    for idx, _ch, depth in _scan_depth(text, start):
        depth_positions[idx] = depth
    for m in pat.finditer(text, start):
        if depth_positions.get(m.start(), 1) == 0:
            return m.start()
    return -1


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos)


# ---------------------------------------------------------------- Status 解析

def _parse_map_of(expr: str) -> dict:
    """解析 ``mapOf("技能名" to 等级, ...)``。"""
    expr = expr.strip()
    m = re.match(r"^mapOf\s*\(", expr)
    if not m:
        return {"__expr__": expr}
    close = find_matching(expr, m.end() - 1)
    inner = expr[m.end():close] if close > 0 else expr[m.end():-1]
    out = {}
    for part in split_top_args(inner):
        if not part or part == "emptyMap()":
            continue
        pieces = re.split(r"\s+to\s+", part, maxsplit=1)
        if len(pieces) != 2:
            out[part] = {"__expr__": part}
            continue
        key = pieces[0].strip().strip('"')
        val = _parse_scalar(pieces[1].strip())
        out[key] = val
    return out


def _parse_scalar(expr: str):
    """把 Kotlin 标量表达式解析为 int/float，无法解析时返回结构化占位。"""
    v = expr.strip()
    if v.startswith("mapOf") or v == "emptyMap()":
        return _parse_map_of(v) if v.startswith("mapOf") else {}
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    if v == "true":
        return True
    if v == "false":
        return False
    m = re.fullmatch(r"if\s*\((.+?)\)\s*(-?\d+)\s+else\s+(-?\d+)", v, re.S)
    if m:
        return {"__cond__": (m.group(1).strip(), int(m.group(2)), int(m.group(3)))}
    if re.fullmatch(r"random\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", v):
        return {"__range__": v}
    return {"__expr__": v}


def _unwrap(expr: str) -> str:
    expr = expr.strip()
    while expr.startswith("(") and find_matching(expr, 0) == len(expr) - 1:
        expr = expr[1:-1].strip()
    return expr


def _take_block_or_expr(rest: str) -> tuple[str, str]:
    """从 ``rest`` 取出紧跟的 ``{...}`` 块或表达式，返回 (内容, 剩余文本)。"""
    rest = rest.lstrip()
    if rest.startswith("{"):
        close = find_matching(rest, 0)
        if close < 0:
            return rest[1:], ""
        return rest[1:close], rest[close + 1:]
    idx = find_top_keyword(rest, "else")
    if idx < 0:
        return rest, ""
    return rest[:idx], rest[idx:]


def _split_if_else(expr: str) -> list[tuple[str | None, str]]:
    """把 ``if (c) A else B`` 展开为 [(条件, 分支文本), ...]，else 分支条件取反。"""
    expr = expr.strip()
    m = re.match(r"^if\s*\(", expr)
    if not m:
        return [(None, expr)]
    op = expr.index("(", m.start())
    cp = find_matching(expr, op)
    if cp < 0:
        return [(None, expr)]
    cond = expr[op + 1:cp].strip()
    then_txt, tail = _take_block_or_expr(expr[cp + 1:])
    out = [(cond, then_txt)]
    tail = tail.strip()
    if tail.startswith("else"):
        else_src = tail[4:].strip()
        if else_src.startswith("if"):
            out.extend((f"!({cond}) && {c}" if c else f"!({cond})", t)
                       for c, t in _split_if_else(else_src))
        else:
            else_txt, _ = _take_block_or_expr(else_src)
            out.append((f"!({cond})", else_txt))
    return out


def parse_status_args(inner: str) -> dict:
    """解析 ``Status(...)`` 括号内的参数，返回 {delta字段: 值}。"""
    fields: dict = {}
    pos = 0
    for arg in split_top_args(inner):
        if not arg:
            continue
        m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+)$", arg, re.S)
        if m and m.group(1) in STATUS_FIELD:
            name = m.group(1)
            raw = m.group(2).strip()
        elif m and re.fullmatch(r"[A-Za-z_]\w*", m.group(1)):
            fields.setdefault("__unparsed__", []).append(arg)
            continue
        else:
            if pos >= len(STATUS_POSITIONAL_KT):
                fields.setdefault("__unparsed__", []).append(arg)
                continue
            name = STATUS_POSITIONAL_KT[pos]
            raw = arg
            pos += 1
        key = STATUS_FIELD[name]
        fields[key] = _parse_scalar(raw) if key != "skill_hint" else _parse_map_of(raw)
    return fields


def parse_status_expr(expr: str) -> list[tuple[str | None, dict]]:
    """解析可能带内联条件的 Status 表达式，返回 [(内联条件, 字段字典), ...]。"""
    expr = _unwrap(expr)
    if re.match(r"^if\s*\(", expr):
        out = []
        for cond, branch in _split_if_else(expr):
            for sub_cond, fields in parse_status_expr(branch):
                merged = " && ".join(x for x in (cond, sub_cond) if x)
                out.append((merged or None, fields))
        return out
    m = re.match(r"^Status\s*[\({]", expr)
    if m:
        open_at = m.end() - 1
        close = find_matching(expr, open_at)
        inner = expr[open_at + 1:close] if close > 0 else expr[open_at + 1:-1]
        return [(None, parse_status_args(inner))]
    if expr in ("this", "base", "state", "it", "null", ""):
        return [(None, {})]
    return [(None, {"__expr__": expr})]


# ---------------------------------------------------------------- 效果收集

class Collected:
    """一个条件路径下收集到的全部效果，稍后按 (cond, kind, prob) 分组为 event_reward。"""

    def __init__(self) -> None:
        self.deltas: list[dict] = []
        self.unparsed: list[dict] = []
        self.choices: list[dict] = []
        self.notes: list[str] = []
        self.structural: list[str] = []

    def add(self, field: str, mod: dict, op: str = "add", value_num=None,
            value_text: str | None = None, target: str | None = None,
            note: str | None = None) -> None:
        self.deltas.append({
            "field": field, "op": op, "value_num": value_num,
            "value_text": value_text, "target": target, "note": note,
            "cond": mod.get("cond"), "kind": mod.get("kind") or "deterministic",
            "prob": mod.get("prob"),
        })

    def add_unparsed(self, raw: str, mod: dict, note: str | None = None) -> None:
        self.unparsed.append({
            "raw": raw.strip(), "cond": mod.get("cond"),
            "kind": mod.get("kind") or "deterministic",
            "prob": mod.get("prob"), "note": note,
        })

    def note(self, text: str) -> None:
        if text and text not in self.notes:
            self.notes.append(text)

    def structural_note(self, text: str) -> None:
        """记录只构造剧本状态、不产生数值奖励的调用，不计入 unparsed 奖励。"""
        if text and text not in self.structural:
            self.structural.append(text)


def _m(mod: dict, cond: str | None = None, kind: str | None = None,
       prob: float | None = None) -> dict:
    """派生新的修饰符（条件合并、kind/prob 覆盖）。"""
    new_cond = mod.get("cond")
    if cond:
        new_cond = f"{new_cond} && {cond}" if new_cond else cond
    return {
        "cond": new_cond,
        "kind": kind or ("conditional" if cond and not prob else mod.get("kind")),
        "prob": prob if prob is not None else mod.get("prob"),
    }


def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _emit_value(col: Collected, field: str, value, mod: dict, target: str | None = None,
                note: str | None = None) -> None:
    """按标量解析结果写入 delta，区分确定值 / 内联条件 / 区间随机 / 未解析表达式。"""
    if isinstance(value, bool):
        col.add(field, mod, op="set", value_num=1 if value else 0, target=target, note=note)
        return
    if isinstance(value, (int, float)):
        col.add(field, mod, value_num=value, target=target, note=note)
        return
    if isinstance(value, dict):
        if "__cond__" in value:
            cond_text, then_v, else_v = value["__cond__"]
            for sub_cond, sub_val in ((cond_text, then_v), (f"!({cond_text})", else_v)):
                _emit_value(col, field, sub_val,
                            _m(mod, cond=sub_cond, kind="conditional"), target, note)
            return
        if "__range__" in value:
            m = re.fullmatch(r"random\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)", value["__range__"].strip())
            span = f"{m.group(1)}~{m.group(2)}" if m else value["__range__"]
            col.add(field, _m(mod, kind="random"), value_text=span, target=target,
                    note=(note + "；" if note else "") + "区间内均匀随机")
            return
        if "__expr__" in value:
            col.add(field, mod, op="unknown",
                    value_text=value["__expr__"], target=target,
                    note=(note + "；" if note else "") + "上游为表达式，未求值")
            return
    col.add(field, mod, op="unknown", value_text=str(value), target=target, note=note)


def _emit_status_fields(col: Collected, fields: dict, mod: dict,
                        note: str | None = None) -> None:
    for key, value in fields.items():
        if key == "__unparsed__":
            for item in value:
                col.add_unparsed(item, mod, note="Status 参数无法解析")
            continue
        if key == "__expr__":
            col.add("unknown", mod, op="unknown", value_text=value,
                    note="Status 表达式无法解析")
            continue
        if key == "skill_hint":
            if not value:
                continue
            for skill, level in value.items():
                if isinstance(level, dict):
                    col.add("skill_hint", mod, op="unknown", value_text=str(level),
                            target=skill, note="提示等级为表达式")
                else:
                    col.add("skill_hint", mod, value_num=level, target=skill, note=note)
            continue
        _emit_value(col, key, value, mod, note=note)


def _bind_args(args: list[str], positional: tuple[str, ...]) -> tuple[dict, dict]:
    """把实参列表拆成 (位置参数字典, 具名参数字典)。"""
    pos_vals: dict = {}
    named: dict = {}
    idx = 0
    for arg in args:
        m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+)$", arg, re.S)
        if m:
            named[m.group(1)] = m.group(2).strip()
            continue
        if idx < len(positional):
            pos_vals[positional[idx]] = arg.strip()
            idx += 1
        else:
            named.setdefault("__extra__", []).append(arg.strip())
    return pos_vals, named


# ---------------------------------------------------------------- 调用分派

def _d_apply_friend_event(args_text, lam, col, ctx, mod, full):
    args = split_top_args(args_text or "")
    if len(args) < 3:
        col.add_unparsed(full, mod, note="applyFriendEvent 参数不足")
        return
    chara = ctx.get("chara") or args[0].strip()
    variants = parse_status_expr(args[1])
    conditional = any(cond for cond, _ in variants)
    note = "基准值：实际五维×支援卡 eventEffect、体力×eventRecovery（applyFriendEvent 语义）"
    for cond, fields in variants:
        sub = _m(mod, cond=cond, kind="conditional" if (conditional and cond) else None)
        _emit_status_fields(col, fields, sub, note=note)
        _emit_value(col, "relation", _parse_scalar(args[2]), sub, target=chara,
                    note="羁绊上限 100，另加 charmBonus")
        if len(args) >= 4:
            col.add("outing_step", sub, op="set",
                    value_num=_num(_parse_scalar(args[3])), target=chara,
                    note="外出事件链推进到的步数")
    if lam:
        scan_calls(lam, col, ctx, mod)


def _d_add_status(args_text, lam, col, ctx, mod, full):
    variants = parse_status_expr(args_text or "")
    conditional = any(cond for cond, _ in variants)
    for cond, fields in variants:
        _emit_status_fields(col, fields,
                            _m(mod, cond=cond, kind="conditional" if (conditional and cond) else None))


def _d_add_all_status(args_text, lam, col, ctx, mod, full):
    pos, named = _bind_args(split_top_args(args_text or ""),
                            ("status", "skillPt", "skillHint", "hp", "motivation"))
    merged = dict(named)
    for key, value in pos.items():
        merged.setdefault(key, value)
    fields = {}
    for attr in ("speed", "stamina", "power", "guts", "wisdom"):
        if "status" in merged:
            fields[attr] = _parse_scalar(merged["status"])
    for src, dst in (("skillPt", "skill_pt"), ("hp", "hp"), ("motivation", "motivation")):
        if src in merged:
            fields[dst] = _parse_scalar(merged[src])
    if "skillHint" in merged:
        fields["skill_hint"] = _parse_map_of(merged["skillHint"])
    _emit_status_fields(col, fields, mod)


def _d_add_relation(args_text, lam, col, ctx, mod, full):
    args = split_top_args(args_text or "")
    if not args:
        return
    value = _parse_scalar(args[0])
    target = args[1].strip() if len(args) > 1 else None
    if target in (None, "target", "support"):
        target = ctx.get("chara") or target
    elif target == "relationTarget":
        target = "当前羁绊最低的支援卡"
    _emit_value(col, "relation", value, mod, target=target)


def _d_add_relation_all(args_text, lam, col, ctx, mod, full):
    _emit_value(col, "relation", _parse_scalar(args_text or ""), mod, target="全体支援卡")


def _d_add_aptitude_pt(args_text, lam, col, ctx, mod, full):
    _emit_value(col, "aptitude_pt", _parse_scalar(args_text or ""), mod, target="L'Arc 适性Pt")


def _d_race_status(args_text, lam, col, ctx, mod, full):
    pos, _ = _bind_args(split_top_args(args_text or ""),
                        ("count", "value", "skillPt", "raceBonus"))
    count = _num(_parse_scalar(pos.get("count", "")))
    value = _parse_scalar(pos.get("value", ""))
    skill_pt = _parse_scalar(pos.get("skillPt", ""))
    note = "随机 count 项训练各 +value×(100+raceBonus)/100"
    _emit_value(col, "random_status", value, mod, target=str(count), note=note)
    _emit_value(col, "skill_pt", skill_pt, mod, note="×(100+raceBonus)/100")


def _d_friendly_match(args_text, lam, col, ctx, mod, full):
    pos, _ = _bind_args(split_top_args(args_text or ""),
                        ("aptitudePt", "status", "skillPt", "memberCount"))
    note = "L'Arc 代表交流戦（上游按胜利前提建模）"
    _emit_value(col, "aptitude_pt", _parse_scalar(pos.get("aptitudePt", "")), mod,
                target="L'Arc 适性Pt", note=note)
    _emit_value(col, "random_status", _parse_scalar(pos.get("status", "")), mod,
                target="5", note=note + "；raceStatus(5, status, skillPt)")
    _emit_value(col, "skill_pt", _parse_scalar(pos.get("skillPt", "")), mod, note=note)
    col.add("scenario_resource", mod, value_num=1500, target="larc.supporterPt", note=note)


SCENARIO_STATUS_PREFIX = {
    "updateLArcStatus": "larc",
    "updateLegendStatus": "legend",
    "updateCookStatus": "cook",
    "updateOnsenStatus": "onsen",
    "updateRamenStatus": "ramen",
    "updateShuntaisaiStatus": "shuntaisai",
    "updateBCStatus": "bc",
    "updateUafStatus": "uaf",
    "updateGrandLiveStatus": "grand_live",
    "updateMujintoStatus": "mujinto",
    "updateMechaStatus": "mecha",
}


def _d_scenario_status(prefix, args_text, lam, col, ctx, mod, full):
    body = lam or args_text or ""
    _scan_scenario_body(prefix, body, col, ctx, mod)


def _scan_scenario_body(prefix, body, col, ctx, mod):
    m = re.search(r"\bcopy\s*\(", body)
    handled = False
    if m:
        close = find_matching(body, body.index("(", m.start()))
        if close > 0:
            for pair in split_top_args(body[m.end():close]):
                pm = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+)$", pair, re.S)
                if not pm:
                    continue
                handled = True
                field, value = pm.group(1), pm.group(2).strip()
                if "\n" in value or "{" in value or len(value) > 80:
                    col.note(f"{prefix}.{field} 为复杂表达式赋值，未展开为奖励")
                    continue
                col.add("scenario_resource", mod, op="set" if not re.search(r"[+\-*/]\s*$", value) else "add",
                        value_num=_num(_parse_scalar(value)),
                        value_text=None if _num(_parse_scalar(value)) is not None else value,
                        target=f"{prefix}.{field}", note="剧本资源赋值/累加，表达式按原文保留")
    for call_name, target, note in (
        ("addBuffGauge", f"{prefix}.buffGauge", "传说点数（Buff Gauge）增加"),
        ("addHiddenTips", f"{prefix}.hiddenTips", "隐藏提示数增加"),
    ):
        cm = re.search(r"\b" + call_name + r"\s*\(", body)
        if cm:
            close = find_matching(body, body.index("(", cm.start()))
            if close > 0:
                handled = True
                _emit_value(col, "scenario_resource",
                            _parse_scalar(body[cm.end():close]), mod, target=target, note=note)
    if re.search(r"\blevelUpLowest\s*\(", body):
        handled = True
        col.add("scenario_resource", mod, value_num=1, target=f"{prefix}.level",
                note="最低项等级 +1")
    if re.search(r"\baddLowestDreamGauge\s*\(", body):
        handled = True
        col.add("scenario_resource", mod, op="unknown", value_text="addLowestDreamGauge()",
                target=f"{prefix}.dreamGauge", note="最低梦想计量表提升，具体数值由剧本计算器决定")
    if re.search(r"\baddMaterials\s*\(", body):
        handled = True
        cm = re.search(r"\baddMaterials\s*\(", body)
        close = find_matching(body, body.index("(", cm.start()))
        raw = body[cm.end():close] if close > 0 else ""
        _emit_cook_materials(col, raw.strip(), mod, prefix)
    if re.search(r"\bapplyHeatUpFrom\s*\(", body):
        handled = True
        col.add("scenario_resource", mod, op="unknown", value_text="applyHeatUpFrom()",
                target=f"{prefix}.heatUp", note="UAF 热度结算，具体数值由剧本计算器决定")
    if not handled:
        col.add_unparsed(body, mod, note=f"{prefix} 剧本状态更新无法解析")


def _d_uaf_athletics_level_up(args_text, lam, col, ctx, mod, full):
    col.add("training_level", mod, value_num=1, target="uaf:全竞技项目",
            note="UAF 竞技等级全部 +1（仅 UAF 剧本生效）")


def _d_next_turn_rate(args_text, lam, col, ctx, mod, full):
    _emit_value(col, "next_turn_specialty_rate", _parse_scalar(args_text or ""), mod,
                target="全体支援卡")


def _d_start_passion(args_text, lam, col, ctx, mod, full):
    col.add("status_effect", mod, op="set", value_num=1, target="情熱ゾーン",
            note="进入热情区域（ GROUP 类型支援卡限定）")


def _d_all_training_level_up(args_text, lam, col, ctx, mod, full):
    col.add("training_level", mod, value_num=1, target="all", note="全训练等级 +1（上限 5）")


def _d_update_factor(args_text, lam, col, ctx, mod, full):
    col.add("factor", mod, op="unknown", value_text="updateFactor()", target="继承因子",
            note="触发继承因子结算，数值取决于因子构成")


# UafScenarioEvents.kt#L100-L108：祭典加成由「各竞技项目类别的累计祭典胜场」
# 经确定性阈值表逐项换算后求和，非随机、亦非运行时未知量。
UAF_FESTIVAL_BONUS_TABLE = [[20, 17], [15, 12], [10, 7], [5, 3], [1, 1], [0, 0]]


def _d_apply_uaf(args_text, lam, col, ctx, mod, full):
    pos, _ = _bind_args(split_top_args(args_text or ""),
                        ("needWinCount", "winStatus", "winSkillPt", "winFan",
                         "loseStatus", "loseSkillPt", "loseFan", "winSkill"))
    need = pos.get("needWinCount", "?")
    base_note = f"UAF 试训赛结算；胜利条件：达标（等级>={need}）竞技项目数合计 >= 12"
    win_note = base_note + "；胜利时若育成马娘在剧本连结名单内，五维额外 +3"
    win = _m(mod, cond="UAF 胜利", kind="conditional")
    lose = _m(mod, cond="UAF 失败", kind="conditional")
    for attr in ("speed", "stamina", "power", "guts", "wisdom"):
        _emit_value(col, attr, _parse_scalar(pos.get("winStatus", "")), win, note=win_note)
        _emit_value(col, attr, _parse_scalar(pos.get("loseStatus", "")), lose, note=base_note)
    _emit_value(col, "skill_pt", _parse_scalar(pos.get("winSkillPt", "")), win, note=win_note)
    _emit_value(col, "skill_pt", _parse_scalar(pos.get("loseSkillPt", "")), lose, note=base_note)
    _emit_value(col, "fan_count", _parse_scalar(pos.get("winFan", "")), win, note=win_note)
    _emit_value(col, "fan_count", _parse_scalar(pos.get("loseFan", "")), lose, note=base_note)
    col.add("hp", mod, value_num=15, note="胜负均固定 +15")
    col.add("motivation", mod, value_num=1, note="胜负均固定 +1")
    if "winSkill" in pos:
        col.add("skill_hint", win, value_num=1, target=pos["winSkill"].strip('"'),
                note="仅胜利时获得技能提示")
    col.add("scenario_resource", mod, op="set",
            value_text=f"sumMapOf(festivalWinCount, 各竞技项目类别中等级>={need}的项目数)",
            target="uaf.festival_win_count",
            note="祭典胜场按竞技项目类别逐项累计（UafScenarioEvents.kt#L91-L99）")
    col.add("scenario_resource", mod, op="set",
            value_text=db.jdump(UAF_FESTIVAL_BONUS_TABLE),
            target="uaf.festival_bonus",
            note="祭典加成=各类别累计胜场按阈值表[[胜场,加成]…]逐项换算后求和："
                 ">=20→17、>=15→12、>=10→7、>=5→3、>=1→1、否则0"
                 "（UafScenarioEvents.kt#L100-L108，确定性阈值表，非随机）")


# LArcScenarioEvents.kt#L171-L184：成员初始排名 -> 每回合应援Pt随机区间 [排名, 下限, 上限]
# 最后一项 "else" 对应排名 >=14。区间原样取自源码，未做任何推断。
LARC_SUPPORTER_PT_BASE_RANGE = [
    [1, 14, 28], [2, 13, 27], [3, 12, 26], [4, 11, 25], [5, 9, 23], [6, 8, 22],
    [7, 7, 22], [8, 6, 22], [9, 5, 19], [10, 2, 18], [11, 2, 18], [12, 1, 16],
    [13, 1, 16], ["else", 0, 14],
]
# LArcScenarioEvents.kt#L185-L189：回合数下限 -> 应援Pt倍率（自上而下首个命中项生效）
LARC_SUPPORTER_PT_TURN_FACTOR = [[49, 12], [25, 10], [0, 4]]
# LArcScenarioEvents.kt#L205-L211：已发生SS赛次数下限 -> SSS赛判定概率（%）
LARC_SSS_MATCH_RATE = [[8, 100], [4, 50], [0, 10]]


def _d_turn_update(args_text, lam, col, ctx, mod, full):
    """展开 LArc 的 turnUpdate()：确定性查表部分结构化，随机区间原样记录。

    LArcScenarioEvents.kt#L157-L222 每回合执行，作用对象是 15 名 L'Arc 成员与
    剧本状态，不直接改变育成马娘五维，因此不产出育成马娘属性奖励；
    但其中的应援Pt查表与 SSS 赛判定概率是确定性的，对决策有直接价值。
    """
    col.add("scenario_resource", mod, op="set",
            value_text=db.jdump(LARC_SUPPORTER_PT_BASE_RANGE),
            target="larc.member_supporter_pt_base",
            note="turnUpdate() 每回合为每名非外出 L'Arc 成员按 starType 随机提升五维"
                 "（区间 LArcScenarioEvents.kt#L162-L169），并按初始排名查表获得应援Pt基础值"
                 "（#L171-L184，[排名,下限,上限]，末项 else 表示排名>=14）；"
                 "作用对象为 L'Arc 成员而非育成马娘，故不展开为育成马娘属性奖励")
    col.add("scenario_resource", mod, op="set",
            value_text=db.jdump(LARC_SUPPORTER_PT_TURN_FACTOR),
            target="larc.supporter_pt_turn_factor",
            note="应援Pt基础值的回合倍率 [回合下限,倍率]，自上而下首个命中项生效："
                 "turn>=49→12、turn>=25→10、否则4；且 turn 在 37..43 或 >=61 时本回合"
                 "不获得应援Pt（LArcScenarioEvents.kt#L170、#L185-L189，确定性）")
    col.add("scenario_resource", mod, op="set",
            value_text="sum(各成员 supporterPt)",
            target="larc.member_supporter_pt",
            note="全体成员应援Pt求和后写回剧本状态 memberSupporterPt"
                 "（LArcScenarioEvents.kt#L199、#L217）")
    col.add("scenario_resource", mod, op="set",
            value_text=db.jdump(LARC_SSS_MATCH_RATE),
            target="larc.is_sss_match_rate",
            note="SSS 赛判定概率（%）[已发生SS赛次数下限,概率]：>=8→100、>=4→50、否则10；"
                 "仅当 isSSSMatch 尚未确定且 starGauge>=3 的成员恰为 5 人时才判定，"
                 "该 5 名参赛成员由符合条件者随机抽取（LArcScenarioEvents.kt#L200-L212）")


def _d_apply_expectation(args_text, lam, col, ctx, mod, full):
    """展开 LArc 的 applyExpectationEvent()：按期待度阈值触发。"""
    body = ctx.get("helpers", {}).get("applyExpectationEvent")
    if not body:
        col.add_unparsed(full, mod, note="未找到 applyExpectationEvent 定义")
        return
    wm = re.search(r"\bwhen\s*\(\s*eventLevel\s*\)\s*\{", body)
    if not wm:
        col.add_unparsed(full, mod, note="applyExpectationEvent 结构无法解析")
        return
    close = find_matching(body, body.index("{", wm.start()))
    for pattern, branch, _bs, _be in _split_when_branches(body[wm.end():close]):
        sm = re.search(r"Status\s*\(", branch)
        if not sm:
            continue
        fields = parse_status_expr(branch[sm.start():])[0][1]
        cond = "else（>=100）" if pattern.strip() == "else" else f"expectationLevel 达到 {pattern.strip()}"
        sub = _m(mod, cond=cond, kind="conditional")
        _emit_status_fields(col, fields, sub, note="L'Arc 期待度事件")
        if pattern.strip() in ("20", "60", "100") or pattern.strip() == "else":
            col.add("training_level", sub, value_num=1, target="all",
                    note="期待度 20/60/100 时全训练等级 +1")


def _d_copy(args_text, lam, col, ctx, mod, full):
    pairs = split_top_args(args_text or "")
    handled = False
    for pair in pairs:
        m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+)$", pair, re.S)
        if not m:
            continue
        field, value = m.group(1), m.group(2).strip()
        if field == "condition":
            handled = True
            names = re.findall(r'"([^"]+)"', value)
            if names:
                for name in names:
                    col.add("status_effect", mod, op="set", value_num=1, target=name,
                            note="condition 字符串追加，即获得该状态效果")
            else:
                col.add("status_effect", mod, op="unknown", value_text=value,
                        target="condition", note="状态效果表达式未解析")
        elif field == "refreshTurn":
            handled = True
            if "selectRefreshTurn" in value:
                total = sum(weight for _turns, weight in REFRESH_TURN_WEIGHTS)
                for turns, weight in REFRESH_TURN_WEIGHTS:
                    col.add("refresh_turn",
                            _m(mod, kind="random", prob=round(weight / total, 4)),
                            value_num=turns,
                            note=f"selectRefreshTurn() 权重 {weight}/{total}")
            else:
                col.add("refresh_turn", mod, op="unknown", value_text=value)
        elif field in ("scenarioStatus", "member", "training", "status", "maxStatus",
                       "uafStatus", "lArcStatus", "raceList", "goalRace",
                       "scenarioState", "supportState"):
            handled = True
            col.note(f"copy({field}=...) 为内部状态整体赋值，未展开为奖励")
        elif "\n" in value or "{" in value or len(value) > 80:
            handled = True
            col.note(f"copy({field}=...) 为复杂表达式赋值，未展开为奖励")
        else:
            handled = True
            col.add("scenario_resource", mod, op="set",
                    value_num=_num(_parse_scalar(value)),
                    value_text=None if _num(_parse_scalar(value)) is not None else value,
                    target=field, note="copy() 字段赋值")
    if not handled:
        col.add_unparsed(full, mod, note="copy(...) 无法解析")


def _d_friend_action(args_text, lam, col, ctx, mod, full):
    args = split_top_args(args_text or "")
    if not args:
        return
    label = args[0].strip().strip('"')
    if label.endswith(".displayName"):
        label = LEGEND_MEMBER_NAME.get(label[:-len(".displayName")], label)
    label = LEGEND_MEMBER_NAME.get(label, label)
    sub = Collected()
    if len(args) > 1:
        res = args[1]
        rm = re.search(r"FriendActionResult\s*\(", res)
        if rm:
            close = find_matching(res, res.index("(", rm.start()))
            inner = res[rm.end():close] if close > 0 else ""
            pos, named = _bind_args(split_top_args(inner),
                                    ("support", "status", "relation", "outingStep"))
            chara = ctx.get("chara") or pos.get("support", "").strip() or None
            variants = parse_status_expr(pos.get("status", ""))
            conditional = any(cond for cond, _ in variants)
            for cond, fields in variants:
                _emit_status_fields(sub, fields,
                                    _m(mod, cond=cond,
                                       kind="conditional" if (conditional and cond) else None))
            if "relation" in pos:
                _emit_value(sub, "relation", _parse_scalar(pos["relation"]), mod,
                            target=chara, note="羁绊上限 100，另加 charmBonus")
            step = named.get("outingStep") or pos.get("outingStep")
            if step:
                sub.add("outing_step", mod, op="set", value_num=_num(_parse_scalar(step)),
                        target=chara, note="外出事件链推进到的步数")
            if "scenarioActionParam" in named:
                _emit_scenario_action_param(sub, named["scenarioActionParam"], mod)
        else:
            sub.add_unparsed(res, mod, note="FriendActionResult 无法解析")
    col.choices.append({
        "label": label, "cond": mod.get("cond"), "prob": mod.get("prob"),
        "collected": sub, "raw": full,
    })


def _emit_cook_materials(col: Collected, raw: str, mod: dict, prefix: str) -> None:
    """结构化 ``addMaterials(...)``。

    ``CookMaterial.entries.associateWith { N }`` 表示「每种食材各 +N」，数值确定；
    CookMaterial 枚举不在离线快照内，因此 target 记为「全部食材」而不逐个列举。
    其他写法按原文保留为 unknown，不臆造数值。
    """
    m = COOK_ALL_MATERIALS_RE.search(raw or "")
    if m:
        amount = int(m.group(1))
        col.add("scenario_resource", mod, value_num=amount,
                target=f"{prefix}.materials(全部食材)",
                note=f"每种食材材料各 +{amount}（CookMaterial.entries 全量）")
        return
    col.add("scenario_resource", mod, op="unknown", value_text=raw,
            target=f"{prefix}.materials", note="食材材料增加，表达式按原文保留")


def _emit_scenario_action_param(col: Collected, expr: str, mod: dict) -> None:
    """结构化 ``scenarioActionParam = LegendActionParam(member, gauge)``。

    gauge 是该传说成员的计量表增加量，为确定值。其他剧本的 ActionParam
    （如 MujintoActionParam）语义未包含在离线快照中，按原文保留为 unknown。
    """
    m = LEGEND_ACTION_PARAM_RE.search(expr or "")
    if not m:
        col.add("scenario_resource", mod, op="unknown", value_text=expr,
                target="剧本行动参数",
                note="该选项附带的剧本专属行动参数（上游计算器不在离线快照内，语义未解析）")
        return
    member = LEGEND_MEMBER_NAME.get(m.group(1), m.group(1))
    gauge = int(m.group(2))
    col.add("scenario_resource", mod, value_num=gauge,
            target=f"legend.buffGauge.{member}",
            note=f"Twinkle Legends：{member} 的传说计量表 +{gauge}（国服未实装该剧本）")


def _d_dream_fest(args_text, lam, col, ctx, mod, full):
    """展开 ``dreamFest(hp, status, skillPt, trainingLevelUp, skill)``。

    语义取自 LegendScenarioEvents.kt 的私有 dreamFest()：
    ``addStatus(raceStatus(5, status, skillPt) + Status(hp = hp))``，
    trainingLevelUp 为真时全训练等级 +1，给出 skill 时附带技能提示。
    """
    pos, named = _bind_args(split_top_args(args_text or ""),
                            ("hp", "status", "skillPt", "trainingLevelUp", "skill"))
    note = "Twinkle Legends Dream Fest 结算（国服未实装该剧本）"
    _d_race_status("5, %s, %s" % (pos.get("status", ""), pos.get("skillPt", "")),
                   lam, col, ctx, mod, full)
    _emit_value(col, "hp", _parse_scalar(pos.get("hp", "")), mod, note=note)
    if str(pos.get("trainingLevelUp", "")).strip() == "true":
        col.add("training_level", mod, value_num=1, target="all",
                note="全训练等级 +1（上限 5）；" + note)
    skill = named.get("skill") or pos.get("skill")
    if skill:
        col.add("skill_hint", mod, value_num=1, target=skill.strip().strip('"'),
                note=note)


def _d_randomize_training(args_text, lam, col, ctx, mod, full):
    col.note("UAF 每回合随机刷新可用训练项目（randomizeTraining）")


def _d_apply_if(args_text, lam, col, ctx, mod, full):
    cond = (args_text or "").strip()
    if cond.startswith("{") and find_matching(cond, 0) == len(cond) - 1:
        cond = cond[1:-1].strip()
    if cond.startswith("Random.nextDouble()") or "Random.nextDouble()" in cond:
        p = _cond_prob(cond)
    else:
        p = None
    if lam:
        scan_calls(lam, col, ctx,
                   _m(mod, cond=cond or None, kind="random" if p is not None else "conditional",
                      prob=p))
    else:
        col.note(f"applyIf({cond}) 无 lambda 体")


def _d_apply_if_not_null(args_text, lam, col, ctx, mod, full):
    target = (args_text or "").strip()
    cond = f"{target} != null（即玩家在可选项中做出了选择）" if target else "选择了可选行动"
    if lam:
        scan_calls(lam, col, ctx, _m(mod, cond=cond, kind="conditional"))
    else:
        col.note(f"applyIfNotNull({target}) 无 lambda 体")


def _make_scenario_dispatcher(prefix):
    def handler(args_text, lam, col, ctx, mod, full):
        _scan_scenario_body(prefix, lam or args_text or "", col, ctx, mod)
    return handler


DISPATCH = {
    "applyFriendEvent": _d_apply_friend_event,
    "addStatus": _d_add_status,
    "addAllStatus": _d_add_all_status,
    "addRelation": _d_add_relation,
    "addRelationAll": _d_add_relation_all,
    "addAptitudePt": _d_add_aptitude_pt,
    "raceStatus": _d_race_status,
    "friendlyMatch": _d_friendly_match,
    "uafAthleticsLevelUp": _d_uaf_athletics_level_up,
    "addNextTurnSpecialityRateUpAll": _d_next_turn_rate,
    "addNextTurnSpecialityRateUp": _d_next_turn_rate,
    "startPassion": _d_start_passion,
    "allTrainingLevelUp": _d_all_training_level_up,
    "updateFactor": _d_update_factor,
    "applyUaf": _d_apply_uaf,
    "turnUpdate": _d_turn_update,
    "dreamFest": _d_dream_fest,
    "applyExpectationEvent": _d_apply_expectation,
    "copy": _d_copy,
    "FriendAction": _d_friend_action,
    "applyIf": _d_apply_if,
    "applyIfNotNull": _d_apply_if_not_null,
    "randomizeTraining": _d_randomize_training,
}
for _prefix_name, _prefix_value in SCENARIO_STATUS_PREFIX.items():
    DISPATCH[_prefix_name] = _make_scenario_dispatcher(_prefix_value)

# 透明调用：本身不产生效果，但需要递归扫描其实参与 lambda
TRANSPARENT_CALLS = frozenset({
    "listOf", "arrayOf", "mapOf", "setOf", "filter", "filterNot", "map", "mapIf",
    "mapIndexed", "mapValues", "let", "also", "apply", "run", "fold", "associateWith",
    "randomSelect", "randomSelectPercent", "randomSelectDouble", "buildString",
    "take", "sumOf", "groupBy", "mapNotNull", "firstOrNull",
})

KOTLIN_KEYWORDS = frozenset({"if", "when", "else", "for", "while", "return", "object"})

# 已识别但不展开为具体数值的剧本机制调用：保留原文并给出中文说明，
# 避免被误判为「未识别」，同时不臆造数值。
MECHANIC_CALLS = {
    "getBuff": "Twinkle Legends 心得/導き获取（候补与概率取决于当前 buffGauge/buffList，未展开）",
    "getMastery": "Twinkle Legends 熟练度结算（在并列成员中随机取一，未展开）",
    "applyHeatUpFrom": "UAF 热度结算（由剧本计算器决定，未展开）",
}

# 结构性调用：只构造或重算剧本状态对象，不产生任何可结算的育成马娘数值奖励。
# 记为事件说明而非 unparsed 奖励，避免虚增「无法解析的奖励」比例。
STRUCTURAL_CALLS = {
    "calcLevelUp": "UAF 预测前重算竞技等级提升量（UafScenarioEvents.kt#L36-L41）：仅写入剧本内部 "
                   "uafStatus.athleticsLevelUp，不直接产生育成马娘奖励；单项提升量公式为 "
                   "(3 + (count==0 ? 0 : count/2 + 1)) * friend + link + (bonus?3:0)"
                   "（UafAthleticsLevelCalculator.kt#L142-L144），取值取决于运行时成员构成，"
                   "故不展开为固定数值",
    "createLArcStatus": "LArc 剧本初始化：组建 15 名成员并生成 LArcStatus（结构性操作，无数值奖励）",
    "LegendStatus": "Twinkle Legends 剧本状态初始化（国服未实装，结构性操作，无数值奖励）",
    "UafStatus": "UAF 剧本状态初始化（结构性操作，无数值奖励）",
    "LArcStatus": "LArc 剧本状态初始化（结构性操作，无数值奖励）",
    "MemberState": "构造剧本成员对象（结构性操作，无数值奖励）",
}

CALL_RE = re.compile(r"([A-Za-z_][\w.]*)\s*([\({])")
TRAILING_LAMBDA_RE = re.compile(r"\s*\{")


def _dispatch_call(name, raw_name, args_text, lam, col, ctx, mod, full):
    if raw_name.startswith("super."):
        # 基类 SimulationEvents 的默认实现直接返回原 state，无效果
        return
    handler = DISPATCH.get(name)
    if handler is not None:
        handler(args_text, lam, col, ctx, mod, full)
        return
    if name in NOISE_CALLS:
        if lam:
            scan_calls(lam, col, ctx, mod)
        return
    if name in MECHANIC_CALLS:
        col.add_unparsed(full, mod, note=MECHANIC_CALLS[name])
        return
    if name in STRUCTURAL_CALLS:
        col.structural_note(STRUCTURAL_CALLS[name])
        if lam:
            scan_calls(lam, col, ctx, mod)
        return
    if name in TRANSPARENT_CALLS or name in KOTLIN_KEYWORDS:
        if args_text:
            scan_calls(args_text, col, ctx, mod)
        if lam:
            scan_calls(lam, col, ctx, mod)
        return
    col.add_unparsed(full, mod, note=f"未识别的调用 {raw_name}")


def scan_calls(text: str, col: Collected, ctx: dict, mod: dict) -> None:
    """扫描表达式中的效果调用并写入 collector。"""
    if not text:
        return
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    break
                j += 1
            i = j + 1
            continue
        m = CALL_RE.match(text, i)
        if not m:
            i += 1
            continue
        raw_name = m.group(1)
        name = raw_name.split(".")[-1]
        delim = m.group(2)
        open_idx = m.end() - 1
        close = find_matching(text, open_idx)
        if close < 0:
            i = m.end()
            continue
        args_text = text[open_idx + 1:close] if delim == "(" else None
        lam = text[open_idx + 1:close] if delim == "{" else None
        i = close + 1
        if delim == "(":
            tm = TRAILING_LAMBDA_RE.match(text, i)
            if tm:
                lb = text.index("{", i)
                lc = find_matching(text, lb)
                if lc > lb:
                    lam = text[lb + 1:lc]
                    i = lc + 1
        _dispatch_call(name, raw_name, args_text, lam, col, ctx, mod, text[m.start():i])


# ---------------------------------------------------------------- 条件分解

class Leaf:
    """一条条件路径及其待扫描的表达式文本。"""

    __slots__ = ("conds", "prob", "text", "kind")

    def __init__(self, conds, prob, text, kind):
        self.conds = conds
        self.prob = prob
        self.text = text
        self.kind = kind


def _cond_prob(cond: str):
    cond = (cond or "").strip()
    m = re.fullmatch(r"Random\.nextDouble\(\)\s*<\s*([0-9.]+)", cond)
    if m:
        return float(m.group(1))
    m = re.fullmatch(r"Random\.nextInt\(\s*(\d+)\s*\)\s*<\s*(\d+)", cond)
    if m:
        return round(int(m.group(2)) / int(m.group(1)), 6)
    return None


def _mul_prob(prob, extra):
    """合并嵌套随机条件的概率；任一为 None 时取另一个。"""
    if prob is None:
        return extra
    if extra is None:
        return prob
    return round(prob * extra, 6)


COND_ALIASES = {
    "isFirst": {"is_first_outing": True, "expr": "isFirst（outingStep == 0，首次训练后事件）"},
}


def _cond_entry(cond: str) -> dict:
    cond = (cond or "").strip()
    if cond in COND_ALIASES:
        return dict(COND_ALIASES[cond])
    return {"expr": cond}


def _int_or_raw(text: str):
    text = text.strip()
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+(\s*,\s*-?\d+)+", text):
        return [int(x) for x in re.split(r"\s*,\s*", text)]
    return text


TURN_SUBJECTS = {"turn", "state.turn", "base.turn", "newState.turn", "it.turn"}


def _when_cond(subject: str, pattern: str) -> dict:
    pattern = pattern.strip()
    if pattern == "else":
        return {"else": True}
    subject = (subject or "").strip()
    if subject == "step":
        return {"step": _int_or_raw(pattern)}
    if subject in TURN_SUBJECTS:
        return {"turn": _int_or_raw(pattern)}
    if not subject:
        return {"expr": pattern}
    return {subject: _int_or_raw(pattern)}


def _last_depth0_newline(text: str, start: int, end: int) -> int:
    last = -1
    for idx, ch, depth in _scan_depth(text, start, end):
        if depth == 0 and ch == "\n":
            last = idx
    return last


def _split_when_branches(body: str) -> list[tuple[str, str, int, int]]:
    """把 when 块体切分为 [(pattern, 分支文本, 起始偏移, 结束偏移), ...]。"""
    arrows = []
    for idx, ch, depth in _scan_depth(body):
        if depth == 0 and ch == "-" and body[idx + 1:idx + 2] == ">":
            arrows.append(idx)
    branches = []
    start = 0
    for k, arrow in enumerate(arrows):
        pattern = body[start:arrow].strip()
        after = arrow + 2
        rest = body[after:]
        stripped = rest.lstrip()
        offset = after + (len(rest) - len(stripped))
        if stripped.startswith("{"):
            close = find_matching(body, offset)
            if close < 0:
                branches.append((pattern, body[offset + 1:], offset + 1, len(body)))
                break
            branches.append((pattern, body[offset + 1:close], offset + 1, close))
            start = close + 1
            continue
        limit = arrows[k + 1] if k + 1 < len(arrows) else len(body)
        end = _last_depth0_newline(body, after, limit)
        if end < 0:
            end = limit
        branches.append((pattern, body[after:end], after, end))
        start = end
    return branches


def _find_construct(text: str, keyword: str):
    pos = 0
    while True:
        idx = find_top_keyword(text, keyword, pos)
        if idx < 0:
            return None
        after = text[idx + len(keyword):]
        if keyword == "if":
            if re.match(r"\s*\(", after):
                return idx
        else:
            if re.match(r"\s*(\([^()]*\))?\s*\{", after):
                return idx
        pos = idx + len(keyword)


def _collect_when(text: str, i: int, conds, prob, kind):
    m = re.match(r"when\s*(\([^()]*\))?\s*\{", text[i:])
    open_at = i + m.end() - 1
    close = find_matching(text, open_at)
    if close < 0:
        return [Leaf(list(conds), prob, text[i:], kind)], len(text)
    subject = (m.group(1) or "").strip()
    if subject.startswith("("):
        subject = subject[1:-1].strip()
    sub = []
    for pattern, branch_text, _bs, _be in _split_when_branches(text[open_at + 1:close]):
        decompose(branch_text, conds + [_when_cond(subject, pattern)], prob, sub, kind)
    return sub, close + 1


def _collect_if(text: str, i: int, conds, prob, kind):
    op = text.index("(", i)
    cp = find_matching(text, op)
    if cp < 0:
        return [Leaf(list(conds), prob, text[i:], kind)], len(text)
    cond = text[op + 1:cp].strip()
    then_src = text[cp + 1:]
    then_txt, tail = _take_block_or_expr(then_src)
    end = cp + 1 + (len(then_src) - len(tail))
    p = _cond_prob(cond)
    sub = []
    if p is not None:
        decompose(then_txt, conds + [_cond_entry(cond)], _mul_prob(prob, p), sub, "random")
    else:
        decompose(then_txt, conds + [_cond_entry(cond)], prob, sub,
                  "conditional" if kind == "deterministic" else kind)
    tail_stripped = tail.lstrip()
    if tail_stripped.startswith("else"):
        else_abs = end + (len(tail) - len(tail_stripped)) + 4
        after_else = text[else_abs:].lstrip()
        else_abs += len(text[else_abs:]) - len(after_else)
        neg = f"!({cond})"
        if after_else.startswith("if"):
            sub2, end2 = _collect_if(text, else_abs, conds + [{"expr": neg}], prob, kind)
            sub.extend(sub2)
            end = end2
        else:
            else_src = text[else_abs:]
            else_txt, else_tail = _take_block_or_expr(else_src)
            end = else_abs + (len(else_src) - len(else_tail))
            if p is not None:
                decompose(else_txt, conds + [{"expr": neg}],
                          _mul_prob(prob, round(1 - p, 6)), sub, "random")
            else:
                decompose(else_txt, conds + [{"expr": neg}], prob, sub,
                          "conditional" if kind == "deterministic" else kind)
    return sub, end


def decompose(text: str, conds, prob, leaves, kind: str = "deterministic") -> None:
    """递归分解条件结构，把所有条件路径追加到 leaves。"""
    text = (text or "").strip()
    if not text:
        return
    i_when = _find_construct(text, "when")
    i_if = _find_construct(text, "if")
    candidates = []
    if i_when is not None:
        candidates.append((i_when, "when"))
    if i_if is not None:
        candidates.append((i_if, "if"))
    if not candidates:
        leaves.append(Leaf(list(conds), prob, text, kind))
        return
    i, which = min(candidates)
    prefix = text[:i].strip()
    if prefix:
        leaves.append(Leaf(list(conds), prob, prefix, kind))
    if which == "when":
        sub, end = _collect_when(text, i, conds, prob, kind)
    else:
        sub, end = _collect_if(text, i, conds, prob, kind)
    suffix = text[end:]
    tail = suffix.lstrip()
    if tail.startswith("."):
        for leaf in sub:
            leaf.text = (leaf.text or "this") + " " + tail
        leaves.extend(sub)
        return
    leaves.extend(sub)
    if tail:
        decompose(suffix, conds, prob, leaves, kind)


# ---------------------------------------------------------------- 写库

def _read_source(rel: str):
    import os

    from ..textutil import read_text_best
    from ..paths import RAW_DIR
    path = os.path.join(RAW_DIR, rel)
    text = read_text_best(path)
    clean, comments = strip_comments(text)
    return text, clean, comments


def _function_body(clean: str, func_name: str, receiver: str = "SimulationState"):
    """返回函数体在 clean 文本中的 (start, end) 偏移；找不到返回 None。"""
    pat = re.compile(r"\bfun\s+(?:" + re.escape(receiver) + r"\.)?" +
                     re.escape(func_name) + r"\s*\(")
    m = pat.search(clean)
    if not m:
        return None
    paren = clean.index("(", m.end() - 1)
    close_p = find_matching(clean, paren)
    if close_p < 0:
        return None
    brace = clean.find("{", close_p)
    if brace < 0:
        return None
    close_b = find_matching(clean, brace)
    if close_b < 0:
        return None
    return brace + 1, close_b


def _collect_helpers(clean: str) -> dict[str, str]:
    """收集文件内 private fun SimulationState.NAME(...) 的函数体，供效果展开使用。"""
    out = {}
    for m in re.finditer(r"\bprivate\s+fun\s+SimulationState\.([A-Za-z_]\w*)\s*\(", clean):
        name = m.group(1)
        paren = clean.index("(", m.end() - 1)
        close_p = find_matching(clean, paren)
        if close_p < 0:
            continue
        brace = clean.find("{", close_p)
        if brace < 0:
            continue
        close_b = find_matching(clean, brace)
        if close_b < 0:
            continue
        out[name] = clean[brace + 1:close_b]
    return out


def _chara_branches(clean: str, start: int, end: int):
    """在函数体内查找 when (xxx.charaName) 块，返回 [(角色名, 绝对起, 绝对止, 文本)]。"""
    body = clean[start:end]
    m = re.search(r"\bwhen\s*\(\s*(?:target|support|it)\.charaName\s*\)\s*\{", body)
    if not m:
        return []
    brace = body.index("{", m.start())
    close = find_matching(body, brace)
    if close < 0:
        return []
    out = []
    for pattern, text, bs, be in _split_when_branches(body[brace + 1:close]):
        name = pattern.strip().strip('"')
        if not name or pattern.strip() == "else":
            continue
        out.append((name, start + brace + 1 + bs, start + brace + 1 + be, text))
    return out


def _nearest_comment(clean: str, comments: dict, abs_pos: int, max_blank: int = 3):
    """取 abs_pos 所在行上方最近的注释，用作事件标题/说明。"""
    if not comments:
        return None
    lines = clean.split("\n")
    line = line_of(clean, abs_pos)
    collected: list[str] = []
    if line in comments:
        collected.extend(comments[line])
    cur = line - 1
    blank = 0
    while cur >= 0 and blank <= max_blank:
        if cur in comments:
            collected.extend(reversed(comments[cur]))
            cur -= 1
            blank = 0
            continue
        if not lines[cur].strip():
            cur -= 1
            blank += 1
            continue
        break
    if not collected:
        return None
    return "；".join(reversed(collected))


def _condition_json(conds, extra_cond: str | None) -> str | None:
    out: dict = {}
    exprs: list[str] = []
    for cond in conds or []:
        if isinstance(cond, str):
            exprs.append(cond)
            continue
        for key, value in cond.items():
            if key == "expr":
                exprs.append(value)
            elif key == "else":
                out["else"] = True
            else:
                out[key] = value
    if extra_cond:
        exprs.append(extra_cond)
    if exprs:
        out["expr"] = " && ".join(exprs)
    return db.jdump(out) if out else None


def _leaf_label(conds, extra_cond, prob) -> str:
    parts: list[str] = []
    for cond in conds or []:
        if isinstance(cond, str):
            parts.append(cond)
            continue
        for key, value in cond.items():
            if key == "expr":
                parts.append(str(value))
            elif key == "else":
                parts.append("其它情况")
            elif key == "step":
                parts.append(f"外出第 {value} 步")
            elif key == "turn":
                parts.append(f"回合 {value}")
            elif key == "is_first_outing":
                continue
            else:
                parts.append(f"{key}={value}")
    if extra_cond:
        parts.append(extra_cond)
    if prob is not None:
        parts.append(f"概率 {prob:g}")
    return " / ".join(parts) or "无条件触发"


def _group_deltas(collected: Collected) -> list[dict]:
    groups: list[dict] = []
    index: dict = {}
    for delta in collected.deltas:
        key = (delta.get("cond"), delta.get("kind"), delta.get("prob"))
        if key not in index:
            index[key] = len(groups)
            groups.append({
                "cond": delta.get("cond"),
                "kind": delta.get("kind") or "deterministic",
                "prob": delta.get("prob"),
                "deltas": [],
            })
        groups[index[key]]["deltas"].append(delta)
    return groups


def _parse_status_of(deltas) -> str:
    for delta in deltas:
        if delta.get("op") == "unknown":
            return "partial"
    return "structured"


def _delta_summary(deltas) -> str:
    parts = []
    for delta in deltas:
        value = delta.get("value_num")
        text = delta.get("value_text")
        shown = f"{value:g}" if isinstance(value, (int, float)) else (text or "?")
        piece = f"{delta['field']} {delta.get('op', 'add')} {shown}"
        if delta.get("target"):
            piece += f" -> {delta['target']}"
        parts.append(piece)
    return "; ".join(parts)


def _write_rewards(ctx: Ctx, choice_id: int, rel: str, raw_locator: str,
                   collected: Collected, conds, base_prob, stats: dict) -> None:
    for group in _group_deltas(collected):
        kind = group["kind"]
        prob = group["prob"] if group["prob"] is not None else base_prob
        if prob is not None and kind == "deterministic":
            kind = "random"
        note_parts = [d.get("note") for d in group["deltas"] if d.get("note")]
        reward_id = db.insert(ctx.conn, "event_reward", {
            "choice_id": choice_id,
            "kind": kind,
            "probability": prob,
            "condition_json": _condition_json(conds, group["cond"]),
            "raw_text": _delta_summary(group["deltas"]),
            "parse_status": _parse_status_of(group["deltas"]),
            "parse_note": "；".join(dict.fromkeys(note_parts)) or None,
            "source_key": SRC,
            "raw_file_id": ctx.raw_id(rel),
            "raw_locator": raw_locator,
            "fetched_at": ctx.fetched_at(SRC),
        })
        stats["rewards"] += 1
        for delta in group["deltas"]:
            db.insert(ctx.conn, "state_delta", {
                "reward_id": reward_id,
                "field": delta["field"],
                "op": delta.get("op") or "add",
                "value_num": delta.get("value_num"),
                "value_text": delta.get("value_text"),
                "target": delta.get("target"),
                "note": delta.get("note"),
            })
            stats["deltas"] += 1
    for item in collected.unparsed:
        db.insert(ctx.conn, "event_reward", {
            "choice_id": choice_id,
            "kind": item.get("kind") or "deterministic",
            "probability": item.get("prob") if item.get("prob") is not None else base_prob,
            "condition_json": _condition_json(conds, item.get("cond")),
            "raw_text": item["raw"],
            "parse_status": "unparsed",
            "parse_note": item.get("note"),
            "source_key": SRC,
            "raw_file_id": ctx.raw_id(rel),
            "raw_locator": raw_locator,
            "fetched_at": ctx.fetched_at(SRC),
        })
        stats["rewards"] += 1
        stats["unparsed"] += 1


def _write_event(ctx: Ctx, rel: str, raw_locator: str, **fields) -> int:
    row = {
        "event_uid": fields["event_uid"],
        "category": fields["category"],
        "owner_type": fields.get("owner_type"),
        "owner_id": fields.get("owner_id"),
        "owner_name": fields.get("owner_name"),
        "title": fields.get("title"),
        "title_lang": fields.get("title_lang") or "ja",
        "chain_uid": fields.get("chain_uid"),
        "chain_index": fields.get("chain_index"),
        "turn": fields.get("turn"),
        "phase": fields.get("phase"),
        "scenario_key": fields.get("scenario_key"),
        "is_approximation": fields.get("is_approximation", 0),
        "description": fields.get("description"),
        "source_key": SRC,
        "raw_file_id": ctx.raw_id(rel),
        "raw_locator": raw_locator,
        "server": ctx.server(SRC),
        "fetched_at": ctx.fetched_at(SRC),
    }
    event_id = db.upsert(ctx.conn, "event", row, ["event_uid"])
    ctx.mark("event", row["event_uid"], SRC, rel, raw_locator)
    return event_id


def _write_choice(ctx: Ctx, event_id: int, index: int, label: str, condition_json,
                  probability, rel: str, raw_locator: str, collected: Collected,
                  conds, stats: dict) -> int:
    choice_id = db.insert(ctx.conn, "event_choice", {
        "event_id": event_id,
        "choice_index": index,
        "label": label,
        "condition_json": condition_json,
        "probability": probability,
        "source_key": SRC,
        "fetched_at": ctx.fetched_at(SRC),
    })
    stats["choices"] += 1
    _write_rewards(ctx, choice_id, rel, raw_locator, collected, conds, probability, stats)
    return choice_id


def _emit_leaves(ctx: Ctx, event_id: int, rel: str, base_pos: int, clean: str,
                 leaves, ctxinfo: dict, stats: dict) -> None:
    index = 1
    for leaf in leaves:
        collected = Collected()
        scan_calls(leaf.text, collected, ctxinfo,
                   {"cond": None, "kind": leaf.kind, "prob": leaf.prob})
        label = _leaf_label(leaf.conds, None, leaf.prob)
        if collected.notes or collected.structural:
            label = f"{label}（{'；'.join(collected.notes + collected.structural)}）"
        _write_choice(ctx, event_id, index, label,
                      _condition_json(leaf.conds, None), leaf.prob, rel,
                      f"L{line_of(clean, base_pos) + 1}", collected, leaf.conds, stats)
        index += 1
        for choice in collected.choices:
            sub = choice["collected"]
            sub_label = choice["label"] or f"可选项 {index}"
            sub_conds = list(leaf.conds) + [{"expr": f"玩家选择「{sub_label}」"}]
            _write_choice(ctx, event_id, index, f"玩家可选：{sub_label}",
                          _condition_json(sub_conds, choice.get("cond")),
                          choice.get("prob") if choice.get("prob") is not None else leaf.prob,
                          rel, f"L{line_of(clean, base_pos) + 1}", sub, sub_conds, stats)
            index += 1


# ---------------------------------------------------------------- 导入入口

FUNC_META = (
    ("applyAfterTrainingEvent", "friend_after_training", "训练后事件", "after_training", False),
    ("applyOutingEvent", "friend_outing", "外出事件", "outing", True),
    ("applyOutingNewYearEvent", "friend_new_year", "新年外出事件", "new_year", False),
    ("applyOutingFinalEvent", "friend_final", "外出结束事件", "outing_final", False),
)

SCENARIO_PHASES = (
    ("beforeSimulation", "before_simulation", "剧本初始化"),
    ("beforeAction", "before_action", "行动前"),
    ("beforePredict", "before_predict", "预测前"),
    ("afterAction", "after_action", "行动后"),
    ("afterSimulation", "after_simulation", "育成结束"),
)

# REL_SCENARIO_EVENTS 的 legend 剧本在 scenario 表中的键名
LEGEND_SCENARIO_KEY = "twinkle_legends"


def _new_stats() -> dict:
    return {"events": 0, "choices": 0, "rewards": 0, "deltas": 0,
            "unparsed": 0, "missing": []}


def _group_by_key(leaves, key_name: str):
    """按条件里的 key_name（step / turn）分组，列表值展开为多组。"""
    order: list = []
    groups: dict = {}
    for leaf in leaves:
        values = [None]
        for cond in leaf.conds:
            if isinstance(cond, dict) and key_name in cond:
                value = cond[key_name]
                values = value if isinstance(value, list) else [value]
        for value in values:
            if isinstance(value, int):
                group_key = value
            elif value is None:
                group_key = "any"
            else:
                group_key = str(value)
            if group_key not in groups:
                groups[group_key] = []
                order.append(group_key)
            groups[group_key].append(leaf)
    return [(k, groups[k]) for k in order]


def _leaf_has_content(leaf: "Leaf", ctxinfo: dict) -> bool:
    """判断一条条件路径是否真的带有效果或玩家可选项。"""
    collected = Collected()
    scan_calls(leaf.text, collected, ctxinfo,
               {"cond": None, "kind": leaf.kind, "prob": leaf.prob})
    return bool(collected.deltas or collected.unparsed or collected.choices
                or collected.structural)


def _case_position(body: str, body_start: int, key) -> int:
    if not isinstance(key, int):
        return body_start
    m = re.search(r"(?:^|\n)[ \t]*" + str(key) + r"\s*->", body)
    return body_start + (m.end() if m else 0)


def ingest_outing_events(ctx: Ctx) -> dict:
    """导入 OutingEvents.kt 的友人角色事件。"""
    from .umasim import add_name
    rel = REL_OUTING
    _text, clean, comments = _read_source(rel)
    stats = _new_stats()
    for func_name, category, cat_label, phase, chained in FUNC_META:
        span = _function_body(clean, func_name)
        if not span:
            stats["missing"].append(f"{rel}::{func_name}")
            continue
        fn_start, fn_end = span
        for chara, b_start, b_end, branch_text in _chara_branches(clean, fn_start, fn_end):
            add_name(ctx, "friend_chara", chara, "ja", chara, rel,
                     f"L{line_of(clean, b_start) + 1}")
            ctxinfo = {"chara": chara, "helpers": {}}
            leaves: list[Leaf] = []
            decompose(branch_text, [], None, leaves)
            if not chained:
                event_uid = f"umasim-{category}:{chara}"
                event_id = _write_event(
                    ctx, rel, f"{rel.split('/')[-1]}:L{line_of(clean, b_start) + 1}"
                              f"-L{line_of(clean, b_end) + 1} {func_name}/{chara}",
                    event_uid=event_uid, category=category, owner_type="chara",
                    owner_id=chara, owner_name=chara,
                    title=f"{chara}｜{cat_label}",
                    description=_nearest_comment(clean, comments, b_start),
                    phase=phase,
                )
                stats["events"] += 1
                _emit_leaves(ctx, event_id, rel, b_start, clean, leaves, ctxinfo, stats)
                continue

            grouped = _group_by_key(leaves, "step")
            extra = [leaf for key, sub in grouped if key == "any" for leaf in sub
                     if _leaf_has_content(leaf, ctxinfo)]
            step_groups = [(k, s) for k, s in grouped if k != "any"]
            chain_uid = f"umasim-{category}:{chara}"
            if not step_groups:
                step_groups = [("any", leaves)]
                extra = []
            for position, (step, sub) in enumerate(step_groups, start=1):
                combined = list(sub) + extra
                pos = _case_position(branch_text, b_start, step)
                suffix = f":{step}" if isinstance(step, int) else ""
                step_label = f"第 {step} 步" if isinstance(step, int) else "通用"
                event_id = _write_event(
                    ctx, rel,
                    f"{rel.split('/')[-1]}:L{line_of(clean, b_start) + 1}"
                    f"-L{line_of(clean, b_end) + 1} {func_name}/{chara}/step={step}",
                    event_uid=f"{chain_uid}{suffix}", category=category,
                    owner_type="chara", owner_id=chara, owner_name=chara,
                    title=f"{chara}｜{cat_label}（{step_label}）",
                    description=_nearest_comment(clean, comments, pos),
                    chain_uid=chain_uid, chain_index=position, phase=phase,
                )
                stats["events"] += 1
                _emit_leaves(ctx, event_id, rel, pos, clean, combined, ctxinfo, stats)
    return stats


def ingest_scenario_events(ctx: Ctx) -> dict:
    """导入 LArc / UAF / Twinkle Legends 剧本事件。"""
    stats = _new_stats()
    for scenario_key, rel in REL_SCENARIO_EVENTS.items():
        try:
            _text, clean, comments = _read_source(rel)
        except OSError:
            stats["missing"].append(rel)
            continue
        db_key = LEGEND_SCENARIO_KEY if scenario_key == "legend" else scenario_key
        helpers = _collect_helpers(clean)
        ctxinfo = {"chara": None, "scenario": scenario_key, "helpers": helpers}
        file_name = rel.split("/")[-1]
        for func_name, phase, phase_label in SCENARIO_PHASES:
            span = _function_body(clean, func_name)
            if not span:
                continue
            fn_start, fn_end = span
            body = clean[fn_start:fn_end]
            leaves: list[Leaf] = []
            decompose(body, [], None, leaves)
            for turn, sub in _group_by_key(leaves, "turn"):
                pos = _case_position(body, fn_start, turn)
                suffix = f"-t{turn}" if isinstance(turn, int) else "-any"
                comment = _nearest_comment(clean, comments, pos)
                title = comment or f"{scenario_key} {phase_label}"
                event_id = _write_event(
                    ctx, rel,
                    f"{file_name}:L{line_of(clean, pos) + 1} {func_name}/turn={turn}",
                    event_uid=f"umasim-scenario-{scenario_key}-{phase}{suffix}",
                    category=f"scenario_{phase}", owner_type="scenario",
                    owner_id=db_key, owner_name=db_key,
                    title=f"[{phase_label}] {title}",
                    description=comment if comment != title else None,
                    turn=turn if isinstance(turn, int) else None,
                    phase=phase, scenario_key=db_key,
                )
                stats["events"] += 1
                _emit_leaves(ctx, event_id, rel, pos, clean, sub, ctxinfo, stats)
    return stats


def ingest_larc_race_list(ctx: Ctx) -> dict:
    """把 LArc 剧本专属赛程（RaceEntry 列表）存为剧本常量，便于追溯。"""
    rel = REL_SCENARIO_EVENTS["larc"]
    _text, clean, _comments = _read_source(rel)
    entries = []
    for m in re.finditer(r"\bRaceEntry\s*\(", clean):
        close = find_matching(clean, clean.index("(", m.start()))
        if close < 0:
            continue
        args = split_top_args(clean[m.end():close])
        if len(args) < 7:
            continue
        entries.append({
            "turn": _num(_parse_scalar(args[0])),
            "name_ja": args[1].strip('"'),
            "fan_count": _num(_parse_scalar(args[2])),
            "prize": _num(_parse_scalar(args[3])),
            "grade": args[4].replace("RaceGrade.", ""),
            "distance": _num(_parse_scalar(args[5])),
            "ground": args[6].replace("RaceGround.", ""),
            "course_name": args[7].strip('"') if len(args) > 7 else None,
            "raw_line": line_of(clean, m.start()) + 1,
        })
    if not entries:
        return {"constants": 0, "entries": 0}
    raw_id = ctx.raw_id(rel)
    db.upsert(ctx.conn, "scenario_constant", {
        "scenario_key": "larc",
        "source_key": SRC,
        "name": "larc.raceList",
        "kind": "array",
        "value_json": db.jdump(entries),
        "shape": f"[{len(entries)}]",
        "comment": "LArcScenarioEvents.kt 中定义的剧本专属赛程（含凯旋门赏）",
        "raw_file_id": raw_id,
        "raw_locator": f"{rel.split('/')[-1]}:RaceEntry",
        "server": ctx.server(SRC),
        "fetched_at": ctx.fetched_at(SRC),
    }, ["source_key", "name"])
    ctx.mark("scenario_constant", "larc.raceList", SRC, rel, "RaceEntry")
    return {"constants": 1, "entries": len(entries)}


def clear_events(conn) -> None:
    """删除本模块写入的事件数据，保证重复执行幂等。"""
    conn.execute("DELETE FROM row_provenance WHERE table_name='event' AND source_key=?", (SRC,))
    conn.execute("DELETE FROM row_provenance WHERE table_name='scenario_constant' "
                 "AND source_key=?", (SRC,))
    conn.execute("""DELETE FROM state_delta WHERE reward_id IN
                    (SELECT reward_id FROM event_reward WHERE source_key=?)""", (SRC,))
    conn.execute("DELETE FROM event_reward WHERE source_key=?", (SRC,))
    conn.execute("DELETE FROM event_choice WHERE source_key=?", (SRC,))
    conn.execute("DELETE FROM event WHERE source_key=?", (SRC,))
    conn.commit()


def ingest_all(ctx: Ctx) -> dict:
    clear_events(ctx.conn)
    outing = ingest_outing_events(ctx)
    scenario = ingest_scenario_events(ctx)
    races = ingest_larc_race_list(ctx)
    ctx.conn.commit()
    total = {
        "events": outing["events"] + scenario["events"],
        "choices": outing["choices"] + scenario["choices"],
        "rewards": outing["rewards"] + scenario["rewards"],
        "deltas": outing["deltas"] + scenario["deltas"],
        "unparsed": outing["unparsed"] + scenario["unparsed"],
        "missing": outing["missing"] + scenario["missing"],
        "larc_race_entries": races.get("entries", 0),
        "outing": outing,
        "scenario": scenario,
    }
    return total

"""解析 UmaAi/UmaSimulator 的 C++ 常量定义（GameConstants.cpp）。

上游把剧本相关的数值（训练基础值、评分表、剧本资源规则、Link 角色等）写成
`const <type> GameConstants::NAME[dims] = {...};` 形式，并在行尾用中文注释说明含义。
本模块把这类声明抽取为 (name, kind, shape, value, comment)，不执行任何 C++ 语义。
"""
from __future__ import annotations

import json
import re
from typing import Any

_DECL_HEAD = re.compile(
    r"const\s+(?P<type>[\w:<>,\s\+\*&]+?)\s*GameConstants::(?P<name>\w+)\s*"
    r"(?P<dims>(?:\[[^\]]*\])*)\s*=\s*",
)

_NUMBER = re.compile(r"[-+]?\d+\.?\d*(?:[eE][-+]?\d+)?")


def strip_line_comments(text: str) -> str:
    out = []
    for line in text.split("\n"):
        idx = line.find("//")
        if idx >= 0:
            line = line[:idx]
        out.append(line)
    return "\n".join(out)


def _line_start(text: str, pos: int) -> int:
    return text.rfind("\n", 0, pos) + 1


def _read_initializer(text: str, start: int) -> tuple[str, int]:
    """从 start 读取初始化器，返回 (文本, 结束位置)。支持嵌套 {} 与字符串字面量。"""
    i = start
    n = len(text)
    while i < n and text[i] in " \t\r\n":
        i += 1
    if i >= n:
        return "", i
    if text[i] != "{":
        end = text.find(";", i)
        return (text[i:end] if end >= 0 else text[i:]), (end + 1 if end >= 0 else n)
    depth = 0
    j = i
    in_str = False
    while j < n:
        ch = text[j]
        if in_str:
            if ch == "\\":
                j += 2
                continue
            if ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                j += 1
                break
        j += 1
    end = text.find(";", j)
    return text[i:j], (end + 1 if end >= 0 else j)


def _parse_scalar(raw: str) -> tuple[str, Any]:
    raw = raw.strip()
    if raw in ("true", "false"):
        return "bool", raw == "true"
    strings = re.findall(r'"((?:[^"\\]|\\.)*)"', raw)
    if strings:
        return "string", strings[0] if len(strings) == 1 else strings
    m = _NUMBER.fullmatch(raw)
    if m:
        text = m.group(0)
        if re.fullmatch(r"[-+]?\d+", text):
            return "int", int(text)
        return "double", float(text)
    return "expr", raw


def _parse_braces(raw: str) -> Any:
    raw = strip_line_comments(raw).strip()
    if not raw.startswith("{"):
        kind, value = _parse_scalar(raw)
        return value
    inner = raw[1:raw.rfind("}")].strip()
    if not inner:
        return []
    items: list[Any] = []
    depth = 0
    cur = []
    in_str = False
    for ch in inner:
        if in_str:
            cur.append(ch)
            if ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            cur.append(ch)
            continue
        if ch == "{":
            depth += 1
            cur.append(ch)
            continue
        if ch == "}":
            depth -= 1
            cur.append(ch)
            if depth == 0:
                items.append(_parse_braces("".join(cur)))
                cur = []
            continue
        if ch == "," and depth == 0:
            token = "".join(cur).strip()
            if token:
                items.append(_parse_token(token))
            cur = []
            continue
        cur.append(ch)
    token = "".join(cur).strip()
    if token:
        items.append(_parse_token(token))
    return items


def _parse_token(token: str) -> Any:
    if token.startswith("{"):
        return _parse_braces(token)
    _kind, value = _parse_scalar(token)
    return value


def shape_of(dims: str) -> list[Any]:
    return [d if d.isdigit() else d for d in re.findall(r"\[([^\]]*)\]", dims)]


def parse_constants(text: str) -> list[dict]:
    """返回 [{name, ctype, kind, shape, value, comment, raw}]，跳过被注释掉的声明。"""
    results: list[dict] = []
    for m in _DECL_HEAD.finditer(text):
        ls = _line_start(text, m.start())
        prefix = text[ls:m.start()]
        if "//" in prefix:
            continue
        body, end = _read_initializer(text, m.end())
        if not body.strip():
            continue
        line_end = text.find("\n", end - 1)
        tail = text[end:line_end if line_end >= 0 else len(text)]
        cm = re.search(r"//\s*(.*)$", tail)
        comment = cm.group(1).strip() if cm else None
        dims = m.group("dims")
        cleaned = strip_line_comments(body)
        if cleaned.strip().startswith("{"):
            value = _parse_braces(cleaned)
            ctype = m.group("type").strip()
            if "string" in ctype:
                kind = "string_array"
            else:
                kind = "matrix" if cleaned.count("{") > 1 else "array"
        else:
            kind, value = _parse_scalar(cleaned)
            if kind == "string":
                kind = "string"
        results.append({
            "name": m.group("name"),
            "ctype": m.group("type").strip(),
            "kind": kind,
            "shape": shape_of(dims),
            "value": value,
            "comment": comment,
            "raw": cleaned.strip()[:4000],
            "offset": m.start(),
        })
    return results


def parse_total_turn(header_text: str) -> int | None:
    m = re.search(r"const\s+int\s+TOTAL_TURN\s*=\s*(\d+)\s*;", header_text)
    return int(m.group(1)) if m else None


def flatten_matrix(value: Any) -> list[Any]:
    """把任意嵌套列表摊平成一维。"""
    out: list[Any] = []
    stack = [value]
    while stack:
        cur = stack.pop(0)
        if isinstance(cur, list):
            stack = cur + stack
        else:
            out.append(cur)
    return out


def to_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)

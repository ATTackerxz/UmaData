"""编码安全读取工具。

上游数据存在多种编码：umasim 为 UTF-8，UmaAi 的 C++ 源码注释为 GBK，
UmamusumeAutoTrainer 为 UTF-8。统一通过 read_text() 探测。
"""
from __future__ import annotations

import hashlib
import io
import os
import re

_CANDIDATE_ENCODINGS = ("utf-8", "gb18030", "cp932", "utf-16", "latin-1")

KANJI_ONLY_JP = re.compile(r"^[\u4e00-\u9fff\u3000-\u303f]+$")
KANA = re.compile(r"[\u3040-\u30ff]")
CJK = re.compile(r"[\u4e00-\u9fff]")


def detect_encoding(data: bytes) -> str:
    """按候选顺序返回第一个可完整解码的编码；均失败则回退 latin-1。"""
    for enc in _CANDIDATE_ENCODINGS:
        try:
            data.decode(enc)
            return enc
        except (UnicodeDecodeError, LookupError):
            continue
    return "latin-1"


def read_text(path: str, encoding: str | None = None) -> tuple[str, str]:
    """读取文本，返回 (内容, 实际使用的编码)。"""
    with open(path, "rb") as fp:
        data = fp.read()
    enc = encoding or detect_encoding(data)
    text = data.decode(enc, errors="replace")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text, enc


def read_text_best(path: str) -> str:
    return read_text(path)[0]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def script_of(text: str) -> str:
    """粗判文本所属书写系统，仅作为 name_entry.script 的辅助信息。"""
    if not text:
        return "unknown"
    if KANA.search(text):
        return "kana"
    if CJK.search(text):
        return "han"
    if re.fullmatch(r"[\x00-\x7f\s\-()\[\].,'!?&+/%:;]*", text):
        return "latin"
    return "other"


def to_int(value, default=None):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def to_float(value, default=None):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def write_text(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(text)

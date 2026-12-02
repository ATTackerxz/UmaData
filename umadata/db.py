"""SQLite 访问层：连接、批量 upsert、溯源登记、冲突登记。"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from typing import Any, Iterable, Mapping, Sequence

from . import schema
from .paths import DB_PATH


def connect(db_path: str | None = None, create: bool = True) -> sqlite3.Connection:
    path = db_path or DB_PATH
    if create:
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    if create and not os.environ.get("UMADATA_NO_SCHEMA"):
        schema.apply_schema(conn)
    return conn


def reset(db_path: str | None = None) -> sqlite3.Connection:
    """删除并重建数据库，保证 build_db 可重复执行。"""
    path = db_path or DB_PATH
    for suffix in ("", "-wal", "-shm"):
        target = path + suffix
        if os.path.exists(target):
            os.remove(target)
    conn = connect(path, create=True)
    return conn


def qmark(columns: Sequence[str]) -> str:
    return ",".join("?" for _ in columns)


def upsert(conn: sqlite3.Connection, table: str, row: Mapping[str, Any],
           key_columns: Sequence[str]) -> int:
    """按 key_columns 做 INSERT ... ON CONFLICT DO UPDATE，返回 rowid。"""
    cols = list(row.keys())
    values = [row[c] for c in cols]
    conflict_cols = ",".join(key_columns)
    updates = [c for c in cols if c not in key_columns]
    sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({qmark(cols)})"
    sql += f" ON CONFLICT({conflict_cols}) DO UPDATE SET "
    sql += ",".join(f"{c}=excluded.{c}" for c in updates) if updates else f"{cols[0]}={cols[0]}"
    cur = conn.execute(sql, values)
    if cur.lastrowid:
        return cur.lastrowid
    rowid = conn.execute(
        f"SELECT rowid FROM {table} WHERE {conflict_cols.split(',')[0]}=?",
        (row[key_columns[0]],),
    ).fetchone()
    return rowid[0] if rowid else -1


def insert(conn: sqlite3.Connection, table: str, row: Mapping[str, Any]) -> int:
    cols = list(row.keys())
    cur = conn.execute(
        f"INSERT INTO {table} ({','.join(cols)}) VALUES ({qmark(cols)})",
        [row[c] for c in cols],
    )
    return cur.lastrowid


def insert_or_ignore(conn: sqlite3.Connection, table: str, row: Mapping[str, Any]) -> int:
    cols = list(row.keys())
    cur = conn.execute(
        f"INSERT OR IGNORE INTO {table} ({','.join(cols)}) VALUES ({qmark(cols)})",
        [row[c] for c in cols],
    )
    return cur.lastrowid


def executemany(conn: sqlite3.Connection, table: str, rows: Iterable[Mapping[str, Any]],
                key_columns: Sequence[str]) -> int:
    count = 0
    for row in rows:
        upsert(conn, table, row, key_columns)
        count += 1
    return count


def jdump(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z") or time.strftime("%Y-%m-%dT%H:%M:%S")


class ConflictLog:
    """收集跨来源数值冲突，最后统一写入 data_conflict。"""

    def __init__(self) -> None:
        self._items: list[dict] = []
        self._seen: set[tuple] = set()

    def add(self, entity_type: str, entity_id: Any, field: str,
            source_values: Mapping[str, Any], severity: str = "warn",
            resolution: str | None = None, note: str | None = None) -> None:
        key = (entity_type, str(entity_id), field)
        if key in self._seen:
            return
        distinct = {str(v) for v in source_values.values()}
        if len(distinct) <= 1:
            return
        self._seen.add(key)
        self._items.append({
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "field": field,
            "values_json": jdump(source_values),
            "severity": severity,
            "resolution": resolution,
            "note": note,
            "detected_at": now_iso(),
        })

    def flush(self, conn: sqlite3.Connection) -> int:
        for item in self._items:
            insert(conn, "data_conflict", item)
        conn.commit()
        return len(self._items)

    def __len__(self) -> int:
        return len(self._items)

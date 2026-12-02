"""读取 raw/_manifest.json，把数据源与原始文件登记入库，并开启一次 import_run。"""
from __future__ import annotations

import json
import os
import sqlite3

from .. import textutil
from ..db import insert, jdump, now_iso, upsert
from ..paths import MANIFEST_PATH


def load_manifest(path: str | None = None) -> dict:
    target = path or MANIFEST_PATH
    if not os.path.isfile(target):
        raise FileNotFoundError(
            f"未找到原始数据清单 {target}，请先运行 scripts/fetch_sources.py"
        )
    with open(target, encoding="utf-8-sig") as fp:
        return json.load(fp)


def register(conn: sqlite3.Connection, manifest: dict | None = None) -> tuple[int, dict, dict]:
    """登记 source / raw_file，返回 (run_id, source_by_key, rawfile_by_relpath)。"""
    manifest = manifest or load_manifest()
    generated_at = manifest.get("generated_at") or now_iso()

    for src in manifest["sources"]:
        upsert(conn, "source", {
            "source_key": src["key"],
            "name": src.get("name"),
            "kind": src.get("kind"),
            "upstream_url": src.get("upstream"),
            "branch": src.get("branch"),
            "commit_sha": src.get("commit"),
            "version_tag": src.get("version_tag"),
            "license": src.get("license"),
            "license_notes": src.get("license_notes"),
            "server": src.get("server"),
            "data_version": src.get("commit") or src.get("version_tag"),
            "fetched_at": generated_at,
            "notes": jdump({
                "include_patterns": src.get("include_patterns"),
                "archive_sha256": src.get("local_archive_sha256") or src.get("downloaded_sha256"),
                "local_archive": src.get("local_archive"),
                "local_dir": src.get("local_dir"),
                "event_pages": src.get("event_pages"),
                "backend": manifest.get("backend"),
            }),
        }, ["source_key"])

    rawfile_by_path: dict[str, int] = {}
    for item in manifest["files"]:
        rel = item["rel_path"]
        full = os.path.join(os.path.dirname(MANIFEST_PATH), rel)
        encoding = None
        if os.path.isfile(full) and rel.lower().endswith((".txt", ".json", ".md", ".kt", ".csv", ".cpp", ".h", ".py", ".lua")):
            encoding = textutil.detect_encoding(open(full, "rb").read(1 << 16))
        row = {
            "source_key": item["source_key"],
            "rel_path": rel,
            "sha256": item["sha256"],
            "bytes": item["bytes"],
            "encoding": encoding,
            "fetched_at": item.get("fetched_at") or generated_at,
        }
        existing = conn.execute(
            "SELECT raw_file_id FROM raw_file WHERE rel_path=?", (rel,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE raw_file SET source_key=?, sha256=?, bytes=?, encoding=?, fetched_at=? "
                "WHERE raw_file_id=?",
                (row["source_key"], row["sha256"], row["bytes"], row["encoding"],
                 row["fetched_at"], existing["raw_file_id"]),
            )
            rawfile_by_path[rel] = existing["raw_file_id"]
        else:
            rawfile_by_path[rel] = insert(conn, "raw_file", row)

    run_id = insert(conn, "import_run", {
        "started_at": now_iso(),
        "script": "scripts/build_db.py",
        "args_json": jdump({"backend": manifest.get("backend"), "mirror": manifest.get("mirror")}),
        "status": "running",
    })
    conn.commit()

    source_by_key = {s["key"]: s for s in manifest["sources"]}
    return run_id, source_by_key, rawfile_by_path


def finish_run(conn: sqlite3.Connection, run_id: int, status: str = "ok",
               message: str | None = None) -> None:
    conn.execute(
        "UPDATE import_run SET finished_at=?, status=?, message=? WHERE run_id=?",
        (now_iso(), status, message, run_id),
    )
    conn.commit()


class Ctx:
    """导入上下文：集中提供 source/raw_file/溯源查询，避免各模块重复拼路径。"""

    def __init__(self, conn: sqlite3.Connection, run_id: int,
                 source_by_key: dict, rawfile_by_path: dict) -> None:
        self.conn = conn
        self.run_id = run_id
        self.sources = source_by_key
        self.rawfile_by_path = rawfile_by_path

    def source(self, key: str) -> dict:
        return self.sources[key]

    def server(self, key: str) -> str:
        return self.sources[key].get("server") or "unknown"

    def fetched_at(self, key: str) -> str:
        return self.sources[key].get("fetched_at") or now_iso()

    def raw_id(self, rel_path: str) -> int | None:
        return self.rawfile_by_path.get(rel_path.replace("\\", "/"))

    def mark(self, table: str, row_key: str, source_key: str, rel_path: str | None = None,
             raw_locator: str | None = None, cross_validated: int = 0) -> None:
        upsert(self.conn, "row_provenance", {
            "table_name": table,
            "row_key": str(row_key),
            "run_id": self.run_id,
            "source_key": source_key,
            "raw_file_id": self.raw_id(rel_path) if rel_path else None,
            "raw_locator": raw_locator,
            "server": self.server(source_key),
            "fetched_at": self.fetched_at(source_key),
            "cross_validated": cross_validated,
        }, ["table_name", "row_key", "source_key"])

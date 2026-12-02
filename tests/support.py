"""测试公共设施：仓库定位、脚本模块加载、共享临时数据库构建。

约定：
- 不联网；只读 ``raw/`` 与仓库内代码。
- ``raw/`` 未就绪（未执行 ``scripts/fetch_sources.py``）时，需要数据库的用例
  以 skip 结束而非 fail，保证纯代码环境也能跑通测试。
- 同一次测试进程内共享一份临时库，避免重复构建。
"""
from __future__ import annotations

import importlib.util
import os
import sqlite3
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
for _path in (REPO_ROOT, TESTS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import _bootstrap  # noqa: E402,F401  必须早于 unittest：为精简解释器装载兼容层
import unittest  # noqa: E402

from umadata import paths  # noqa: E402

RAW_READY = os.path.isfile(paths.MANIFEST_PATH)

_DB_CACHE: dict = {}
_MODULE_CACHE: dict = {}


def load_script(name: str):
    """把 ``scripts/<name>.py`` 作为模块加载（scripts 目录不是包）。"""
    if name in _MODULE_CACHE:
        return _MODULE_CACHE[name]
    path = os.path.join(REPO_ROOT, "scripts", f"{name}.py")
    module_name = f"umadata_script_{name}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    _MODULE_CACHE[name] = module
    return module


def temp_dir() -> str:
    """临时库目录，可用环境变量 ``UMDATA_TEST_TMP`` 覆盖。"""
    root = os.environ.get("UMADATA_TEST_TMP") or os.path.join(
        tempfile.gettempdir(), "umadata_tests")
    os.makedirs(root, exist_ok=True)
    return root


def build_db(tag: str = "shared") -> str:
    """构建（或复用）临时数据库并返回路径；``raw/`` 缺失时 skip 当前用例。"""
    if not RAW_READY:
        raise unittest.SkipTest(f"缺少 {paths.MANIFEST_PATH}，无法构建测试数据库")
    cached = _DB_CACHE.get(tag)
    if cached and os.path.isfile(cached):
        return cached
    db_path = os.path.join(temp_dir(), f"umadata_{tag}.db")
    load_script("build_db").build(db_path, verbose=False)
    _DB_CACHE[tag] = db_path
    return db_path


def open_db(tag: str = "shared") -> sqlite3.Connection:
    """返回构建好的临时库连接（Row 工厂）；调用方负责 close。"""
    conn = sqlite3.connect(build_db(tag))
    conn.row_factory = sqlite3.Row
    return conn


def scalar(conn: sqlite3.Connection, sql: str, params=(), default=None):
    row = conn.execute(sql, params).fetchone()
    return default if row is None else row[0]
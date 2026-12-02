"""仓库路径常量与运行时引导（ResolvePython 等受限解释器不会自动把仓库根加入 sys.path）。"""
from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(REPO_ROOT, "raw")
REPORT_DIR = os.path.join(REPO_ROOT, "reports")
DB_PATH = os.path.join(REPO_ROOT, "UmaData.db")
MANIFEST_PATH = os.path.join(RAW_DIR, "_manifest.json")


def bootstrap() -> None:
    """把仓库根加入 sys.path，使 `import umadata` 在任意解释器下都能工作。"""
    if REPO_ROOT not in sys.path:
        sys.path.insert(0, REPO_ROOT)


def raw(*parts: str) -> str:
    return os.path.join(RAW_DIR, *parts)


def report(*parts: str) -> str:
    return os.path.join(REPORT_DIR, *parts)

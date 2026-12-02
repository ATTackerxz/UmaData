"""测试引导：为缺失 unittest 的精简解释器装载兼容层。

在完整 CPython 上本模块不做任何事；在 DaVinci ResolvePython 这类剔除了
标准库 unittest 的发行版上，它把 ``tests/_unittest_shim.py`` 注册为
``sys.modules['unittest']``，使测试代码可以照常 ``import unittest``。

约束：任何测试模块都必须**先导入本模块、再导入 unittest**。
``scripts/run_tests.py`` 会主动调用 :func:`install`。
"""
from __future__ import annotations

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHIM_PATH = os.path.join(HERE, "_unittest_shim.py")

#: 'stdlib' | 'shim' | None（尚未安装）
installed_from = None


def install() -> str:
    """确保 ``import unittest`` 可用，返回实际来源。"""
    global installed_from
    if installed_from:
        return installed_from
    if "unittest" in sys.modules:
        installed_from = "stdlib"
        return installed_from
    try:
        found = importlib.util.find_spec("unittest") is not None
    except (ImportError, ValueError):
        found = False
    if found:
        import unittest  # noqa: F401
        installed_from = "stdlib"
        return installed_from
    if not os.path.isfile(SHIM_PATH):
        raise RuntimeError(f"解释器无 unittest 且缺少兼容层 {SHIM_PATH}")
    spec = importlib.util.spec_from_file_location("unittest", SHIM_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["unittest"] = module
    spec.loader.exec_module(module)
    installed_from = "shim"
    return installed_from


install()
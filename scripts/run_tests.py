"""运行 UmaData 单元测试。

DaVinci ResolvePython 这类精简发行版剔除了标准库 unittest，此时不能直接用
``python -m unittest discover``；本脚本会按需装载 ``tests/_unittest_shim.py`` 兼容层，
再执行发现与运行。在完整 CPython 下走真实 unittest，兼容层不加载。

用法::

    $env:PYTHONIOENCODING='utf-8'
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts\\run_tests.py
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts\\run_tests.py -v
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts\\run_tests.py -p test_query.py
    & 'E:\\Davinci\\ResolvePython\\ResolvePython.exe' scripts\\run_tests.py --list
"""
from __future__ import annotations

import argparse
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS_DIR = os.path.join(REPO_ROOT, "tests")
for _path in (REPO_ROOT, TESTS_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import _bootstrap  # noqa: E402
import unittest  # noqa: E402


def collect(pattern: str):
    loader = unittest.TestLoader()
    return loader.discover(TESTS_DIR, pattern=pattern, top_level_dir=REPO_ROOT)


def flatten(suite):
    """递归展开嵌套 TestSuite，兼容真实 unittest（其 TestSuite 无 __len__）。"""
    for item in suite:
        if hasattr(item, "__iter__") and not hasattr(item, "id"):
            yield from flatten(item)
        else:
            yield item


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="运行 UmaData 单元测试")
    parser.add_argument("-p", "--pattern", default="test_*.py",
                        help="测试文件匹配模式（默认 test_*.py）")
    parser.add_argument("-v", "--verbose", action="store_true", help="逐用例输出")
    parser.add_argument("--list", action="store_true", help="只列出发现的用例")
    args = parser.parse_args(argv)

    source = _bootstrap.installed_from
    suite = collect(args.pattern)
    cases = list(flatten(suite))
    total = len(cases)
    if args.list:
        print(f"unittest 来源={source}；发现 {total} 个用例：")
        for test in cases:
            print(f"  {test.id()}")
        return 0
    print(f"unittest 来源={source}；发现 {total} 个用例，开始执行…")
    result = unittest.TextTestRunner(
        stream=sys.stdout, verbosity=2 if args.verbose else 1).run(suite)
    return 0 if result.wasSuccessful else 1


if __name__ == "__main__":
    sys.exit(main())
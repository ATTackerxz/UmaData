"""最小 unittest 兼容层。

背景：本机唯一可用的解释器 DaVinci ResolvePython（CPython 3.14.4）是精简发行版，
其 ``lib/python314.zip`` 中**不含 unittest**（实测 0 个 unittest 条目），且系统没有
其他 Python。为了让同一份测试既能用标准 ``python -m unittest`` 运行、也能在本机
受限解释器下运行，这里以标准库 unittest 的公开 API 为契约实现一个最小子集。

仅在真实 unittest 不可用时由 ``tests/_bootstrap.py`` 注册为 ``sys.modules['unittest']``；
完整 CPython 环境下本模块不会被加载。

实现范围：TestCase 常用断言、SkipTest、skip/skipIf/skipUnless、setUpClass 分组执行、
TestResult / TextTestRunner / TestLoader / main()。
未实现（本项目测试不依赖）：subTest 的失败隔离、expectedFailure 语义细分、
pytest 风格 fixture、并发执行、doctest 集成。
"""
from __future__ import annotations

import importlib
import os
import re
import sys
import traceback

__all__ = [
    "TestCase", "SkipTest", "TestResult", "TextTestRunner", "TestLoader",
    "TestSuite", "defaultTestLoader", "main", "skip", "skipIf", "skipUnless",
    "loadTestsFromModule", "expectedFailure",
]

__version__ = "1.1.0"
__unittest = True


class SkipTest(Exception):
    """用例主动跳过。"""


class _SubTestContext:
    """subTest 的最小实现：不隔离失败，异常按普通失败向上抛出。"""

    def __init__(self, case, params):
        self.case = case
        self.params = params

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _AssertRaisesContext:
    def __init__(self, expected, case, regex=None):
        self.expected = expected
        self.case = case
        self.regex = regex
        self.exception = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            name = getattr(self.expected, "__name__", str(self.expected))
            raise self.case.failureException(f"{name} not raised")
        if not issubclass(exc_type, self.expected):
            return False
        text = str(exc)
        if self.regex is not None and not re.search(self.regex, text):
            raise self.case.failureException(
                f"异常信息 {text!r} 不匹配正则 {self.regex!r}") from exc
        self.exception = exc
        return True


def _fmt(value, limit: int = 400) -> str:
    try:
        text = repr(value)
    except Exception:
        text = object.__repr__(value)
    return text if len(text) <= limit else text[:limit] + "..."


class TestCase:
    """与 unittest.TestCase 断言 API 兼容的最小子集。"""

    maxDiff = 1600
    failureException = AssertionError

    def __init__(self, methodName: str = "runTest"):
        self._testMethodName = methodName
        self._cleanups: list = []

    # ------------------------------------------------------------ 元信息
    def id(self) -> str:
        return f"{type(self).__module__}.{type(self).__qualname__}.{self._testMethodName}"

    def shortDescription(self):
        doc = getattr(self, self._testMethodName, None).__doc__
        if not doc:
            return None
        lines = [ln.strip() for ln in doc.strip().splitlines() if ln.strip()]
        return lines[0] if lines else None

    def __repr__(self) -> str:
        return f"<{type(self).__name__} testMethod={self._testMethodName}>"

    def __str__(self) -> str:
        return f"{self._testMethodName} ({type(self).__module__}.{type(self).__qualname__})"

    def __call__(self, result=None):
        return self.run(result)

    def addCleanup(self, fn, *args, **kwargs):
        self._cleanups.append((fn, args, kwargs))

    def _doCleanups(self) -> None:
        while self._cleanups:
            fn, args, kwargs = self._cleanups.pop()
            fn(*args, **kwargs)

    def debug(self):
        self.setUp()
        getattr(self, self._testMethodName)()
        self.tearDown()

    # ------------------------------------------------------------ 生命周期
    def setUp(self) -> None:
        pass

    def tearDown(self) -> None:
        pass

    @classmethod
    def setUpClass(cls) -> None:
        pass

    @classmethod
    def tearDownClass(cls) -> None:
        pass

    def subTest(self, *args, **kwargs):
        return _SubTestContext(self, kwargs)

    def skipTest(self, reason: str):
        raise SkipTest(reason)

    def fail(self, msg=None):
        raise self.failureException(msg or "失败")

    # ------------------------------------------------------------ 通用断言
    def _fail(self, standard: str, msg):
        raise self.failureException(standard if msg is None else f"{msg}\n{standard}")

    def assertTrue(self, expr, msg=None):
        if not expr:
            self._fail(f"表达式不为真：{_fmt(expr)}", msg)

    def assertFalse(self, expr, msg=None):
        if expr:
            self._fail(f"表达式不为假：{_fmt(expr)}", msg)

    def assertEqual(self, first, second, msg=None):
        if not first == second:
            # 与标准库一致，不假设哪一侧是期望值，避免调用顺序造成歧义
            detail = f"{_fmt(first)} != {_fmt(second)}"
            if isinstance(first, str) and isinstance(second, str) \
                    and first[:200] == second[:200]:
                detail += f"（长度 {len(first)} vs {len(second)}）"
            self._fail(detail, msg)

    def assertNotEqual(self, first, second, msg=None):
        if first == second:
            self._fail(f"不应相等，但都是 {_fmt(first)}", msg)

    def assertIs(self, first, second, msg=None):
        if first is not second:
            self._fail(f"不是同一对象：{_fmt(first)} / {_fmt(second)}", msg)

    def assertIsNot(self, first, second, msg=None):
        if first is second:
            self._fail(f"应为不同对象，但同为 {_fmt(first)}", msg)

    def assertIsNone(self, obj, msg=None):
        if obj is not None:
            self._fail(f"期望 None，实际 {_fmt(obj)}", msg)

    def assertIsNotNone(self, obj, msg=None):
        if obj is None:
            self._fail("期望非 None，实际为 None", msg)

    def assertIn(self, member, container, msg=None):
        if member not in container:
            self._fail(f"{_fmt(member)} 不在 {_fmt(container)} 中", msg)

    def assertNotIn(self, member, container, msg=None):
        if member in container:
            self._fail(f"{_fmt(member)} 不应出现在 {_fmt(container)} 中", msg)

    def assertIsInstance(self, obj, cls, msg=None):
        if not isinstance(obj, cls):
            self._fail(f"{_fmt(obj)} 不是 {cls} 的实例（实际 {type(obj).__name__}）", msg)

    def assertNotIsInstance(self, obj, cls, msg=None):
        if isinstance(obj, cls):
            self._fail(f"{_fmt(obj)} 不应是 {cls} 的实例", msg)

    def _compare(self, left, right, op, msg):
        if not op(left, right):
            self._fail(f"比较失败：{_fmt(left)} 与 {_fmt(right)}", msg)

    def assertGreater(self, a, b, msg=None):
        self._compare(a, b, lambda x, y: x > y, msg or f"期望 {a!r} > {b!r}")

    def assertGreaterEqual(self, a, b, msg=None):
        self._compare(a, b, lambda x, y: x >= y, msg or f"期望 {a!r} >= {b!r}")

    def assertLess(self, a, b, msg=None):
        self._compare(a, b, lambda x, y: x < y, msg or f"期望 {a!r} < {b!r}")

    def assertLessEqual(self, a, b, msg=None):
        self._compare(a, b, lambda x, y: x <= y, msg or f"期望 {a!r} <= {b!r}")

    def assertAlmostEqual(self, first, second, places: int = 7, msg=None, delta=None):
        if delta is None:
            if round(abs(second - first), places) != 0:
                self._fail(f"{first!r} != {second!r}（保留 {places} 位）", msg)
        elif abs(second - first) > delta:
            self._fail(f"{first!r} != {second!r}（容差 {delta}）", msg)

    assertAlmostEquals = assertAlmostEqual

    def assertSequenceEqual(self, seq1, seq2, msg=None, seq_type=None):
        self.assertEqual(list(seq1), list(seq2), msg)

    def assertListEqual(self, list1, list2, msg=None):
        self.assertIsInstance(list1, list, msg)
        self.assertEqual(list1, list2, msg)

    def assertTupleEqual(self, t1, t2, msg=None):
        self.assertEqual(tuple(t1), tuple(t2), msg)

    def assertSetEqual(self, s1, s2, msg=None):
        self.assertEqual(set(s1), set(s2), msg)

    def assertDictEqual(self, d1, d2, msg=None):
        self.assertIsInstance(d1, dict, msg)
        self.assertEqual(d1, d2, msg)

    def assertCountEqual(self, first, second, msg=None):
        self.assertEqual(sorted(map(repr, first)), sorted(map(repr, second)), msg)

    def assertRaises(self, expected, callable_obj=None, *args, **kwargs):
        ctx = _AssertRaisesContext(expected, self)
        if callable_obj is None:
            return ctx
        with ctx:
            callable_obj(*args, **kwargs)
        return ctx.exception

    def assertRaisesRegex(self, expected, regex, callable_obj=None, *args, **kwargs):
        ctx = _AssertRaisesContext(expected, self, regex)
        if callable_obj is None:
            return ctx
        with ctx:
            callable_obj(*args, **kwargs)
        return ctx.exception

    assertRaisesRegexp = assertRaisesRegex

    # ------------------------------------------------------------ 执行
    def run(self, result=None):
        result = result if result is not None else TestResult()
        method = getattr(self, self._testMethodName, None)
        if method is None:
            raise AttributeError(f"{type(self).__name__} 无测试方法 {self._testMethodName}")
        skip_flag = getattr(method, "__unittest_skip__", False) or \
            getattr(type(self), "__unittest_skip__", False)
        if skip_flag:
            reason = getattr(method, "__unittest_skip_why__", "") or \
                getattr(type(self), "__unittest_skip_why__", "")
            result.addSkip(self, reason)
            return result
        result.startTest(self)
        try:
            try:
                self.setUp()
            except SkipTest as exc:
                result.addSkip(self, str(exc))
                return result
            try:
                method()
            except SkipTest as exc:
                result.addSkip(self, str(exc))
            except self.failureException:
                result.addFailure(self, sys.exc_info())
            except Exception:
                result.addError(self, sys.exc_info())
            finally:
                try:
                    self.tearDown()
                except Exception:
                    result.addError(self, sys.exc_info())
                try:
                    self._doCleanups()
                except Exception:
                    result.addError(self, sys.exc_info())
        finally:
            result.stopTest(self)
        return result


class TestResult:
    def __init__(self):
        self.testsRun = 0
        self.failures: list = []
        self.errors: list = []
        self.skipped: list = []
        self.expectedFailures: list = []
        self.unexpectedSuccesses: list = []
        self._mirror = None

    # -- 兼容 unittest 的回调签名
    def startTest(self, test):
        pass

    def stopTest(self, test):
        pass

    def addSuccess(self, test):
        pass

    def addFailure(self, test, err):
        self.failures.append((test, self._exc_text(err)))

    def addError(self, test, err):
        self.errors.append((test, self._exc_text(err)))

    def addSkip(self, test, reason):
        self.skipped.append((test, reason))

    def addExpectedFailure(self, test, err):
        self.expectedFailures.append((test, self._exc_text(err)))

    def addUnexpectedSuccess(self, test):
        self.unexpectedSuccesses.append((test, None))

    @staticmethod
    def _exc_text(err) -> str:
        if isinstance(err, tuple) and len(err) == 3:
            return "".join(traceback.format_exception(err[0], err[1], err[2]))
        return str(err)

    @property
    def wasSuccessful(self) -> bool:
        return not self.failures and not self.errors


def _flatten(items):
    """递归展开嵌套 TestSuite，只产出 TestCase 实例。"""
    for item in items:
        if isinstance(item, TestSuite):
            yield from _flatten(item._tests)
        elif isinstance(item, TestCase):
            yield item
        else:
            yield item


class TestSuite:
    """按类分组的用例容器，执行时负责 setUpClass / tearDownClass。

    与标准库不同：迭代与计数都会递归展开嵌套 suite，方便 runner 直接统计用例数。
    """

    def __init__(self, tests=()):
        self._tests = list(tests)

    def addTest(self, test):
        self._tests.append(test)

    def addTests(self, tests):
        self._tests.extend(tests)

    def __iter__(self):
        return _flatten(self._tests)

    def __len__(self):
        return sum(1 for _ in _flatten(self._tests))

    def countTestCases(self) -> int:
        return len(self)

    def run(self, result=None, _grouped=True):
        result = result if result is not None else TestResult()
        for cls, tests in _grouped(self):
            try:
                cls.setUpClass()
            except SkipTest as exc:
                for test in tests:
                    result.testsRun += 1
                    result.addSkip(test, str(exc))
                continue
            except Exception:
                for test in tests:
                    result.testsRun += 1
                    result.addError(test, sys.exc_info())
                continue
            try:
                for test in tests:
                    result.testsRun += 1
                    test.run(result)
            finally:
                try:
                    cls.tearDownClass()
                except Exception:
                    result.addError(tests[-1] if tests else cls, sys.exc_info())
        return result

    def __call__(self, result=None):
        return self.run(result)


class TestLoader:
    testMethodPrefix = "test"
    sortTestMethodsUsing = staticmethod(lambda a, b: (a > b) - (a < b))

    def getTestCaseNames(self, testCaseClass):
        names = [n for n in dir(testCaseClass)
                 if n.startswith(self.testMethodPrefix)
                 and callable(getattr(testCaseClass, n))]
        names.sort(key=lambda n: (getattr(testCaseClass, n).__code__.co_firstlineno, n))
        return names

    def loadTestsFromTestCase(self, testCaseClass):
        return TestSuite([testCaseClass(name) for name in self.getTestCaseNames(testCaseClass)])

    def loadTestsFromModule(self, module, *args, **kwargs):
        suites = []
        for name in sorted(vars(module)):
            obj = getattr(module, name)
            if isinstance(obj, type) and issubclass(obj, TestCase) \
                    and obj.__module__ == getattr(module, "__name__", None):
                suites.append(self.loadTestsFromTestCase(obj))
        return TestSuite(suites)

    def discover(self, start_dir, pattern="test*.py", top_level_dir=None):
        start_dir = os.path.abspath(start_dir)
        top = os.path.abspath(top_level_dir or start_dir)
        for entry in (top, start_dir):
            if entry not in sys.path:
                sys.path.insert(0, entry)
        suites = []
        for fname in sorted(os.listdir(start_dir)):
            if not re.match(pattern.replace(".", r"\.").replace("*", ".*"), fname):
                continue
            if not fname.endswith(".py"):
                continue
            mod_name = fname[:-3]
            module = importlib.import_module(mod_name)
            suites.append(self.loadTestsFromModule(module))
        return TestSuite(suites)


loadTestsFromModule = TestLoader().loadTestsFromModule
defaultTestLoader = TestLoader()


class TextTestRunner:
    def __init__(self, stream=None, verbosity: int = 1, descriptions: bool = True):
        self.stream = stream if stream is not None else sys.stderr
        self.verbosity = verbosity
        self.descriptions = descriptions

    def _describe(self, test) -> str:
        desc = test.shortDescription() if self.descriptions else None
        base = test.id()
        return f"{base} — {desc}" if desc else base

    def run(self, suite) -> TestResult:
        result = TestResult()
        total = len(suite)
        done = 0
        for cls, tests in _grouped(suite):
            try:
                cls.setUpClass()
            except SkipTest as exc:
                for test in tests:
                    result.testsRun += 1
                    result.addSkip(test, str(exc))
                    self._line(f"[SKIP] {self._describe(test)}：{exc}")
                continue
            except Exception:
                for test in tests:
                    result.testsRun += 1
                    result.addError(test, sys.exc_info())
                    self._line(f"[ERR ] {self._describe(test)}")
                continue
            try:
                for test in tests:
                    done += 1
                    result.testsRun += 1
                    before = (len(result.failures), len(result.errors),
                              len(result.skipped))
                    test.run(result)
                    after = (len(result.failures), len(result.errors),
                             len(result.skipped))
                    mark = "ok"
                    if after[2] > before[2]:
                        mark = f"SKIP（{result.skipped[-1][1]}）"
                    elif after[1] > before[1]:
                        mark = "ERROR"
                    elif after[0] > before[0]:
                        mark = "FAIL"
                    if self.verbosity > 1 or mark != "ok":
                        self._line(f"[{done}/{total}] {mark:6s} {self._describe(test)}")
                    elif self.verbosity == 1:
                        self.stream.write(".")
                        self.stream.flush()
            finally:
                try:
                    cls.tearDownClass()
                except Exception:
                    result.addError(tests[-1], sys.exc_info())
        if self.verbosity == 1:
            self.stream.write("\n")
        self._report(result)
        return result

    def _line(self, text: str) -> None:
        self.stream.write(text + "\n")
        self.stream.flush()

    def _report(self, result: TestResult) -> None:
        for title, items in (("FAIL", result.failures), ("ERROR", result.errors)):
            for test, text in items:
                self._line("=" * 70)
                self._line(f"{title}: {test.id()}")
                self._line("-" * 70)
                self._line(text.rstrip())
        self._line("-" * 70)
        self._line(f"运行 {result.testsRun} 个用例："
                   f"失败 {len(result.failures)}，错误 {len(result.errors)}，"
                   f"跳过 {len(result.skipped)}")
        for test, reason in result.skipped:
            self._line(f"  [SKIP] {test.id()}：{reason}")
        self._line("结果：" + ("OK" if result.wasSuccessful else "FAILED"))


def _grouped(suite):
    """把用例按测试类分组，保持首次出现顺序。"""
    items = suite._tests if isinstance(suite, TestSuite) else list(suite)
    groups: list = []
    index: dict = {}
    for test in _flatten(items):
        cls = type(test)
        if cls not in index:
            index[cls] = len(groups)
            groups.append((cls, []))
        groups[index[cls]][1].append(test)
    return groups


def skip(reason: str):
    def deco(obj):
        if isinstance(obj, type):
            obj.__unittest_skip__ = True
            obj.__unittest_skip_why__ = reason
            return obj
        obj.__unittest_skip__ = True
        obj.__unittest_skip_why__ = reason
        return obj
    return deco


def skipIf(condition, reason: str):
    return skip(reason) if condition else (lambda obj: obj)


def skipUnless(condition, reason: str):
    return skip(reason) if not condition else (lambda obj: obj)


def expectedFailure(fn):
    fn.__unittest_expecting_failure__ = True
    return fn


def main(module=None, argv=None, verbosity: int = 1):
    """模块级入口，等价于 ``if __name__ == '__main__': unittest.main()``。"""
    if module is None:
        module = sys._getframe(1).f_globals
    if isinstance(module, dict):
        module = sys.modules.get(module.get("__name__"), None) or _ModuleProxy(module)
    argv = list(argv or sys.argv)
    if "-v" in argv or "--verbose" in argv:
        verbosity = 2
    loader = TestLoader()
    suite = loader.loadTestsFromModule(module)
    result = TextTestRunner(verbosity=verbosity).run(suite)
    return 0 if result.wasSuccessful else 1


class _ModuleProxy:
    def __init__(self, mapping: dict):
        self.__dict__.update(mapping)
        self.__name__ = mapping.get("__name__", "__main__")
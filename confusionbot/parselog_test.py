from parselog import TestOutcome, TestResult, RunResult
from typing import Generic, TypeVar
import abc
import unittest
import dataclasses
import warnings

T = TypeVar("T")

class BaseTest:
    class ParseTypology(unittest.TestCase, Generic[T], abc.ABC):
        
        @abc.abstractmethod
        def parse(self, input:str) -> T: ...

        @property
        @abc.abstractmethod
        def paratypes(self) -> list[tuple[str, T]]: ...

        @property
        @abc.abstractmethod
        def contratypes(self) -> list[tuple[str, type[BaseException]]]: ...

        def assertDataclassesEqual(self, first, second, *a, **k):
            with self.subTest("dataclass equality") as stequals:
                self.assertEqual(first, second, *a, **k)
                return
            with self.subTest("dataclass type") as stisinstance:
                self.assertIsInstance(first, type(second), *a, **k)
            with self.subTest("dataclass content"):
                self.assertDictEqual(dataclasses.asdict(first), dataclasses.asdict(second), *a, **k)

        def test_paratypes(self):
            self.maxDiff = 2000
            if len(self.paratypes) == 0:
                self.skipTest("no paratypes")
            for input, expected in self.paratypes:
                with self.subTest("paratype", input=input):
                    actual = self.parse(input)
                    self.assertDataclassesEqual(actual, expected)
        
        def test_contratypes(self):
            self.maxDiff = 2000
            if len(self.contratypes) == 0:
                self.skipTest("no contratypes")
            for input, expected_exception in self.contratypes:
                with self.subTest("contratype", input=input):
                    with self.assertRaises(expected_exception):
                        self.parse(input)



class TestResultTest(BaseTest.ParseTypology):
    parse = TestResult.parse
    paratypes = [
        ("pass  basics/builtin_override.py ",                            TestResult(outcome=TestOutcome.PASS, test="basics/builtin_override.py",  )                                ),
        ("skip  basics/namedtuple_asdict.py ",                           TestResult(outcome=TestOutcome.SKIP, test="basics/namedtuple_asdict.py", )                                ),
        ("pass  extmod/machine1.py (unittest: 3 ran) ",                  TestResult(outcome=TestOutcome.PASS, test="extmod/machine1.py",          unittest_ran=3)                  ),
        ("pass  micropython/class_del.py (unittest: 6 ran, 1 skipped) ", TestResult(outcome=TestOutcome.PASS, test="micropython/class_del.py",    unittest_ran=6, unittest_skipped=1) ),
        ("FAIL  thread/stress_aes.py ",                                  TestResult(outcome=TestOutcome.FAIL, test="thread/stress_aes.py",        )                                ),
    ]
    contratypes = [
        ("pass",                                 TestResult.NotValid),
        ("PASS  basics/builtin_override.py ",    TestResult.NotValid),
        ("skip",                                 TestResult.NotValid),
        ("SKIP  basics/namedtuple_asdict.py ",   TestResult.NotValid),
        ("fail  thread/stress_aes.py ",          TestResult.NotValid),
        ("FAIL",                                 TestResult.NotValid),
    ]


class RunResultTest(BaseTest.ParseTypology):
    def setUp(self):
        warnings.filterwarnings(action="ignore", category=RunResult.LinesSkipped)
        return super().setUp()
    
    parse = RunResult.parse
    paratypes = [(
        """\
Run source tools/ci.sh && ci_unix_standard_run_tests
  source tools/ci.sh && ci_unix_standard_run_tests
  shell: /usr/bin/bash -e {0}
make: Entering directory '/home/runner/work/micropython/micropython/ports/unix'
Use make V=1 or set BUILD_VERBOSE in your environment to increase build verbosity.
ulimit -n 1024 && cd /home/anson/mpy/micropython/tests && MICROPY_MICROPYTHON='/home/anson/mpy/micropython/ports/unix/build-USER/micropython' ./run-tests.py --result-dir /home/anson/mpy/micropython/tests/results/unix-USER -i basics/class
platform=linux arch=x64 thread=unsafe float=64-bit unicode
pass  basics/class2.py 
pass  basics/class_inherit1.py 
pass  basics/class_setname_hazard.py 
3 tests performed (3 individual testcases)
3 tests passed
""",
        RunResult(
            cmdline = "ulimit -n 1024 && cd /home/anson/mpy/micropython/tests && MICROPY_MICROPYTHON='/home/anson/mpy/micropython/ports/unix/build-USER/micropython' ./run-tests.py --result-dir /home/anson/mpy/micropython/tests/results/unix-USER -i basics/class",
            platform = "platform=linux arch=x64 thread=unsafe float=64-bit unicode",
            tests = [
                TestResult(outcome=TestOutcome.PASS, test="basics/class2.py",),
                TestResult(outcome=TestOutcome.PASS, test="basics/class_inherit1.py",),
                TestResult(outcome=TestOutcome.PASS, test="basics/class_setname_hazard.py"),
            ],
            n_performed = 3,
            n_testcases = 3,
            n_passed = 3,
            n_skipped = 0,
            tests_skipped = [],
            n_failed = 0,
            tests_failed = [],
        )
    ),(
        """\
cd ../../tests && MICROPY_MICROPYTHON=../ports/unix/build-coverage/micropython ./run-tests.py
platform=linux arch=x64 thread=unsafe float=64-bit unicode
pass  basics/builtin_override.py 
skip  basics/namedtuple_asdict.py 
pass  extmod/machine1.py (unittest: 3 ran) 
pass  micropython/class_del.py (unittest: 6 ran, 1 skipped) 
FAIL  thread/stress_aes.py 
5 tests performed (12345 individual testcases)
3 tests passed
1 tests skipped: basics/namedtuple_asdict.py 
1 tests failed: thread/stress_aes.py 
""",
        RunResult(
            cmdline = "cd ../../tests && MICROPY_MICROPYTHON=../ports/unix/build-coverage/micropython ./run-tests.py",
            platform = "platform=linux arch=x64 thread=unsafe float=64-bit unicode",
            tests = [
                TestResult(outcome=TestOutcome.PASS, test="basics/builtin_override.py",  ),
                TestResult(outcome=TestOutcome.SKIP, test="basics/namedtuple_asdict.py", ),
                TestResult(outcome=TestOutcome.PASS, test="extmod/machine1.py",          unittest_ran=3),
                TestResult(outcome=TestOutcome.PASS, test="micropython/class_del.py",    unittest_ran=6, unittest_skipped=1),
                TestResult(outcome=TestOutcome.FAIL, test="thread/stress_aes.py",        ),
            ],
            n_performed = 5,
            n_testcases = 12345,
            n_passed = 3,
            n_skipped = 1,
            tests_skipped = ["basics/namedtuple_asdict.py"],
            n_failed = 1,
            tests_failed = ["thread/stress_aes.py"],
        )
    ),(
        """\
Run source tools/ci.sh && ci_unix_standard_run_tests
  source tools/ci.sh && ci_unix_standard_run_tests
  shell: /usr/bin/bash -e {0}
make: Entering directory '/home/runner/work/micropython/micropython/ports/unix'
Use make V=1 or set BUILD_VERBOSE in your environment to increase build verbosity.
ulimit -n 1024 && cd /home/anson/mpy/micropython/tests && MICROPY_MICROPYTHON='/home/anson/mpy/micropython/ports/unix/build-USER/micropython' ./run-tests.py --result-dir /home/anson/mpy/micropython/tests/results/unix-USER -i basics/class
platform=linux arch=x64 thread=unsafe float=64-bit unicode
pass  basics/class2.py 
pass  basics/class_inherit1.py 
pass  basics/class_setname_hazard.py 
3 tests performed (3 individual testcases)
3 tests passed
""",
        RunResult(
            cmdline = "ulimit -n 1024 && cd /home/anson/mpy/micropython/tests && MICROPY_MICROPYTHON='/home/anson/mpy/micropython/ports/unix/build-USER/micropython' ./run-tests.py --result-dir /home/anson/mpy/micropython/tests/results/unix-USER -i basics/class",
            platform = "platform=linux arch=x64 thread=unsafe float=64-bit unicode",
            tests = [
                TestResult(outcome=TestOutcome.PASS, test="basics/class2.py",),
                TestResult(outcome=TestOutcome.PASS, test="basics/class_inherit1.py",),
                TestResult(outcome=TestOutcome.PASS, test="basics/class_setname_hazard.py"),
            ],
            n_performed = 3,
            n_testcases = 3,
            n_passed = 3,
            n_skipped = 0,
            tests_skipped = [],
            n_failed = 0,
            tests_failed = [],
        )
    )]
    contratypes = []





if __name__ == '__main__':
    unittest.main()
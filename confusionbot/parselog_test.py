from .parselog import TestOutcome, TestResult, BatchResult, JobResult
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
            self.maxDiff = 5000
            if len(self.paratypes) == 0:
                self.skipTest("no paratypes")
            for input, expected in self.paratypes:
                with self.subTest("paratype", input=input):
                    actual = self.parse(input)
                    self.assertDataclassesEqual(actual, expected)
        
        def test_contratypes(self):
            self.maxDiff = 5000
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
        ("FAIL  micropython/class_del.py (unittest: 7 ran, 0 failures, 1 errors)", TestResult(outcome=TestOutcome.FAIL, test="micropython/class_del.py", unittest_ran=7, unittest_failures=0, unittest_errors=1))
    ]
    contratypes = [
        ("pass",                                 TestResult.NotValid),
        ("PASS  basics/builtin_override.py ",    TestResult.NotValid),
        ("skip",                                 TestResult.NotValid),
        ("SKIP  basics/namedtuple_asdict.py ",   TestResult.NotValid),
        ("fail  thread/stress_aes.py ",          TestResult.NotValid),
        ("FAIL",                                 TestResult.NotValid),
        ('pass  �\\x00\\x00\\x00\\x00\\x00�\\x1f�\\x11�\\x7f\\x00\\x00\\x18_�\\x00\\x00\\x00\\x00\\x00�t�\\x11�\\x7f\\x00\\x00\\x18_�\\x00\\x00\\x00\\x00\\x00pǳ\\x00\\x00\\x00\\x00\\x00�Z�\\x00\\x00\\x00\\x00\\x00�\\x1f�\\x11�\\x7f\\x00\\x00\\x18_�\\x00\\x00\\x00\\x00\\x00p\\x19�\\x11�\\x7f\\x00\\x00\\x18_�\\x00\\x00\\x00\\x00\\x00pǳ\\x00\\x00\\x00\\x00\\x00�Z�\\x00\\x00\\x00\\x00\\x00�\\x1f�\\x11�\\x7f\\x00\\x00\\x18_�\\x00\\x00\\x00\\x00\\x00�ſ\\x11�\\x7f\\x00\\x00\\x18_�\\x00\\x00\\x00\\x00\\x00pǳ\\x00\\x00\\x00\\x00\\x00�Z�\\x00\\x00\\x00\\x00\\x00�\\x1f�\\x11�\\x7fmicropython/meminfo_mark.py', TestResult.NotValid)
    ]


class BatchResultTest(BaseTest.ParseTypology):
    def setUp(self):
        warnings.filterwarnings(action="ignore", category=BatchResult.LinesSkipped)
        return super().setUp()
    
    parse = BatchResult.parse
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
        BatchResult(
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
        BatchResult(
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
##[group]Run source tools/ci.sh && ci_unix_minimal_run_tests
source tools/ci.sh && ci_unix_minimal_run_tests
shell: /usr/bin/bash -e {0}
##[endgroup]
platform=linux
skip  basics/builtin_pow3_intbig.py
skip  basics/bytes_add_array.py
skip  basics/bytes_add_bytearray.py
3 tests performed (0 individual testcases)
3 tests skipped: basics/builtin_pow3_intbig.py basics/bytes_add_array.py basics/bytes_add_bytearray.py 
""",
        BatchResult(
            cmdline = "source tools/ci.sh && ci_unix_minimal_run_tests",
            platform = "platform=linux",
            tests = [
                TestResult(outcome=TestOutcome.SKIP, test="basics/builtin_pow3_intbig.py",),
                TestResult(outcome=TestOutcome.SKIP, test="basics/bytes_add_array.py",),
                TestResult(outcome=TestOutcome.SKIP, test="basics/bytes_add_bytearray.py",),
            ],
            n_performed = 3,
            n_testcases = 0,
            n_passed = 0,
            n_skipped = 3,
            tests_skipped = [
                "basics/builtin_pow3_intbig.py",
                "basics/bytes_add_array.py",
                "basics/bytes_add_bytearray.py",
            ],
            n_failed = 0,
            tests_failed = [],
        )
    )]
    contratypes = [(
        """\
make: Leaving directory '/home/runner/work/micropython/micropython/ports/unix'
multi_net/asyncio_tcp_client_rst.py on micropython|micropython: pass
multi_net/asyncio_tcp_close_write.py on micropython|micropython: pass
multi_net/asyncio_tcp_readall.py on micropython|micropython: pass
28 tests performed
28 tests passed
1 tests skipped: multi_net/sslcontext_getpeercert.py
""",
        BatchResult.NotValid,
    ),(
        """\
N=1000 M=1000 n_average=1
perf_bench/bm_chaos.py: 32817.00 0.0000 30472.01 0.0000
perf_bench/bm_fannkuch.py: 72422.00 0.0000 110.46 0.0000
perf_bench/bm_fft.py: 53554.00 0.0000 191208.87 0.0000
24 tests performed
24 tests passed
""",
        BatchResult.NotValid,
    ),(
        """\
oipdfgno98e5987dsfgibuyn
""",
        BatchResult.NotValid,
    )]


def interleaved(*iters):
    remaining = dict(enumerate(map(iter, iters)))
    while remaining:
        for k in list(remaining.keys()):
            try:
                yield next(remaining[k])
            except StopIteration:
                del remaining[k]


class JobResultTest(BaseTest.ParseTypology):
    parse = JobResult.parse
    paratypes = [(
        "\n".join(a for a,b in BatchResultTest.paratypes),
        JobResult(batches = [b for a,b in BatchResultTest.paratypes])
    ),
    (
        "\n".join(a for a,b in interleaved(BatchResultTest.paratypes, BatchResultTest.contratypes)),
        JobResult(batches = [b for a,b in BatchResultTest.paratypes])
    )]
    contratypes = []



if __name__ == '__main__':
    unittest.main()
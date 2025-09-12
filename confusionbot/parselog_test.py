from parselog import TestOutcome, TestResult
from typing import Generic, TypeVar
import abc
import unittest
import dataclasses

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
            for input, expected in self.paratypes:
                with self.subTest("paratype", input=input):
                    actual = self.parse(input)
                    self.assertDataclassesEqual(actual, expected)
        
        def test_contratypes(self):
            self.maxDiff = 2000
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

if __name__ == '__main__':
    unittest.main()
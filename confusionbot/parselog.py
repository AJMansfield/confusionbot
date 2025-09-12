import re
from dataclasses import dataclass
from enum import Enum
from typing import ClassVar

class TestOutcome(str, Enum):
    PASS = "pass"
    SKIP = "skip"
    FAIL = "FAIL"

@dataclass
class TestResult:
    outcome: TestOutcome
    test: str
    unittest_ran: int|None = None
    unittest_skipped: int|None = None
    unittest_failed: int|None = None

    unittest_re: ClassVar[str] = r"unittest: (?:(?:(?P<unittest_ran>\d+) ran|(?P<unittest_skipped>\d+) skipped|(?P<unittest_failed>\d+) failed)(?:, )?){1,3}"
    overall_re: ClassVar[str] = r"^(?P<outcome>pass|skip|FAIL) *(?P<test>.*?) (?:\(" + unittest_re + r"\))? *$"
    regex: ClassVar[re.Pattern] = re.compile(overall_re, re.MULTILINE)

    class NotValid(Exception):
        pass

    @classmethod
    def parse(cls, input:str):
        if m := cls.regex.match(input):
            return cls(**m.groupdict())
        else:
            raise cls.NotValid

    @classmethod
    def parse_all(cls, input:str):
        for m in cls.regex.finditer(input):
            yield cls(**m.groupdict())

    def __post_init__(self):
        self.outcome = TestOutcome(self.outcome)
        self.unittest_ran = self.unittest_ran and int(self.unittest_ran)
        self.unittest_skipped = self.unittest_skipped and int(self.unittest_skipped)
        self.unittest_failed = self.unittest_failed and int(self.unittest_failed)

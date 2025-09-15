import logging
log = logging.getLogger("confusionbot.parselog")
import abc
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, ClassVar, Iterable
import warnings
import string
printable = set(string.printable)

class Collatable(abc.ABC):
    @abc.abstractmethod
    def keys(self) -> dict[str, Any]: ...

    @abc.abstractmethod
    def entries(self) -> 'Iterable[Collatable] | None': ...

    @abc.abstractmethod
    def count(self) -> int: ...


class TestOutcome(str, Enum):
    PASS = "pass"
    SKIP = "skip"
    FAIL = "FAIL"

@dataclass
class TestResult(Collatable):
    outcome: TestOutcome
    test: str
    unittest_ran: int|None = None
    unittest_skipped: int|None = None
    unittest_failures: int|None = None
    unittest_errors: int|None = None

    @dataclass
    class NotValid(ValueError):
        line: str

    unittest_re: ClassVar[str] = r"unittest: (?:(?:(?P<unittest_ran>\d+) ran|(?P<unittest_skipped>\d+) skipped|(?P<unittest_failures>\d+) failures|(?P<unittest_errors>\d+) errors)(?:, )?){1,4}"
    testname_re: ClassVar[str] = r"(?:[0-9a-zA-Z][-/_0-9a-zA-Z]*)/[0-9a-zA-Z][-_0-9a-zA-Z]*\.py"
    overall_re: ClassVar[re.Pattern] = re.compile(
        r"^(?P<outcome>pass|skip|FAIL) *(?P<test>" + testname_re + r") ?(?:\(" + unittest_re + r"\))? ?$",
        re.MULTILINE
    )

    @classmethod
    def parse(cls, input:str) -> 'TestResult':
        if m := cls.overall_re.match(input):
            return cls(**m.groupdict())
        else:
            raise cls.NotValid(input)

    def __post_init__(self):
        self.outcome = TestOutcome(self.outcome)
        self.unittest_ran = self.unittest_ran and int(self.unittest_ran)
        self.unittest_skipped = self.unittest_skipped and int(self.unittest_skipped)
        self.unittest_failures = self.unittest_failures and int(self.unittest_failures)
        self.unittest_errors = self.unittest_errors and int(self.unittest_errors)

    def keys(self):
        return {'test': self.test, 'outcome': self.outcome}
    def entries(self):
        return None
    def count(self):
        return 1


@dataclass
class BatchResult(Collatable):
    cmdline: str
    platform: str
    tests: list[TestResult]
    n_performed: int
    n_testcases: int
    n_passed: int = 0
    n_skipped: int = 0
    tests_skipped: list[str] = field(default_factory=list)
    n_failed: int = 0
    tests_failed: list[str] = field(default_factory=list)

    @dataclass
    class NotValid(ValueError):
        line: str
        line_no: int
        expr: str = None

    @dataclass
    class LinesSkipped(Warning):
        line: str
        line_no: int
        expr: str = None

    cmdline_re: ClassVar[re.Pattern] = re.compile(r"^(?P<cmdline>.*run-tests\.py.*|source tools/ci\.sh && ci_.*?_run_tests)$")
    trash1_re: ClassVar[re.Pattern] = re.compile(r"^shell: /usr/bin/bash -e \{0\}$")
    trash2_re: ClassVar[re.Pattern] = re.compile(r"^##\[endgroup\]$")
    platform_re: ClassVar[re.Pattern] = re.compile(r"^(?P<platform>platform=.*)$")
    # tests use TestResult
    performed_re: ClassVar[re.Pattern] = re.compile(r"^(?P<n_performed>\d+) tests performed \((?P<n_testcases>\d+) individual testcases\)$")
    passed_re: ClassVar[re.Pattern] = re.compile(r"^(?P<n_passed>\d+) tests passed$")
    skipped_re: ClassVar[re.Pattern] = re.compile(r"^(?P<n_skipped>\d+) tests skipped: (?P<tests_skipped>.*?) ?$")
    failed_re: ClassVar[re.Pattern] = re.compile(r"^(?P<n_failed>\d+) tests failed: (?P<tests_failed>.*?) ?$")

    @classmethod
    def parse(cls, input:str) -> 'BatchResult':
        lines = input.splitlines()
        test_results = []
        run_result = {'tests': test_results}
        line_num = 0
        while line_num < len(lines):
            if m := cls.cmdline_re.match(lines[line_num]):
                run_result.update(m.groupdict())
                line_num += 1
                break
            else:
                log.warning("line skipped: %r", cls.LinesSkipped(lines[line_num], line_num, cls.cmdline_re))
                # warnings.warn(cls.LinesSkipped(lines[line_num], line_num, cls.cmdline_re))
                line_num += 1
        else:
            raise cls.NotValid(lines, line_num, cls.cmdline_re)
        
        if line_num < len(lines) and (m := cls.trash1_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        
        if line_num < len(lines) and (m := cls.trash2_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        
        if line_num < len(lines) and (m := cls.platform_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        else:
            raise cls.NotValid(lines[line_num], line_num, cls.platform_re)

        while line_num < len(lines):
            line = lines[line_num]
            try:
                result = TestResult.parse(line)
                test_results.append(result)
                line_num += 1
                continue
            except TestResult.NotValid as e:
                if cls.performed_re.match(lines[line_num]):
                    break # just the performed line, move on!
                
                if not line.strip():
                    log.warning("blank")
                    line_num += 1
                    continue

                filtered = ''.join(filter(lambda x: x in printable, line))
                if len(filtered) < len(line):
                    log.warning("non-printable characters around: %s", filtered)
                    lines[line_num] = filtered
                    # try to re-parse
                    continue

                log.warning("invalid test line: %s", filtered)
                line_num += 1
                continue

        else:
            raise cls.NotValid(lines, line_num, TestResult.overall_re)
        
        if line_num < len(lines) and (m := cls.performed_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        else:
            raise cls.NotValid(lines[line_num], line_num, cls.performed_re)
        
        if line_num < len(lines) and (m := cls.passed_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        
        if line_num < len(lines) and (m := cls.skipped_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        
        if line_num < len(lines) and (m := cls.failed_re.match(lines[line_num])):
            run_result.update(m.groupdict())
            line_num += 1
        
        return cls(**run_result)
    
    
    def __post_init__(self):
        self.n_performed = int(self.n_performed)
        self.n_testcases = int(self.n_testcases)
        self.n_passed = int(self.n_passed) if isinstance(self.n_passed, str) else self.n_passed
        self.n_skipped = int(self.n_skipped) if isinstance(self.n_skipped, str) else self.n_skipped
        self.tests_skipped = self.tests_skipped.split(" ") if isinstance(self.tests_skipped, str) else self.tests_skipped
        self.n_failed = int(self.n_failed) if isinstance(self.n_failed, str) else self.n_failed
        self.tests_failed = self.tests_failed.split(" ") if isinstance(self.tests_failed, str) else self.tests_failed

    def validate(self):
        return ( True
            and len(self.tests) == self.n_performed
            and self.n_performed == self.n_passed + self.n_failed + self.n_skipped
            and len(self.tests_skipped) == self.n_skipped
            and len(self.tests_failed) == self.n_failed
        )

    def keys(self):
        return {'cmdline': self.cmdline, 'platform':self.platform, 'batch_failures':self.n_failed, 'batch_passes':self.n_passed}
    def entries(self):
        return self.tests
    def count(self):
        return len(self.tests)

@dataclass
class JobResult(Collatable):
    batches: list[BatchResult]
    run: str|None = None
    job: str|None = None
    job_failures: int = None
    job_passes: int = None
    job_batches: int = None

    demark_re = re.compile(
        r"\n?".join([
            BatchResult.cmdline_re.pattern,
            r"(?:" + BatchResult.trash1_re.pattern + r")?",
            r"(?:" + BatchResult.trash2_re.pattern + r")?",
            BatchResult.platform_re.pattern,
            TestResult.overall_re.pattern,
        ]),
        flags = re.MULTILINE,
    )

    @classmethod
    def parse(cls, input:str) -> 'JobResult':
        runs = []
        for demark in cls.demark_re.finditer(input):
            sub_input = input[demark.start():]
            try:
                result = BatchResult.parse(sub_input)
            except BatchResult.NotValid as e:
                log.error("invalid run: %r", e)
            else:
                runs.append(result)
        return JobResult(batches=runs)
    
    def __post_init__(self):
        self.job_failures = sum(batch.n_failed for batch in self.batches)
        self.job_passes = sum(batch.n_passed for batch in self.batches)
        self.job_batches = len(self.batches)
    def keys(self):
        return {'run': self.run, 'job':self.job, 'job_failures':self.job_failures, 'job_passes':self.job_passes, 'job_batches':self.job_batches}
    def entries(self):
        return self.batches
    def count(self):
        return sum(run.count() for run in self.batches)

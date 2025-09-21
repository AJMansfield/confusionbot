from dataclasses import dataclass
from typing import Generator, Self
from .parselog import *
import logging
log = logging.getLogger("confusionbot.collate")


def collect_obj(obj: Collatable) -> Generator[dict[str,Any], None, None]:
    keys = obj.keys()
    entries = obj.entries()
    if entries is None:
        yield keys
    else:
        for more_keys in collect_entries(entries):
            yield {**keys, **more_keys}

def collect_entries(entries: Iterable[Collatable]) -> Generator[dict[str,Any], None, None]:
    for child in entries:
        yield from collect_obj(child)

@dataclass
class TestResultRow:
    run: str
    job: str
    job_failures: int
    job_passes: int
    job_batches: int
    cmdline: str
    platform: str
    batch_failures: int
    batch_passes: int
    test: str
    outcome: TestOutcome

    @classmethod
    def collect(cls, entries: Iterable[JobResult]) -> Generator[Self,None,None]:
        for keys in collect_entries(entries):
            yield cls(**keys)

    @classmethod
    def count(cls, entries: Iterable[JobResult]) -> int:
        return sum(e.count() for e in entries)


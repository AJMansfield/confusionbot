from dataclasses import dataclass
from typing import Generator, Self
from .parselog import *
import logging
log = logging.getLogger("confusionbot.collate")


def collect_obj(obj: Collatable) -> Generator[dict[str,Any], None, None]:
    try:
        keys = obj.keys()
    except AttributeError:
        breakpoint()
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
    cmdline: str
    platform: str
    batch_failures: int
    test: str
    outcome: TestOutcome

    @classmethod
    def collect(cls, entries: Iterable[JobResult]) -> Generator[Self,None,None]:
        for keys in collect_entries(entries):
            yield cls(**keys)


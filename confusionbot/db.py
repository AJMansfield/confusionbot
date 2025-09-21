import enum
from datetime import datetime
from typing import ClassVar, Generic, Iterable, Self, TypeVar, get_args
import github.Requester, github.WorkflowStep, github.WorkflowJob, github.WorkflowRun, github.GithubObject
import peewee
from peewee import *
from playhouse.shortcuts import model_to_dict, dict_to_model
import os
from github import Auth, Github


logs_db = SqliteDatabase("logs.sqlite3")

class EnumField(Field):
    field_type = 'int'
    def __init__(self, *a, enum:type[enum.Enum]=None, **k):
        self.enum = enum
        super().__init__(*a, **k)

    def coerce(self, value):
        if isinstance(value, self.enum):
            return value
        else:
            try:
                return self.enum(value)
            except ValueError:
                return self.enum[value]
            
    def db_value(self, value):
        return self.coerce(value).value
    def python_value(self, value):
        return self.coerce(value)
    
M = TypeVar("M", bound=type[github.GithubObject.GithubObject])
class GithubApiModel(Generic[M], Model):
    api_cls: ClassVar[M]

    def __init_subclass__(cls, api:M=None, **k):
        if api is None:
            api = get_args(cls.__orig_bases__[0])[0]
        cls.api_cls = api
        return super().__init_subclass__(**k)
    
    def to_api(self, requester: github.Requester.Requester) -> M:
        return self.api_cls(requester, attributes=model_to_dict(self))
    
    @classmethod
    def from_api(cls, value: M) -> Self:
        return dict_to_model(cls, value.raw_data, ignore_unknown=True)

class Status(enum.IntEnum):
    completed       = enum.auto()
    action_required = enum.auto()
    cancelled       = enum.auto()
    failure         = enum.auto()
    neutral         = enum.auto()
    skipped         = enum.auto()
    stale           = enum.auto()
    success         = enum.auto()
    timed_out       = enum.auto()
    in_progress     = enum.auto()
    queued          = enum.auto()
    requested       = enum.auto()
    waiting         = enum.auto()
    pending         = enum.auto()
    startup_failure = enum.auto()

class Run(GithubApiModel, api=github.WorkflowRun.WorkflowRun):
    id             = IntegerField(primary_key=True)
    head_sha       = CharField(50)
    head_branch    = CharField(50)
    status         = EnumField(enum=Status)
    conclusion     = EnumField(enum=Status)
    created_at     = DateTimeField()
    run_started_at = DateTimeField()
    updated_at     = DateTimeField()
    name           = CharField(50)
    url            = CharField(100)

    jobs: 'Iterable[Job]'

    class Meta:
        database = logs_db
        only_save_dirty = False

class Job(GithubApiModel, api=github.WorkflowJob.WorkflowJob):
    id           = IntegerField(primary_key=True)
    run_id       = ForeignKeyField(Run, backref="jobs")
    head_sha     = CharField(50)
    head_branch  = CharField(50)
    status       = EnumField(enum=Status)
    conclusion   = EnumField(enum=Status)
    created_at   = DateTimeField()
    started_at   = DateTimeField()
    completed_at = DateTimeField()
    name         = CharField(50)
    url          = CharField(100)

    steps: 'Iterable[Step]'
    logs: 'Iterable[Log]'
    tests: 'Iterable[Test]'

    class Meta:
        database = logs_db
        only_save_dirty = False
    
class Step(GithubApiModel, api=github.WorkflowStep.WorkflowStep):
    name         = CharField(50)
    status       = EnumField(enum=Status)
    conclusion   = EnumField(enum=Status)
    number       = IntegerField()
    started_at   = DateTimeField()
    completed_at = DateTimeField()
    job          = ForeignKeyField(Job, backref="steps")

    tests: 'Iterable[Test]'

    class Meta:
        database = logs_db
        primary_key = CompositeKey('job', 'number')
        only_save_dirty = False

class Log(Model):
    job  = ForeignKeyField(Job, backref="logs")
    data = BlobField()

    tests: 'Iterable[Test]'

    class Meta:
        database = logs_db
        only_save_dirty = False

class Outcome(enum.IntEnum):
    PASS = enum.auto()
    SKIP = enum.auto()
    FAIL = enum.auto()

class Test(Model):
    job         = ForeignKeyField(Job, backref="tests")
    step_number = IntegerField()
    log         = ForeignKeyField(Log, backref="tests")
    run_at      = DateTimeField()
    name        = CharField(50)
    outcome     = EnumField(enum=Outcome)

    class Meta:
        database = logs_db
        only_save_dirty = False
        constraints = [
            SQL('FOREIGN KEY(job_id, step_number) REFERENCES step(job_id, number)'),
        ]

    
def create_tables():
    with logs_db:
        logs_db.create_tables([Run, Job, Step, Log, Test])


if __name__ == "__main__":
    auth = Auth.Token(os.environ["CONFUSIONBOT_TOKEN"])
    g = Github(auth=auth, seconds_between_requests=0.0)
    repo = g.get_repo("micropython/micropython")

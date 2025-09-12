import logging
log = logging.getLogger("confusionbot.getlog")
from typing import Callable, Generator, Iterable, TypeVar
from github import Auth, Github
from github.Repository import Repository
from github.Workflow import Workflow
from github.WorkflowRun import WorkflowRun
from github.WorkflowJob import WorkflowJob
from github.WorkflowStep import WorkflowStep
import os
import requests
from . import parselog

T = TypeVar("T")

def no_tqdm(iter:T, *a, **k) -> T:
    return iter

tqdm_t = Callable[[T, str], T]


def get_workflow_by_name(repo: Repository, name: str) -> Workflow:
    for wf in repo.get_workflows():
        if wf.name == name:
            return wf
        
def get_step_by_name(wfj: WorkflowJob, name: str) -> WorkflowStep:
    for wfs in wfj.steps:
        if wfs.name == name:
            return wfs
        
def get_job_logs(wfj: WorkflowJob):
    url = wfj.logs_url()
    result = requests.get(url)
    return result.content

def strip_timestamps(raw_logs: bytes) -> str:
    return b'\n'.join(line.split(b' ',1)[-1] for line in raw_logs.splitlines())

def get_unix_runs(repo: Repository) -> Generator[WorkflowRun, None, None]:
    wf = get_workflow_by_name(repo, "unix port")
    return wf.get_runs()

def get_run_jobs(runs: Iterable[WorkflowRun]) -> Generator[tuple[WorkflowRun, WorkflowJob], None, None]:
    for run in runs:
        for job in run.jobs():
            yield (run, job)
    
def get_run_job_results(runs_jobs: Iterable[tuple[WorkflowRun, WorkflowJob]]) -> Generator[parselog.JobResult, None, None]:
    for run, job in runs_jobs:
        try:
            raw_logs = get_job_logs(job)
            stripped_logs = strip_timestamps(raw_logs).decode()
            jr = parselog.JobResult.parse(stripped_logs)
            jr.job = job.name
            jr.run = run.name
            yield jr
        except Exception as e:
            log.error("error getting log: %r", e)

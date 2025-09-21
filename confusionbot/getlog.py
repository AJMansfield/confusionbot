import logging
log = logging.getLogger("confusionbot.getlog")
from typing import Callable, Generator, Iterable, TypeVar
from github import Auth, Github
from github.Repository import Repository
from github.Workflow import Workflow
from github.WorkflowRun import WorkflowRun
from github.WorkflowJob import WorkflowJob
from github.WorkflowStep import WorkflowStep
from github.PaginatedList import PaginatedList
import github
import aiohttp
import asyncio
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
        
async def get_job_logs(url: str):
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.ok:
                content = await response.content.read()
                return content
            else:
                log.warning("HTTP response %d", response.status)
    

def strip_timestamps(raw_logs: bytes) -> str:
    return b'\n'.join(line.split(b' ',1)[-1] for line in raw_logs.splitlines())

def get_unix_runs(repo: Repository, tqdm=lambda x:x) -> Generator[WorkflowRun, None, None]:
    wf = get_workflow_by_name(repo, "unix port")
    return tqdm(wf.get_runs())

def get_run_jobs(runs: Iterable[WorkflowRun], tqdm=lambda x:x) -> Generator[tuple[WorkflowRun, WorkflowJob], None, None]:
    for run in runs:
        for job in tqdm(run.jobs()):
            yield (run, job)

async def get_run_job_result(run:WorkflowRun, job:WorkflowJob) -> parselog.JobResult:
    try:
        url = job.logs_url()
        raw_logs = await get_job_logs(url)
        stripped_logs = strip_timestamps(raw_logs).decode()
        jr = parselog.JobResult.parse(stripped_logs)
        jr.job = job
        jr.run = run
        return jr
    except github.GithubException as e:
        log.warning("unalble to fetch log for %s/%s", run.name, job.name)
    except Exception as e:
        log.error("error getting log: %r", e)
        log.exception(e)

def get_run_job_results(runs_jobs: Iterable[tuple[WorkflowRun, WorkflowJob]]):
    it = iter(runs_jobs)
    pending: set[asyncio.Future[parselog.JobResult]]= set()
    with asyncio.Runner() as runner:
        while it or len(pending) > 0:
            while it and len(pending) < 16:
                run, job = next(it)
                task = asyncio.ensure_future(get_run_job_result(run, job))
                pending.add(task)

            done, pending = runner.run(asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED))

            for f in done:
                result = f.result()
                if result is not None:
                    yield result

# def get_run_job_results(runs_jobs: Iterable[tuple[WorkflowRun, WorkflowJob]]) -> Generator[parselog.JobResult, None, None]:
#     taskiter = get_run_job_tasks(runs_jobs)
#     taskpool = [None]
#     with asyncio.Runner() as runner:
#         runner.run(
#     async for completed in asyncio.as_completed(tasks):
#         yield await completed



        

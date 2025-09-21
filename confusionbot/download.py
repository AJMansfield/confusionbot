from datetime import datetime
import logging
from .getlog import Workflow, get_workflow_by_name, WorkflowJob
log = logging.getLogger("confusionbot.download")
from . import db, parselog
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm
import os
from github import Auth, Github
from github.Requester import Requester
from github.GithubException import GithubException
from github.Repository import Repository
import requests

def download_workflow_info(wf: Workflow):
    with db.logs_db:
        db.logs_db.create_tables([db.Run, db.Job, db.Step])

    with logging_redirect_tqdm(), tqdm(desc="rows", position=2, leave=False) as rows_counter:

        ghruns = wf.get_runs()
        for ghrun in tqdm(ghruns, "runs", total=ghruns.totalCount, position=1, leave=False):
            try:
                dbrun = db.Run.get_by_id(ghrun.id)
            except db.DoesNotExist:
                pass
            else:
                continue
            
            dbrun = db.Run.from_api(ghrun)
            ghjobs = ghrun.jobs()
            for ghjob in tqdm(ghjobs, "jobs", total=ghjobs.totalCount, position=0, leave=False):
                dbjob = db.Job.from_api(ghjob)
                for dbstep in dbjob.steps:
                    rows_counter.update(dbstep.save(force_insert=True))
                rows_counter.update(dbjob.save(force_insert=True))
            rows_counter.update(dbrun.save(force_insert=True))


def download_workflow_logs(requester: Requester):
    with db.logs_db:
        db.logs_db.create_tables([db.Log])

    query = (
        db.Job.select(db.Job)
        .where(db.Job.conclusion.in_([db.Status.success, db.Status.failure]))
        .order_by(db.Job.completed_at.desc())
    )

    with logging_redirect_tqdm():
        for dbjob in tqdm(query):
            dbjob: db.Job
            if dbjob.logs:
                continue

            ghjob: WorkflowJob = dbjob.to_api(requester)

            try:
                url = ghjob.logs_url()
                response = requests.get(url)
            except GithubException as e:
                if e.status == 410:
                    data = b''
                else:
                    log.error(e)
                    continue
            else:
                data = response.content
            
            with db.logs_db:
                dblog = db.Log(job=dbjob, data=data)
                dblog.save(force_insert=True)

def split_workflow_logs():
    with db.logs_db:
        db.logs_db.create_tables([db.Test])

    query = (
        db.Log.select(db.Log, db.Step)
        .join(db.Step, on=(db.Log.job == db.Step.job))
        .where(
            db.Step.name.like("Run main test suite")
        )
    )

    with logging_redirect_tqdm(), tqdm(desc="rows", position=1) as row_progress:
        for dblog in tqdm(query, desc="logs", position=0):
            dblog: db.Log
            data: bytes = dblog.data

            dbstep: db.Step = dblog.step
            step_started_at = datetime.fromisoformat(dbstep.started_at)
            step_completed_at = datetime.fromisoformat(dbstep.completed_at)

            results = []
            
            for full_line in data.splitlines():
                try:
                    full_line = full_line.decode("utf-8", "strict")
                    timestamp, line = full_line.split(maxsplit=1)
                    timestamp = datetime.fromisoformat(timestamp)
                    if timestamp < step_started_at:
                        continue
                    if timestamp > step_completed_at:
                        break
                    parsed_test = parselog.TestResult.parse(line)
                except ValueError: # (ValueError, parselog.TestResult.NotValid, UnicodeDecodeError)
                    continue

                results.append(db.Test(
                    job=dblog.job, log=dblog, step_number=dbstep.number,
                    run_at=timestamp, name=parsed_test.test,
                    outcome=db.Outcome[parsed_test.outcome.value.upper()],
                ))

            with db.logs_db:
                db.Test.bulk_create(results)
                row_progress.update(len(results))

def download_diff(repo: Repository, head_sha: str):
    return repo.compare("master", head_sha)
    


if __name__ == "__main__":
    auth = Auth.Token(os.environ["CONFUSIONBOT_TOKEN"])
    g = Github(auth=auth, seconds_between_requests=0.0)
    repo = g.get_repo("micropython/micropython")
    wf = get_workflow_by_name(repo, "unix port")
    rq = g.requester


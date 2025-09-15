import logging
from .getlog import Workflow, get_workflow_by_name
log = logging.getLogger("confusionbot.download")
from . import db
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm
import os
from github import Auth, Github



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

if __name__ == "__main__":
    auth = Auth.Token(os.environ["CONFUSIONBOT_TOKEN"])
    g = Github(auth=auth, seconds_between_requests=0.0)
    repo = g.get_repo("micropython/micropython")
    wf = get_workflow_by_name(repo, "unix port")
    download_workflow_info(wf)


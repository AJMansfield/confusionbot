import logging
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
log = logging.getLogger("confusionbot")
import enum
from typing import Concatenate
from .parselog import *
from .getlog import *
from .collate import *
from .matrix import *
from .git import *
from . import db
from itertools import *
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm
import peewee
from peewee import fn, JOIN
import collections
import numpy as np
import subprocess
import tempfile
import requests
import os


results: dict[str, ConfusionMatrix] = {}

# How to discriminate between false and true positives and negatives?
# - a "predicted negative" (i.e. tn+fn) is a test that gave a PASS output
#   - "false negative" if the run as a whole failed?
# - a "predicted positive" (i.e. tp+fp) is a test that gave a FAIL output
# - a test is definitely a false positive if it failed from a master-branch commit


def is_job_human_verified_ok(job: db.Job) -> bool:
    # if there were zero test failures, assume it's because its ok
    if job.conclusion == db.Status.success:
        return True
    
    # if this is the master branch, any failures are false positives
    if job.head_branch == "master":
        return True
    
    # if everything here was merged, any failures are also false positives
    if local_repo.is_this_fully_merged(job.head_sha):
        return True
    
    # TODO: criterion around counting the number of failures?
    return False
    



auth = Auth.Token(os.environ["CONFUSIONBOT_TOKEN"])
g = Github(auth=auth, seconds_between_requests=0.0)
repo = g.get_repo("micropython/micropython")
wf = get_workflow_by_name(repo, "unix port")
rq = g.requester
local_repo = LocalGitRepo(repo)
local_repo.open()


try:
    query = (
        db.Log.select(db.Log, db.Step)
        .join(db.Step, on=(db.Log.job == db.Step.job))
        .where(
            db.Step.name.like("Run main test suite")
        )
    )
        
    with logging_redirect_tqdm():
        for dblog in tqdm(query):
            dblog: db.Log
            step: db.Step = dblog.step


            job_with_stats = (db.Job
                .select(
                    db.Job, 
                    fn.COUNT(db.Test.outcome == db.Outcome.PASS).alias('pass_count'),
                    fn.COUNT(db.Test.outcome == db.Outcome.SKIP).alias('skip_count'),
                    fn.COUNT(db.Test.outcome == db.Outcome.FAIL).alias('fail_count'),
                    fn.COUNT(db.Test.outcome).alias('test_count'),
                )
                .where(db.Job.id == dblog.job.id)
                .join(db.Test, JOIN.LEFT_OUTER)
                .group_by(db.Job)
            ).get()

            if job_with_stats.fail_count <= 10:
                is_ok = True
            else:
                is_ok = is_job_human_verified_ok(dblog.job)

            for test in dblog.tests:
                if test.name not in results:
                    results[test.name] = ConfusionMatrix(0,0,0,0)
                matrix = results[test.name]
                if is_ok:
                    if test.outcome == db.Outcome.FAIL:
                        matrix.fp += 1
                    elif test.outcome == db.Outcome.PASS:
                        matrix.tn += 1
                else:
                    if test.outcome == db.Outcome.FAIL:
                        matrix.tp += 1
                    elif test.outcome == db.Outcome.PASS:
                        matrix.fn += 1

except Exception as e:
    import pdb
    pdb.post_mortem(e)
except KeyboardInterrupt:
    pass

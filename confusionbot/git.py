import logging
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
log = logging.getLogger("confusionbot.git")
from github.Repository import Repository
import subprocess
import tempfile
import requests

class LocalGitRepo:
    def __init__(self, repo: Repository):
        self.repo = repo
        self.dir = tempfile.TemporaryDirectory(prefix="git")

    def git(self, *a, **k) -> subprocess.CompletedProcess:
        args = ["git", "--no-pager", *a]
        kwargs = {
            'capture_output': True,
            'check': True,
            'env': {
                'GIT_TERMINAL_PROMPT':'0',
                'VISUAL':'true',
                'EDITOR':'true',
                'GIT_AUTHOR_NAME':'confusionbot',
                'GIT_AUTHOR_EMAIL':'confusionbot@example.com',
                'GIT_COMMITTER_NAME':'confusionbot',
                'GIT_COMMITTER_EMAIL':'confusionbot@example.com',
            },
            'cwd': self.dir.name,
        }
        kwargs.update(k)
        return subprocess.run(args, **kwargs)
    
    def open(self):
        log.info("open %s", self.repo.clone_url)
        self.git("clone", "--", self.repo.clone_url, self.dir.name)
        self.base_sha = self.head_sha()
    def close(self):
        self.dir.cleanup()

    def __enter__(self):
        self.dir.__enter__()
        self.open()
        return self
    def __exit__(self, *a, **k):
        return self.dir.__exit__(*a, **k)
    
    def head_sha(self):
        return self.git("rev-parse", "HEAD").stdout.decode().strip()
    
    def git_checkout(self, ref):
        log.info("git_checkout %s", ref)
        return self.git("checkout", "--detach", ref)
    
    def retrieve_commit_from_github(self, ref):
        log.info("retrieve_commit_from_github %s", ref)
        cmp = self.repo.compare(self.base_sha, ref)
        merge_sha = cmp.merge_base_commit.sha
        log.info(" merge base = %s", merge_sha)
        self.git_checkout(merge_sha)
        log.info(" patch url = %s", cmp.patch_url)
        patch_response = requests.get(cmp.patch_url)
        log.info(" patch response = %r", patch_response)
        self.git("am", input=patch_response.content)
        return self.head_sha()
        
    def remote_checkout(self, ref):
        log.info("remote_checkout %s", ref)
        try:
            self.git_checkout(ref)
            return ref
        except subprocess.CalledProcessError as e:
            err: str = e.stderr.decode()
            # e.g. "error: pathspec 'a00615d18cabe4ff41bca90d5eae6e89f8133aba' did not match any file(s) known to git\n"
            # e.g. "fatal: reference is not a tree: a00615d18cabe4ff41bca90d5eae6e89f8133aba\n"
            if err.startswith("error: pathspec") or err.startswith("fatal: reference is not a tree"):
                return self.retrieve_commit_from_github(ref)
            else:
                raise e
            
    def is_this_fully_merged(self, ref):
        remote_ref = self.remote_checkout(ref)
        cherries: str = self.git("cherry", self.base_sha, remote_ref).stdout.decode()
        for line in cherries.splitlines():
            if line.startswith("+"):
                return False
        else:
            return True

"""Exercise the pre-PR check without GitHub or network access."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


CHECK = (Path(__file__).resolve().parents[3]
         / "plugins/workbench/skills/commit-to-pr/scripts/verify-head.sh")


class VerifyHead(unittest.TestCase):
    branch = "topic/ship"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
                        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org")
        self.git("init", "--bare", "-b", self.branch, "remote repo")
        self.git("clone", "remote repo", "local")
        self.git("-C", "local", "commit", "--allow-empty", "-m", "intended")
        self.git("-C", "local", "push", "-u", "origin", self.branch)
        self.commit = self.git("-C", "local", "rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env,
                              capture_output=True, text=True, check=True).stdout.strip()

    def check(self, reason=None):
        result = subprocess.run(["sh", CHECK, "origin", self.branch, self.commit],
                                cwd=self.root / "local", env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1 if reason else 0, result.stderr)
        if reason:
            self.assertIn(reason, result.stderr)

    def test_push_then_collaborator_advance(self):
        self.check()
        self.git("clone", "remote repo", "other")
        self.git("-C", "other", "commit", "--allow-empty", "-m", "collaborator")
        self.git("-C", "other", "push")
        # Negative control: comparing HEAD with the tracking ref still passes.
        self.assertEqual(self.git("-C", "local", "rev-parse", "@{u}"), self.commit)
        self.check("remote head differs")
        self.assertEqual(self.git("-C", "local", "rev-parse", "@{u}"), self.commit)
        self.assertEqual(self.git("-C", "remote repo", "rev-parse", "HEAD"),
                         self.git("-C", "other", "rev-parse", "HEAD"))

    def test_missing_branch_with_same_named_tag(self):
        self.git("-C", "remote repo", "tag", self.branch)
        self.git("-C", "remote repo", "update-ref", "-d", "refs/heads/" + self.branch)
        self.check("source branch is missing")

    def test_distinct_push_destination(self):
        self.git("init", "--bare", "fork")
        self.git("-C", "local", "remote", "set-url", "--push", "origin", "../fork")
        self.check("source branch is missing")
        self.git("-C", "local", "push", "origin", self.branch)
        self.check()
        self.git("-C", "local", "remote", "set-url", "--add", "--push", "origin", "../second")
        self.check("expected one push URL")

    def test_relative_push_path_shadowed_by_remote(self):
        self.git("init", "--bare", "local/destination")
        self.git("-C", "local", "remote", "set-url", "--push", "origin", "destination")
        self.git("-C", "local", "remote", "add", "destination", "../remote repo")
        ref = "refs/heads/" + self.branch
        # A direct lookup sees the mirror, while push would create the branch.
        self.assertEqual(self.git("-C", "local", "ls-remote", "--refs", "destination", ref),
                         f"{self.commit}\t{ref}")
        self.assertIn("[new branch]", self.git("-C", "local", "push", "--porcelain",
                                              "--dry-run", "origin", self.branch))
        self.check("ambiguous push destination")
        self.git("-C", "local", "remote", "remove", "destination")
        self.check("source branch is missing")
        self.git("-C", "local", "push", "origin", self.branch)
        self.check()

    def test_unreachable_destination(self):
        self.git("-C", "local", "remote", "set-url", "--push", "origin", "../missing")
        self.check("could not query")

    def test_local_branch_switched_at_same_commit(self):
        self.git("-C", "local", "switch", "-c", "another")
        self.check("local branch or commit changed")

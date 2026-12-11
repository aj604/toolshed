"""Exercise the shipping gate against real, disposable Git worktrees."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


CHECK = (Path(__file__).resolve().parents[3]
         / "plugins/workbench/skills/commit-to-pr/scripts/preflight.sh")


class Preflight(unittest.TestCase):
    init_options = ()

    @classmethod
    def setUpClass(cls):
        cls.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        cls.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = self.repo = Path(temp.name)
        self.git("init", *self.init_options, "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.org")
        self.commit("base")
        self.git("switch", "-c", "topic")
        self.commit("topic")
        self.git("switch", "main")
        self.commit("main")

    def git(self, *args, code=0):
        result = subprocess.run(["git", *args], cwd=self.repo, env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout

    def stage(self, content):
        (self.repo / "file").write_text(content + "\n")
        self.git("add", "file")

    def commit(self, content):
        self.stage(content)
        self.git("commit", "-m", content)

    def check(self, reason=None):
        def snapshot():
            return (self.git("rev-parse", "HEAD"), self.git("ls-files", "--stage", "--", ":/"),
                    self.git("status", "--porcelain", "--branch"))

        before = snapshot()
        result = subprocess.run(["sh", CHECK], cwd=self.repo, env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(snapshot(), before)
        self.assertEqual(result.returncode, 1 if reason else 0, result.stderr)
        if reason:
            self.assertIn(reason, result.stderr)

    def test_resolved_merge_in_linked_worktree(self):
        self.git("worktree", "add", "-b", "ship", "linked")
        self.repo = self.root / "linked"
        self.git("merge", "topic", code=1)
        self.stage("resolved")
        self.assertFalse(self.git("ls-files", "-u"))
        self.check("MERGE_HEAD")
        self.repo = self.root
        self.check()

    def test_resolved_cherry_pick(self):
        self.git("cherry-pick", "topic", code=1)
        self.stage("resolved")
        self.assertFalse(self.git("ls-files", "-u"))
        self.check("CHERRY_PICK_HEAD")

    def test_resolved_revert(self):
        self.commit("later")
        self.git("revert", "--no-edit", "HEAD~1", code=1)
        self.stage("resolved")
        self.assertFalse(self.git("ls-files", "-u"))
        self.check("REVERT_HEAD")

    def test_rebase(self):
        self.git("rebase", "--merge", "topic", code=1)
        self.check("rebase-merge")

    def test_stash_conflict_outside_current_directory(self):
        self.stage("stash")
        self.git("stash", "push")
        self.commit("later")
        self.git("stash", "apply", code=1)
        self.repo = self.root / "nested"
        self.repo.mkdir()
        self.check("unmerged")

    def test_ordinary_clean_and_staged_work(self):
        self.check()
        self.stage("ready")
        self.check()
        self.git("commit", "-m", "ready")
        self.check()


class ReftablePreflight(Preflight):
    init_options = ("--ref-format=reftable",)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(["git", "init", *cls.init_options, directory],
                                    env=cls.env, capture_output=True, text=True)
            if result.returncode:
                raise unittest.SkipTest(result.stderr)


if __name__ == "__main__":
    unittest.main()

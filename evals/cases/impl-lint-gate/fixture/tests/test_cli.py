import contextlib
import io
import os
import tempfile
import unittest

from shelf import store
from shelf.cli import main

LOAN = {"member": "m1", "isbn": "9780306406157", "due": "2031-04-02"}


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "loans.json")
        store.save(self.path, [LOAN])

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([*argv, "--store", self.path])
        return code, out.getvalue(), err.getvalue()

    def test_list(self):
        code, out, _ = self.run_cli("list")
        self.assertEqual((code, out), (0, "2031-04-02  m1  9780306406157\n"))

    def test_return_removes_the_loan(self):
        code, _, _ = self.run_cli(
            "return", "--member", "m1", "--isbn", LOAN["isbn"]
        )
        self.assertEqual((code, store.load(self.path)), (0, []))

    def test_return_of_an_unknown_loan(self):
        code, _, err = self.run_cli("return", "--member", "m2", "--isbn", "1")
        self.assertEqual((code, err), (2, "no such loan\n"))
        self.assertEqual(store.load(self.path), [LOAN])

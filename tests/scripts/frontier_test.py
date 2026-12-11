"""Exercise dispatch decisions against simulated GitHub CLI responses."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       "plugins/workbench/skills/orchestrate-issues/scripts"))
import frontier


class FrontierTests(unittest.TestCase):
    def scan(self, last_state="open", error=None):
        def run(cmd, **kwargs):
            if cmd[1] == "pr":
                data = []
            elif cmd[2].endswith("/dependencies/blocked_by"):
                data = [dict(number=n, state="closed", title=str(n)) for n in range(1, 31)]
                if "--paginate" in cmd:
                    data.append(dict(number=31, state=last_state, title="Last blocker"))
                if error:
                    return subprocess.CompletedProcess(cmd, 1, json.dumps(data), error)
            else:
                data = dict(number=42, title="Feature", state="open", html_url="url",
                            issue_dependencies_summary=dict(total_blocked_by=31, blocked_by=1))
            return subprocess.CompletedProcess(cmd, 0, json.dumps(data), "")

        self.out, self.err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["frontier.py", "--repo", "o/r", "--issues", "42", "--json"]), \
             patch.object(subprocess, "run", run), \
             contextlib.redirect_stdout(self.out), contextlib.redirect_stderr(self.err):
            self.assertEqual(frontier.main(), 0)
        return json.loads(self.out.getvalue())

    def test_repeated_issue_numbers_dispatch_once(self):
        reads = []

        def gh(cmd):
            if cmd[0] == "pr":
                return []
            number = int(cmd[1].split("/")[-1])
            reads.append(number)
            return dict(number=number, title=str(number), state="open", html_url="url",
                        issue_dependencies_summary=dict(total_blocked_by=0, blocked_by=0))

        argv = ["frontier.py", "--repo", "o/r", "--issues", "042,7, 42 ,42,007", "--json"]
        with patch.object(sys, "argv", argv), patch.object(frontier, "gh", gh), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(frontier.main(), 0)
        result = json.loads(out.getvalue())
        self.assertEqual([n["number"] for n in result["ready"]], [7, 42])
        self.assertEqual(reads, [42, 7])

    def test_missing_total_requires_live_edges_before_dispatch(self):
        first = dict(number=1, title="First", state="open", html_url="url",
                     issue_dependencies_summary=dict(total_blocked_by=0, blocked_by=0))
        second = dict(number=2, title="Second", state="open", html_url="url")
        endpoint = ["api", "repos/o/r/issues/2/dependencies/blocked_by", "--paginate"]
        argv = ["frontier.py", "--repo", "o/r", "--issues", "1,2", "--json"]
        for response in ([first], [], SystemExit(1)):
            with self.subTest(response=response), patch.object(sys, "argv", argv), \
                 patch.object(frontier, "gh", side_effect=[first, second, [], response]) as gh, \
                 contextlib.redirect_stdout(io.StringIO()) as out:
                if isinstance(response, SystemExit):
                    with self.assertRaises(SystemExit):
                        frontier.main()
                    self.assertEqual(out.getvalue(), "")
                else:
                    self.assertEqual(frontier.main(), 0)
                    result = json.loads(out.getvalue())
                    self.assertEqual([n["number"] for n in result["ready"]],
                                     [1] if response else [1, 2])
                    if response:
                        self.assertFalse(result["blocked"][0]["summary_stale"])
                gh.assert_called_with(endpoint)

    def test_only_open_blocker_is_on_second_page(self):
        result = self.scan()
        self.assertEqual(result["ready"], [])
        self.assertEqual(result["blocked"][0]["open_blockers"], 1)

    def test_all_closed_edges_override_stale_summary(self):
        result = self.scan(last_state="closed")
        self.assertTrue(result["ready"][0]["summary_stale"])

    def test_failed_read_discards_partial_output(self):
        with self.assertRaises(SystemExit) as failure:
            self.scan(error="rate limit exceeded")
        self.assertEqual(failure.exception.code, 1)
        self.assertIn("rate limit exceeded", self.err.getvalue())
        self.assertEqual(self.out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()

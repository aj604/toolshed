"""Offline CLI checks for recovering a stack on a named foundation."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       "plugins/workbench/skills/incremental-enhancement-lanes/scripts"))
import lanes


BASE = "release/next"


def pr(n, base, merged=False):
    return dict(number=n, title=f"Round {n}", headRefName=f"lane/cli/r{n}",
                baseRefName=base, isDraft=True, isCrossRepository=False,
                state="MERGED" if merged else "OPEN", url=f"https://example.test/{n}",
                mergedAt="2026-10-01T00:00:00Z" if merged else None, reviewDecision=None)


class StackBase(unittest.TestCase):
    def report(self, prs, *args, human=False):
        flags = [] if human else ["--json"]
        stdout = io.StringIO()
        branches = [p["headRefName"] for p in prs if not p["mergedAt"]]
        with patch.object(sys, "argv", ["lanes.py", "--repo", "org/repo", *flags, *args]), \
                patch.object(lanes, "default_branch", return_value="main"), \
                patch.object(lanes, "pull_requests", return_value=prs), \
                patch.object(lanes, "remote_branches", return_value=branches), \
                redirect_stdout(stdout):
            self.assertEqual(lanes.main(), 0)
        return stdout.getvalue() if human else json.loads(stdout.getvalue())

    def test_multiple_open_prs_do_not_select_even_a_matching_newest_pr(self):
        prs = [pr(1, BASE), dict(pr(1, "main"), number=9)]
        report = self.report(prs)
        self.assertEqual(report, self.report(prs[::-1]))
        row = report["lanes"]["cli"]["rounds"][0]
        self.assertEqual(row["status"], "multiple open PRs")
        self.assertIsNone(row["pr"])
        self.assertEqual(row["open_prs"], [{"number": 1, "base": BASE},
                                           {"number": 9, "base": "main"}])
        self.assertEqual(len(report["problems"]), 1)
        self.assertIn("#1 -> release/next, #9 -> main", report["problems"][0])

    def test_text_distinguishes_ambiguous_parent_from_missing_pr(self):
        output = self.report([pr(1, "main"), dict(pr(1, BASE), number=8),
                              pr(2, "lane/cli/r1")], human=True)
        self.assertIn("multiple open PRs", output)
        self.assertIn("#1 -> main, #8 -> release/next", output)
        self.assertNotIn("no PR", output)
        self.assertNotIn("expected lane/cli/r1", output)

    def test_fork_and_history_do_not_compete_with_open_pr(self):
        report = self.report([pr(1, "main"), dict(pr(1, BASE), number=2, state="CLOSED"),
                              dict(pr(1, BASE, True), number=3),
                              dict(pr(1, BASE), number=4, isCrossRepository=True)])
        self.assertEqual(report["problems"], [])
        self.assertEqual(report["lanes"]["cli"]["rounds"][0]["pr"]["number"], 1)

    def test_deleted_merged_rounds_preserve_foundation(self):
        report = self.report([pr(1, BASE, True), pr(2, BASE, True)], "--base", BASE)
        self.assertEqual(report["default_branch"], "main")
        self.assertEqual(report["stack_base"], BASE)
        self.assertEqual(report["problems"], [])
        self.assertEqual(report["lanes"]["cli"]["next_base"], BASE)

    def test_stale_child_targets_recorded_foundation_after_merge(self):
        report = self.report([pr(1, BASE, True), pr(2, "lane/cli/r1")], "--base", BASE)
        self.assertEqual(len(report["problems"]), 1)
        self.assertIn(f"retarget the child onto {BASE}", report["problems"][0])

    def test_open_parent_still_required(self):
        report = self.report([pr(1, BASE), pr(2, BASE)], "--base", BASE)
        self.assertEqual(len(report["problems"]), 1)
        self.assertIn("expected lane/cli/r1", report["problems"][0])

    def test_wrong_foundation_is_detected(self):
        report = self.report([pr(1, "main")], "--base", BASE)
        self.assertIn(f"expected {BASE}", report["problems"][0])

    def test_omitting_base_does_not_infer_it_from_pr(self):
        report = self.report([pr(1, BASE)])
        self.assertIn("expected main", report["problems"][0])


if __name__ == "__main__":
    unittest.main()

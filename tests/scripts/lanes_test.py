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
    def report(self, prs, *args):
        stdout = io.StringIO()
        branches = [p["headRefName"] for p in prs if not p["mergedAt"]]
        with patch.object(sys, "argv", ["lanes.py", "--repo", "org/repo", "--json", *args]), \
                patch.object(lanes, "default_branch", return_value="main"), \
                patch.object(lanes, "pull_requests", return_value=prs), \
                patch.object(lanes, "remote_branches", return_value=branches), \
                redirect_stdout(stdout):
            self.assertEqual(lanes.main(), 0)
        return json.loads(stdout.getvalue())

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

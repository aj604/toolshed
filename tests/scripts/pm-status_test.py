"""Offline checks for pm-status issue recommendations."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/workbench/skills/pm-status/scripts"))
import gather


class ReadinessTest(unittest.TestCase):
    def collect(self, prs=(), blockers=(), children=()):
        def github(args, root):
            if args[:4] == ["issue", "list", "--state", "open"]:
                return [{"number": 7, "title": "Index"}]
            if args[:4] == ["pr", "list", "--state", "open"]:
                return prs
            if args[0] == "api":
                return blockers if args[1].endswith("/blocked_by") else children
            return []

        with patch.object(gather, "gh_json", side_effect=github):
            facts, _, _ = gather.github_section(".", gather.NOW, "owner/repo", "main")
        return facts["issues_open"][0], gather.frontier_snapshot(facts)

    def test_incomplete_evidence_cannot_unlock_work(self):
        previous = {"7": {"title": "Index", "state": "blocked"}}
        for missing in ("prs", "blockers", "children"):
            with self.subTest(missing=missing):
                issue, snapshot = self.collect(**{missing: None})
                self.assertIsNone(issue["ready"])
                self.assertEqual(snapshot["7"]["state"], "unknown")
                self.assertEqual(gather.frontier_changes(previous, snapshot), [])

    def test_pr_limit_leaves_unmatched_issues_unknown(self):
        prs = [{"number": n} for n in range(10, 110)]
        issue, _ = self.collect(prs=prs)
        self.assertIsNone(issue["has_open_pr"])
        self.assertIsNone(issue["ready"])

        # A match still counts even if more PRs might exist.
        prs[-1]["body"] = "Part of #7"
        issue, _ = self.collect(prs=prs)
        self.assertIs(issue["has_open_pr"], True)
        self.assertIs(issue["ready"], False)

    def test_positive_evidence_survives_other_failures(self):
        for state, args in [
            ("blocked", dict(prs=None, blockers=[{"number": 2, "state": "open"}])),
            ("parent", dict(blockers=None, children=[{"number": 8, "title": "Child", "state": "open"}])),
            ("in_progress", dict(children=None, prs=[{"number": 9, "body": "Part of #7"}])),
        ]:
            with self.subTest(state=state):
                issue, snapshot = self.collect(**args)
                self.assertIs(issue["ready"], False)
                self.assertEqual(snapshot["7"]["state"], state)

    def test_successful_empty_lookups_allow_ready_work(self):
        issue, snapshot = self.collect()
        self.assertIs(issue["has_open_pr"], False)
        self.assertIs(issue["ready"], True)
        self.assertEqual(snapshot["7"]["state"], "ready")


if __name__ == "__main__":
    unittest.main()

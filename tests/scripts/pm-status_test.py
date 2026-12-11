"""Offline checks for pm-status issue recommendations and report coverage."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/workbench/skills/pm-status/scripts"))
import check_report
import gather


class ReportCoverageTest(unittest.TestCase):
    draft = """## shop since yesterday

Main is green.

**Landed on main** nothing today.
**In flight:** nothing, since there are no open PRs.
**Needs you** nothing urgent.
**Next up**
1. **Test `main`:** verify the release build.
2. **Update `README.md`:** document the installation steps.
"""

    def test_unavailable_list_requires_disclosure_in_flight(self):
        disclosed = self.draft.replace("nothing, since there are no open PRs.", "Open PR data unavailable.")
        for facts in ({}, {"github": {"unavailable": True}}, {"github": {"open": None}}):
            with self.subTest(facts=facts):
                problems = check_report.check(self.draft, facts)
                self.assertEqual(len(problems), 1)
                self.assertIn("Open PR data unavailable", problems[0])
                self.assertEqual(check_report.check(disclosed, facts), [])

    def test_disclosure_does_not_excuse_an_empty_claim_in_flight(self):
        for facts in ({}, {"github": {"unavailable": True}}, {"github": {"open": None}}):
            for claim in ("No open PRs.", "nothing, since there are no open PRs.",
                          "Zero open pull requests.", "**0** open PRs.", "No PRs are open.",
                          "Open PRs: none.", "No PRs.", "No open PR.", "Nothing in flight.", "None."):
                for flight in (claim + "\n- Open PR data unavailable.",
                               "Open PR data unavailable.\n- " + claim):
                    with self.subTest(facts=facts, flight=flight):
                        draft = self.draft.replace("nothing, since there are no open PRs.", flight)
                        problems = check_report.check(draft, facts)
                        self.assertTrue(any("In flight" in problem for problem in problems))

    def test_unavailable_pr_count_in_picture(self):
        draft = self.draft.replace("nothing, since there are no open PRs.",
                                   "Open PR data unavailable.\n```\nOpen PRs: 0\nLocal branches: 2\n```")
        for facts in ({}, {"github": {"unavailable": True}}, {"github": {"open": None}}):
            with self.subTest(facts=facts):
                problems = check_report.check(draft, facts)
                self.assertTrue(any("Remove the claim" in problem for problem in problems))
                self.assertEqual(check_report.check(draft.replace("Open PRs: 0\n", ""), facts), [])
        self.assertEqual(check_report.check(draft.replace("Open PR data unavailable.", ""),
                                            {"github": {"open": []}}), [])

    def test_disclosure_elsewhere_does_not_excuse_an_empty_claim(self):
        draft = self.draft.replace("Main is green.", "Open PR data unavailable.")
        problems = check_report.check(draft, {"github": {"open": None}})
        self.assertEqual(len(problems), 1)
        self.assertIn("In flight", problems[0])

    def test_disclosure_can_accompany_local_work(self):
        draft = self.draft.replace("nothing, since there are no open PRs.",
                                   "\n- Open PR data unavailable.\n- Local edits on `index`. No PR data for this branch.")
        self.assertEqual(check_report.check(draft, {"github": {"open": None}}), [])

    def test_verified_empty_list_and_shape_only_need_no_disclosure(self):
        self.assertEqual(check_report.check(self.draft, {"github": {"open": []}}), [])
        self.assertEqual(check_report.check(self.draft), [])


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

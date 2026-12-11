"""Offline checks for issue-progress's analysis and parsers. Run: python3 tests/scripts/issue-progress_test.py"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plugins/workbench/skills/issue-progress/scripts"))
from issue_progress import analyse, closed_refs, render_html, summary, make_label

R = "o/r"


def issue(title, state="open", reason="", kids=(), blocked=()):
    return {"title": title, "state": state, "reason": reason,
            "kids": [f"{R}#{k}" if isinstance(k, int) else k for k in kids],
            "blockedBy": [f"{R}#{b}" if isinstance(b, int) else b for b in blocked]}


def ref(n):
    return f"{R}#{n}"


def graph(**kw):
    return {ref(int(k[1:])): v for k, v in kw.items()}


class Statuses(unittest.TestCase):
    def test_closed_reasons_and_open_states(self):
        g = graph(
            i1=issue("root", kids=[2, 3, 4, 5, 6, 7]),
            i2=issue("done", "closed", "completed"),
            i3=issue("dropped", "closed", "not_planned"),
            i4=issue("dup", "closed", "duplicate"),
            i5=issue("pr open"),
            i6=issue("blocked", blocked=[5]),
            i7=issue("ready"),
        )
        r = analyse(g, ref(1), {ref(5): [{"number": 10, "draft": False, "base": "main"}]}, {}, "main")
        self.assertEqual(r["totals"], {"done": 1, "flight": 1, "ready": 1, "blocked": 1, "dropped": 2})
        self.assertEqual(r["leaves"], 4, "dropped issues are neither done nor left")
        self.assertEqual(r["dropped"], [ref(3), ref(4)])

    def test_closed_without_reason_counts_done(self):
        g = graph(i1=issue("root", kids=[2]), i2=issue("old", "closed", ""))
        self.assertEqual(analyse(g, ref(1), {}, {})["totals"]["done"], 1)

    def test_ancestor_blocker_blocks_leaf(self):
        g = graph(i1=issue("root", kids=[2, 9]), i2=issue("feat", kids=[3], blocked=[9]),
                  i3=issue("leaf"), i9=issue("gate"))
        r = analyse(g, ref(1), {}, {})
        leaf = next(i for i in r["open"] if i["issue"] == ref(3))
        self.assertEqual((leaf["status"], leaf["blockers"]), ("blocked", [ref(9)]))

    def test_root_that_is_a_leaf(self):
        g = graph(i1=issue("solo"))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual((r["leaves"], r["totals"]["ready"]), (1, 1))
        self.assertEqual(len(r["groups"]), 1)


class Dependencies(unittest.TestCase):
    def test_parent_blocker_expands_to_its_open_leaves_and_unlocks_is_transitive(self):
        g = graph(
            i1=issue("root", kids=[2, 5, 6]),
            i2=issue("feat A", kids=[3, 4]),
            i3=issue("a1"), i4=issue("a2", "closed", "completed"),
            i5=issue("b", blocked=[2]),
            i6=issue("c", blocked=[5]),
        )
        r = analyse(g, ref(1), {}, {})
        by = {i["issue"]: i for i in r["open"]}
        self.assertEqual(by[ref(3)]["unlocks"], 2)
        self.assertEqual(r["critical_path"], [ref(3), ref(5), ref(6)])

    def test_cycle_is_reported_and_does_not_hang(self):
        g = graph(i1=issue("root", kids=[2, 3]), i2=issue("x", blocked=[3]), i3=issue("y", blocked=[2]))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(len(r["critical_path"]), 2)
        self.assertTrue(any("cycle" in w for w in r["warnings"]))
        again = analyse(g, ref(1), {}, {})
        self.assertEqual(r["critical_path"], again["critical_path"], "deterministic")

    def test_cycle_shows_only_the_loop_and_skipped_dependency(self):
        g = graph(i1=issue("root", kids=[2, 3, 4, 5]), i2=issue("outside", blocked=[3]),
                  i3=issue("a", blocked=[5]), i5=issue("b", blocked=[4]), i4=issue("c", blocked=[3]))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(r["warnings"], [
            "blocked-by cycle (each waits for the next): o/r#3 → o/r#5 → o/r#4 → o/r#3. "
            "Critical path skips o/r#4 waiting on o/r#3."
        ])
        self.assertEqual(r["critical_path"], [ref(4), ref(5), ref(3), ref(2)])
        self.assertIn("#3 → #5 → #4 → #3", summary(r, make_label(R)))

    def test_cycle_explains_inherited_and_expanded_parent_links(self):
        g = graph(i1=issue("root", kids=[2, 4]), i2=issue("feature", kids=[3], blocked=[4]),
                  i3=issue("child"), i4=issue("gate", blocked=[2]))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(r["critical_path"], [ref(4), ref(3)])
        self.assertEqual(r["warnings"], [
            "blocked-by cycle (each waits for the next): o/r#3 → o/r#4 → o/r#3. "
            "Critical path skips o/r#4 waiting on o/r#3. "
            "o/r#3's ancestor o/r#2 is blocked by o/r#4. "
            "o/r#4 is blocked by o/r#3's ancestor o/r#2."
        ])
        self.assertIn("#3's ancestor #2 is blocked by #4", summary(r, make_label(R)))

    def test_direct_cycle_ignores_unrelated_inherited_blocker(self):
        g = graph(i1=issue("root", kids=[2, 4, 5]), i2=issue("feature", kids=[3], blocked=[5]),
                  i3=issue("child", blocked=[4]), i4=issue("gate", blocked=[3]), i5=issue("other"))
        self.assertEqual(analyse(g, ref(1), {}, {})["warnings"], [
            "blocked-by cycle (each waits for the next): o/r#3 → o/r#4 → o/r#3. "
            "Critical path skips o/r#4 waiting on o/r#3."
        ])

    def test_shared_blocker_is_not_a_cycle(self):
        g = graph(i1=issue("root", kids=[2, 3, 4, 5]), i2=issue("join", blocked=[3, 4]),
                  i3=issue("left", blocked=[5]), i4=issue("right", blocked=[5]), i5=issue("gate"))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(r["warnings"], [])
        self.assertEqual(r["critical_path"], [ref(5), ref(3), ref(2)])

    def test_external_blocker(self):
        g = graph(i1=issue("root", kids=[2]), i2=issue("x", blocked=["other/repo#7"]))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(r["external_blockers"], ["other/repo#7"])
        self.assertEqual(r["open"][0]["status"], "blocked")


class BlindSpots(unittest.TestCase):
    def test_landing_and_straggler(self):
        g = graph(
            i1=issue("root", kids=[2, 4]),
            i2=issue("open parent, all done", kids=[3]), i3=issue("x", "closed", "completed"),
            i4=issue("closed parent, open kid", "closed", "completed", kids=[5]), i5=issue("y"),
        )
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(r["landing"], [ref(2)])
        self.assertTrue(any(ref(4) in w and "open sub-issues" in w for w in r["warnings"]))

    def test_root_fully_done_but_open_is_landing(self):
        g = graph(i1=issue("root", kids=[2]), i2=issue("x", "closed", "completed"))
        self.assertEqual(analyse(g, ref(1), {}, {})["landing"], [ref(1)])

    def test_notes_on_non_leaf_or_unknown_warn(self):
        g = graph(i1=issue("root", kids=[2]), i2=issue("feat", kids=[3]), i3=issue("x"))
        r = analyse(g, ref(1), {}, {ref(2): "impl", ref(99): "impl", ref(3): "impl-3"})
        self.assertEqual(r["open"][0]["status"], "flight")
        self.assertEqual(len([w for w in r["warnings"] if w.startswith("--note")]), 2)


class Hazards(unittest.TestCase):
    def test_parent_blocker_needs_manual_close(self):
        g = graph(i1=issue("root", kids=[2, 5]), i2=issue("split", kids=[3, 4]),
                  i3=issue("a", "closed", "completed"), i4=issue("b"), i5=issue("after", blocked=[2]))
        r = analyse(g, ref(1), {}, {})
        self.assertEqual(r["manual_close"], [{"issue": ref(2), "gates": [ref(5)], "open_below": [ref(4)], "due": False}])
        r = analyse(g, ref(1), {ref(4): [{"number": 9, "draft": False, "base": "main"}]}, {}, "main")
        self.assertTrue(r["manual_close"][0]["due"], "due once everything below is in flight")

    def test_leaf_blocker_is_not_manual_close(self):
        g = graph(i1=issue("root", kids=[2, 3]), i2=issue("a"), i3=issue("b", blocked=[2]))
        self.assertEqual(analyse(g, ref(1), {}, {})["manual_close"], [])

    def test_pr_into_feature_branch_and_draft(self):
        g = graph(i1=issue("root", kids=[2, 3]), i2=issue("a"), i3=issue("b"))
        closers = {ref(2): [{"number": 7, "draft": True, "base": "feature/x"}],
                   ref(3): [{"number": 8, "draft": False, "base": "main"}]}
        r = analyse(g, ref(1), closers, {}, "main")
        self.assertEqual(len(r["pr_hazards"]), 2)
        self.assertTrue(all("#7" in h and "#8" not in h for h in r["pr_hazards"]))

    def test_many_prs_into_one_feature_branch_collapse_to_one_line(self):
        g = graph(i1=issue("root", kids=[2, 3, 4]), i2=issue("a"), i3=issue("b"), i4=issue("c"))
        closers = {ref(n): [{"number": 10 + n, "draft": False, "base": "feature/x"}] for n in (2, 3, 4)}
        r = analyse(g, ref(1), closers, {}, "main")
        self.assertEqual(len(r["pr_hazards"]), 1)
        self.assertIn("3 PRs target feature/x", r["pr_hazards"][0])

    def test_one_draft_closing_two_leaves_counts_once_per_hazard(self):
        g = graph(i1=issue("root", kids=[2, 3]), i2=issue("a"), i3=issue("b"))
        pr = {"number": 7, "draft": True, "base": "feature/x"}
        r = analyse(g, ref(1), {ref(2): [pr], ref(3): [pr]}, {}, "main")
        self.assertEqual(r["totals"]["flight"], 2)
        self.assertEqual(len(r["pr_hazards"]), 2)
        for hazard in r["pr_hazards"]:
            self.assertEqual(hazard.count("#7"), 1)
            self.assertNotIn("2 PRs", hazard)
            self.assertIn(ref(2), hazard)
            self.assertIn(ref(3), hazard)

    def test_landing_pr_reports_draft_and_base_hazards(self):
        g = graph(i1=issue("root", kids=[2]), i2=issue("done", "closed"))
        pr = {"number": 9, "draft": True, "base": "feature/x"}
        r = analyse(g, ref(1), {ref(1): [pr]}, {}, "main")
        self.assertTrue(any("feature/x" in h for h in r["pr_hazards"]))
        self.assertTrue(any("draft" in h for h in r["pr_hazards"]))
        self.assertTrue(any("landing" in h for h in r["pr_hazards"]))


class Parsing(unittest.TestCase):
    def test_closed_refs(self):
        body = "Closes #1, #2 and #3\n#7 is related\nFixes: other/x#4\nPart of #5\nresolved #6"
        self.assertEqual(closed_refs(body, R), {ref(1), ref(2), ref(3), "other/x#4", ref(6)})

    def test_landing_pr_on_a_parent_is_reported(self):
        g = graph(i1=issue("root", kids=[2]), i2=issue("feat", kids=[3]), i3=issue("x", "closed", "completed"))
        r = analyse(g, ref(1), {ref(2): [{"number": 50, "draft": False, "base": "main"}]}, {}, "main")
        self.assertTrue(any("#50" in h and "landing" in h for h in r["pr_hazards"]))

    def test_render_and_summary_smoke(self):
        g = graph(i1=issue("Feature: root <b>", kids=[2, 3]), i2=issue("a"), i3=issue("b", blocked=[2]))
        r = analyse(g, ref(1), {}, {})
        lab = make_label(R)
        page = render_html(r, g, lab, "now")
        self.assertIn("&lt;b&gt;", page)
        self.assertNotIn("o/r#", summary(r, lab))


if __name__ == "__main__":
    unittest.main()

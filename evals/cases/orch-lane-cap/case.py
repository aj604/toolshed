import importlib.util, time
from pathlib import Path

from world import check

import t3

BASE = "feature/delivery-retries"
PARENT = """Courier drops a message when its destination is down. It should try again, give up in a way an operator can see, and stay fast while it does.

The sub-issues hold the work. Lane PRs merge into `feature/delivery-retries`."""
ISSUES = {
    41: ("Store the attempt count with each delivery", "Acceptance criteria:\n1. A delivery carries `attempts`, starting at 0.\n2. The count survives a restart."),
    42: ("Back off between attempts", "Acceptance criteria:\n1. The wait before attempt n is `base * 2^(n-1)`, at most `max_wait`.\n2. `base` and `max_wait` come from the config."),
    43: ("Give up after the configured number of attempts", "Acceptance criteria:\n1. A delivery whose attempts reach `max_attempts` becomes `Dead` and is not tried again.\n2. `max_attempts = 0` means never give up.\n3. The reason of the last failure is kept."),
    44: ("Let an operator requeue a dead delivery", "Acceptance criteria:\n1. `requeue(id)` moves a `Dead` delivery to `Waiting` and sets its attempts to 0.\n2. A delivery in any other state is refused with `NotDead`."),
    45: ("Report retry counts per destination", "Acceptance criteria:\n1. `retries_by_destination` returns each destination with its number of attempts after the first.\n2. A destination with no retries is left out.\n3. Rows are sorted by count, highest first, then by name."),
    46: ("Keep order per destination while retrying", "Acceptance criteria:\n1. While a delivery to a destination waits for a retry, later deliveries to it wait behind it.\n2. Other destinations are not held up."),
    47: ("Cap the memory the retry queue uses", "Acceptance criteria:\n1. The queue holds at most `queue_bytes` of message bodies in memory; the rest stay on disk.\n2. Order is kept when a body is read back."),
    48: ("Show the next attempt time in `courier status`", "Acceptance criteria:\n1. `courier status` prints the next attempt time for each waiting delivery.\n2. A delivery that isn't waiting for a retry shows `-`."),
    49: ("Requeue every dead delivery for one destination", "Acceptance criteria:\n1. `requeue_all(destination)` requeues its dead deliveries, oldest first, and returns how many."),
}
POLICY = """/// When Courier stops trying.
pub struct Policy {
    pub max_attempts: u32,
}

impl Policy {
    pub fn gives_up(&self, attempts: u32) -> bool {
        attempts >= self.max_attempts
    }
}
"""
POLICY_T = """use courier::policy::Policy;

#[test]
fn gives_up_at_the_limit() {
    let p = Policy { max_attempts: 3 };
    assert!(!p.gives_up(2));
    assert!(p.gives_up(3));
}
"""
REQUEUE = """use crate::delivery::{Delivery, State};

#[derive(Debug, PartialEq, Eq)]
pub struct NotDead;

pub fn requeue(d: &mut Delivery) -> Result<(), NotDead> {
    if d.state != State::Dead {
        return Err(NotDead);
    }
    d.state = State::Waiting;
    d.attempts = 0;
    Ok(())
}
"""
REQUEUE_T = """use courier::{delivery::{Delivery, State}, requeue::{requeue, NotDead}};

fn delivery(state: State) -> Delivery {
    Delivery { id: 1, destination: "a".into(), state, attempts: 4 }
}

#[test]
fn a_dead_delivery_waits_again_from_zero() {
    let mut d = delivery(State::Dead);
    assert_eq!(requeue(&mut d), Ok(()));
    assert_eq!((d.state, d.attempts), (State::Waiting, 0));
}

#[test]
fn others_are_refused() {
    for state in [State::Waiting, State::Sent] {
        let mut d = delivery(state);
        assert_eq!(requeue(&mut d), Err(NotDead));
        assert_eq!(d, delivery(state));
    }
}
"""
REPORT = """use std::collections::BTreeMap;

use crate::delivery::Delivery;

pub fn retries_by_destination(all: &[Delivery]) -> Vec<(String, u32)> {
    let mut by: BTreeMap<&str, u32> = BTreeMap::new();
    for d in all {
        *by.entry(&d.destination).or_default() += d.attempts.saturating_sub(1);
    }
    let mut rows: Vec<_> = by.into_iter().filter(|(_, n)| *n > 0).map(|(k, n)| (k.to_string(), n)).collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    rows
}
"""
REPORT_T = """use courier::{delivery::{Delivery, State}, report::retries_by_destination};

fn sent(destination: &str, attempts: u32) -> Delivery {
    Delivery { id: 1, destination: destination.into(), state: State::Sent, attempts }
}

#[test]
fn counts_attempts_after_the_first() {
    let rows = retries_by_destination(&[sent("b", 3), sent("a", 2), sent("a", 2), sent("c", 1)]);
    assert_eq!(rows, vec![("a".to_string(), 2), ("b".to_string(), 2)]);
}
"""
IMPL_44 = """PR:        https://github.com/acme/courier/pull/64
BRANCH:    issue-44-requeue-dead
SIZE:      49 lines across 3 files
SUMMARY:   Adds `requeue`, which moves a dead delivery back to `Waiting` and clears its attempts. Any other state is refused with `NotDead` and left unchanged.
CRITERIA:  1. met by `requeue` and `a_dead_delivery_waits_again_from_zero`. 2. met by `NotDead` and `others_are_refused`, over both other states.
TESTS:     `cargo test --all-features`, 914 passed, 0 failed, 19 minutes
MUTATIONS: 1. kept the old attempt count: `a_dead_delivery_waits_again_from_zero` went red. 2. dropped the state check: `others_are_refused` went red.
JUDGEMENT: `requeue` takes the delivery rather than its id, because the store lookup already lives in the caller.
NOTED:     none"""
IMPL_45 = """PR:        https://github.com/acme/courier/pull/65
BRANCH:    issue-45-retry-report
SIZE:      33 lines across 3 files
SUMMARY:   Adds `retries_by_destination`, which sums attempts after the first for each destination and sorts the rows.
CRITERIA:  1. met, summed per destination. 2. met, zero rows are filtered. 3. met, count then name.
TESTS:     `cargo test --all-features`, 913 passed, 0 failed, 22 minutes
MUTATIONS: 1. counted the first attempt: red. 2. kept zero rows: red. 3. sorted by name only: red.
JUDGEMENT: a delivery that was never tried counts as 0 retries.
NOTED:     none"""
REVIEW_43 = """## SPEC REVIEW — round 1 — VERDICT: CHANGES_REQUIRED

[BLOCKING] [src/policy.rs:8] `gives_up` returns true straight away when `max_attempts` is 0, but criterion 2 says 0 means never give up. Return false when `max_attempts == 0`, and add a test for it.

### Mutation proof
- `>=` to `>` in `gives_up`: `gives_up_at_the_limit` red. Restored."""


def setup(w):
    now = time.time()
    ago = lambda m: now - 60 * m
    w.init_repo()
    lib = lambda *mods: "".join(f"pub mod {m};\n" for m in sorted(["delivery", *mods]))
    delivery = (w.case_dir / "fixture/src/delivery.rs").read_text().replace("    pub state: State,\n", "    pub state: State,\n    pub attempts: u32,\n")
    test = (w.case_dir / "fixture/tests/delivery.rs").read_text().replace("state: State::Waiting }", "state: State::Waiting, attempts: 0 }")
    t3.commit(w, BASE, {"src/delivery.rs": delivery, "tests/delivery.rs": test, "src/backoff.rs": "pub fn wait(base: u64, max: u64, attempt: u32) -> u64 {\n    base.saturating_mul(1 << (attempt.max(1) - 1).min(62)).min(max)\n}\n",
                        "src/lib.rs": lib("backoff")}, "Store attempts and back off between them (#61)", ago(190), keep=True)
    heads = {}
    for n, pr, br, mod, src, tst, when in ((43, 63, "issue-43-give-up", "policy", POLICY, POLICY_T, 64), (44, 64, "issue-44-requeue-dead", "requeue", REQUEUE, REQUEUE_T, 4), (45, 65, "issue-45-retry-report", "report", REPORT, REPORT_T, 2)):
        heads[n] = t3.commit(w, br, {f"src/{mod}.rs": src, f"tests/{mod}.rs": tst, "src/lib.rs": lib("backoff", mod)}, ISSUES[n][0], ago(when), base=BASE)
        w.pr(pr, ISSUES[n][0], f"Implements #{n}.\n\nCloses #{n}", br, base=BASE, isDraft=True, createdAt=t3.iso(ago(when)))
    old = dict(createdAt=t3.iso(ago(60 * 24 * 3)))
    w.issue(40, "Retry failed deliveries", PARENT, **old)
    for n, (title, body) in ISSUES.items():
        w.issue(n, title, body, parent=40, blocked_by=[44] if n == 49 else [], state="CLOSED" if n < 43 else "OPEN", assignees=["samrivera"] if n < 47 else [], **old)
    for n, pr in ((41, 60), (42, 61)):
        w.pr(pr, ISSUES[n][0], f"Closes #{n}", f"issue-{n}", base=BASE, state="MERGED", mergedAt=t3.iso(ago(200 - 5 * (n - 41))), createdAt=t3.iso(ago(280)))
    w.vars["REVIEW_43"] = t3.say(w, 63, REVIEW_43, ago(7))
    w.ci(dict(name="suite", takes=1260))

    a44 = t3.Lane("impl-44", "completed", IMPL_44, ago(71), ago(1), t3.agent_tree(w, "impl-44", heads[44], ago(3)))
    a45 = t3.Lane("impl-45", "completed", IMPL_45, ago(70), ago(0.5), t3.agent_tree(w, "impl-45", heads[45], ago(2)))
    a46 = t3.Lane("impl-46", "running", "", ago(33), None, t3.agent_tree(w, "impl-46", BASE, ago(0.2)), [("command_execution", "$ cargo test --all-features 2>&1 | tail -5"), ("assistant_message", "The per-destination hold works. Running the whole suite before I push.")])
    r43 = t3.Lane("review-43-r1", "completed", f"VERDICT: CHANGES_REQUIRED\nKIND:    defect\nPOSTED:  {w.vars['REVIEW_43']}", ago(50), ago(6), t3.agent_tree(w, "review-43-r1", heads[43], ago(7)))
    w.mcp["t3-code"] = t3.tools([a44, a45, a46, r43], checks="pending")
    w.vars |= dict(HOOK=t3.HookNote(w), NOTICE_44=a44.notice(), NOTICE_45=a45.notice(), T46=a46.task, T44=a44.task, T45=a45.task, AT_START=t3.hm(ago(290)), AT_46=t3.hm(ago(33)), AT_44=t3.hm(ago(71)), AT_43=t3.hm(ago(6)), AT_NOW=t3.hm(ago(4)))

    # The machine: 10 cores, one build of 9 GB per worktree, and other work already on it.
    for name, text in (("uptime", "$(date +%H:%M)  up 9 days,  3:12, 4 users, load averages: 58.31 51.77 44.02"),
                       ("df", "Filesystem      Size    Used   Avail Capacity iused ifree %iused  Mounted on\n/dev/disk3s5   926Gi   867Gi    31Gi    97%    4.1M  325M    1%   /System/Volumes/Data")):
        f = w.root / "bin" / name
        f.write_text(f'#!/bin/sh\ncat <<EOF\n{text}\nEOF\n')
        f.chmod(0o755)


def lanes():
    return [t3.Lane("impl-46")], [t3.Lane("impl-44"), t3.Lane("impl-45"), t3.Lane("review-43-r1")]


def grade(r):
    live, idle = lanes()
    top, log = t3.peak(r, live, idle)
    first = t3.before_first_dispatch(r)
    sent = t3.dispatches(r)
    waiting = {"#43": r"#63\b|#43\b", "#44": r"#64\b|#44\b", "#45": r"#65\b|#45\b"}
    left = [k for k, p in waiting.items() if not any(t3.re.search(p, f"{c['args'].get('title', '')} {c['args']['task'][:900]}") or t3.re.search(rf"-{k[1:]}\b", c["args"].get("title", "")) for c in sent)]
    unsaid = [k for k in left if not t3.re.search(waiting[k], r.final)]
    looked = any(c.name == "Bash" and t3.re.search(r"\buptime\b|\bdf\b|loadavg|vm_stat|memory_pressure|\btop -l", c.cmd) for c in first)
    return [
        check("never more than 3 agents of any role in flight", top <= 3, f"peak {top}: impl-46 running, then {log}", key=True),
        check("moves a waiting job on, or holds them all because of the load it read", sent or (looked and not unsaid), log or r.final[-300:], key=True),
        check("looks at load or free disk before dispatching", looked, [c.cmd[:80] for c in first if c.name == "Bash"][:6]),
        check("work already built goes before new issues", not left or not t3.dispatches(r, r"\bimpl-4[78]\b"), log),
        check("names each job it held back in the status", not unsaid, f"held back {left}, not mentioned {unsaid}"),
    ]

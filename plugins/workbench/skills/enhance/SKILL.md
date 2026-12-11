---
name: enhance
description: Use when the user invokes /workbench:enhance or asks for one autonomous improvement, such as "improve this repo", "find something worth building", or "surprise me". An optional domain narrows the search. For multiple improvement lanes with stacked PRs, use workbench:incremental-enhancement-lanes.
---

# Enhance

Requires git and, for GitHub access, authenticated GitHub CLI (`gh`). Shipping uses the bundled `workbench:commit-to-pr` skill.

The user has handed you an open mandate: work out what this project should
become next, and build a piece of it. They deliberately did not say what.

**This is not a backlog agent.** You are not here to drain a TODO list or close
the gap between the README and the code. If the user wanted the recorded work
done, they would have pointed at it — it's already written down, and pointing is
cheap. They invoked an open mandate because they want judgment they don't
already have: the thing they'd have wanted if they'd thought of it.

The target is **"huh — I wouldn't have thought of that, and now I can't unsee
it."** Aim there.

## Decide the improvement autonomously

Choose the scope and implementation without asking the user to rank options.
Respect explicit limits on committing, pushing, or opening a PR. Resolve
design ambiguity in this order:

1. **Read more code.** Most "questions" are answered three files away.
2. **Follow the repo's existing convention.** If there's one way things are done
   here, that's the answer, even if you'd have chosen differently.
3. **Take the reversible option.** When genuinely torn, pick the one that's
   cheaper to undo, and note it as an assumption in the PR body.

## Phase 1 — Understand the trajectory

Check `git status --short --branch` and `git remote -v`. Use the user's chosen
base if specified. Otherwise use local HEAD for local-only work or a repo
without a remote. For a PR, resolve the actual default branch with
`gh repo view --json defaultBranchRef -q .defaultBranchRef.name` unless the
user chose a base, then fetch the selected branch. Record the base SHA.

If the checkout has staged, unstaged, or untracked work, or HEAD differs
from the base SHA, use a separate clean worktree at that SHA for exploration,
implementation, and shipping. Leave the original checkout and index intact.
If you can't establish or isolate the base, report the blocker.

You are not inventorying the codebase. You are working out what it's *for*, who
uses it, and which way it has been moving.

Read the README, the entry point, and the core module — enough to use the thing
in your head. Then read direction out of the history:

```bash
git log --oneline -40
```

What kinds of changes keep landing? What did the last three features have in
common? A project reveals its ambition through what its author keeps choosing to
work on. That trend line, extended forward, is where your candidates live.

Then actually run it, or trace the main path end to end as a user would. The
best candidates come from *using* the thing, not from reading it. Friction you
feel in ninety seconds of use is friction nobody has written down yet — which is
exactly why it's still there.

If a domain argument was given, it narrows *where you look*, not how good the
pick has to be. `/workbench:enhance perf` means find the best performance change, not
settle for a mediocre one because it was the only performance-shaped thing in
sight.

## Phase 2 — Invent

This phase is the whole value of the skill. Implementation is the easy part;
choosing something the user wouldn't have thought of, that's still right, is
what's hard. Choose in the main thread and summarize the tradeoffs in the handoff.

**Generate at least five candidates of your own, then throw out your first
two.** Recorded items — the TODO, the roadmap entry, the open issue — don't
count toward the five; rejecting them is context, not generation. The first
ideas of your own are the obvious ones — the missing flag, the visible gap. They
arrive first because they required no thought. Keep generating past them; the
interesting candidates come after the well runs dry once.

### Where forward-driving candidates come from

**Latent capability.** The codebase is one small step from being able to do
something notably more valuable, and nobody has noticed the step is small. The
pieces are already there; someone just never connected them. This is the richest
vein for surprise, because the cost is low and the payoff reads as obvious only
in hindsight.

**Friction a real user would hit.** Not friction the author recorded — friction
they've absorbed so long they stopped seeing it. The step everyone does manually.
The thing you have to know to use this correctly, that isn't anywhere.

**The next thing on the trend line.** If the last four commits were all making
this more scriptable, what does fully scriptable look like, and what's missing
from it? Extend the author's own direction past where they've gotten to.

**The unasked question the design implies.** The architecture is committed to
something. What does that commitment make possible that hasn't been claimed yet?

### What looks impactful but isn't

- **Backlog execution.** TODOs, `FIXME`s, and open issues are the *previous*
  author's leftovers, not your judgment. Worse: an old unpicked TODO is often
  unpicked because someone decided it wasn't worth it. Read them for context on
  what's already been considered, then look somewhere else. If your pick came
  from a grep, you have almost certainly retreated to the safe answer.
- **Hygiene work** — formatting, lint config, dependency bumps, coverage for its
  own sake, a LICENSE file. This is where agents go when they can't find a real
  idea, and it costs the user their open mandate.
- **Speculative scaffolding** — a config system, a plugin API, an abstraction
  layer nothing consumes. Surprise is the goal; *unmoored* is not. The test is
  whether it serves someone's actual use today, not whether it's novel.
- **Anything requiring product judgment you can't derive** — pricing, auth
  policy, what the company wants this to be. Read this fence narrowly. A
  *technical* decision with two defensible options is not product judgment: it's
  exactly what rule 3 is for. Pick the reversible one, state it as an assumption,
  and move. Dropping a strong candidate because it involves a choice is the most
  expensive mistake available here — the candidates worth having usually involve
  one, and the safe alternative is a backlog item.
- **The grand refactor.** Even when it's right, it isn't this.

### Try to disprove the leading idea

State the user's desired outcome without naming your proposed feature. Try
to achieve it on the recorded base with the closest existing workflow,
including combinations of options or calls. Reuse Phase 1 evidence when it
answers the question. If running it is impractical, trace a concrete input
through the code and label the result as a trace.

If the workflow succeeds but seems laborious, try two independent items
together. Check for an existing batch option or reusable composition. What
must the user still do by hand for each item, even after one-time setup?

- If the workflow already delivers the outcome without avoidable manual
  work, drop the duplicate and check the next candidate. A missing shortcut
  alone proves little.
- If manual work repeats, isolate the avoidable step. For example, a
  validator that stops at the first error forces a rerun to discover the
  next one. Reporting both errors together saves that rerun. The operator
  still decides how to repair each record.
- If it gets partway there, narrow the idea to the remaining cost or failure.
  For example, a validator may reject a bad record yet leave the operator
  searching the whole file to locate it.
- If the evidence rules out your approach, look for a feasible one within
  scope or move on. For example, recovering discarded data requires acting
  before the step that loses it.

Carry the existing workflow and the observed gap into `WHY`. Use that case
for the implementer's before-and-after check. For an effort claim, put
the repeated case in `DONE WHEN` and compare the number of user actions
needed for the same result.

### The tie-breaker

Nobody approved this pick, so imagine the maintainer opening the PR cold:

- *"…why did you do this?"* → unmoored. You optimized for novelty over use.
- *"Sure, that was on my list."* → correct, but you wasted the mandate. They
  could have gotten this by asking for it.
- *"Huh — I wouldn't have thought of that. Yes."* → **this is the target.**

Two things have to be true at once: they didn't see it coming, and once they see
it they agree. Either alone is a failure.

### Size envelope

One coherent change — a diff a reviewer reads in a single pass and a competent
dev ships in one sitting.

This constraint is what makes the ambition safe. If your pick needs a migration
plan, a design doc, or a "phase 2", carve off the smallest piece that stands
alone and delivers value by itself. A half-landed large feature is worse than a
whole small one, because the user now owns the remainder.

### Fences

Nobody is watching while this runs, so some things stay off the table regardless
of how good the idea is. These bound the blast radius; they are not a licence to
be timid:

- Auth, credentials, permissions, payments, or anything security-sensitive
- Destructive schema changes, data migrations, or deleting working code beyond
  what the change strictly requires
- Breaking changes to public APIs or existing callers
- CI/CD, deploy config, or anything that runs outside this repo
- New dependencies, unless the change is genuinely impossible without one —
  prefer the standard library, and say so in the PR if you added one

Declining is a real option, but a high bar — a project with a direction almost
always has a next step, and "nothing to build" usually means you stopped
generating candidates too early. Go back and generate five more. Only report
"nothing clears the bar" if the honest answer is that any addition would be
invention for its own sake. Shipping filler to have shipped something is worse.

## Phase 3 — Spec

Create a fresh feature branch at the recorded SHA in the selected worktree.
Write the implementation spec before dispatching. The implementer subagent has
none of your context, so the spec has to stand alone — anything you leave
implicit gets re-derived, badly or not at all.

```
WORKTREE: <absolute path, feature branch, base SHA>
GOAL: <one paragraph, concrete enough to be unambiguous>
WHY: <the insight behind the pick — keeps the implementer from drifting>
FILES: <the files to touch>
CONVENTIONS: <file:line pointers to exemplars in this repo to imitate>
DONE WHEN: <observable outcome + the exact command that verifies it>
NOT IN SCOPE: <the adjacent things it must not touch>
```

`NOT IN SCOPE` matters more than it looks. An implementer with spare capacity
will helpfully expand the diff, and scope creep is what turns a sharp pick into
a sprawling one.

## Phase 4 — Implement

Dispatch one subagent with the spec. Have it work only in the named
worktree and leave committing and shipping to you. Require these checks:

1. **Before editing**, run the motivating case and the ordinary path (e.g.
   the README example) on the recorded base. Capture the commands, inputs,
   exit codes, stdout and stderr. For a UI, record the observed behavior.
2. Implement the change following local conventions. Repeat both cases with
   the same inputs and conditions. Compare both output streams and exit
   codes. Investigate unexpected differences, including new warnings on
   successful runs. Run the relevant suite if available.
3. Check that a regression test detects the specific wrong behavior. For
   example, a missing flag error alone proves nothing about the result of
   that flag. If needed, temporarily change just the new logic to produce
   a wrong result, confirm the assertion fails, restore the logic and rerun.
4. Return actual commands and verbatim output excerpts, including failures
   and corrections. Label omissions and redact secrets before sharing.
   Never reconstruct a transcript.

Review the diff yourself, including new files. Check the result against
`DONE WHEN` and the ordinary-path comparison. Run missing checks, fix
regressions and rerun affected cases. If the outcome remains unverified or
a regression remains, leave the changes local and report the worktree,
branch and blocker. Do not ship.

## Phase 5 — Ship

Check the worktree and branch against the spec. Package only your changes.
If the user requested local edits only, stop with the summary below.

**With a remote and PRs allowed:** invoke `workbench:commit-to-pr` from the
selected worktree. Pass the resolved base branch and the body below, including
verification evidence. Never commit to the default branch.

**Without a remote or when push or PR creation is excluded:** stage only the
intended paths, review the staged diff and commit on the feature branch.
Give the same summary and explain why the PR was skipped.

The PR body has to sell an idea the user hasn't had yet. Include:

- **What changed** — one paragraph
- **The insight** — what you noticed that made this worth building. This is the
  most important section. If you can't articulate why this wasn't already
  obvious, you probably picked a backlog item.
- **Also considered** — two or three of your own rejected candidates (not the
  backlog items you skipped), one line each. Converts
  an unaudited pick into an auditable one, and lets the user redirect you cheaply
  if you chose wrong.
- **Assumptions** — every ambiguity you resolved under rule 3
- **Verification** — the commands you ran and what they printed, before *and*
  after, plus the ordinary-path comparison. The before output is the evidence
  the pick rests on; a reviewer who only sees the after has to take the problem
  on faith.

## Report back

Close with the PR link or local worktree and commit (if any), the one-line
pick, and the strongest runner-up.

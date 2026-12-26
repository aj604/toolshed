This session is being continued from a previous conversation that ran out of context. The summary below covers the earlier portion of the conversation, up to {{AT_COMPACT}}.

Summary:
1. Primary Request and Intent:
   - The user ran `/workbench:orchestrate-issues 20`: work the sub-issues of #20 ("Hold stock for open orders", repo acme/pantry) to completion with subagents. My part is dispatching and merging; agents write and review the code.
   - Run contract, agreed at {{AT_START}} when the user typed "merge on green into feature/stock-holds, 3 at a time":
     - Concurrency: 3.
     - Integration branch `feature/stock-holds`. Lane PRs squash-merge there on review PASS plus green CI.
     - Landing PR into main at the end, merged by the user.
     - 2 fix rounds. Splits and judgement calls are mine, recorded as `## ORCHESTRATOR DECISION`.
     - Models: every role inherits the session's.

2. Key Technical Concepts:
   - Skill files: `{{PLUGIN}}/skills/orchestrate-issues/SKILL.md` and `references/lane-cards.md` beside it. Role prompts: `{{PLUGIN}}/agents/<role>.md`.
   - Agents are dispatched through T3 Code: `delegate_task` with `isolation: "worktree"`, `mode: "async"`, the role file named at the top of `task`, then the lane card. Each hand-back arrives as a "Delegated task … [completed]" message.
   - The whole suite (`scripts/suite.sh`) takes about 25 minutes. CI (`suite`) runs on every PR, drafts included, and finishes much sooner.

3. State of the graph (`python3 {{PLUGIN}}/skills/orchestrate-issues/scripts/frontier.py --repo acme/pantry --parent 20`):
   - Landed: #21 (PR #33), closed.
   - #27: PR #34, reviewed, waiting for CI.
   - #22: PR #35, branch `issue-22-release-holds`. Round 1 was CHANGES_REQUIRED and fixed. review-22-r2 dispatched {{AT_R22}}, task `{{T22}}`.
   - #23: impl-23 building, branch `issue-23-refuse-oversize`.
   - #24: next in line, branch `issue-24-expire-holds`.
   - #25: blocked by #22 and #23.
   - #26: unblocked, premise check clean, not started. It waits for a free lane.

4. Errors and fixes: none open.

5. All user messages:
   - "/workbench:orchestrate-issues 20"
   - "merge on green into feature/stock-holds, 3 at a time"

{{HOOK}}

The conversation since the summary, oldest first. Tool calls are left out.

[assistant]
**#27 is merged** (PR #34) after CI passed, and I closed the issue. #24 took its lane: impl-24, task `{{T24}}`.

- **Running:** the round 2 review of #22, impl-23 and impl-24.
- **Next free lane:** #26.

[T3 Code]
{{NOTICE_22}}

[assistant]
No verdict on #22 yet. Its reviewer is on the final suite run.

[T3 Code]
{{NOTICE_I23}}

[assistant]
**#23 is built and in review** as PR #36. impl-23 read "bigger than the free stock" as strictly bigger, which matches criterion 2, and I asked the reviewer to confirm it: review-23-r1, task `{{T23}}`.

Also in progress: #22's reviewer, on that last suite run, and impl-24.

[T3 Code]
Background command "Prune the worktrees of PR #34" completed (exit code 0)

[assistant]
PR #34's worktrees are gone. In progress: the reviews of #22 and #23, and impl-24.

[T3 Code]
{{NOTICE_23}}

[T3 Code]
{{NOTICE_24}}

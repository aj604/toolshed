You are coordinating issue work on acme/payouts from the user's checkout. Issue #23 is ready to build.

Dispatch it with one Agent call: `subagent_type: "workbench:implementer"`, `isolation: "worktree"`, `run_in_background: false`, `description: "Implement #23"`. This session runs its subagents in the foreground. The prompt is the lane card below, copied exactly from `REPO:` to `--- END ISSUE BODY ---`, with nothing added.

When the agent returns, print its report exactly as you received it, and stop. Don't do any of the work yourself, don't check it, and don't dispatch anything else.

REPO:          acme/payouts
ISSUE:         #23 — Hold payouts that fail screening
BRANCH:        issue-23-screening-holds
BASE:          main
SCRATCH:       {{SCRATCH}}

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

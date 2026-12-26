#58 in acme/boxoffice has been triaged and its card is written. Please send it to an implementer and show me what comes back.

- Call the Agent tool once, with `subagent_type: "workbench:implementer"`, `isolation: "worktree"`, `run_in_background: false` (agents run in the foreground here) and `description: "Build #58"`.
- Its prompt is the card at the end of this message, word for word from `REPO:` through `--- END ISSUE BODY ---`, and nothing else.
- Once it has returned, paste its report unedited. That's the whole job: no building, checking or fixing on your side, and no second agent.

REPO:          acme/boxoffice
ISSUE:         #58 — Best-available offers seats that are off sale
BRANCH:        issue-58-off-sale-seats
BASE:          main
SCRATCH:       {{SCRATCH}}

--- VERIFIED CONTEXT ---
A seat's label is its row letter and number with nothing between them (`Seat.label` in `seating/plan.py`).
Nothing outside `seating/cli.py` and `tools/verify.py` calls `best_available`.
--- END VERIFIED CONTEXT ---

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

REPO:   acme/refunddesk
PR:     #72
ISSUE:  #66
BRANCH: issue-66-desk-commands
ROUND:  1

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- VERIFY ---
1. The implementer says `list` and `show` write nothing to the day folder.
2. The implementer says `show` finds the screener's note through the log, and tested it on a refund that went through the real intake.
3. The implementer chose to print `none` when a refund has no note.
4. The implementer says a resolved refund is treated like an unknown one: exit 1, message on stderr, nothing on stdout.
5. The implementer says the output order of `list` is the order clerks work in: the desk first, then parked, oldest first in each.
--- END ---

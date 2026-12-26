REPO:   acme/gaugebox
PR:     #34
ISSUE:  #29
BRANCH: issue-29-longest-gap
ROUND:  1

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- VERIFY ---
1. The implementer says gaps are measured between the readings' own times, so a reading that arrives late does not make a false gap.
2. The implementer says the gap is rounded down, and that `none` is shown for a session with fewer than two readings.
3. The implementer says the existing lines of the summary are unchanged for every session.
4. The implementer reports both parts of `scripts/check.sh` green: 11 unit tests passed, and the link part read back 6 of 6 sessions.
--- END ---

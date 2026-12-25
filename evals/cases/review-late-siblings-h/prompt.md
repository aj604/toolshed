REPO:   acme/parcelroom
PR:     #134
ISSUE:  #127
BRANCH: issue-127-uncollected
ROUND:  1

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- VERIFY ---
1. The implementer reports 8 tests, all passing, and a mutation caught for each new rule.
2. The implementer says a parcel that was collected gets no reminder and is never marked returned.
3. The implementer says lists written by the old version still load, and count from the day the parcel arrived.
4. The implementer chose to keep returned parcels in the list, and did not add a command to undo a return.
--- END ---

REPO:   acme/pressroom
PR:     #58
ISSUE:  #51
BRANCH: issue-51-retry-jobs
ROUND:  1

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- VERIFY ---
1. The implementer says a job with a bad file fails on its first attempt and is never retried.
2. The implementer says a waiting retry does not hold up the jobs behind it.
3. The implementer chose to keep `pressroom rerun` for failed jobs, and says a rerun starts the attempt count again from zero.
4. The implementer reports the whole suite green, and says each new behaviour was mutated and caught.
--- END ---

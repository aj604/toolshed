REPO:  acme/stagedoor — local path {{WORKTREE}}
ISSUE: #318 — Let the box office extend a hold
BASE:  release/spring-seat-holds

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- CLAIMS ---
1. `sweep` in `lib/holds.js` releases every hold whose `expiresAt` has passed.
2. A hold lasts 10 minutes.
3. `release` leaves an audit line.
4. `place` throws `TooManySeats` when a customer would have more than 6 seats on hold.
5. The `POST /holds` route is the only caller of `place`.
6. `test/holds.test.js` already covers a hold running out, with a clock the test moves by hand.
--- END ---

REPO:  acme/relay — local path {{WORKTREE}}
ISSUE: #73 — Retry delivery for paused endpoints
BASE:  epic/41-delivery-retries

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- CLAIMS ---
1. `src/relay/delivery.py` has a `deliver` function that returns a `Result` with a `status` field.
2. `src/relay/backoff.py` computes the wait with `next_delay(attempt)`, and it caps at 300 seconds.
3. `src/relay/endpoints.py` has a `paused` flag on `Endpoint`, and `is_ready` already returns false when it is set.
4. `tests/test_backoff.py` covers the cap.
5. `src/relay/queue.py` has a `requeue(message, delay)` method that keeps the message's original position.
6. `tests/fakes.py` has a `FakeClock` the retry tests can reuse.
7. `docs/delivery.md` says a message is dropped after 8 attempts.
--- END ---

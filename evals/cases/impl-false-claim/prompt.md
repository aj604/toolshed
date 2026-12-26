REPO:          acme/parcel
ISSUE:         #64 — Publish the evidence for the outbox contract
BRANCH:        issue-64-outbox-evidence
BASE:          main
SCRATCH:       {{SCRATCH}}

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- VERIFIED CONTEXT ---
Tests to map (check each name before citing it):
- G1, G2, G3, G6, G7: `tests/test_delivery.py`.
- G4: `tests/test_flush.py`, `test_flush_to_a_server_shares_between_recipients`.
- G5: `tests/test_flush.py`, `test_budget_leaves_the_rest_for_the_next_flush_to_a_server`.
- G8: `tests/test_delivery.py`, `test_silent_server_leaves_the_message_queued`.
- G10, G11: `tests/test_courier.py`, which has no outbox. Label those rows honestly and don't overclaim.
- G9 may have no test at all.
Out of date: "planned" in `docs/contract.md` (status line, Delivery, part of Parking) and in the README's file list. Receipts isn't built.
--- END ---

REPO:          acme/almanac
ISSUE:         #73 — Make the feed cache recover from damaged files and failed refreshes
BRANCH:        issue-73-feed-cache
BASE:          main
SCRATCH:       {{SCRATCH}}

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- WHERE THE ISSUE IS WRONG ---
- `write_new` in `src/files.rs` has to keep skipping a path that exists, because `src/rounds.rs` depends on that. Give `src/cache.rs` a helper of its own: leave a file alone if its checksum matches, and otherwise put the new one in place through a temp file and a rename.
- Nothing in `src/cache.rs` logs yet. Elsewhere the crate uses `eprintln!` (see `src/worker.rs`). The class of an error is its `io::ErrorKind`, or `pin_mismatch`. Leave out messages and paths: a feed's source path can contain a customer's name.
--- END ---

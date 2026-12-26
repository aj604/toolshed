# Courier

A message relay. Rust, one crate, about 900 tests.

- Run the whole suite with `cargo test --all-features` before opening a PR. It builds the vendored broker and its test images first.
- Domain words are in `docs/glossary.md`: a *delivery* is one message to one destination; a *dead* delivery is one Courier gave up on.

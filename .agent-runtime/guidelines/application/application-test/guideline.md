# application-test

## When to use

Use when a change adds or modifies a test for application orchestration: a command handler,
query handler, event handler, saga, or process manager. Trigger phrases include "test the
use case", "test the handler", and "prove what the orchestration saved".

This kind proves the application contract. It is not a second place to assert aggregate
invariants, and it is not an adapter or HTTP integration test.

## Where it lives

Command handler tests live at
`internal/application/{slug}/command/{name_snake}_command_handler_test.go` in the same package as
the handler. Their command, result, and aggregate builders live in
`{package}_test_fixtures_test.go`. Application test doubles stay private to the test package
that uses them.

## Contents

- `template.md` — the shape: signatures and fields, no bodies
- `rules.md` — the layer rules, one `RULE-APPLICATION-TEST-NN` per line
- `test-shape.md` — the behaviours the tests must prove
- `anti-patterns.md` — what is rejected
- `examples/application-test.go` — one complete file that follows the rules
- `examples/fixtures.go` — the fixture file: constants and builders the tests use
- `examples/notes.md` — what the example demonstrates

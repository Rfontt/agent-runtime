# application-test

## When to use

Use when a change adds or modifies a test for application orchestration: a command handler,
query handler, event handler, saga, or process manager. It proves the use-case contract, not
an aggregate invariant and not an HTTP integration.

## Where it lives

- `test` — `internal/application/{slug}/command/{name_snake}_command_handler_test.go`
- `fixtures` — `internal/application/{slug}/command/command_test_fixtures_test.go`

Both files use the handler's `command` package. Doubles stay private to that package.

## Contents

- `test` — template `templates/test.md`; example `examples/test.go`
- `fixtures` — template `templates/fixtures.md`; example `examples/fixtures.go`
- `rules.md` — the application-test rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the tests must prove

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

- `template.md` — the shape of both roles, with no bodies
- `rules.md` — the application-test rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the tests must prove
- `examples/test.go` — the command-handler test and its fake port
- `examples/fixtures.go` — the hardcoded command, result, and aggregate builders

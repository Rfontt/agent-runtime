# command-handler

## When to use

Use when a change adds or modifies a write use case: its command, handler, use-case
interface, result, or application errors. It orchestrates a real aggregate; it is not the
aggregate invariant, a repository implementation, an HTTP handler, or a query.

## Where it lives

- `command` — `internal/application/{slug}/command/{name_snake}_command.go`
- `handler` — `internal/application/{slug}/command/{name_snake}_command_handler.go`; test `internal/application/{slug}/command/{name_snake}_command_handler_test.go`
- `errors` — `internal/application/{slug}/command/errors.go` (optional)

All roles use package `command`.

## Contents

- `template.md` — the shape of every role, with no bodies
- `rules.md` — the command-handler rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the application test must prove
- `examples/command.go` — the command input
- `examples/handler.go` — the result, interface, handler, and constructor
- `examples/errors.go` — the application-owned errors

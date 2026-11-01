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

- `command` — template `templates/command.md`; example `examples/command.go`
- `handler` — template `templates/handler.md`; example `examples/handler.go`
- `errors` — template `templates/errors.md`; example `examples/errors.go`
- `rules.md` — the command-handler rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the application test must prove

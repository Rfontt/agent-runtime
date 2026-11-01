# command-handler

## When to use

Use when a change adds or modifies an application command use case: a write operation that
loads an aggregate, invokes a domain decision, persists the result through a port, and
returns a result. The trigger is a command named after an action and aggregate, such as
`CreateProduct` or `TransferFunds`.

This kind is application orchestration. It is not the aggregate invariant, the repository
implementation, an HTTP handler, a query, or a transaction manager. Money rules stay in the
domain; status codes and JSON stay in adapters.

## Where it lives

The command, result, use-case interface, handler, and application-owned errors live in one
application command package at
`internal/application/{slug}/command/{name_snake}_command_handler.go`. The package is named
`command`; its test lives at
`internal/application/{slug}/command/{name_snake}_command_handler_test.go`.

## Contents

- `template.md` — the shape: signatures and fields, no bodies
- `rules.md` — the layer rules, one `RULE-COMMAND-HANDLER-NN` per line
- `test-shape.md` — the behaviours the tests must prove
- `anti-patterns.md` — what is rejected
- `examples/command-handler.go` — one complete file that follows the rules
- `examples/notes.md` — what the example demonstrates

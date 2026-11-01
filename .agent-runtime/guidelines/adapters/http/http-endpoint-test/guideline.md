# http-endpoint-test

## When to use

Use when a change adds or modifies a test for the HTTP adapter: its router, handler,
request and response DTOs, and error envelope. The adapter is real; only the inner use case
is doubled. It is not a domain or application test.

## Where it lives

- `test` — `internal/adapters/http/{slug}_http_handler_test.go`
- `fixtures` — `internal/adapters/http/{slug}_http_fixtures_test.go`

Both files use package `http`, the package that owns the router and HTTP tests.

## Contents

- `test` — template `templates/test.md`; example `examples/test.go`
- `fixtures` — template `templates/fixtures.md`; example `examples/fixtures.go`
- `rules.md` — the HTTP adapter test rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the tests must prove

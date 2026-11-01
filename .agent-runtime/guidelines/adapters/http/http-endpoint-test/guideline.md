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

- `template.md` — the shape of both roles, with no bodies
- `rules.md` — the HTTP adapter test rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the tests must prove
- `examples/test.go` — the router-driven handler test and fake use case
- `examples/fixtures.go` — the payload and result builders

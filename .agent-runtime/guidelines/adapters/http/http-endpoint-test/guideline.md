# http-endpoint-test

## When to use

Use when a change adds or modifies a test for an adapter: a file or SQL repository, Gin HTTP
handler, MCP tool, message consumer, or outbound client. Trigger phrases include "test the
adapter", "test the route", "test the repository", and "test the integration".

This kind proves transport or infrastructure behavior against the real adapter. The adapter
is never doubled; only the inner use case or port on the other side is replaced.

## Where it lives

An HTTP adapter test lives at `internal/adapters/http/{slug}_http_handler_test.go` in the same
package as the handler. Payload builders live in `{adapter}_test_fixtures_test.go`; raw JSON,
golden files, and read-only seed data live under `testdata`; writable directories come from
`t.TempDir()`.

## Contents

- `template.md` — the shape: signatures and fields, no bodies
- `rules.md` — the layer rules, one `RULE-HTTP-ENDPOINT-TEST-NN` per line
- `test-shape.md` — the behaviours the tests must prove
- `anti-patterns.md` — what is rejected
- `examples/http-endpoint-test.go` — one complete file that follows the rules
- `examples/fixtures.go` — the fixture file: constants and builders the tests use
- `examples/notes.md` — what the example demonstrates

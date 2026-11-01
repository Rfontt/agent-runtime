# http-endpoint

## When to use

Use when a change adds or modifies an inbound HTTP surface: a route, Gin handler, request
DTO, response DTO, status mapping, or error envelope. Trigger phrases include "create an
endpoint", "add a route", "expose the use case", and "map this error to HTTP".

An endpoint translates transport into an application command or query and translates the
result back. It is not a place for aggregate rules, persistence queries, or retry policy.

## Where it lives

The handler and its package-local DTOs, response constructor, and error mapping contract
live at `internal/adapters/http/handler/{slug}_http_handler.go`. The handler test lives at
`internal/adapters/http/{slug}_http_handler_test.go`. Route registration stays in the existing
router function and adds one method-and-path registration for this handler.

## Contents

- `template.md` — the shape: signatures and fields, no bodies
- `rules.md` — the layer rules, one `RULE-HTTP-ENDPOINT-NN` per line
- `test-shape.md` — the behaviours the tests must prove
- `anti-patterns.md` — what is rejected
- `examples/http-endpoint.go` — one complete file that follows the rules
- `examples/notes.md` — what the example demonstrates

# http-endpoint

## When to use

Use when a change adds or modifies an inbound HTTP surface: its handler, request DTO,
response DTO, error mapping, or router registration. It translates transport into an
application command; it is not an aggregate, persistence, or retry-policy concern.

## Where it lives

- handler directory: `handler` — `internal/adapters/http/handler/{slug}_http_handler.go`; test `internal/adapters/http/{slug}_http_handler_test.go`
- handler directory: `error-handler` — `internal/adapters/http/handler/error_handler.go` (optional)
- request directory: `request` — `internal/adapters/http/request/create_{slug}_request.go`
- response directory: `response` — `internal/adapters/http/response/create_{slug}_response.go`
- router: `router` — `internal/adapters/http/router.go` (optional)

## Contents

- `template.md` — the shape of every role, with no bodies
- `rules.md` — the HTTP endpoint rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the HTTP test must prove
- `examples/handler.go` — the Gin handler
- `examples/request.go` — the request DTO
- `examples/response.go` — the response DTO and constructor
- `examples/error-handler.go` — the shared error envelope and status mapping
- `examples/router.go` — the additive route registration

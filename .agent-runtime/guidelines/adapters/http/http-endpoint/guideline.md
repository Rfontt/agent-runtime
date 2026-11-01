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

- `handler` — template `templates/handler.md`; example `examples/handler.go`
- `request` — template `templates/request.md`; example `examples/request.go`
- `response` — template `templates/response.md`; example `examples/response.go`
- `error-handler` — template `templates/error-handler.md`; example `examples/error-handler.go`
- `router` — template `templates/router.md`; example `examples/router.go`
- `rules.md` — the HTTP endpoint rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the HTTP test must prove

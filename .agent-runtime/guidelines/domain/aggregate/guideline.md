# aggregate

## When to use

Use when a change adds or modifies a DDD aggregate root, its invariants, domain errors,
repository port, or domain events. It is not a repository implementation, HTTP DTO, use
case, or transport concern.

## Where it lives

- `aggregate` — `internal/domain/{slug}/{slug}.go`; test `internal/domain/{slug}/{slug}_test.go`
- `exceptions` — `internal/domain/{slug}/{slug}_exceptions.go` (optional)
- `repository-port` — `internal/domain/{slug}/{slug}_repository.go` (optional)
- `domain-event` — `internal/domain/{slug}/{slug}_domain_event.go` (optional)

## Contents

- `aggregate` — template `templates/aggregate.md`; example `examples/aggregate.go`
- `exceptions` — template `templates/exceptions.md`; example `examples/exceptions.go`
- `repository-port` — template `templates/repository-port.md`; example `examples/repository-port.go`
- `domain-event` — template `templates/domain-event.md`; example `examples/domain-event.go`
- `rules.md` — the aggregate family rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the domain test must prove

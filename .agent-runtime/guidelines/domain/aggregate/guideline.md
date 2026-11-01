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

- `template.md` — the shape of every role, with no bodies
- `rules.md` — the aggregate family rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the domain test must prove
- `examples/aggregate.go` — the aggregate root
- `examples/exceptions.go` — the domain errors
- `examples/repository-port.go` — the repository interface
- `examples/domain-event.go` — the domain events

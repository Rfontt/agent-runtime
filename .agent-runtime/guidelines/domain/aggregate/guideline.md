# aggregate

## When to use

Use when a change adds or modifies a DDD aggregate root, an aggregate identity, a value
held by that aggregate, or a domain error raised by its invariants. Also use it for domain
entities that own state transitions and enforce consistency.

An aggregate is not a repository, a database row, an HTTP DTO, a use case, or a transport
concern. A rule about money, identity, or a state transition belongs here; a rule about
SQL, status codes, or retries belongs to an outer layer.

## Where it lives

Production code lives at `internal/domain/{slug}/{slug}.go` and its tests live at
`internal/domain/{slug}/{slug}_test.go`. The package name is `{slug}` and the exported
type name is `{name}` in PascalCase. Domain errors may share the production file or a
sibling file in the same package.

## Contents

- `template.md` — the shape: signatures and fields, no bodies
- `rules.md` — the layer rules, one `RULE-AGGREGATE-NN` per line
- `test-shape.md` — the behaviours the tests must prove
- `anti-patterns.md` — what is rejected
- `examples/aggregate.go` — one complete file that follows the rules
- `examples/notes.md` — what the example demonstrates

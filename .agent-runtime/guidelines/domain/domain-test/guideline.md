# domain-test

## When to use

Use when a change adds or modifies a test for an aggregate, entity, value object, domain
service, or policy. This kind proves domain behaviour through public methods; it is not an
application, repository, or HTTP integration test.

## Where it lives

- `test` — `internal/domain/{slug}/{slug}_test.go`
- `fixtures` — `internal/domain/{slug}/{slug}_test_fixtures_test.go`

Both files use the production package and the aggregate name.

## Contents

- `test` — template `templates/test.md`; example `examples/test.go`
- `fixtures` — template `templates/fixtures.md`; example `examples/fixtures.go`
- `rules.md` — the domain-test rules
- `anti-patterns.md` — what is rejected
- `test-shape.md` — the behaviours the tests must prove

# domain-test

## When to use

Use when a change adds or modifies a test for an aggregate, entity, value object, domain
service, or policy. Trigger phrases include "test the aggregate", "invariant test",
"domain test", and "test the state transition".

This kind proves domain behavior through public domain methods. It is not an application
orchestration test, a repository test, an HTTP test, or a place to author production code.

## Where it lives

Domain tests live beside their production package at
`internal/domain/{slug}/{slug}_test.go`. They use the same package as the code under test,
name the file after the aggregate, and keep fixtures in a separate
`{package}_test_fixtures_test.go` file in that package.

## Contents

- `template.md` — the shape: signatures and fields, no bodies
- `rules.md` — the layer rules, one `RULE-DOMAIN-TEST-NN` per line
- `test-shape.md` — the behaviours the tests must prove
- `anti-patterns.md` — what is rejected
- `examples/domain-test.go` — one complete file that follows the rules
- `examples/fixtures.go` — the fixture file: constants and builders the tests use
- `examples/notes.md` — what the example demonstrates

# test shape — application-test

One top-level handler test contains one subtest per use-case branch. A success case asserts no
error, every deterministic Result field, a non-empty generated ID, and one saved aggregate.
Invalid-input, conflict, not-found, and port-failure cases assert the sentinel, a nil Result,
and zero saves.

Fixtures use `aCreateProductCommand()`, `aProduct()`, and fixed UUID constants from
`internal/application/{slug}/command/command_test_fixtures_test.go`. Builders are hardcoded,
have no branches, and the expected value never derives from the input or output under test.

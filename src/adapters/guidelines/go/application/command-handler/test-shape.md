# test shape — command-handler

Use one top-level handler test with one subtest per use-case branch: success, invalid input,
conflict, not found, and port failure. A success case asserts no error, the full Result, and
the observable save through a fake or spy. A failure case asserts the sentinel with
`errors.Is`, a zero Result, and no save.

Put builders such as `aCreateProductCommand()`, `aCreateProductResult()`, and `aProduct()` in
`internal/application/{slug}/command/command_test_fixtures_test.go`. Use hardcoded UUID
constants and never derive the expected Result from the actual output. The real aggregate is
used in the test; only its ports are replaced.

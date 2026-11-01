# test shape — command-handler

Use one top-level handler test with one subtest per use-case branch: success, not found,
conflict, invalid input, and port failure. Every success case asserts no error, the full
Result, and the observable save through the spy. Every failure case asserts the sentinel
with `errors.Is`, a zero Result, and zero saves.

Put builders such as `aCreateProductCommand()` and `aCreateProductResult()` in
`{package}_test_fixtures_test.go`. Use hardcoded UUID constants and return values; never
derive the expected Result from the command or the actual output. The real aggregate is used
in the test and only its ports are replaced by hand-written spies or fakes.

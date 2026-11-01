# test shape — application-test

One top-level handler test contains one subtest per use-case branch. The success case asserts
no error, the complete hardcoded Result, and one saved aggregate. Conflict and invalid-input
cases assert the sentinel, a zero Result, and zero saves. The port-failure case asserts the
wrapped error and a zero Result.

Fixtures use `aCreateProductCommand()`, `aCreateProductResult()`, and `aProduct()` in
`{package}_test_fixtures_test.go`, with fixed UUID constants. Builders are hardcoded, have no
branches, and the expected value never derives from the input or output under test.

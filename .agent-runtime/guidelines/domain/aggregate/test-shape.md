# test shape — aggregate

Use table-driven tests with `t.Run` in `internal/domain/{slug}/{slug}_test.go`. The table
contains one valid constructor case and one case per rejection rule; mutations receive a
dedicated test that checks both the returned instance and the unchanged original. Invalid
transitions use fixtures already in the wrong state and assert with `errors.Is` or
`errors.As`.

Fixtures live in `internal/domain/{slug}/{slug}_test_fixtures_test.go`, use SCREAMING_SNAKE_CASE UUID constants,
and expose builders such as `aProduct()` and `anArchivedProduct()`. Builders are hardcoded
and contain no domain calls. Expected values are never derived from the value under test.

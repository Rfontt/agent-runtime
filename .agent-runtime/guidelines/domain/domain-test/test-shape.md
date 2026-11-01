# test shape — domain-test

The constructor has one valid case and one case per rejection rule in a single table. Each
invalid case asserts `domain.ConstraintValidationError` and its field with `errors.As`; the
valid case checks identity, status, and normalized fields. Read-only predicates receive a
small direct test using a fixture.

Use SCREAMING_SNAKE_CASE UUID constants and colour each failure with the function and its
actual inputs. Fixtures come from `internal/domain/{slug}/{slug}_test_fixtures_test.go` and
never derive an expected value from the value under test.

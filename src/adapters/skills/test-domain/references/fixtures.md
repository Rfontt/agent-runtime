# Domain Fixtures

Fixtures are builders that return fully formed domain objects with fixed values. They are
code, they live in the same package, and they contain no logic.

## File and naming

`internal/domain/product/product_test_fixtures_test.go`:

```go
package product

const (
	PRODUCT_ID       = "550e8400-e29b-41d4-a716-446655440001"
	OTHER_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440002"
)

func aProduct() Product {
	return Product{
		ID:          AggregateID(PRODUCT_ID),
		Description: "keyboard",
		Price:       49.90,
		State:       DRAFT,
	}
}

func anArchivedProduct() Product {
	return Product{
		ID:          AggregateID(OTHER_PRODUCT_ID),
		Description: "monitor",
		Price:       899.00,
		State:       ARCHIVED,
	}
}

func aProductID() ProductID {
	return ProductID(PRODUCT_ID)
}

func anotherProductID() ProductID {
	return ProductID(OTHER_PRODUCT_ID)
}
```

- Prefix `a`/`an` reads as a sentence: `original := aProduct()`.
- One builder per *state* the tests need (`anArchivedProduct`), not one builder with flags.
- Constants are SCREAMING_SNAKE_CASE and live in the fixture file — tests import them, they
  do not declare them.
- Suffix `_test.go` keeps the file out of the shipped package while staying in the same
  package for access to unexported fields.

## Hard rules

| Rule | Why |
|---|---|
| No `uuid.New()` in a fixture | a random ID makes the expected value unpredictable, which forces the test to derive it from `got` |
| No `time.Now()` in a fixture | time-dependent fixtures are flaky by construction |
| No `if`, `for`, `switch`, ternary-equivalent | a builder that branches is a second implementation of the domain |
| No domain method calls | a fixture that calls `product.Approve()` re-tests the domain and hides which state it built |
| No parameter unless a second test needs a different value | parameters invite tests to derive expectations from inputs |
| No imports from another layer | layer isolation: application and adapter tests own their own builders |

## Optional overrides

Add parameters only when two or more tests need different values, and always with literal
defaults:

```go
func aProductWithPrice(price float64) Product {
	return Product{
		ID:          AggregateID(PRODUCT_ID),
		Description: "keyboard",
		Price:       price,
		State:       DRAFT,
	}
}
```

Never a builder that takes a whole struct of optional fields: at that point the test should
build the object itself.

## Expected values

The expected object in an assertion comes from a fixture or from literal constants:

```go
want := aProduct()

if got != want {
	t.Errorf("Find(%v) = %+v, want %+v", PRODUCT_ID, got, want)
}
```

Never:

```go
want := aProduct()
want.Price = got.Price // derived from the code under test
```

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures, Got before Want)
- https://pkg.go.dev/testing (T.TempDir, T.Cleanup, T.Helper)
- https://go.dev/wiki/TableDrivenTests

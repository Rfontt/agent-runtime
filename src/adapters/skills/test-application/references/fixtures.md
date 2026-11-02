# Application Fixtures

Command, query, event, result, and view-model builders. Every value is hardcoded; nothing
is derived from the object under test.

## File and naming

`internal/application/product/command/command_test_fixtures_test.go` (the file name is the
package name plus `_test_fixtures_test.go`; the eval accepts any `*_test_fixtures_test.go`
in the package):

```go
package command

import "internal/domain/product"

const (
	PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"
	OTHER_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440002"
)

func aCreateProductCommand() CreateProductCommand {
	return CreateProductCommand{
		Description: "keyboard",
		Price:       49.90,
	}
}

func aCreateProductResult() CreateProductResult {
	return CreateProductResult{
		ID: PRODUCT_ID,
	}
}

func aProduct() product.Product {
	return product.Product{
		ID:          product.ID(PRODUCT_ID),
		Description: "keyboard",
		Price:       49.90,
	}
}
```

- One builder per shape the tests need, named `a`/`an` + noun.
- Constants in the fixture file, SCREAMING_SNAKE_CASE.
- The aggregate builder here is this layer's own — never imported from `test-domain`.

## The expected value never derives from the command or the result

```go
// correct: hardcoded
want := aCreateProductResult()

if got != want {
	t.Errorf("Handle(%+v) = %+v, want %+v", aCreateProductCommand(), got, want)
}
```

```go
// wrong: the test can no longer fail
want := CreateProductResult{ID: got.ID}

if got != want {
	t.Errorf("Handle(%+v) = %+v, want %+v", aCreateProductCommand(), got, want)
}
```

The same rule applies to `command.ID` and to any value the handler generates. If the handler
generates an ID, the ID generator is a port that the test stubs; the expected ID is the
stub's fixed value.

## Overrides

Add a parameter only when a second test needs a different value:

```go
func aCreateProductCommandWithPrice(price float64) CreateProductCommand {
	return CreateProductCommand{
		Description: "keyboard",
		Price:       price,
	}
}
```

Never a `{price: nil}`-style optional struct. Never branching inside a builder.

## Sources

- https://go.dev/wiki/TestComments (Got before Want, Compare Full Structures)
- https://pkg.go.dev/testing (T.Helper, T.Cleanup)

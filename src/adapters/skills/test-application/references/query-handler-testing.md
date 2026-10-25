# Query Handler Testing

A query handler reads state and returns a view model. The test proves the projection, not
the persistence: no writes, no domain mutation, one full view model compared at once.

## Shape

```go
package query

import (
	"context"
	"errors"
	"testing"
)

func TestFindProductHandler_Handle(t *testing.T) {
	t.Run("when the product exists", func(t *testing.T) {
		reader := &fakeProductReader{product: aProduct()}
		handler := NewFindProductHandler(reader)

		got, err := handler.Handle(context.Background(), aFindProductQuery())

		if err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", aFindProductQuery(), err)
		}
		if got != aFindProductView() {
			t.Errorf("Handle(%+v) = %+v, want %+v", aFindProductQuery(), got, aFindProductView())
		}
		if reader.writes != 0 {
			t.Errorf("Handle(%+v) performed %d writes, want %d", aFindProductQuery(), reader.writes, 0)
		}
	})
}
```

## The reader double

```go
type fakeProductReader struct {
	product product.Product
	err     error
	writes  int
}

func (f *fakeProductReader) ByID(_ context.Context, id product.ID) (product.Product, error) {
	if f.err != nil {
		return product.Product{}, f.err
	}
	return f.product, nil
}
```

The reader is a fake, not a spy: the query path is read-only, so there is nothing to record.
The `writes` counter exists only to prove the handler never mutates.

## Branch coverage

| Branch | Assertion |
|---|---|
| found | full view model, no error |
| not found | `errors.Is(err, ErrProductNotFound)`, zero view model |
| reader failure | the wrapped error, zero view model |
| empty optional fields | the view model keeps empty strings, not zero values interpreted as "missing" |

```go
t.Run("when the product does not exist", func(t *testing.T) {
	reader := &fakeProductReader{err: ErrProductNotFound}
	handler := NewFindProductHandler(reader)

	got, err := handler.Handle(context.Background(), aFindProductQuery())

	if !errors.Is(err, ErrProductNotFound) {
		t.Fatalf("Handle(%+v) error = %v, want %v", aFindProductQuery(), err, ErrProductNotFound)
	}
	if got != (FindProductView{}) {
		t.Errorf("Handle(%+v) = %+v, want zero view", aFindProductQuery(), got)
	}
})
```

## View models

Compare the whole view model once. A query handler's contract is the shape of the response,
so a field-by-field assertion lets a renamed or missing field ship silently.

```go
want := aFindProductView()

if got != want {
	t.Errorf("Handle(%+v) = %+v, want %+v", aFindProductQuery(), got, want)
}
```

When the view holds slices, use `reflect.DeepEqual(got, want)` or `cmp.Diff(got, want)` once
— not `len` plus index checks.

## What not to test here

- SQL or file reading: `test-adapter`.
- Business rules: `test-domain`.
- Projection into JSON or HTTP: `test-adapter` (kind http).

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures, Print Diffs)
- https://go.dev/wiki/TableDrivenTests

# Command Handler Testing

A command handler test proves the orchestration: it loads what it needs, delegates the
decision to the real aggregate, saves the result, and reports the outcome. Only the ports
are doubled.

## Shape

```go
package command

import (
	"context"
	"errors"
	"testing"
)

func TestCreateProductHandler_Handle(t *testing.T) {
	t.Run("when the product does not exist", func(t *testing.T) {
		repository := &spyProductRepository{}
		handler := NewCreateProductCommandHandler(repository)

		got, err := handler.Handle(context.Background(), aCreateProductCommand())

		if err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", aCreateProductCommand(), err)
		}
		if got != aCreateProductResult() {
			t.Errorf("Handle(%+v) = %+v, want %+v", aCreateProductCommand(), got, aCreateProductResult())
		}
		if repository.savedCount() != 1 {
			t.Errorf("Handle(%+v) saved %d products, want %d", aCreateProductCommand(), repository.savedCount(), 1)
		}
	})
}
```

The handler is constructed with the port interface, the spy implements that interface, and
the assertion covers three things at once: no error, the full Result, and the observable
side effect.

## The spy

```go
type spyProductRepository struct {
	saved    []product.Product
	findErr  error
	saveErr  error
	lookups  int
}

func (s *spyProductRepository) Add(_ context.Context, aggregate product.Product) error {
	if s.saveErr != nil {
		return s.saveErr
	}
	s.saved = append(s.saved, aggregate)
	return nil
}

func (s *spyProductRepository) ByID(_ context.Context, id product.ID) (product.Product, error) {
	s.lookups++
	if s.findErr != nil {
		return product.Product{}, s.findErr
	}
	return aProduct(), nil
}

func (s *spyProductRepository) savedCount() int {
	return len(s.saved)
}
```

A fake is the same idea with real storage (a map) instead of a recording slice. Use a fake
when the test needs to read data back through the port; use a spy when the test asserts
what was written.

## Branch coverage

Every handler gets one case per branch. Nothing more, nothing less.

| Branch | Case name | Assertion |
|---|---|---|
| success | `when the product does not exist` | no error, full Result, one save |
| already exists | `when the product already exists` | `errors.Is(err, ErrProductAlreadyExists)`, zero saves |
| invalid input | `when the price is negative` | `errors.Is(err, product.ErrNegativePrice)`, zero saves |
| port failure | `when the repository fails` | the wrapped error, zero Result |

```go
t.Run("when the product already exists", func(t *testing.T) {
	repository := &spyProductRepository{findErr: nil, existing: aProduct()}
	handler := NewCreateProductCommandHandler(repository)

	got, err := handler.Handle(context.Background(), aCreateProductCommand())

	if !errors.Is(err, ErrProductAlreadyExists) {
		t.Fatalf("Handle(%+v) error = %v, want %v", aCreateProductCommand(), err, ErrProductAlreadyExists)
	}
	if got != (CreateProductResult{}) {
		t.Errorf("Handle(%+v) = %+v, want zero result", aCreateProductCommand(), got)
	}
	if repository.savedCount() != 0 {
		t.Errorf("Handle(%+v) saved %d products, want %d", aCreateProductCommand(), repository.savedCount(), 0)
	}
})
```

## Context handling

```go
func TestCreateProductHandler_Handle_CancelledContext(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	handler := NewCreateProductCommandHandler(&spyProductRepository{})

	_, err := handler.Handle(ctx, aCreateProductCommand())

	if !errors.Is(err, context.Canceled) {
		t.Fatalf("Handle(cancelled ctx) error = %v, want %v", err, context.Canceled)
	}
}
```

Only add this case when the handler actually checks the context. Asserting cancellation on
a handler that ignores it documents a lie.

## What not to test here

- Domain invariants: they are covered by `test-domain`.
- SQL, files, HTTP: covered by `test-adapter`.
- The order in which unrelated ports are called: an implementation detail, not a contract.

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures, Test Error Semantics)
- https://go.dev/wiki/CodeReviewComments (Contexts)
- https://pkg.go.dev/testing

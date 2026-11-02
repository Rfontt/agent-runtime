# Event Handler Testing

An event handler reacts to something that already happened. The test proves the reaction:
the right state transition, applied once, and idempotent when the event is redelivered.

## Shape

```go
package handler

import (
	"context"
	"errors"
	"testing"
)

func TestOrderPlacedHandler_Handle(t *testing.T) {
	t.Run("when the order is awaiting payment", func(t *testing.T) {
		repository := &spyOrderRepository{found: anAwaitingPaymentOrder()}
		handler := NewOrderPlacedHandler(repository)

		err := handler.Handle(context.Background(), anOrderPlacedEvent())

		if err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", anOrderPlacedEvent(), err)
		}
		if repository.savedCount() != 1 {
			t.Errorf("Handle(%+v) saved %d orders, want %d", anOrderPlacedEvent(), repository.savedCount(), 1)
		}
		if repository.saved[0].State != PAID {
			t.Errorf("Handle(%+v) saved state %q, want %q", anOrderPlacedEvent(), repository.saved[0].State, "PAID")
		}
	})
}
```

## Idempotency

Every event handler gets a redelivery case. The same event applied twice must not produce a
second transition, a second save, or an error the broker would retry forever.

```go
func TestOrderPlacedHandler_Handle_RedeliveredEvent(t *testing.T) {
	repository := &spyOrderRepository{found: aPaidOrder()}
	handler := NewOrderPlacedHandler(repository)

	err := handler.Handle(context.Background(), anOrderPlacedEvent())

	if err != nil {
		t.Fatalf("Handle(redelivered %+v) error = %v, want nil", anOrderPlacedEvent(), err)
	}
	if repository.savedCount() != 0 {
		t.Errorf("Handle(redelivered %+v) saved %d orders, want %d", anOrderPlacedEvent(), repository.savedCount(), 0)
	}
}
```

## Invalid transition

```go
t.Run("when the order is cancelled", func(t *testing.T) {
	repository := &spyOrderRepository{found: aCancelledOrder()}
	handler := NewOrderPlacedHandler(repository)

	err := handler.Handle(context.Background(), anOrderPlacedEvent())

	if !errors.Is(err, order.ErrOrderCancelled) {
		t.Fatalf("Handle(%+v) error = %v, want %v", anOrderPlacedEvent(), err, order.ErrOrderCancelled)
	}
	if repository.savedCount() != 0 {
		t.Errorf("Handle(%+v) saved %d orders, want %d", anOrderPlacedEvent(), repository.savedCount(), 0)
	}
})
```

## Ordering

When a stream of events must be applied in sequence, write one case per sequence and assert
the final state, not the intermediate call order:

```go
func TestOrderLifecycle_Sequence(t *testing.T) {
	repository := &spyOrderRepository{found: anAwaitingPaymentOrder()}
	handler := NewOrderPlacedHandler(repository)

	for _, event := range []any{anOrderPlacedEvent(), anOrderShippedEvent()} {
		if err := handler.Handle(context.Background(), event); err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", event, err)
		}
	}

	if repository.saved[len(repository.saved)-1].State != SHIPPED {
		t.Errorf("after sequence, State = %q, want %q", repository.saved[len(repository.saved)-1].State, "SHIPPED")
	}
}
```

The loop over a literal slice is acceptable here because it *is* the scenario (a stream),
not parameter variation. Prefer a table at the top level when cases are independent.

## What not to test here

- Broker semantics: delivery guarantees are `test-adapter` (kind consumer).
- Domain invariants: `test-domain`.
- Publishing downstream events: assert the publisher port's recorded calls in this layer,
  or defer to the saga reference when several handlers cooperate.

## Sources

- https://go.dev/wiki/TestComments (Test Error Semantics, Compare Full Structures)
- https://go.dev/wiki/TableDrivenTests

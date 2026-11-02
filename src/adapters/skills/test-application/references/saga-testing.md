# Saga Testing

A saga coordinates several steps that each touch one use case or one port. The test proves
the sequence, the failure path, and the compensation — with a clock the test controls and
no sleeps anywhere.

## Shape: steps as recorded calls

```go
package saga

import (
	"context"
	"errors"
	"testing"
)

func TestCheckoutSaga_Run(t *testing.T) {
	t.Run("when every step succeeds", func(t *testing.T) {
		payments := &spyPaymentGateway{}
		inventory := &spyInventoryGateway{}
		saga := NewCheckoutSaga(payments, inventory)

		err := saga.Run(context.Background(), aCheckoutRequest())

		if err != nil {
			t.Fatalf("Run(%+v) error = %v, want nil", aCheckoutRequest(), err)
		}
		if inventory.reserveCount() != 1 {
			t.Errorf("Run(%+v) reserved %d items, want %d", aCheckoutRequest(), inventory.reserveCount(), 1)
		}
		if payments.chargeCount() != 1 {
			t.Errorf("Run(%+v) charged %d times, want %d", aCheckoutRequest(), payments.chargeCount(), 1)
		}
		if inventory.reserveCalledAfter(payments.charge) {
			t.Errorf("Run(%+v) charged before reserving; order = %v", aCheckoutRequest(), inventory.calls)
		}
	})
}
```

Order is asserted through an explicit shared call log, not through framework-specific
`InOrder` helpers — the log is readable in a failure message and survives any refactor of
the doubles.

```go
type callLog struct {
	entries []string
}

func (l *callLog) record(step string) {
	l.entries = append(l.entries, step)
}
```

Both spies embed or receive the same `*callLog`; the test asserts on `log.entries`.

## Failure and compensation

```go
t.Run("when payment fails, the reservation is released", func(t *testing.T) {
	payments := &spyPaymentGateway{err: ErrCardDeclined}
	inventory := &spyInventoryGateway{}
	saga := NewCheckoutSaga(payments, inventory)

	err := saga.Run(context.Background(), aCheckoutRequest())

	if !errors.Is(err, ErrCardDeclined) {
		t.Fatalf("Run(%+v) error = %v, want %v", aCheckoutRequest(), err, ErrCardDeclined)
	}
	if inventory.releaseCount() != 1 {
		t.Errorf("Run(%+v) released %d reservations, want %d", aCheckoutRequest(), inventory.releaseCount(), 1)
	}
	if payments.refundCount() != 0 {
		t.Errorf("Run(%+v) refunded %d times, want %d", aCheckoutRequest(), payments.refundCount(), 0)
	}
})
```

## Time and retries

A saga that waits or retries takes a clock port. The test advances the clock explicitly:

```go
type fakeClock struct {
	now time.Time
}

func (c *fakeClock) Now() time.Time      { return c.now }
func (c *fakeClock) Advance(d time.Duration) { c.now = c.now.Add(d) }

func TestCheckoutSaga_Run_RetriesTransientFailure(t *testing.T) {
	clock := &fakeClock{now: time.Date(2026, time.October, 25, 12, 0, 0, 0, time.UTC)}
	payments := &spyPaymentGateway{errors: []error{ErrTimeout, nil}}
	saga := NewCheckoutSaga(payments, &spyInventoryGateway{}, clock)

	err := saga.Run(context.Background(), aCheckoutRequest())

	if err != nil {
		t.Fatalf("Run(%+v) error = %v, want nil", aCheckoutRequest(), err)
	}
	if payments.chargeCount() != 2 {
		t.Errorf("Run(%+v) charged %d times, want %d", aCheckoutRequest(), payments.chargeCount(), 2)
	}
}
```

Never `time.Sleep` in a saga test, and never assert on `time.Now()`. The clock is an input.

## Branch coverage

| Branch | Assertion |
|---|---|
| every step succeeds | each port called once, in order |
| a middle step fails | the error, the compensation ran, no later step ran |
| compensation itself fails | the error mentions both failures (`errors.Is` on each) |
| duplicate trigger | the saga runs once (idempotency key or lock port) |

## Sources

- https://go.dev/wiki/TestComments (Test Error Semantics, Compare Stable Results)
- https://go.dev/wiki/CodeReviewComments (Contexts, Goroutine Lifetimes)

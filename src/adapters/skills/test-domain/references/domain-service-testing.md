# Domain Service Testing

A domain service is a pure function or a stateless type that coordinates domain objects.
If it needs a repository, an HTTP client, or a clock from the infrastructure, it is an
application concern — say so instead of writing the test.

## Shape

```go
package pricing

import "testing"

func TestDiscountPolicy_Apply(t *testing.T) {
	tests := []struct {
		name     string
		subtotal Money
		want     Money
	}{
		{name: "no discount below threshold", subtotal: newMoney(9900), want: newMoney(9900)},
		{name: "ten percent above threshold", subtotal: newMoney(20000), want: newMoney(18000)},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := ApplyVolumeDiscount(tt.subtotal)

			if got != tt.want {
				t.Errorf("ApplyVolumeDiscount(%+v) = %+v, want %+v", tt.subtotal, got, tt.want)
			}
		})
	}
}
```

## Rules

- Input and output are domain objects or primitives — never interfaces to infrastructure.
- The test passes real domain values; there is nothing to double, so nothing is doubled.
- Boundary values are first-class cases: at the threshold, one unit below, one unit above.
- If the service reads the clock, the clock is a parameter (`now time.Time`). The test
  passes a fixed `time.Date(...)` value; the production code supplies
  `time.Now()`. Never call `time.Now()` inside the test's expected value.
- If the service generates an ID, the ID is a parameter for the same reason.
- Randomness is a parameter too (`rand io.Reader`), with a deterministic reader in the test.

```go
func TestInvoiceService_Issue(t *testing.T) {
	issuedAt := time.Date(2026, time.October, 25, 12, 0, 0, 0, time.UTC)

	got := IssueInvoice(anOrder(), issuedAt)

	if got.IssuedAt != issuedAt {
		t.Errorf("IssueInvoice(...).IssuedAt = %v, want %v", got.IssuedAt, issuedAt)
	}
}
```

## Red flag

A domain service that takes a `context.Context` almost always belongs to the application
layer: contexts carry cancellation and tracing, which are infrastructure concerns. Report
the smell instead of writing a test that legitimizes it.

## Sources

- https://go.dev/wiki/TestComments (Compare Stable Results, Got before Want)
- https://go.dev/wiki/CodeReviewComments (Contexts)

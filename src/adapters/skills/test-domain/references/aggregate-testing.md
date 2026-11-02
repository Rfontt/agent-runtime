# Aggregate Testing

An aggregate test proves three things: the factory refuses invalid input, every mutation
returns a new instance and leaves the original untouched, and invalid state transitions
produce the domain's own sentinel error.

## Constructor

One valid case, one case per rejection rule, all in a single table. The error is compared
with `errors.Is`; the returned struct is checked field by field only because the invalid
cases return no struct.

```go
package product

import (
	"errors"
	"testing"
)

func TestNewProduct(t *testing.T) {
	validID := AggregateID(PRODUCT_ID)
	tests := []struct {
		name        string
		id          AggregateID
		description string
		price       float64
		want        error
	}{
		{name: "valid fields", id: validID, description: "keyboard", price: 49.90},
		{name: "empty description", id: validID, description: "", price: 49.90, want: ErrEmptyDescription},
		{name: "negative price", id: validID, description: "keyboard", price: -0.01, want: ErrNegativePrice},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got, err := NewProduct(tt.id, tt.description, tt.price)

			if !errors.Is(err, tt.want) {
				t.Fatalf("NewProduct(%q, %q, %v) error = %v, want %v", tt.id, tt.description, tt.price, err, tt.want)
			}
			if tt.want != nil {
				return
			}
			if got.ID != tt.id {
				t.Errorf("NewProduct(...).ID = %v, want %v", got.ID, tt.id)
			}
			if got.Description != "keyboard" {
				t.Errorf("NewProduct(...).Description = %q, want %q", got.Description, "keyboard")
			}
		})
	}
}
```

`want` is `nil` for the valid case: writing `want: nil` explicitly is fine, omitting the
field is preferred.

## Factory assigns identity

```go
func TestNewProduct_AssignsIdentity(t *testing.T) {
	got, err := NewProduct(AggregateID(PRODUCT_ID), "keyboard", 49.90)
	if err != nil {
		t.Fatalf("NewProduct(...) error = %v, want nil", err)
	}

	if got.ID != AggregateID(PRODUCT_ID) {
		t.Errorf("NewProduct(...).ID = %v, want %v", got.ID, PRODUCT_ID)
	}
}
```

## Mutations return new instances

Every mutating method gets one test that asserts the returned value **and** the original
value after the call. Never assert only the returned value: that is how in-place mutation
sneaks in.

```go
func TestProduct_Rename(t *testing.T) {
	original := aProduct()

	renamed := original.Rename("monitor")

	if renamed.Description != "monitor" {
		t.Errorf("Rename(%q).Description = %q, want %q", "monitor", renamed.Description, "monitor")
	}
	if original.Description != "keyboard" {
		t.Errorf("Rename(%q) mutated the receiver: Description = %q, want %q", "monitor", original.Description, "keyboard")
	}
	if renamed.ID != original.ID {
		t.Errorf("Rename(%q).ID = %v, want %v", "monitor", renamed.ID, original.ID)
	}
}
```

## Invalid state transitions

Call the method on a fixture already in the wrong state, then assert the sentinel error and
that the aggregate did not change.

```go
func TestProduct_ApproveWhenArchived(t *testing.T) {
	archived := anArchivedProduct()

	got, err := archived.Approve()

	if !errors.Is(err, ErrProductArchived) {
		t.Fatalf("Approve() error = %v, want %v", err, ErrProductArchived)
	}
	if got.State != ARCHIVED {
		t.Errorf("Approve() on archived product, State = %q, want %q", got.State, "ARCHIVED")
	}
}
```

## Invariants worth a dedicated test

- the factory assigns the given identity
- the factory rejects every documented invalid field
- each mutating method returns a new instance and leaves the receiver untouched
- each forbidden transition returns its sentinel error and changes nothing
- the aggregate never exposes a public setter (the eval fails the package if one exists)

## What not to test here

Business rules are asserted through public methods of the aggregate only. Repository
behaviour, serialization, and SQL belong to `test-adapter`. Use-case wiring belongs to
`test-application`.

## Sources

- https://go.dev/wiki/TableDrivenTests
- https://go.dev/wiki/TestComments (Test Error Semantics, Compare Full Structures)
- https://pkg.go.dev/testing

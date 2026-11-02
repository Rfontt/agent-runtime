# Value Object Testing

A value object test proves equality semantics, construction guards, and — when the
constructor parses a string — that no input panics or silently corrupts the value.

## Equality

Equality of a value object is reflexive, symmetric, and transitive. Each property is one
table-free test; the inputs are fixture constants, never generated values.

```go
package product

import "testing"

func TestProductID_Equals(t *testing.T) {
	first := aProductID()
	sameAsFirst := aProductID()
	other := anotherProductID()

	t.Run("is reflexive", func(t *testing.T) {
		if !first.Equals(first) {
			t.Errorf("Equals(%v) = false, want true", first)
		}
	})

	t.Run("is symmetric", func(t *testing.T) {
		if first.Equals(sameAsFirst) != sameAsFirst.Equals(first) {
			t.Errorf("Equals(%v, %v) and Equals(%v, %v) disagree", first, sameAsFirst, sameAsFirst, first)
		}
	})

	t.Run("is transitive", func(t *testing.T) {
		third := aProductID()
		if !first.Equals(sameAsFirst) || !sameAsFirst.Equals(third) {
			t.Fatalf("fixture precondition failed: %v, %v, %v", first, sameAsFirst, third)
		}
		if !first.Equals(third) {
			t.Errorf("Equals(%v, %v) = false, want true", first, third)
		}
	})

	t.Run("rejects a different value", func(t *testing.T) {
		if first.Equals(other) {
			t.Errorf("Equals(%v, %v) = true, want false", first, other)
		}
	})
}
```

## Construction guards

```go
func TestNewProductID(t *testing.T) {
	tests := []struct {
		name  string
		value string
		want  error
	}{
		{name: "valid uuid", value: PRODUCT_ID},
		{name: "empty value", value: "", want: ErrInvalidID},
		{name: "not a uuid", value: "product-1", want: ErrInvalidID},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got, err := NewProductID(tt.value)

			if !errors.Is(err, tt.want) {
				t.Fatalf("NewProductID(%q) error = %v, want %v", tt.value, err, tt.want)
			}
			if tt.want != nil {
				return
			}
			if got.String() != PRODUCT_ID {
				t.Errorf("NewProductID(%q).String() = %q, want %q", tt.value, got.String(), PRODUCT_ID)
			}
		})
	}
}
```

## Fuzz the parser

Fuzzing belongs here because value-object constructors are the parse boundary. The
invariant is "no panic and no round-trip corruption", not a fixed expected value.

```go
func FuzzNewProductID(f *testing.F) {
	f.Add(PRODUCT_ID)
	f.Add("")
	f.Add("product-1")

	f.Fuzz(func(t *testing.T, value string) {
		got, err := NewProductID(value)
		if err != nil {
			return
		}
		if got.String() != value {
			t.Errorf("NewProductID(%q).String() = %q, want %q", value, got.String(), value)
		}
	})
}
```

Run it with `go test -fuzz=FuzzNewProductID -fuzztime=30s` when the constructor changes.
A failing input is written to `testdata/fuzz/FuzzNewProductID/` and becomes a permanent
regression case — commit it.

## Money and quantity

For monetary value objects, compare the whole struct, not the float:

```go
if got != want {
	t.Errorf("NewMoney(%d, %q) = %+v, want %+v", 4990, "BRL", got, want)
}
```

Never assert approximate equality without a stated tolerance. If the type needs a
tolerance, that tolerance is part of the test's input, not a magic number.

## What not to test here

Do not repeat aggregate-level rules (state transitions, invariants over several fields).
Do not assert on generated UUIDs — the fixture supplies fixed ones.

## Sources

- https://go.dev/wiki/TestComments (Equality Comparison and Diffs, Got before Want)
- https://go.dev/doc/tutorial/fuzz
- https://pkg.go.dev/testing (Fuzzing)

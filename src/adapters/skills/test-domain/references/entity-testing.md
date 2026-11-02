# Entity Testing

An entity is identified by its ID, not by its fields. Tests prove that identity survives
field changes and that equality follows identity.

## Identity-based equality

```go
package order

import "testing"

func TestOrder_Equals(t *testing.T) {
	original := anOrder()

	t.Run("compares by identity, not fields", func(t *testing.T) {
		changed := original.WithNote("deliver after 18h")

		if !original.Equals(changed) {
			t.Errorf("Equals(%v, %v) = false, want true: identity did not change", original.ID, changed.ID)
		}
	})

	t.Run("rejects a different identity", func(t *testing.T) {
		other := anotherOrder()

		if original.Equals(other) {
			t.Errorf("Equals(%v, %v) = true, want false", original.ID, other.ID)
		}
	})
}
```

## Identity is preserved by mutations

```go
func TestOrder_WithNote(t *testing.T) {
	original := anOrder()

	updated := original.WithNote("deliver after 18h")

	if updated.ID != original.ID {
		t.Errorf("WithNote(%q).ID = %v, want %v", "deliver after 18h", updated.ID, original.ID)
	}
	if updated.Note != "deliver after 18h" {
		t.Errorf("WithNote(%q).Note = %q, want %q", "deliver after 18h", updated.Note, "deliver after 18h")
	}
	if original.Note != "" {
		t.Errorf("WithNote(%q) mutated the receiver: Note = %q, want %q", "deliver after 18h", original.Note, "")
	}
}
```

## Entity inside an aggregate

When the entity only exists as part of an aggregate, test it through the aggregate's
public API — the aggregate owns the invariants. A separate entity test is only warranted
when the entity has behaviour callable on its own.

| Situation | Where to test |
|---|---|
| entity reachable only through the aggregate | aggregate test (`test-domain`, kind aggregate) |
| standalone entity with own behaviour | this reference |
| value object (no identity) | `value-object-testing.md` |

## What not to test here

Do not duplicate aggregate invariants. Do not test persistence or reconstruction from
storage — that is `test-adapter`.

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures)
- https://go.dev/wiki/TableDrivenTests

# domain-test

## When to use

Use when a change adds or modifies a test for an aggregate, entity, value object, domain
service, or policy. Trigger phrases include "test the aggregate", "invariant test",
"domain test", and "test the state transition".

This kind proves domain behavior through public domain methods. It is not an application
orchestration test, a repository test, an HTTP test, or a place to author production code.

## Where it lives

Domain tests live beside their production package at
`internal/domain/{slug}/{slug}_test.go`. They use the same package as the code under test,
name the file after the aggregate, and keep fixtures in a separate
`{package}_test_fixtures_test.go` file in that package.

## Shape

```go
func TestNew{Name}(t *testing.T)

func Test{Name}_{Method}(t *testing.T)

func Test{Name}_AssignsIdentity(t *testing.T)

func a{Name}() {Name}

func an{State}{Name}() {Name}

const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"
```

Constructor rejection cases share one table with a `want error` column and a valid case
whose `want` is nil. Mutation tests have a dedicated function because each must inspect both
the returned value and the unchanged original. Builders return a complete value with
hardcoded fields.

## Rules

- RULE-DOMAIN-TEST-01 Place domain tests at `internal/domain/{slug}/{slug}_test.go` in the same package as the production code.
- RULE-DOMAIN-TEST-02 Never use a mock, fake, stub, or spy in a domain test; the domain is pure and dependencies are not part of its contract.
- RULE-DOMAIN-TEST-03 Use a table and `t.Run` whenever a behavior has two or more cases; use a map literal when case order must not matter.
- RULE-DOMAIN-TEST-04 Every failure message includes the function, its inputs, `got`, and `want`, with `got` before `want`.
- RULE-DOMAIN-TEST-05 Use `t.Errorf` to continue after a failed assertion and `t.Fatalf` only when later checks would be meaningless.
- RULE-DOMAIN-TEST-06 Assert sentinel errors with `errors.Is` and typed errors with `errors.As`; never compare `err.Error()` strings.
- RULE-DOMAIN-TEST-07 Compare the complete struct once instead of field by field, and use no assertion library unless the project already depends on it.
- RULE-DOMAIN-TEST-08 Put fixed UUID constants and builders named `a{Name}()` or `an{State}{Name}()` in `{package}_test_fixtures_test.go`.
- RULE-DOMAIN-TEST-09 Fixture builders are hardcoded and contain no business logic, branching, or calls to domain methods.
- RULE-DOMAIN-TEST-10 Keep business logic out of the test: no `switch`, no ad-hoc loop over cases, and no expected value derived from `got` or `result`.
- RULE-DOMAIN-TEST-11 Test every mutation by asserting the returned instance and that the original receiver was not changed.
- RULE-DOMAIN-TEST-12 Never modify production code to make a test pass; report the defect instead.
- RULE-DOMAIN-TEST-13 Never import infrastructure, use `time.Sleep`, or assert on wall-clock time; generated UUIDs are never expected values.

## Example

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

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			got, err := NewProduct(test.id, test.description, test.price)

			if !errors.Is(err, test.want) {
				t.Fatalf("NewProduct(%q, %q, %v) error = %v, want %v", test.id, test.description, test.price, err, test.want)
			}
			if test.want != nil {
				return
			}
			if got.ID != test.id {
				t.Errorf("NewProduct(...).ID = %v, want %v", got.ID, test.id)
			}
			if got.Description != "keyboard" {
				t.Errorf("NewProduct(...).Description = %q, want %q", got.Description, "keyboard")
			}
		})
	}
}

func TestProduct_Rename(t *testing.T) {
	original := aProduct()

	renamed, err := original.Rename("monitor")

	if err != nil {
		t.Fatalf("Rename(%q) error = %v, want nil", "monitor", err)
	}

	if renamed.Description != "monitor" {
		t.Errorf("Rename(%q).Description = %q, want %q", "monitor", renamed.Description, "monitor")
	}
	if original.Description != "keyboard" {
		t.Errorf("Rename(%q) mutated the receiver: Description = %q, want %q", "monitor", original.Description, "keyboard")
	}
}
```

The example is one complete test file. It uses a table for constructor rejections, checks
the full successful identity, and proves a mutation leaves its receiver untouched. The
`aProduct` fixture and `PRODUCT_ID` constant come from the package fixture file.

## Anti-patterns

- A mock repository, clock, or publisher imported into a domain test.
- A loop over test data with a `switch` that recomputes the expected result.
- `want := Product{ID: got.ID}` or any expected value copied from the output.
- `err.Error() == "price must not be negative"` instead of `errors.Is`.
- Asserting only the renamed value and silently allowing in-place mutation.
- A fixture builder that calls `NewProduct` or branches on its arguments.
- A generated UUID, `time.Now`, `time.Sleep`, or infrastructure import in the test.

## Test shape

The constructor has one valid case and one case per rejection rule in a single table. The
factory identity test proves the supplied ID is retained. Every mutation gets a test that
asserts the new value, preserves the original, and compares any error with `errors.Is`.
Every forbidden transition starts from a fixture already in that state, asserts the domain
sentinel, and proves the value did not change.

Use SCREAMING_SNAKE_CASE UUID constants and colour each failure with the function and its
actual inputs. Aggregate tests cover invariants; value-object, entity, service, and policy
tests follow the same table and fixture rules without repeating an aggregate invariant.

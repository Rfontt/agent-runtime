# application-test

## When to use

Use when a change adds or modifies a test for application orchestration: a command handler,
query handler, event handler, saga, or process manager. Trigger phrases include "test the
use case", "test the handler", and "prove what the orchestration saved".

This kind proves the application contract. It is not a second place to assert aggregate
invariants, and it is not an adapter or HTTP integration test.

## Where it lives

Command handler tests live at
`internal/application/{slug}/command/{name_snake}_command_handler_test.go` in the same package as
the handler. Their command, result, and aggregate builders live in
`{package}_test_fixtures_test.go`. Application test doubles stay private to the test package
that uses them.

## Shape

```go
func Test{Action}{Aggregate}Handler_Handle(t *testing.T)

type spy{Aggregate}Repository struct {
	saved   []{aggregate}.{Aggregate}
	findErr error
	saveErr error
	lookups int
}

func (s *spy{Aggregate}Repository) Add(ctx context.Context, aggregate {aggregate}.{Aggregate}) error

func (s *spy{Aggregate}Repository) ByID(ctx context.Context, id {aggregate}.ID) ({aggregate}.{Aggregate}, error)

func (s *spy{Aggregate}Repository) savedCount() int

func a{Action}{Aggregate}Command() {Action}{Aggregate}Command

func a{Action}{Aggregate}Result() {Action}{Aggregate}Result

func a{Aggregate}() {aggregate}.{Aggregate}
```

The handler is constructed with a port interface. The spy implements that interface and
records observable writes; a fake may hold a map when the test must read data back through
the port. The real aggregate remains in the call path.

## Rules

- RULE-APPLICATION-TEST-01 Place handler tests at `internal/application/{slug}/command/{name_snake}_command_handler_test.go` in the handler package.
- RULE-APPLICATION-TEST-02 Use the real aggregate in every application test; double only repository, gateway, clock, publisher, and other application ports.
- RULE-APPLICATION-TEST-03 Prefer a hand-written spy or fake; never mock the aggregate, value objects, Result, or standard library.
- RULE-APPLICATION-TEST-04 Pass `context.Background()` to every handler call and add a cancellation case only when the handler actually observes the context.
- RULE-APPLICATION-TEST-05 Use one named `t.Run` case per handler branch: success, not found, conflict, invalid input, and port failure.
- RULE-APPLICATION-TEST-06 Assert the full Result, the sentinel error, and the recorded side effect for every branch.
- RULE-APPLICATION-TEST-07 Compare errors with `errors.Is` or `errors.As`; never compare `err.Error()` strings.
- RULE-APPLICATION-TEST-08 Do not re-test a domain invariant here; when a branch depends on one, assert the error the application returns.
- RULE-APPLICATION-TEST-09 Never import `database/sql`, `net/http`, an ORM, or an HTTP client into an application test.
- RULE-APPLICATION-TEST-10 Put fixtures in `{package}_test_fixtures_test.go`, name builders `a{Thing}()`, and use fixed SCREAMING_SNAKE_CASE UUID constants.
- RULE-APPLICATION-TEST-11 Fixture values are hardcoded; the expected Result is never derived from the command, the actual Result, or a generated ID.
- RULE-APPLICATION-TEST-12 Keep business logic out of the test: no `switch`, no ad-hoc loop over data, and no expected value derived from `got` or `response`.
- RULE-APPLICATION-TEST-13 Never assert private helper calls or the order of unrelated ports; assert only the contract result, error, and saved state.
- RULE-APPLICATION-TEST-14 Never modify production code to make a test pass, and never let a test reach the network, filesystem, or a real clock.

## Example

```go
package command

import (
	"context"
	"errors"
	"testing"

	"project/internal/domain/product"
)

type spyProductRepository struct {
	saved   []product.Product
	findErr error
	saveErr error
	lookups int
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

func TestCreateProductHandler_Handle(t *testing.T) {
	t.Run("when the product does not exist", func(t *testing.T) {
		repository := &spyProductRepository{}
		handler := NewCreateProductCommandHandler(repository)

		got, err := handler.Handle(context.Background(), aCreateProductCommand())

		if err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", aCreateProductCommand(), err)
		}
		want := aCreateProductResult()
		if got == nil || *got != want {
			t.Errorf("Handle(%+v) = %+v, want %+v", aCreateProductCommand(), got, want)
		}
		if repository.savedCount() != 1 {
			t.Errorf("Handle(%+v) saved %d products, want %d", aCreateProductCommand(), repository.savedCount(), 1)
		}
	})

	t.Run("when saving fails", func(t *testing.T) {
		repository := &spyProductRepository{saveErr: errors.New("boom")}
		handler := NewCreateProductCommandHandler(repository)

		got, err := handler.Handle(context.Background(), aCreateProductCommand())

		if err == nil {
			t.Fatalf("Handle(%+v) error = nil, want a wrapped save error", aCreateProductCommand())
		}
		if got != nil {
			t.Errorf("Handle(%+v) = %+v, want nil result", aCreateProductCommand(), got)
		}
	})
}
```

The example is one complete handler test file. It doubles only the repository port, uses the
real aggregate through the handler, and checks both the Result and the observable save.
Command, Result, and aggregate fixtures come from the package fixture file.

## Anti-patterns

- A mocked aggregate, value object, Result, or clock instead of a port.
- A success case that only counts calls and never checks the Result or saved value.
- A test that duplicates a domain rejection table instead of asserting the application error.
- `assert.Equal(t, "product not found", err.Error())` instead of `errors.Is`.
- A fixture whose expected Result copies an ID from the actual Result.
- A `switch` in test setup that reimplements handler selection or branching.
- A test that imports SQL, HTTP, an ORM, or reads a developer machine path.
- A test that asserts the order of two unrelated port calls.

## Test shape

One top-level handler test contains one subtest per use-case branch. The success case asserts
no error, the complete hardcoded Result, and one saved aggregate. Conflict and invalid-input
cases assert the sentinel, a zero Result, and zero saves. The port-failure case asserts the
wrapped error and a zero Result.

Fixtures use `aCreateProductCommand()`, `aCreateProductResult()`, and `aProduct()` in
`{package}_test_fixtures_test.go`, with fixed UUID constants. Builders are hardcoded, have no
branches, and the expected value never derives from the input or output under test.

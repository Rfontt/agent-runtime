# aggregate

## When to use

Use when a change adds or modifies a DDD aggregate root, an aggregate identity, a value
held by that aggregate, or a domain error raised by its invariants. Also use it for domain
entities that own state transitions and enforce consistency.

An aggregate is not a repository, a database row, an HTTP DTO, a use case, or a transport
concern. A rule about money, identity, or a state transition belongs here; a rule about
SQL, status codes, or retries belongs to an outer layer.

## Where it lives

Production code lives at `internal/domain/{slug}/{slug}.go` and its tests live at
`internal/domain/{slug}/{slug}_test.go`. The package name is `{slug}` and the exported
type name is `{name}` in PascalCase. Domain errors may share the production file or a
sibling file in the same package.

## Shape

```go
type ID domain.AggregateID

type {Name} struct {
	ID ID
	{Field} {Type}
}

func New{Name}(id ID, {field} {Type}, ...) (*{Name}, error)

func (e {Name}) {Method}({argument} {Type}, ...) ({Name}, error)

func (e {Name}) validate() error

type {Name}AlreadyExistsError struct {
	ID ID
}

func (e *{Name}AlreadyExistsError) Error() string

type {Name}NotFoundError struct {
	ID ID
}

func (e *{Name}NotFoundError) Error() string
```

The struct carries the identity and only the fields needed to enforce its own invariants.
The constructor accepts an existing identity followed by the aggregate fields. Every
mutating method returns a new `{Name}` and a domain error; `validate` is the single place
that checks the constructor values and post-mutation state.

## Rules

- RULE-AGGREGATE-01 Place the aggregate at `internal/domain/{slug}/{slug}.go` with package name `{slug}` and type name `{name}`.
- RULE-AGGREGATE-02 Define `ID` as `domain.AggregateID` and keep the aggregate identity in the exported field named `ID`.
- RULE-AGGREGATE-03 The factory is named `New{Name}`, takes `ID` first, and returns `(*{Name}, error)`.
- RULE-AGGREGATE-04 A successful factory assigns the supplied identity and returns a value whose every field passed validation.
- RULE-AGGREGATE-05 Keep the aggregate immutable: every mutating method returns a new instance and never changes its receiver.
- RULE-AGGREGATE-06 Never expose a public setter; state changes go through named business methods that validate the resulting state.
- RULE-AGGREGATE-07 Invalid constructor input and forbidden transitions return a sentinel or typed domain error; never return a partially formed aggregate.
- RULE-AGGREGATE-08 Every domain error implements the `error` interface through an `Error() string` method.
- RULE-AGGREGATE-09 Keep aggregation and invariant logic independent of repositories, databases, HTTP, clocks, and logging.
- RULE-AGGREGATE-10 Business methods use a value receiver when the aggregate is immutable and return the new aggregate alongside any error.

## Example

```go
package product

import (
	"errors"
	"fmt"

	"project/internal/domain"
)

type ID domain.AggregateID

var (
	ErrEmptyDescription = errors.New("description is required")
	ErrNegativePrice    = errors.New("price must not be negative")
)

type Product struct {
	ID          ID
	Description string
	Price       float64
}

func NewProduct(id ID, description string, price float64) (*Product, error) {
	product := Product{ID: id, Description: description, Price: price}
	if err := product.validate(); err != nil {
		return nil, err
	}
	return &product, nil
}

func (p Product) Rename(description string) (Product, error) {
	renamed := p
	renamed.Description = description
	if err := renamed.validate(); err != nil {
		return p, err
	}
	return renamed, nil
}

func (p Product) validate() error {
	if p.Description == "" {
		return ErrEmptyDescription
	}
	if p.Price < 0 {
		return ErrNegativePrice
	}
	return nil
}

type ProductAlreadyExistsError struct {
	ID ID
}

func (e *ProductAlreadyExistsError) Error() string {
	return fmt.Sprintf("product %s already exists", e.ID)
}
```

The example shows a complete immutable aggregate file: identity, factory, invariant check,
one business mutation, and a typed domain error. Repository and serialization code remain
outside this file.

## Anti-patterns

- A public `SetPrice` or exported field assignment that bypasses an invariant.
- A mutating method with a pointer receiver that edits the existing aggregate in place.
- A factory that returns an aggregate before calling `validate`.
- A repository, transaction, HTTP request, or SQL import in the domain package.
- Comparing `err.Error()` strings instead of a sentinel or typed error.
- Returning a bare `errors.New` at a call site when the domain already owns a named error.
- A field that exists only to satisfy a response DTO or database column.

## Test shape

Use table-driven tests with `t.Run` in `internal/domain/{slug}/{slug}_test.go`. The table
contains one valid constructor case and one case per rejection rule; mutations receive a
dedicated test that checks both the returned instance and the unchanged original. Invalid
transitions use fixtures already in the wrong state and assert with `errors.Is` or
`errors.As`.

Fixtures live in `{package}_test_fixtures_test.go`, use SCREAMING_SNAKE_CASE UUID constants,
and expose builders such as `aProduct()` and `anArchivedProduct()`. Builders are hardcoded
and contain no domain calls. Expected values are never derived from the value under test.

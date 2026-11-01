# command-handler

## When to use

Use when a change adds or modifies an application command use case: a write operation that
loads an aggregate, invokes a domain decision, persists the result through a port, and
returns a result. The trigger is a command named after an action and aggregate, such as
`CreateProduct` or `TransferFunds`.

This kind is application orchestration. It is not the aggregate invariant, the repository
implementation, an HTTP handler, a query, or a transaction manager. Money rules stay in the
domain; status codes and JSON stay in adapters.

## Where it lives

The command, result, use-case interface, handler, and application-owned errors live in one
application command package at
`internal/application/{slug}/command/{name_snake}_command_handler.go`. The package is named
`command`; its test lives at
`internal/application/{slug}/command/{name_snake}_command_handler_test.go`.

## Shape

```go
type {Action}{Aggregate}Command struct {
	{Field} {Type}
}

type {Action}{Aggregate}Result struct {
	{Field} {Type}
}

type {Action}{Aggregate}UseCase interface {
	Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)
}

type {Action}{Aggregate}CommandHandler struct {
	repo {aggregate}.{Aggregate}Repository
}

func New{Action}{Aggregate}CommandHandler(repo {aggregate}.{Aggregate}Repository) *{Action}{Aggregate}CommandHandler

func (h *{Action}{Aggregate}CommandHandler) Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)

var Err{Aggregate}NotFound error
```

The handler struct contains only domain ports required by the use case. The command and
result are plain structs with no behavior. The use-case interface is the adapter-facing
contract and always takes `context.Context` first.

## Rules

- RULE-COMMAND-HANDLER-01 Place the use case at `internal/application/{slug}/command/{name_snake}_command_handler.go` in package `command`.
- RULE-COMMAND-HANDLER-02 Keep Command and Result as plain data structs with exported fields and no methods.
- RULE-COMMAND-HANDLER-03 Define the use-case interface with `Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)`.
- RULE-COMMAND-HANDLER-04 The `Handle` method receives `context.Context` as its first parameter and forwards it to every port call.
- RULE-COMMAND-HANDLER-05 The handler struct stores domain interfaces only, never a concrete repository, database handle, HTTP client, or logger type.
- RULE-COMMAND-HANDLER-06 Construct the handler only through `New{Action}{Aggregate}CommandHandler` with its ports as parameters.
- RULE-COMMAND-HANDLER-07 Delegate every business rule to the aggregate; the handler may coordinate, map, and translate errors but must not decide policy.
- RULE-COMMAND-HANDLER-08 Load and save only through domain repository ports and return the full Result on success.
- RULE-COMMAND-HANDLER-09 Translate a port or domain failure into a named application error or the original wrapped error; never swallow it.
- RULE-COMMAND-HANDLER-10 Return a zero Result whenever `Handle` returns an error.

## Example

```go
package command

import (
	"context"
	"errors"
	"fmt"

	"project/internal/domain/product"
)

type CreateProductCommand struct {
	ID          product.ID
	Description string
	Price       float64
}

type CreateProductResult struct {
	ID product.ID
}

type CreateProductUseCase interface {
	Handle(ctx context.Context, cmd CreateProductCommand) (*CreateProductResult, error)
}

type CreateProductCommandHandler struct {
	repo product.ProductRepository
}

var ErrProductAlreadyExists = errors.New("product already exists")

func NewCreateProductCommandHandler(repo product.ProductRepository) *CreateProductCommandHandler {
	return &CreateProductCommandHandler{repo: repo}
}

func (h *CreateProductCommandHandler) Handle(ctx context.Context, cmd CreateProductCommand) (*CreateProductResult, error) {
	aggregate, err := product.NewProduct(cmd.ID, cmd.Description, cmd.Price)
	if err != nil {
		return nil, err
	}
	if err := h.repo.Add(ctx, *aggregate); err != nil {
		var alreadyExists *product.ProductAlreadyExistsError
		if errors.As(err, &alreadyExists) {
			return nil, ErrProductAlreadyExists
		}
		return nil, fmt.Errorf("save product: %w", err)
	}
	return &CreateProductResult{ID: aggregate.ID}, nil
}
```

The example is one complete handler file. It uses the real aggregate for validation, keeps
only the repository port on the struct, and returns a zero Result on every failure path.

## Anti-patterns

- A handler that validates price, status, ownership, or another business invariant itself.
- A handler field typed as a concrete PostgreSQL, Redis, or HTTP adapter.
- A `Handle` signature without `context.Context` or without `context` first.
- Saving an aggregate before its domain method succeeds.
- Returning a partially filled Result together with an error.
- Discarding a repository error and returning success.
- Importing `database/sql`, `net/http`, or a transport framework into the application layer.

## Test shape

Use one top-level handler test with one subtest per use-case branch: success, not found,
conflict, invalid input, and port failure. Every success case asserts no error, the full
Result, and the observable save through the spy. Every failure case asserts the sentinel
with `errors.Is`, a zero Result, and zero saves.

Put builders such as `aCreateProductCommand()` and `aCreateProductResult()` in
`{package}_test_fixtures_test.go`. Use hardcoded UUID constants and return values; never
derive the expected Result from the command or the actual output. The real aggregate is used
in the test and only its ports are replaced by hand-written spies or fakes.

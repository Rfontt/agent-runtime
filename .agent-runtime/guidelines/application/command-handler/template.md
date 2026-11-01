# template — command-handler

## command

```go
type {Action}{Aggregate}Command struct {
	OwnerID  string
	Currency string
	Price    float64
}
```

## handler

```go
type {Action}{Aggregate}Result struct {
	ID       string
	OwnerID  string
	Currency string
	Price    float64
}

type {Action}{Aggregate}UseCase interface {
	Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)
}

type {Action}{Aggregate}CommandHandler struct {
	products {aggregate}.{Aggregate}Repository
}

func New{Action}{Aggregate}CommandHandler(products {aggregate}.{Aggregate}Repository) *{Action}{Aggregate}CommandHandler

func (h *{Action}{Aggregate}CommandHandler) Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)
```

## errors

```go
var Err{Aggregate}AlreadyExists error

var Err{Aggregate}NotFound error

var ErrInvalid{Aggregate}ID error
```

# template — command-handler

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

# templates — test

```go
func Test{Action}{Aggregate}CommandHandler_Handle(t *testing.T)

type fake{Aggregate}Repository struct {
	items  map[uuid.UUID]*{aggregate}.{Aggregate}
	addErr error
}

func (f *fake{Aggregate}Repository) Add(ctx context.Context, aggregate *{aggregate}.{Aggregate}) error

func (f *fake{Aggregate}Repository) ByID(ctx context.Context, id {aggregate}.ID) (*{aggregate}.{Aggregate}, error)

func (f *fake{Aggregate}Repository) All(ctx context.Context) ([]*{aggregate}.{Aggregate}, error)
```

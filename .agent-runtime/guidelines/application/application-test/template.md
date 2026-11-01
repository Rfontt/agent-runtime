# template — application-test

## test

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

## fixtures

```go
const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440002"

func a{Action}{Aggregate}Command() {Action}{Aggregate}Command

func a{Aggregate}() *{aggregate}.{Aggregate}
```

## Fixtures

Keep command, result, and aggregate builders in `command_test_fixtures_test.go`. Builders
are hardcoded, have no branches, and never derive expected values from the command, the
actual Result, or a generated ID. The fake port is a test double; the aggregate is real.
A complete fixture file is `examples/fixtures.go`.

# template — application-test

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

## Fixtures

Fixtures are builders, not data: one file per package, `{slug}_test_fixtures_test.go`, holding the
constants and one builder per shape the tests need. Builders return a complete value with hardcoded
fields and contain no logic. The tests call them by name, so the failure message points at the test.

```go
const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"

func a{Name}() {Name}

func anOther{Name}() {Name}

func a{Name}ID() {Name}ID
```

A complete fixture file, with bodies, is in `examples/fixtures.go` — the example test uses exactly
these builders.

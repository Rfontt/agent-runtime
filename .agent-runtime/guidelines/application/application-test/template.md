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

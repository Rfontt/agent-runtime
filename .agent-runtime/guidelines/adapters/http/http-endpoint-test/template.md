# template — http-endpoint-test

```go
func TestMain(m *testing.M)

func Test{Name}HTTPHandler_{Action}(t *testing.T)

type fake{Action}{Name}UseCase struct {
	result command.{Action}{Name}Result
	err    error
	calls  []command.{Action}{Name}Command
}

func (f *fake{Action}{Name}UseCase) Handle(ctx context.Context, received command.{Action}{Name}Command) (*command.{Action}{Name}Result, error)

func aCreate{Name}Request() {action}{Name}Request

func aCreate{Name}Response() {action}{Name}Response

func a{Name}() {aggregate}.{Name}

func aTempBasePath(t *testing.T) string
```

`TestMain` sets Gin test mode once for the package. A test constructs the real router or
adapter with a fake use case, drives it with `httptest.NewRecorder` and `ServeHTTP`, and
asserts the status, decoded DTO, or round-tripped aggregate.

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

# template — adapter-test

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

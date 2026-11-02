# templates — test

```go
func TestMain(m *testing.M)

func Test{Name}HTTPHandler_{Action}(t *testing.T)

type fake{Action}{Name}UseCase struct {
	result *command.{Action}{Name}Result
	err    error
	calls  []command.{Action}{Name}Command
}

func (f *fake{Action}{Name}UseCase) Handle(ctx context.Context, received command.{Action}{Name}Command) (*command.{Action}{Name}Result, error)
```

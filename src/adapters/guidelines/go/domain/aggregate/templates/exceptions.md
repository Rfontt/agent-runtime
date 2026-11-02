# templates — exceptions

```go
type {Name}AlreadyExistsError struct {
	OwnerID string
}

func (e *{Name}AlreadyExistsError) Error() string

type {Name}NotFoundError struct {
	ID string
}

func (e *{Name}NotFoundError) Error() string
```

# template — aggregate

```go
type ID domain.AggregateID

type {Name} struct {
	ID ID
	{Field} {Type}
}

func New{Name}(id ID, {field} {Type}, ...) (*{Name}, error)

func (e {Name}) {Method}({argument} {Type}, ...) ({Name}, error)

func (e {Name}) validate() error

type {Name}AlreadyExistsError struct {
	ID ID
}

func (e *{Name}AlreadyExistsError) Error() string

type {Name}NotFoundError struct {
	ID ID
}

func (e *{Name}NotFoundError) Error() string
```

The struct carries the identity and only the fields needed to enforce its own invariants.
The constructor accepts an existing identity followed by the aggregate fields. Every
mutating method returns a new `{Name}` and a domain error; `validate` is the single place
that checks the constructor values and post-mutation state.

# template — aggregate

## aggregate

```go
type {Name}Status string

const (
	ACTIVE  {Name}Status = "active"
	BLOCKED {Name}Status = "blocked"
	CLOSED  {Name}Status = "closed"
)

type ID domain.AggregateID

type {Name} struct {
	ID        ID
	OwnerID   string
	Price     domain.MonetaryAmount
	Status    {Name}Status
	CreatedAt time.Time
}

func New{Name}(id ID, ownerID string, price domain.MonetaryAmount) (*{Name}, error)

func (e *{Name}) validateFields() error

func (e {Name}) CanTransact() bool

func (e {Name}) HasValue(amount domain.MonetaryAmount) bool
```

## exceptions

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

## repository-port

```go
type {Name}Repository interface {
	ByID(ctx context.Context, id ID) (*{Name}, error)
	Add(ctx context.Context, aggregate *{Name}) error
	All(ctx context.Context) ([]*{Name}, error)
}
```

## domain-event

```go
type {Name}Created struct {
	ID        uuid.UUID
	CreatedAt time.Time
	OwnerID   string
}

type {Name}Updated struct {
	ID        uuid.UUID
	CreatedAt time.Time
	Field     string
	OldValue  string
	NewValue  string
}
```

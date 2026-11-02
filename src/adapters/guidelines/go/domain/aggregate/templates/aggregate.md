# templates — aggregate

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

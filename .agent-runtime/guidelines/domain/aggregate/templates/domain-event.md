# templates — domain-event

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

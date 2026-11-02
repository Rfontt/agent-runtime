# templates — repository-port

```go
type {Name}Repository interface {
	ByID(ctx context.Context, id ID) (*{Name}, error)
	Add(ctx context.Context, aggregate *{Name}) error
	All(ctx context.Context) ([]*{Name}, error)
}
```

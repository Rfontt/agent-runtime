# Adapter Doubles

In this layer the double stands in for what is **inside** the hexagon — the use case, the
domain port, the domain service. The adapter itself is always real.

## Fake use case

```go
type fakeCreateProductUseCase struct {
	result command.CreateProductResult
	err    error
	calls  []command.CreateProductCommand
}

func (f *fakeCreateProductUseCase) Handle(_ context.Context, received command.CreateProductCommand) (command.CreateProductResult, error) {
	f.calls = append(f.calls, received)
	if f.err != nil {
		return command.CreateProductResult{}, f.err
	}
	return f.result, nil
}
```

Set `result` for the success path, set `err` for the error path, and assert `calls` when the
test cares about what reached the use case (arguments mapped from the request, exactly one
call).

## Fake repository, for adapters that call inward

```go
type fakeProductRepository struct {
	products map[product.AggregateID]product.Product
}

func (f *fakeProductRepository) Add(_ context.Context, aggregate product.Product) error {
	if f.products == nil {
		f.products = make(map[product.AggregateID]product.Product)
	}
	f.products[aggregate.ID] = aggregate
	return nil
}
```

## Remote services: use httptest, not a double

An outbound dependency over HTTP is replaced by `httptest.Server` (see
`external-client-testing.md`), never by a hand-written `http.Client` or a mocking library.
The point of a client test is that the real client serializes, sends, and parses — a double
of `http.Client` removes exactly what you want to test.

## The adapter under test is never doubled

If the test mocks the repository, it tests the mock. Real file repository → real
`t.TempDir()`. Real SQL repository → real database (or `-short` skip). Real Gin handler →
real `gin.Engine`. Only the inner ports are replaced.

## Forbidden

- `gomock`/`testify/mock` for a one-method port in this layer: a six-line struct is cheaper
  and prints better.
- Mocking the standard library.
- A fake that reimplements adapter logic (serialization, path building). If the fake needs
  the same logic, the seam is in the wrong place — report it.

## Sources

- https://go.dev/wiki/TestComments (Assert Libraries)
- https://pkg.go.dev/net/http/httptest

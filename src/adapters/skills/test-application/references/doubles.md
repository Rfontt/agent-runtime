# Test Doubles

Four kinds of double, one default, and one condition for reaching for a library.

| Double | What it does | Use when |
|---|---|---|
| dummy | satisfies an interface, returns zero values | the handler needs a port it never calls in this case |
| stub | returns a fixed value | the case is about one branch of the result |
| spy | records calls and arguments | the case asserts what the handler did to a port |
| fake | real, simplified implementation (in-memory map) | the case needs to read back what was written |
| mock | expectations declared before the call, verified after | the port contract is the whole point, or the team already uses gomock |

## Default: hand-written fakes and spies

```go
type fakeProductRepository struct {
	products map[product.ID]product.Product
}

func (f *fakeProductRepository) Add(_ context.Context, aggregate product.Product) error {
	if f.products == nil {
		f.products = make(map[product.ID]product.Product)
	}
	f.products[aggregate.ID] = aggregate
	return nil
}

func (f *fakeProductRepository) ByID(_ context.Context, id product.ID) (product.Product, error) {
	aggregate, found := f.products[id]
	if !found {
		return product.Product{}, product.ErrProductNotFound
	}
	return aggregate, nil
}
```

```go
type spyEventPublisher struct {
	published []event.DomainEvent
}

func (s *spyEventPublisher) Publish(_ context.Context, published event.DomainEvent) error {
	s.published = append(s.published, published)
	return nil
}
```

Why these are the default: they are six lines, they compile, they print well in failure
messages, and they do not need code generation or a dependency in `go.mod`.

## Opt-in: gomock

Add gomock only when the interface is wide (six or more methods) or the team already uses
it. Then:

```go
//go:generate mockgen -source=repository.go -destination=mock_repository_test.go -package=command

func TestCreateProductHandler_Handle_WithGomock(t *testing.T) {
	controller := gomock.NewController(t)
	repository := NewMockProductRepository(controller)
	repository.EXPECT().
		Add(gomock.Any(), gomock.Any()).
		Return(nil).
		Times(1)

	handler := NewCreateProductHandler(repository)

	if _, err := handler.Handle(context.Background(), aCreateProductCommand()); err != nil {
		t.Fatalf("Handle(%+v) error = %v, want nil", aCreateProductCommand(), err)
	}
}
```

- `gomock.NewController(t)` registers cleanup automatically; no `defer controller.Finish()`.
- `DoAndReturn` captures arguments, `InOrder` constrains order, `AnyTimes`/`MinTimes`/`Times`
  state the expectation. All expectations are checked when the test ends.
- A gomock test that only declares expectations and asserts nothing about the Result is
  incomplete: expectations prove interaction, not outcome.

## Opt-in: testify/mock

Only when `go.mod` already depends on testify.

```go
type mockProductRepository struct {
	mock.Mock
}

func (m *mockProductRepository) Add(ctx context.Context, aggregate product.Product) error {
	args := m.Called(ctx, aggregate)
	return args.Error(0)
}

func TestCreateProductHandler_Handle_WithTestify(t *testing.T) {
	repository := &mockProductRepository{}
	repository.On("Add", mock.Anything, mock.Anything).Return(nil).Once()

	handler := NewCreateProductHandler(repository)

	if _, err := handler.Handle(context.Background(), aCreateProductCommand()); err != nil {
		t.Fatalf("Handle(%+v) error = %v, want nil", aCreateProductCommand(), err)
	}
	repository.AssertExpectations(t)
}
```

`AssertExpectations` is mandatory — without it the mock records and verifies nothing.

## Forbidden

- Mocking the aggregate, the value objects, or the Result. They are the behaviour under
  test; replace them and the test proves nothing.
- Mocking the standard library. `http.Client` becomes an `httptest.Server`, `time.Now`
  becomes a clock port.
- Expectation-only tests: "save was called" without asserting what was saved and what was
  returned.
- A double that reimplements the production logic. If the double needs the same rules, the
  seam is in the wrong place — report it.

## Sources

- https://pkg.go.dev/go.uber.org/mock/gomock
- https://pkg.go.dev/github.com/stretchr/testify/mock
- https://go.dev/wiki/TestComments (Assert Libraries)

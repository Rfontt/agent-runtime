# adapter-test

## When to use

Use when a change adds or modifies a test for an adapter: a file or SQL repository, Gin HTTP
handler, MCP tool, message consumer, or outbound client. Trigger phrases include "test the
adapter", "test the route", "test the repository", and "test the integration".

This kind proves transport or infrastructure behavior against the real adapter. The adapter
is never doubled; only the inner use case or port on the other side is replaced.

## Where it lives

An HTTP adapter test lives at `internal/adapters/http/{slug}_http_handler_test.go` in the same
package as the handler. Payload builders live in `{adapter}_test_fixtures_test.go`; raw JSON,
golden files, and read-only seed data live under `testdata`; writable directories come from
`t.TempDir()`.

## Shape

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

## Rules

- RULE-ADAPTER-TEST-01 Place HTTP adapter tests at `internal/adapters/http/{slug}_http_handler_test.go` in the same package as the adapter.
- RULE-ADAPTER-TEST-02 Exercise the real adapter and double only the inner use case, repository, broker, clock, or remote service.
- RULE-ADAPTER-TEST-03 Never mock the adapter under test or the standard library; use `httptest.Server` for an outbound HTTP dependency.
- RULE-ADAPTER-TEST-04 Put writable paths under `t.TempDir()` and cleanup under `t.Cleanup`; never use an absolute, shared, or developer-machine path.
- RULE-ADAPTER-TEST-05 Keep raw payloads, golden files, and seed data under `testdata`, read them by a package-relative path, and never write them during a test.
- RULE-ADAPTER-TEST-06 The core persistence assertion is a round-trip through the adapter followed by a complete aggregate comparison with `cmp.Diff`.
- RULE-ADAPTER-TEST-07 For HTTP, call `gin.SetMode(gin.TestMode)` in `TestMain`, use `httptest.NewRecorder` plus `ServeHTTP`, and set `Content-Type: application/json` explicitly.
- RULE-ADAPTER-TEST-08 Decode a successful HTTP body into the response DTO and compare it with a hardcoded fixture; never deep-compare the result of `recorder.Result()`.
- RULE-ADAPTER-TEST-09 Assert each error-mapping branch by its exact status and error envelope.
- RULE-ADAPTER-TEST-10 Run adapter tests with `-race`; never use `time.Sleep`, rely on test order, or assert an absolute path.
- RULE-ADAPTER-TEST-11 Keep business logic out of the test: no `switch`, no ad-hoc loop over data, and no expected value derived from `got` or `response`.
- RULE-ADAPTER-TEST-12 Never assert SQL text or the exact bytes the adapter wrote; assert what a subsequent read through the adapter returns.
- RULE-ADAPTER-TEST-13 Every adapter test passes alone and with `-count=2`; leave no shared state behind.
- RULE-ADAPTER-TEST-14 Never modify production code to make a test pass; report the adapter or seam defect instead.

## Example

```go
package handler

import (
	"context"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"

	"project/internal/application/product/command"

	"github.com/gin-gonic/gin"
)

func TestMain(m *testing.M) {
	gin.SetMode(gin.TestMode)
	os.Exit(m.Run())
}

type fakeCreateProductUseCase struct {
	result command.CreateProductResult
	err    error
	calls  []command.CreateProductCommand
}

func (f *fakeCreateProductUseCase) Handle(_ context.Context, received command.CreateProductCommand) (*command.CreateProductResult, error) {
	f.calls = append(f.calls, received)
	if f.err != nil {
		return nil, f.err
	}
	return &f.result, nil
}

func TestProductHTTPHandler_Create(t *testing.T) {
	useCase := &fakeCreateProductUseCase{result: aCreateProductResult()}
	router := gin.New()
	router.POST("/products", NewProductHTTPHandler(useCase).Create)

	tests := []struct {
		name     string
		body     string
		wantCode int
		wantBody string
	}{
		{
			name:     "valid payload",
			body:     `{"description":"keyboard","price":49.9}`,
			wantCode: http.StatusCreated,
			wantBody: `{"id":"` + PRODUCT_ID + `"}`,
		},
		{
			name:     "malformed json",
			body:     `{"description":`,
			wantCode: http.StatusBadRequest,
			wantBody: `{"error":"invalid request body"}`,
		},
	}

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			request := httptest.NewRequest(http.MethodPost, "/products", strings.NewReader(test.body))
			request.Header.Set("Content-Type", "application/json")
			recorder := httptest.NewRecorder()

			router.ServeHTTP(recorder, request)

			if recorder.Code != test.wantCode {
				t.Errorf("POST /products with %s: status = %d, want %d", test.body, recorder.Code, test.wantCode)
			}
			if got := strings.TrimSpace(recorder.Body.String()); got != test.wantBody {
				t.Errorf("POST /products with %s: body = %s, want %s", test.body, got, test.wantBody)
			}
		})
	}
}
```

The example is one complete HTTP adapter test file. It uses the real Gin router, doubles the
inner use case, drives requests through `ServeHTTP`, and asserts the exact status and error
envelope. `PRODUCT_ID` and `aCreateProductResult` come from the package fixture file.

## Anti-patterns

- Mocking `ProductHTTPHandler` and proving only that the mock was called.
- A hand-written `http.Client` double instead of `httptest.Server` for an outbound client.
- Comparing `recorder.Result()` with `reflect.DeepEqual` or omitting the JSON content type.
- Writing a fixture into `testdata` or depending on a file left by another test.
- `time.Sleep`, a fixed port, a shared database row, or `/Users/name/...` in the test.
- Asserting SQL text or byte-for-byte file contents instead of a read-back round trip.
- Reimplementing serialization or path-building inside a fake.

## Test shape

Use one table case per request shape or error branch and compare the exact status and
envelope. For a larger payload, decode into the response DTO and compare the full struct
with a hardcoded fixture. For persistence, write through the real adapter and read back
through the real adapter before comparing the complete aggregate with `cmp.Diff`.

Request and response builders live in `{adapter}_test_fixtures_test.go`; raw payloads live
under `testdata` and are read relative to the package. Writable paths come from
`t.TempDir()`, and every fixture is hardcoded, has no branches, and never derives its
expected value from the response under test.

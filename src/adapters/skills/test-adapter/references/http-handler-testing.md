# HTTP Handler Testing (Gin)

An HTTP handler test drives the real router with `httptest` and asserts the status, the
decoded response DTO, and the error envelope. It never starts a listener and never touches
the database.

## TestMain: silence Gin

```go
package handler

import (
	"os"
	"testing"

	"github.com/gin-gonic/gin"
)

func TestMain(m *testing.M) {
	gin.SetMode(gin.TestMode)
	os.Exit(m.Run())
}
```

Without `gin.TestMode`, route registration prints debug output and the test log becomes
unreadable. Put it in `TestMain` so it applies to the whole package.

## One case per request shape

```go
func TestProductHTTPHandler_Create(t *testing.T) {
	useCase := &fakeCreateProductUseCase{}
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
			wantBody: `{"id":"550e8400-e29b-41d4-a716-446655440001"}`,
		},
		{
			name:     "malformed json",
			body:     `{"description":`,
			wantCode: http.StatusBadRequest,
			wantBody: `{"error":"invalid request body"}`,
		},
		{
			name:     "missing required field",
			body:     `{"price":49.9}`,
			wantCode: http.StatusUnprocessableEntity,
			wantBody: `{"error":"description is required"}`,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			request := httptest.NewRequest(http.MethodPost, "/products", strings.NewReader(tt.body))
			request.Header.Set("Content-Type", "application/json")
			recorder := httptest.NewRecorder()

			router.ServeHTTP(recorder, request)

			if recorder.Code != tt.wantCode {
				t.Errorf("POST /products with %s: status = %d, want %d", tt.body, recorder.Code, tt.wantCode)
			}
			if got := strings.TrimSpace(recorder.Body.String()); got != tt.wantBody {
				t.Errorf("POST /products with %s: body = %s, want %s", tt.body, got, tt.wantBody)
			}
		})
	}
}
```

`Content-Type: application/json` must be set explicitly in every case — without it Gin's
binding fails and the test passes for the wrong reason.

## Compare the decoded DTO, not the raw response

When the payload is large, decode into the response type and compare with a fixture:

```go
func TestProductHTTPHandler_Get(t *testing.T) {
	useCase := &fakeFindProductUseCase{view: aFindProductView()}
	router := gin.New()
	router.GET("/products/:id", NewProductHTTPHandler(useCase).Get)

	request := httptest.NewRequest(http.MethodGet, "/products/"+PRODUCT_ID, nil)
	recorder := httptest.NewRecorder()

	router.ServeHTTP(recorder, request)

	if recorder.Code != http.StatusOK {
		t.Fatalf("GET /products/%s: status = %d, want %d", PRODUCT_ID, recorder.Code, http.StatusOK)
	}

	var got FindProductResponse
	if err := json.Unmarshal(recorder.Body.Bytes(), &got); err != nil {
		t.Fatalf("Unmarshal(body) error = %v, want nil", err)
	}
	if diff := cmp.Diff(aFindProductResponse(), got); diff != "" {
		t.Errorf("GET /products/%s mismatch (-want +got):\n%s", PRODUCT_ID, diff)
	}
}
```

Never `reflect.DeepEqual(recorder.Result(), want)`: the `*http.Response` from
`Result()` carries fields the test does not control (headers added by the framework,
internal state) and the standard library documents that callers must not deep-compare it.

## Error mapping

One case per branch of the adapter's error handler. The envelope is the contract the
client sees, so it is asserted exactly.

```go
tests := []struct {
	name     string
	useCase  *fakeCreateProductUseCase
	wantCode int
	wantBody string
}{
	{
		name:     "not found",
		useCase:  &fakeCreateProductUseCase{err: product.ErrProductNotFound},
		wantCode: http.StatusNotFound,
		wantBody: `{"error":"product not found"}`,
	},
	{
		name:     "already exists",
		useCase:  &fakeCreateProductUseCase{err: product.ErrProductAlreadyExists},
		wantCode: http.StatusConflict,
		wantBody: `{"error":"product already exists"}`,
	},
	{
		name:     "unexpected failure",
		useCase:  &fakeCreateProductUseCase{err: errors.New("boom")},
		wantCode: http.StatusInternalServerError,
		wantBody: `{"error":"internal server error"}`,
	},
}
```

## Middleware in isolation

```go
func TestAuthMiddleware(t *testing.T) {
	gin.SetMode(gin.TestMode)
	router := gin.New()
	router.Use(AuthRequired())
	router.GET("/protected", func(c *gin.Context) {
		c.String(http.StatusOK, "ok")
	})

	t.Run("without credentials", func(t *testing.T) {
		request := httptest.NewRequest(http.MethodGet, "/protected", nil)
		recorder := httptest.NewRecorder()

		router.ServeHTTP(recorder, request)

		if recorder.Code != http.StatusUnauthorized {
			t.Errorf("GET /protected without credentials: status = %d, want %d", recorder.Code, http.StatusUnauthorized)
		}
	})

	t.Run("with a valid token", func(t *testing.T) {
		request := httptest.NewRequest(http.MethodGet, "/protected", nil)
		request.Header.Set("Authorization", "Bearer "+VALID_TOKEN)
		recorder := httptest.NewRecorder()

		router.ServeHTTP(recorder, request)

		if recorder.Code != http.StatusOK {
			t.Errorf("GET /protected with a valid token: status = %d, want %d", recorder.Code, http.StatusOK)
		}
	})
}
```

## Route table

Register the routes the test needs in the test, not by importing the application's router,
unless the test is explicitly about router wiring. When it is, one case per route:

```go
tests := []struct {
	name     string
	method   string
	path     string
	wantCode int
}{
	{name: "health", method: http.MethodGet, path: "/health", wantCode: http.StatusOK},
	{name: "unknown route", method: http.MethodGet, path: "/nope", wantCode: http.StatusNotFound},
}
```

## Rules

- `httptest.NewRecorder` + `ServeHTTP`. `httptest.NewServer` only when the test is about a
  real network round-trip (redirects across hosts, client timeouts).
- The use case is a fake. HTTP tests never touch a database or the filesystem.
- `204 No Content` cases assert an empty body, not `"null"`.
- Query parameters and path parameters are part of the input: one case per shape the
  handler branches on.
- Run with `-race`; the eval does.

## Sources

- https://pkg.go.dev/net/http/httptest
- https://gin-gonic.com/en/docs/testing/
- https://go.dev/wiki/TestComments (Compare Full Structures)

# Adapter Fixtures

Payloads on disk, request and response builders in Go, and paths that come from
`t.TempDir()`.

## Where fixtures live

| Fixture | Location | Why |
|---|---|---|
| request/response DTO builders | `{adapter}_test_fixtures_test.go` | Go values, compiled and type-checked |
| raw payloads, golden files, seed data | `testdata/` | the `go` tool ignores `testdata` when building |
| writable directories | `t.TempDir()` | unique per test, removed automatically |
| malformed input | a builder returning `[]byte` | exercises the decoder |

```go
package repository

const (
	PRODUCT_ID         = "550e8400-e29b-41d4-a716-446655440001"
	MISSING_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440099"
)

func aProduct() product.Product {
	return product.Product{
		ID:          product.AggregateID(PRODUCT_ID),
		Description: "keyboard",
		Price:       49.90,
	}
}

func aTempBasePath(t *testing.T) string {
	t.Helper()
	return t.TempDir()
}
```

`aTempBasePath` exists so tests read as one line and the helper is marked with `t.Helper()`,
which makes failure line numbers point at the caller.

## Reading testdata

```go
func aProductPayload(t *testing.T) []byte {
	t.Helper()
	payload, err := os.ReadFile("testdata/product.json")
	if err != nil {
		t.Fatalf("ReadFile(testdata/product.json) error = %v, want nil", err)
	}
	return payload
}
```

The path is relative to the package directory — never absolute, never `os.Getwd()`.

## HTTP request and response fixtures

```go
func aCreateProductRequest() createProductRequest {
	return createProductRequest{
		Description: "keyboard",
		Price:       49.90,
	}
}

func aCreateProductResponse() createProductResponse {
	return createProductResponse{
		ID:          PRODUCT_ID,
		Description: "keyboard",
		Price:       49.90,
	}
}
```

Response fixtures use snake_case JSON tags, matching the adapter's DTO — the fixture is the
contract the client sees.

## Rules

- No absolute paths (`/Users/...`, `/home/...`, `C:\...`) anywhere in a test.
- No fixture directory committed with writable content; `testdata/` is read-only input.
- Every builder is hardcoded. Expected values never derive from the response under test.
- One builder per shape; a builder that branches is a second implementation.

## Sources

- https://pkg.go.dev/cmd/go#hdr-Test_packages (testdata directory)
- https://pkg.go.dev/testing (T.TempDir, T.Helper, T.Cleanup)
- https://go.dev/wiki/TestComments (Got before Want)

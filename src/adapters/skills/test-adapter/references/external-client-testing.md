# External Client Testing

A client test points the client at an `httptest.Server` and asserts the mapping: what the
client sends, what it does with each status, and how it reports timeouts. The real network
is never touched.

## Shape

```go
package client

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestStockClient_Fetch(t *testing.T) {
	t.Run("when the remote returns stock", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path != "/stock/"+SKU {
				t.Errorf("remote received path %q, want %q", r.URL.Path, "/stock/"+SKU)
			}
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusOK)
			_, _ = w.Write([]byte(`{"sku":"` + SKU + `","quantity":7}`))
		}))
		t.Cleanup(server.Close)

		got, err := NewStockClient(server.URL).Fetch(context.Background(), SKU)

		if err != nil {
			t.Fatalf("Fetch(%q) error = %v, want nil", SKU, err)
		}
		if got.Quantity != 7 {
			t.Errorf("Fetch(%q).Quantity = %d, want %d", SKU, got.Quantity, 7)
		}
	})
}
```

`httptest.NewServer` gives a real socket the client can reach; `t.Cleanup(server.Close)`
guarantees it goes away even when the test fails.

## Status mapping

One case per status the client interprets — a table over the remote's behaviour:

```go
tests := []struct {
	name       string
	status     int
	body       string
	wantErr    error
}{
	{name: "ok", status: http.StatusOK, body: `{"sku":"` + SKU + `","quantity":7}`},
	{name: "not found", status: http.StatusNotFound, wantErr: ErrStockNotFound},
	{name: "rate limited", status: http.StatusTooManyRequests, wantErr: ErrStockUnavailable},
	{name: "server error", status: http.StatusInternalServerError, wantErr: ErrStockUnavailable},
}
```

The remote handler writes `tt.status` and `tt.body`; the assertion is `errors.Is(err, tt.wantErr)`.

## Timeouts and cancellation

```go
func TestStockClient_Fetch_Timeout(t *testing.T) {
	release := make(chan struct{})
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		<-release
	}))
	t.Cleanup(func() {
		close(release)
		server.Close()
	})

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Millisecond)
	t.Cleanup(cancel)

	_, err := NewStockClient(server.URL).Fetch(ctx, SKU)

	if !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("Fetch(%q) with a 10ms timeout: error = %v, want %v", SKU, err, context.DeadlineExceeded)
	}
}
```

The remote blocks on a channel the test closes in cleanup — no `time.Sleep`, no race.

## Rules

- Never call the real third-party API, in any test, ever. If a contract test against the
  vendor is required, it is an opt-in suite gated by an environment variable and excluded
  from CI.
- Assert the request the client built (method, path, headers, body) inside the fake remote —
  a client that sends the wrong payload and parses the answer correctly is broken.
- Map every documented status: 2xx, 4xx (each variant the client distinguishes), 5xx,
  timeout, malformed JSON.
- Never assert on the concrete `*http.Client` used; the base URL is the seam.

## Sources

- https://pkg.go.dev/net/http/httptest
- https://go.dev/wiki/TestComments (Test Error Semantics)
- https://pkg.go.dev/testing (T.Cleanup)

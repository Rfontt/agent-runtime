# Message Consumer Testing

A consumer test proves the handling of one payload, the tolerance to malformed payloads, and
idempotency on redelivery. The broker is never involved: the consumer's handler is called
directly with bytes.

## Shape

```go
package consumer

import (
	"context"
	"errors"
	"testing"
)

func TestOrderCreatedConsumer_Handle(t *testing.T) {
	tests := []struct {
		name    string
		payload []byte
		wantErr error
	}{
		{
			name:    "valid payload",
			payload: anOrderCreatedPayload(),
		},
		{
			name:    "malformed payload",
			payload: []byte(`{"orderId":`),
			wantErr: ErrMalformedPayload,
		},
		{
			name:    "unknown schema version",
			payload: anOrderCreatedPayloadWithVersion(99),
			wantErr: ErrUnsupportedSchemaVersion,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			handler := &spyOrderHandler{}
			consumer := NewOrderCreatedConsumer(handler)

			err := consumer.Handle(context.Background(), tt.payload)

			if !errors.Is(err, tt.wantErr) {
				t.Fatalf("Handle(%s) error = %v, want %v", tt.payload, err, tt.wantErr)
			}
			if tt.wantErr != nil && handler.calls != 0 {
				t.Errorf("Handle(%s) dispatched %d times on error, want %d", tt.payload, handler.calls, 0)
			}
		})
	}
}
```

## Idempotency

```go
func TestOrderCreatedConsumer_Handle_Redelivery(t *testing.T) {
	handler := &spyOrderHandler{}
	consumer := NewOrderCreatedConsumer(handler)
	payload := anOrderCreatedPayload()

	if err := consumer.Handle(context.Background(), payload); err != nil {
		t.Fatalf("Handle(%s) error = %v, want nil", payload, err)
	}
	if err := consumer.Handle(context.Background(), payload); err != nil {
		t.Fatalf("Handle(redelivered %s) error = %v, want nil", payload, err)
	}

	if handler.calls != 1 {
		t.Errorf("Handle(redelivered %s) dispatched %d times, want %d", payload, handler.calls, 1)
	}
}
```

## Payload fixtures

Payloads are bytes in `testdata/` or builders returning `[]byte`. A builder that marshals a
struct is acceptable when the struct is the contract; a raw literal is better for malformed
cases because it exercises the decoder.

```go
func anOrderCreatedPayload() []byte {
	return []byte(`{"orderId":"` + ORDER_ID + `","schemaVersion":1}`)
}
```

## Rules

- Never start a broker in a unit test. Broker semantics (retry, dead-letter) belong to an
  integration suite, not to this package.
- Malformed, unknown-version, and duplicate payloads each get a case.
- The dispatched handler is a spy; assert the call count and the decoded event it received.
- Errors returned to the broker are part of the contract: `ErrMalformedPayload` must be
  terminal (no retry), a transient failure must be distinguishable. Assert both.
- No `time.Sleep`, no polling, no goroutine the test does not join.

## Sources

- https://go.dev/wiki/TestComments (Test Error Semantics)
- https://go.dev/wiki/TableDrivenTests

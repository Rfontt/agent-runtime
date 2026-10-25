# Fuzzing

A fuzz test calls a function with generated input until it finds a panic, a bad invariant,
or a crash. It complements table tests: the table proves the cases you thought of, the fuzzer
looks for the ones you did not.

## Anatomy

```go
package product

import "testing"

func FuzzNewProductID(f *testing.F) {
	f.Add(PRODUCT_ID)
	f.Add("")
	f.Add("product-1")
	f.Add("550e8400-e29b-41d4-a716-44665544000")

	f.Fuzz(func(t *testing.T, value string) {
		got, err := NewProductID(value)
		if err != nil {
			return
		}
		if got.String() != value {
			t.Errorf("NewProductID(%q).String() = %q, want %q", value, got.String(), value)
		}
	})
}
```

- `f.Add` seeds the corpus. Without seeds the fuzzer starts from nothing.
- `f.Fuzz` receives a `*testing.T`, so all the usual assertion style applies.
- Supported input types: `string`, `[]byte`, `int`, `int8/16/32/64`, `uint*`, `float32/64`,
  `bool`. Anything else goes through `[]byte` and a decoder.
- Return early on the invalid-input branch: the fuzzer is looking for panics and broken
  invariants, not for rejected input.

## Invariants that fuzz well

| Invariant | Example |
|---|---|
| round-trip | `Parse(Format(v)) == v` |
| idempotence | `Normalize(Normalize(s)) == Normalize(s)` |
| no panic | any input, including invalid UTF-8 |
| equivalence | the optimized path agrees with the reference implementation |
| totality | the function either returns a value or an error, never both zero |

## Running

```bash
go test -run=^$ -fuzz=FuzzNewProductID -fuzztime=30s ./internal/domain/product/
```

A failing input is written to `testdata/fuzz/FuzzNewProductID/<hash>` and becomes a
permanent regression case: `go test` replays it from then on. Commit that file.

Fuzzing with coverage instrumentation is supported on amd64 and arm64 only.

## Rules

- One target per function under fuzz; name it `FuzzXxx`.
- Seed with the interesting literals you already have in the table test.
- Never fuzz I/O, the clock, or the network. Fuzz parsers, normalizers, encoders,
  validators.
- Time-box every local run; continuous fuzzing belongs to a scheduled job.
- Keep the seed corpus small and deterministic so the regular `go test` run stays fast.

## Sources

- https://pkg.go.dev/testing (Fuzzing)
- https://go.dev/doc/tutorial/fuzz
- https://go.dev/security/fuzz/

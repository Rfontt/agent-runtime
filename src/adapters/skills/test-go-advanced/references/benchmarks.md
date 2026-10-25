# Benchmarks

A benchmark answers one question: "is this implementation fast enough, and did the change
make it slower?" Everything else about benchmarks is noise.

## Modern form

```go
func BenchmarkProductJSONMarshal(b *testing.B) {
	aggregate := aProduct()

	for b.Loop() {
		_, _ = json.Marshal(aggregate)
	}
}
```

`b.Loop()` runs the body the right number of times, keeps the setup out of the measurement,
and prevents the compiler from optimizing the call away. Do not call `b.N`, `b.ResetTimer`,
or `b.StopTimer` with `b.Loop()`.

## Legacy form (Go < 1.24, or when you must control the timer)

```go
func BenchmarkProductJSONMarshal(b *testing.B) {
	aggregate := aProduct()
	b.ResetTimer()

	for range b.N {
		_, _ = json.Marshal(aggregate)
	}
}
```

New benchmarks use `b.Loop()`.

## Sub-benchmarks

```go
func BenchmarkProductJSONMarshal(b *testing.B) {
	for _, size := range []int{1, 100, 10_000} {
		b.Run(fmt.Sprintf("fields=%d", size), func(b *testing.B) {
			aggregate := aProductWithFields(size)
			for b.Loop() {
				_, _ = json.Marshal(aggregate)
			}
		})
	}
}
```

## Parallel

```go
func BenchmarkRepositoryLookupParallel(b *testing.B) {
	repository := NewProductFileRepository(b.TempDir())
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			_, _ = repository.ByID(context.Background(), product.AggregateID(PRODUCT_ID))
		}
	})
}
```

Run parallel benchmarks with `-cpu=1,2,4,8` to see how the code scales.

## Reading and comparing

```bash
go test -bench=. -benchmem -count=10 ./internal/domain/product/ > old.txt
# change the code
go test -bench=. -benchmem -count=10 ./internal/domain/product/ > new.txt
benchstat old.txt new.txt
```

- `ns/op`, `B/op`, `allocs/op` are the numbers that matter. `-benchmem` adds the last two.
- `-count=10` plus `benchstat` gives a statistically meaningful comparison; a single run is
  an anecdote.
- Never assert on absolute timings in a unit test. Timing assertions are flaky on shared CI.

## When to add one

Add a benchmark only when there is a performance question to answer: a hot path, a reported
regression, a size-dependent algorithm. A benchmark nobody reads is dead code that still
runs in CI.

## Sources

- https://pkg.go.dev/testing (Benchmarks, B.Loop)
- https://go.dev/design/14313-benchmark-format
- https://pkg.go.dev/golang.org/x/perf/cmd/benchstat

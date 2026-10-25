# Running Tests

The flags that matter, in the order you will need them.

## The daily three

```bash
go test ./...                       # everything, from the module root
go test ./internal/domain/...       # one layer
go test -run TestNewProduct ./...   # one test by name
```

## Flags worth knowing

| Flag | Effect | When |
|---|---|---|
| `-v` | print every test name and result | debugging a single package |
| `-run 'TestX/subcase'` | filter by test and subtest name | iterate on one case |
| `-count=1` | disable the result cache | after changing test-only code, in CI |
| `-race` | data race detector | adapters, anything with goroutines, CI |
| `-short` | sets `testing.Short()` | skip DB/container tests locally |
| `-shuffle=on` | randomize execution order | catch tests that depend on order |
| `-failfast` | stop at the first failure | tight local loop |
| `-timeout 60s` | fail a hanging test | CI (default is 10m) |
| `-parallel 8` | cap parallel subtests | constrained machines |
| `-cover` / `-coverprofile` | coverage | see `coverage.md` |
| `-bench` / `-benchmem` | benchmarks | see `benchmarks.md` |
| `-tags integration` | build tags | opt-in suites |
| `-json` | machine-readable stream | tooling |

## Caching

`go test` caches a package's result and prints `(cached)` when the binary, the environment,
and the files are unchanged. That is why a green run after editing only a test file can look
suspicious: it is not. Use `-count=1` when you need to force execution (CI, flaky hunt,
timing measurements).

## Recommended combinations

```bash
go vet ./... && go test -race -count=1 ./...            # CI
go test -short -count=1 ./...                           # no database available
go test -run 'TestProduct/empty' -v ./internal/domain/product/   # one case
go test -shuffle=on -count=10 ./internal/...            # order-dependence hunt
go test -coverprofile=cover.out ./... && go tool cover -html=cover.out
```

## TestMain

Use `TestMain` only for setup that must wrap the whole package: migrations, `gin.TestMode`,
container start. Anything that can be a `t.Cleanup` belongs in the test.

```go
func TestMain(m *testing.M) {
	setup()
	code := m.Run()
	teardown()
	os.Exit(code)
}
```

Never use `TestMain` to share mutable data between tests — the execution order is not a
contract.

## Rules

- Never leave `go test` in CI without `-count=1`.
- Never add `-p 1` to fix flakiness; find the shared state instead.
- Never commit a test that needs a running service without making it skip under `-short`.

## Sources

- https://pkg.go.dev/cmd/go#hdr-Test_packages
- https://pkg.go.dev/testing (Short, TestMain)
- https://pkg.go.dev/cmd/go#hdr-Testing_flags

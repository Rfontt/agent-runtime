# Coverage

Coverage tells you which lines ran. It does not tell you whether the assertions were worth
anything. Use it to find *untested surface*, not to grade a test suite.

## Collect

```bash
go test -coverprofile=cover.out ./...
go tool cover -func=cover.out
go tool cover -html=cover.out
```

Per-package summary without a profile:

```bash
go test -cover ./...
```

## Modes

| Mode | Meaning | Use |
|---|---|---|
| `set` | statement ran at least once (default) | normal reports |
| `count` | how many times it ran | hot-path analysis |
| `atomic` | `count` that is race-safe | required with `-race` |

```bash
go test -race -covermode=atomic -coverprofile=cover.out ./...
```

`-race` forces `atomic` automatically; setting it explicitly documents the intent.

## Cross-package coverage

By default a package's coverage only counts its own tests. To measure what the whole test
suite exercises:

```bash
go test -coverpkg=./internal/... -coverprofile=cover.out ./...
```

This is the number that matters for a hexagonal project: `internal/domain` is exercised by
application and adapter tests too.

## Policy

- A threshold is a warning, never a gate: failing a build on a percentage teaches people to
  write assertion-free tests.
- The eval reports coverage below the threshold (default 70%) as a warning.
- Generated code, `main`, and migration files are excluded from the number by convention —
  report the exclusion instead of hiding it.
- New code with no test at all is a review finding, not a coverage finding.

## Rules

- Never commit `cover.out`; add it to `.gitignore`.
- Never chase 100%. The last 10% is usually error handling that needs a design decision, not
  a test.
- Read the HTML report to find *branches* without a case, not to admire the green.

## Sources

- https://pkg.go.dev/cmd/go#hdr-Test_packages (-cover, -covermode, -coverpkg)
- https://pkg.go.dev/testing

# templates — fixtures

```go
const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440002"

func a{Action}{Aggregate}Command() {Action}{Aggregate}Command

func a{Aggregate}() *{aggregate}.{Aggregate}
```

Keep command, result, and aggregate builders in `command_test_fixtures_test.go`. Builders
are hardcoded, have no branches, and never derive expected values from the command, the
actual Result, or a generated ID. The fake port is a test double; the aggregate is real.
A complete fixture file is `examples/fixtures.go`.

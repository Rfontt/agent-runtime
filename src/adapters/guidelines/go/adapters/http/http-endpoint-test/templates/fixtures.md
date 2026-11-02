# templates — fixtures

```go
const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"

const OWNER_ID = "550e8400-e29b-41d4-a716-446655440002"

func a{Action}{Name}Result() *command.{Action}{Name}Result

func a{Action}{Name}Payload() string
```

Keep request payloads, result builders, and fixed UUID constants in
`{slug}_http_fixtures_test.go`. Builders are hardcoded, have no branches, and never derive
expected values from the response under test.
A complete fixture file is `examples/fixtures.go`.

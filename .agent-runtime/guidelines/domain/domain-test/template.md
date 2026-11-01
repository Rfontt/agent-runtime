# template — domain-test

## test

```go
func TestNew{Name}(t *testing.T)

func Test{Name}_CanTransact(t *testing.T)

func Test{Name}_RejectsInvalid{Field}(t *testing.T)
```

## fixtures

```go
const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"

const OTHER_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440002"

func a{Name}() {Name}

func a{Name}ID() ID
```

## Fixtures

Fixtures are builders, not data. Keep UUID constants and one builder per shape in the
fixtures role. Builders return a complete value with hardcoded fields, no branching, and no
calls to domain methods. The test calls the builders by name so failures point at the test.
A complete fixture file is `examples/fixtures.go`.

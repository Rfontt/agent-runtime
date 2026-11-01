# template — domain-test

```go
func TestNew{Name}(t *testing.T)

func Test{Name}_{Method}(t *testing.T)

func Test{Name}_AssignsIdentity(t *testing.T)

func a{Name}() {Name}

func an{State}{Name}() {Name}

const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"
```

Constructor rejection cases share one table with a `want error` column and a valid case
whose `want` is nil. Mutation tests have a dedicated function because each must inspect both
the returned value and the unchanged original. Builders return a complete value with
hardcoded fields.

## Fixtures

Fixtures are builders, not data: one file per package, `{slug}_test_fixtures_test.go`, holding the
constants and one builder per shape the tests need. Builders return a complete value with hardcoded
fields and contain no logic. The tests call them by name, so the failure message points at the test.

```go
const PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"

func a{Name}() {Name}

func anOther{Name}() {Name}

func a{Name}ID() {Name}ID
```

A complete fixture file, with bodies, is in `examples/fixtures.go` — the example test uses exactly
these builders.

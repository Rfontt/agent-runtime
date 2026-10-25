# SQL Repository Testing

A SQL repository test runs against a real database. The schema comes from the project's
migrations, the data is created per test, and the assertion is what the repository reads
back — never the SQL string it sent.

## Setup

```go
package repository

import (
	"context"
	"database/sql"
	"os"
	"testing"
)

var testDB *sql.DB

func TestMain(m *testing.M) {
	if testing.Short() {
		os.Exit(0)
	}

	database, err := sql.Open("pgx", databaseURL())
	if err != nil {
		panic(err)
	}
	if err := migrate(database); err != nil {
		panic(err)
	}
	testDB = database

	code := m.Run()

	_ = database.Close()
	os.Exit(code)
}
```

`testing.Short()` lets `go test -short ./...` skip the layer on machines without a
database. The eval runs the full package, so a missing database is a real failure there —
report it instead of adding a skip.

## Per-test isolation

Every test owns its rows. Never rely on data another test inserted.

```go
func TestProductSQLRepository_SaveThenFind(t *testing.T) {
	ctx := context.Background()
	repository := NewProductSQLRepository(testDB)
	saved := aProduct()
	t.Cleanup(func() {
		if _, err := testDB.ExecContext(ctx, "DELETE FROM products WHERE id = $1", saved.ID); err != nil {
			t.Errorf("cleanup of %v failed: %v", saved.ID, err)
		}
	})

	if err := repository.Save(ctx, saved); err != nil {
		t.Fatalf("Save(%+v) error = %v, want nil", saved, err)
	}

	got, err := repository.ByID(ctx, saved.ID)
	if err != nil {
		t.Fatalf("ByID(%v) error = %v, want nil", saved.ID, err)
	}
	if diff := cmp.Diff(saved, got); diff != "" {
		t.Errorf("ByID(%v) mismatch (-want +got):\n%s", saved.ID, diff)
	}
}
```

## Scenarios worth a table

| Case | Assertion |
|---|---|
| save then find | full aggregate, no diff |
| save twice (same ID) | the second save either updates or returns the conflict error, per contract |
| find unknown ID | `errors.Is(err, product.ErrProductNotFound)`, zero value |
| constraint violation | the domain or adapter error, not `pq.Error` leaking out |
| transaction rollback | the row is absent afterwards |
| NULL column mapping | the aggregate field gets its zero value, not a panic |

```go
func TestProductSQLRepository_ByID(t *testing.T) {
	repository := NewProductSQLRepository(testDB)
	tests := []struct {
		name string
		id   product.AggregateID
		want error
	}{
		{name: "unknown id", id: product.AggregateID(MISSING_PRODUCT_ID), want: product.ErrProductNotFound},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			_, err := repository.ByID(context.Background(), tt.id)

			if !errors.Is(err, tt.want) {
				t.Fatalf("ByID(%v) error = %v, want %v", tt.id, err, tt.want)
			}
		})
	}
}
```

## Rules

- Never assert on the generated SQL. It is an implementation detail; the read-back is the
  contract.
- Never share one database fixture across tests via `TestMain` inserts. Create per test,
  delete in `t.Cleanup`.
- Never connect to a developer's local database by default — read the DSN from an
  environment variable and fail with a clear message when it is missing.
- Use `context.WithTimeout` in the test when the repository takes a context, and cancel it
  in `t.Cleanup`.
- Keep the row count small and the assertions exact: `cmp.Diff` over the full aggregate.

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures)
- https://pkg.go.dev/testing (T.Cleanup, T.TempDir, testing.Short)
- https://pkg.go.dev/cmd/go#hdr-Test_packages (test flags)

# File Repository Testing

A file repository test writes through the adapter and reads back through the adapter. The
assertion is the round-tripped aggregate, not the bytes on disk.

## Round-trip

```go
package repository

import (
	"context"
	"testing"

	"example.com/project/internal/domain/product"

	"github.com/google/go-cmp/cmp"
)

func TestProductFileRepository_SaveThenFind(t *testing.T) {
	baseDir := t.TempDir()
	repository := NewProductFileRepository(baseDir)
	ctx := context.Background()

	saved := aProduct()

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

`t.TempDir()` gives a fresh directory per test and removes it afterwards — no cleanup code,
no shared state between tests.

## Missing file

```go
func TestProductFileRepository_ByID_NotFound(t *testing.T) {
	repository := NewProductFileRepository(t.TempDir())

	got, err := repository.ByID(context.Background(), product.AggregateID(MISSING_PRODUCT_ID))

	if !errors.Is(err, product.ErrProductNotFound) {
		t.Fatalf("ByID(%v) error = %v, want %v", MISSING_PRODUCT_ID, err, product.ErrProductNotFound)
	}
	if diff := cmp.Diff(product.Product{}, got); diff != "" {
		t.Errorf("ByID(%v) returned a value on error (-want +got):\n%s", MISSING_PRODUCT_ID, diff)
	}
}
```

## Corrupted content

Write the bad bytes yourself, then assert the adapter refuses them.

```go
func TestProductFileRepository_ByID_CorruptedFile(t *testing.T) {
	baseDir := t.TempDir()
	repository := NewProductFileRepository(baseDir)
	path := filepath.Join(baseDir, PRODUCT_ID+".json")

	if err := os.WriteFile(path, []byte("{not json"), 0o600); err != nil {
		t.Fatalf("WriteFile(%q) error = %v, want nil", path, err)
	}

	_, err := repository.ByID(context.Background(), product.AggregateID(PRODUCT_ID))

	if err == nil {
		t.Fatalf("ByID(%v) error = nil, want a decoding error", PRODUCT_ID)
	}
}
```

## Overwrite and delete

```go
func TestProductFileRepository_SaveOverwrites(t *testing.T) {
	baseDir := t.TempDir()
	repository := NewProductFileRepository(baseDir)
	ctx := context.Background()
	original := aProduct()
	updated := original.Rename("monitor")

	if err := repository.Save(ctx, original); err != nil {
		t.Fatalf("Save(%+v) error = %v, want nil", original, err)
	}
	if err := repository.Save(ctx, updated); err != nil {
		t.Fatalf("Save(%+v) error = %v, want nil", updated, err)
	}

	got, err := repository.ByID(ctx, original.ID)
	if err != nil {
		t.Fatalf("ByID(%v) error = %v, want nil", original.ID, err)
	}
	if diff := cmp.Diff(updated, got); diff != "" {
		t.Errorf("ByID(%v) after overwrite mismatch (-want +got):\n%s", original.ID, diff)
	}
}
```

## Concurrent access

Run the package with `-race` (the eval does). When the adapter promises concurrent safety,
add one case that writes from several goroutines:

```go
func TestProductFileRepository_ConcurrentSaves(t *testing.T) {
	repository := NewProductFileRepository(t.TempDir())
	ctx := context.Background()
	aggregate := aProduct()

	done := make(chan error, 2)
	for range 2 {
		go func() {
			done <- repository.Save(ctx, aggregate)
		}()
	}

	for range 2 {
		if err := <-done; err != nil {
			t.Errorf("Save(%+v) error = %v, want nil", aggregate, err)
		}
	}
}
```

## Golden files

When the format itself is the contract (a payload another service consumes), keep one
fixture in `testdata/` and compare bytes:

```go
want, err := os.ReadFile("testdata/product.json")
if err != nil {
	t.Fatalf("ReadFile(testdata/product.json) error = %v, want nil", err)
}

if diff := cmp.Diff(string(want), string(got)); diff != "" {
	t.Errorf("Marshal(%+v) mismatch (-want +got):\n%s", aProduct(), diff)
}
```

Prefer the round-trip test over the golden file: golden files break on formatting changes
that do not change behaviour.

## Sources

- https://pkg.go.dev/testing (T.TempDir, T.Cleanup)
- https://pkg.go.dev/cmd/go#hdr-Test_packages (testdata directory)
- https://go.dev/wiki/TestComments (Compare Full Structures, Print Diffs)

package http

import (
	"os"
	"path/filepath"
	"testing"
)

func TestAccount(t *testing.T) {
	path := filepath.Join(t.TempDir(), "account.json")
	t.Cleanup(func() { _ = os.Remove(path) })
	if err := os.WriteFile(path, []byte("{}"), 0o600); err != nil {
		t.Fatal(err)
	}
}


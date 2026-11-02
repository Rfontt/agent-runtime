package http

import (
	"os"
	"testing"
)

func TestAccount(t *testing.T) {
	if err := os.WriteFile("/tmp/account.json", []byte("{}"), 0o600); err != nil {
		t.Fatal(err)
	}
}


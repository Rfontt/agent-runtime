package http

import (
	"os"
	"testing"
)

func TestAccount(t *testing.T) {
	if _, err := os.ReadFile("testdata/account.json"); err != nil {
		t.Fatal(err)
	}
}


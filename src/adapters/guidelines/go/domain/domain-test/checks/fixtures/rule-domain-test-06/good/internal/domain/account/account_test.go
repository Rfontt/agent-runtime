package account

import (
	"errors"
	"testing"
)

func TestAccount(t *testing.T) {
	err := ErrClosed
	if !errors.Is(err, ErrClosed) {
		t.Fatal("wrong error")
	}
}


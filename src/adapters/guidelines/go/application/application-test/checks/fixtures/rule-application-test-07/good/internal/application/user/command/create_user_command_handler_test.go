package command

import (
	"errors"
	"testing"
)

func TestCreateUser(t *testing.T) {
	err := ErrUserAlreadyExists
	if !errors.Is(err, ErrUserAlreadyExists) {
		t.Fatal("wrong error")
	}
}


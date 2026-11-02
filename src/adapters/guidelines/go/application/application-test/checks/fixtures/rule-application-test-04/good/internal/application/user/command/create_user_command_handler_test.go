package command

import (
	"context"
	"testing"
)

func TestCreateUser(t *testing.T) {
	handler.Handle(context.Background(), CreateUserCommand{})
}


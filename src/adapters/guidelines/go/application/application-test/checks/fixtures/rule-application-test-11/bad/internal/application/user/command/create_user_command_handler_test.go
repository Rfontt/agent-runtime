package command

import "testing"

func TestCreateUser(t *testing.T) {
	result := &CreateUserResult{ID: "generated"}
	expected := CreateUserResult{ID: result.ID}
	_ = expected
}


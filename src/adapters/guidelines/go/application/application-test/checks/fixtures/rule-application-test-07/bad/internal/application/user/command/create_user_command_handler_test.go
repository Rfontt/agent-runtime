package command

import "testing"

func TestCreateUser(t *testing.T) {
	err := error(nil)
	if err.Error() != "invalid" {
		t.Fatal("wrong error")
	}
}


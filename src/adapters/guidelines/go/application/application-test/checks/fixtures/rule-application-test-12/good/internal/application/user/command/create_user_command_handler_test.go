package command

import "testing"

func TestCreateUser(t *testing.T) {
	t.Run("success", func(t *testing.T) {
		if aCreateUserCommand().Name != "Rita" {
			t.Fatal("wrong name")
		}
	})
}


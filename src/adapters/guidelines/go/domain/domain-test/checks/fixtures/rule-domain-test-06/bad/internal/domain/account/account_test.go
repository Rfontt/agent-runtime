package account

import "testing"

func TestAccount(t *testing.T) {
	err := error(nil)
	if err.Error() != "closed" {
		t.Fatal("wrong error")
	}
}


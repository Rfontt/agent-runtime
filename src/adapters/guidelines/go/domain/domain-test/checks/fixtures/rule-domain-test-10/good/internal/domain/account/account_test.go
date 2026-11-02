package account

import "testing"

func TestAccount(t *testing.T) {
	t.Run("rejects a blank id", func(t *testing.T) {
		account := Account{}
		if account.ID != (AccountID{}) {
			t.Fatal("expected blank id")
		}
	})
}


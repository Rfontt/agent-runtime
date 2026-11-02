package account

import "testing"

func TestAccount(t *testing.T) {
	account := Account{ID: AccountID{}}
	if account.ID != (AccountID{}) {
		t.Fatal("unexpected account")
	}
}


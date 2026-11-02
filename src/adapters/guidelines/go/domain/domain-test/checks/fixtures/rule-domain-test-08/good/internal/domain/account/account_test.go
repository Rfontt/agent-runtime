package account

import "testing"

func TestAccount(t *testing.T) {
	account := anAccount()
	if account.ID != ACCOUNT_ID {
		t.Fatal("unexpected account")
	}
}


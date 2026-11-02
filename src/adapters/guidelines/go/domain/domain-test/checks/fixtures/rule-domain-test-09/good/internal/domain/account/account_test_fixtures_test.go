package account

const ACCOUNT_UUID = "550e8400-e29b-41d4-a716-446655440001"

var ACCOUNT_ID = AccountID{}

func anAccount() Account {
	return Account{ID: ACCOUNT_ID}
}


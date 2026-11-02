package account

type AccountID domain.AggregateID

type Account struct {
	ID AccountID
}

func (account Account) IsOpen() bool {
	return account.ID != AccountID{}
}


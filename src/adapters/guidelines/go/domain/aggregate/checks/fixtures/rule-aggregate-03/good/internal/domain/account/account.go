package account

type AccountID domain.AggregateID

type Account struct {
	ID AccountID
}

func NewAccount(id AccountID) (*Account, error) {
	return &Account{ID: id}, nil
}


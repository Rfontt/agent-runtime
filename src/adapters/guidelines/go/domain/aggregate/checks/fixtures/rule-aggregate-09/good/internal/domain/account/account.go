package account

type AccountID domain.AggregateID

type Account struct {
	ID     AccountID
	Status string
}

func (account Account) IsOpen() bool {
	return account.Status == "open"
}

func (account *Account) Close() {
	account.Status = "closed"
}


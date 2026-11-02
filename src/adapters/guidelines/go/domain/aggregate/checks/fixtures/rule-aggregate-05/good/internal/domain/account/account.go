package account

type AccountID domain.AggregateID

type Account struct {
	ID     AccountID
	Status string
}

func (account *Account) Close() {
	account.Status = "closed"
}


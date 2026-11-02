package account

type AccountID domain.AggregateID

type Account struct {
	ID     AccountID
	Status string
}

func (account *Account) SetStatus(status string) {
	account.Status = status
}


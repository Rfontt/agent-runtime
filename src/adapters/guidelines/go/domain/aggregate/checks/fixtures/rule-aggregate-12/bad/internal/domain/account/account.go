package account

type AccountID domain.AggregateID

type Account struct {
	ID AccountID
}

type AccountCreated struct {
	ID AccountID
}


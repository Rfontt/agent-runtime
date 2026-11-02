package account

type AccountID domain.AggregateID

type Account struct {
	ID AccountID
}

type AccountError struct {
	Field string
}

func (error *AccountError) Error() string {
	return error.Field
}


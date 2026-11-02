package account

type AccountID domain.AggregateID

type Account struct {
	ID AccountID
}

type AccountClosedError struct{}
type AccountBlockedError struct{}

func (error *AccountClosedError) Error() string { return "closed" }
func (error *AccountBlockedError) Error() string { return "blocked" }


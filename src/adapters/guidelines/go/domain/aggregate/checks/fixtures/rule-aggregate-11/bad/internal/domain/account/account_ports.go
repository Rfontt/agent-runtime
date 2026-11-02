package account

type AccountRepository interface {
	ByID(id AccountID) (*Account, error)
}


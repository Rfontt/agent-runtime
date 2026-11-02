package account

import "github.com/google/uuid"

type AccountID domain.AggregateID

type Account struct {
	ID AccountID
}

func NewAccount(id uuid.UUID) (*Account, error) {
	return &Account{}, nil
}


package account

import "context"

type AccountRepository interface {
	ByID(ctx context.Context, id AccountID) (*Account, error)
}


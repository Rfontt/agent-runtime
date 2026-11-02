package command

import "context"

type Account struct{}

type AccountRepository interface {
	Add(ctx context.Context, account *Account) error
}

type CreateUserCommandHandler struct {
	accounts AccountRepository
}

func (handler *CreateUserCommandHandler) Handle(ctx context.Context, cmd CreateUserCommand) (*CreateUserResult, error) {
	handler.accounts.Add(ctx, &Account{})
	return nil, nil
}


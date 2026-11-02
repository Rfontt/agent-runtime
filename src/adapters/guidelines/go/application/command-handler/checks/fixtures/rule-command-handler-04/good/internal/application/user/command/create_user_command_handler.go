package command

import "context"

type CreateUserCommand struct{}

type CreateUserResult struct{}

type CreateUserUseCase interface {
	Handle(ctx context.Context, cmd CreateUserCommand) (*CreateUserResult, error)
}


package command

import "context"

type CreateUserUseCase interface {
	Handle(ctx context.Context, cmd CreateUserCommand) (*CreateUserResult, error)
}

type CreateUserResult struct {
	ID string
}

type CreateUserCommandHandler struct{}

func NewCreateUserCommandHandler() *CreateUserCommandHandler {
	return &CreateUserCommandHandler{}
}

func (handler *CreateUserCommandHandler) Handle(ctx context.Context, cmd CreateUserCommand) (*CreateUserResult, error) {
	return &CreateUserResult{}, nil
}


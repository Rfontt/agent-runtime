package command

type CreateUserCommandHandler struct{}

func NewCreateUserCommandHandler() *CreateUserCommandHandler {
	return &CreateUserCommandHandler{}
}

func newUnsafeHandler() *CreateUserCommandHandler {
	return &CreateUserCommandHandler{}
}


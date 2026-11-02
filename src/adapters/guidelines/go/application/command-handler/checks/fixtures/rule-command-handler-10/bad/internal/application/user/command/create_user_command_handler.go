package command

type CreateUserResult struct{}

type CreateUserCommandHandler struct{}

func (handler *CreateUserCommandHandler) Handle() (*CreateUserResult, error) {
	result := &CreateUserResult{}
	err := error(nil)
	return result, err
}


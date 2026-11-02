package command

type CreateUserResult struct{}

type CreateUserCommandHandler struct{}

func (handler *CreateUserCommandHandler) Handle() (*CreateUserResult, error) {
	err := error(nil)
	if err != nil {
		return nil, err
	}
	return &CreateUserResult{}, nil
}


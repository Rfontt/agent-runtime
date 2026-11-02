package command

type AccountRepository interface {
	Add()
}

type CreateUserCommandHandler struct {
	accounts AccountRepository
}


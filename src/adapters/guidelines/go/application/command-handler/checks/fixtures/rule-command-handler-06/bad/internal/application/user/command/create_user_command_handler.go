package command

type memoryAccounts struct{}

type CreateUserCommandHandler struct {
	accounts *memoryAccounts
}


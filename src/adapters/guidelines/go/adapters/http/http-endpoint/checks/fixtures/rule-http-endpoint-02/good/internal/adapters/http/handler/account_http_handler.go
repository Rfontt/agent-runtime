package handler

type CreateAccountUseCase interface {
	Handle()
}

type AccountHTTPHandler struct {
	createAccount CreateAccountUseCase
}

func NewAccountHTTPHandler(createAccount CreateAccountUseCase) *AccountHTTPHandler {
	return &AccountHTTPHandler{createAccount: createAccount}
}


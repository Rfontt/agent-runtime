package handler

type CreateAccountUseCase interface {
	Handle()
}

type AccountHTTPHandler struct {
	createAccount CreateAccountUseCase
}


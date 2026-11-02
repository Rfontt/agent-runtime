package handler

type memoryRepository struct{}

type AccountHTTPHandler struct {
	accounts *memoryRepository
}


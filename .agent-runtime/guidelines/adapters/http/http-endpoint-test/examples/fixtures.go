package http

import "project/internal/application/product/command"

const (
	PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"
	OWNER_ID   = "550e8400-e29b-41d4-a716-446655440002"
)

func aCreateProductResult() *command.CreateProductResult {
	return &command.CreateProductResult{
		ID:       PRODUCT_ID,
		OwnerID:  OWNER_ID,
		Currency: "BRL",
		Price:    100,
	}
}

func aCreateProductPayload() string {
	return `{"owner_id":"` + OWNER_ID + `","currency":"BRL","price":100}`
}

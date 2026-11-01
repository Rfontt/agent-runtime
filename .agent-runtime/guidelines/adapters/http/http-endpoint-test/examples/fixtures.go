package handler

import "project/internal/application/product/command"

const (
	PRODUCT_ID         = "550e8400-e29b-41d4-a716-446655440001"
	MISSING_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440099"
)

func aCreateProductResult() command.CreateProductResult {
	return command.CreateProductResult{
		ID: PRODUCT_ID,
	}
}

func aCreateProductCommand() command.CreateProductCommand {
	return command.CreateProductCommand{
		Description: "keyboard",
		Price:       49.90,
	}
}

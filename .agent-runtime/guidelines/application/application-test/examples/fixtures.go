package command

import "project/internal/domain/product"

const (
	PRODUCT_ID       = "550e8400-e29b-41d4-a716-446655440001"
	OTHER_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440002"
)

func aCreateProductCommand() CreateProductCommand {
	return CreateProductCommand{
		Description: "keyboard",
		Price:       49.90,
	}
}

func aCreateProductResult() CreateProductResult {
	return CreateProductResult{
		ID: PRODUCT_ID,
	}
}

func aProduct() product.Product {
	return product.Product{
		ID:          product.AggregateID(PRODUCT_ID),
		Description: "keyboard",
		Price:       49.90,
	}
}

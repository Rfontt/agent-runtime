package command

import (
	"time"

	"project/internal/domain"
	"project/internal/domain/product"

	"github.com/google/uuid"
)

const (
	PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440001"
	OWNER_ID   = "550e8400-e29b-41d4-a716-446655440002"
)

func aCreateProductCommand() CreateProductCommand {
	return CreateProductCommand{
		OwnerID:  OWNER_ID,
		Currency: "BRL",
		Price:    100,
	}
}

func aProduct() *product.Product {
	return &product.Product{
		ID:        product.ID(uuid.MustParse(PRODUCT_ID)),
		OwnerID:   OWNER_ID,
		Price:     domain.MonetaryAmount{Currency: "BRL", Value: 100},
		Status:    product.ACTIVE,
		CreatedAt: time.Date(2026, time.January, 1, 0, 0, 0, 0, time.UTC),
	}
}

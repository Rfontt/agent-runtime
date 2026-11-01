package product

import (
	"time"

	"project/internal/domain"

	"github.com/google/uuid"
)

const (
	PRODUCT_ID       = "550e8400-e29b-41d4-a716-446655440001"
	OTHER_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440002"
)

func aProductID() ID {
	return ID(uuid.MustParse(PRODUCT_ID))
}

func aProduct() Product {
	return Product{
		ID:        aProductID(),
		OwnerID:   "owner-1",
		Price:     domain.MonetaryAmount{Currency: "BRL", Value: 100},
		Status:    ACTIVE,
		CreatedAt: time.Date(2026, time.January, 1, 0, 0, 0, 0, time.UTC),
	}
}

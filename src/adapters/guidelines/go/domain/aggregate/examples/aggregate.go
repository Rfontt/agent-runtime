package product

import (
	"strings"
	"time"

	"project/internal/domain"
)

type ProductStatus string

const (
	ACTIVE  ProductStatus = "active"
	BLOCKED ProductStatus = "blocked"
	CLOSED  ProductStatus = "closed"
)

type ID domain.AggregateID

type Product struct {
	ID        ID
	OwnerID   string
	Price     domain.MonetaryAmount
	Status    ProductStatus
	CreatedAt time.Time
}

func NewProduct(id ID, ownerID string, price domain.MonetaryAmount) (*Product, error) {
	product := &Product{
		ID:        id,
		OwnerID:   ownerID,
		Price:     price,
		Status:    ACTIVE,
		CreatedAt: time.Now(),
	}
	if err := product.validateFields(); err != nil {
		return nil, err
	}
	return product, nil
}

func (p *Product) validateFields() error {
	currency := strings.TrimSpace(p.Price.Currency)
	if currency == "" {
		return &domain.ConstraintValidationError{Field: "currency"}
	}
	if p.Price.Value < 0 {
		return &domain.ConstraintValidationError{Field: "price"}
	}
	p.Price = domain.MonetaryAmount{Currency: currency, Value: p.Price.Value}
	return nil
}

func (p Product) CanTransact() bool {
	return p.Status == ACTIVE
}

func (p Product) HasValue(amount domain.MonetaryAmount) bool {
	return p.Price.Value >= amount.Value
}

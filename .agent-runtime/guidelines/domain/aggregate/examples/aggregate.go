package product

import (
	"errors"
	"fmt"

	"project/internal/domain"
)

type ID domain.AggregateID

var (
	ErrEmptyDescription = errors.New("description is required")
	ErrNegativePrice    = errors.New("price must not be negative")
)

type Product struct {
	ID          ID
	Description string
	Price       float64
}

func NewProduct(id ID, description string, price float64) (*Product, error) {
	product := Product{ID: id, Description: description, Price: price}
	if err := product.validate(); err != nil {
		return nil, err
	}
	return &product, nil
}

func (p Product) Rename(description string) (Product, error) {
	renamed := p
	renamed.Description = description
	if err := renamed.validate(); err != nil {
		return p, err
	}
	return renamed, nil
}

func (p Product) validate() error {
	if p.Description == "" {
		return ErrEmptyDescription
	}
	if p.Price < 0 {
		return ErrNegativePrice
	}
	return nil
}

type ProductAlreadyExistsError struct {
	ID ID
}

func (e *ProductAlreadyExistsError) Error() string {
	return fmt.Sprintf("product %s already exists", e.ID)
}

package command

import (
	"context"
	"errors"
	"fmt"

	"project/internal/domain"
	"project/internal/domain/product"

	"github.com/google/uuid"
)

type CreateProductResult struct {
	ID       string
	OwnerID  string
	Currency string
	Price    float64
}

type CreateProductUseCase interface {
	Handle(ctx context.Context, cmd CreateProductCommand) (*CreateProductResult, error)
}

type CreateProductCommandHandler struct {
	products product.ProductRepository
}

func NewCreateProductCommandHandler(products product.ProductRepository) *CreateProductCommandHandler {
	return &CreateProductCommandHandler{products: products}
}

func (h *CreateProductCommandHandler) Handle(ctx context.Context, cmd CreateProductCommand) (*CreateProductResult, error) {
	ownerID, err := uuid.Parse(cmd.OwnerID)
	if err != nil {
		return nil, fmt.Errorf("%w: %v", ErrInvalidOwnerID, err)
	}

	id := uuid.New()
	aggregate, err := product.NewProduct(
		product.ID(id),
		ownerID.String(),
		domain.MonetaryAmount{Currency: cmd.Currency, Value: cmd.Price},
	)
	if err != nil {
		return nil, err
	}
	if err := h.products.Add(ctx, aggregate); err != nil {
		var alreadyExists *product.ProductAlreadyExistsError
		var ownerNotFound *product.ProductNotFoundError
		switch {
		case errors.As(err, &alreadyExists):
			return nil, fmt.Errorf("%w: %v", ErrProductAlreadyExists, alreadyExists)
		case errors.As(err, &ownerNotFound):
			return nil, fmt.Errorf("%w: %v", ErrOwnerNotFound, ownerNotFound)
		default:
			return nil, fmt.Errorf("failed to persist product: %w", err)
		}
	}

	return &CreateProductResult{
		ID:       id.String(),
		OwnerID:  ownerID.String(),
		Currency: aggregate.Price.Currency,
		Price:    cmd.Price,
	}, nil
}

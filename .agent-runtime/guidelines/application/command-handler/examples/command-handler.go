package command

import (
	"context"
	"errors"
	"fmt"

	"project/internal/domain/product"
)

type CreateProductCommand struct {
	ID          product.ID
	Description string
	Price       float64
}

type CreateProductResult struct {
	ID product.ID
}

type CreateProductUseCase interface {
	Handle(ctx context.Context, cmd CreateProductCommand) (*CreateProductResult, error)
}

type CreateProductCommandHandler struct {
	repo product.ProductRepository
}

var ErrProductAlreadyExists = errors.New("product already exists")

func NewCreateProductCommandHandler(repo product.ProductRepository) *CreateProductCommandHandler {
	return &CreateProductCommandHandler{repo: repo}
}

func (h *CreateProductCommandHandler) Handle(ctx context.Context, cmd CreateProductCommand) (*CreateProductResult, error) {
	aggregate, err := product.NewProduct(cmd.ID, cmd.Description, cmd.Price)
	if err != nil {
		return nil, err
	}
	if err := h.repo.Add(ctx, *aggregate); err != nil {
		var alreadyExists *product.ProductAlreadyExistsError
		if errors.As(err, &alreadyExists) {
			return nil, ErrProductAlreadyExists
		}
		return nil, fmt.Errorf("save product: %w", err)
	}
	return &CreateProductResult{ID: aggregate.ID}, nil
}

package command

import (
	"context"
	"errors"
	"testing"

	"project/internal/domain/product"

	"github.com/google/uuid"
)

type fakeProductRepository struct {
	products map[uuid.UUID]*product.Product
	addErr   error
}

func newFakeProductRepository() *fakeProductRepository {
	return &fakeProductRepository{products: make(map[uuid.UUID]*product.Product)}
}

func (f *fakeProductRepository) Add(_ context.Context, aggregate *product.Product) error {
	if f.addErr != nil {
		return f.addErr
	}
	f.products[uuid.UUID(aggregate.ID)] = aggregate
	return nil
}

func (f *fakeProductRepository) ByID(_ context.Context, id product.ID) (*product.Product, error) {
	return f.products[uuid.UUID(id)], nil
}

func (f *fakeProductRepository) All(_ context.Context) ([]*product.Product, error) {
	products := make([]*product.Product, 0, len(f.products))
	for _, aggregate := range f.products {
		products = append(products, aggregate)
	}
	return products, nil
}

func TestCreateProductCommandHandler_Handle(t *testing.T) {
	t.Run("when the product is valid", func(t *testing.T) {
		repository := newFakeProductRepository()
		handler := NewCreateProductCommandHandler(repository)

		got, err := handler.Handle(context.Background(), aCreateProductCommand())

		if err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", aCreateProductCommand(), err)
		}
		if got.ID == "" {
			t.Error("Handle(...).ID = empty, want a generated id")
		}
		if got.OwnerID != OWNER_ID {
			t.Errorf("Handle(...).OwnerID = %q, want %q", got.OwnerID, OWNER_ID)
		}
		if got.Currency != "BRL" || got.Price != 100 {
			t.Errorf("Handle(...) = %+v, want Currency BRL and Price 100", got)
		}
		if len(repository.products) != 1 {
			t.Errorf("Handle(...) saved %d products, want 1", len(repository.products))
		}
	})

	t.Run("when the owner id is invalid", func(t *testing.T) {
		repository := newFakeProductRepository()
		handler := NewCreateProductCommandHandler(repository)
		command := aCreateProductCommand()
		command.OwnerID = "not-a-uuid"

		got, err := handler.Handle(context.Background(), command)

		if !errors.Is(err, ErrInvalidOwnerID) {
			t.Fatalf("Handle(%+v) error = %v, want %v", command, err, ErrInvalidOwnerID)
		}
		if got != nil {
			t.Errorf("Handle(%+v) = %+v, want nil", command, got)
		}
		if len(repository.products) != 0 {
			t.Errorf("Handle(%+v) saved %d products, want 0", command, len(repository.products))
		}
	})
}

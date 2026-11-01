package command

import (
	"context"
	"errors"
	"testing"

	"project/internal/domain/product"
)

type spyProductRepository struct {
	saved   []product.Product
	findErr error
	saveErr error
	lookups int
}

func (s *spyProductRepository) Add(_ context.Context, aggregate product.Product) error {
	if s.saveErr != nil {
		return s.saveErr
	}
	s.saved = append(s.saved, aggregate)
	return nil
}

func (s *spyProductRepository) ByID(_ context.Context, id product.ID) (product.Product, error) {
	s.lookups++
	if s.findErr != nil {
		return product.Product{}, s.findErr
	}
	return aProduct(), nil
}

func (s *spyProductRepository) savedCount() int {
	return len(s.saved)
}

func TestCreateProductHandler_Handle(t *testing.T) {
	t.Run("when the product does not exist", func(t *testing.T) {
		repository := &spyProductRepository{}
		handler := NewCreateProductCommandHandler(repository)

		got, err := handler.Handle(context.Background(), aCreateProductCommand())

		if err != nil {
			t.Fatalf("Handle(%+v) error = %v, want nil", aCreateProductCommand(), err)
		}
		want := aCreateProductResult()
		if got == nil || *got != want {
			t.Errorf("Handle(%+v) = %+v, want %+v", aCreateProductCommand(), got, want)
		}
		if repository.savedCount() != 1 {
			t.Errorf("Handle(%+v) saved %d products, want %d", aCreateProductCommand(), repository.savedCount(), 1)
		}
	})

	t.Run("when saving fails", func(t *testing.T) {
		repository := &spyProductRepository{saveErr: errors.New("boom")}
		handler := NewCreateProductCommandHandler(repository)

		got, err := handler.Handle(context.Background(), aCreateProductCommand())

		if err == nil {
			t.Fatalf("Handle(%+v) error = nil, want a wrapped save error", aCreateProductCommand())
		}
		if got != nil {
			t.Errorf("Handle(%+v) = %+v, want nil result", aCreateProductCommand(), got)
		}
	})
}

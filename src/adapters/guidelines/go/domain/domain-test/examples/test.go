package product

import (
	"errors"
	"testing"

	"project/internal/domain"
)

func TestNewProduct(t *testing.T) {
	tests := []struct {
		name      string
		price     domain.MonetaryAmount
		wantField string
	}{
		{name: "valid product", price: domain.MonetaryAmount{Currency: "BRL", Value: 100}},
		{name: "empty currency", price: domain.MonetaryAmount{Currency: "", Value: 100}, wantField: "currency"},
		{name: "negative price", price: domain.MonetaryAmount{Currency: "BRL", Value: -1}, wantField: "price"},
	}

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			got, err := NewProduct(aProductID(), "owner-1", test.price)

			if test.wantField != "" {
				var invalid *domain.ConstraintValidationError
				if !errors.As(err, &invalid) {
					t.Fatalf("NewProduct(%+v) error = %v, want ConstraintValidationError", test.price, err)
				}
				if invalid.Field != test.wantField {
					t.Errorf("NewProduct(%+v) field = %q, want %q", test.price, invalid.Field, test.wantField)
				}
				return
			}
			if err != nil {
				t.Fatalf("NewProduct(%+v) error = %v, want nil", test.price, err)
			}
			if got.ID != aProductID() {
				t.Errorf("NewProduct(%+v).ID = %v, want %v", test.price, got.ID, aProductID())
			}
			if got.Status != ACTIVE {
				t.Errorf("NewProduct(%+v).Status = %q, want %q", test.price, got.Status, ACTIVE)
			}
		})
	}
}

func TestProduct_CanTransact(t *testing.T) {
	product := aProduct()

	if !product.CanTransact() {
		t.Errorf("CanTransact() = false, want true")
	}
}

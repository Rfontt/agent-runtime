package product

import (
	"errors"
	"testing"
)

func TestNewProduct(t *testing.T) {
	validID := AggregateID(PRODUCT_ID)
	tests := []struct {
		name        string
		id          AggregateID
		description string
		price       float64
		want        error
	}{
		{name: "valid fields", id: validID, description: "keyboard", price: 49.90},
		{name: "empty description", id: validID, description: "", price: 49.90, want: ErrEmptyDescription},
		{name: "negative price", id: validID, description: "keyboard", price: -0.01, want: ErrNegativePrice},
	}

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			got, err := NewProduct(test.id, test.description, test.price)

			if !errors.Is(err, test.want) {
				t.Fatalf("NewProduct(%q, %q, %v) error = %v, want %v", test.id, test.description, test.price, err, test.want)
			}
			if test.want != nil {
				return
			}
			if got.ID != test.id {
				t.Errorf("NewProduct(...).ID = %v, want %v", got.ID, test.id)
			}
			if got.Description != "keyboard" {
				t.Errorf("NewProduct(...).Description = %q, want %q", got.Description, "keyboard")
			}
		})
	}
}

func TestProduct_Rename(t *testing.T) {
	original := aProduct()

	renamed, err := original.Rename("monitor")

	if err != nil {
		t.Fatalf("Rename(%q) error = %v, want nil", "monitor", err)
	}

	if renamed.Description != "monitor" {
		t.Errorf("Rename(%q).Description = %q, want %q", "monitor", renamed.Description, "monitor")
	}
	if original.Description != "keyboard" {
		t.Errorf("Rename(%q) mutated the receiver: Description = %q, want %q", "monitor", original.Description, "keyboard")
	}
}

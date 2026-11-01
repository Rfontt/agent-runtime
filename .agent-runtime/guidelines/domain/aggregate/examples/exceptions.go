package product

import "fmt"

type ProductAlreadyExistsError struct {
	OwnerID string
}

func (e *ProductAlreadyExistsError) Error() string {
	return fmt.Sprintf("a product already exists for owner %s", e.OwnerID)
}

type ProductNotFoundError struct {
	ID string
}

func (e *ProductNotFoundError) Error() string {
	return fmt.Sprintf("product %s not found", e.ID)
}

package product

import "context"

type ProductRepository interface {
	ByID(ctx context.Context, id ID) (*Product, error)
	Add(ctx context.Context, product *Product) error
	All(ctx context.Context) ([]*Product, error)
}

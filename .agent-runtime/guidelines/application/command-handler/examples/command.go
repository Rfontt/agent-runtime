package command

type CreateProductCommand struct {
	OwnerID  string
	Currency string
	Price    float64
}

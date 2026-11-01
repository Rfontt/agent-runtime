package request

type CreateProductRequest struct {
	OwnerID  string  `json:"owner_id" binding:"required"`
	Currency string  `json:"currency" binding:"required"`
	Price    float64 `json:"price"`
}

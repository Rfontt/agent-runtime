package response

import "project/internal/application/product/command"

type CreateProductResponse struct {
	ID       string  `json:"id"`
	OwnerID  string  `json:"owner_id"`
	Currency string  `json:"currency"`
	Price    float64 `json:"price"`
}

func NewCreateProductResponse(result *command.CreateProductResult) CreateProductResponse {
	return CreateProductResponse{
		ID:       result.ID,
		OwnerID:  result.OwnerID,
		Currency: result.Currency,
		Price:    result.Price,
	}
}

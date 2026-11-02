package request

type CreateAccountRequest struct {
	OwnerID string `json:"owner_id" binding:"required"`
}


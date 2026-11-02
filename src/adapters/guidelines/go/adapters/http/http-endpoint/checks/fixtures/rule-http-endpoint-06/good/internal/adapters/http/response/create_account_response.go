package response

type CreateAccountResponse struct {
	OwnerID string `json:"owner_id"`
}

func NewCreateAccountResponse() CreateAccountResponse {
	return CreateAccountResponse{}
}


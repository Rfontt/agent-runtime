package handler

import (
	"net/http"

	"project/internal/adapters/http/request"
	"project/internal/adapters/http/response"
	"project/internal/application/product/command"

	"github.com/gin-gonic/gin"
)

type ProductHTTPHandler struct {
	createProduct command.CreateProductUseCase
}

func NewProductHTTPHandler(createProduct command.CreateProductUseCase) *ProductHTTPHandler {
	return &ProductHTTPHandler{createProduct: createProduct}
}

func (h *ProductHTTPHandler) Create(ctx *gin.Context) {
	var req request.CreateProductRequest
	if err := ctx.ShouldBindJSON(&req); err != nil {
		ctx.JSON(http.StatusBadRequest, gin.H{"error": "invalid request body"})
		return
	}

	result, err := h.createProduct.Handle(ctx.Request.Context(), command.CreateProductCommand{
		OwnerID:  req.OwnerID,
		Currency: req.Currency,
		Price:    req.Price,
	})
	if err != nil {
		writeError(ctx, err)
		return
	}

	ctx.JSON(http.StatusCreated, response.NewCreateProductResponse(result))
}

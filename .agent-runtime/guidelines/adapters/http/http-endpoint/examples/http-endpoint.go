package handler

import (
	"errors"
	"net/http"

	"project/internal/application/product/command"
	"project/internal/domain"

	"github.com/gin-gonic/gin"
)

type CreateProductRequest struct {
	Description string  `json:"description" binding:"required"`
	Price       float64 `json:"price" binding:"required"`
}

type CreateProductResponse struct {
	ID string `json:"id"`
}

func NewCreateProductResponse(result *command.CreateProductResult) CreateProductResponse {
	return CreateProductResponse{ID: string(result.ID)}
}

type ProductHTTPHandler struct {
	createProduct command.CreateProductUseCase
}

func NewProductHTTPHandler(createProduct command.CreateProductUseCase) *ProductHTTPHandler {
	return &ProductHTTPHandler{createProduct: createProduct}
}

func (h *ProductHTTPHandler) Create(ctx *gin.Context) {
	var request CreateProductRequest
	if err := ctx.ShouldBindJSON(&request); err != nil {
		ctx.JSON(http.StatusBadRequest, gin.H{"error": "invalid request body"})
		return
	}

	result, err := h.createProduct.Handle(ctx.Request.Context(), command.CreateProductCommand{
		Description: request.Description,
		Price:       request.Price,
	})
	if err != nil {
		writeError(ctx, err)
		return
	}

	ctx.JSON(http.StatusCreated, NewCreateProductResponse(result))
}

func RegisterProductRoutes(router *gin.Engine, handler *ProductHTTPHandler) {
	router.POST("/products", handler.Create)
}

func writeError(ctx *gin.Context, err error) {
	status, message := mapError(err)
	ctx.JSON(status, gin.H{"error": message})
}

func mapError(err error) (int, string) {
	var validationError *domain.ConstraintValidationError
	if errors.As(err, &validationError) {
		return http.StatusBadRequest, err.Error()
	}
	return http.StatusInternalServerError, "internal server error"
}

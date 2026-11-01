package http

import (
	"project/internal/adapters/http/handler"
	"project/internal/application/product/command"

	"github.com/gin-gonic/gin"
)

func NewRouter(createProduct command.CreateProductUseCase) *gin.Engine {
	router := gin.Default()

	productHandler := handler.NewProductHTTPHandler(createProduct)
	router.POST("/products", productHandler.Create)

	return router
}

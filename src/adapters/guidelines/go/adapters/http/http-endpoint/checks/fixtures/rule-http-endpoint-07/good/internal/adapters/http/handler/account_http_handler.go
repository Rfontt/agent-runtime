package handler

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func (handler *AccountHTTPHandler) Create(ctx *gin.Context) {
	var request CreateAccountRequest
	if err := ctx.ShouldBindJSON(&request); err != nil {
		ctx.JSON(http.StatusBadRequest, gin.H{"error": "invalid request body"})
		return
	}
	handler.createAccount.Handle(ctx.Request.Context(), request)
}


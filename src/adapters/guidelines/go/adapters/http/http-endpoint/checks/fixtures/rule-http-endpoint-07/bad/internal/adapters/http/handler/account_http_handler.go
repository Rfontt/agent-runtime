package handler

import "github.com/gin-gonic/gin"

func (handler *AccountHTTPHandler) Create(ctx *gin.Context) {
	var request CreateAccountRequest
	if err := ctx.ShouldBindJSON(&request); err != nil {
		ctx.JSON(500, gin.H{"error": "bad request"})
	}
	handler.createAccount.Handle(context.Background(), request)
}


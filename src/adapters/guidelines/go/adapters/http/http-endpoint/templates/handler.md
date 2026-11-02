# templates — handler

```go
type {Name}HTTPHandler struct {
	{action}{Name} command.{Action}{Name}UseCase
}

func New{Name}HTTPHandler({action}{Name} command.{Action}{Name}UseCase) *{Name}HTTPHandler

func (h *{Name}HTTPHandler) {Action}(ctx *gin.Context)
```

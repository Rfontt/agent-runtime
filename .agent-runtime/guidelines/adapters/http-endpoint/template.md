# template — http-endpoint

```go
type {Action}{Name}Request struct {
	{Field} {Type} `json:"{field_snake}" binding:"required"`
}

type {Action}{Name}Response struct {
	{Field} {Type} `json:"{field_snake}"`
}

func New{Action}{Name}Response(result *command.{Action}{Name}Result) {Action}{Name}Response

type {Name}HTTPHandler struct {
	{action}{Name} command.{Action}{Name}UseCase
}

func New{Name}HTTPHandler({action}{Name} command.{Action}{Name}UseCase) *{Name}HTTPHandler

func (h *{Name}HTTPHandler) {Action}(ctx *gin.Context)

func Register{Name}Routes(router *gin.Engine, handler *{Name}HTTPHandler)

func writeError(ctx *gin.Context, err error)

func mapError(err error) (int, string)
```

Every handler field is a use-case interface. Request fields are exported and carry JSON and
binding tags. Response fields are exported and carry snake_case JSON tags. The only route
effect is an additive `router.{Method}("{route}", handler.{Action})` registration.

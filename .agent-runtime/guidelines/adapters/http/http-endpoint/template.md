# template — http-endpoint

## handler

```go
type {Name}HTTPHandler struct {
	{action}{Name} command.{Action}{Name}UseCase
}

func New{Name}HTTPHandler({action}{Name} command.{Action}{Name}UseCase) *{Name}HTTPHandler

func (h *{Name}HTTPHandler) {Action}(ctx *gin.Context)
```

## request

```go
type {Action}{Name}Request struct {
	{Field} {Type} `json:"{field_snake}" binding:"required"`
}
```

## response

```go
type {Action}{Name}Response struct {
	{Field} {Type} `json:"{field_snake}"`
}

func New{Action}{Name}Response(result *command.{Action}{Name}Result) {Action}{Name}Response
```

## error-handler

```go
func writeError(ctx *gin.Context, err error)

func mapError(err error) (int, string)
```

## router

```go
func NewRouter({action}{Name} command.{Action}{Name}UseCase) *gin.Engine
```

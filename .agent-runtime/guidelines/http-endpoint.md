# http-endpoint

## When to use

Use when a change adds or modifies an inbound HTTP surface: a route, Gin handler, request
DTO, response DTO, status mapping, or error envelope. Trigger phrases include "create an
endpoint", "add a route", "expose the use case", and "map this error to HTTP".

An endpoint translates transport into an application command or query and translates the
result back. It is not a place for aggregate rules, persistence queries, or retry policy.

## Where it lives

The handler and its package-local DTOs, response constructor, and error mapping contract
live at `internal/adapters/http/handler/{slug}_http_handler.go`. The handler test lives at
`internal/adapters/http/{slug}_http_handler_test.go`. Route registration stays in the existing
router function and adds one method-and-path registration for this handler.

## Shape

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

## Rules

- RULE-HTTP-ENDPOINT-01 Place the handler at `internal/adapters/http/handler/{slug}_http_handler.go` and keep its test at `internal/adapters/http/{slug}_http_handler_test.go`.
- RULE-HTTP-ENDPOINT-02 The handler struct holds use-case interfaces only and is constructed through `New{Name}HTTPHandler`.
- RULE-HTTP-ENDPOINT-03 Delegate all decisions to the use case; the handler maps transport input and output and contains no business rules.
- RULE-HTTP-ENDPOINT-04 Never access a database, repository implementation, filesystem, or outbound client from an HTTP handler.
- RULE-HTTP-ENDPOINT-05 Request fields use snake_case JSON tags and `binding:"required"` for every mandatory input.
- RULE-HTTP-ENDPOINT-06 Response fields use snake_case JSON tags and responses are produced by `New{Action}{Name}Response`.
- RULE-HTTP-ENDPOINT-07 Call the use case with `ctx.Request.Context()` and return HTTP `400` with the error envelope when body binding fails.
- RULE-HTTP-ENDPOINT-08 Route all use-case failures through `writeError`; the handler never writes an ad-hoc error payload.
- RULE-HTTP-ENDPOINT-09 Map each known error code to exactly one HTTP status and one stable message in `mapError`.
- RULE-HTTP-ENDPOINT-10 Cover every error-catalog entry with a `mapError` branch and use `500` and `internal server error` for unexpected failures.
- RULE-HTTP-ENDPOINT-11 Register the route additively and idempotently; never remove or reorder existing routes.
- RULE-HTTP-ENDPOINT-12 Return the action's documented success status and the complete response DTO, never an internal aggregate or domain entity.

## Example

```go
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
```

The example is a complete endpoint file. It binds and validates transport input, delegates
through the use-case interface, maps errors centrally, and registers its route without
changing another route.

## Anti-patterns

- A handler that calculates price, checks ownership, or applies another domain invariant.
- A handler field typed as `*sql.DB`, a concrete repository, or an outbound HTTP client.
- A response struct exposing a domain aggregate directly or using PascalCase JSON tags.
- A missing `binding:"required"` tag on an input the use case requires.
- A second error envelope written directly in a handler instead of through `writeError`.
- Mapping one error code to multiple statuses or leaving a catalog entry unmapped.
- Rebuilding the whole router on registration instead of adding the route idempotently.

## Test shape

Drive the real Gin router with `httptest.NewRecorder` and `ServeHTTP`; never start a
listener and never touch a database. Use one table case per request shape: valid payload,
malformed JSON, missing required field, path or query variant, and each error-catalog
branch. Set `Content-Type: application/json` explicitly.

Assert the status plus the exact error envelope. For a successful large payload, decode the
body into the response DTO and compare it with a hardcoded response fixture; never deep
compare the `*http.Response` from `recorder.Result()`. Put request and response builders in
`{adapter}_test_fixtures_test.go`, set `gin.SetMode(gin.TestMode)` in `TestMain`, and run
the package with `-race`.

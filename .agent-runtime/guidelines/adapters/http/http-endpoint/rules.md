# rules — http-endpoint

- RULE-HTTP-ENDPOINT-01 Place the handler at `internal/adapters/http/handler/{slug}_http_handler.go` and keep its test at `internal/adapters/http/{slug}_http_handler_test.go`.
- RULE-HTTP-ENDPOINT-02 The handler struct holds use-case interfaces only and is constructed through `New{Name}HTTPHandler`.
- RULE-HTTP-ENDPOINT-03 Delegate all decisions to the use case; the handler maps transport input and output and contains no business rules.
- RULE-HTTP-ENDPOINT-04 Never access a database, repository implementation, filesystem, or outbound client from an HTTP handler.
- RULE-HTTP-ENDPOINT-05 Put request DTOs in `internal/adapters/http/request/create_{slug}_request.go` with snake_case JSON tags and required binding tags.
- RULE-HTTP-ENDPOINT-06 Put response DTOs and constructors in `internal/adapters/http/response/create_{slug}_response.go` with snake_case JSON tags.
- RULE-HTTP-ENDPOINT-07 Call the use case with `ctx.Request.Context()` and return HTTP `400` with the error envelope when body binding fails.
- RULE-HTTP-ENDPOINT-08 Put `writeError` and `mapError` in `internal/adapters/http/handler/error_handler.go` when the endpoint shares error mapping with other handlers.
- RULE-HTTP-ENDPOINT-09 Map each known error code to exactly one HTTP status and one stable message; use `500` for unexpected failures.
- RULE-HTTP-ENDPOINT-10 Register the route additively in `internal/adapters/http/router.go`; never remove, reorder, or duplicate existing routes.
- RULE-HTTP-ENDPOINT-11 Return the action's documented success status and the complete response DTO, never an internal aggregate or domain entity.
- RULE-HTTP-ENDPOINT-12 Keep route paths and method names stable; an endpoint change adds or updates its own registration only.

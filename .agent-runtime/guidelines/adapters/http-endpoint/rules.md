# rules — http-endpoint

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

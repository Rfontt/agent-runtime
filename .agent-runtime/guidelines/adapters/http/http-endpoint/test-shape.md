# test shape — http-endpoint

Drive the real Gin router with `httptest.NewRecorder` and `ServeHTTP`; never start a
listener and never touch a database. Use one table case per request shape: valid payload,
malformed JSON, missing required field, and each error-catalog branch. Set
`Content-Type: application/json` explicitly.

Assert the status plus the exact error envelope. For a successful payload, decode the body
into the response DTO and compare it with a hardcoded fixture; never deep compare the
`*http.Response` from `recorder.Result()`. Builders live in
`internal/adapters/http/{slug}_http_fixtures_test.go`, and the package runs with `-race`.

# test shape — http-endpoint

Drive the real Gin router with `httptest.NewRecorder` and `ServeHTTP`; never start a
listener and never touch a database. Use one table case per request shape: valid payload,
malformed JSON, missing required field, path or query variant, and each error-catalog
branch. Set `Content-Type: application/json` explicitly.

Assert the status plus the exact error envelope. For a successful large payload, decode the
body into the response DTO and compare it with a hardcoded response fixture; never deep
compare the `*http.Response` from `recorder.Result()`. Put request and response builders in
`{adapter}_test_fixtures_test.go`, set `gin.SetMode(gin.TestMode)` in `TestMain`, and run
the package with `-race`.

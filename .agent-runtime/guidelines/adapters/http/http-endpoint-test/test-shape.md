# test shape — http-endpoint-test

Use one table case per request shape or error branch and compare the exact status and
envelope. For a successful payload, decode into the response DTO and compare the complete
DTO with a hardcoded fixture. Set `gin.SetMode(gin.TestMode)` in `TestMain`, set
`Content-Type: application/json` explicitly, and never compare `recorder.Result()` deeply.

Request payloads and result builders live in
`internal/adapters/http/{slug}_http_fixtures_test.go`. Raw golden files belong under
`testdata`; writable paths come from `t.TempDir()`. Every fixture is hardcoded and never
derives its expected value from the response.

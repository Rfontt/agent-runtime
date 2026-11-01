# rules — http-endpoint-test

- RULE-HTTP-ENDPOINT-TEST-01 Place HTTP adapter tests at `internal/adapters/http/{slug}_http_handler_test.go` in the same package as the adapter.
- RULE-HTTP-ENDPOINT-TEST-02 Exercise the real adapter and double only the inner use case, repository, broker, clock, or remote service.
- RULE-HTTP-ENDPOINT-TEST-03 Never mock the adapter under test or the standard library; use `httptest.Server` for an outbound HTTP dependency.
- RULE-HTTP-ENDPOINT-TEST-04 Put writable paths under `t.TempDir()` and cleanup under `t.Cleanup`; never use an absolute, shared, or developer-machine path.
- RULE-HTTP-ENDPOINT-TEST-05 Keep raw payloads, golden files, and seed data under `testdata`, read them by a package-relative path, and never write them during a test.
- RULE-HTTP-ENDPOINT-TEST-06 The core persistence assertion is a round-trip through the adapter followed by a complete aggregate comparison with `cmp.Diff`.
- RULE-HTTP-ENDPOINT-TEST-07 For HTTP, call `gin.SetMode(gin.TestMode)` in `TestMain`, use `httptest.NewRecorder` plus `ServeHTTP`, and set `Content-Type: application/json` explicitly.
- RULE-HTTP-ENDPOINT-TEST-08 Decode a successful HTTP body into the response DTO and compare it with a hardcoded fixture; never deep-compare the result of `recorder.Result()`.
- RULE-HTTP-ENDPOINT-TEST-09 Assert each error-mapping branch by its exact status and error envelope.
- RULE-HTTP-ENDPOINT-TEST-10 Run adapter tests with `-race`; never use `time.Sleep`, rely on test order, or assert an absolute path.
- RULE-HTTP-ENDPOINT-TEST-11 Keep business logic out of the test: no `switch`, no ad-hoc loop over data, and no expected value derived from `got` or `response`.
- RULE-HTTP-ENDPOINT-TEST-12 Never assert SQL text or the exact bytes the adapter wrote; assert what a subsequent read through the adapter returns.
- RULE-HTTP-ENDPOINT-TEST-13 Every adapter test passes alone and with `-count=2`; leave no shared state behind.
- RULE-HTTP-ENDPOINT-TEST-14 Never modify production code to make a test pass; report the adapter or seam defect instead.
- RULE-HTTP-ENDPOINT-TEST-15 Put payload and result builders in `internal/adapters/http/{slug}_http_fixtures_test.go` in package `http`.

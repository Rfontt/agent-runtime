# anti-patterns — http-endpoint-test

- Mocking `ProductHTTPHandler` and proving only that the mock was called.
- A hand-written `http.Client` double instead of `httptest.Server` for an outbound client.
- Comparing `recorder.Result()` with `reflect.DeepEqual` or omitting the JSON content type.
- Writing a fixture into `testdata` or depending on a file left by another test.
- `time.Sleep`, a fixed port, a shared database row, or `/Users/name/...` in the test.
- Asserting SQL text or byte-for-byte file contents instead of a read-back round trip.
- Reimplementing serialization or path-building inside a fake.

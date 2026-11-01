# test shape — http-endpoint-test

Use one table case per request shape or error branch and compare the exact status and
envelope. For a larger payload, decode into the response DTO and compare the full struct
with a hardcoded fixture. For persistence, write through the real adapter and read back
through the real adapter before comparing the complete aggregate with `cmp.Diff`.

Request and response builders live in `{adapter}_test_fixtures_test.go`; raw payloads live
under `testdata` and are read relative to the package. Writable paths come from
`t.TempDir()`, and every fixture is hardcoded, has no branches, and never derives its
expected value from the response under test.

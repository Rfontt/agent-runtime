# rules — application-test

- RULE-APPLICATION-TEST-01 Place handler tests at `internal/application/{slug}/command/{name_snake}_command_handler_test.go` in the handler package.
- RULE-APPLICATION-TEST-02 Use the real aggregate in every application test; double only repository, gateway, clock, publisher, and other application ports.
- RULE-APPLICATION-TEST-03 Prefer a hand-written fake or spy; never mock the aggregate, value objects, Result, or standard library.
- RULE-APPLICATION-TEST-04 Pass `context.Background()` to every handler call and add a cancellation case only when the handler actually observes the context.
- RULE-APPLICATION-TEST-05 Use one named `t.Run` case per handler branch: success, not found, conflict, invalid input, and port failure.
- RULE-APPLICATION-TEST-06 Assert the deterministic Result fields, the sentinel error, and the recorded side effect for every branch.
- RULE-APPLICATION-TEST-07 Compare errors with `errors.Is` or `errors.As`; never compare `err.Error()` strings.
- RULE-APPLICATION-TEST-08 Do not re-test a domain invariant here; when a branch depends on one, assert the error the application returns.
- RULE-APPLICATION-TEST-09 Never import `database/sql`, `net/http`, an ORM, or an HTTP client into an application test.
- RULE-APPLICATION-TEST-10 Put command, result, and aggregate fixtures in `internal/application/{slug}/command/command_test_fixtures_test.go`.
- RULE-APPLICATION-TEST-11 Fixture values are hardcoded; the expected Result is never derived from the command, the actual Result, or a generated ID.
- RULE-APPLICATION-TEST-12 Keep business logic out of the test: no `switch`, no ad-hoc loop over data, and no expected value derived from `got` or `response`.
- RULE-APPLICATION-TEST-13 Never assert private helper calls or the order of unrelated ports; assert only the contract result, error, and saved state.
- RULE-APPLICATION-TEST-14 Never modify production code to make a test pass, and never let a test reach the network, filesystem, or a real clock.

# rules — domain-test

- RULE-DOMAIN-TEST-01 Place domain tests at `internal/domain/{slug}/{slug}_test.go` in the same package as the production code.
- RULE-DOMAIN-TEST-02 Never use a mock, fake, stub, or spy in a domain test; the domain is pure and dependencies are not part of its contract.
- RULE-DOMAIN-TEST-03 Use a table and `t.Run` whenever a behavior has two or more cases; use a map literal when case order must not matter.
- RULE-DOMAIN-TEST-04 Every failure message includes the function, its inputs, `got`, and `want`, with `got` before `want`.
- RULE-DOMAIN-TEST-05 Use `t.Errorf` to continue after a failed assertion and `t.Fatalf` only when later checks would be meaningless.
- RULE-DOMAIN-TEST-06 Assert sentinel errors with `errors.Is` and typed errors with `errors.As`; never compare `err.Error()` strings.
- RULE-DOMAIN-TEST-07 Compare the complete struct once instead of field by field, and use no assertion library unless the project already depends on it.
- RULE-DOMAIN-TEST-08 Put fixed UUID constants and builders named `a{Name}()` or `an{State}{Name}()` in `{package}_test_fixtures_test.go`.
- RULE-DOMAIN-TEST-09 Fixture builders are hardcoded and contain no business logic, branching, or calls to domain methods.
- RULE-DOMAIN-TEST-10 Keep business logic out of the test: no `switch`, no ad-hoc loop over cases, and no expected value derived from `got` or `result`.
- RULE-DOMAIN-TEST-11 Test every mutation by asserting the returned instance and that the original receiver was not changed.
- RULE-DOMAIN-TEST-12 Never modify production code to make a test pass; report the defect instead.
- RULE-DOMAIN-TEST-13 Never import infrastructure, use `time.Sleep`, or assert on wall-clock time; generated UUIDs are never expected values.

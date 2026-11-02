---
name: test-domain
description: Writes domain tests in a Go DDD project and evaluates them with scripts/eval.py. Use when testing an aggregate, entity, value object, domain service, or policy.
---

# Test Domain

## When to Use

Use when the user asks to test a domain aggregate, entity, value object, domain service,
or policy in a Go project that follows DDD + Hexagonal conventions. Triggers: "test the
aggregate", "domain test", "testar o domínio", "criar teste de domínio", "value object
test", "invariant test", "policy test", "regra de negócio testada".

This skill writes and evaluates tests. It never scaffolds production domain code — that
is the `create-aggregate` skill.

## Preconditions

The governed project must have:
- `go.mod` at the target root
- `internal/domain/` with the production code under test
- the type under test reachable from the package (same package, or exported)

If any precondition fails, stop and report the problem. Write no files.

## Pick the Kind

| Kind | Load | Then run |
|---|---|---|
| aggregate | `references/aggregate-testing.md` and `references/fixtures.md` | `eval aggregate` |
| value object | `references/value-object-testing.md` and `references/fixtures.md` | `eval value-object` |
| entity | `references/entity-testing.md` | `eval entity` |
| domain service | `references/domain-service-testing.md` | `eval domain-service` |
| policy / decision | `references/policy-testing.md` | `eval policy` |

Load at most two references for one task. Never load a reference from another skill.

## Layer Rules

Always in force in this layer:

- No test doubles, ever. The domain is pure: no mocks, fakes, stubs, or spies.
- Table-driven with `t.Run` whenever there are two or more cases. Use a map literal when
  iteration order must not matter.
- Failure messages carry `got` before `want`, plus the function and its inputs:
  `t.Errorf("NewProduct(%q) error = %v, want %v", description, got, want)`.
- `t.Errorf` to keep going; `t.Fatalf` only when the remaining checks are meaningless.
- No assert library unless `go.mod` already depends on one. Compare the full struct once,
  never field by field.
- Sentinel errors are asserted with `errors.Is`, typed errors with `errors.As`. Never
  compare `err.Error()` strings.
- Fixtures live in `{package}_test_fixtures_test.go`, builders are named `aProduct()`,
  IDs are fixed UUID constants, builders contain zero logic and never call domain methods.
- Test file stays in the same package (`package product`), so invariants over unexported
  state stay testable.
- Business logic never lives in the test: no `switch`, no ad-hoc loop over data, and the
  expected value is never derived from `got` / `result` / `response`. The eval enforces
  this as `TST-LOG-01`, `TST-LOG-02`, and `TST-LOG-03`.

## Workflow

1. Resolve the kind from the request.
2. Load the references listed for that kind.
3. Write `{snake_name}_test.go` from the skeleton in the reference, using the project's
   existing names and error values.
4. Run the eval:

   ```bash
   python .agents/skills/test-domain/scripts/eval.py \
     --target-dir <project_root> \
     --kind <kind>
   ```

5. Fix every result with `severity: error`. Re-run until `failed: 0`.
6. Report the rule ids that passed and the `go test` output the eval captured.

## Constraints

- Never modify production code to make a test pass. Report the defect instead.
- Never import infrastructure in a domain test: `database/sql`, `net/http`, ORMs, HTTP
  clients, queues.
- Never use `time.Sleep` for synchronization and never assert on wall-clock time.
- Never treat a generated UUID as an expected value. Fixed UUIDs belong in the fixture.
- Never re-test the same invariant in two kinds. If the aggregate test covers it, the
  value-object test does not repeat it.

## Handoff

Scaffolding the aggregate, entity, or value object is out of scope here. Use the
`create-aggregate` skill, then return to this skill with the kind you need.

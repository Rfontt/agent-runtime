---
name: test-application
description: Writes application-layer tests in a Go DDD project and evaluates them with scripts/eval.py. Use when testing a command handler, query handler, event handler, or saga.
---

# Test Application

## When to Use

Use when the user asks to test an application-layer use case in a Go project that follows
DDD + Hexagonal conventions. Triggers: "test the handler", "use case test", "testar o use
case", "criar teste de aplicação", "command handler test", "query handler test", "event
handler test", "saga test", "test the orchestration".

This skill writes and evaluates tests. It never scaffolds the handler — that is the
`create-command-handler` skill.

## Preconditions

The governed project must have:
- `go.mod` at the target root
- `internal/application/{aggregate}/...` with the handler under test
- `internal/domain/{aggregate}/` with the aggregate and its port interfaces

If the handler does not exist yet, stop and report it.

## Pick the Kind

| Kind | Load | Then run |
|---|---|---|
| command handler | `references/command-handler-testing.md` and `references/doubles.md` | `eval command` |
| query handler | `references/query-handler-testing.md` | `eval query` |
| event handler | `references/event-handler-testing.md` | `eval event` |
| saga / process manager | `references/saga-testing.md` | `eval saga` |

`references/fixtures.md` is loaded whenever the tests need command, result, or view-model
builders. Load at most two references for one task.

## Layer Rules

Always in force in this layer:

- The aggregate is **real**. Only the ports (repositories, gateways, clocks, publishers)
  are doubled — hand-written fakes and spies, never mocks of the domain.
- `Handle` takes `context.Context` as its first parameter, and every test passes one:
  `context.Background()`, or `context.WithCancel` / `context.WithTimeout` when the case is
  about cancellation.
- One case per use-case branch: success, not found, conflict, invalid input. Name the case
  in the subtest (`t.Run("when the product does not exist", ...)`).
- Assertions target the Result and the sentinel error, plus what the spy recorded
  (`len(spy.saved)`, `spy.saved[0].ID`).
- Errors are compared with `errors.Is` / `errors.As`, never `err.Error()`.
- Do not re-test domain rules here. If a branch depends on an invariant, assert the
  returned error, not the invariant itself.
- No `database/sql`, no `net/http`, no ORM, no HTTP client imports in this layer's tests.
- Fixtures: `aCreateProductCommand()`, `aCreateProductResult()` in
  `{package}_test_fixtures_test.go`, the expected value never derived from `result` or
  `command`.
- Business logic never lives in the test: no `switch`, no ad-hoc loop over data, and the
  expected value is never derived from `got` / `result` / `response`. The eval enforces
  this as `TST-LOG-01`, `TST-LOG-02`, and `TST-LOG-03`.

## Workflow

1. Resolve the kind from the request.
2. Load the references listed for that kind.
3. Write `{action}_{aggregate}_handler_test.go` from the skeleton in the reference.
4. Run the eval:

   ```bash
   python .agents/skills/test-application/scripts/eval.py \
     --target-dir <project_root> \
     --kind <kind>
   ```

5. Fix every result with `severity: error`. Re-run until `failed: 0`.
6. Report the rule ids that passed and the `go test` output the eval captured.

## Constraints

- Never modify production code to make a test pass. Report the defect.
- Never assert on how the handler is implemented (private helpers, call order of unrelated
  ports). Assert on the contract: Result, error, saved state.
- Never assert `toHaveBeenCalled`-style expectations without also asserting the effect on
  the Result. A test that only counts calls documents nothing.
- Never let a test reach the network, the filesystem, or the clock. Pass fakes.
- Never import fixtures from another layer; this layer owns its own builders.

## Handoff

Scaffolding the handler is out of scope here. Use the `create-command-handler` skill, then
return to this skill with the kind you need. Adapter and HTTP tests belong to
`test-adapter`.

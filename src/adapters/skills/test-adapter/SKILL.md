---
name: test-adapter
description: Writes adapter tests in a Go DDD project and evaluates them with scripts/eval.py. Use when testing repositories, HTTP handlers, MCP tools, consumers, or external clients.
---

# Test Adapter

## When to Use

Use when the user asks to test an adapter in a Go project that follows DDD + Hexagonal
conventions. Triggers: "test the repository", "test the handler/route", "testar o adapter",
"criar teste de repositório", "HTTP handler test", "endpoint test", "MCP tool test",
"consumer test", "test the integration".

This skill writes and evaluates tests against real infrastructure. It never scaffolds the
adapter — see `create-aggregate` (repository) and `http-create-endpoint` (HTTP).

## Preconditions

The governed project must have:
- `go.mod` at the target root
- `internal/adapters/{http,repository,mcp,...}/` with the adapter under test
- for HTTP: `router.go` or a constructor that returns the handler; `gin` in `go.mod`
- for SQL: a reachable database, or the test skips itself under `-short`

If the adapter does not exist, stop and report it.

## Pick the Kind

| Kind | Load | Then run |
|---|---|---|
| file repository | `references/file-repository-testing.md` and `references/fixtures.md` | `eval file` |
| SQL repository | `references/sql-repository-testing.md` | `eval sql` |
| HTTP handler (Gin) | `references/http-handler-testing.md` | `eval http` |
| MCP tool | `references/mcp-tool-testing.md` | `eval mcp` |
| message consumer | `references/message-consumer-testing.md` | `eval consumer` |
| external client | `references/external-client-testing.md` | `eval client` |

`references/doubles.md` is loaded when the test needs a fake of the inner port. Load at
most two references for one task.

## Layer Rules

Always in force in this layer:

- The adapter under test is **real**. Only the other side is doubled: the use-case port, the
  outbound `http.Client` (through `httptest.Server`), the message broker, the clock.
- Writable paths come from `t.TempDir()`; cleanup is registered with `t.Cleanup()`. No
  absolute paths, no shared fixture directories, no `defer os.RemoveAll` when `t.TempDir`
  already does it.
- Byte and JSON fixtures live in `testdata/`; the `go` tool ignores that directory when
  building. Read them with `os.ReadFile("testdata/name.json")`.
- Round-trip is the core assertion: write through the adapter, read through the adapter,
  compare the full aggregate with `cmp.Diff` (or `reflect.DeepEqual`).
- HTTP: `httptest.NewRecorder()` plus `router.ServeHTTP(w, req)`, `gin.SetMode(gin.TestMode)`
  in `TestMain`, decode the body into the response DTO and compare with a fixture. Never
  `DeepEqual` the `*http.Response` from `w.Result()`.
- Adapter tests run with `-race` in CI. The eval does that for you.
- No `time.Sleep`; no assertion on absolute file paths; no reliance on test execution order.
- Business logic never lives in the test: no `switch`, no ad-hoc loop over data, and the
  expected value is never derived from `got` / `result` / `response`. The eval enforces
  this as `TST-LOG-01`, `TST-LOG-02`, and `TST-LOG-03`.

## Workflow

1. Resolve the kind from the request.
2. Load the references listed for that kind.
3. Write `{name}_test.go` from the skeleton in the reference.
4. Run the eval:

   ```bash
   python .agents/skills/test-adapter/scripts/eval.py \
     --target-dir <project_root> \
     --kind <kind>
   ```

5. Fix every result with `severity: error`. Re-run until `failed: 0`.
6. Report the rule ids that passed and the `go test` output the eval captured.

## Constraints

- Never modify production code to make a test pass. Report the defect.
- Never mock the adapter under test, and never mock the standard library: an outbound
  client is replaced by `httptest.Server`, not by a hand-written `http.Client`.
- Never depend on a developer machine path, a port number, or a pre-existing database row.
- Never assert on SQL strings or on the exact bytes of a file the adapter chose to write —
  assert on what a subsequent read returns.
- Never let an adapter test leave state behind: every test must pass when run alone and
  when run with `-count=2`.

## Handoff

Scaffolding the adapter is out of scope here: repositories come from `create-aggregate`,
HTTP endpoints from `http-create-endpoint`. Domain and application tests belong to
`test-domain` and `test-application`.

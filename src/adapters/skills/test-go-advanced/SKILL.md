---
name: test-go-advanced
description: Adds fuzz tests, benchmarks, runnable examples, and coverage reporting to a Go project, then evaluates them with scripts/eval.py. Use when asked for fuzzing, benchmarks, examples, or coverage.
---

# Test Go Advanced

## When to Use

Use when the request is about a Go testing tool rather than a layer: "fuzz this parser",
"add a benchmark", "write an example for this package", "what coverage do we have", "which
flags should I run", "correr os testes com race". Triggers: "fuzz", "benchmark", "bench",
"example test", "coverage", "cobetura de testes", "go test flags".

Domain, application, and adapter tests belong to `test-domain`, `test-application`, and
`test-adapter`. This skill covers what applies to any package.

## Pick the Check

| Check | Load | Then run |
|---|---|---|
| fuzz | `references/fuzzing.md` | `eval --check fuzz` |
| benchmark | `references/benchmarks.md` | `eval --check bench` |
| example | `references/examples.md` | `eval --check examples` |
| run / flags | `references/running-tests.md` | `eval --check run` |
| coverage | `references/coverage.md` | `eval --check coverage` |

## Rules

- A fuzz target ships with seeds. `f.Fuzz` without `f.Add` starts from an empty corpus and
  finds the boring cases first.
- A benchmark measures one thing. Set up outside the loop; `b.Loop()` handles the rest.
- An example without an output comment compiles but never runs. Add `// Output:` when the
  output is the contract.
- Coverage is a warning, not a gate: it reports untested surface, it does not prove quality.
- Nothing here replaces layer tests. Fuzzing a repository or benchmarking a value object is
  almost always wasted work — say so instead of writing it.
- Business logic never lives in the test: no `switch`, no ad-hoc loop over data, and the
  expected value is never derived from `got` / `result` / `response`. The eval enforces
  this as `TST-LOG-01`, `TST-LOG-02`, and `TST-LOG-03`.

## Workflow

```bash
python .agents/skills/test-go-advanced/scripts/eval.py --target-dir <project_root> --check <check>
```

Fix every `severity: error` result, re-run until `failed: 0`, and report the captured
`go test` output.

## Constraints

- Never run `go test -fuzz` from the eval or in CI: fuzzing is time-boxed and writes new
  corpus files. Run the seeds (`go test -run=FuzzName`) and leave continuous fuzzing to a
  dedicated job.
- Never add a benchmark without a stated performance question.
- Never lower a coverage threshold to make a build pass. Report the gap.

## Sources

- https://pkg.go.dev/testing
- https://go.dev/doc/tutorial/fuzz
- https://go.dev/blog/examples
- https://pkg.go.dev/cmd/go#hdr-Test_packages

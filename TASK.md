# TASK — knowledge CLIs (project index, examples, guideline lookup)

You are a coding agent working in a git worktree of `agent-runtime` (TypeScript runtime, Node 24+, DDD +
CQRS). Another agent (the orchestrator) started you; a human reviews the result afterwards.

Branch: `feat/project-index`, base `feat/plan-contract`. **Never rebase onto `main`, never push, never
open a PR, never merge.** Commit locally with a conventional commit when the gate is green.
Language: English everywhere. Python 3 standard library only — no new dependency.

## Context you do not have

The PLANNING stage is being rebuilt as a specialist agent that researches a governed Go project and
authors a *design* (affected components, alternatives, decisions, tasks with contracts and test specs).
Its research must be reproducible and must not blow its context window, so three read-only CLIs give it
facts: a signature-level map of the project, existing examples of an edit, and the guideline for an
artifact kind.

Read this first — it is the frozen contract, and you must not edit it:

```
src/adapters/skills/plan/references/knowledge-clis.md
src/adapters/skills/plan/references/planning.schema.json     (the file the CLIs read)
```

## Deliverables

Under `src/adapters/skills/plan/scripts/`, three executables plus one shared module:

1. `index-project.py --target <root> [--format json|text] [--limit <n>]` — the project map: `go list
   ./...`, exported types and function signatures per package, and every `kinds[]` artifact path with
   `exists`/`testExists` at `HEAD`, plus `baseCommit`. Signature-level only: never emit a function body.
2. `find-examples.py --target <root> --kind <kind> [--path <file>] [--pattern <regex>] [--max <n>]` —
   the closest existing instances of the same kind (or of a pattern inside a file): `path`, `anchor`,
   `snippet` (≤ 12 lines), `score`, `why`.
3. `describe-kind.py --target <root> (--kind <kind> | --list)` — kind → `layer`, `path`, `testPath`,
   `guidelinePath`, `provided`.
4. `plan_knowledge.py` — shared helpers (locate and load `<root>/.agent-runtime/planning.json`, run a
   command and capture output, walk Go packages, build the artifact list). Name it exactly like that; the
   other two modules of this branch do not use it.

Contract details that matter (all in `knowledge-clis.md`): JSON on stdout, human lines on stderr, and the
shared exit codes — `0` ok, `2` not a governed project (no `go.mod`/git), `3` unknown kind, `4` kind known
but its guideline file missing, `5` `.agent-runtime/planning.json` missing. A failure prints
`{"error": "CODE", "message": "..."}` on stdout. `--help` must work on all three.

## Eval

`src/adapters/skills/plan/evals/knowledge_rules.py`, exporting `RULES` as a tuple of
`(id, expectation, callable)` (see `evals/harness.py`; the runner discovers `evals/*_rules.py`, add only
this module). Build the fixture project inside the eval (a temp dir with `go mod init`, two aggregates,
one router with a registered route, and a copy of `.agent-runtime/planning.json`) — never commit a fixture
module.

Rules: `IDX-01` the map lists both aggregates with their constructor signatures · `IDX-02` the artifacts
section reflects what exists on disk, not what is planned · `IDX-03` exit 2 on a non-Go target · `IDX-04`
exit 5 when `planning.json` is missing · `EX-01` `find-examples` returns the existing route registration
site for `http-endpoint` · `EX-02` unknown kind exits 3 · `EX-03` a known kind with no instance exits 0
with `[]` · `DESC-01` `--list` returns every kind with `provided: true` · `DESC-02` a kind present in
`planning.json` whose guideline file is absent exits 4.

If `go` is not on PATH, the Go-dependent rule must fail with a clear message rather than hang.

## Gate (all must pass before you report)

```bash
npm run typecheck && npm test
python3 src/adapters/skills/plan/scripts/eval.py        # passed > 0, failed = 0
python3 src/adapters/skills/plan/scripts/index-project.py --target . | head -20
```

## Do not touch

`src/adapters/skills/plan/references/*` (all frozen), `src/adapters/skills/plan/evals/{__init__.py,harness.py}`,
`src/adapters/skills/plan/scripts/eval.py`, `.agent-runtime/` (another branch owns it), any `.ts` file,
any other worktree.

## Report

When the gate is green: commit, then write `REPORT.md` at the worktree root with: files created, the eval
numbers (`{passed, failed, total}`), the real output of one `index-project.py` run against this repo, and
any contract ambiguity you hit (write the question, do not invent a rule).

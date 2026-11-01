# TASK — guidelines catalog and layout

You are a coding agent working in a git worktree of `agent-runtime` (TypeScript runtime, Node 24+, DDD +
CQRS). Another agent (the orchestrator) started you; a human reviews the result afterwards.

Branch: `feat/guidelines-catalog`, base `feat/plan-contract`. **Never rebase onto `main`, never push,
never open a PR, never merge.** Commit locally with a conventional commit when the gate is green.
Language: English everywhere — code, docs, commit message. No inline comments in TypeScript or Python.

## Context you do not have

The PLANNING stage is being rebuilt as a specialist agent that authors a **design**, never code: affected
components, at most two alternatives (one chosen), decisions that each cite a guideline, tasks whose
files carry a *contract* (fields, signatures, ops) and whose tests carry *behaviour specs*. The knowledge
those agents read lives in the governed project:

- `.agent-runtime/guidelines/<kind>.md` — how a kind of artifact is written **here**.
- `.agent-runtime/planning.json` — where each kind lives, the default team, the verification commands.

Read these four first — they are the frozen contract, and you must not edit them:

```
src/adapters/skills/plan/references/guideline-contract.md
src/adapters/skills/plan/references/planning.schema.json
src/adapters/skills/plan/references/plan-result-v2.schema.json   (context only)
src/adapters/skills/plan/references/knowledge-clis.md            (context only)
```

Source material to re-cut is on a retired branch. Read it with `git show`, never by checking it out:

```bash
git show origin/feat/grill-contract:src/adapters/skills/create-aggregate/SKILL.md
git show origin/feat/grill-contract:src/adapters/skills/create-aggregate/references/templates/aggregate.go.tmpl
git show origin/feat/grill-contract:src/adapters/skills/test-domain/references/aggregate-testing.md
git show origin/feat/grill-contract:src/adapters/skills/http-create-endpoint/references/templates/http_handler.go.tmpl
git show origin/feat/plan-skill:src/adapters/skills/plan/references/plan.json
```

## Deliverables

### 1. Six guidelines — `.agent-runtime/guidelines/<kind>.md`

`aggregate.md`, `command-handler.md`, `http-endpoint.md`, `domain-test.md`, `application-test.md`,
`adapter-test.md`. Each follows `guideline-contract.md` **exactly**: the seven sections, rule ids
`RULE-<KIND>-NN` (uppercase kind, two digits, unique inside the file), signatures and fields in
`## Shape` and **no bodies anywhere**, one complete `## Example` file, one line per anti-pattern, and the
test shape.

Re-cutting means: keep the rules and the signatures from the source skill, turn every template into a
`## Shape` contract, promote one realistic file to `## Example`, delete every scaffolding instruction
("run scaffold.py", "ask the user", "eval PRE-03"). A guideline describes; it never writes.

| kind | rules from | shape from | test shape from |
|---|---|---|---|
| aggregate | `create-aggregate/SKILL.md` | `templates/aggregate.go.tmpl` | `test-domain/references/aggregate-testing.md` |
| command-handler | `create-command-handler/SKILL.md` | `create-command-handler/references/templates/*` | `test-application/references/command-handler-testing.md` |
| http-endpoint | `http-create-endpoint/SKILL.md` | `templates/{http_handler,request,response,error_handler}.go.tmpl` + `scripts/update_router.py` (route registration) | `test-adapter/references/http-handler-testing.md` |
| domain-test | `test-domain/SKILL.md` Layer Rules | `test-domain/references/aggregate-testing.md` | same file |
| application-test | `test-application/references/*` | `command-handler-testing.md`, `doubles.md` | `fixtures.md` |
| adapter-test | `test-adapter/references/*` | `http-handler-testing.md`, `doubles.md` | `fixtures.md` |

### 2. `.agent-runtime/planning.json`

Valid against `planning.schema.json`. Go/EDA defaults: `layers` = domain, application, adapters;
`layerSkills` copied from the retired `plan.json`; `kinds` = one entry per guideline (kind, layer, `path`
pattern with `{slug}`/`{name}`/`{name_snake}`, `testPath`, `guideline`); `mirrorSkip` = `.git`,
`node_modules`, `.agent-runtime`; `verification` = `gofmt -l` / `go build ./...` / `go test ./...`;
`limits` = filesRead 25, alternatives 2.

### 3. `.agent-runtime/setup-guidelines`

Bash, `set -euo pipefail`. Usage: `setup-guidelines <target>`. Copies every **missing**
`.agent-runtime/guidelines/*.md` and `.agent-runtime/planning.json` from the runtime into
`<target>/.agent-runtime/`, never overwrites, prints `created <path>` or `skipped <path>` per file, exits
0. A second run creates nothing. No `--force`.

### 4. `src/adapters/skills/plan/scripts/validate-guideline.py`

Implements the checks in `guideline-contract.md`: required sections, rule-id format and uniqueness, no
body under `## Shape`, the kind on the first heading, the kind present in `planning.json`, and every path
named in the guideline matching a `kinds[].path` pattern. Prints `path: message` per violation, exit 1
when any. `--target <root>` selects the governed project (default: this repo root).

### 5. `src/adapters/skills/plan/evals/guideline_rules.py`

Exports `RULES` (tuple of `(id, expectation, callable)` — see `evals/harness.py`). The runner discovers
`evals/*_rules.py` automatically; add only this module. Rules: `GDL-01` sections present in every
guideline · `GDL-02` rule ids unique and well formed · `GDL-03` a fixture guideline carrying a body is
rejected · `GDL-04` every `kinds[]` entry has a guideline and every guideline has a `kinds[]` entry ·
`GDL-05` a guideline naming a path the layout does not have is rejected · `GDL-06` `setup-guidelines` run
twice in a temp dir creates nothing the second time.

## Gate (all must pass before you report)

```bash
npm run typecheck && npm test
python3 src/adapters/skills/plan/scripts/validate-guideline.py --target .
python3 src/adapters/skills/plan/scripts/eval.py        # passed > 0, failed = 0
```

## Do not touch

`src/adapters/skills/plan/references/{plan-result-v2.schema.json,planning.schema.json,guideline-contract.md,knowledge-clis.md}`,
`src/adapters/skills/plan/evals/{__init__.py,harness.py}`, `src/adapters/skills/plan/scripts/eval.py`, any
`.ts` file, any other worktree.

## Report

When the gate is green: commit, then write `REPORT.md` at the worktree root with: files created, the eval
numbers (`{passed, failed, total}`), anything you deliberately left out, and any contract ambiguity you
hit (do not invent a rule — write the question there instead).

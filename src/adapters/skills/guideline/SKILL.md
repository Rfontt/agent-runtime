---
name: guideline
description: Use after writing a layer's code and before declaring that layer complete. Runs one layer-scoped guideline gate over a governed Go project — structure/design validations, the layer's deterministic rule checks, golangci-lint import boundaries, and the layer's catalog eval.
---

# /guideline

## When to run

Run the gate after writing a layer's code. The gate is proof that the slice matches the
planned structure and the catalog before the agent reports the layer as complete.

The canonical layer order is:

1. `domain`
2. `application`
3. `adapters`

Run each layer after it is written. Use the all-layer run only when the task spans the
whole project or before a final handoff.

## Gate

```bash
python3 .agents/skills/guideline/scripts/run.py --target "$PWD" --layer domain
```

Record the gate as `guideline-validation:<layer>` — for example,
`guideline-validation:domain` — in the task list and the plan. The repeated form is
accepted and still runs in canonical layer order:

```bash
python3 .agents/skills/guideline/scripts/run.py --target "$PWD" --layer adapters --layer application --json
```

Omit `--layer` to run all three layers. The default output is the machine contract;
`--json` states that explicitly and `--text` prints the one-line-per-result view:

```json
{"results": [], "passed": 0, "failed": 0, "total": 0}
```

Exit `0` means every selected rule passed. Exit `1` means at least one rule failed; the
contract still contains every result produced before and after the failure.

## What each phase judges

### 1. Structure and design validations

The validation phase reads `planning.json` and inspects the Go source for the selected
layer. It judges planned file placement, aggregate shape, command/handler separation,
DTO placement, and the prohibition on business decisions inside the HTTP handler.

Each result carries the project rule id, the catalog rule ids in `source`, the
expectation in `message`, and the concrete path or declaration in `evidence`.

### 2. The layer's deterministic rule checks

The checks phase runs the catalog's own rule implementations for the selected layer —
`src/adapters/guidelines/go/<layer>/checks/run.py`, seeded to
`<target>/.agent-runtime/guidelines/go/<layer>/checks/run.py`. Each check cites the
`RULE-*` line it enforces and answers from the file tree, `go list` or a declaration scan;
the rules that need a human verdict are documented as judgment in
`src/adapters/guidelines/go/rules-manifest.md` and never gate.

### 3. golangci-lint boundaries

The lint phase runs one generated config per layer through `golangci-lint`. It judges
import direction and forbidden infrastructure dependencies: domain, application, and
the HTTP request/response DTOs each have their own policy.

Each result is `LINT-<config>` and includes up to 20 `issues` entries with `path`,
`line`, `linter`, and `text`.

### 4. Catalog eval

The eval phase resolves the catalog root from `<target>/.agent-runtime/planning.json`
and discovers the `*_rules.py` families that belong to the selected layer. It judges the
catalog itself: kind trees, roles, rule ids, paths, seeding, fixtures, and any
family-specific rules the catalog ships.

```bash
python3 .agents/skills/guideline/scripts/run.py --target "$PWD" --layer application --json
```

## Reading a failure

Read `status`, then `concern`, then `evidence`:

- `concern: validation` — fix the governed Go code or the planned file layout. The
  failing rule id is in `id`; the cited catalog rules are in `source`.
- `concern: checks` — the catalog rule named in `id` does not hold in `evidence`. Fix the
  code. A rule you disagree with is a decision for the catalog, not a quiet exception.
- `concern: lint` — fix the import at `issues[].path:line`. The denied boundary and its
  rule id are in `issues[].text`.
- `concern: eval` — fix the catalog entry named in `evidence`. This is a catalog defect,
  not a reason to weaken the governed project's code.

A setup result (`VALIDATION-SETUP`, `CHECKS-SETUP`, `LINT-SETUP`, or `EVAL-SETUP`) means
the gate could not inspect the target. Check that `setup-guidelines` seeded
`<target>/.agent-runtime/planning.json`, the catalog, the validator, and the lint configs.

Do not edit the skill to make a failure disappear. Fix the code, catalog, or target
setup named by the result.

## Debug one concern

Each phase is independently runnable:

```bash
python3 .agents/skills/guideline/scripts/validate.py --target "$PWD" --layer domain
python3 .agents/skills/guideline/scripts/checks.py --target "$PWD" --layer domain
python3 .agents/skills/guideline/scripts/lint.py --target "$PWD" --layer domain
python3 .agents/skills/guideline/scripts/eval.py --target "$PWD" --layer domain
```

`lint.py` can also regenerate its derived configs:

```bash
python3 .agents/skills/guideline/scripts/lint.py --target "$PWD" --generate
python3 .agents/skills/guideline/scripts/lint.py --target "$PWD" --check
```

## Preconditions and sources

- The target has declared `domain`, `application`, and `adapters` work through
  `.agent-runtime/planning.json`.
- `setup-guidelines` has seeded the planning data, catalog, validator, and lint configs.
- The target is a Go module and `golangci-lint` is on `PATH` for the lint phase.
- The skill is available at `.agents/skills/guideline` (created by `setup-skills`).

The sources live in `src/adapters/skills/guideline`. For phase details read
`references/pipeline.md`; for result interpretation and recovery read
`references/failure-guide.md`. The migrated concern contracts are in
`references/validations.md` and `references/lint.md`.

## Constraints

- Run the scripts; never replace their verdict with a model judgement.
- Run the gate after writing code, not instead of writing code.
- The catalog root comes from planning data and discovery, never from a hardcoded path in
  the caller.
- A missing phase result is a failure, not a pass.
- Rule semantics and rule ids are stable; change the code or catalog instead of silently
  redefining a rule.

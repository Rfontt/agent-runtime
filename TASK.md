# TASK — the design contract validator

You are a coding agent working in a git worktree of `agent-runtime` (TypeScript runtime, Node 24+, DDD +
CQRS). Another agent (the orchestrator) started you; a human reviews the result afterwards.

Branch: `feat/plan-design-validator`, base `feat/plan-contract`. **Never rebase onto `main`, never push,
never open a PR, never merge.** Commit locally with a conventional commit when the gate is green.
Language: English everywhere. Python 3 standard library only — no new dependency (no `jsonschema`).

## Context you do not have

The PLANNING stage is being rebuilt as a specialist agent that authors a **design**: affected components,
at most two alternatives (one chosen), decisions that each cite a guideline, tasks whose files carry a
*contract* and whose tests carry *behaviour specs*. It never writes code bodies. Your job is the gate that
proves a design is well formed before a human is asked to approve it.

Read this first — the frozen contract, which you must not edit:

```
src/adapters/skills/plan/references/plan-result-v2.schema.json     ← the schema, and the seven
                                                                    cross-field invariants listed in its
                                                                    top-level "description"
src/adapters/skills/plan/references/planning.schema.json           ← the layout file it validates against
```

## Deliverables

### 1. `src/adapters/skills/plan/scripts/plan_result.py`

A hand-rolled validator for the schema, no dependency. It must support the draft-07 subset the schema
actually uses: `type`, `const`, `enum`, `required`, `properties`, `additionalProperties` (boolean and
schema), `items`, `minItems`, `maxItems`, `minLength`, `pattern`, `minimum`, `maximum`, and `$ref` pointing
into `#/definitions/…` (resolve locally; no remote refs).

Public interface:

```python
def validate_result(result: dict, planning: dict, target_root: str | None = None) -> list[str]:
    """Schema first, then the cross-field invariants. Returns ['path: message', ...]."""
```

The invariants (they are listed in the schema description; implement all seven): at most two
alternatives with exactly one `chosen`; every `affected[].path` under `target_root` or created by a task;
every `files[].kind` and every `decisions[].guideline` resolving to a kind in `planning["kinds"]`; every
`tasks[].layer` agreeing with the decision that placed the component; an `update` file carrying at least
one op while a `create` file carries a contract and no body; `team`/`errorCatalog`/`isolation` equal to the
source result except fields named in `corrections` (pass the source in, see below); and `context.filesRead`
non-empty whenever any task updates an existing file.

To keep the source comparison possible, take an optional `source: dict | None` parameter and skip that
invariant when it is `None`. Keep the signature documented in the docstring.

### 2. `src/adapters/skills/plan/scripts/validate-plan.py`

CLI: `validate-plan.py <plan.json> <phaseId> <workflowId> [--source <grill-result.json>] [--target <root>]`.

Order, stopping at nothing (collect every violation, then exit): schema → ids match argv (`workflowId`,
`phaseId`) → source fidelity via `corrections` → relations (`waitsFor ⊆ team agents`, every `tasks[].agent`
in the team, alternatives/decisions rules) → filesystem truth (`--target` only: `create` paths must not
exist, `update` paths must exist, `affected[].path` under the root) → anchors (`--target` only: every
`op.anchor` and `op.scope` must resolve exactly once in its file; use `rg -F` and report `ambiguous` for
two or more matches, `missing` for zero). Prints `path: message` per violation on stdout and exits 2 when
there is any, 0 when clean. Without `--target`, say which checks were skipped on stderr.

### 3. Fixtures — `src/adapters/skills/plan/references/fixtures/`

`source-grill-v2.json` (a v2 grill result: artifacts `Product`, `CreateProduct`, `CreateProductEndpoint`,
an `errorCatalog` with 404 and 409, an `isolation` string), `plan-valid.json` (a design that passes, using
`create` files only so no anchor resolution is needed), and one fixture per rejection:
`plan-two-chosen.json`, `plan-three-alternatives.json`, `plan-alternative-no-tradeoff.json`,
`plan-unknown-guideline.json`, `plan-layer-contradiction.json`, `plan-update-without-files-read.json`,
`plan-create-with-body.json`, `plan-error-catalog-drift.json`, `plan-anchor-ambiguous.json`.

Each rejection fixture must differ from `plan-valid.json` in exactly the one thing it is named after — a
fixture that rejects for two reasons proves neither.

### 4. `src/adapters/skills/plan/evals/contract_rules.py`

Exports `RULES` (tuple of `(id, expectation, callable)`; see `evals/harness.py` — the runner discovers
`evals/*_rules.py`, add only this module). `CONTRACT-00` the valid design passes, then one rule per
rejection fixture (`CONTRACT-01` … `CONTRACT-09`) asserting **the specific message**, not merely that it
failed. `plan-anchor-ambiguous.json` runs against a temp project the eval writes itself (two identical
anchor strings in one file); never commit a fixture project.

## Gate (all must pass before you report)

```bash
npm run typecheck && npm test
python3 src/adapters/skills/plan/scripts/eval.py        # passed > 0, failed = 0
python3 src/adapters/skills/plan/scripts/validate-plan.py \
  src/adapters/skills/plan/references/fixtures/plan-valid.json <phaseId> <workflowId> \
  --source src/adapters/skills/plan/references/fixtures/source-grill-v2.json
```

## Do not touch

`src/adapters/skills/plan/references/{plan-result-v2.schema.json,planning.schema.json,guideline-contract.md,knowledge-clis.md}`
(the schemas are frozen — if you believe a field is wrong, write it in `REPORT.md`, do not edit),
`src/adapters/skills/plan/evals/{__init__.py,harness.py}`, `src/adapters/skills/plan/scripts/eval.py`,
`.agent-runtime/`, the knowledge CLIs, any `.ts` file, any other worktree.

## Report

When the gate is green: commit, then write `REPORT.md` at the worktree root with: files created, the eval
numbers (`{passed, failed, total}`), which invariants you implemented where, and any schema ambiguity you
hit (write the question, do not change the schema).

---
name: plan
description: Turns an approved grill contract into a design a human can approve — affected components, at most two alternatives with one chosen, decisions each citing a guideline rule, and tasks whose files carry contracts and whose tests carry behaviour specs. Read-only. Use when the user says "/plan", "plan this", "desenha o plano", or right after a grill contract was approved.
---

# /plan

## Overview

plan is the second stage of the agentic SDLC: `grill-me` → **plan** → implement. It receives an approved
contract and produces a **design**, never code. Code is authored in IMPLEMENTING, from the contract each
task carries.

Read-only means read-only: this stage opens files, cites guidelines and writes one result document. It
never edits the governed project.

## Preconditions

- The grill contract exists and is approved (`workflow.phases.grill.status = approved`).
- The project is governed: `.agent-runtime/planning.json` exists. If it does not, stop and tell the user to
  run `.agent-runtime/setup-guidelines <target>` — exit code 5 from any CLI below means exactly that.
- The CLIs are reachable at `.agents/skills/plan/scripts/`.

## Steps

### 1. Read the contract

Read the approved grill contract. Its `questions[].answer` entries are the requirements; anything the
contract does not answer is a question for the human gate, not an invention.

### 2. Map the project

```bash
python3 .agents/skills/plan/scripts/index-project.py --target <root> --format json
```

Signatures only, never bodies. Use it to find what already exists before designing anything new.

### 3. Read the shape of every kind the change touches

```bash
python3 .agents/skills/plan/scripts/describe-kind.py --target <root> --kind <kind>
```

Start at `guideline.md` (≤ 60 lines), then only what the current step needs: `rules.md` to cite a decision,
`templates/<role>.md` for a file contract, `test-shape.md` for a test spec. The reading order is in
`references/guideline-contract.md`.

Exit 3 (unknown kind) or 4 (guideline missing) is a hard stop: a shape you could not read is a shape you do
not invent.

### 4. For an update, see how the project already does it

```bash
python3 .agents/skills/plan/scripts/find-examples.py --target <root> --kind <kind> [--path <file>]
```

Nearest instances, snippets of at most 12 lines. An empty list is a fact: the project has no instance yet.

### 5. Design before tasks

- **Affected components**: what this change touches, by package and by file role.
- **Alternatives**: at most two, exactly one chosen, each with the reason and the cost of the other.
- **Decisions**: one per real fork, each citing a guideline rule (`RULE-<KIND>-NN`) or a written project
  convention. A decision without a source is an opinion and does not belong in the plan.

### 6. Task list

One task per unit a single agent can implement and verify:

- `files[]` — path, action (`create` | `update`), role, and the **contract**: signatures, fields, struct
  shape. Never a body.
- `tests[]` — path and the **spec**: which behaviours the test proves, named as the use case, not as the
  repository. Never a test body.
- `verification` — the commands that will prove the task: build, vet, test.

Fill `assets/templates/plan.md` for the document the human reads at the gate; `assets/templates/decision.md`
for each decision row. Templates carry the shape, never the content.

### 7. Validate before the gate

```bash
python3 .agents/skills/plan/scripts/validate-plan.py --target <root> --plan <result.json>
```

The validator owns the invariants (alternatives ≤ 2 and exactly one chosen, every decision cites a
guideline, every task names at least one file, no body in a contract). A plan that fails the validator never
reaches the human.

### 8. Stop at the gate

Present the plan and wait. Approval is the human's, not the model's: no step of this skill decides that the
plan is good enough.

## Examples

Example 1 — new endpoint

User says: `/plan` with an approved contract for "deposit into an account".
Actions: `index-project` → `describe-kind http-endpoint` and `command-handler` → `find-examples` for both →
design with one alternative chosen (reuse the existing error mapper) → three tasks (command, handler,
endpoint) → `validate-plan` → present.

Example 2 — update an aggregate

User says: `/plan` with a contract that adds a rule to `Account`.
Actions: `index-project` → `describe-kind aggregate` → `find-examples --kind aggregate` → design: the rule
lives in the aggregate, the handler only passes the value → one task for the aggregate, one for its test,
one for the call site → `validate-plan` → present.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| CLI exits 5 | `.agent-runtime/planning.json` missing | `setup-guidelines <target>` |
| CLI exits 4 | kind exists, guideline absent | seed the project again; do not invent the shape |
| `validate-plan` rejects a decision | no guideline cited | cite a `RULE-<KIND>-NN` or drop the decision |
| A task has no file | the task is a step, not a task | merge it into the task that changes a file |

## References

- `references/guideline-contract.md` — what a guideline is and how to read it in layers.
- `references/knowledge-clis.md` — the three CLIs, exit codes and output contracts.
- `references/plan-result-v2.schema.json` — the result the gate consumes.
- `references/planning.schema.json` — how `.agent-runtime/planning.json` is shaped.
- `assets/templates/plan.md`, `assets/templates/decision.md` — the human-facing shape.

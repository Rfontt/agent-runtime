# What each step decides

`SKILL.md` carries the order and the commands. This file carries the judgement behind them, so the entry
point stays readable.

## Step 3 — how deep to read a guideline

`guideline.md` first (≤ 60 lines: when to use, where it lives, the index). Then only the file the current
step needs: `rules.md` to cite a decision, `templates/<role>.md` for a file contract, `test-shape.md` for a
test spec, `examples/<role>.go` when the shape is not obvious, `anti-patterns.md` when a rule is ambiguous.
Never the whole directory: a guideline read end to end is a context budget spent on sections the change does
not touch.

## Step 5 — design

- **Affected components**: by package and by file role. Not "the endpoint" — `handler`, `request`,
  `command`, `aggregate`.
- **Alternatives**: at most two, exactly one chosen, each with its reason and the cost of the road not taken.
- **Decisions**: one per real fork. Two decisions in one row is two rows.

## Step 6 — a task

- `files[]` — path, action (`create` | `update`), role, and the **contract**: signatures, fields, struct
  shape. Never a body: the body is IMPLEMENTING's work, and a body in the plan turns the next stage into
  "apply patch".
- `tests[]` — path and the **spec**: which behaviours the test proves, named in the language of the use case,
  not of the repository or the database.
- `verification` — the commands that will prove the task: build, vet, test.

A task with no file is not a task; it is a step inside another task.

## Step 7 — what the validator owns

Alternatives ≤ 2 with exactly one chosen, every decision citing a guideline, every task naming at least one
file, no body inside a contract, every test carrying a spec. The skill does not re-check any of it: it runs
the validator and believes the exit code.

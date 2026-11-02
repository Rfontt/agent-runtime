---
name: create-aggregate
description: Scaffolds a new DDD aggregate in a Go project following event-driven-architecture conventions. Use when adding a domain entity, aggregate root, or domain model.
---

# Create Aggregate

## When to Use

Use when the user asks to create a new aggregate, domain entity, or aggregate
root in a Go project that follows DDD + Hexagonal conventions.

## Preconditions

The governed project must have:
- `internal/domain/` directory
- `internal/domain/aggregate_id.go` declaring the `AggregateID` type
- No existing directory at `internal/domain/{name}/`

If any precondition fails, the skill stops and reports the problem.
No files are created or modified on failure.

## Workflow

### 0. From workflow (optional)

When dispatched by the grill-me orchestrator, accept `--from-workflow <uuid>` to read
the grill result from `.agent-runtime/workflows/<uuid>.json`. Extract the relevant
answers for this layer (domain) and use them as defaults. The user can override with
explicit flags.

```bash
python .agents/skills/create-aggregate/scripts/eval.py --target-dir <root> --name <Name> --from-workflow <uuid>
```

The eval will validate PRE-03: workflow exists, phase state is `AWAITING_APPROVAL`,
and `result` is not null.

### 1. Gather inputs

Ask the user:
- Aggregate name (PascalCase, e.g. `Order`, `Product`)
- Fields: name and Go type for each (e.g. `Description string`, `Amount float64`)

Do not guess names or types — ask explicitly.

### 2. Validate inputs

```bash
python .agents/skills/create-aggregate/scripts/validate.py \
  --target-dir <project_root> \
  --name {Name} \
  --fields "{fields_json}"
```

Returns `{ "valid": true }` or `{ "valid": false, "errors": [...] }`.

If validation fails, report errors to the user and ask for corrections.
No files are written until validation passes.

### 3. Scaffold

```bash
python .agents/skills/create-aggregate/scripts/scaffold.py \
  --target-dir <project_root> \
  --name {Name} \
  --fields '{fields_json}'
```

Generates in `internal/domain/{name}/`:
- `{name}.go` — aggregate struct, factory (`New{Name}`), validation, business methods
- `{name}_exceptions.go` — domain error types

Uses the existing `AggregateID` type from `aggregate_id.go`.
Never overwrites existing files.

### 4. Verify

```bash
go build ./internal/domain/{name}/...
go vet ./internal/domain/{name}/...
```

### 5. Evaluate quality

```bash
python .agents/skills/create-aggregate/scripts/eval.py \
  --target-dir <project_root> \
  --name {Name}
```

Returns structured JSON with pass/fail per quality rule (files, factory, setters, infra
imports, build, vet).

### 6. Tests are out of scope

This skill does not generate tests. To write them, load the `test-domain` skill and run its
`aggregate` command. That skill owns the aggregate test patterns, the fixture rules, and the
test eval.

## Constraints

- Never create a repository — that is a separate skill.
- Never modify files outside `internal/domain/{name}/`.
- Never overwrite existing files.
- Use the project's existing `AggregateID` type; do not generate a new one.
- The aggregate struct uses `ID` as the field name (matching the reference project).
- Factory function is named `New{Name}`, takes `ID` as first parameter, returns `(*{Name}, error)`.
- Error types implement the `error` interface with `Error() string`.
- Business methods operate on value receivers where possible.

## Examples

### Input
```
name: Product
fields: [
  {"name": "Description", "type": "string"},
  {"name": "Price", "type": "float64"}
]
```

### Generated files

`internal/domain/product/product.go` — struct `Product` with fields `ID`, `Description`, `Price`; `NewProduct(id ID, description string, price float64) (*Product, error)`; `validate()` method.

`internal/domain/product/product_exceptions.go` — `ProductAlreadyExistsError`, `ProductNotFoundError`.

Tests are not part of this skill. Run the `test-domain` skill's `aggregate` command next.
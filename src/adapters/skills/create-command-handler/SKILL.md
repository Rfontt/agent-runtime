---
name: create-command-handler
description: Scaffolds a command handler in the application layer of a Go DDD project. Use when adding a use case, command handler, or application service.
---

# Create Command Handler

## When to Use

Use when the user asks to create a command handler, use case, or application
service in a Go project that follows DDD + Hexagonal conventions.

## Preconditions

The governed project must have:
- `internal/application/` directory
- `internal/domain/{aggregate}/` directory with the aggregate and its repository interface
- No existing handler directory at `internal/application/{aggregate}/command/`

## Workflow

### 0. From workflow (optional)

When dispatched by the grill-me orchestrator, accept `--from-workflow <uuid>` to read
the grill result from `.agent-runtime/workflows/<uuid>.json`. Extract the relevant
answers for this layer (application) and use them as defaults. The user can override
with explicit flags.

```bash
python .agents/skills/create-command-handler/scripts/eval.py --target-dir <root> --aggregate <Aggregate> --action <Action> --from-workflow <uuid>
```

The eval will validate PRE-03: workflow exists, phase state is `AWAITING_APPROVAL`,
and `result` is not null.

### 1. Gather inputs

Ask the user:
- Aggregate name (must already exist in `internal/domain/`)
- Action name (PascalCase, e.g. `Create`, `Update`, `Transfer`)
- Command fields: name and Go type for each

### 2. Validate inputs

```bash
python .agents/skills/create-command-handler/scripts/validate.py \
  --target-dir <project_root> \
  --aggregate {Aggregate} \
  --action {Action} \
  --fields "{fields_json}"
```

### 3. Scaffold

```bash
python .agents/skills/create-command-handler/scripts/scaffold.py \
  --target-dir <project_root> \
  --aggregate {Aggregate} \
  --action {Action} \
  --fields '{fields_json}'
```

Generates in `internal/application/{aggregate}/command/`:
- `{action}_{aggregate}_command.go` — Command and Result structs
- `{action}_{aggregate}_command_handler.go` — Handler with UseCase interface
- `errors.go` — Sentinel errors (only if file does not already exist)

### 4. Verify

```bash
go build ./internal/application/{aggregate}/command/...
go vet ./internal/application/{aggregate}/command/...
```

### 5. Evaluate quality

```bash
python .agents/skills/create-command-handler/scripts/eval.py \
  --target-dir <project_root> \
  --aggregate {Aggregate}
```

### 6. Tests are out of scope

This skill does not generate tests. To write them, load the `test-application` skill and run
its `command` command; it owns the handler test patterns, the doubles, and the test eval.

## Constraints

- Never implement business rules in the handler — delegate to the aggregate.
- Never instantiate a concrete repository adapter — use the interface from domain.
- The handler struct holds only interfaces (ports), never concrete types.
- `errors.go` is created only if absent; existing declarations are not overwritten.
- The `Handle` method receives `context.Context` as first parameter.
- Command and Result are plain structs in the same file.

## Examples

### Input
```
aggregate: Product
action: Create
fields: [{"name": "Description", "type": "string"}, {"name": "Price", "type": "float64"}]
```

### Generated files

`create_product_command.go` — `CreateProductCommand` and `CreateProductResult` structs.

`create_product_command_handler.go` — `CreateProductUseCase` interface, `CreateProductCommandHandler` struct with `product.ProductRepository`, `Handle(ctx, cmd)` method.

`errors.go` — `ErrProductNotFound` sentinel (only if file does not exist).

Tests are not part of this skill. Run the `test-application` skill's `command` command next.
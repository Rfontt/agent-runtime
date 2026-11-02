---
name: http-create-endpoint
description: Scaffolds an HTTP endpoint in the adapter layer of a Go DDD project that uses Gin. Use when adding a route, HTTP handler, or API endpoint.
---

# Create HTTP Endpoint

## When to Use

Use when the user asks to create an HTTP endpoint, route, or API handler in a
Go project that follows DDD + Hexagonal conventions with Gin.

## Preconditions

The governed project must have:
- `internal/adapters/http/` directory with `router.go` using `gin.Engine`
- The referenced use case must exist in `internal/application/{name}/command/`
- The route must not already be registered

## Workflow

### 0. From workflow (optional)

When dispatched by the grill-me orchestrator, accept `--from-workflow <uuid>` to read
the grill result from `.agent-runtime/workflows/<uuid>.json`. Extract the relevant
answers and the `errorCatalog` for this layer (adapters). Use them as defaults. The
user can override with explicit flags.

```bash
python .agents/skills/http-create-endpoint/scripts/eval.py --target-dir <root> --name <Name> --action <Action> --from-workflow <uuid>
```

The eval will validate:
- **PRE-03**: workflow exists, phase state is `AWAITING_APPROVAL`, and `result` is not null.
- **HTTP-11**: no error code mapped to more than one HTTP status in `error_handler.go`.
- **HTTP-12**: every `errorCatalog` entry from the grill result has a mapping in `error_handler.go`.

### 1. Gather inputs

Ask the user:
- Resource name (PascalCase aggregate, e.g. `User`, `Account`)
- Action name (PascalCase, e.g. `Create`, `Update`)
- HTTP method (defaults to `POST` for Create actions)
- Route path (e.g. `/users`, `/accounts`)
- Request fields
- Response fields

### 2. Validate inputs

```bash
python .agents/skills/http-create-endpoint/scripts/validate.py \
  --target-dir <project_root> \
  --name {Name} \
  --action {Action} \
  --method {Method} \
  --route {Route} \
  --request-fields "{fields_json}" \
  --response-fields "{fields_json}"
```

### 3. Scaffold

```bash
python .agents/skills/http-create-endpoint/scripts/scaffold.py \
  --target-dir <project_root> \
  --name {Name} \
  --action {Action} \
  --method {Method} \
  --route {Route} \
  --request-fields '{fields_json}' \
  --response-fields '{fields_json}'
```

Generates in `internal/adapters/http/`:
- `handler/{name}_http_handler.go` — Gin handler
- `request/{action}_{name}_request.go` — Request DTO
- `response/{action}_{name}_response.go` — Response DTO
- `error_handler.go` — Error mapping (only if absent)

### 4. Update router

```bash
python .agents/skills/http-create-endpoint/scripts/update_router.py \
  --target-dir <project_root> \
  --name {Name} \
  --action {Action} \
  --method {Method} \
  --route {Route}
```

Uses a Go helper (`router_patch/main.go`) with `go/parser`, `go/ast`, and
`go/format` to safely add the route. Idempotent — preserves existing routes.

### 5. Verify

```bash
go build ./internal/adapters/http/...
go vet ./internal/adapters/http/...
```

### 6. Evaluate quality

```bash
python .agents/skills/http-create-endpoint/scripts/eval.py \
  --target-dir <project_root> \
  --name {Name}
```

### 7. Tests are out of scope

This skill does not generate tests. To write them, load the `test-adapter` skill and run its
`http` command. That skill owns the Gin test patterns, the recorder rules, and the test eval.

## Constraints

- Never implement business rules in the HTTP handler — delegate to the use case.
- Never access the database directly — go through the application layer.
- The handler struct holds only the use case interface.
- `error_handler.go` is created only if absent.
- Response DTO uses snake_case JSON tags.
- Request DTO uses `binding:"required"` tags for mandatory fields.
- Router update is idempotent and never removes existing routes.

## Examples

### Input
```
name: User
action: Create
method: POST
route: /users
request_fields: [{"name": "FullName", "type": "string"}, {"name": "Email", "type": "string"}]
response_fields: [{"name": "ID", "type": "string"}, {"name": "FullName", "type": "string"}]
```

### Generated files

`handler/user_http_handler.go` — `UserHTTPHandler` struct with `Create` method.

`request/create_user_request.go` — `CreateUserRequest` struct with binding tags.

`response/create_user_response.go` — `CreateUserResponse` struct with `NewCreateUserResponse` constructor.

`router.go` — new `router.POST("/users", userHandler.Create)` line added.
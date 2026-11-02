# A kind is a family of files, not one file

The governed project splits one concept across several files — an HTTP endpoint is a handler, a request
DTO, a response DTO, an error mapper and a router entry, each in its own directory. `planning.json`
declares that family per kind:

```jsonc
{
  "kind": "http-endpoint",
  "layer": "adapters",
  "guideline": "go/adapters/http/http-endpoint",
  "files": [
    { "role": "handler",       "path": "internal/adapters/http/handler/{slug}_http_handler.go",
                               "testPath": "internal/adapters/http/{slug}_http_handler_test.go" },
    { "role": "request",       "path": "internal/adapters/http/request/create_{slug}_request.go" },
    { "role": "response",      "path": "internal/adapters/http/response/create_{slug}_response.go" },
    { "role": "error-handler", "path": "internal/adapters/http/handler/error_handler.go",
                               "optional": true },
    { "role": "router",        "path": "internal/adapters/http/router.go", "optional": true }
  ]
}
```

The guideline follows: `## Where it lives` states every role and where it lives, `templates/<role>.md`
gives the shape of **each** role, and `examples/` carries one file per role, named after the role
(`examples/handler.go`, `examples/request.go`, …) so the planner can open exactly the pattern it needs.
A kind that declares a role it does not describe, or describes a file the family does not declare, is a
rejection (`GDL-ROLE-01`).

# `find-examples.py` — how an edit is done here

```bash
find-examples.py --target <root> --kind <kind> [--path <file>] [--pattern <regex>] [--max <n>]
```

Answers the "for updates, verify how to do that in the project" step: it returns existing instances of the
same kind (or of a pattern inside a file), nearest first, with just enough context to imitate the shape.
`--max` defaults to 5; a snippet is at most 12 lines.

```jsonc
[
  { "kind": "http-endpoint",
    "path": "internal/adapters/http/router.go",
    "anchor": "router.POST(\"/accounts\", h.Create)",
    "snippet": "...",
    "score": 0.87,
    "why": "same kind, same layer, registered in this router" }
]
```

Exit 3 when the kind is not in `planning.json`; exit 0 with `[]` when the kind is known but the project has
no instance yet (that is a fact the planner must see, not an error).

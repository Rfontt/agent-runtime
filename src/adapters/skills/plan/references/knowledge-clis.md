# Knowledge CLIs

Three read-only scripts that give the planner its facts. They never write, never fetch, and their exit
codes are part of the contract. All three read `<target>/.agent-runtime/planning.json` first.

Shared exit codes:

| code | meaning |
|---|---|
| 0 | ok |
| 2 | the target is not a governed project (no `go.mod`, no `git`), or not the workspace root |
| 3 | unknown kind |
| 4 | the kind exists but its guideline file is missing |
| 5 | `.agent-runtime/planning.json` is missing → run `setup-guidelines <target>` |

Every command prints JSON on stdout and human lines on stderr. A failure prints `{ "error": "CODE", "message": "..." }`
on stdout and exits non-zero, so a caller never has to parse prose.

---

## 1. `index-project.py` — the project map

```bash
index-project.py --target <root> [--format json|text] [--limit <n>]
```

Builds the signature-level map the planner researches against. It reads files to extract signatures; it
never emits bodies. `--limit` caps how many files it opens per package (default 200) and reports
`truncated: true` instead of silently cutting.

```jsonc
{
  "schemaVersion": 1,
  "target": "/abs/path",
  "baseCommit": "<sha>",
  "packages": [
    {
      "name": "product",
      "importPath": "project/internal/domain/product",
      "dir": "internal/domain/product",
      "types": [{ "name": "Product", "kind": "struct", "signature": "type Product struct { ID ID; ... }" }],
      "funcs": [{ "name": "NewProduct", "signature": "func NewProduct(id ID, description string) (*Product, error)" }]
    }
  ],
  "artifacts": [
    { "kind": "aggregate", "path": "internal/domain/product/product.go",
      "exists": true, "testPath": "internal/domain/product/product_test.go", "testExists": true }
  ],
  "truncated": false,
  "generatedAt": "<iso8601>"
}
```

`--format text` prints one line per package (`package <name> <dir> <n> types <m> funcs`) and one per
artifact (`artifact <kind> <path> <exists|missing>`), so the planner can read it cheaply.

---

## 2. `find-examples.py` — how an edit is done here

```bash
find-examples.py --target <root> --kind <kind> [--path <file>] [--pattern <regex>] [--max <n>]
```

Answers the "for updates, verify how to do that in the project" step: it returns existing instances of
the same kind (or of a pattern inside a file), nearest first, with just enough context to imitate the
shape. `--max` defaults to 5; a snippet is at most 12 lines.

```jsonc
[
  { "kind": "http-endpoint",
    "path": "internal/adapters/http/router.go",
    "anchor": "mux.HandleFunc(\"POST /users\", h.CreateUser)",
    "snippet": "...",
    "score": 0.87,
    "why": "same kind, same layer, registered in this router" }
]
```

Exit 3 when the kind is not in `planning.json`; exit 0 with `[]` when the kind is known but the project
has no instance yet (that is a fact the planner must see, not an error).

---

## 3. `describe-kind.py` — the guideline lookup

```bash
describe-kind.py --target <root> (--kind <kind> | --list)
```

```jsonc
{ "kind": "aggregate",
  "layer": "domain",
  "path": "internal/domain/{slug}/{slug}.go",
  "testPath": "internal/domain/{slug}/{slug}_test.go",
  "guidelinePath": ".agent-runtime/guidelines/aggregate.md",
  "provided": true }
```

`--list` prints every kind as `{kind, layer, guidelinePath, provided}`. Exit 3 for an unknown kind,
exit 4 when the kind exists in `planning.json` but its guideline file is absent — the planner must never
invent a shape it could not read.

---

## Why these three and not a search tool

- They make the research **reproducible**: the same commit produces the same map.
- They cap the planner's context: the map is signatures, not source; `find-examples` is a snippet, not a
  file.
- They turn "the planner says it looked" into evidence: `context.filesRead` and `context.guidelinesUsed`
  in the result are checked by the validator against what the CLIs actually returned.

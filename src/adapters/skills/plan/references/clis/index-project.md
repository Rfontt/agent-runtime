# `index-project.py` — the project map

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

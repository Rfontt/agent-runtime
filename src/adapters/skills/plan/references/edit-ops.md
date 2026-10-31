# Edit ops

An update in a plan is `{path, scope, anchor, line_hint, op, payload}`. The anchor has to
resolve to exactly one declaration in the file; the op then edits text inside that
declaration and never a guessed line number. `line_hint` is the line validate-plan
resolved and refreshed, and apply_ops only uses it for reporting: the range always comes
from the anchor.

## How a range is resolved

1. `anchor` is searched literally (fixed string, one match per line) in `path`.
2. Zero matches is `missing`, more than one is `ambiguous`; both stop validate-plan and
   verify-plan. Never fix an ambiguous anchor by numbering the occurrence: give the
   declaration a longer, unique anchor, or split the step.
3. The range starts at the anchor line and ends at the line where brace depth returns to
   zero, so a `func`, `type ... interface` or `type ... struct` block is addressed as a
   whole. `scope` is the declaration that owns the edit and has to resolve exactly once
   too.

Inside the range:

- `add_interface_method` and `add_struct_field` insert before the closing `}` at the
  member indentation; `add_struct_field` keeps the name column aligned with the existing
  fields so the result stays gofmt-clean.
- `add_route` and `add_di_registration` insert a statement into a function body;
  `add_di_registration` inserts before the first `return`, so the registration runs.
- `add_import` ignores the range and edits the file's import block: it inserts the path
  in sorted order, converts a single-line import into a block when needed, and refuses a
  path that is already imported.
- `replace_symbol_body` replaces everything between the declaration's `{` and its
  closing `}`, re-indenting the body.

## The vocabulary

| op | payload | range must be |
|----|---------|---------------|
| `add_interface_method` | `{"signature": "Save(ctx context.Context, product Product) error"}` | a `type X interface {` block |
| `add_struct_field` | `{"name": "limit", "type": "int", "tag": "json:\"limit\""}` (`tag` optional) | a `type X struct {` block |
| `add_route` | `{"statement": "mux.HandleFunc(\"POST /products\", h.Create)"}` | a `func` |
| `add_di_registration` | `{"statement": "container.Products = product.NewMemoryProductRepository()"}` | a `func` |
| `add_import` | `{"path": "errors"}`, `{"path": "net/http", "alias": "stdhttp"}` | a `func` (the range is not used) |
| `replace_symbol_body` | `{"body": "p.Name = name\nreturn p, nil"}` | a `func` with a brace block |

Payload rules:

- Unknown payload fields are rejected, so a typo never becomes a silent no-op.
- Every statement and signature is a single line; a multi-line body belongs to
  `replace_symbol_body`.
- `body` is written without indentation: apply_ops adds the body indentation of the
  declaration it replaces.
- `tag` is written bare (`json:"limit"`); apply_ops adds the backticks Go requires, and
  aligns the field name column so the result stays gofmt-clean.

## Examples

Add the port method:

```json
{
  "path": "internal/domain/product/repository.go",
  "scope": "type ProductRepository interface",
  "anchor": "type ProductRepository interface",
  "line_hint": 12,
  "op": "add_interface_method",
  "payload": {"signature": "Save(ctx context.Context, product Product) error"}
}
```

Guard the rename rule:

```json
{
  "path": "internal/domain/product/repository.go",
  "scope": "func (p Product) Rename(name string) (Product, error)",
  "anchor": "func (p Product) Rename(name string) (Product, error)",
  "line_hint": 9,
  "op": "replace_symbol_body",
  "payload": {"body": "if name == \"\" {\n\treturn p, errors.New(\"name is required\")\n}\np.Name = name\nreturn p, nil"}
}
```

Register the route:

```json
{
  "path": "internal/adapters/http/router.go",
  "scope": "func Register(mux *http.ServeMux, h *Handler)",
  "anchor": "func Register(mux *http.ServeMux, h *Handler)",
  "line_hint": 13,
  "op": "add_route",
  "payload": {"statement": "mux.HandleFunc(\"POST /products\", h.Create)"}
}
```

## What the dry run proves and what it cannot

`verify-plan.py` copies the governed project into a temporary mirror, materialises every
`new_file` as an empty `package <folder>` stub, applies the updates in `steps` order,
then runs `gofmt -l` on the touched files and `go build ./...` in the mirror. It writes
nothing to the target.

- An op that references a symbol a *later* step creates fails the build. That is
  information, not a bug: the plan is ordering its own work and the dry run says the
  order does not compile yet. Keep each update compiling against the code that exists at
  its step, and let the new files carry the new symbols.
- `gofmt -l` must print nothing. `add_struct_field` aligns the field column for you; a
  hand-written statement that is not gofmt-clean fails the dry run instead of landing.
- A stub is not an implementation. The dry run proves coordinates, anchors and ops; the
  implement agents still write the files.

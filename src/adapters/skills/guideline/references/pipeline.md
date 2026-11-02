# Gate pipeline

## Order

The gate is deliberately sequential:

1. `validate.py`
2. `checks.py`
3. `lint.py`
4. `eval.py`

Validation is first because file placement and declaration shape should fail before the
slower lint run. The rule checks come next because they read the same source statically and
answer the catalog's own rule ids. Lint is third because import direction is cheaper to fix
than catalog content. Catalog eval is last because it judges the guidance used by all
layers.

## Layer selection

The canonical order is `domain`, `application`, `adapters`. `http` and `adapter` are
aliases for `adapters`. Repeated `--layer` values are deduplicated and restored to this
order, regardless of command-line order.

With no `--layer`, all three layers run. With one `--layer`, every result should belong to
that layer; a catalog-wide eval family under `go/evals` is attributed to the selected layer
when that layer is the only one requested.

## Catalog resolution

The skill reads `<target>/.agent-runtime/planning.json`. The catalog root is then selected
from, in order:

1. an explicit `catalogRoot`, `guidelinesRoot`, or `guidelinesPath` in planning data;
2. the repository catalog at `src/adapters/guidelines` when it exists;
3. the seeded catalog beside planning at `.agent-runtime/guidelines`;
4. an equivalent catalog beside the skill when the skill is run from source.

Kind paths may be declared as `<layer>/<kind>` or `go/<layer>/[<adapter>/]<kind>`, and the
resolver accepts either form against the selected root.

Catalog eval families are found by walking `evals/` directories and loading every
`*_rules.py` module. A directory under `go/domain/evals`, `go/application/evals`, or
`go/adapters/evals` (or `go/adapters/<adapter>/evals`) belongs to that layer. Families
under `go/evals` judge the whole catalog. When no split families exist, the skill reads the legacy
`eval/rules/{roles,tree,content,seeding,fixtures}.py` modules so projects seeded before
the layer split remain runnable.

## Result provenance

Every result keeps its original rule id and evidence. The gate adds:

- `concern`: `validation`, `lint`, or `eval`;
- `layer`: when the result can be attributed to one layer;
- `module`: for catalog eval results, the `*_rules.py` module that produced it;
- `severity`: `error` when the producer did not supply one.

The summary fields are always derived from `results`; they are never independently
reported.

# Validations — the governed project's conformance rules

The guideline catalog says **how** a kind is written. This directory says what the project must **not**
look like: structure, architecture, design and conversion rules, grouped by layer, each of them failing
the build when the project drifts.

It is a different target from `validate-guidelines.py`: that one judges the catalog, this one judges the
code of the governed project.

## Tree

```
.agent-runtime/validations/
  README.md                     this contract
  run.py                        python3 .agent-runtime/validations/run.py --target <root> [--layer <name>]
  harness.py                    {results, passed, failed, total}, exit 1 on failure
  support.py                    target paths, go list, file walk, regex helpers
  domain/rules/{structure,architecture,design}.py
  application/rules/{structure,architecture,design}.py
  adapters/http/rules/{structure,conventions,design}.py
```

One module per (layer, family). Each exports `RULES`, a tuple of `(id, expectation, callable)` where the
callable returns `None` when the rule holds and a message when it does not. `run.py` imports the layers in
order — domain, application, adapters — and concatenates.

## Rule ids

`<LAYER>-<FAMILY>-<NN>`, uppercase, two digits, stable. `adapters` adds the adapter name:
`ADAPTERS-HTTP-STRUCT-01`. Removing or renumbering a rule is a breaking change for every report that cited it.

| Family | What it judges |
|---|---|
| `STRUCT` | where files live and what each file declares — the shape of the tree |
| `ARCH` | which package may import which — the dependency direction |
| `DESIGN` | the design commitments: invariants in the domain, no business rules in a handler, one mapper for errors |
| `CONV` | conversions across a boundary: request → command, result → response, and what must never leak |

## v1 rules

### domain

- `DOMAIN-STRUCT-01` — the package of an aggregate declares the aggregate, its exceptions and its
  repository port in separate files (a `{slug}.go` holding the port, or a `{slug}_repository.go` holding
  the aggregate, is a failure).
- `DOMAIN-ARCH-01` — the domain imports neither `application`, `adapters`, `net/http`, `database/sql` nor
  `github.com/gin-gonic/gin`.
- `DOMAIN-DESIGN-01` — every exported aggregate has an unexported `validate()` and a `New<Name>` factory;
  no exported field-mutating setter.

### application

- `APPLICATION-STRUCT-01` — a command and its handler live in **different files**: for every
  `{name}_command_handler.go`, the `{name}_command.go` must exist and the handler file must not declare
  the command type. *(the case Rita raised)*
- `APPLICATION-STRUCT-02` — a handler file declares exactly one handler type, and a command file exactly
  one command type.
- `APPLICATION-ARCH-01` — the application imports neither `adapters`, `net/http`, `github.com/gin-gonic/gin`
  nor `database/sql`.
- `APPLICATION-DESIGN-01` — a command handler does not construct aggregates: no `New<Aggregate>(` call
  inside the handler body (that belongs to the domain factory it calls through the port).

### adapters/http

- `ADAPTERS-HTTP-STRUCT-01` — handler, request DTO and response DTO live in their own directories
  (`http/handler/`, `http/request/`, `http/response/`); a handler file that also declares a DTO is a
  failure.
- `ADAPTERS-HTTP-CONV-01` — a request or response DTO never carries a domain or application type: no
  import of `internal/domain/…` or `internal/application/…` in `request/` or `response/`.
- `ADAPTERS-HTTP-DESIGN-01` — the handler does not write an HTTP status for a use case error: every error
  path goes through the single error mapper (`writeError`), so no second `ctx.JSON(…5xx…)` for an error.

## How it runs

```bash
python3 .agent-runtime/validations/run.py --target ~/Documents/projects/event-driven-architecture
python3 .agent-runtime/validations/run.py --target . --layer application
```

`setup-guidelines` seeds this directory with the catalog, so a governed project carries its own rules.

## Where it plugs in

- `implement` runs it after each slice, next to `go build`/`go vet`/`go test`.
- The planner reads it to know what a valid design must not violate (it cites a rule id in
  `decisions[]`).
- CI runs it against the repository.

Every rule must be **deterministic**: `go list` for imports, the file tree for structure, and regular
expressions over declaration text for the rest. No model, no network, no heuristic that needs a human
verdict.

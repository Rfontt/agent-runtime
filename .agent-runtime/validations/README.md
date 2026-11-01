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

## Rule sources — a rule without one does not exist

Every rule declares the guideline rule it comes from (`source`), and `run.py` prints it next to the
result. A rule whose source cannot be read in `.agent-runtime/guidelines/**` or in the project's written
conventions is an opinion, and opinions do not belong in a gate: they make the tool argue with the code it
serves. This is why `APPLICATION-DESIGN-01` ("a command handler must not construct an aggregate") was
removed — `RULE-COMMAND-HANDLER-08` states the opposite: the handler delegates business rules to the
aggregate and persists the result.

## The Python rules

| Rule id | Source | Judges |
|---|---|---|
| `DOMAIN-STRUCT-01` | RULE-AGGREGATE-01/10/11 | aggregate, exceptions and repository port in separate planned files |
| `DOMAIN-DESIGN-01` | RULE-AGGREGATE-03/04/05 | `New<Name>`, unexported validation, no exported setter |
| `APPLICATION-STRUCT-01` | RULE-COMMAND-HANDLER-01/03 | a command and its handler in **different files** |
| `APPLICATION-STRUCT-02` | RULE-COMMAND-HANDLER-01/03 | one handler type per handler file, one command type per command file |
| `ADAPTERS-HTTP-STRUCT-01` | RULE-HTTP-ENDPOINT-01/05/06 | handler, request and response in their planned directories; no DTO in the handler file |
| `ADAPTERS-HTTP-DESIGN-02` | RULE-HTTP-ENDPOINT-02/03/04 | the HTTP handler decides nothing: no aggregate construction, no repository |

The import boundaries (`DOMAIN-ARCH-01`, `APPLICATION-ARCH-01`, `ADAPTERS-HTTP-CONV-01`) live in
golangci-lint, one config per layer — see `../lint/README.md`.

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

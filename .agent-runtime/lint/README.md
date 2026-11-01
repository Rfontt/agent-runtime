# Layer lint — the linter owns the boundaries

The boundary rules are declarative and belong to golangci-lint, not to a Python script: it already
ships `depguard` (import policy per package), `staticcheck`, `govet`, `errcheck`, `unused` and
`ineffassign`, and its config is an artefact a reviewer can read.

One config per layer, because a layer is judged on its own packages with its own policy:

```
.agent-runtime/lint/
  generate.py     the CLI: reads the project, renders, writes, --check
  policy.py       the only file that states a policy: BOUNDARIES + SCOPE + CONFIGS
  template.py     the YAML shape and render()
  project.py      module path and planning.json of the governed project
  run.py          the CLI: one golangci-lint per layer, aggregated report
  engine.py       one layer run + parsing the golangci-lint report
  layers.json     generated: layer → {config, packages}
  domain.yml · application.yml · adapters-http-request.yml · adapters-http-response.yml
  eval/
    cases.py      one violation per rule (data only)
    fixture.py    a throwaway module per case, and the verdict
    run_eval.py   the CLI: run the cases, print the contract
```

```bash
python3 .agent-runtime/lint/generate.py --target .          # after setup-guidelines
python3 .agent-runtime/lint/run.py --target .               # the gate
python3 .agent-runtime/lint/eval/run_eval.py                # the rules can fail
```

`generate.py --check` fails instead of writing when a config is stale, so CI catches a `planning.json`
change that was not propagated.

## Which rule ids the linter owns

| Rule id | Config | Denied |
|---|---|---|
| `DOMAIN-ARCH-01` | `domain.yml` | `internal/application`, `internal/adapters`, `net/http`, `database/sql`, `gin` |
| `APPLICATION-ARCH-01` | `application.yml` | `internal/adapters`, `net/http`, `database/sql`, `gin` |
| `ADAPTERS-HTTP-CONV-01` | `adapters-http-request.yml` | `internal/domain`, `internal/application` |
| `ADAPTERS-HTTP-CONV-01` | `adapters-http-response.yml` | `internal/domain` |

`ADAPTERS-HTTP-DESIGN-01` (a use case error never writes its own status) stays with the Python
validations: it needs to know which function is the error mapper, which a package policy cannot express.

## Two facts that cost real time, do not relearn them

- **`files:` globs in depguard resolve against the config directory**, not the module root. With the
  config in `.agent-runtime/lint/`, `internal/domain/**` silently matches nothing and the rule becomes
  decoration. Use `$all` and scope the rule by the package list the run is given.
- **golangci-lint may pretty-print the JSON report.** Parse the whole stdout as one document, not line
  by line; `--output.text.path=stderr` keeps it clean.

`revive` is deliberately not enabled: its `exported`/`package-comments` rules fight a project that does
not document every exported symbol, and a linter that argues with the project gets switched off.

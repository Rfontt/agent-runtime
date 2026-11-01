# Layer lint — the linter owns the boundaries

The boundary rules are declarative and belong to golangci-lint, not to a Python script: it already
ships `depguard` (import policy per package), `staticcheck`, `govet`, `errcheck`, `unused` and
`ineffassign`, and its config is an artefact a reviewer can read.

One config per layer, because a layer is judged on its own packages with its own policy:

```
.agent-runtime/lint/generate.py             writes the configs from planning.json + the module path
.agent-runtime/lint/run.py                  one golangci-lint run per layer, aggregated report
.agent-runtime/lint/layers.json             generated: layer → {config, packages}
.agent-runtime/lint/domain.yml              generated
.agent-runtime/lint/application.yml         generated
.agent-runtime/lint/adapters-http-request.yml   generated
.agent-runtime/lint/adapters-http-response.yml  generated
.agent-runtime/lint/eval/run_eval.py        proves each config rejects its violation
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

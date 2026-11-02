# Lint concern

The lint phase makes golangci-lint own import boundaries. The policy is declarative:
`scripts/lint_runner/policy.py` states the denied packages and package scopes,
`template.py` renders one config per layer, and `engine.py` parses one golangci-lint run
per config.

## Boundaries

| Rule id | Config | Denied |
|---|---|---|
| `DOMAIN-ARCH-01` | `domain.yml` | application, adapters, HTTP, database, gin |
| `APPLICATION-ARCH-01` | `application.yml` | adapters, HTTP, database, gin |
| `ADAPTERS-HTTP-CONV-01` | `adapters-http-request.yml` | domain and application types |
| `ADAPTERS-HTTP-CONV-01` | `adapters-http-response.yml` | domain types |

## Execution

```bash
python3 .agents/skills/guideline/scripts/lint.py --target <root> [--layer <layer>] [--json]
python3 .agents/skills/guideline/scripts/lint.py --target <root> --generate
python3 .agents/skills/guideline/scripts/lint.py --target <root> --check
```

`layers.json` maps each generated config to its packages. A requested logical layer selects
every matching config: `adapters` selects both HTTP configs.

The self-test builds a throwaway Go module per violation:

```bash
cd src/adapters/skills/guideline
python3 -m scripts.lint_runner.evals.run_eval
```

Two facts matter when changing policy:

- depguard `files:` globs resolve against the config directory, so `$all` plus the package
  list is the safe scope;
- golangci-lint may pretty-print its JSON report, so parse the full document before falling
  back to line-delimited documents.
- `revive` stays disabled on purpose: its `exported` and `package-comments` rules fight a
  project that does not document every exported symbol, and a linter that argues with the
  project gets switched off.

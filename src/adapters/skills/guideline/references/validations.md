# Validation concern

The validation phase judges the governed project's code, not the catalog. It is
deterministic: it reads `planning.json`, walks Go files, and uses declaration-aware regular
expressions. It never calls a model or the network.

## Rule families

| Rule id | Catalog source | Judges |
|---|---|---|
| `DOMAIN-STRUCT-01` | `RULE-AGGREGATE-01/10/11` | aggregate, exceptions, and repository port live in separate planned files |
| `DOMAIN-DESIGN-01` | `RULE-AGGREGATE-03/04/05` | `New<Name>`, unexported validation, and no exported field setter |
| `APPLICATION-STRUCT-01` | `RULE-COMMAND-HANDLER-01/03` | a command and its handler live in different planned files |
| `APPLICATION-STRUCT-02` | `RULE-COMMAND-HANDLER-01/03` | one handler type per handler file and one command type per command file |
| `ADAPTERS-HTTP-STRUCT-01` | `RULE-HTTP-ENDPOINT-01/05/06` | handler, request, and response live in planned directories with no DTO in the handler file |
| `ADAPTERS-HTTP-DESIGN-02` | `RULE-HTTP-ENDPOINT-02/03/04` | the HTTP handler constructs no aggregate and holds no repository |

## Execution

```bash
python3 .agents/skills/guideline/scripts/validate.py --target <root> [--layer <layer>]
```

The output is `{results, passed, failed, total}`. Each result retains `id`, `source`,
`message`, and `evidence`, with `concern: validation` and `layer` added by the gate.

The rule modules are under `scripts/validations/<layer>/rules/`. The self-test is:

```bash
cd src/adapters/skills/guideline
python3 -m scripts.validations.evals.run_eval
```

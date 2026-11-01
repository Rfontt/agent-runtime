# Validation Layer Report

## Implemented rules

The Python runner implements six rules:

| Rule id | What it checks |
|---|---|
| `DOMAIN-STRUCT-01` | Aggregate, exceptions and repository port live in separate planned files. |
| `DOMAIN-DESIGN-01` | Every planned aggregate has `New<Name>`, an unexported validation method and no exported field-mutating setter. |
| `APPLICATION-STRUCT-01` | Every command handler has a separate command file, and the handler file does not declare the command. |
| `APPLICATION-STRUCT-02` | A handler file declares one handler type and a command file declares one command type. |
| `APPLICATION-DESIGN-01` | A command handler does not construct a known aggregate with `New<Name>(`. |
| `ADAPTERS-HTTP-STRUCT-01` | Handler, request DTO and response DTO are in their planned directories; the handler file does not declare a DTO. |

The runner is `.agent-runtime/validations/run.py`; it loads layers in domain, application and adapters
order and supports repeatable `--layer` filtering. File paths and roles come from `planning.json`.

The following rules are intentionally not implemented in Python and are assigned to `golangci-lint` in
`.agent-runtime/validations/linter/README.md`: `DOMAIN-ARCH-01`, `APPLICATION-ARCH-01`,
`ADAPTERS-HTTP-CONV-01` and `ADAPTERS-HTTP-DESIGN-01`. No linter binary was installed.

## Reference project

Command:

```bash
python3 .agent-runtime/validations/run.py --target ~/Documents/projects/event-driven-architecture
```

Result: exit 1, 5 passed and 1 failed.

```json
{
  "results": [
    {"id": "DOMAIN-STRUCT-01", "status": "pass", "evidence": "ok"},
    {"id": "DOMAIN-DESIGN-01", "status": "pass", "evidence": "ok"},
    {"id": "APPLICATION-STRUCT-01", "status": "pass", "evidence": "ok"},
    {"id": "APPLICATION-STRUCT-02", "status": "pass", "evidence": "ok"},
    {
      "id": "APPLICATION-DESIGN-01",
      "status": "fail",
      "evidence": "internal/application/account/command/create_account_command_handler.go: handler constructs aggregate Account with NewAccount"
    },
    {"id": "ADAPTERS-HTTP-STRUCT-01", "status": "pass", "evidence": "ok"}
  ],
  "passed": 5,
  "failed": 1,
  "total": 6
}
```

The reference also calls `user.NewUser` from `create_user_command_handler.go`. This is a legitimate
failure of the tightened `APPLICATION-DESIGN-01` contract, so the rule was not weakened.

## Eval

Command:

```bash
python3 .agent-runtime/validations/eval/run_eval.py
```

Result: `passed: 7`, `failed: 0`, `total: 7`. The checks cover every implemented rule, including both
command/handler separation failures: a command declared in the handler file and a handler whose command
file is missing.

`npm run typecheck` passed. `npm test` passed with 22 files and 153 tests.

## Interpretations

- The reference has no `.agent-runtime/planning.json`, so `support.py` uses the validation catalog's
  `planning.json` as a fallback when the target does not carry one.
- Reference command/handler stubs contain only a `package` declaration. They are excluded from
  `APPLICATION-STRUCT-02` so incomplete placeholders do not count as empty implementations.
- The reference aggregate validation methods are named `validateFields`; `DOMAIN-DESIGN-01` accepts an
  unexported method whose name starts with `validate` and is bound to the aggregate receiver.
- `APPLICATION-DESIGN-01` follows the revised contract literally: any `New<Aggregate>(` call inside a
  command handler body fails, regardless of the domain import alias.

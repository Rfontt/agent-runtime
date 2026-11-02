# Failure guide

## Result shape

The gate emits one object:

```json
{
  "results": [
    {
      "id": "DOMAIN-STRUCT-01",
      "status": "fail",
      "severity": "error",
      "message": "aggregate, exceptions and repository port are declared in separate planned files",
      "evidence": "internal/domain/order/order.go: repository port OrderRepository must live in a *_repository.go file"
    }
  ],
  "passed": 0,
  "failed": 1,
  "total": 1
}
```

Use the original rule id, not the summary counts, when citing evidence in a plan or task.

## Validation failures

`evidence` names the offending path, declaration, or missing planned file. `source`
contains the catalog rule ids that justify the check. Fix the declaration or path; do not
edit the validation to match the code.

## Lint failures

Each issue has `path`, `line`, `linter`, and `text`. The text starts with the stable
boundary rule id (`DOMAIN-ARCH-01`, `APPLICATION-ARCH-01`, or
`ADAPTERS-HTTP-CONV-01`). Fix the import or move the code behind the correct port.

## Catalog eval failures

The eval checks the guidance itself. Common evidence:

- a required concern file is missing;
- a role has no template or example;
- a rule id is malformed or duplicated;
- a documented path is absent from planning;
- setup is not idempotent or does not seed an expected artifact;
- a test kind does not ship its fixture builders.

Fix the catalog entry or setup script. A catalog defect is never waived by changing the
governed project's code.

## Setup failures

- `VALIDATION-SETUP`: planning is absent or unreadable, or a planned role cannot be read.
- `LINT-SETUP`: `.agent-runtime/lint/layers.json` is absent. Run
  `lint.py --target <root> --generate`, or re-run `setup-guidelines`.
- `EVAL-SETUP`: planning or a recognizable catalog root is absent, or a family cannot be
  imported.
- `EVAL-DISCOVERY-01`: the selected layer has no eval family. This is a failure, not an
  empty pass.

After fixing setup, rerun the same layer. Never treat an unavailable phase as green.

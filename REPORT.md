# REPORT — guidelines catalog and layout

## Files created

- `.agent-runtime/guidelines/aggregate.md`
- `.agent-runtime/guidelines/command-handler.md`
- `.agent-runtime/guidelines/http-endpoint.md`
- `.agent-runtime/guidelines/domain-test.md`
- `.agent-runtime/guidelines/application-test.md`
- `.agent-runtime/guidelines/adapter-test.md`
- `.agent-runtime/planning.json`
- `.agent-runtime/setup-guidelines`
- `src/adapters/skills/plan/scripts/validate-guideline.py`
- `src/adapters/skills/plan/evals/guideline_rules.py`

Local commit: `6d72486 feat(plan): add governed guideline catalog and layout`.

## Gate

- `npm run typecheck`: passed
- `npm test`: 22 files, 153 tests passed
- `validate-guideline.py --target .`: passed with no violations
- `eval.py`: `{passed: 6, failed: 0, total: 6}`

## Deliberately left out

- No extra guideline kinds beyond the six requested v1 kinds. Value-object, entity, query,
  saga, SQL repository, MCP, consumer, and external-client variants were not added.
- No separate `paths[]` extension in `planning.json`; the schema forbids it.
- No generated-project Go build eval was added because the task requested only GDL-01 through
  GDL-06 and explicitly said not to edit the eval harness or existing runner.

## Contract ambiguity

- `guideline-contract.md` says unmatched paths may be listed under a `paths` member of
  `planning.json`, but `planning.schema.json` sets `additionalProperties: false` and defines
  no `paths` member. The validator therefore checks names against `kinds[].path`; the three
  test kinds carry the test-path patterns so test paths named by guidelines remain valid.
- The HTTP endpoint source spans handler, request, response, error-mapping, and router files,
  while the planning schema allows one `path` per kind. The guideline keeps
  `internal/adapters/http/{slug}_handler.go` as the canonical path, expresses the DTO and
  error signatures as package-level contracts, and describes route registration without
  naming an additional file path.
- For `domain-test`, `application-test`, and `adapter-test`, the schema has both `path` and
  optional `testPath` but no production artifact distinct from the test. Both fields use the
  test path for those kinds.
- The contract requires every complete `## Example` to contain a file body, while the
  artifact rule rejects bodies under `## Shape`. This report treats those as consistent:
  implementation bodies are allowed only in `## Example`.

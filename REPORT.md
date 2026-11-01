# Design contract validator report

## Result

- Gate: `npm run typecheck && npm test` passed (`22` test files, `153` tests).
- Eval: `{"passed": 12, "failed": 0, "total": 12}`.
- Valid fixture CLI: exit `0` with the requested source result.
- No push was made.

## Files created

- `src/adapters/skills/plan/scripts/plan_result.py` — draft-07 subset validator plus the eight cross-field invariants.
- `src/adapters/skills/plan/scripts/validate-plan.py` — staged CLI for schema, ids, source fidelity, relations, filesystem truth and literal anchor resolution.
- `src/adapters/skills/plan/evals/contract_rules.py` — `CONTRACT-00` through `CONTRACT-11` with specific-message assertions.
- `src/adapters/skills/plan/references/planning.json` — runtime-default layout with a role family for all six kinds.
- `src/adapters/skills/plan/references/fixtures/source-grill-v2.json`.
- `src/adapters/skills/plan/references/fixtures/plan-valid.json`.
- Rejection fixtures: `plan-two-chosen.json`, `plan-three-alternatives.json`, `plan-alternative-no-tradeoff.json`, `plan-unknown-guideline.json`, `plan-layer-contradiction.json`, `plan-update-without-files-read.json`, `plan-create-with-body.json`, `plan-error-catalog-drift.json`, `plan-anchor-ambiguous.json`, `plan-unknown-role.json`, `plan-role-path-mismatch.json`.

## Invariant locations

1. Alternatives: `alternative_errors` enforces at most two and exactly one chosen.
2. Affected paths: `affected_path_errors` requires containment under the effective target root or an exact match with a `create` task file.
3. Kind and guideline resolution: `guideline_errors` resolves `tasks[].files[].kind` and `decisions[].guideline` against `planning["kinds"]`.
4. Task layers: `layer_errors` compares each task layer with the layer of every task file's planned kind.
5. File shape: `file_contract_errors` requires ops on updates and a non-empty body-free contract on creates; `anchor_errors` resolves every update op's anchor and scope through `rg -F`.
6. Source fidelity: `source_errors` compares team, errorCatalog and isolation unless the field is named in corrections.
7. Files read: `files_read_errors` rejects an empty `context.filesRead` whenever any task updates a file.
8. File role and path: `role_errors` resolves the kind's `files[]` family, rejects an unknown role, and requires the task file path to match the role pattern. When another role pattern matches, the message names that actual role. `_matches_role_path` renders the `{slug}`, `{name}` and `{name_snake}` placeholders.

The CLI reuses the same helpers and adds `team_relation_errors`, `filesystem_errors` and identity checks so each category is emitted in the required order.

## New rejection messages

- `plan-unknown-role.json`: `tasks[0].files[0].role: unknown role widget for kind aggregate`
- `plan-role-path-mismatch.json`: `tasks[2].files[0].path: role request path does not match; path matches role handler of kind http-endpoint`

## Schema ambiguities

- The v2 GRILLING result carries `artifacts`, not `team`, while invariant 6 requires plan `team` to equal the source. The validator compares only governed fields present in the supplied source, so a v2 source cannot substantiate team fidelity. Should v2 carry `team`, or should invariant 6 omit it?
- `corrections[].from` and `corrections[].to` are strings, while `team` and `errorCatalog` are arrays. There is no stated lossless encoding for correcting those fields. The validator treats the field name as an exemption and does not reinterpret the strings. Should `from` and `to` be canonical JSON strings?
- `tasks[].layer` has no direct reference to a component or decision. Layer agreement is therefore enforced through the task file's planning kind, whose `layer` is the placement decision. Is an explicit component/decision identifier intended?
- `planning.schema.json` requires every `kinds[].guideline` to have three slash-separated segments, but `guideline-contract.md` documents `<layer>/[<adapter>/]<kind>` and its tree uses two segments for domain and application kinds. The sample keeps `domain/aggregate` and `application/command-handler`; the regex should accept the documented optional adapter segment.

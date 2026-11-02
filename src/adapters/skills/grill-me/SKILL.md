---
name: grill-me
description: Starts a new workflow with a GRILLING phase and runs the grilling process — deterministic gate, trigger detection, question selection, agent planning and the human approval gate. Use when the user says "/grill-me", "grill me", or asks to start a new coding task.
---

# /grill-me

## Overview

grill-me turns an ambiguous request into a fixed, machine-readable contract.
The LLM only talks to the user: whether the grill runs, which questions are asked,
which agents are assigned to the team and whether the contract advances to planning all come from
the scripts plus `references/grill.json` and the runtime state. No step of the decision
path is left to the model.

## Preconditions

- Node.js 24+ (the scripts shell out to `node` for the MCP server).
- The skill is reachable at `.agents/skills/grill-me` (symlink created by
  `.agent-runtime/setup-skills`; the sources live in `src/adapters/skills/grill-me`).
- The MCP entrypoint is `src/infra/entrypoints/mcp.ts`, relative to the repository root.
  Override it with `AGENT_RUNTIME_MCP_ENTRYPOINT` when the skill runs outside the repo.
- Workflows are written under `$AGENT_RUNTIME_WORKSPACE/.agent-runtime/workflows/`, and the
  variable defaults to the directory the script is run from. Run the scripts from the
  governed project, or export `AGENT_RUNTIME_WORKSPACE=<project root>` explicitly, so the
  workflow lands in the project being grilled. When the variable points somewhere else the
  client warns on stderr instead of writing silently to the wrong project.

## Steps

### 1. Gate (deterministic, before creating anything)

```bash
python3 .agents/skills/grill-me/scripts/detect-triggers.py "<original user prompt>"
```

Prints the trigger terms detected in the prompt (comma-separated) and, on stderr, why
the gate skipped when it did. Use `--json` for `{triggers, grill, reason, skippedBy}`.

- `grill: false` (no trigger term, or the prompt declares a trivial change such as a
  typo, rename, version bump or formatting) — do not create a workflow, do not grill.
  Hand the request straight to the normal implementation flow.
- Non-empty triggers — continue. Always pipe the prompt through stdin when it contains
  quotes or line breaks: `detect-triggers.py - < prompt.txt`.

### 2. Start the workflow

```bash
python3 .agents/skills/grill-me/scripts/start-workflow.py "<original user prompt>"
```

Returns `{"workflowId": "...", "phaseId": "...", "phaseType": "GRILLING", "state": "IN_PROGRESS"}`.
Keep `workflowId` and `phaseId`: every later step takes them as arguments.

### 3. Select the questions

```bash
python3 .agents/skills/grill-me/scripts/ask-questions.py --trigger=<triggers from step 1>
```

Selects the common questions plus the questions of each trigger, in configuration
order, deduplicated by `question_id`. An unknown trigger is rejected with exit code 2 —
never fix the term by guessing, re-run step 1.

Present the questions to the user in the order they are printed and collect one answer
per `question_id`.

Never author an answer the user did not give. If a question goes unanswered, ask it
again — an inferred answer makes the gate approve a contract nobody decided, and every
later stage inherits the fiction.

Structured answers (`endpoint_errors`) follow the `note` of the question:

- **New aggregate with endpoint** — ask the user which domain errors the endpoint
  returns and which HTTP status for each. Shape:
  `[{"error": "PRODUCT_NOT_FOUND", "status": 404, "message": "Product not found"}]`.
- **Aggregate and command already exist** — read the existing exceptions in
  `internal/domain/{aggregate}/`, propose the `{error, status, message}` list, and let
  the user approve, reject or adjust it before writing the answer.

Free-text questions (`downstream_spec`, `migration_ddl`) keep the user's text verbatim.

Save the answers as a JSON object keyed by question id:

```json
{ "is_new": "new", "touches_domain": "yes", "command_side": "with_endpoint" }
```

### 4. Build the contract

```bash
python3 .agents/skills/grill-me/scripts/grill-planner.py <workflowId> <phaseId> answers.json --triggers=<triggers from step 1>
```

Exit codes: `0` contract printed, `2` invalid answers (every violation is printed —
take them back to the user), `3` the contract itself is broken (a bug in the skill, not
in the answers).

The contract contains `schemaVersion: 2`, `workflowId`, `phaseId`, the answered
questions in configuration order, `artifacts`, the `errorCatalog`, the `isolation` rule,
`createdAt` and `revision: 1`. The planner emits `artifacts: []`; the next step fills
them. The `team` is not part of the contract — the `plan` skill builds it from the
artifacts. Rules applied:

- **errorCatalog** — when an endpoint is in scope (`endpoint` or `downstream` trigger,
  or `command_side=with_endpoint`) the `endpoint_errors` answer is mandatory and becomes
  the catalog; otherwise the catalog is empty and answering `endpoint_errors` is an
  error.

### 4b. Name the artifacts

```bash
python3 .agents/skills/grill-me/scripts/add-artifacts.py --file contract.json --artifacts '[{"kind":"aggregate","name":"Product","slug":"product"}]'
```

Decide each artifact from the answers: `kind`, `name` (PascalCase), `slug` (the
kebab-case of the name), plus `route` and `method` for `http_endpoint`. Read the names
back to the user at the approval gate — they are what the change will create. Exit code
2 rejects a slug that does not derive from the name, a duplicated name, or an
`http_endpoint` without `route` and `method`. The merged contract goes to stdout, or to
`--out`.

### 5. Persist the result (the phase moves to AWAITING_APPROVAL)

```bash
python3 .agents/skills/grill-me/scripts/set-phase-result.py <phaseId> <workflowId> --file result.json
```

Validates the contract against `references/grill-result-v2.schema.json`, refuses a result
whose `workflowId`/`phaseId` differ from the arguments, then calls `phase.setResult`.

The runtime writes the payload **and** moves the phase to `AWAITING_APPROVAL` in the same
call. Prints `{phaseId, workflowId, state}`. The transition belongs to the domain — the
script does not re-check it; the eval checks it against the real runtime.

The phase `result` is the single source of truth for every downstream consumer, and it is
read through the runtime (`phase.get` / `workflow.get`), never by opening the workflow
file.

### 6. Human approval (gate)

The contract is not executable before the user approves it. Present the summary —
artifacts (kind, name, route/method), error catalog, isolation rule — and ask for a
decision. Never approve on the user's behalf.

Approve:

```bash
python3 .agents/skills/grill-me/scripts/approve-phase.py <workflowId>
```

Prints `{phaseId, workflowId, previousState, newState}`.

Reject:

```bash
python3 .agents/skills/grill-me/scripts/reject-phase.py <workflowId> --feedback "<what is wrong>"
```

Prints the same payload with `newState: REPROVED` plus the `feedback`. Record what the
user wants changed.

A rejected phase is **terminal today**: it accepts no new result and the workflow cannot
advance, because the runtime has no rework transition yet. A rejection therefore means
collecting the corrected answers and running a new grill from step 2.

### 7. Advance to planning

```bash
python3 .agents/skills/grill-me/scripts/create-phase.py <workflowId> PLANNING
```

Only after the approval. The runtime accepts only the phase type that follows the current
one — GRILLING → PLANNING → REVIEWING → IMPLEMENTING — so any other type is refused with
`Cannot add phase: <from> does not transition to <to>`. The approved GRILLING phase stays
in the workflow with its result.

## Handoff

This skill ends when the GRILLING phase is approved and the PLANNING phase exists. The plan —
including the team of agents — is the `plan` skill's job; executing that team is the `implement`
skill's job. Never orchestrate agents from here.

## Verify the skill itself

```bash
python3 .agents/skills/grill-me/scripts/eval.py
```

The runner is thin: the rules live in `.agents/skills/grill-me/evals/`, one module per
family (`contract_rules`, `artifact_rules`, `answer_rules`, `trigger_rules`,
`question_rules`, `integration_rules`), and each module exports its own `RULES` tuple.
Adding a rule edits one family file, never the runner.

It runs the contract and rule checks (gate, triggers, question selection, artifact
naming, answer validation, state gate) plus two end-to-end checks against the real
runtime (`workflow.create` → `phase.setResult` → `phase.approve` → `phase.create`, and
the `phase.reject` path) in a temporary workspace. Exit code 1 when any rule fails; the JSON
output follows the skill family format `{results, passed, failed, total}`.

## Constraints

- Run the scripts. Never replicate their logic, and never decide triggers, questions,
  team or error catalog yourself.
- The gate decides whether the grill runs — not the model, and not the user prompt text.
- The user decides whether the contract is approved — not the model.
- `grill.json` is the only place where keywords, questions, layers and skills are
  defined. Edit it, never a script, to change the grilling behaviour.
- `artifacts[].name` is PascalCase and `artifacts[].slug` the kebab-case of that name;
  `http_endpoint` artifacts also carry `route` and `method`. `add-artifacts.py` and the
  schema reject anything else. The user approves these names at the gate — never invent
  them after approval.
- grill-me is stack-agnostic; the catalog skills are not. They scaffold Go projects
  (`internal/domain/...`, `go build`, `go vet`), so a workflow dispatched by this skill
  targets a Go codebase, not this TypeScript repository.
- Consumers read the contract only when `schemaVersion === 2` and the phase is
  `AWAITING_APPROVAL` with a non-null `result`. `APPROVED` means the contract was accepted
  and the workflow moved on.

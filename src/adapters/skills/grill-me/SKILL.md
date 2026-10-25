---
name: grill-me
description: Starts a new workflow with a GRILLING phase and executes the grilling process — deterministic trigger detection, question selection, and agent planning. Use when user says "/grill-me", "grill me", or asks to start a new coding task.
---

# /grill-me

## Overview

Creates a new workflow via the Agent Runtime MCP server, then executes the grilling
process using deterministic Python scripts. The LLM only interacts with the user — it
never decides triggers, questions, or agent plans.

## Steps

### 1. Create the workflow

```bash
python .agents/skills/grill-me/scripts/create-workflow.py "<original user prompt>"
```

Returns: `{ "workflowId": "...", "phaseId": "...", "phaseType": "GRILLING", "state": "AWAITING_APPROVAL" }`

Save `workflowId` and `phaseId`.

### 2. Detect triggers (deterministic)

```bash
python .agents/skills/grill-me/scripts/detect-triggers.py "<original user prompt>"
```

Returns a comma-separated list of vocabulary terms: `command,aggregate,tests`

Do not analyze the prompt yourself. Run the script. If the output is empty, the change
is local/simple — skip steps 3-4 and proceed to execution.

### 3. Select questions (deterministic)

```bash
python .agents/skills/grill-me/scripts/ask-questions.py --trigger=<output from step 2>
```

The script reads `references/grill.json`, selects common questions + branch-specific
questions for each trigger, and outputs a JSON array of questions.

Present each question to the user. Collect answers as `{ "question_id": "answer" }`.

#### Special handling: `endpoint_errors` question

When the `endpoint_errors` question appears (triggered by `command_side=with_endpoint`
or `downstream_kind=rest`):

**Case A — new aggregate with endpoint:** Ask the user directly which domain errors
this endpoint should return and which HTTP status for each. Expected answer format:
`[{error: "PRODUCT_NOT_FOUND", status: 404, message: "Product not found"}]`.

**Case B — aggregate+command already exist (endpoint-only addition):**
1. Scan `internal/domain/{aggregate}/` for existing exception types.
2. Suggest a list of `{error, status, message}` to the user.
3. User approves, rejects, or adjusts the list.

### 4. Build the grill result (deterministic)

Save answers to a temporary file, then run:

```bash
python .agents/skills/grill-me/scripts/grill-planner.py <workflowId> <phaseId> /tmp/grill-answers.json
```

The planner reads `references/grill.json` and outputs the grill result contract with:
- `schemaVersion`: 1
- `workflowId`, `phaseId`
- `answers`: all questions asked with their answers, keyed by question_id
- `team`: agents with real catalog skill names, layers, and dependencies
- `errorCatalog`: domain errors mapped to HTTP statuses (empty array if no endpoint)
- `isolation`: subagent isolation rules
- `createdAt`: ISO 8601 timestamp

Persist the result via MCP:

```bash
python .agents/skills/grill-me/scripts/set-phase-result.py <phaseId> <workflowId> < <grill_result_json>
```

Or call the MCP tool directly: `phase.setResult(phaseId, workflowId, result)`.

The result is stored in the phase's `result` field inside `.agent-runtime/workflows/<uuid>.json`.
It is the single source of truth for all downstream consumers.

### 5. Execute

Verify the result was persisted: phase state is `AWAITING_APPROVAL` and `result` is not null.

Dispatch agents according to the team plan:

**Phase 1 (sequential):** domain agent runs `create-aggregate` → `test-domain` → eval
→ (failed? fix → loop) → done.

**Phase 2 (parallel):** application agent and adapters agent run simultaneously (both
depend only on the domain contract). Each does scaffold → test → eval → fix loop
independently.

## Constraints

- Use MCP tools for all workflow operations.
- Run the scripts — do not replicate their logic.
- Never analyze the prompt or decide triggers yourself.
- Never skip the Q&A step — the scripts determine what to ask.
- Pass `workflowId` and `phaseId` through all steps.
- The phase `result` field is the single source of truth for all downstream consumers.
- Consumers read the result only when `phase.state === "AWAITING_APPROVAL"` and `phase.result != null`.
- `team[].skills[]` uses real catalog names from `src/adapters/skills/`: `create-aggregate`, `create-command-handler`, `http-create-endpoint`, `test-domain`, `test-application`, `test-adapter`, `test-go-advanced`. Conceptual names are rejected by the schema validator.
---
name: plan
description: Turns the approved grill contract into an executable plan on the PLANNING phase — deterministic coordinates, anchored edits, a dry run against the real project and the human approval gate. Use when the GRILLING phase is APPROVED and the workflow has a PLANNING phase.
---

# /plan

## Overview

plan turns an approved grill contract into a plan a set of agents can execute without
guessing. The model only supplies intent — goal, purpose, payload, acceptance, team
wording and corrections. Every coordinate comes from the scripts and `references/plan.json`:
the target root and its base commit, the path of each artifact kind, whether that path
already exists, the anchor that pinpoints the declaration to edit, the resolution table,
and the dry run that proves the edits compile.

## Preconditions

- Node.js 24+ (the scripts shell out to `node` for the MCP server).
- `rg`, `go` and `gofmt` on PATH: anchors resolve with ripgrep, the dry run formats and
  builds with the Go toolchain of the governed project.
- The skill is reachable at `.agents/skills/plan` (symlink created by
  `.agent-runtime/setup-skills`; the sources live in `src/adapters/skills/plan`).
- The MCP entrypoint is `src/infra/entrypoints/mcp.ts` relative to the repository root;
  override it with `AGENT_RUNTIME_MCP_ENTRYPOINT` when the skill runs outside the repo.
- The governed project is a Go module: `go.mod` at its root, `git` initialised. The
  scripts run from that project, or with `AGENT_RUNTIME_WORKSPACE=<project root>`, so the
  workflow stays inside the project being planned.
- The source contract is `schemaVersion 2`: it carries `artifacts`, the approved list of
  names. A legacy `schemaVersion 1` result is readable but names no artifact, and the
  scaffold refuses it.

## Steps

### 1. Gate (deterministic, read-only)

```bash
python3 .agents/skills/plan/scripts/read-previous-phase.py <workflowId> --gate
```

Prints `gate: GRILLING <phaseId> APPROVED, PLANNING <phaseId> <state>, schemaVersion 2`
and exits 3 when the workflow has no PLANNING phase, when the GRILLING phase is not
`APPROVED`, or when it carries no result. Never plan on a contract the human has not
approved, and never create the PLANNING phase here: it comes from the grill (`phase.advance`).

### 2. Read the source

```bash
python3 .agents/skills/plan/scripts/read-previous-phase.py <workflowId> > source.json
```

Prints the source result with `artifacts`, `errorCatalog` and `isolation`. Those
`artifacts` are the approved source of names: the plan never renames one and never
invents a new one. The `errorCatalog` and `isolation` values are copied into the plan
verbatim.

### 3. Scaffold the coordinates

```bash
python3 .agents/skills/plan/scripts/scaffold-plan.py --workflow-id <workflowId> --target <project root> > skeleton.json
```

The scaffold is the deterministic coordinate layer and takes no direction from the model:

- `target.root` (absolute) and `target.baseCommit` (`git rev-parse HEAD`);
- one step per artifact, in layer order, with `new_files` for every path that does not
  exist yet and `updates` for every path that does, each carrying the resolved `scope`,
  `anchor` and `line_hint`;
- `new_folders` for the missing parents the new files need;
- `errorCatalog` and `isolation` copied from the source, `corrections` empty.

Exit 2 when the target is not a detectable Go module (or has no commit), exit 3 when the
source cannot be planned. Warnings on stderr name every existing file the scaffold could
not anchor: those updates are yours to author.

### 4. Author the intent

Fill, in `skeleton.json` and nowhere else:

- `goal` and `acceptance` for every step;
- `purpose` for every new file;
- the `op` and `payload` of every update (`references/edit-ops.md` holds the vocabulary);
- `team`, from `layers`/`layer_skills` in `references/plan.json` (the plan may only use
  agents that appear in it);
- `corrections`, when the plan must deviate from the source — one entry per field, with
  `from`, `to` and a `reason`.

Never rename an artifact, never add a path the scaffold did not resolve, never move an
anchor to a line number. If a file must change and the scaffold found no anchor for it,
give the update a longer anchor that resolves once, or split the step.

### 5. Validate

```bash
python3 .agents/skills/plan/scripts/validate-plan.py plan.json <phaseId> <workflowId>
```

Runs in this order and stops at the first failure, printing `path: message` and exiting 2:

1. the schema (`references/plan-result-v1.schema.json`);
2. the ids match argv, and `sourcePhaseId` is the GRILLING phase of the same workflow;
3. `errorCatalog` and `isolation` equal the source, except fields named in `corrections`
   (a corrected field must differ, a differing field must be listed);
4. `waits_for ⊆ team agents`, every step agent is in the team, every step artifact is in
   the source `artifacts`, and a `team[].skills` name that is not under
   `src/adapters/skills` prints a warning instead of failing;
5. filesystem truth: `new_files` do not exist, `updates` do, `new_folders` parents exist;
6. every `scope`/`anchor` resolves to exactly one location.

On success it refreshes `line_hint` in the plan file and prints the resolved table
(`unique`, `ambiguous`, `missing`). Fix and repeat until it exits 0.

`--source <file>` replaces the runtime read with a source result on disk; the eval uses it
to prove a rejection without a workflow. Never pass it when persisting a real plan.

### 6. Dry run

```bash
python3 .agents/skills/plan/scripts/verify-plan.py plan.json
```

Copies the project into a temporary mirror, applies every op in `steps` order, runs
`gofmt -l` on the touched files and `go build ./...` inside the mirror. Prints one line per
op with `ok`, `ambiguous`, `missing` or `build-failed`, and exits 1 when any line is not
`ok`. Nothing is written to the target. Fix and repeat until every line is `ok`.

### 7. Persist

```bash
python3 .agents/skills/plan/scripts/set-plan-result.py <phaseId> <workflowId> --file plan.json
```

Re-runs validate-plan and verify-plan against the file it is about to store — a previous
run is never trusted — then calls `phase.setResult`, which writes the plan and moves the
PLANNING phase to `AWAITING_APPROVAL`. Prints `{phaseId, workflowId, state}`.

### 8. Human approval (hard stop)

Present the plan, the team with its `waits_for`, the resolved anchor table and the dry-run
lines, then stop. Never approve on the user's behalf; wait for the decision.

### 9. Advance

```bash
python3 .agents/skills/plan/scripts/approve-and-advance.py <workflowId>
```

`phase.approve` then `phase.advance`, printing both payloads. The script refuses anything
that is not a PLANNING phase awaiting approval (exit 3), and the runtime derives the next
phase type from the flow (`PLANNING → IMPLEMENTING`). Only after the human says yes.

### 10. Handoff

The plan is now the contract for `implement`: the workflow has an IMPLEMENTING phase, the
PLANNING phase keeps its `result` and its `APPROVED` state, and the team order comes from
`team[].waits_for`. Orchestration is not described here.

## Verify the skill itself

```bash
python3 .agents/skills/plan/scripts/eval.py
```

The runner is thin: the rules live in `.agents/skills/plan/evals/`, one module per family
(`contract_rules`, `plan_rules`, `team_rules`, `integration_rules`), and each module
exports its own `RULES` tuple. Adding a rule edits one family file, never the runner.

The eval runs the schema and rule checks (ops, catalog skills, corrections, team,
artifacts, anchors, filesystem truth) plus end-to-end checks against the real runtime and
a throwaway Go module: `workflow.start` → `phase.setResult` → `phase.approve` →
`phase.advance` → scaffold → validate → verify → `phase.setResult` → `phase.approve` →
`phase.advance`. Exit code 1 when any rule fails; the JSON output follows the skill family
format `{results, passed, failed, total}`.

## Constraints

- Run the scripts. Never replicate their logic, and never decide a path, an anchor, the
  team or the corrections yourself.
- `artifact` names come from the source `artifacts` list. `corrections` is the only legal
  way to deviate from the source result.
- `references/plan.json` is the only place where layout patterns, anchors and layer skills
  are defined. Edit it, never a script, to change planning behaviour.
- Anchors are literal, and an anchor with two matches is a failure: make it unique.
- The dry run is a gate, not a formality. A plan that does not apply cleanly in the mirror
  does not reach the phase.
- Consumers read the plan only when `schemaVersion === 1` and the phase is
  `AWAITING_APPROVAL` with a non-null `result`. `APPROVED` means the plan was accepted and
  the workflow moved on.

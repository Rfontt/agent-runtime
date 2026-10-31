---
name: implement
description: Executes the approved plan on the IMPLEMENTING phase — reads the plan contract, refuses a stale target, schedules the team from waits_for, runs every step through run-step.py against the real project, verifies each layer and persists the implementation result at the human gate. Use when the PLANNING phase is APPROVED and the workflow has an IMPLEMENTING phase.
---

# /implement

## Overview

implement executes the plan `plan` authored. It never decides the team, the paths, the
anchors or the edits: those come from the approved plan result and from
`references/implement.json`. What this skill owns is the orchestration — the stale-plan
gate, the schedule, the dispatch, the isolation contract, the layer verification and the
persist.

## Preconditions

- Node.js 24+ (the scripts shell out to `node` for the MCP server).
- `rg`, `go`, `gofmt` and `git` on PATH: anchors resolve with ripgrep, the target is
  checked with git, the acceptance commands and the layer verification run the governed
  project's Go toolchain.
- The skill is reachable at `.agents/skills/implement` (symlink created by
  `.agent-runtime/setup-skills`; the sources live in `src/adapters/skills/implement`).
- The MCP entrypoint is `src/infra/entrypoints/mcp.ts` relative to the repository root;
  override it with `AGENT_RUNTIME_MCP_ENTRYPOINT` when the skill runs outside the repo.
- The governed project is the plan's `target.root`: a Go module (`go.mod`) with `git`
  initialised and `HEAD` at `target.baseCommit`.
- Every `acceptance` entry of a step is a shell command run in `target.root`. A plan that
  carries prose there fails that acceptance line — implement runs what it is given and
  reports it, it never rewrites the criterion.

## Steps

### 1. Read

```bash
python3 .agents/skills/implement/scripts/read-plan-result.py <workflowId> > plan.json
```

Prints the plan result of the single PLANNING phase and reports its step and agent counts
on stderr. It exits 3 with the reason — `NO_PLANNING_PHASE`, `PLANNING_NOT_APPROVED`,
`PLAN_RESULT_MISSING` — when the workflow has no PLANNING phase, when the phase is not
`APPROVED`, or when the result carries no team, no isolation or no step.

Never re-decide the team or the paths here: they are already the contract.

### 2. Resolve

```bash
python3 .agents/skills/implement/scripts/resolve-anchors.py plan.json
```

This is the stale-plan detector. It reads `HEAD` with `git -C <root> rev-parse HEAD` and
refuses a target that moved away from `target.baseCommit` (exit 1, `DRIFT`), then prints
one line per update in the same shape the plan dry run prints — `unique`, `ambiguous` or
`missing` — and exits 1 when any line is not unique. Nothing has been written at this
point.

- A drifted anchor means the plan no longer describes the code: stop, report it, replan.
  Never move the anchor to a line number and never edit by hand.
- `--allow-drift` re-resolves against the commit that is checked out now, for the case
  where the human knows why the target moved; the anchors still have to resolve once.

### 3. Schedule

```bash
python3 .agents/skills/implement/scripts/run-step.py plan.json --schedule
```

Prints the schedule derived from `team[].waits_for`: an agent with an empty `waits_for`
starts in the first wave in parallel, every other agent starts in the wave after the
agents it waits for. It also reports on stderr every `team[].skills` name that has no
directory under `src/adapters/skills`, so a skill the catalog cannot provide is named
before dispatch instead of being skipped later. Print this schedule before dispatching, so
the parallelism being followed is the plan's, not an improvisation. A `waits_for` naming an
agent outside the team (`SCHEDULE_UNKNOWN_DEPENDENCY`) or a cycle (`SCHEDULE_CYCLE`) is a
failure, never a guess. The schedule needs no target; it reads the plan alone.

### 4. Dispatch

One agent per `team[]` entry. Each agent:

1. loads the skills named in its `team[].skills` when the catalog provides them — a name
   with no directory under `src/adapters/skills` is reported, never silently skipped;
2. executes the steps whose `agent` is its own, in `order`, with
   `run-step.py plan.json <order>`.

Each run preflights the whole step before the first write — the template of every
`new_file` kind, the absence of every `new_file`, the single resolution of every anchor —
then creates folders and files from `references/implement.json`, applies the updates
through `apply_ops.py` against the real target, runs the step's acceptance commands in
`target.root` and appends the step to the result draft (`plan.json.result.json`) with the
files it touched and the acceptance statuses.

Exit 1 stops that step: report the failing acceptance line (or `TEMPLATE_MISSING`,
`FILE_EXISTS`, `ANCHOR_MISSING`, `UPDATE_FAILED`) exactly as printed, and do not continue
the step. The rest of the wave is not rolled back; the draft records what landed.

### 5. Isolate

What crosses an agent boundary is the plan's `isolation` contract — the file list and the
public signatures of what already landed — never shared context, never the whole codebase
and never another agent's transcript. Agents in the same wave share nothing but the plan:
their files are disjoint by construction, which is why they may run in parallel.

### 6. Verify

After each agent, run the layer command from `references/implement.json` in the target:
`go build ./...` for `domain`, `go vet ./...` for `application`, `go test ./...` for
`adapters`. A layer command that fails fails the agent, whatever its acceptance said. The
workflow advances only when every step's acceptance passed and its layer verifies.

### 7. Persist

```bash
python3 .agents/skills/implement/scripts/set-implement-result.py <implementingPhaseId> <workflowId> --plan plan.json --file plan.json.result.json
```

The draft is the result: `{schemaVersion, workflowId, phaseId, sourcePhaseId, steps: [{order,
agent, status, files, acceptance}], summary, createdAt}` per
`references/implement-result-v1.schema.json`. The script refuses a draft that still carries
a failed step, and refuses a draft that does not cover every step of the plan
(`DRAFT_INCOMPLETE`); it then validates the contract and calls `phase.setResult`, which
moves the IMPLEMENTING phase to `AWAITING_APPROVAL`.

Then stop. Present the steps, the files each one touched, the acceptance lines and the
layer verification, and wait for the human decision like the other phases: never approve or
advance on the user's behalf.

## Verify the skill itself

```bash
python3 .agents/skills/implement/scripts/eval.py
```

The runner is thin: the rules live in `.agents/skills/implement/evals/`, one module per
family (`contract_rules`, `schedule_rules`, `integration_rules`), and each module exports
its own `RULES` tuple. Adding a rule edits one family file, never the runner.

The eval runs the plan contract, the schedule and the result schema, then the real
pipeline: a throwaway workflow through `workflow.start` → `phase.setResult` → `phase.approve`
→ `phase.advance` twice, and a throwaway Go module where the steps are created, the anchors
are edited, `gofmt -l` and `go build ./...` run, and the result is persisted back on the
IMPLEMENTING phase. Exit code 1 when any rule fails; the JSON output follows the skill
family format `{results, passed, failed, total}`.

## Constraints

- Run the scripts. Never replicate their logic, never re-decide the team, the paths, the
  anchors or the ops.
- `references/implement.json` is the only place where the schedule mapping, the templates
  and the per-layer verification commands are defined. Edit it, never a script.
- `scripts/apply_ops.py` is a copy of the plan skill's applier, and the eval hashes both
  files: changing one without the other fails the contract.
- A missing template is an error, never an empty file; a missing anchor is a stale plan,
  never a guessed line.
- Touch only the files the plan names. Everything else in the target is out of scope.
- Consumers read the result only when `schemaVersion === 1` and the IMPLEMENTING phase is
  `AWAITING_APPROVAL` with a non-null `result`. Orchestration is described here and nowhere
  else.

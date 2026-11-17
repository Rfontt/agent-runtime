---
name: orchestrate
description: Drives one workflow from prompt to PR — reads the workflow state, runs one stage at a time, verifies every stage's artifact from outside, fans IMPLEMENTING out into one lane per layer and stops at the human gates. Use for any feature request in a governed project (`.agent-runtime/planning.json` exists), and when the user says "$orchestrate", "/orchestrate", "orquestra isso" or "roda o workflow".
---

# /orchestrate

Three jobs, never more: **decide** (a script reads the workflow), **dispatch** (a stage per process), and
**verify** (re-run the stage's own validator from outside before any gate). The model narrates and runs
commands; it never chooses the next phase and never writes a `result` by hand.

## Preconditions

- Node.js 24+ for the MCP server, `python3` for every script here (never `python`).
- The skills are reachable at `.agents/skills/` (`setup-skills` creates the links).
- Run the scripts **from the governed project root**: `AGENT_RUNTIME_WORKSPACE` defaults to the current
  directory, so the workflow lands in the project. Export it only when you run from somewhere else.
- herdr is running when IMPLEMENTING starts: the lanes are panes, and a plain terminal cannot create them.

## Steps

### 1. Ask the state

```bash
python3 .agents/skills/orchestrate/scripts/stage-state.py --workflow <workflowId>
```

Omit `--workflow` to start. The JSON is the whole decision: `action`, `reason`, and `next.command` already
derived. Never decide the next step from the conversation.

### 2. Act on `action`

| action | what happens |
|---|---|
| `start` | run the grill gate (`detect-triggers.py`) and `start-workflow.py`; a non-grill prompt goes straight to implementation |
| `grill` | load `grill-me` and run it inline: questions, answers, `set-phase-result.py` |
| `grill-gate` | `verify-phase.py`, then present the contract and wait |
| `advance` | `advance-phase.py` — approve the last phase and create the next one |
| `plan` | `dispatch-stage.py` — headless planner, one process, report file |
| `plan-gate` | `verify-phase.py`, then present the design and wait |
| `lanes` | `lane-open.py --slug <prefix>` (dry run) then `--execute` for the ready wave. When a lane shows `blocked`, **you** decide: `pane read <pane> --source detection` shows the dialog, `$ <command>` inside it, and the plan's `files[]`/`acceptance[]` tell you whether that command is in scope — approve with `agent send-keys <pane> enter` and append the approved command to `approvals.jsonl`. Anything the plan does not cover is a notification to the human, never an approval. `lane-collect.py` when a lane reports, `--persist` when every lane is collected |
| `implement-gate` | `verify-phase.py`, then present the per-layer diffs and the audit |
| `rework` | ask revise or redo, then `rework-phase.py` |
| `done` | nothing to run; hand the PR over |

### The lane wave

- A lane never commits, so `lane-collect.py` commits its work on the lane's own branch as soon as the
  acceptance passes and the audit accepts. The next wave's worktree then starts from that branch with the
  accepted code in it — never re-open a lane on top of a branch that has no commit.
- The first wave branches from the branch you are on. Pass `--base-branch` only to override that.
- Each `herdr`, `dispatch-stage` and `lane-open` command triggers one approval dialog in your own pane the
  first time it runs. Answer `p` (do not ask again) for your own tooling prefixes; anything else is the
  human's call.

### 3. Never write state except through a script

`phase.setResult`, `phase.approve`, `phase.advance` and `phase.rework` are called by
`set-phase-result.py`, `advance-phase.py` and `rework-phase.py`. A hand-written result is a promise, not a
check, and it is the one thing this skill exists to prevent.

### 4. Gates belong to the human

The two stops are GRILLING and PLANNING. After IMPLEMENTING the human sees the pull requests. Present, then
wait; never approve a phase because the artifact "looks fine".

### 5. Exit codes

`0` done · `1` runtime or MCP failure · `2` contract violation (`path: message` on stderr) · `3` state or
gate. A stage that exits `2` or `3` is not retried with a different prompt: the artifact is wrong.

## What to read

Paths are relative to `.agents/skills/orchestrate/`.

| File | When |
|---|---|
| `references/stage-contract.md` | dispatching: how a stage is invoked and what it must produce |
| `references/approval-policy.md` | auditing a lane: R0/R1/R2 and the record |
| `references/stage-state.schema.json` | reading the JSON from step 1 |
| `references/lane-plan.schema.json` | reading what `lane-open.py` is about to create |

## A missing capability ends the run; it never downgrades

When an action names a script that exits `3` because its wave is not built yet, the run is over. Report it
and stop.

**Never implement, edit or review the plan by hand.** The orchestrator dispatches; the lanes write code. An
orchestrator that starts coding because a tool is missing is the exact failure this skill exists to prevent:
it skips the layer isolation, the worktree, the branch and the audit, and it leaves a diff nobody gated.

If a stage is missing, the answer is "this revision cannot implement yet", not "I will do it myself".

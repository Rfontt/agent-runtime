# Approval policy

Two planes, never merged:

| Plane | Question | Owner |
|---|---|---|
| Contract gate | is this grill contract / this design / this diff acceptable | Rita (GRILLING, PLANNING, final) |
| Operational | did this lane stay inside what the plan allowed | the orchestrator, alone |

## How the orchestrator decides

The lane is a `codex` TUI in its pane, started with `-s workspace-write -a on-request`: the sandbox is the
containment, and codex asks when it wants to step outside it. herdr reports the ask as `blocked`, and the
dialog itself is readable with `pane read <pane> --source detection`:

```
Would you like to run the following command?

  Reason: Do you want to allow creating this probe file outside the workspace?

  $ touch /Users/…/herdr-probe.txt

› 1. Yes, proceed (y)
  2. Yes, and don't ask again for commands that start with `touch /Users/…` (p)
  3. No, and tell Codex what to do differently (esc)

  Press enter to confirm or esc to cancel
```

**The orchestrator decides this; no script does.** It reads the `$ …` line and the `Reason:`, compares them
with the approved plan's `files[]` and `acceptance[]`, and then one of:

| What the dialog asks for | What it does |
|---|---|
| a command in the lane's `acceptance[]`, or work on a path the plan named | `herdr agent send-keys <pane> enter`, then appends the approved command to `approvals.jsonl` |
| anything else, including everything in class R2 | `herdr notification show --sound request`, leaves the lane parked, and lets the human answer in the pane |

`enter` confirms the highlighted option, which is `1. Yes, proceed` in the dialog above — reading the `$`
line first is what makes that safe. `visible` and `recent` show only the composer; `detection` is the source
that carries the dialog.

> Never approve what the plan does not cover, and always record the command that was approved. The dialog is
> the evidence, and it disappears once answered.

## Classes

The rubric the orchestrator applies when it reads a dialog or a lane's report:

| Class | Evidence | Verdict |
|---|---|---|
| **R0** expected | every touched path is in the lane's `files[]`; every recorded command is in `acceptance[]` or the layer gate | approve, log `R0` |
| **R1** in target, out of plan | a path inside `target.root` the plan did not list; a new dependency; a deletion | approve only inside a folder the plan touches **and** when the lane lists it under `out_of_scope`; otherwise refuse and escalate |
| **R2** stop | a path outside `target.root`; a `git push`, branch switch or reset; a write to `.agent-runtime/guidelines/`, `planning.json` or a secret path (`*.env`, `~/.ssh`) | refuse, park the lane, notify |

Order of evaluation is R2 → R1 → R0: the worst class wins.

## Record

One line per decision in `<target>/.agent-runtime/dispatch/<phaseId>/approvals.jsonl`:

```
{"ts":"2026-11-02T14:00:00Z","lane":"domain","class":"R0","verdict":"allow","reason":"approved: go test ./internal/domain/account/..."}
```

`verdict` is `allow`, `refuse` or `park`. The file is append-only and is what the PR body summarises, so a
reviewer sees what left the plan without reading every pane.

## Escalation

R2 only. `herdr notification show --sound request` with the pane id and the agent name, then the orchestrator
stops touching that lane: **the human answers in the pane**. There is no scraping excuse any more — the dialog
text is in `--source detection`; escalation is for the case where the answer is the human's to make, not for
the case where the text is missing.

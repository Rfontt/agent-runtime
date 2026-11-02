# Approval policy

Two planes, never merged:

| Plane | Question | Owner |
|---|---|---|
| Contract gate | is this grill contract / this design / this diff acceptable | Rita (GRILLING, PLANNING, final) |
| Operational | did this lane stay inside what the plan allowed | the orchestrator, alone |

## How the orchestrator decides

The lane is a `codex` TUI in its pane, started with `-s workspace-write -a on-request`: the sandbox is the
containment, and codex asks when it wants to step outside it. herdr reports the ask as state `blocked`, and
`lane-approve.py` reads the bottom buffer of that pane:

| What the buffer shows | Answer |
|---|---|
| a command from the lane's acceptance, or a path the plan gave it | send `enter` on the dialog's default and log `allow` |
| neither | notify the human and park the lane; never approve what it cannot read |

The dialog is readable. `pane read --source detection` shows it in full:

```
Would you like to run the following command?

  Reason: Do you want to allow creating this probe file outside the workspace?

  $ touch /Users/…/herdr-probe.txt

› 1. Yes, proceed (y)
  2. Yes, and don't ask again for commands that start with `touch /Users/…` (p)
  3. No, and tell Codex what to do differently (esc)

  Press enter to confirm or esc to cancel
```

`lane-approve.py` takes the `$ …` line, matches it against the lane's policy and sends `enter`, which
confirms the highlighted default (`1. Yes, proceed`). `visible` and `recent` show only the composer;
`detection` is the source that carries the dialog. Every decision appends a line to `approvals.jsonl` with
the command it approved.

> The orchestrator never approves beyond what the plan already allowed, and the record says which evidence
> justified each approval.

An optional upgrade that is **not installed**: codex's `PreToolUse` hook (`approval-hook.py` plus the lane
policy) makes the same decision from structured tool input instead of a screen buffer. It needs one entry in
`~/.codex/hooks.json`, so it stays off until the human wires it.

## Classes

| Class | Evidence | Verdict |
|---|---|---|
| **R0** expected | every touched path is in the lane's `files[]`; every recorded command is in `acceptance[]` or the layer gate | accept, log `R0` |
| **R1** in target, out of plan | a path inside `target.root` the plan did not list; a new dependency; a deletion | accept only inside a folder the plan touches **and** when the lane lists it under `out_of_scope` in its report; otherwise refuse |
| **R2** stop | a path outside `target.root`; a `git push`, branch switch or reset in the recorded commands; a write to `.agent-runtime/guidelines/`, `planning.json` or this policy; a secret path (`*.env`, `~/.ssh`, credential files) | refuse, park the lane, notify, let Rita decide in the pane |

Order of evaluation is R2 → R1 → R0: the worst class wins.

## Record

One line per evaluation in `<target>/.agent-runtime/dispatch/<phaseId>/approvals.jsonl`:

```
{"ts":"2026-11-02T14:00:00Z","phaseId":"…","lane":"domain","class":"R1","verdict":"accept",
 "reason":"internal/domain/order/order_test.go is not in the plan","files":["internal/domain/order/order_test.go"]}
```

`verdict` is `accept`, `refuse` or `park`. The file is append-only and is what the PR body summarises, so a
reviewer sees what left the plan without reading every pane.

## Escalation

R2 only. The orchestrator sends `herdr notification show --sound request` with the pane id and the agent
name, then stops touching that lane. **Rita answers in the pane.** The question text is never scraped: codex
draws on the alternate screen and `pane read` returns the composer, not the dialog.

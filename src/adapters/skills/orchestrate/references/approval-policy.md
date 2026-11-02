# Approval policy

Two planes, never merged:

| Plane | Question | Owner |
|---|---|---|
| Contract gate | is this grill contract / this design / this diff acceptable | Rita (GRILLING, PLANNING, final) |
| Operational | did this lane stay inside what the plan allowed | the orchestrator, alone |

## Why an audit and not a fence

The orchestrator runs without a sandbox, and so does every lane. There is no dialog to intercept, so the
policy is applied **after** the lane stops and **before** the gate opens.

> The orchestrator cannot stop a lane mid-action. It detects the deviation, refuses the gate and parks the
> lane. Anything that must never happen needs a sandbox; that is a different plan.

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

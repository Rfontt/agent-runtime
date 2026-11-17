---
name: implement
description: Executes one lane of an approved plan — reads its task's files and contracts, writes the code and the tests to those contracts following the guideline of each kind, runs the lane's acceptance and writes lane-<name>.json. One lane only, never another layer.
---

# /implement

One lane, one task, one worktree. The plan already decided *what* exists; this skill authors
the bodies, and only the bodies its task names.

## Steps

1. **Read the brief.** `TASK.md` in the worktree root. It names the files, the contracts, the
   tests and the acceptance. Nothing outside it is in scope.

2. **Read the guideline of every kind the task touches**, then only the files it points to:

   ```bash
   python3 -c "print(open('.agent-runtime/guidelines/go/<layer>/<kind>/guideline.md').read())"
   ```

   Entry first, then `templates/<role>.md` for a shape, `rules.md` for a rule, `test-shape.md`
   for the test form. A shape you did not read is a shape you do not invent.

3. **Write each `create` file to its contract.** The contract lists fields and signatures: that is
   the surface. No extra exported symbol, no helper nobody asked for.

4. **Apply each `update` to the named anchor.** Change what the contract says and keep the
   surroundings intact — the anchor is what makes the edit safe to re-run.

5. **Write the tests to `tests[].spec`**, one behaviour per spec line, in the shape the kind's
   `test-shape.md` describes. A spec without a test is unfinished work.

6. **Run the acceptance commands** from the brief. All of them, in order, in the worktree root.

7. **Report.** Write `lane-<name>.json` in `.agent-runtime/dispatch/<phaseId>/` with
   `status`, `files` and one entry per acceptance command, then `REPORT.md` with the same
   evidence pasted and anything the plan got wrong.

## Rules

- No commit, no push, no branch switch, no `git add -A`: the orchestrator collects, the human merges.
- No file outside the task's list, and no rename of any path the plan named.
- No code for another lane, not even a stub — a symbol that lane owns arrives with that lane.
- No build cache inside the project: point `GOCACHE` at a temporary directory.
- If a contract cannot be honoured as written, stop and say why. Improvising a different shape is
  the failure this skill exists to prevent.

## Exit codes

`0` the task is applied and its acceptance passes · `1` runtime failure (toolchain, network) ·
`2` the contract or the anchor cannot be satisfied as written · `3` the worktree or the plan is not
where the brief says it is.

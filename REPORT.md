# REPORT — knowledge CLIs

Branch: `feat/project-index`
Commit: `853b17d` (`feat(plan): add project knowledge CLIs`)

## Files created

- `src/adapters/skills/plan/scripts/plan_knowledge.py` — planning lookup, governed-project and git checks, command runner, Go package walk, signature extraction, artifact inventory.
- `src/adapters/skills/plan/scripts/index-project.py` — signature-level project map, JSON and text formats.
- `src/adapters/skills/plan/scripts/find-examples.py` — kind instances and pattern matches with anchors and bounded snippets.
- `src/adapters/skills/plan/scripts/describe-kind.py` — kind lookup and `--list` guideline availability.
- `src/adapters/skills/plan/evals/knowledge_rules.py` — the nine required rules, with a temporary Go fixture created and removed by the eval.
- `REPORT.md` — this report, written after the commit as required by `TASK.md`.

## Gate

- `npm run typecheck` — passed.
- `npm test` — passed: 22 test files, 153 tests. Vitest needed unsandboxed execution because its config cache writes through the shared `node_modules` symlink; no source change was involved.
- `python3 src/adapters/skills/plan/scripts/eval.py` — `{"passed": 9, "failed": 0, "total": 9}`.
- The third gate command was run verbatim. Its output is recorded below; the CLI exits 5, while `| head -20` masks that status and the pipeline exits 0.

## `index-project.py` against this repo

```text
$ python3 src/adapters/skills/plan/scripts/index-project.py --target .
stdout:
{"error": "PLANNING_MISSING", "message": "/Users/ritadecassiafontenele/Documents/AI/agent-runtime-wt/project-index/.agent-runtime/planning.json is missing; run setup-guidelines /Users/ritadecassiafontenele/Documents/AI/agent-runtime-wt/project-index"}
stderr:
/Users/ritadecassiafontenele/Documents/AI/agent-runtime-wt/project-index/.agent-runtime/planning.json is missing; run setup-guidelines /Users/ritadecassiafontenele/Documents/AI/agent-runtime-wt/project-index
exit: 5
```

This worktree is the TypeScript runtime, not a governed Go project: it has no `go.mod` and no `.agent-runtime/planning.json` (only the existing setup scripts). The frozen contract says all three CLIs read `planning.json` first, so the missing layout is reported as exit 5; the absent `go.mod` would also qualify as exit 2. Nothing was added under `.agent-runtime/` because `TASK.md` forbids it. The successful index path is exercised by `IDX-01`/`IDX-02` against the temporary governed Go fixture.

## Contract ambiguities

1. **Gate target.** `TASK.md` asks for `index-project.py --target .` against this repo, but this repo is not a governed Go project and has no `planning.json`. Question: should the gate point at a governed Go fixture/project instead, or is this repo expected to ship `.agent-runtime/planning.json`? I did not invent a non-Go success mode.
2. **`--list` with a missing guideline.** The shared table says a known kind with a missing guideline exits 4, while `--list` is documented to report `{kind, layer, guidelinePath, provided}`. Question: should `--list` fail with 4 if any kind is missing, or list it with `provided: false`? I chose `provided: false` and exit 0; `--kind <missing>` exits 4 as required by `DESC-02`.
3. **Precedence of codes 2 and 5.** When both `planning.json` and `go.mod`/git are absent, the table gives both conditions a code. Question: which wins? The contract says the CLIs read `planning.json` first, so I return 5. The eval fixtures isolate the two conditions so `IDX-03` and `IDX-04` remain unambiguous.
4. **`error` value type.** The failure shape is `{"error": "CODE", "message": "..."}` while the table documents numeric codes. Question: should `error` be a symbolic name or the numeric code as a string? I emit stable symbolic names (`PLANNING_MISSING`, `UNKNOWN_KIND`, `GUIDELINE_MISSING`, `NOT_GOVERNED`, and command failures).
5. **Invalid `--pattern`.** No exit code is assigned for a malformed regular expression. Question: which code should it use? I emit `{"error": "INVALID_PATTERN", ...}` with exit 2.

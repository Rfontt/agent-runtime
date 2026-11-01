# Knowledge CLIs

Three read-only scripts that give the planner its facts. They never write, never fetch, and their exit
codes are part of the contract. All three read `<target>/.agent-runtime/planning.json` first.

| Command | Answers |
|---|---|
| `index-project.py` | what exists in the project, at signature level — `clis/index-project.md` |
| `find-examples.py` | how this edit is already done here — `clis/find-examples.md` |
| `describe-kind.py` | what shape this kind must have — `clis/describe-kind.md` |

Shared exit codes:

| code | meaning |
|---|---|
| 0 | ok |
| 2 | the target is not a governed project (no `go.mod`, no `git`), or not the workspace root |
| 3 | unknown kind |
| 4 | the kind exists but its guideline is missing |
| 5 | `.agent-runtime/planning.json` is missing → run `setup-guidelines <target>` |

Every command prints JSON on stdout and human lines on stderr. A failure prints
`{ "error": "CODE", "message": "..." }` on stdout and exits non-zero, so a caller never has to parse prose.

## Why these three and not a search tool

- They make the research **reproducible**: the same commit produces the same map.
- They cap the planner's context: the map is signatures, not source; `find-examples` is a snippet, not a
  file.
- They turn "the planner says it looked" into evidence: `context.filesRead` and `context.guidelinesUsed` in
  the result are checked by the validator against what the CLIs actually returned.

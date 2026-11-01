# When something refuses

| Symptom | Cause | Fix |
|---|---|---|
| CLI exits 5 | `.agent-runtime/planning.json` missing | `setup-guidelines <target>` |
| CLI exits 4 | kind exists, guideline absent | seed the project again; do not invent the shape |
| CLI exits 3 | kind not in `planning.json` | the change does not fit a known kind — ask at the gate |
| `find-examples` returns `[]` | the project has no instance of that kind yet | a fact, not an error: design from the template |
| `validate-plan` rejects a decision | no guideline cited | cite a `RULE-<KIND>-NN` or drop the decision |
| `validate-plan` rejects a task | no file, or a body in a contract | name the file; move the body to IMPLEMENTING |
| Two alternatives, none chosen | the fork was not decided | decide, or take it to the human gate |

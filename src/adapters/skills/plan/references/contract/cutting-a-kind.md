# Cutting a new kind

Six kinds exist today:

`go/domain/aggregate`, `go/domain/domain-test`, `go/application/command-handler`,
`go/application/application-test`, `go/adapters/http/http-endpoint`, `go/adapters/http/http-endpoint-test`.

For a kind that does not exist yet, the material comes from the closest thing the project already has —
a skill, a reference document, a real file that repeats itself:

1. **Read the real code first.** The kinds above were cut from files the project actually writes, not from
   an ideal. A rule nobody follows is not a rule.
2. **Keep the rules and the signatures.** Turn each repeated decision into a `RULE-<KIND>-NN`, one sentence,
   testable, numbered stably.
3. **One `templates/<role>.md` per role**, signatures and fields only — never a body.
4. **Promote one real file per role to `examples/<role>.go`**, compiled and passing, so the planner copies
   a pattern instead of inventing one.
5. **Drop every scaffolding instruction.** A guideline that tells the agent to create files, substitute
   placeholders or run a generator is a scaffold wearing a guideline's clothes.
6. **Add the kind to `planning.json`** with `layer`, `guideline`, and one entry per `files[]` role, then
   seed a throwaway project and run `validate-guidelines.py` and the eval until both are clean.

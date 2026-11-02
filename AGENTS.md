# Agent Runtime v2

DDD + Hexagonal architecture for orchestrating AI coding workflows — the decider behind external agents.

## Quick Reference

- **Package manager:** npm
- **Runtime:** Node.js 24+ (type stripping — no build step, no `enum`, no parameter properties, `import type` required)
- **Typecheck:** `npm run typecheck`
- **Tests:** `npm test` (vitest)
- **Gate:** `npm run typecheck && npm test` — `npm run ci` is not wired yet (`.dependency-cruiser.cjs` is missing)
- **Layer gate (the projects we govern, not this repo):** `guideline-validation:<layer>` —
  `python3 .agents/skills/guideline/scripts/run.py --target <root> --layer <layer>` runs the layer's
  structure/design validations, its catalog rule checks, golangci-lint boundaries and its catalog eval,
  and prints one `{results, passed, failed, total}` contract.

## Architecture

```
src/domain/            Business rules (pure, zero I/O)
src/application/       Use cases, split by aggregate: <aggregate>/command/ and <aggregate>/query/
src/adapters/
  guidelines/go/       The governed catalog: <layer>/[<adapter>/]<kind>/ — entry, rules, anti-patterns,
                       test shape, templates, examples, executable checks and evals. Seeded into a
                       governed project by .agent-runtime/setup-guidelines
  skills/              grill-me, guideline, plan — SKILL.md + scripts/ + references/ + evals/.
                       Seeded as symlinks by .agent-runtime/setup-skills
  mcp/                 Protocol (mcp-server.ts), catalog (McpTools.ts)
  mcp/tools/           Tool, ToolResult, ToolCall, ToolHandlers, ToolDispatch + one folder per aggregate + schemas/
  repository/          File repositories, serialization, workflowFile helpers
src/infra/             Composition root, entrypoints
test/                  Vitest — fixtures, layer isolation, no logic in tests
```

## Conventions

- Union types over `enum`; `import type` for type-only imports; `crypto.randomUUID()` for IDs
- One type per file (`Tool.ts`, `PhaseResult.ts`, `SetPhaseResultCommand.ts`) — a file exports one concept
- Boundaries receive parameter objects, never positional fields (`changePhase({ id, workflowId, from, to })`, `setResult({ phaseId, workflowId, result })`)
- Adapters depend on the contract they use (`Pick<AddPhaseHandler, "handle">`), not on concrete handler instances
- MCP tool = descriptor (`name`, `description`, `inputSchema` from `mcp/tools/schemas/`) plus a `*Call` function; `McpTools.ts` lists what is advertised and `createToolDispatch` routes by tool name
- Aggregates are immutable — mutations return new instances
- Code and docs in English, zero comments in source
- IDs are UUIDs validated on construction

## Docs (load on demand)

| Topic | File |
|-------|------|
| Domain invariants, phase lifecycle, error codes | `docs/business-logic/business-logic.md` |
| Testing conventions (fixtures, fast-check, layer isolation) | `docs/tests/rules.md` |
| Governed catalog — kinds, the 77 rules and which are checkable | `src/adapters/guidelines/go/rules-manifest.md` |
| Governing a project: seeding, plan contract, layer gate | `src/adapters/skills/guideline/SKILL.md` |
| Design stage: contract → design, stops at the human gate | `src/adapters/skills/plan/SKILL.md` |
| Requirements stage: triggers, questions, approval gate | `src/adapters/skills/grill-me/SKILL.md` |

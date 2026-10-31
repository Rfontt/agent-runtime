# Agent Runtime v2

DDD + Hexagonal architecture for orchestrating AI coding workflows — the decider behind external agents.

## Quick Reference

- **Package manager:** npm
- **Runtime:** Node.js 24+ (type stripping — no build step, no `enum`, no parameter properties, `import type` required)
- **Typecheck:** `npm run typecheck`
- **Tests:** `npm test` (vitest)
- **Gate:** `npm run typecheck && npm test` — `npm run ci` is not wired yet (`.dependency-cruiser.cjs` is missing)

## Architecture

```
src/domain/            Business rules (pure, zero I/O)
src/application/       Use cases, split by aggregate: <aggregate>/command/ and <aggregate>/query/
src/adapters/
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
| Go domain tests (aggregates, value objects, policies) | `src/adapters/skills/test-domain/SKILL.md` |
| Go application tests (command, query, event handlers, sagas) | `src/adapters/skills/test-application/SKILL.md` |
| Go adapter tests (repositories, HTTP, MCP, consumers, clients) | `src/adapters/skills/test-adapter/SKILL.md` |
| Go fuzz, benchmarks, examples, coverage | `src/adapters/skills/test-go-advanced/SKILL.md` |

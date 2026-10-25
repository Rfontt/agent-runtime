# Agent Runtime v2

DDD + Hexagonal architecture for orchestrating AI coding workflows — the decider behind external agents.

## Quick Reference

- **Package manager:** npm
- **Runtime:** Node.js 24+ (type stripping — no build step, no `enum`, no parameter properties, `import type` required)
- **Typecheck:** `npm run typecheck`
- **Tests:** `npm test` (vitest)

## Architecture

```
src/domain/       Business rules (pure, zero I/O)
src/application/  Use cases (commands + handlers + results)
src/adapters/     Infrastructure (repositories, MCP server)
src/infra/        Composition root, entrypoints
test/             Vitest — fixtures, layer isolation, no logic in tests
```

## Conventions

- Union types over `enum`; `import type` for type-only imports; `crypto.randomUUID()` for IDs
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

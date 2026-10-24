# Agent Runtime v2

DDD + Hexagonal Architecture agent runtime for orchestrating AI coding workflows.

## Stack

- **Runtime**: Node.js 24+ (type stripping, no build step)
- **Language**: TypeScript (union types, explicit fields, `import type`)
- **Test**: Vitest + fast-check
- **Task runner**: [Task](https://taskfile.dev)

## Architecture

```
src/
  domain/          Business rules, aggregates, value objects
  application/     Use cases (commands + handlers + results)
  adapters/        Infrastructure implementations (repositories, services)
  infra/           Composition root, bootstrap
```

## Quick Start

```bash
npm install
npm run typecheck
npm test
```

Or with Task:

```bash
task test           # run all tests
task test:patterns  # verify test coding patterns
task quality        # tests + patterns + typecheck
task ci             # full CI pipeline
```

## Testing

53 tests across 3 layers. See [docs/tests/rules.md](docs/tests/rules.md) for conventions.

```bash
npm test                  # vitest run
npm run test:watch        # vitest watch
bash scripts/verify-test-patterns.sh  # pattern validation
```

## Business Logic

All invariants and rules documented in [docs/business-logic/business-logic.md](docs/business-logic/business-logic.md).
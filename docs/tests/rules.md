# Testing Rules

## Test Runner: Vitest

All tests use vitest with the `describe` → nested `describe` → `it` structure.

```typescript
import { describe, it, expect } from "vitest";

describe("AggregateName", () => {
  describe("methodOrBehavior", () => {
    it("should ...", () => {
      ...
    });
  });
});
```

## Fixture Pattern

Every test file has a corresponding fixture file:

- `Xxx.test.ts` — test functions only (describe/context/it)
- `XxxTestFixture.ts` — factory functions returning test objects

Fixtures are imported and used in tests to create expected objects.

### Factory Function Naming

Factory functions use the `a`/`an` prefix (indefinite article) to form readable sentences:

```typescript
const workflow = aWorkflowStarted();    // "workflow is a workflow started"
const response = anAllowResponse();     // "response is an allow response"
```

### Shared Constants

Primitive constant values shared across multiple tests in the same `describe` block
MUST be declared at the top of the block using SCREAMING_SNAKE_CASE:

```typescript
describe("Workflow", () => {
  const GRILLING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-7890-abcd-ef1234567890");
  const PLANNING_WORKFLOW_ID = new WorkflowId("f9e8d7c6-b5a4-3210-fedc-ba9876543210");
  // ...
});
```

### Fully Hardcoded Mock Objects

Fixture functions MUST return fully hardcoded mock objects with zero parameters.
Parameters are ONLY added when another test reuses the same fixture with a different value.

```typescript
// GOOD — fully hardcoded, no params
export const anAddPhaseResult = (): AddPhaseResult => ({
  workflowId: EXISTING_WORKFLOW_ID,
  phaseId: new PhaseId(PHASE_UUID),
  phaseType: "PLANNING",
  state: "IN_PROGRESS",
});

// BAD — receives values from the test when they are always the same
export const anAddPhaseResult = ({
  workflowId,
  phaseId,
  phaseType = "PLANNING",
  state = "IN_PROGRESS",
}: { ... }): AddPhaseResult => ({ ... });

// GOOD — a different scenario gets its own factory, still zero params
export const aPhase = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "AWAITING_APPROVAL");

export const anInProgressPhase = (): Phase =>
  new Phase(GRILLING_PHASE_ID, "GRILLING", "IN_PROGRESS");
```

The expected object in a test MUST NOT derive its values from `command`, `result`, or any other test variable.
All values come from hardcoded constants or fixtures.

```typescript
// GOOD — expected is fully hardcoded
const expected = anAddPhaseResult();
expect(result).toEqual(expected);

// BAD — expected derives workflowId from command
const expected = anAddPhaseResult({ workflowId: command.workflowId, ... });
```

### No Domain Method Calls in Fixtures

Fixture functions MUST NOT call domain methods (`.start()`, `.addPhase()`, `.approve()`, etc.).
All objects must be constructed directly with fixed values.

```typescript
// GOOD — direct constructor, all values hardcoded
export const aWorkflowStarted = (): Workflow =>
  new Workflow(
    new WorkflowId("550e8400-e29b-41d4-a716-446655440001"),
    "test prompt",
    [],
    "IN_PROGRESS",
  );

// BAD — calls domain factory method
export const aWorkflowStarted = (): Workflow =>
  Workflow.start("test prompt");
```

For tests that need random behavior (e.g., unique ID generation), mock
`crypto.randomUUID()` with `vi.spyOn()` to return fixed values:

```typescript
vi.spyOn(crypto, "randomUUID")
  .mockReturnValueOnce(FIRST_UUID)
  .mockReturnValueOnce(SECOND_UUID);
```

### Destructuring Defaults Only

A fixture MAY take parameters only when several tests reuse it with different values.
When it does, it MUST use destructuring defaults — no `??`, `if`, or ternary operators:

```typescript
// GOOD — destructuring defaults (no logic)
export const aWorkflowWithPrompt = ({
  prompt = "test prompt",
}: {
  prompt?: string;
} = {}): Workflow =>
  new Workflow(new WorkflowId(WORKFLOW_ID), prompt, [], "IN_PROGRESS");

// BAD — nullish coalescing is logic
export const aWorkflowWithPrompt = (params) =>
  new Workflow(new WorkflowId(WORKFLOW_ID), params.prompt ?? "test prompt", [], "IN_PROGRESS");
```

Preferred default: no parameters at all — add a dedicated factory per scenario instead.

### Aggregate IDs are UUIDs

All aggregate ID value objects (`WorkflowId`, `PhaseId`, `CapabilityId`) hold UUIDs.
Fixtures and test data MUST use valid UUID format strings.
Fast-check generators for IDs MUST use `fc.uuid()` instead of `fc.string()`.

## Assertions

- All `expect(...).toEqual(...)` or `expect(...).toStrictEqual(...)` MUST compare with a full object from a fixture — never attribute by attribute.
- No `expect(obj.prop).toBe(value)` — always `expect(obj).toEqual(expectedObject)`.

```typescript
// GOOD
const expected = aWorkflowStarted("test prompt");
expect(result).toEqual(expected);

// BAD
expect(result.state).toBe("IN_PROGRESS");
expect(result.phases).toHaveLength(0);
```

## No Logic in Tests

Tests MUST NOT contain loops, conditionals, or any branching logic.

- No `if`, `for`, `while`, `switch`, ternary (`?:`)
- Use parameterized tests or fast-check properties for multiple cases
- Mocks are allowed; logic is not

## Layer Isolation

Each architectural layer has its own test directory with its own fixtures:

- `test/domain/` — Domain layer: real domain objects, rules, invariants. No infrastructure mocks.
- `test/application/` — Application layer: use cases with fakes/mocks for dependencies.
- `test/adapters/` — Adapter layer: the real adapter under test, with its collaborators replaced. Repositories run against a real temp filesystem (`aTempBasePath`); MCP protocol and tool tests mock the use cases and never touch the filesystem.

Fixtures from one layer MUST NOT be imported into another layer's tests.

## Property-Based Testing (fast-check)

Use `fast-check` for invariants that hold for any input:

```typescript
import fc from "fast-check";

describe("WorkflowId", () => {
  describe("equals", () => {
    it("should be reflexive", () => {
      fc.assert(
        fc.property(fc.string(), (value) => {
          const id = new WorkflowId(value);
          expect(id.equals(id)).toBe(true);
        })
      );
    });
  });
});
```

## Domain Layer Specifics

- Test real domain objects only — no mocks, no stubs, no test doubles
- Interfaces (repositories, services) are NOT tested here — they are tested in the application layer
- Value Objects: test equality (reflexive, symmetric), immutability
- Aggregates: test factory methods, mutations return new instances, invariants

## Adapter Layer Specifics

Tests are black box: they go through the adapter's public entry point and never reach into its internals.

- **Mock the collaborators.** MCP tests inject `vi.fn()` use cases into `createToolDispatch` and `vi.fn()` as `callTool` into `buildMessageHandler`. They never construct handlers or repositories.
- **Composition belongs to production code, not to fixtures.** A fixture holds request factories, response factories and mock factories only — no tool map, no `try/catch`, no repository construction, no temp paths.
- **Filesystem only where the adapter owns it.** Repository tests use a real temp path (`aTempBasePath`) and delete it in `afterAll`.
- **`vi.spyOn` only on an instance you already own** (`crypto.randomUUID`, a repository handed to a handler). To replace a whole collaborator, use `vi.fn()`.
- **Fresh mocks per test** — build them in `beforeEach` (or inside the `it`) so state does not leak.

```typescript
// GOOD — real adapter, mocked use cases, no filesystem
const handlers = aToolHandlers();
const handleMessage = buildMessageHandler(MCP_TOOLS, createToolDispatch(handlers));

const response = await handleMessage(aPhaseSetResultRequest());

expect(response).toEqual(aPhaseSetResultSuccessResponse());
expect(handlers.setPhaseResult.handle).toHaveBeenCalledWith(aSetPhaseResultCommand());

// BAD — the fixture rebuilds the composition root and hits the filesystem
export const makeHandleMessage = (basePath: string) => {
  const repository = new WorkflowFileRepository(basePath);
  const toolMap = {
    "phase.create": (args) => createPhaseCall(new AddPhaseHandler(repository), args),
  };
  return buildMessageHandler([PHASE_CREATE_TOOL], (name, args) => toolMap[name](args));
};
```

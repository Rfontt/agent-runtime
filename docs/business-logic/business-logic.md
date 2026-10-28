# Business Logic

## Domain Invariants

### WorkflowId / PhaseId / CapabilityId

- IDs must be valid UUIDs (format `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`).
- Two IDs are equal when their string values match (`value === other.value`).
- IDs are immutable (readonly).

### Workflow

- `start(prompt)` creates a workflow with state `IN_PROGRESS` and empty phases.
- Phases are immutable — `addPhase()` and `approveLastPhase()` return a new `Workflow` instance.
- **Last phase must be concluded**: `addPhase()` throws if the last phase is not `COMPLETED` or `APPROVED` (skip check when phases list is empty).
- `approveLastPhase()` transitions the last phase from `IN_PROGRESS` to `APPROVED`. Only the last phase can be approved.

### Phase

- Immutable aggregate — `approve()` returns a new `Phase` with state `APPROVED`.
- `withResult(result)` returns a new `Phase` with the given payload; the original instance stays untouched.
- `approve()` preserves `result` through the state transition.
- `result` is optional (`undefined` until a payload is set) and readonly.
- All fields (id, type, state, result) are readonly.

### Policy

- `Policy` holds an ordered list of `PolicyRule` (`ALLOW` | `DENY`).
- Empty rule list is valid (no rules = no restrictions).
- Rules are preserved in insertion order.

### Gate

- `Gate.check(capability, phase)` determines if a capability is allowed for a given phase.
- `GateDecision` / `GateResult` carry `{ allowed: boolean, reason: string }`.

### DecisionService

- `evaluate(policy, capability, phase)` returns a `DecisionResponse` with the resulting rule and reason.

### PhaseRepository

- `changePhase({ id, workflowId, from, to })` transitions a phase type within a workflow.
- `setResult({ phaseId, workflowId, result })` attaches a result payload to a phase and returns a `PhaseResult`.
- Implementation must validate the transition against allowed phase transitions.
- Parameters are objects, never positional fields. `ChangePhaseRequest`, `SetPhaseResultRequest` and `PhaseResult` each live in their own file under `src/domain/phase/`.

### WorkflowRepository

- `save(workflow)` persists the full workflow aggregate.
- `findById(id)` returns the workflow or `null` if not found.

## Phase Lifecycle

Phases are sequential — only one phase is `IN_PROGRESS` at a time, and it is always the
**last phase** in the workflow.

```
1. CreateWorkflow  → adds GRILLING phase (IN_PROGRESS)     [last phase]
2. Work on it...
3. ApprovePhase    → last phase becomes APPROVED            [last phase]
4. AddPhase        → adds next phase (IN_PROGRESS)          [new last phase]
5. Work on it...
6. ApprovePhase    → last phase becomes APPROVED            [last phase]
```

**Rules:**

- Only the last phase can be `IN_PROGRESS`.
- `addPhase()` requires the last phase to be `COMPLETED` or `APPROVED`.
- `approve()` transitions `IN_PROGRESS` → `APPROVED`.
- `ApprovePhaseHandler` always acts on the last phase — it must be `IN_PROGRESS`.

## Application Rules

### CreateWorkflow

| Rule | Enforcement |
|------|-------------|
| Prompt must be non-empty | Application validates before calling domain |
| Initial phase is always `GRILLING` | Handler hardcodes the phase type |
| Initial phase state is `IN_PROGRESS` | Handler hardcodes the state |
| Workflow is persisted before returning | `workflowRepository.save()` called in handler |

### AddPhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| Last phase must be concluded | Domain enforces in `Workflow.addPhase()` |
| New phase state is `IN_PROGRESS` | Handler hardcodes the state |
| Workflow is persisted after adding | `workflowRepository.save()` called in handler |

### ApprovePhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| Last phase must be `IN_PROGRESS` | `phases[last]` is `undefined` or state !== `IN_PROGRESS` → throw `NO_PHASE_IN_PROGRESS` |
| Last phase transitions to `APPROVED` | Domain: `phase.approve()` returns new Phase with state `APPROVED` |
| Workflow is persisted after approval | `workflowRepository.save()` called in handler |

### SetPhaseResult

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | Repository read fails → throw, surfaced as an error result by the MCP adapter |
| Phase must exist inside the workflow | `requirePhaseIndex` → throw `PHASE_NOT_FOUND` |
| Result payload does not change type or state | Domain: `phase.withResult(result)` keeps both |
| Workflow is persisted after setting the result | Repository saves the rebuilt workflow aggregate |
| Returns the phase, its workflow and its state | Repository returns `PhaseResult` |

## Error Codes

| Error | Meaning |
|-------|---------|
| `WORKFLOW_NOT_FOUND` | Workflow does not exist in repository |
| `PHASE_NOT_FOUND` | Phase does not exist inside the workflow |
| `INVALID_PHASE_TRANSITION: <from>-<to>` | Transition not allowed by the repository configuration |
| `NO_PHASE_IN_PROGRESS` | Last phase is not `IN_PROGRESS` (no phase or already concluded) |
| `Cannot add phase: last phase is not concluded` | Last phase must be `COMPLETED` or `APPROVED` before adding a new one |
# Business Logic

## Domain Invariants

### WorkflowId / PhaseId / CapabilityId

- IDs must be valid UUIDs (format `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`).
- Two IDs are equal when their string values match (`value === value`).
- IDs are immutable (readonly).

### Workflow

- `start(prompt)` creates a workflow with state `IN_PROGRESS` and empty phases.
- Phases are immutable — `addPhase()` and `approveLastPhase()` return a new `Workflow` instance.
- **Last phase must be concluded**: `addPhase()` throws if the last phase is not `COMPLETED` or `APPROVED` (skip check when phases list is empty).
- **Phases follow the flow**: `addPhase()` throws when the new phase type is not the next type of the last phase (see Phase Flow).
- `approveLastPhase()` transitions the last phase from `AWAITING_APPROVAL` to `APPROVED`. Only the last phase can be approved, and a workflow without phases cannot be approved.

### Phase

- Immutable aggregate — every transition returns a new `Phase`.
- `submit()` transitions `IN_PROGRESS` → `AWAITING_APPROVAL` and requires a `result`.
- `approve()` transitions `AWAITING_APPROVAL` → `APPROVED`.
| `reject(feedback)` transitions `AWAITING_APPROVAL` → `REPROVED` and requires non-empty `feedback`.
- `rework()` transitions `REPROVED` → `IN_PROGRESS`, preserving the existing `result` and `feedback`.
- `withResult(result)` returns a new `Phase` with the given payload; the original instance stays untouched.
- `submit()`, `approve()` and `reject()` preserve `result`; `reject()` records `feedback`. `rework()` preserves both.
- `result` and `feedback` are optional and readonly.
- All fields (id, type, state, result, feedback) are readonly.

### Phase Flow

Phase types match in one direction only — a phase can only move to the type its predecessor
allows, so no phase jumps into a stage that was not prepared by the previous one.

| From | Allowed next |
|------|--------------|
| `GRILLING` | `PLANNING` |
| `PLANNING` | `IMPLEMENTING` |
| `IMPLEMENTING` | none — terminal |

`PhaseFlow.canTransition(from, to)` is the single source of this table.
`PhaseFlow.nextPhaseType(from)` is the single source of the "what comes next" rule and
returns `null` for a terminal phase (`IMPLEMENTING`).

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

- `setResult({ phaseId, workflowId, result })` attaches a result payload to a phase and returns a `PhaseResult`.
- Parameters are objects, never positional fields. `SetPhaseResultRequest` and `PhaseResult` each live in their own file under `src/domain/phase/`.
- A phase type never changes in place: advancing to the next type always appends a new phase through `Workflow.addPhase`, so concluded phases keep their result and the history stays auditable.

### WorkflowRepository

- `save(workflow)` persists the full workflow aggregate.
- `findById(id)` returns the workflow or `null` if not found.

## Phase Lifecycle

Phases are sequential — only one phase is active at a time, and it is always the
**last phase** in the workflow.

```
1. StartWorkflow  → adds GRILLING phase (IN_PROGRESS)       [last phase]
2. Work on it...
3. SubmitPhase     → last phase becomes AWAITING_APPROVAL    [last phase]
4. ApprovePhase    → last phase becomes APPROVED             (or RejectPhase → REPROVED)
5. AddPhase        → adds PLANNING phase (IN_PROGRESS)       [new last phase]
6. Repeat 2..4 for PLANNING → IMPLEMENTING
```

**Rules:**

- Only the last phase can be active (`IN_PROGRESS` or `AWAITING_APPROVAL`).
- `addPhase()` requires the last phase to be `COMPLETED` or `APPROVED` and its type to match the Phase Flow.
- `submit()` requires state `IN_PROGRESS` and a `result`.
- `approve()` and `reject()` require state `AWAITING_APPROVAL`.
- `ApprovePhaseHandler` always acts on the last phase — it must be `AWAITING_APPROVAL`.

## Application Rules

### StartWorkflow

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
| Phase type must follow the Phase Flow | Domain enforces through `PhaseFlow.canTransition` |
| New phase state is `IN_PROGRESS` | Handler hardcodes the state |
| Workflow is persisted after adding | `workflowRepository.save()` called in handler |

### ApprovePhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| Last phase must be `AWAITING_APPROVAL` | `phases[last]` is `undefined` or state !== `AWAITING_APPROVAL` → throw `NO_PHASE_AWAITING_APPROVAL` |
| Last phase transitions to `APPROVED` | Domain: `phase.approve()` returns new Phase with state `APPROVED` |
| Workflow is persisted after approval | `workflowRepository.save()` called in handler |

### RejectPhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| Last phase must be `AWAITING_APPROVAL` | `phases[last]` is `undefined` or state !== `AWAITING_APPROVAL` → throw `NO_PHASE_AWAITING_APPROVAL` |
| Feedback must explain the refusal | Domain: `phase.reject(feedback)` throws on blank feedback |
| Last phase transitions to `REPROVED` | Domain: `workflow.rejectLastPhase(feedback)` |
| Workflow is persisted after rejection | `workflowRepository.save()` called in handler |

### AdvancePhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| Workflow must have a phase | Last phase is `undefined` → throw `NO_PHASE_TO_ADVANCE` |
| Last phase must be concluded | State is neither `APPROVED` nor `COMPLETED` → throw `PHASE_NOT_CONCLUDED` |
| Next type comes from the flow | `PhaseFlow.nextPhaseType(lastPhase.type)` returns `null` → throw `NO_NEXT_PHASE` |
| Next type is never chosen by the caller | Handler derives it from `PhaseFlow`, never from the command |
| New phase is added through the aggregate | `workflow.addPhase(phase)` keeps the existing flow and concluded guards |
| New phase state is `IN_PROGRESS` | Handler hardcodes the state; identifier comes from `crypto.randomUUID()` |
| Workflow is persisted after advancing | `workflowRepository.save()` called in handler |
| Returns the new phase, its workflow and its state | Handler returns `{ workflowId, phaseId, phaseType, state }` |

### SetPhaseResult

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | Repository read fails → throw, surfaced as an error result by the MCP adapter |
| Phase must exist inside the workflow | `requirePhaseIndex` → throw `PHASE_NOT_FOUND` |
| Phase must be `IN_PROGRESS` | Domain: `phase.withResult(result)` throws when the state is not `IN_PROGRESS` |
| Result payload moves the phase to `AWAITING_APPROVAL` | Domain: `phase.withResult(result).submit()` |
| Result payload does not change the phase type | Domain: both methods keep `id` and `type` |
| Workflow is persisted after setting the result | Repository saves the rebuilt workflow aggregate |
| Returns the phase, its workflow and its state | Repository returns `PhaseResult` |

## Error Codes

| Error | Meaning |
|-------|---------|
| `WORKFLOW_NOT_FOUND` | Workflow does not exist in repository |
| `NO_PHASE_TO_ADVANCE` | Workflow has no phase to advance from |
| `PHASE_NOT_CONCLUDED` | Last phase is neither `APPROVED` nor `COMPLETED` |
| `NO_NEXT_PHASE` | Last phase type is terminal, so the flow has no next type |
| `PHASE_NOT_FOUND` | Phase does not exist inside the workflow |
| `NO_PHASE_AWAITING_APPROVAL` | Last phase is not `AWAITING_APPROVAL` (no phase or still in progress) |
| `NO_PHASE_REPROVED` | Last phase is not `REPROVED` (no phase to rework) |
| `Cannot add phase: last phase is not concluded` | Last phase must be `COMPLETED` or `APPROVED` before adding a new one |
| `Cannot add phase: <from> does not transition to <to>` | Phase type does not follow the Phase Flow |
| `Cannot submit phase: phase is not in progress` | Only `IN_PROGRESS` phases can be submitted for approval |
| `Cannot set result: phase is not in progress` | Only `IN_PROGRESS` phases accept a new result payload |
| `Cannot submit phase: result is required` | A phase cannot be submitted without a result payload |
| `Cannot approve phase: phase is not awaiting approval` | Only `AWAITING_APPROVAL` phases can be approved |
| `Cannot reject phase: phase is not awaiting approval` | Only `AWAITING_APPROVAL` phases can be rejected |
| `Cannot reject phase: feedback is required` | A rejection must explain why |
| `Cannot rework phase: phase is not reproved` | Only `REPROVED` phases can be reworked back to `IN_PROGRESS` |
| `Cannot rework phase: no phase exists` | Workflow has no phases to rework |
| `Cannot approve phase: no phase exists` | Workflow has no phases to approve |
| `Cannot reject phase: no phase exists` | Workflow has no phases to reject |

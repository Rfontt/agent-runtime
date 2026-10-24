import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import fc from "fast-check";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import { aWorkflowStarted, aPhase } from "./WorkflowTestFixture.ts";

describe("Workflow", () => {
  const GRILLING_WORKFLOW_ID = new WorkflowId("a1b2c3d4-e5f6-7890-abcd-ef1234567890");
  const PLANNING_WORKFLOW_ID = new WorkflowId("f9e8d7c6-b5a4-3210-fedc-ba9876543210");
  const FIRST_UUID = "11111111-1111-4111-1111-111111111111";
  const SECOND_UUID = "22222222-2222-4222-2222-222222222222";

  describe("start", () => {
    beforeEach(() => {
      vi.spyOn(crypto, "randomUUID").mockReturnValue(FIRST_UUID);
    });

    afterEach(() => {
      vi.restoreAllMocks();
    });

    it("should begin with IN_PROGRESS state", () => {
      const workflow = Workflow.start("test prompt");

      expect(workflow.state).toEqual("IN_PROGRESS");
    });

    it("should begin with an empty phase list", () => {
      const workflow = Workflow.start("test prompt");

      expect(workflow.phases).toEqual([]);
    });

    it("should assign a unique identifier to each started workflow", () => {
      vi.spyOn(crypto, "randomUUID")
        .mockReturnValueOnce(FIRST_UUID)
        .mockReturnValueOnce(SECOND_UUID);
      const firstWorkflow = Workflow.start("prompt a");
      const secondWorkflow = Workflow.start("prompt b");

      expect(firstWorkflow.id.equals(secondWorkflow.id)).toEqual(false);
    });
  });

  describe("addPhase", () => {
    it("should return a new workflow instance instead of mutating the original", () => {
      const originalWorkflow = aWorkflowStarted();

      const updatedWorkflow = originalWorkflow.addPhase(aPhase());

      expect(updatedWorkflow).not.toBe(originalWorkflow);
    });

    it("should keep the original workflow untouched after adding a phase", () => {
      const originalWorkflow = aWorkflowStarted();

      originalWorkflow.addPhase(aPhase());

      expect(originalWorkflow.phases).toEqual([]);
    });

    it("should append the new phase to the returned workflow", () => {
      const originalWorkflow = aWorkflowStarted();
      const newPhase = aPhase();

      const updatedWorkflow = originalWorkflow.addPhase(newPhase);

      expect(updatedWorkflow.phases).toEqual([newPhase]);
    });

    it("should never mutate the original phase list regardless of how many phases are added", () => {
      fc.assert(
        fc.property(fc.array(fc.uuid()), (phaseIds) => {
          const emptyWorkflow = aWorkflowStarted();
          const phases = phaseIds.map(
            (id) => new Phase(new PhaseId(id), "GRILLING", "COMPLETED"),
          );
          const workflowWithPhases = phases.reduce(
            (workflow, nextPhase) => workflow.addPhase(nextPhase),
            emptyWorkflow,
          );

          expect(workflowWithPhases.phases).toEqual(phases);
          expect(emptyWorkflow.phases).toEqual([]);
        }),
      );
    });
  });

  describe("approveLastPhase", () => {
    it("should transition the last phase from IN_PROGRESS to APPROVED", () => {
      const workflow = aWorkflowStarted();
      const phase = aPhase();
      const workflowWithPhase = workflow.addPhase(phase);

      const approvedWorkflow = workflowWithPhase.approveLastPhase();

      expect(approvedWorkflow.phases[0].state).toEqual("APPROVED");
    });

    it("should return a new workflow instance instead of mutating the original", () => {
      const workflow = aWorkflowStarted();
      const phase = aPhase();
      const workflowWithPhase = workflow.addPhase(phase);

      const approvedWorkflow = workflowWithPhase.approveLastPhase();

      expect(approvedWorkflow).not.toBe(workflowWithPhase);
    });

    it("should preserve the original workflow unchanged", () => {
      const workflow = aWorkflowStarted();
      const phase = aPhase();
      const workflowWithPhase = workflow.addPhase(phase);

      workflowWithPhase.approveLastPhase();

      expect(workflowWithPhase.phases[0].state).toEqual("AWAITING_APPROVAL");
    });
  });

  describe("WorkflowId equality", () => {
    it("should consider the same WorkflowId equal to itself", () => {
      fc.assert(
        fc.property(fc.uuid(), (value) => {
          const workflowId = new WorkflowId(value);

          expect(workflowId.equals(workflowId)).toEqual(true);
        }),
      );
    });

    it("should be symmetric regardless of comparison order", () => {
      fc.assert(
        fc.property(fc.uuid(), fc.uuid(), (firstIdValue, secondIdValue) => {
          const firstWorkflowId = new WorkflowId(firstIdValue);
          const secondWorkflowId = new WorkflowId(secondIdValue);

          expect(firstWorkflowId.equals(secondWorkflowId)).toEqual(
            secondWorkflowId.equals(firstWorkflowId),
          );
        }),
      );
    });

    it("should consider two WorkflowIds with the same value as equal", () => {
      const sameGrillingWorkflowId = new WorkflowId(GRILLING_WORKFLOW_ID.value);

      expect(GRILLING_WORKFLOW_ID.equals(sameGrillingWorkflowId)).toEqual(true);
    });

    it("should consider two WorkflowIds with different values as not equal", () => {
      expect(GRILLING_WORKFLOW_ID.equals(PLANNING_WORKFLOW_ID)).toEqual(false);
    });
  });
});
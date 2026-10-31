import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import fc from "fast-check";
import { WorkflowId } from "../../../src/domain/workflow/WorkflowId.ts";
import { Workflow } from "../../../src/domain/workflow/Workflow.ts";
import { Phase } from "../../../src/domain/phase/Phase.ts";
import { PhaseId } from "../../../src/domain/phase/PhaseId.ts";
import {
  GRILLING_WORKFLOW_ID,
  PLANNING_WORKFLOW_ID,
  FIRST_UUID,
  SECOND_UUID,
  aWorkflowStarted,
  aWorkflowWithApprovedGrilling,
  aWorkflowWithApprovedImplementing,
  aReprovedGrillingPhase,
  aWorkflowWithReprovedPhase,
  aPhase,
  aPlanningPhase,
  anImplementingPhase,
} from "./WorkflowTestFixture.ts";

describe("Workflow", () => {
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

    it("should append the next phase of the flow after a concluded phase", () => {
      const workflowWithApprovedGrilling = aWorkflowWithApprovedGrilling();
      const planningPhase = aPlanningPhase();

      const updatedWorkflow = workflowWithApprovedGrilling.addPhase(planningPhase);

      expect(updatedWorkflow.phases).toEqual([workflowWithApprovedGrilling.phases[0], planningPhase]);
    });

    it("should reject a phase that does not follow the flow", () => {
      const workflowWithApprovedGrilling = aWorkflowWithApprovedGrilling();
      const implementingPhase = anImplementingPhase();

      expect(() => workflowWithApprovedGrilling.addPhase(implementingPhase)).toThrow(
        "Cannot add phase: GRILLING does not transition to IMPLEMENTING",
      );
    });

    it("should reject a phase after the last phase of the flow", () => {
      const workflowWithApprovedImplementing = aWorkflowWithApprovedImplementing();
      const planningPhase = aPlanningPhase();

      expect(() => workflowWithApprovedImplementing.addPhase(planningPhase)).toThrow(
        "Cannot add phase: IMPLEMENTING does not transition to PLANNING",
      );
    });

    it("should never mutate the original phase list regardless of the phase identifier", () => {
      fc.assert(
        fc.property(fc.uuid(), (phaseId) => {
          const emptyWorkflow = aWorkflowStarted();
          const phase = new Phase(new PhaseId(phaseId), "GRILLING", "APPROVED");

          const workflowWithPhase = emptyWorkflow.addPhase(phase);

          expect(workflowWithPhase.phases).toEqual([phase]);
          expect(emptyWorkflow.phases).toEqual([]);
        }),
      );
    });
  });

  describe("approveLastPhase", () => {
    it("should transition the last phase from AWAITING_APPROVAL to APPROVED", () => {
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

    it("should reject a workflow without phases", () => {
      const workflow = aWorkflowStarted();

      expect(() => workflow.approveLastPhase()).toThrow(
        "Cannot approve phase: no phase exists",
      );
    });

    it("should reject a phase that is still in progress", () => {
      const workflow = aWorkflowStarted();
      const workflowWithPhase = workflow.addPhase(aPlanningPhase());

      expect(() => workflowWithPhase.approveLastPhase()).toThrow(
        "Cannot approve phase: phase is not awaiting approval",
      );
    });
  });

  describe("rejectLastPhase", () => {
    it("should transition the last phase from AWAITING_APPROVAL to REPROVED", () => {
      const workflow = aWorkflowStarted();
      const workflowWithPhase = workflow.addPhase(aPhase());

      const rejectedWorkflow = workflowWithPhase.rejectLastPhase("missing 404");

      expect(rejectedWorkflow.phases[0].state).toEqual("REPROVED");
    });

    it("should keep the feedback on the rejected phase", () => {
      const workflow = aWorkflowStarted();
      const workflowWithPhase = workflow.addPhase(aPhase());

      const rejectedWorkflow = workflowWithPhase.rejectLastPhase("missing 404");

      expect(rejectedWorkflow.phases[0].feedback).toEqual("missing 404");
    });

    it("should preserve the original workflow unchanged", () => {
      const workflow = aWorkflowStarted();
      const workflowWithPhase = workflow.addPhase(aPhase());

      workflowWithPhase.rejectLastPhase("missing 404");

      expect(workflowWithPhase.phases[0].state).toEqual("AWAITING_APPROVAL");
    });

    it("should reject a workflow without phases", () => {
      const workflow = aWorkflowStarted();

      expect(() => workflow.rejectLastPhase("missing 404")).toThrow(
        "Cannot reject phase: no phase exists",
      );
    });
  });

  describe("reworkLastPhase", () => {
    it("should flip the last reproved phase to IN_PROGRESS", () => {
      const workflow = aWorkflowWithReprovedPhase();

      const reworkedWorkflow = workflow.reworkLastPhase();

      expect(reworkedWorkflow.phases[0].state).toEqual("IN_PROGRESS");
    });

    it("should keep the result and the feedback on the reworked phase", () => {
      const workflow = aWorkflowWithReprovedPhase();

      const reworkedWorkflow = workflow.reworkLastPhase();

      expect(reworkedWorkflow.phases[0].result).toEqual({ schemaVersion: 1 });
      expect(reworkedWorkflow.phases[0].feedback).toEqual("missing 404");
    });

    it("should preserve the original workflow unchanged", () => {
      const workflow = aWorkflowWithReprovedPhase();

      workflow.reworkLastPhase();

      expect(workflow.phases[0].state).toEqual("REPROVED");
    });

    it("should leave the earlier phases identical", () => {
      const workflow = aWorkflowWithReprovedPhase();

      const reworkedWorkflow = workflow.reworkLastPhase();

      expect(reworkedWorkflow.phases[0].id).toEqual(workflow.phases[0].id);
      expect(reworkedWorkflow.phases[0].type).toEqual(workflow.phases[0].type);
    });

    it("should reject a workflow without phases", () => {
      const workflow = aWorkflowStarted();

      expect(() => workflow.reworkLastPhase()).toThrow(
        "Cannot rework phase: no phase exists",
      );
    });

    it("should throw when the last phase is not reproved", () => {
      const workflow = aWorkflowStarted();
      const workflowWithPhase = workflow.addPhase(aPhase());

      expect(() => workflowWithPhase.reworkLastPhase()).toThrow(
        "Cannot rework phase: phase is not reproved",
      );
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

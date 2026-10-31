import { describe, it, expect, vi } from "vitest";
import { SetPhaseResultHandler } from "../../../../src/application/phase/command/SetPhaseResultHandler.ts";
import type { PhaseRepository } from "../../../../src/domain/phase/PhaseRepository.ts";
import {
  aPhaseResult,
  aSetPhaseResultCommand,
  aSetPhaseResultRequest,
  aSetPhaseResultCommandResult,
} from "./SetPhaseResultHandlerTestFixture.ts";

describe("SetPhaseResultHandler", () => {
  describe("when the phase exists", () => {
    it("should return the phase, the workflow and its state", () => {
      const repository: PhaseRepository = {
        changePhase: vi.fn(),
        setResult: vi.fn().mockReturnValue(aPhaseResult()),
      };
      const handler = new SetPhaseResultHandler(repository);
      const command = aSetPhaseResultCommand();

      const result = handler.handle(command);
      const expected = aSetPhaseResultCommandResult();

      expect(result).toEqual(expected);
    });

    it("should hand the phase, the workflow and the payload to the repository", () => {
      const setResult = vi.fn().mockReturnValue(aPhaseResult());
      const repository: PhaseRepository = {
        changePhase: vi.fn(),
        setResult,
      };
      const handler = new SetPhaseResultHandler(repository);
      const command = aSetPhaseResultCommand();
      const expected = aSetPhaseResultRequest();

      handler.handle(command);

      expect(setResult).toHaveBeenCalledWith(expected);
    });
  });

  describe("when the phase does not exist", () => {
    it("should reject with PHASE_NOT_FOUND", () => {
      const repository: PhaseRepository = {
        changePhase: vi.fn(),
        setResult: vi.fn(() => {
          throw new Error("PHASE_NOT_FOUND");
        }),
      };
      const handler = new SetPhaseResultHandler(repository);
      const command = aSetPhaseResultCommand();

      expect(() => handler.handle(command)).toThrow("PHASE_NOT_FOUND");
    });
  });
});

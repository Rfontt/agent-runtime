import { CreateWorkflowHandler } from "../../../src/application/workflow/CreateWorkflowHandler.ts";
import type { CreateWorkflowCommand } from "../../../src/application/workflow/CreateWorkflowCommand.ts";
import { InMemoryWorkflowRepository } from "../fakes/InMemoryWorkflowRepository.ts";

export const aCreateWorkflowCommand = ({
  prompt = "test prompt",
}: {
  prompt?: string;
} = {}): CreateWorkflowCommand => ({
  prompt,
});

export const aCreateWorkflowHandler = (): CreateWorkflowHandler =>
  new CreateWorkflowHandler(new InMemoryWorkflowRepository());
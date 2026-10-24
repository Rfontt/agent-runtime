import { mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { join } from "node:path";
import type { WorkflowRepository } from "../../domain/workflow/WorkflowRepository.ts";
import type { Workflow } from "../../domain/workflow/Workflow.ts";
import type { WorkflowId } from "../../domain/workflow/WorkflowId.ts";
import { toJSON, fromJSON } from "./serialization.ts";

const WORKFLOWS_DIR = ".agent-runtime/workflows";

export class WorkflowFileRepository implements WorkflowRepository {
  readonly basePath: string;

  constructor(basePath: string) {
    this.basePath = basePath;
  }

  save(workflow: Workflow): void {
    const dir = join(this.basePath, WORKFLOWS_DIR);
    mkdirSync(dir, { recursive: true });

    const filePath = join(dir, `${workflow.id.value}.json`);
    const json = toJSON(workflow);
    writeFileSync(filePath, JSON.stringify(json, null, 2));
  }

  findById(id: WorkflowId): Workflow | null {
    const filePath = join(this.basePath, WORKFLOWS_DIR, `${id.value}.json`);

    try {
      const content = readFileSync(filePath, "utf-8");
      const json = JSON.parse(content);
      return fromJSON(json);
    } catch {
      return null;
    }
  }
}
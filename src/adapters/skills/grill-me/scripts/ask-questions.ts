import { readFileSync } from "node:fs";
import { join } from "node:path";

interface Question {
  id: string;
  question: string;
  options: string[];
  note?: string;
}

interface GrillConfig {
  common_questions: Question[];
  branches: Record<string, Question[]>;
}

const args = process.argv.slice(2);
const triggerArg = args.find((a) => a.startsWith("--trigger="));
const triggers = triggerArg?.replace("--trigger=", "").split(",") ?? [];

const configPath = join(import.meta.dirname, "../references/grill.json");
const config = JSON.parse(
  readFileSync(configPath, "utf-8"),
) as unknown as GrillConfig;

const questions: Question[] = [...config.common_questions];

for (const trigger of triggers) {
  const branch = config.branches[trigger];
  if (branch !== undefined) {
    questions.push(...branch);
  }
}

console.log(JSON.stringify({ questions }, null, 2));
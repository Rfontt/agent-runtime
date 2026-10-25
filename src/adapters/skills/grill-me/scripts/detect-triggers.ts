import { readFileSync } from "node:fs";
import { join } from "node:path";

interface GrillConfig {
  meta: { vocabulary: string[] };
}

const PROMPT = process.argv[2];
if (PROMPT === undefined || PROMPT.length === 0) {
  console.error("Usage: node detect-triggers.ts \"<prompt>\"");
  process.exit(1);
}

const configPath = join(import.meta.dirname, "../references/grill.json");
const config = JSON.parse(
  readFileSync(configPath, "utf-8"),
) as unknown as GrillConfig;

const vocabulary = config.meta.vocabulary;
const promptLower = PROMPT.toLowerCase();

const patterns: Record<string, string[]> = {
  command: ["command", "handler", "create", "update", "delete"],
  event: ["event", "publish", "subscribe", "domain event"],
  aggregate: ["aggregate", "entity", "root", "value object"],
  repository: ["repository", "port", "interface", "persist"],
  downstream: ["downstream", "integration", "external", "client", "rest", "http", "endpoint"],
  read_model: ["read model", "projection", "query", "view"],
  migration: ["migration", "schema", "ddl", "database"],
  tests: ["test", "spec", "unit test", "integration test"],
};

const triggers: string[] = [];

for (const [term, keywords] of Object.entries(patterns)) {
  if (vocabulary.includes(term)) {
    const matched = keywords.some((kw) => promptLower.includes(kw));
    if (matched) {
      triggers.push(term);
    }
  }
}

console.log(triggers.join(","));
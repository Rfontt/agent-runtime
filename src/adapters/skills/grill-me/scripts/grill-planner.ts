import { readFileSync } from "node:fs";
import { join } from "node:path";

interface LayerSkill {
  role: string;
  skills: string[];
  waits_for: string[];
  delivers: string;
}

interface GrillConfig {
  layer_skills: Record<string, LayerSkill>;
  isolation: string;
}

interface AgentPlan {
  agent: string;
  role: string;
  skills: string[];
  waits_for: string[];
  delivers: string;
}

interface Phase {
  phase: number;
  parallel: boolean;
  agents: AgentPlan[];
}

interface PlanOutput {
  team_of_agents: boolean;
  phases: Phase[];
  isolation: string;
}

function buildPlan(
  _answers: Record<string, string>,
  config: GrillConfig,
): PlanOutput {
  const layers = Object.entries(config.layer_skills).map(
    ([name, skill]) => ({
      agent: name,
      role: skill.role,
      skills: skill.skills,
      waits_for: skill.waits_for,
      delivers: skill.delivers,
    }),
  );

  const parallelLayers = layers.filter((l) => l.waits_for.length === 0);
  const sequentialLayers = layers.filter((l) => l.waits_for.length > 0);

  const phases: Phase[] = [];

  if (parallelLayers.length > 0) {
    phases.push({ phase: 1, parallel: true, agents: parallelLayers });
  }

  let phaseNo = phases.length + 1;
  for (const agent of sequentialLayers) {
    phases.push({ phase: phaseNo, parallel: false, agents: [agent] });
    phaseNo += 1;
  }

  return {
    team_of_agents: true,
    phases,
    isolation: config.isolation.trim(),
  };
}

const answersPath = process.argv[2];
if (answersPath === undefined) {
  console.error("Usage: node grill-planner.ts <answers.json>");
  process.exit(1);
}

const configPath = join(import.meta.dirname, "../references/grill.json");
const config = JSON.parse(
  readFileSync(configPath, "utf-8"),
) as unknown as GrillConfig;
const answers = JSON.parse(
  readFileSync(answersPath, "utf-8"),
) as Record<string, string>;

const plan = buildPlan(answers, config);
console.log(JSON.stringify(plan, null, 2));
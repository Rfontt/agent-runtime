import type { ToolResult } from "./ToolResult.ts";

export type ToolCall = (args: Record<string, unknown>) => ToolResult;

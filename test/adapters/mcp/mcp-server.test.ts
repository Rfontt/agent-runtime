import { describe, it, expect, beforeAll, afterAll } from "vitest";
import {
  aTempBasePath,
  cleanupTempPath,
  anInitializeResponse,
  aToolsListResponse,
  aMethodNotFoundError,
  makeHandleMessage,
} from "./mcp-serverTestFixture.ts";

describe("MCP server", () => {
  let basePath: string;
  let handleMessage: ReturnType<typeof makeHandleMessage>;

  beforeAll(() => {
    basePath = aTempBasePath();
    handleMessage = makeHandleMessage(basePath);
  });

  afterAll(() => {
    cleanupTempPath(basePath);
  });

  describe("initialize", () => {
    it("should return the protocol version and capabilities", async () => {
      const response = await handleMessage({
        jsonrpc: "2.0",
        id: 1,
        method: "initialize",
        params: { protocolVersion: "2025-06-18" },
      });

      expect(response).toEqual(anInitializeResponse());
    });
  });

  describe("tools/list", () => {
    it("should return the phase.create and workflow.create tool schemas", async () => {
      const response = await handleMessage({
        jsonrpc: "2.0",
        id: 2,
        method: "tools/list",
      });

      expect(response).toEqual(aToolsListResponse());
    });
  });

  describe("unknown method", () => {
    it("should return -32601 Method not found", async () => {
      const response = await handleMessage({
        jsonrpc: "2.0",
        id: 7,
        method: "unknown/method",
      });

      expect(response).toEqual(aMethodNotFoundError());
    });
  });

  describe("notification (no id)", () => {
    it("should return null", async () => {
      const response = await handleMessage({
        jsonrpc: "2.0",
        method: "notifications/initialized",
      });

      expect(response).toEqual(null);
    });
  });
});
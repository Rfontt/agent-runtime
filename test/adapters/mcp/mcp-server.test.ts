import { describe, it, expect, vi } from "vitest";
import { buildMessageHandler } from "../../../src/adapters/mcp/mcp-server.ts";
import { MCP_TOOLS } from "../../../src/adapters/mcp/toolRouter.ts";
import {
  anInitializeRequest,
  anInitializeResponse,
  aToolsListRequest,
  aToolsListResponse,
  anUnknownMethodRequest,
  aMethodNotFoundError,
  aNotification,
  aToolCallRequest,
  aToolCallArgs,
  anOkToolResult,
  aToolCallResponse,
} from "./mcp-serverTestFixture.ts";

describe("MCP server", () => {
  const callTool = vi.fn();
  const handleMessage = buildMessageHandler(MCP_TOOLS, callTool);

  describe("initialize", () => {
    it("should return the protocol version and capabilities", async () => {
      const response = await handleMessage(anInitializeRequest());

      expect(response).toEqual(anInitializeResponse());
    });
  });

  describe("tools/list", () => {
    it("should advertise every registered tool schema", async () => {
      const response = await handleMessage(aToolsListRequest());

      expect(response).toEqual(aToolsListResponse());
    });
  });

  describe("tools/call", () => {
    it("should wrap the tool result in a text content block", async () => {
      callTool.mockReturnValue(anOkToolResult());

      const response = await handleMessage(aToolCallRequest());

      expect(response).toEqual(aToolCallResponse());
    });

    it("should delegate the tool name and the arguments", async () => {
      callTool.mockReturnValue(anOkToolResult());

      await handleMessage(aToolCallRequest());

      expect(callTool).toHaveBeenCalledWith("phase.create", aToolCallArgs());
    });
  });

  describe("unknown method", () => {
    it("should return -32601 Method not found", async () => {
      const response = await handleMessage(anUnknownMethodRequest());

      expect(response).toEqual(aMethodNotFoundError());
    });
  });

  describe("notification (no id)", () => {
    it("should return null", async () => {
      const response = await handleMessage(aNotification());

      expect(response).toEqual(null);
    });
  });
});

# MCP Tool Testing

An MCP tool test feeds the server a JSON-RPC request and asserts the JSON-RPC response. The
protocol concerns (initialize, tools/list, notifications) and the tool behaviour
(`tools/call`) belong in separate test files with their own fixtures.

## Split the files

| File | Covers |
|---|---|
| `mcp_server_test.go` | initialize, tools/list, unknown method, notification handling |
| `mcp_tools_test.go` | `tools/call` per tool: success, unknown tool, domain error, invalid arguments |

Shared infrastructure (the message handler factory, a temp base path) is owned by the
protocol fixture and re-exported by the tool fixture, so each test file imports only its own
fixture.

## Protocol request

```go
package mcp

import (
	"encoding/json"
	"testing"
)

func TestHandleMessage_Initialize(t *testing.T) {
	got := handleMessage(t, anInitializeRequest())

	if diff := cmp.Diff(anInitializeResponse(), got); diff != "" {
		t.Errorf("handleMessage(initialize) mismatch (-want +got):\n%s", diff)
	}
}
```

## Tool call

```go
func TestHandleMessage_PhaseCreate(t *testing.T) {
	t.Run("when the last phase is concluded", func(t *testing.T) {
		basePath := aTempBasePath(t)
		handler := makeHandleMessage(basePath)
		saveWorkflow(t, basePath, aWorkflowWithCompletedPhase())

		got := handler(aPhaseCreateRequest())

		if diff := cmp.Diff(aPhaseCreateSuccessResponse(), got); diff != "" {
			t.Errorf("handleMessage(phase.create) mismatch (-want +got):\n%s", diff)
		}
	})

	t.Run("when the workflow does not exist", func(t *testing.T) {
		handler := makeHandleMessage(aTempBasePath(t))

		got := handler(aPhaseCreateRequest())

		if diff := cmp.Diff(aWorkflowNotFoundResponse(), got); diff != "" {
			t.Errorf("handleMessage(phase.create) mismatch (-want +got):\n%s", diff)
		}
	})
}
```

## Rules

- Requests and responses are fixtures, not inline JSON. Every `cmp.Diff` and every
  `handleMessage` call in the test references a factory.
- The response is compared as a whole. Partial assertions on `result.content[0].text`
  hide a changed envelope.
- Error paths are responses, not panics: `isError: true` with a message the caller can act
  on.
- Scenario conditions go in the `it`/`t.Run` description; the `describe`/package names the
  tool.
- A temp path is created per test and cleaned with `t.Cleanup`; never reuse a directory
  across tests.
- Write a case for: unknown tool name, malformed arguments, missing required argument,
  domain rejection, and success.

## Fixture shape

```go
func aPhaseCreateRequest() jsonrpcRequest {
	return jsonrpcRequest{
		JSONRPC: "2.0",
		ID:      1,
		Method:  "tools/call",
		Params: jsonrpcParams{
			Name:      "phase.create",
			Arguments: map[string]any{"workflowId": WORKFLOW_ID},
		},
	}
}

func aPhaseCreateSuccessResponse() jsonrpcResponse {
	return jsonrpcResponse{
		JSONRPC: "2.0",
		ID:      1,
		Result: toolResult{
			Content: []content{{Type: "text", Text: `{"phaseId":"` + PHASE_ID + `","state":"IN_PROGRESS"}`}},
			IsError: false,
		},
	}
}
```

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures)
- https://pkg.go.dev/testing (T.TempDir, T.Cleanup, T.Helper)
- https://pkg.go.dev/cmd/go#hdr-Test_packages (testdata directory)

const VERSION = "0.5.0";
const SERVER_NAME = "browser67-tmwd-browser";

let defaultRegistryPromise = null;

function loadDefaultRegistry() {
  if (!defaultRegistryPromise) {
    defaultRegistryPromise = import("../mcp/browser/tool-registry.mjs");
  }
  return defaultRegistryPromise;
}

function sendResponse(id, result, output = process.stdout) {
  output.write(`${JSON.stringify({ jsonrpc: "2.0", id, result })}\n`);
}

function sendError(id, code, message, output = process.stdout) {
  output.write(`${JSON.stringify({ jsonrpc: "2.0", id, error: { code, message } })}\n`);
}

function listToolsPayload(options = {}) {
  const listTools = options.listTools;
  if (typeof listTools !== "function") {
    throw new Error("listToolsPayload requires options.listTools");
  }
  return { tools: listTools() };
}

function createRequestHandler(options = {}) {
  const output = options.output ?? process.stdout;
  const dispatchTool = options.dispatchTool ?? (async (name, args, context) => {
    const registry = await loadDefaultRegistry();
    return registry.dispatchRegisteredTool(name, args, context);
  });
  const listTools = options.listTools ?? (async () => {
    const registry = await loadDefaultRegistry();
    return registry.listRegisteredTools();
  });
  const onInitialized = typeof options.onInitialized === "function" ? options.onInitialized : null;
  return function handleRequest(request) {
    const { id, method, params } = request;
    if (!method || typeof method !== "string") {
      sendError(id ?? null, -32600, "invalid request: missing method", output);
      return;
    }
    if (method === "initialize") {
      sendResponse(id, {
        protocolVersion: "2024-11-05",
        serverInfo: {
          name: SERVER_NAME,
          version: VERSION,
        },
        capabilities: {
          tools: {},
        },
      }, output);
      return;
    }
    if (method === "tools/list") {
      const toolsOrPromise = listTools();
      if (toolsOrPromise && typeof toolsOrPromise.then === "function") {
        toolsOrPromise
          .then((tools) => {
            sendResponse(id, { tools }, output);
          })
          .catch((error) => {
            sendError(id ?? null, -32000, `tools/list failed: ${String(error)}`, output);
          });
      } else {
        sendResponse(id, { tools: toolsOrPromise }, output);
      }
      return;
    }
    if (method === "tools/call") {
      const toolName = params?.name;
      const args = params?.arguments ?? {};
      if (typeof toolName !== "string") {
        sendError(id ?? null, -32602, "tools/call requires string params.name", output);
        return;
      }
      dispatchTool(toolName, args, { request_id: String(id ?? "") })
        .then((result) => {
          sendResponse(id, result, output);
        })
        .catch((error) => {
          sendError(id ?? null, -32000, `tool execution failed: ${String(error)}`, output);
        });
      return;
    }
    if (method === "notifications/initialized") {
      onInitialized?.();
      return;
    }
    sendError(id ?? null, -32601, `method not found: ${method}`, output);
  };
}

export {
  VERSION,
  SERVER_NAME,
  createRequestHandler,
  listToolsPayload,
  sendError,
  sendResponse,
};

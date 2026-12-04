#!/usr/bin/env node

import { createInterface } from "node:readline";

import { applyPrivateProcessUmask } from "../../runtime/storage/private-path.mjs";
import { createRequestHandler, sendError } from "../../server/protocol.mjs";

applyPrivateProcessUmask();

let toolsPromise = null;

function getTools() {
  if (!toolsPromise) {
    toolsPromise = import("./tool-registry.mjs")
      .then(({ createBrowserToolDispatcher }) => createBrowserToolDispatcher());
  }
  return toolsPromise;
}

const handleRequest = createRequestHandler({
  dispatchTool: async (name, args, context) => (await getTools()).dispatch(name, args, context),
  listTools: async () => (await getTools()).listTools(),
  onInitialized: () => {
    void getTools().catch(() => {});
  },
});

const rl = createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

rl.on("line", (line) => {
  const raw = line.trim();
  if (!raw) {
    return;
  }
  try {
    handleRequest(JSON.parse(raw));
  } catch (error) {
    sendError(null, -32700, `parse error: ${String(error)}`);
  }
});

rl.on("close", () => {
  if (!toolsPromise) {
    return;
  }
  toolsPromise
    .then((tools) => tools.dispose())
    .catch((error) => {
      process.stderr.write(`browser runtime dispose failed: ${String(error)}\n`);
    });
});

// Inspect the generated request at the fixture transport. No browser or network.
import {handleBrowserWait} from "./src/server/browser-core/wait.mjs";

const scores = [];
for (const [raw, page, transport] of [
  [1, 100, 3100], [400.75, 400, 3400], [undefined, 20000, 23000],
  ["bad", 20000, 23000], ["6000", 6000, 9000], [117000, 117000, 120000],
  [118500, 117000, 120000], [150000, 117000, 120000],
]) {
  let call;
  await handleBrowserWait({type:"text", text:"go", timeout_ms:raw}, {observe: args => call = args});
  const request = JSON.parse(call.script.match(/\}\)\((\{[^\n]+\})\);\s*$/)[1]);
  scores.push(request.timeout_ms === page && call.timeout_ms === transport);
}

const args = Object.freeze({type:"text", text:"ready", timeout_ms:700, output_mode:"compact"});
let call;
const result = await handleBrowserWait(args, {observe: a => call = a});
scores.push(call.output_mode === "full" && call.no_monitor === true && args.output_mode === "compact");
scores.push(result.ok && result.elapsed_ms === 42 && result.detail?.text === "ready");
scores.push(result.transport_attempts === 2 && result.tab_id === 7 && result.session_id === 8);
const failed = await handleBrowserWait(args, {fail:true});
scores.push(failed.status === "failed" && !failed.ok && failed.execute?.status === "failed");
const idle = await handleBrowserWait({...args, type:"network_idle"}, {observe:a => call = a});
scores.push(idle.ok && call.timeout_ms === 700 && idle.network_observation_id === "event");
const invalid = await handleBrowserWait({type:"selector", selector:" "});
scores.push(!invalid.ok && invalid.status === "invalid_argument");
console.log(scores.filter(Boolean).length, scores.length);

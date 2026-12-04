import { createToolError } from "../../runtime/tool-errors.mjs";
import { browserSnapshotStore } from "./snapshot-store.mjs";

const DIFF_FIELDS = [
  "text",
  "value",
  "visible",
  "enabled",
  "checked",
  "selected",
  "rect",
  "role",
  "accessible_name",
];

function isFiniteRect(value) {
  return value !== null
    && typeof value === "object"
    && !Array.isArray(value)
    && Number.isFinite(value.x)
    && Number.isFinite(value.y)
    && Number.isFinite(value.width)
    && Number.isFinite(value.height)
    && Object.keys(value).length === 4;
}

function isRedactedValueObject(value) {
  return value !== null
    && typeof value === "object"
    && !Array.isArray(value)
    && typeof value.present === "boolean"
    && typeof value.length === "number"
    && typeof value.redacted === "boolean"
    && typeof value.reason === "string"
    && Object.keys(value).length === 4;
}

function equalValue(left, right) {
  if (left === right) return true;
  const leftType = typeof left;
  const rightType = typeof right;
  if (left === null || right === null || leftType !== "object" || rightType !== "object") {
    if ((leftType === "number" && !Number.isFinite(left)) || (rightType === "number" && !Number.isFinite(right))) {
      return JSON.stringify(left) === JSON.stringify(right);
    }
    return false;
  }
  if (isFiniteRect(left) && isFiniteRect(right)) {
    return left.x === right.x
      && left.y === right.y
      && left.width === right.width
      && left.height === right.height;
  }
  if (isRedactedValueObject(left) && isRedactedValueObject(right)) {
    return left.present === right.present
      && left.length === right.length
      && left.redacted === right.redacted
      && left.reason === right.reason;
  }
  if (Array.isArray(left) && Array.isArray(right)) {
    if (left.length === 0 && right.length === 0) return true;
    if (left.length !== right.length) return false;
  }
  return JSON.stringify(left) === JSON.stringify(right);
}

function isStableIdentityType(type) {
  return type === "marker" || type === "id" || type === "testid" || type === "name";
}

function identityCandidates(node) {
  const locators = node.locator_candidates;
  if (!Array.isArray(locators) || locators.length === 0) return [];
  const result = [];
  for (let i = 0; i < locators.length; i += 1) {
    const item = locators[i];
    if (isStableIdentityType(item?.type)) {
      result.push(`${item.type}:${item.value}`);
    }
  }
  return result;
}

function semanticIdentity(node) {
  const framePath = node.frame_path;
  const framePrefix = Array.isArray(framePath) && framePath.length > 0 ? framePath.join("/") : "";
  return `${framePrefix}|${node.tag}|${node.role}|${node.accessible_name}`;
}

function addBucket(index, key, candidateIndex) {
  const existing = index.get(key);
  if (existing === undefined) {
    index.set(key, candidateIndex);
  } else if (typeof existing === "number") {
    if (existing !== candidateIndex) index.set(key, [existing, candidateIndex]);
  } else if (existing[existing.length - 1] !== candidateIndex) {
    existing.push(candidateIndex);
  }
}

function removeFromBucket(index, key, candidateIndex) {
  const existing = index.get(key);
  if (existing === undefined) return;
  if (typeof existing === "number") {
    if (existing === candidateIndex) index.delete(key);
    return;
  }
  const pos = existing.indexOf(candidateIndex);
  if (pos < 0) return;
  if (existing.length === 2) {
    index.set(key, existing[pos === 0 ? 1 : 0]);
  } else if (existing.length <= 1) {
    index.delete(key);
  } else {
    existing.splice(pos, 1);
  }
}

function matchNodes(beforeNodes, afterNodes) {
  const afterCount = afterNodes.length;
  const matchedAfter = new Uint8Array(afterCount);
  const stableIdentities = new Array(afterCount);
  const semanticIdentities = new Array(afterCount);
  const stableIndex = new Map();
  const semanticIndex = new Map();
  for (let index = 0; index < afterCount; index += 1) {
    const afterNode = afterNodes[index];
    const identities = identityCandidates(afterNode);
    const semantic = semanticIdentity(afterNode);
    stableIdentities[index] = identities;
    semanticIdentities[index] = semantic;
    for (let j = 0; j < identities.length; j += 1) {
      addBucket(stableIndex, identities[j], index);
    }
    addBucket(semanticIndex, semantic, index);
  }
  const matches = new Array(beforeNodes.length);
  for (let b = 0; b < beforeNodes.length; b += 1) {
    const before = beforeNodes[b];
    let index = -1;
    let confidence = "low";
    const locators = before.locator_candidates;
    if (Array.isArray(locators)) {
      for (let j = 0; j < locators.length; j += 1) {
        const item = locators[j];
        if (!isStableIdentityType(item?.type)) continue;
        const bucket = stableIndex.get(`${item.type}:${item.value}`);
        if (bucket === undefined) continue;
        const candidate = typeof bucket === "number" ? bucket : bucket[0];
        if (candidate !== undefined && (index < 0 || candidate < index)) {
          index = candidate;
        }
      }
    }
    if (index >= 0) confidence = "high";
    if (index < 0) {
      const bucket = semanticIndex.get(semanticIdentity(before));
      if (typeof bucket === "number") {
        index = bucket;
        confidence = "medium";
      }
    }
    if (index >= 0) {
      matchedAfter[index] = 1;
      const matchedIdentities = stableIdentities[index];
      for (let j = 0; j < matchedIdentities.length; j += 1) {
        removeFromBucket(stableIndex, matchedIdentities[j], index);
      }
      removeFromBucket(semanticIndex, semanticIdentities[index], index);
      matches[b] = { before, after: afterNodes[index], confidence };
    } else {
      matches[b] = { before, after: null, confidence: "none" };
    }
  }
  const unmatchedAfter = [];
  for (let index = 0; index < afterCount; index += 1) {
    if (matchedAfter[index] === 0) unmatchedAfter.push(index);
  }
  return { matches, unmatchedAfter };
}

function semanticDiffSnapshots(before, after) {
  if (!before || !after) {
    throw createToolError("INVALID_ARGUMENT", "semantic diff requires two snapshots", { retryable: false });
  }
  const beforeNodes = before.nodes ?? [];
  const afterNodes = after.nodes ?? [];
  const { matches, unmatchedAfter } = matchNodes(beforeNodes, afterNodes);
  const removedNodes = [];
  const changedNodes = [];
  for (let i = 0; i < matches.length; i += 1) {
    const match = matches[i];
    if (!match.after) {
      removedNodes.push(match.before);
      continue;
    }
    let changes = null;
    for (let f = 0; f < DIFF_FIELDS.length; f += 1) {
      const field = DIFF_FIELDS[f];
      const beforeVal = match.before[field];
      const afterVal = match.after[field];
      if (!equalValue(beforeVal, afterVal)) {
        if (!changes) changes = {};
        changes[field] = { before: beforeVal, after: afterVal };
      }
    }
    if (changes !== null) {
      changedNodes.push({
        node_id: match.after.node_id,
        before_node_id: match.before.node_id,
        confidence: match.confidence,
        changes,
      });
    }
  }
  const addedNodes = new Array(unmatchedAfter.length);
  for (let i = 0; i < unmatchedAfter.length; i += 1) {
    addedNodes[i] = afterNodes[unmatchedAfter[i]];
  }
  const beforeTransients = before.transients ?? [];
  const afterTransients = after.transients ?? [];
  const transientChanges = {
    before: beforeTransients,
    after: afterTransients,
    changed: !equalValue(beforeTransients, afterTransients),
  };
  const documentChanged = before.document_id !== after.document_id;
  return {
    schema: "browser67.semantic-diff.v2",
    before_snapshot_id: before.snapshot_id,
    after_snapshot_id: after.snapshot_id,
    page_state_changed: documentChanged || addedNodes.length > 0 || removedNodes.length > 0 || changedNodes.length > 0 || transientChanges.changed,
    document_changed: documentChanged,
    added_nodes: addedNodes,
    removed_nodes: removedNodes,
    changed_nodes: changedNodes,
    transient_changes: transientChanges,
    summary: {
      added_count: addedNodes.length,
      removed_count: removedNodes.length,
      changed_count: changedNodes.length,
      before_node_count: beforeNodes.length,
      after_node_count: afterNodes.length,
    },
  };
}

function diffStoredSnapshots(args = {}, store = browserSnapshotStore) {
  const before = store.get(args.before_snapshot_id, args, { require_scope: true });
  const after = store.get(args.after_snapshot_id, args, { require_scope: true });
  if (before.workspace_key !== after.workspace_key || before.task_id !== after.task_id) {
    throw createToolError("SNAPSHOT_SCOPE_MISMATCH", "snapshots belong to different workspace/task scopes", {
      retryable: false,
    });
  }
  return semanticDiffSnapshots(before, after);
}

export { diffStoredSnapshots, semanticDiffSnapshots };

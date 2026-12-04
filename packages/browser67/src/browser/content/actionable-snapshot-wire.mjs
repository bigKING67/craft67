const WIRE_LOCATOR_TYPES = ["id", "testid", "name", "css"];

function unpackWireNode(tuple) {
  const [
    nodeId, tag, role, rawName, text, rawVal, flags,
    x, y, width, height, rawFramePath, rawShadowPath, rawSensitivity, rawLocators,
  ] = tuple;
  const accessibleName = rawName === 0 ? text : rawName;
  const sensitivity = rawSensitivity === 0 ? "none" : rawSensitivity;
  const value = rawSensitivity !== 0 && Array.isArray(rawVal)
    ? { present: rawVal[0] === 1, length: rawVal[1], redacted: true, reason: rawSensitivity }
    : rawVal;
  const candidates = [{ type: "marker", value: `[data-browser67-node-id="${nodeId}"]` }];
  const locs = Array.isArray(rawLocators) ? rawLocators : [];
  let roleNameInserted = false;
  const insertRoleName = () => {
    if (!roleNameInserted && role && accessibleName) {
      candidates.push({ type: "role_name", role, name: accessibleName });
      roleNameInserted = true;
    }
  };
  for (let i = 0; i < locs.length; i += 2) {
    const code = locs[i];
    if (code === 3) insertRoleName();
    candidates.push({ type: WIRE_LOCATOR_TYPES[code], value: locs[i + 1] });
  }
  insertRoleName();
  const node = {
    node_id: nodeId,
    tag,
    role,
    accessible_name: accessibleName,
    text,
    value,
    visible: (flags & 1) !== 0,
    enabled: (flags & 2) !== 0,
  };
  if ((flags & 4) !== 0) node.checked = (flags & 8) !== 0;
  if ((flags & 16) !== 0) node.selected = (flags & 32) !== 0;
  node.rect = { x, y, width, height };
  node.frame_path = rawFramePath === 0 ? [] : rawFramePath;
  node.shadow_path = rawShadowPath === 0 ? [] : rawShadowPath;
  node.sensitivity = sensitivity;
  node.locator_candidates = candidates;
  return node;
}

function unpackWireSnapshot(raw) {
  if (typeof raw !== "string" || !raw.startsWith('{"__b67_snap_wire":1,')) {
    return raw;
  }
  const parsed = JSON.parse(raw);
  return {
    ...parsed,
    nodes: Array.isArray(parsed.nodes) ? parsed.nodes.map(unpackWireNode) : [],
  };
}

export {
  unpackWireNode,
  unpackWireSnapshot,
};

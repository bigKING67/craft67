function normalizeMainOnlyMinChars(raw) {
  const parsed = Number(raw ?? 600);
  if (!Number.isFinite(parsed)) return 600;
  return Math.max(100, Math.min(10_000, Math.floor(parsed)));
}

function normalizeMainOnlyMinCoverage(raw) {
  const parsed = Number(raw ?? 0.35);
  if (!Number.isFinite(parsed)) return 0.35;
  return Math.max(0.05, Math.min(0.95, parsed));
}

export {
  normalizeMainOnlyMinChars,
  normalizeMainOnlyMinCoverage,
};

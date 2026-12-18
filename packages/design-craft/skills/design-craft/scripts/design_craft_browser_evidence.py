#!/usr/bin/env python3
"""Emit and validate redacted browser evidence for product UI taste reviews."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

sys.dont_write_bytecode = True

EVIDENCE_JS = r"""return (() => {
  const MAX_TEXT = 96;
  const SAMPLE_LIMIT = 8;
  const redact = (value) => String(value || "")
    .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, "[email]")
    .replace(/\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+/gi, "[auth]")
    .replace(/\b(?:sk|pk|ak|api|token|secret|key)[-_]?[A-Za-z0-9]{12,}\b/gi, "[secret]")
    .replace(/[A-Za-z0-9._-]+\.(?:json|env|pem|key|p12|txt)/g, "[file]")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, MAX_TEXT);

  const visible = (el) => {
    if (!el || typeof el.getBoundingClientRect !== "function") return false;
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return (
      rect.width > 0 &&
      rect.height > 0 &&
      style.visibility !== "hidden" &&
      style.display !== "none" &&
      Number(style.opacity || "1") > 0
    );
  };

  let colorCtx = null;
  const parseRgba = (raw) => {
    const value = String(raw || "").trim();
    if (!value || value === "transparent") return [0, 0, 0, 0];
    const match = value.match(
      /^rgba?\(\s*([\d.]+)(?:\s*,\s*|\s+)([\d.]+)(?:\s*,\s*|\s+)([\d.]+)(?:\s*[,/]\s*([\d.%]+))?\s*\)$/i
    );
    if (match) {
      const alphaRaw = match[4];
      const alpha = alphaRaw === undefined
        ? 1
        : alphaRaw.endsWith("%")
          ? Number(alphaRaw.slice(0, -1)) / 100
          : Number(alphaRaw);
      return [
        Math.max(0, Math.min(255, Number(match[1]))),
        Math.max(0, Math.min(255, Number(match[2]))),
        Math.max(0, Math.min(255, Number(match[3]))),
        Math.max(0, Math.min(1, Number.isFinite(alpha) ? alpha : 1))
      ];
    }
    try {
      if (!colorCtx && typeof document !== "undefined" && document.createElement) {
        const canvas = document.createElement("canvas");
        canvas.width = 1;
        canvas.height = 1;
        colorCtx = canvas.getContext && canvas.getContext("2d", { willReadFrequently: true });
      }
      if (colorCtx) {
        colorCtx.clearRect(0, 0, 1, 1);
        colorCtx.fillStyle = value;
        colorCtx.fillRect(0, 0, 1, 1);
        const data = colorCtx.getImageData(0, 0, 1, 1).data;
        return [data[0], data[1], data[2], Number((data[3] / 255).toFixed(4))];
      }
    } catch (_err) {}
    return null;
  };

  const blendOver = (fg, bg) => {
    const a = fg[3];
    if (a >= 0.999) return [fg[0], fg[1], fg[2], 1];
    if (a <= 0.001) return bg;
    const inv = 1 - a;
    return [
      fg[0] * a + bg[0] * inv,
      fg[1] * a + bg[1] * inv,
      fg[2] * a + bg[2] * inv,
      Math.min(1, a + bg[3] * inv)
    ];
  };

  const rootCanvasBase = () => {
    const rootStyle = document.documentElement ? getComputedStyle(document.documentElement) : null;
    const scheme = rootStyle && String(rootStyle.colorScheme || "").toLowerCase();
    return scheme && scheme.includes("dark") && !scheme.includes("light")
      ? [18, 18, 18, 1]
      : [255, 255, 255, 1];
  };

  const resolveBackdrop = (el) => {
    const chain = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const parsed = parseRgba(getComputedStyle(cur).backgroundColor);
      if (parsed && parsed[3] > 0.001) chain.push(parsed);
      cur = cur.parentElement;
    }
    let acc = rootCanvasBase();
    for (let i = chain.length - 1; i >= 0; i -= 1) {
      acc = blendOver(chain[i], acc);
    }
    return acc;
  };

  const wcagLuminance = (rgb) => {
    const ch = (v) => {
      const s = v / 255;
      return s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2]);
  };

  const wcagContrast = (fg, bg) => {
    const l1 = wcagLuminance(fg);
    const l2 = wcagLuminance(bg);
    return Number(((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)).toFixed(2));
  };

  const apcaLc = (txt, bg) => {
    const toY = (rgb) =>
      0.2126729 * Math.pow(rgb[0] / 255, 2.4) +
      0.7151522 * Math.pow(rgb[1] / 255, 2.4) +
      0.0721750 * Math.pow(rgb[2] / 255, 2.4);
    const clampBlk = (y) => (y >= 0.022 ? y : y + Math.pow(0.022 - y, 1.414));
    const yTxt = clampBlk(toY(txt));
    const yBg = clampBlk(toY(bg));
    if (Math.abs(yBg - yTxt) < 0.0005) return 0;
    if (yBg > yTxt) {
      const sapc = (Math.pow(yBg, 0.56) - Math.pow(yTxt, 0.57)) * 1.14;
      return Number((sapc < 0.1 ? 0 : (sapc - 0.027) * 100).toFixed(1));
    }
    const sapc = (Math.pow(yBg, 0.65) - Math.pow(yTxt, 0.62)) * 1.14;
    return Number((sapc > -0.1 ? 0 : (sapc + 0.027) * 100).toFixed(1));
  };

  const describeNode = (el) => {
    const tag = el.tagName ? el.tagName.toLowerCase() : "node";
    const role = el.getAttribute && el.getAttribute("role");
    return role ? `${tag}[role=${role}]` : tag;
  };

  const pick = (el) => {
    const style = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return {
      tag: el.tagName.toLowerCase(),
      role: el.getAttribute("role") || "",
      text: redact(el.innerText || el.textContent || el.getAttribute("aria-label") || ""),
      fontSize: style.fontSize,
      fontWeight: style.fontWeight,
      lineHeight: style.lineHeight,
      color: style.color,
      backgroundColor: style.backgroundColor,
      borderColor: style.borderColor,
      borderRadius: style.borderRadius,
      boxShadow: style.boxShadow === "none" ? "none" : "present",
      outline: style.outlineStyle === "none" ? "none" : `${style.outlineWidth} ${style.outlineStyle} ${style.outlineColor}`,
      padding: style.padding,
      rect: {
        x: Math.round(rect.x),
        y: Math.round(rect.y),
        width: Math.round(rect.width),
        height: Math.round(rect.height)
      }
    };
  };

  const accessibleName = (el) => {
    const aria = el.getAttribute("aria-label");
    if (aria && aria.trim()) return aria.trim();
    const labelledBy = el.getAttribute("aria-labelledby");
    if (labelledBy) {
      const joined = labelledBy
        .split(/\s+/)
        .map((id) => document.getElementById(id))
        .filter(Boolean)
        .map((node) => node.innerText || node.textContent || "")
        .join(" ")
        .trim();
      if (joined) return joined;
    }
    if (el.id && document.querySelector) {
      try {
        const esc = typeof CSS !== "undefined" && CSS.escape ? CSS.escape(el.id) : el.id.replace(/["\\]/g, "");
        const explicitLabel = document.querySelector(`label[for="${esc}"]`);
        if (explicitLabel && (explicitLabel.innerText || explicitLabel.textContent || "").trim()) {
          return (explicitLabel.innerText || explicitLabel.textContent || "").trim();
        }
      } catch (_err) {}
    }
    const wrappingLabel = el.closest && el.closest("label");
    if (wrappingLabel && (wrappingLabel.innerText || wrappingLabel.textContent || "").trim()) {
      return (wrappingLabel.innerText || wrappingLabel.textContent || "").trim();
    }
    const imgAlt = el.querySelector && el.querySelector("img[alt]");
    if (imgAlt && (imgAlt.getAttribute("alt") || "").trim()) {
      return imgAlt.getAttribute("alt").trim();
    }
    const svgTitle = el.querySelector && el.querySelector("svg title");
    if (svgTitle && (svgTitle.textContent || "").trim()) {
      return svgTitle.textContent.trim();
    }
    const text = (el.innerText || el.textContent || el.value || "").trim();
    if (text) return text;
    return (el.getAttribute("title") || el.getAttribute("placeholder") || "").trim();
  };

  const nodes = (selector, limit) => [...document.querySelectorAll(selector)].filter(visible).slice(0, limit).map(pick);
  const focusables = [...document.querySelectorAll("a,button,input,select,textarea,[tabindex]")].filter(visible);
  const interactiveSelector = "a[href],button,input:not([type='hidden']),select,textarea,[role='button'],[role='tab'],[role='menuitem'],[role='switch'],[role='checkbox']";
  const interactives = [...document.querySelectorAll(interactiveSelector)].filter(visible);

  const missingAccessibleNames = [];
  const undersizedTargets = [];
  let undersizedTarget24Count = 0;
  let undersizedTouchTarget44Count = 0;

  for (const el of interactives) {
    const style = getComputedStyle(el);
    const isDisabled = el.hasAttribute("disabled") || el.getAttribute("aria-disabled") === "true";
    if (!accessibleName(el)) {
      if (missingAccessibleNames.length < SAMPLE_LIMIT) {
        missingAccessibleNames.push({ control: describeNode(el), rect: pick(el).rect });
      }
    }
    const isInlineLink =
      el.tagName.toLowerCase() === "a" &&
      (style.display === "inline" || Boolean(el.closest && el.closest("p,li,blockquote,dd")));
    if (!isInlineLink && !isDisabled) {
      const rect = el.getBoundingClientRect();
      const w = Math.round(rect.width);
      const h = Math.round(rect.height);
      if (w < 24 || h < 24) {
        undersizedTarget24Count += 1;
        if (undersizedTargets.length < SAMPLE_LIMIT) {
          undersizedTargets.push({ control: describeNode(el), text: redact(accessibleName(el)), width: w, height: h, floor: 24 });
        }
      } else if (innerWidth <= 768 && (w < 44 || h < 44)) {
        undersizedTouchTarget44Count += 1;
        if (undersizedTargets.length < SAMPLE_LIMIT) {
          undersizedTargets.push({ control: describeNode(el), text: redact(accessibleName(el)), width: w, height: h, floor: 44 });
        }
      }
    }
  }
  const missingAccessibleNameCount = [...interactives].filter((el) => !accessibleName(el)).length;

  const textCandidates = [
    ...document.querySelectorAll("h1,h2,h3,h4,p,label,button,a,th,td,li,span,[role='heading'],[role='button'],[role='tab']")
  ].filter(visible).slice(0, 240);

  const contrastFailures = [];
  let contrastFailureCount = 0;
  let apcaLowContrastCount = 0;
  let worstContrastRatio = null;
  let worstApcaAbsLc = null;

  for (const el of textCandidates) {
    if (el.hasAttribute("disabled") || el.getAttribute("aria-disabled") === "true") continue;
    const directText = [...(el.childNodes || [])]
      .filter((n) => n.nodeType === 3)
      .map((n) => n.textContent || "")
      .join("")
      .trim();
    if (!directText) continue;
    const style = getComputedStyle(el);
    const fgRaw = parseRgba(style.color);
    if (!fgRaw || fgRaw[3] <= 0.05) continue;
    const bg = resolveBackdrop(el);
    const fg = blendOver(fgRaw, bg);
    const ratio = wcagContrast(fg, bg);
    const lc = apcaLc(fg, bg);
    const absLc = Number(Math.abs(lc).toFixed(1));
    const sizePx = parseFloat(style.fontSize || "16") || 16;
    const weight = parseInt(style.fontWeight || "400", 10) || 400;
    const isLarge = sizePx >= 24 || (sizePx >= 18.66 && weight >= 700);
    const minWcag = isLarge ? 3.0 : 4.5;
    const minApca = isLarge ? 45 : 60;

    if (worstContrastRatio === null || ratio < worstContrastRatio) worstContrastRatio = ratio;
    if (worstApcaAbsLc === null || absLc < worstApcaAbsLc) worstApcaAbsLc = absLc;
    if (absLc < minApca) apcaLowContrastCount += 1;
    if (ratio < minWcag) {
      contrastFailureCount += 1;
      if (contrastFailures.length < SAMPLE_LIMIT) {
        contrastFailures.push({
          node: describeNode(el),
          text: redact(directText),
          wcagRatio: ratio,
          requiredWcag: minWcag,
          apcaLc: lc,
          fontSize: style.fontSize
        });
      }
    }
  }

  const fixedOverlays = [...document.querySelectorAll("*")]
    .filter((el) => {
      if (!visible(el)) return false;
      const pos = getComputedStyle(el).position;
      return pos === "fixed" || pos === "sticky";
    })
    .slice(0, 32);

  const overlapRatio = (a, b) => {
    const ix = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
    const iy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
    const area = a.width * a.height;
    return area > 0 ? (ix * iy) / area : 0;
  };

  const occludedControls = [];
  let stickyOcclusionCount = 0;
  if (fixedOverlays.length > 0) {
    for (const el of interactives.slice(0, 120)) {
      const rect = el.getBoundingClientRect();
      if (rect.bottom <= 0 || rect.top >= innerHeight || rect.right <= 0 || rect.left >= innerWidth) continue;
      for (const overlay of fixedOverlays) {
        if (overlay === el || overlay.contains(el) || el.contains(overlay)) continue;
        const oRect = overlay.getBoundingClientRect();
        if (overlapRatio(rect, oRect) < 0.35) continue;
        let intercepted = true;
        if (typeof document.elementFromPoint === "function") {
          const cx = Math.min(innerWidth - 1, Math.max(0, rect.left + rect.width / 2));
          const cy = Math.min(innerHeight - 1, Math.max(0, rect.top + rect.height / 2));
          const hit = document.elementFromPoint(cx, cy);
          intercepted = Boolean(hit && hit !== el && !el.contains(hit) && overlay.contains(hit));
        }
        if (intercepted) {
          stickyOcclusionCount += 1;
          if (occludedControls.length < SAMPLE_LIMIT) {
            occludedControls.push({
              control: describeNode(el),
              text: redact(accessibleName(el)),
              overlay: describeNode(overlay)
            });
          }
          break;
        }
      }
    }
  }

  const clippedLabels = [];
  let unhandledTextClipCount = 0;
  const clipCandidates = [...document.querySelectorAll("button,a,label,th,td,h1,h2,h3,[role='button'],[role='tab']")]
    .filter(visible)
    .slice(0, 160);
  for (const el of clipCandidates) {
    const style = getComputedStyle(el);
    if (style.overflowX !== "hidden" && style.overflow !== "hidden") continue;
    if ((el.scrollWidth || 0) <= (el.clientWidth || 0) + 2) continue;
    if (el.getAttribute("title") || el.getAttribute("aria-label")) continue;
    unhandledTextClipCount += 1;
    if (clippedLabels.length < SAMPLE_LIMIT) {
      clippedLabels.push({
        node: describeNode(el),
        text: redact(el.innerText || el.textContent || ""),
        clientWidth: el.clientWidth,
        scrollWidth: el.scrollWidth
      });
    }
  }

  const perfEntries = (type) => (typeof performance !== "undefined" && typeof performance.getEntriesByType === "function")
    ? performance.getEntriesByType(type)
    : [];
  const shiftEntries = perfEntries("layout-shift").filter((e) => !e.hadRecentInput);
  const clsScore = Number(shiftEntries.reduce((sum, e) => sum + (e.value || 0), 0).toFixed(4));
  const fontResources = perfEntries("resource").filter(
    (r) => /\.(?:woff2?|ttf|otf)(?:[?#]|$)/i.test(r.name || "") || r.initiatorType === "font"
  );
  const fontTransferBytes = fontResources.reduce((sum, r) => sum + (r.transferSize || r.encodedBodySize || 0), 0);
  const unsizedImageCount = [...document.querySelectorAll("img")].filter(
    (img) => visible(img) && !(img.hasAttribute("width") && img.hasAttribute("height"))
  ).length;
  const clickableDivCount = [...document.querySelectorAll("div,span")].filter(
    (el) => visible(el) && !el.getAttribute("role") && !el.hasAttribute("tabindex") && getComputedStyle(el).cursor === "pointer"
  ).length;

  return {
    schema: "design-craft.browser-evidence.v1",
    source: {
      url: location.href,
      title: document.title,
      collectedAt: new Date().toISOString()
    },
    viewport: {
      innerWidth,
      innerHeight,
      devicePixelRatio,
      scrollX,
      scrollY,
      scrollWidth: document.documentElement.scrollWidth,
      scrollHeight: document.documentElement.scrollHeight,
      horizontalOverflow: document.documentElement.scrollWidth > innerWidth + 1
    },
    body: pick(document.body),
    headings: nodes("h1,h2,h3,[role='heading']", 8),
    controls: nodes("button,a,[role='button'],input,select,textarea", 12),
    surfaces: nodes("main,section,article,.card,[class*='card'],[class*='panel'],[class*='surface'],[class*='tile']", 12),
    stateSample: {
      activeElement: pick(document.activeElement || document.body),
      focusableCount: focusables.length
    },
    metrics: {
      headingCount: document.querySelectorAll("h1,h2,h3,[role='heading']").length,
      controlCount: focusables.length,
      surfaceCount: document.querySelectorAll("main,section,article,.card,[class*='card'],[class*='panel'],[class*='surface'],[class*='tile']").length,
      clsScore,
      clsEntryCount: shiftEntries.length,
      fontResourceCount: fontResources.length,
      fontTransferBytes,
      unsizedImageCount,
      clickableDivCount,
      contrastFailureCount,
      apcaLowContrastCount,
      worstContrastRatio,
      worstApcaAbsLc,
      undersizedTarget24Count,
      undersizedTouchTarget44Count,
      missingAccessibleNameCount,
      stickyOcclusionCount,
      unhandledTextClipCount
    },
    audits: {
      contrastFailures,
      undersizedTargets,
      missingAccessibleNames,
      occludedControls,
      clippedLabels
    },
    limits: {
      textMaxChars: MAX_TEXT,
      screenshotsIncluded: false,
      secretsRedacted: true
    }
  };
})();"""


SECRET_PATTERNS = [
    re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I),
    re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+", re.I),
    re.compile(r"\b(?:sk|pk|ak|api|token|secret|key)[-_]?[A-Za-z0-9]{12,}\b", re.I),
]
SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")
ALLOWED_EVIDENCE_SCHEMAS = {
    "design-craft.browser-evidence.v1",
}
REQUIRED_EVIDENCE_KEYS = (
    "source",
    "viewport",
    "body",
    "headings",
    "controls",
    "surfaces",
    "stateSample",
    "metrics",
    "limits",
)
AUDIT_LIST_KEYS = (
    "contrastFailures",
    "undersizedTargets",
    "missingAccessibleNames",
    "occludedControls",
    "clippedLabels",
)
RUNTIME_DEFECT_COUNTERS = (
    "contrastFailureCount",
    "missingAccessibleNameCount",
    "stickyOcclusionCount",
    "undersizedTarget24Count",
)


def parse_level(value: str | None) -> int:
    if not value or not re.fullmatch(r"L[0-4]", value):
        return -1
    return int(value[1])


def walk_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        result: list[str] = []
        for item in value:
            result.extend(walk_strings(item))
        return result
    if isinstance(value, dict):
        result = []
        for item in value.values():
            result.extend(walk_strings(item))
        return result
    return []


def valid_dimension_pair(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(item, int) and item > 0 for item in value)
    )


def valid_score_range(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(item, int) for item in value)
        and value[0] <= value[1]
    )


def valid_sha256(value: Any) -> bool:
    return isinstance(value, str) and bool(SHA256_PATTERN.fullmatch(value))


def _validate_audits_block(path: Path, payload: dict[str, Any]) -> list[str]:
    audits = payload.get("audits")
    if audits is None:
        return []
    if not isinstance(audits, dict):
        return [f"{path}: audits must be an object when present"]
    errors: list[str] = []
    for key in AUDIT_LIST_KEYS:
        if key in audits and not isinstance(audits[key], list):
            errors.append(f"{path}: audits.{key} must be a list")
    return errors


def validate_evidence_json(path: Path) -> list[str]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # pragma: no cover - validation path
        return [f"{path}: invalid JSON: {exc}"]

    errors: list[str] = []
    if payload.get("schema") not in ALLOWED_EVIDENCE_SCHEMAS:
        errors.append(
            f"{path}: schema must be one of {sorted(ALLOWED_EVIDENCE_SCHEMAS)}"
        )
    for key in REQUIRED_EVIDENCE_KEYS:
        if key not in payload:
            errors.append(f"{path}: missing {key}")
    viewport = payload.get("viewport", {})
    if not isinstance(viewport.get("innerWidth"), int) or not isinstance(viewport.get("innerHeight"), int):
        errors.append(f"{path}: viewport must include integer innerWidth and innerHeight")
    limits = payload.get("limits", {})
    if limits.get("secretsRedacted") is not True:
        errors.append(f"{path}: limits.secretsRedacted must be true")
    errors.extend(_validate_audits_block(path, payload))
    for text in walk_strings(payload):
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"{path}: possible unredacted secret or identifier: {text[:80]}")
                return errors
    return errors


def audit_physical_defects(path: Path) -> list[str]:
    """Fail closed when captured browser evidence contains blocking physical or a11y defects."""
    schema_errors = validate_evidence_json(path)
    if schema_errors:
        return schema_errors
    payload = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if payload.get("viewport", {}).get("horizontalOverflow") is True:
        errors.append(f"{path}: horizontal viewport overflow detected")
    metrics = payload.get("metrics", {})
    for counter in RUNTIME_DEFECT_COUNTERS:
        count = metrics.get(counter, 0)
        if isinstance(count, int) and count > 0:
            errors.append(f"{path}: runtime physical/a11y defect {counter}={count}")
    cls_score = metrics.get("clsScore", 0)
    if isinstance(cls_score, (int, float)) and cls_score > 0.1:
        errors.append(f"{path}: CLS exceeds 0.10 good threshold (clsScore={cls_score})")
    return errors


def _validate_l3_evidence(path: Path, case_id: str, entry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    viewports = entry.get("responsive_viewports")
    if not isinstance(viewports, list) or len(viewports) < 2:
        errors.append(f"{path}: {case_id} L3+ evidence must include at least two responsive_viewports")
    else:
        for viewport_index, viewport in enumerate(viewports):
            if not isinstance(viewport, dict):
                errors.append(f"{path}: {case_id} responsive_viewports[{viewport_index}] must be an object")
                continue
            css_size = viewport.get("css_size")
            dimensions = viewport.get("dimensions")
            if not isinstance(viewport.get("name"), str) or not viewport.get("name"):
                errors.append(f"{path}: {case_id} responsive_viewports[{viewport_index}].name is required")
            if not valid_dimension_pair(css_size):
                errors.append(f"{path}: {case_id} responsive_viewports[{viewport_index}].css_size must be two positive integers")
            if not valid_dimension_pair(dimensions):
                errors.append(f"{path}: {case_id} responsive_viewports[{viewport_index}].dimensions must be two positive integers")
            if "artifact_sha256" in viewport and not valid_sha256(viewport.get("artifact_sha256")):
                errors.append(f"{path}: {case_id} responsive_viewports[{viewport_index}].artifact_sha256 must be a lowercase 64-character SHA-256")
            if not isinstance(viewport.get("horizontal_overflow"), bool):
                errors.append(f"{path}: {case_id} responsive_viewports[{viewport_index}].horizontal_overflow must be boolean")
    if not isinstance(entry.get("state_checks"), dict) or not entry.get("state_checks"):
        errors.append(f"{path}: {case_id} L3+ evidence must include state_checks")
    return errors


def _validate_clip_artifacts(path: Path, case_id: str, entry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for artifact_index, artifact in enumerate(entry.get("selector_or_clip_artifacts", [])):
        if not isinstance(artifact, dict):
            errors.append(f"{path}: {case_id} selector_or_clip_artifacts[{artifact_index}] must be an object")
            continue
        if "artifact_sha256" in artifact and not valid_sha256(artifact.get("artifact_sha256")):
            errors.append(f"{path}: {case_id} selector_or_clip_artifacts[{artifact_index}].artifact_sha256 must be a lowercase 64-character SHA-256")
        if "dimensions" in artifact and not valid_dimension_pair(artifact.get("dimensions")):
            errors.append(f"{path}: {case_id} selector_or_clip_artifacts[{artifact_index}].dimensions must be two positive integers")
    return errors


def _validate_runtime_metrics_anti_inflation(
    path: Path, case_id: str, score: int, entry: dict[str, Any]
) -> list[str]:
    runtime_metrics = entry.get("runtime_metrics")
    if not isinstance(runtime_metrics, dict) or score <= 88:
        return []
    errors: list[str] = []
    for counter in RUNTIME_DEFECT_COUNTERS:
        count = runtime_metrics.get(counter, 0)
        if isinstance(count, int) and count > 0:
            errors.append(
                f"{path}: {case_id} scores above 88 despite unresolved {counter}={count}"
            )
    return errors


def _validate_score_entry(path: Path, payload: dict[str, Any], entry: dict[str, Any]) -> list[str]:
    case_id = entry.get("case_id") or payload.get("case_id") or path.parent.name
    level = entry.get("evidence_level") or payload.get("evidence_level")
    score = entry.get("expected_score")
    findings = " ".join(str(item).lower() for item in entry.get("required_findings", []))
    guards = " ".join(str(item).lower() for item in entry.get("false_positive_guards", []))
    evidence_text = f"{findings} {guards}"
    parsed_level = parse_level(level)

    if not isinstance(score, int):
        return []
    errors: list[str] = []
    if "acceptable_range" in entry and not valid_score_range(entry.get("acceptable_range")):
        errors.append(f"{path}: {case_id} acceptable_range must be two ascending integers")
    if "screenshot_sha256" in entry and not valid_sha256(entry.get("screenshot_sha256")):
        errors.append(f"{path}: {case_id} screenshot_sha256 must be a lowercase 64-character SHA-256")
    dimensions = entry.get("screenshot_dimensions")
    if dimensions is not None and not valid_dimension_pair(dimensions):
        errors.append(f"{path}: {case_id} screenshot_dimensions must be two positive integers")
    if score > 84 and ("card soup" in evidence_text or "flat hierarchy" in evidence_text):
        errors.append(f"{path}: {case_id} scores above 84 despite flat hierarchy/card-soup finding")
    if score > 88 and parsed_level <= 1:
        errors.append(f"{path}: {case_id} scores above 88 without L2+ evidence")
    if score > 92 and parsed_level < 3:
        errors.append(f"{path}: {case_id} scores above 92 without L3+ responsive/state evidence")
    if score > 95 and parsed_level < 4:
        errors.append(f"{path}: {case_id} scores above 95 without L4 before/after evidence")
    if parsed_level < 3 and re.search(r"\b(mobile|responsive|hover|focus|loading|empty|error|keyboard)\b verified", evidence_text):
        errors.append(f"{path}: {case_id} claims state/responsive verification below L3")
    if parsed_level >= 3:
        errors.extend(_validate_l3_evidence(path, case_id, entry))
    errors.extend(_validate_runtime_metrics_anti_inflation(path, case_id, score, entry))
    errors.extend(_validate_clip_artifacts(path, case_id, entry))
    return errors


def validate_score_json(path: Path) -> list[str]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{path}: invalid JSON: {exc}"]

    errors: list[str] = []
    entries = payload.get("cases") if isinstance(payload.get("cases"), list) else [payload]
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"{path}: case at index {index} must be an object")
            continue
        errors.extend(_validate_score_entry(path, payload, entry))
    return errors


def _run_self_checks() -> list[str]:
    errors: list[str] = []
    if "design-craft.browser-evidence.v1" not in EVIDENCE_JS:
        errors.append("evidence JS must include schema marker")
    if "[email]" not in EVIDENCE_JS or "[secret]" not in EVIDENCE_JS:
        errors.append("evidence JS must include redaction markers")
    required_markers = (
        "clsScore",
        "fontTransferBytes",
        "unsizedImageCount",
        "clickableDivCount",
        "contrastFailureCount",
        "apcaLowContrastCount",
        "undersizedTarget24Count",
        "undersizedTouchTarget44Count",
        "missingAccessibleNameCount",
        "stickyOcclusionCount",
        "unhandledTextClipCount",
    )
    for marker in required_markers:
        if marker not in EVIDENCE_JS:
            errors.append(f"evidence JS must sample {marker}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Product UI browser evidence helper.")
    parser.add_argument("--print-js", action="store_true", help="Print the browser67/TMWD browser_execute_js snippet.")
    parser.add_argument("--check", action="store_true", help="Run built-in helper checks.")
    parser.add_argument("--validate-evidence-json", action="append", default=[], help="Validate a captured DOM/style evidence JSON file.")
    parser.add_argument("--audit-physical-defects", action="append", default=[], help="Fail when captured browser evidence contains physical, contrast, target-size, or a11y defects.")
    parser.add_argument("--validate-score-json", action="append", default=[], help="Validate product UI taste score anti-inflation rules.")
    args = parser.parse_args()

    if args.print_js:
        print(EVIDENCE_JS)

    errors: list[str] = []
    if args.check:
        errors.extend(_run_self_checks())
    for item in args.validate_evidence_json:
        errors.extend(validate_evidence_json(Path(item)))
    for item in args.audit_physical_defects:
        errors.extend(audit_physical_defects(Path(item)))
    for item in args.validate_score_json:
        errors.extend(validate_score_json(Path(item)))

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

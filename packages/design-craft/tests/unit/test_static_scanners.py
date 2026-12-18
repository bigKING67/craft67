"""Positive and negative (red-test) coverage for design-craft static scanners and browser evidence."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.design_craft.repo import REPO_ROOT


SCRIPTS_DIR = REPO_ROOT / "skills/design-craft/scripts"


def _run_json(script_name: str, target: Path) -> dict:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script_name), "--target", str(target), "--json"],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


class StaticScannersTests(unittest.TestCase):
    def test_focus_audit_catches_clickable_non_interactive_positive_tabindex_and_unlabeled_icon_button(self) -> None:
        bad_tsx = """
export function BrokenToolbar({ onOpen, onClose }: { onOpen: () => void; onClose: () => void }) {
  return (
    <div className="focus-visible:ring-2">
      <div onClick={() => onOpen()}>Open settings</div>
      <span tabIndex={3} className="item">Jump</span>
      <button onClick={onClose}><CloseIcon /></button>
    </div>
  );
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-focus-bad-") as raw:
            root = Path(raw)
            (root / "BrokenToolbar.tsx").write_text(bad_tsx, encoding="utf-8")
            payload = _run_json("design_craft_focus_audit.py", root)
            rules = {item["rule"] for item in payload["findings"]}
            self.assertIn("clickable-non-interactive", rules)
            self.assertIn("positive-tabindex", rules)
            self.assertIn("icon-button-missing-label", rules)

    def test_focus_audit_passes_clean_semantic_controls(self) -> None:
        good_tsx = """
export function CleanToolbar({ onOpen, onClose }: { onOpen: () => void; onClose: () => void }) {
  return (
    <div className="focus-visible:ring-2">
      <button type="button" onClick={() => onOpen()}>Open settings</button>
      <div role="button" tabIndex={0} onClick={onOpen} onKeyDown={onOpen}>Custom control</div>
      <button type="button" aria-label="Close panel" onClick={onClose}><CloseIcon /></button>
      <button type="button" onClick={onClose}><CloseIcon /><span className="sr-only">Close</span></button>
      <button type="button" onClick={onClose}><CloseIcon /> Dismiss</button>
    </div>
  );
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-focus-good-") as raw:
            root = Path(raw)
            (root / "CleanToolbar.tsx").write_text(good_tsx, encoding="utf-8")
            payload = _run_json("design_craft_focus_audit.py", root)
            rules = {item["rule"] for item in payload["findings"]}
            self.assertNotIn("clickable-non-interactive", rules)
            self.assertNotIn("positive-tabindex", rules)
            self.assertNotIn("icon-button-missing-label", rules)

    def test_css_smell_scan_catches_unsized_images_and_boolean_state_clusters(self) -> None:
        bad_tsx = """
import { useState } from "react";

export function DashboardPanel() {
  const [isLoading, setIsLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [hasError, setHasError] = useState<boolean>(false);
  const [isEditing, setIsEditing] = useState(true);
  return (
    <section>
      <img src="/banner.png" className="w-full rounded-lg" alt="Banner" />
    </section>
  );
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-css-bad-") as raw:
            root = Path(raw)
            (root / "DashboardPanel.tsx").write_text(bad_tsx, encoding="utf-8")
            payload = _run_json("design_craft_css_smell_scan.py", root)
            rules = {item["rule"] for item in payload["findings"]}
            self.assertIn("img-missing-dimensions", rules)
            self.assertIn("implicit-boolean-state-cluster", rules)

    def test_css_smell_scan_passes_reserved_images_and_explicit_state_machine(self) -> None:
        good_tsx = """
import { useState } from "react";

type Mode = "idle" | "loading" | "editing" | "error";

export function CleanPanel() {
  const [mode, setMode] = useState<Mode>("idle");
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  return (
    <section>
      <img src="/hero.png" width={800} height={450} alt="Hero" />
      <img src="/thumb.png" className="w-full aspect-video object-cover" alt="Thumb" />
      <img src="/avatar.png" className="w-10 h-10 rounded-full" alt="Avatar" />
      <img src="/badge.png" className="size-6" alt="Badge" />
    </section>
  );
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-css-good-") as raw:
            root = Path(raw)
            (root / "CleanPanel.tsx").write_text(good_tsx, encoding="utf-8")
            payload = _run_json("design_craft_css_smell_scan.py", root)
            rules = {item["rule"] for item in payload["findings"]}
            self.assertNotIn("img-missing-dimensions", rules)
            self.assertNotIn("implicit-boolean-state-cluster", rules)

    def test_static_review_aggregates_and_interprets_new_signals(self) -> None:
        bad_tsx = """
import { useState } from "react";

export function MixedSmells() {
  const [a] = useState(false);
  const [b] = useState(false);
  const [c] = useState(false);
  const [d] = useState(false);
  return (
    <div onClick={() => console.log(a, b, c, d)}>
      <img src="/x.png" alt="x" />
    </div>
  );
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-static-review-") as raw:
            root = Path(raw)
            (root / "MixedSmells.tsx").write_text(bad_tsx, encoding="utf-8")
            payload = _run_json("design_craft_static_review.py", root)
            joined = " ".join(payload["design_interpretation"]).lower()
            self.assertIn("keyboard/accessibility risk", joined)
            self.assertIn("layout stability risk", joined)
            self.assertIn("state architecture risk", joined)

    def test_css_smell_scan_allows_max_width_and_catches_missing_reduced_motion(self) -> None:
        bad_css = """
.shell { width: 100%; max-width: 960px; }
.panel { min-width: 720px; transition: opacity 150ms ease-out; }
"""
        good_css = """
.shell { width: 100%; max-width: 960px; transition: opacity 150ms ease-out; }
@media (prefers-reduced-motion: reduce) {
  .shell { transition: none; }
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-css-motion-") as raw:
            root = Path(raw)
            (root / "bad.css").write_text(bad_css, encoding="utf-8")
            bad_rules = {item["rule"] for item in _run_json("design_craft_css_smell_scan.py", root / "bad.css")["findings"]}
            self.assertIn("fixed-responsive-width", bad_rules)
            self.assertIn("motion-without-reduced-motion", bad_rules)

            (root / "good.css").write_text(good_css, encoding="utf-8")
            good_rules = {item["rule"] for item in _run_json("design_craft_css_smell_scan.py", root / "good.css")["findings"]}
            self.assertNotIn("fixed-responsive-width", good_rules)
            self.assertNotIn("motion-without-reduced-motion", good_rules)

    def test_browser_evidence_js_samples_cls_fonts_and_semantics_with_valid_syntax(self) -> None:
        check = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "design_craft_browser_evidence.py"), "--check", "--print-js"],
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            check=True,
        )
        js = check.stdout
        for field in (
            "clsScore",
            "clsEntryCount",
            "fontResourceCount",
            "fontTransferBytes",
            "unsizedImageCount",
            "clickableDivCount",
        ):
            self.assertIn(field, js)

        node = shutil.which("node")
        if node:
            syntax = subprocess.run(
                [node, "-e", "new Function(process.argv[1]);", js],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(syntax.returncode, 0, syntax.stderr)

    def test_html_vue_svelte_astro_files_are_scanned_for_markup_and_style_smells(self) -> None:
        html_doc = """<!doctype html>
<html>
<head>
  <style>
    .hero { transition: opacity 200ms ease-out; }
    .headline { background: linear-gradient(90deg, #111, #555); -webkit-background-clip: text; }
  </style>
</head>
<body>
  <div onclick="openModal()">Open</div>
  <img src="/hero.jpg" alt="Hero">
</body>
</html>
"""
        vue_sfc = """<template>
  <div>
    <span @click="toggleMenu">Menu</span>
    <button @click="close"><CloseIcon /></button>
  </div>
</template>
<style scoped>
.drawer { min-width: 640px; transition: transform 180ms ease-out; }
</style>
"""
        svelte_sfc = """<script>
  let open = false;
</script>
<div on:click={() => { open = true; }}>Expand</div>
<img src="/card.png" alt="Card" />
"""
        astro_file = """---
const title = "Ops";
---
<section class="bg-gradient-to-r from-purple-600 to-indigo-600 bg-clip-text text-transparent">
  <h1>{title}</h1>
</section>
"""
        with tempfile.TemporaryDirectory(prefix="dc-multi-framework-") as raw:
            root = Path(raw)
            (root / "index.html").write_text(html_doc, encoding="utf-8")
            (root / "Drawer.vue").write_text(vue_sfc, encoding="utf-8")
            (root / "Card.svelte").write_text(svelte_sfc, encoding="utf-8")
            (root / "Hero.astro").write_text(astro_file, encoding="utf-8")

            focus_payload = _run_json("design_craft_focus_audit.py", root)
            focus_paths = {(item["path"], item["rule"]) for item in focus_payload["findings"]}
            self.assertIn(("index.html", "clickable-non-interactive"), focus_paths)
            self.assertIn(("Drawer.vue", "clickable-non-interactive"), focus_paths)
            self.assertIn(("Drawer.vue", "icon-button-missing-label"), focus_paths)
            self.assertIn(("Card.svelte", "clickable-non-interactive"), focus_paths)

            css_payload = _run_json("design_craft_css_smell_scan.py", root)
            css_paths = {(item["path"], item["rule"]) for item in css_payload["findings"]}
            self.assertIn(("index.html", "img-missing-dimensions"), css_paths)
            self.assertIn(("index.html", "motion-without-reduced-motion"), css_paths)
            self.assertIn(("Drawer.vue", "fixed-responsive-width"), css_paths)
            self.assertIn(("Drawer.vue", "motion-without-reduced-motion"), css_paths)
            self.assertIn(("Card.svelte", "img-missing-dimensions"), css_paths)

            review_payload = _run_json("design_craft_static_review.py", root)
            self.assertGreaterEqual(review_payload["summary"]["structural_antipatterns"], 2)

    def test_token_definitions_and_tailwind_v4_theme_do_not_self_flag(self) -> None:
        tokens_css = """
@theme {
  --color-canvas: oklch(0.99 0.004 95);
  --color-ink: oklch(0.18 0.01 255);
  --color-brand: #0055ff;
  --color-danger: #d92d20;
  --color-success: #067647;
  --color-warning: #b54708;
  --color-surface-1: #ffffff;
  --color-surface-2: #f8fafc;
  --color-border: #e2e8f0;
  --color-muted: #64748b;
}
"""
        bypass_css = """
:root {
  --surface-card: #ffffff;
}
.card {
  background: #101828;
  color: oklch(0.96 0.01 250);
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-tokens-") as raw:
            root = Path(raw)
            (root / "tokens.css").write_text(tokens_css, encoding="utf-8")
            (root / "global.css").write_text(tokens_css, encoding="utf-8")
            self.assertEqual(_run_json("design_craft_token_audit.py", root / "tokens.css")["findings"], [])
            self.assertEqual(_run_json("design_craft_token_audit.py", root / "global.css")["findings"], [])
            css_rules = {
                item["rule"]
                for item in _run_json("design_craft_css_smell_scan.py", root / "global.css")["findings"]
            }
            self.assertNotIn("hardcoded-color", css_rules)
            self.assertNotIn("hardcoded-color-cluster", css_rules)

            (root / "bypass.css").write_text(bypass_css, encoding="utf-8")
            bypass_findings = _run_json("design_craft_token_audit.py", root / "bypass.css")["findings"]
            bypass_lines = {item["line"] for item in bypass_findings if item["rule"] == "literal-color-with-token-system"}
            self.assertNotIn(3, bypass_lines)
            self.assertEqual(bypass_lines, {6, 7})

    def test_focus_audit_handles_nested_jsx_braces_modal_wrappers_and_project_focus_contract(self) -> None:
        globals_css = """
button:focus-visible, a:focus-visible, input:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
"""
        consumer_page = """
export function SettingsPage({ onSave, onOpen }: { onSave: () => void; onOpen: () => void }) {
  return (
    <div role="dialog" onClick={(e) => e.stopPropagation()}>
      <button type="button" className="hover:bg-slate-100" onClick={onSave}>Save</button>
      <div onClick={() => { if (true) { onOpen(); } }}>Nested brace action</div>
    </div>
  );
}
"""
        with tempfile.TemporaryDirectory(prefix="dc-focus-project-") as raw:
            root = Path(raw)
            (root / "globals.css").write_text(globals_css, encoding="utf-8")
            (root / "SettingsPage.tsx").write_text(consumer_page, encoding="utf-8")
            payload = _run_json("design_craft_focus_audit.py", root)
            findings = [(item["path"], item["rule"], item["line"]) for item in payload["findings"]]
            rules = {item["rule"] for item in payload["findings"]}
            self.assertNotIn("interactive-without-focus-style", rules)
            self.assertNotIn("hover-without-focus-peer", rules)
            self.assertEqual(findings, [("SettingsPage.tsx", "clickable-non-interactive", 6)])

    def test_detect_wrapper_has_portable_structural_engine_without_duplicate_or_text_transform_noise(self) -> None:
        sample_css = """
.kicker { text-transform: uppercase; letter-spacing: 0.06em; }
.panel { transition: all 200ms ease; }
@media (prefers-reduced-motion: reduce) { .panel { transition: none; } }
"""
        with tempfile.TemporaryDirectory(prefix="dc-detect-portable-") as raw:
            root = Path(raw)
            (root / "DESIGN.md").write_text("# Design\n", encoding="utf-8")
            (root / "styles.css").write_text(sample_css, encoding="utf-8")
            result = subprocess.run(
                ["bash", str(SCRIPTS_DIR / "design_craft_detect.sh"), "--target", str(root), "--full-json"],
                env={
                    **os.environ,
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "DESIGN_CRAFT_SOURCE_ROOT": str(root / "no-source"),
                    "DESIGN_CRAFT_IMPECCABLE_DETECTOR": str(root / "missing-detect.mjs"),
                },
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["local_structural_engine"],
                {"status": "available", "engine": "portable_structural_v1"},
            )
            rules = [item["rule"] for item in payload["design_craft_signal_findings"]]
            self.assertEqual(rules.count("transition-all"), 1)
            self.assertNotIn("motion-transition-all", rules)
            self.assertNotIn("motion-reduced-motion-review", rules)
            self.assertNotIn("motion-without-reduced-motion", rules)

    def test_browser_evidence_executes_contrast_apca_geometry_occlusion_clipping_and_score_guards(self) -> None:
        check = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS_DIR / "design_craft_browser_evidence.py"), "--check", "--print-js"],
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            check=True,
        )
        js = check.stdout
        node = shutil.which("node")
        self.assertIsNotNone(node, "node runtime required for browser evidence JS test")

        harness = r"""
const bodyRect = { x: 0, y: 0, left: 0, top: 0, right: 390, bottom: 844, width: 390, height: 844 };
function makeNode({ tag, text = "", attrs = {}, style = {}, rect = bodyRect, parent = null, clientWidth = 100, scrollWidth = 100 }) {
  const node = {
    nodeType: 1,
    tagName: tag.toUpperCase(),
    innerText: text,
    textContent: text,
    parentElement: parent,
    clientWidth,
    scrollWidth,
    _attrs: attrs,
    _style: {
      visibility: "visible",
      display: "block",
      opacity: "1",
      fontSize: "14px",
      fontWeight: "400",
      lineHeight: "20px",
      color: "rgb(17, 24, 39)",
      backgroundColor: "rgba(0, 0, 0, 0)",
      borderColor: "rgb(229, 231, 235)",
      borderRadius: "6px",
      boxShadow: "none",
      outlineStyle: "none",
      outlineWidth: "0px",
      outlineColor: "rgb(0, 0, 0)",
      padding: "4px",
      position: "static",
      overflow: "visible",
      overflowX: "visible",
      cursor: "default",
      ...style,
    },
    childNodes: text ? [{ nodeType: 3, textContent: text }] : [],
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this._attrs, k) ? this._attrs[k] : null; },
    hasAttribute(k) { return Object.prototype.hasOwnProperty.call(this._attrs, k); },
    getBoundingClientRect() { return rect; },
    contains(other) { return other === this; },
    closest() { return null; },
    querySelector() { return null; },
  };
  return node;
}

const docEl = makeNode({ tag: "html", style: { backgroundColor: "rgb(255, 255, 255)", colorScheme: "light" } });
docEl.scrollWidth = 390;
docEl.scrollHeight = 844;
const body = makeNode({ tag: "body", parent: docEl, style: { backgroundColor: "rgb(248, 250, 252)" } });
const lowContrast = makeNode({
  tag: "p",
  text: "Muted low-contrast hint",
  parent: body,
  style: { color: "rgba(180, 188, 198, 0.75)", fontSize: "13px" },
  rect: { x: 16, y: 40, left: 16, top: 40, right: 260, bottom: 60, width: 244, height: 20 },
});
const tinyUnlabeledBtn = makeNode({
  tag: "button",
  text: "",
  parent: body,
  rect: { x: 16, y: 80, left: 16, top: 80, right: 34, bottom: 98, width: 18, height: 18 },
});
const clippedOccludedBtn = makeNode({
  tag: "button",
  text: "Deploy production cluster now",
  parent: body,
  style: { overflow: "hidden", color: "rgb(255, 255, 255)", backgroundColor: "rgb(15, 23, 42)" },
  rect: { x: 20, y: 780, left: 20, top: 780, right: 140, bottom: 824, width: 120, height: 44 },
  clientWidth: 120,
  scrollWidth: 210,
});
const stickyFooter = makeNode({
  tag: "div",
  parent: body,
  style: { position: "fixed", backgroundColor: "rgb(255, 255, 255)" },
  rect: { x: 0, y: 770, left: 0, top: 770, right: 390, bottom: 844, width: 390, height: 74 },
});
const allNodes = [docEl, body, lowContrast, tinyUnlabeledBtn, clippedOccludedBtn, stickyFooter];

globalThis.location = { href: "http://127.0.0.1:4173/workbench" };
globalThis.innerWidth = 390;
globalThis.innerHeight = 844;
globalThis.devicePixelRatio = 2;
globalThis.scrollX = 0;
globalThis.scrollY = 0;
globalThis.getComputedStyle = (el) => el._style;
globalThis.performance = { getEntriesByType: () => [] };
globalThis.document = {
  title: "Workbench",
  documentElement: docEl,
  body,
  activeElement: clippedOccludedBtn,
  getElementById: () => null,
  elementFromPoint: (_x, y) => (y >= 770 ? stickyFooter : body),
  querySelector: () => null,
  querySelectorAll(sel) {
    const parts = sel.split(",").map((s) => s.trim().toLowerCase());
    return allNodes.filter((n) => {
      const t = n.tagName.toLowerCase();
      if (parts.includes("*")) return true;
      if (parts.includes(t)) return true;
      if (t === "button" && parts.some((p) => p.startsWith("button"))) return true;
      return false;
    });
  },
};

const fn = new Function(process.argv[1]);
process.stdout.write(JSON.stringify(fn()));
"""
        executed = subprocess.run(
            [node, "-e", harness, js],
            capture_output=True,
            text=True,
            check=True,
        )
        evidence = json.loads(executed.stdout)
        metrics = evidence["metrics"]
        self.assertEqual(metrics["contrastFailureCount"], 1)
        self.assertGreaterEqual(metrics["apcaLowContrastCount"], 1)
        self.assertEqual(metrics["undersizedTarget24Count"], 1)
        self.assertEqual(metrics["missingAccessibleNameCount"], 1)
        self.assertEqual(metrics["stickyOcclusionCount"], 1)
        self.assertEqual(metrics["unhandledTextClipCount"], 1)

        with tempfile.TemporaryDirectory(prefix="dc-browser-ev-") as raw:
            ev_path = Path(raw) / "evidence.json"
            ev_path.write_text(json.dumps(evidence), encoding="utf-8")
            valid_schema = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "design_craft_browser_evidence.py"),
                    "--validate-evidence-json",
                    str(ev_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(valid_schema.returncode, 0, valid_schema.stderr)

            defect_gate = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "design_craft_browser_evidence.py"),
                    "--audit-physical-defects",
                    str(ev_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(defect_gate.returncode, 0)
            self.assertIn("contrastFailureCount=1", defect_gate.stderr)

            inflated_score = Path(raw) / "inflated-score.json"
            inflated_score.write_text(
                json.dumps(
                    {
                        "case_id": "inflated-l2",
                        "evidence_level": "L2",
                        "expected_score": 91,
                        "runtime_metrics": metrics,
                    }
                ),
                encoding="utf-8",
            )
            score_gate = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "design_craft_browser_evidence.py"),
                    "--validate-score-json",
                    str(inflated_score),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(score_gate.returncode, 0)
            self.assertIn("scores above 88 despite unresolved contrastFailureCount=1", score_gate.stderr)

        legacy_l3 = REPO_ROOT / "evals/product-ui-taste/groland-content-assets-l3/dom-evidence.desktop.json"
        legacy_valid = subprocess.run(
            [
                sys.executable,
                "-B",
                str(SCRIPTS_DIR / "design_craft_browser_evidence.py"),
                "--validate-evidence-json",
                str(legacy_l3),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(legacy_valid.returncode, 0, legacy_valid.stderr)


if __name__ == "__main__":
    unittest.main()

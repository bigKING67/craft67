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


if __name__ == "__main__":
    unittest.main()

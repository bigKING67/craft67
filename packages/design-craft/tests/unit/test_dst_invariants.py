from __future__ import annotations

import hashlib
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path, PurePosixPath

from tools.design_craft.repo import REPO_ROOT

_LIB_DIR = REPO_ROOT / "skills/design-craft/lib"
if str(_LIB_DIR) not in sys.path:
    sys.path.insert(0, str(_LIB_DIR))

from design_craft.authority import (
    ProjectMetadataError,
    _pattern_matches,
    read_owned_text,
    resolve_project_authority,
    workspace_owns,
)
from design_craft.peekpaper import (
    IssueSource,
    MAX_POSTS_PER_ISSUE,
    PeekpaperError,
    normalize_issue,
)
from design_craft.sealed_rendition import (
    SealedRenditionError,
    _safe_relative,
    _snapshot_sealed_authority,
)
from tools.design_craft.evaluation.evidence_graph import (
    GRAPH_RELATIVE_PATH,
    GRAPH_SCHEMA,
    EvidenceGraphError,
    domain_fingerprint,
    graph_errors,
    load_graph,
    project_skill_domain,
)
from tools.design_craft.release.integrity import publish_asset_set
from tools.design_craft.routing.path_policy import (
    normalize_manifest_path,
    validate_manifest_source_path,
)

SEED_COUNT = 100


class DesignCraftDSTInvariantsTests(unittest.TestCase):
    def test_dst_100_seeds_authority_workspace_dot_dirs_and_exclusions(self) -> None:
        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xDC0100 + seed)
            with tempfile.TemporaryDirectory(prefix=f"dc-auth-{seed}-") as raw:
                root = Path(raw).resolve()
                dot_dir = rng.choice([".packages", ".internal", ".storybook"])
                plain_dir = dot_dir.lstrip(".")
                pkg = f"pkg-{seed}"

                # Counterexample invariant: dot-directory patterns must NOT strip leading '.'.
                self.assertTrue(
                    _pattern_matches(PurePosixPath(f"{dot_dir}/{pkg}"), f"{dot_dir}/*"),
                    f"seed={seed}: dot-dir pattern must match its own dot-directory",
                )
                self.assertFalse(
                    _pattern_matches(PurePosixPath(f"{plain_dir}/{pkg}"), f"{dot_dir}/*"),
                    f"seed={seed}: dot-dir pattern must never silently match non-dot directory",
                )
                self.assertTrue(
                    _pattern_matches(PurePosixPath(f"{dot_dir}/{pkg}"), f"./{dot_dir}/*"),
                    f"seed={seed}: leading './' before dot-dir must still preserve dot-dir",
                )

                excluded_name = f"legacy-{seed}"
                manifest = {
                    "name": "dst-root",
                    "private": True,
                    "workspaces": [
                        f"{dot_dir}/*",
                        "apps/*",
                        f"!apps/{excluded_name}",
                    ],
                }
                (root / "package.json").write_text(json.dumps(manifest), encoding="utf-8")

                included_dot = root / dot_dir / pkg
                included_dot.mkdir(parents=True)
                non_dot = root / plain_dir / pkg
                non_dot.mkdir(parents=True)
                included_app = root / "apps" / f"web-{seed}"
                included_app.mkdir(parents=True)
                excluded_app = root / "apps" / excluded_name
                excluded_app.mkdir(parents=True)

                self.assertTrue(workspace_owns(root, included_dot))
                self.assertFalse(workspace_owns(root, non_dot))
                self.assertTrue(workspace_owns(root, included_app))
                self.assertFalse(workspace_owns(root, excluded_app))

                # Symlink inside root pointing outside must fail read_owned_text.
                outside = root.parent / f"outside-{seed}.txt"
                outside.write_text("secret", encoding="utf-8")
                try:
                    escape = root / "escape.json"
                    escape.symlink_to(outside)
                    with self.assertRaises(ProjectMetadataError):
                        read_owned_text(escape, root, label="escape")
                finally:
                    outside.unlink(missing_ok=True)

    def test_dst_100_seeds_path_policy_and_sealed_relative_paths(self) -> None:
        adversarial = (
            ".",
            "./.",
            "..",
            "../secret",
            "a/../b",
            "a/./b",
            "./a/b",
            "a//b",
            "a/b/",
            "/abs/path",
            "a\\b",
            "a\x00b",
            "",
        )
        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xDC0200 + seed)
            depth = rng.randint(1, 4)
            parts = [f"seg-{seed}-{i}" for i in range(depth)]
            good = "/".join(parts) + ".json"

            self.assertEqual(normalize_manifest_path(good), good)
            self.assertEqual(_safe_relative(good, label="dst").as_posix(), good)

            bad = rng.choice(adversarial)
            with self.assertRaises(ValueError, msg=f"seed={seed}: {bad!r} must fail path_policy"):
                normalize_manifest_path(bad)
            with self.assertRaises(
                SealedRenditionError, msg=f"seed={seed}: {bad!r} must fail _safe_relative"
            ):
                _safe_relative(bad, label="dst")

        # Symlink component inside source root must be rejected by validate_manifest_source_path.
        with tempfile.TemporaryDirectory(prefix="dc-path-sym-") as raw:
            root = Path(raw).resolve()
            real_file = root / "real.txt"
            real_file.write_text("ok", encoding="utf-8")
            link = root / "link.txt"
            link.symlink_to(real_file)
            with self.assertRaisesRegex(ValueError, "must not use symlinks"):
                validate_manifest_source_path(root, "link.txt")

    def test_dst_100_seeds_evidence_graph_dag_cycles_and_tamper_sensitivity(self) -> None:
        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xDC0300 + seed)
            with tempfile.TemporaryDirectory(prefix=f"dc-ev-{seed}-") as raw:
                root = Path(raw).resolve()
                skill_root = root / "skills/design-craft"
                skill_root.mkdir(parents=True)
                (skill_root / "SKILL.md").write_text(f"# Skill {seed}\n", encoding="utf-8")
                files = [f"skills/design-craft/ref-{i}.md" for i in range(3)]
                for rel in files:
                    (root / rel).write_text(f"body-{seed}-{rel}\n", encoding="utf-8")
                unrelated = skill_root / "unrelated.md"
                unrelated.write_text(f"unrelated-{seed}\n", encoding="utf-8")

                # Build random acyclic domain graph where d2 extends d1 extends d0.
                payload = {
                    "schema": GRAPH_SCHEMA,
                    "domains": {
                        "d0": {"extends": [], "include": ["skills/design-craft/SKILL.md", files[0]]},
                        "d1": {"extends": ["d0"], "include": [files[1]]},
                        "d2": {"extends": ["d1"], "include": [files[2]]},
                    },
                    "bindings": {
                        "cross_agent": {"t": "d1"},
                        "comparative": {"c": "d2"},
                        "operational": {"o": "d0"},
                    },
                }
                self.assertEqual(graph_errors(payload), [])
                graph_file = root / GRAPH_RELATIVE_PATH
                graph_file.parent.mkdir(parents=True)
                graph_file.write_text(json.dumps(payload), encoding="utf-8")

                fp_d1_before = domain_fingerprint(root, "d1")
                fp_d2_before = domain_fingerprint(root, "d2")
                self.assertEqual(domain_fingerprint(root, "d1"), fp_d1_before)

                # Unrelated file mutation must not change fingerprints.
                unrelated.write_text(f"unrelated-changed-{seed}\n", encoding="utf-8")
                self.assertEqual(domain_fingerprint(root, "d1"), fp_d1_before)
                self.assertEqual(domain_fingerprint(root, "d2"), fp_d2_before)

                # Mutating d1's file must change both d1 and descendant d2.
                target_file = root / files[1]
                target_file.write_text(f"tampered-{seed}-{rng.randint(1, 999)}\n", encoding="utf-8")
                self.assertNotEqual(domain_fingerprint(root, "d1"), fp_d1_before)
                self.assertNotEqual(domain_fingerprint(root, "d2"), fp_d2_before)

                # Injecting a cycle must always be caught.
                cyclic = json.loads(json.dumps(payload))
                cyclic["domains"]["d0"]["extends"] = ["d2"]
                self.assertTrue(any("cycle" in err for err in graph_errors(cyclic)))

                # Broken symlink destination must fail project_skill_domain.
                broken_dest = root / f"proj-broken-{seed}"
                broken_dest.symlink_to(root / "does-not-exist")
                with self.assertRaises(EvidenceGraphError):
                    project_skill_domain(root, skill_root, "d1", broken_dest)

                # Duplicate JSON keys in an otherwise valid evidence-graph.json must fail closed.
                valid_json = json.dumps(payload)
                dup_valid = '{"schema":"' + GRAPH_SCHEMA + '",' + valid_json[1:]
                graph_file.write_text(dup_valid, encoding="utf-8")
                with self.assertRaisesRegex(EvidenceGraphError, "duplicate JSON key"):
                    load_graph(root)

    def test_dst_100_seeds_atomic_publish_rollback_and_asset_name_containment(self) -> None:
        bad_names = ("../escape.txt", "sub/file.txt", "/abs.txt", ".", "..", "", "bad\x00.txt", "a\\b")
        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xDC0400 + seed)
            with tempfile.TemporaryDirectory(prefix=f"dc-pub-{seed}-") as raw:
                base = Path(raw).resolve()
                staging = base / "staging"
                out_dir = base / "out"
                staging.mkdir()
                out_dir.mkdir()

                asset_names = [f"asset-{i}.tar.gz" for i in range(rng.randint(2, 4))]
                prior_contents: dict[str, bytes] = {}
                staged_contents: dict[str, bytes] = {}
                for name in asset_names:
                    prior = f"prior-{seed}-{name}".encode("utf-8")
                    staged = f"new-{seed}-{name}".encode("utf-8")
                    (out_dir / name).write_bytes(prior)
                    (staging / name).write_bytes(staged)
                    prior_contents[name] = prior
                    staged_contents[name] = staged

                # Without force=True, existing assets must not be overwritten.
                with self.assertRaises(FileExistsError):
                    publish_asset_set(staging, out_dir, asset_names, force=False)

                # With force=True and failing post-validation, rollback must restore prior bytes.
                def fail_validation(_published: Path) -> None:
                    raise RuntimeError("injected validation failure")

                with self.assertRaises(RuntimeError):
                    publish_asset_set(
                        staging,
                        out_dir,
                        asset_names,
                        force=True,
                        validate_published=fail_validation,
                    )
                for name, expected in prior_contents.items():
                    self.assertEqual((out_dir / name).read_bytes(), expected)

                # Re-stage and publish cleanly with force=True.
                for name, staged in staged_contents.items():
                    (staging / name).write_bytes(staged)
                publish_asset_set(staging, out_dir, asset_names, force=True)
                for name, expected in staged_contents.items():
                    self.assertEqual((out_dir / name).read_bytes(), expected)

                # Unsafe asset name must be rejected without writing outside out_dir.
                bad = rng.choice(bad_names)
                with self.assertRaises(ValueError):
                    publish_asset_set(staging, out_dir, [bad], force=True)

    def test_peekpaper_adapter_rejects_malformed_and_duplicate_inputs(self) -> None:
        base_post = {
            "slug": "clean-grid",
            "position": 0,
            "domain": "example.com",
            "url": "https://example.com/clean-grid",
            "title": "Clean Grid",
            "description": "Balanced layout",
            "images": {"desktop": True, "mobile": False, "w": 1440, "h": 900},
        }
        valid_raw = json.dumps(
            {"date": "2026-08-01", "count": 1, "posts": [base_post]}
        ).encode("utf-8")
        cards = normalize_issue(IssueSource("2026-08-01", valid_raw), observed_at="2026-08-02")
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["source"]["source_sha256"], hashlib.sha256(valid_raw).hexdigest())

        # Duplicate JSON key
        dup_json = b'{"date":"2026-08-01","date":"2026-08-01","count":0,"posts":[]}'
        with self.assertRaisesRegex(PeekpaperError, "duplicate JSON key"):
            normalize_issue(IssueSource("2026-08-01", dup_json), observed_at="2026-08-02")

        # Count mismatch
        bad_count = json.dumps({"date": "2026-08-01", "count": 2, "posts": [base_post]}).encode()
        with self.assertRaisesRegex(PeekpaperError, "count must equal posts length"):
            normalize_issue(IssueSource("2026-08-01", bad_count), observed_at="2026-08-02")

        # Exceeds MAX_POSTS_PER_ISSUE
        too_many_posts = [
            {**base_post, "slug": f"post-{i}", "position": i}
            for i in range(MAX_POSTS_PER_ISSUE + 1)
        ]
        too_many = json.dumps(
            {"date": "2026-08-01", "count": len(too_many_posts), "posts": too_many_posts}
        ).encode()
        with self.assertRaisesRegex(PeekpaperError, "exceeds"):
            normalize_issue(IssueSource("2026-08-01", too_many), observed_at="2026-08-02")

        # Duplicate positions
        dup_pos = json.dumps(
            {
                "date": "2026-08-01",
                "count": 2,
                "posts": [base_post, {**base_post, "slug": "second-post", "position": 0}],
            }
        ).encode()
        with self.assertRaisesRegex(PeekpaperError, "duplicates"):
            normalize_issue(IssueSource("2026-08-01", dup_pos), observed_at="2026-08-02")

    def test_sealed_authority_same_length_hash_tamper_and_unexpected_file_and_metadata_bound(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory(prefix="dc-sealed-tamper-") as raw:
            root = Path(raw).resolve()
            # Metadata exceeding the 1 MiB literal ceiling must fail read_owned_text.
            huge = root / "huge.json"
            huge.write_bytes(b" " * (1024 * 1024 + 1))
            with self.assertRaisesRegex(ProjectMetadataError, "exceeds"):
                read_owned_text(huge, root, label="huge")

            # In-root symlink to an in-root file must still be rejected by implicit authority discovery.
            proj = root / "proj"
            (proj / ".git").mkdir(parents=True)
            real_design = proj / "real-design.md"
            real_design.write_text("# real\n", encoding="utf-8")
            (proj / "DESIGN.md").symlink_to(real_design)
            resolution = resolve_project_authority(proj, "DESIGN.md")
            self.assertIsNone(resolution.path)
            self.assertIn("non-symlink", resolution.reason)

            sealed = root / "sealed"
            sealed.mkdir()
            artifact = sealed / "page.html"
            original = b"<html>aaaa</html>"
            artifact.write_bytes(original)
            manifest = sealed / "RENDER.json"
            manifest.write_text(
                json.dumps(
                    {
                        "schema": "fixture.sealed.v1",
                        "files": [
                            {
                                "path": "page.html",
                                "bytes": len(original),
                                "sha256": hashlib.sha256(original).hexdigest(),
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            authority = {
                "kind": "sealed-inventory",
                "root": str(sealed),
                "manifest": str(manifest),
                "expected_schema": "fixture.sealed.v1",
                "inventory_key": "files",
                "anchors": [],
            }
            # Baseline passes cleanly.
            _snapshot_sealed_authority(authority)

            # Same-length 1-byte tamper must trigger hash mismatch (not size mismatch).
            artifact.write_bytes(b"<html>aaab</html>")
            with self.assertRaisesRegex(SealedRenditionError, "hash mismatch"):
                _snapshot_sealed_authority(authority)
            artifact.write_bytes(original)

            # Extra undeclared file inside sealed directory must trigger membership mismatch.
            extra = sealed / "stray.txt"
            extra.write_text("stray", encoding="utf-8")
            with self.assertRaisesRegex(SealedRenditionError, "membership mismatch"):
                _snapshot_sealed_authority(authority)


if __name__ == "__main__":
    unittest.main()

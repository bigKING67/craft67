from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import random
import string
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from review_craft.contract_core import ContractError, run_file, safe_relative
from review_craft.delivery import _github_actions_proof
from review_craft.jsonio import json_pointer_value
from review_craft.remediation import _resolve_fix_dir
from review_craft.repository import _compile_scope_matcher, safe_remote
from review_craft.repository_analysis import (
    _iter_python_imports,
    _python_suffix_index,
    _resolve_python_import,
)
from review_craft.schema_validation import validate_instance
from review_craft.workflow_proof import inspect_workflow_proof

from scripts.package_check import PackageCheckError, _archive_metadata, _boundary_errors


def _rand_token(rng: random.Random, length: int = 8) -> str:
    alphabet = string.ascii_letters + string.digits + "-_"
    return "".join(rng.choice(alphabet) for _ in range(length))


def _tree_snapshot(root: Path) -> list[tuple[str, str, str]]:
    entries: list[tuple[str, str, str]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        base = Path(dirpath)
        for name in dirnames:
            p = base / name
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                entries.append((rel, "symlink", os.readlink(p)))
            else:
                entries.append((rel, "dir", ""))
        for name in filenames:
            p = base / name
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                entries.append((rel, "symlink", os.readlink(p)))
            else:
                entries.append((rel, "file", hashlib.sha256(p.read_bytes()).hexdigest()))
    return sorted(entries)


def _build_nested_python_source(rng: random.Random, depth: int, counter: list[int]) -> list[str]:
    indent = "    " * depth
    lines: list[str] = []
    if depth >= 3:
        counter[0] += 1
        idx = counter[0]
        if rng.choice([True, False]):
            lines.append(f"{indent}import mod_{idx}")
        else:
            dots = "." * rng.randint(0, 2)
            lines.append(f"{indent}from {dots}pkg_{idx} import item_{idx}")
        return lines

    choices = [
        "if",
        "for",
        "async_for",
        "while",
        "with",
        "async_with",
        "try",
        "def",
        "class",
        "match",
    ]
    if sys.version_info >= (3, 11):
        choices.append("trystar")

    for _ in range(rng.randint(1, 2)):
        kind = rng.choice(choices)
        if kind == "if":
            lines.append(f"{indent}if cond:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
            lines.append(f"{indent}else:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        elif kind in {"for", "async_for"}:
            if kind == "async_for":
                lines.append(f"{indent}async def _af_{counter[0]}():")
                inner = "    " * (depth + 1)
                lines.append(f"{inner}async for _x in xs:")
                lines.extend(_build_nested_python_source(rng, depth + 2, counter))
                lines.append(f"{inner}else:")
                lines.extend(_build_nested_python_source(rng, depth + 2, counter))
            else:
                lines.append(f"{indent}for _x in xs:")
                lines.extend(_build_nested_python_source(rng, depth + 1, counter))
                lines.append(f"{indent}else:")
                lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        elif kind == "while":
            lines.append(f"{indent}while flag:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
            lines.append(f"{indent}else:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        elif kind == "with":
            lines.append(f"{indent}with ctx:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        elif kind == "async_with":
            lines.append(f"{indent}async def _aw_{counter[0]}():")
            inner = "    " * (depth + 1)
            lines.append(f"{inner}async with ctx:")
            lines.extend(_build_nested_python_source(rng, depth + 2, counter))
        elif kind == "try":
            lines.append(f"{indent}try:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
            lines.append(f"{indent}except Exception:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
            lines.append(f"{indent}else:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
            lines.append(f"{indent}finally:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        elif kind == "trystar":
            lines.append(f"{indent}try:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
            lines.append(f"{indent}except* ValueError:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        elif kind == "match":
            lines.append(f"{indent}match val:")
            inner = "    " * (depth + 1)
            lines.append(f"{inner}case 1:")
            lines.extend(_build_nested_python_source(rng, depth + 2, counter))
            lines.append(f"{inner}case _:")
            lines.extend(_build_nested_python_source(rng, depth + 2, counter))
        elif kind == "def":
            counter[0] += 1
            lines.append(f"{indent}def _fn_{counter[0]}():")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
        else:
            counter[0] += 1
            lines.append(f"{indent}class _Cls_{counter[0]}:")
            lines.extend(_build_nested_python_source(rng, depth + 1, counter))
    return lines


class HistoricalBugPropertyTests(unittest.TestCase):
    def test_property_repeated_scope_prefixes_and_slashes_are_equivalent_and_idempotent(
        self,
    ) -> None:
        rng = random.Random(20261017)
        pool = [
            "README.md",
            "src/app.py",
            "src/nested/mod.py",
            "pkg/sub dir/file.py",
            "docs/guide.md",
            "tests/test_a.py",
        ]
        for _ in range(80):
            depth = rng.randint(1, 3)
            parts = [f"d{_rand_token(rng, 4)}" for _ in range(depth)]
            canonical = "/".join(parts)
            target_file = f"{canonical}/item.py"
            sibling_file = f"{canonical}_other/item.py"
            candidates = [*pool, canonical, target_file, sibling_file]

            prefix_count = rng.randint(0, 7)
            slash_count = rng.randint(0, 4)
            spelled = f"{'./' * prefix_count}{canonical}{'/' * slash_count}"

            base_matcher = _compile_scope_matcher([canonical])
            spelled_matcher = _compile_scope_matcher([spelled])
            for candidate in candidates:
                self.assertEqual(
                    spelled_matcher(candidate),
                    base_matcher(candidate),
                    f"mismatch for canonical={canonical!r} spelled={spelled!r} path={candidate!r}",
                )
            self.assertTrue(spelled_matcher(target_file))
            self.assertFalse(spelled_matcher(sibling_file))

        # Any repeated './' spelling of root widens narrower scopes regardless of order.
        for prefix_count in range(1, 7):
            root_alias = "./" * prefix_count
            for scopes in (["src", root_alias], [root_alias, "src"], [f"{root_alias}."]):
                matcher = _compile_scope_matcher(scopes)
                for candidate in pool:
                    self.assertTrue(matcher(candidate), f"root alias {scopes!r} missed {candidate}")

    def test_property_safe_remote_strips_credentials_queries_fragments_and_is_idempotent(
        self,
    ) -> None:
        rng = random.Random(20261208)
        for idx in range(100):
            user = f"usr_{_rand_token(rng, 7)}"
            secret = f"sec_{_rand_token(rng, 10)}"
            qval = f"qtok_{_rand_token(rng, 8)}"
            frag = f"frag_{_rand_token(rng, 8)}"
            host = f"git-{idx}.example.test"
            repo = f"org-{idx}/repo-{idx}.git"

            if idx % 3 == 0:
                raw = f"https://{user}:{secret}@{host}/{repo}?token={qval}#{frag}"
                expected = f"https://{host}/{repo}"
            elif idx % 3 == 1:
                port = 2200 + (idx % 50)
                raw = f"ssh://{user}@{host}:{port}/{repo}?k={qval}"
                expected = f"ssh://{host}:{port}/{repo}"
            else:
                raw = f"{user}@{host}:{repo}?token={qval}#{frag}"
                expected = f"{host}:{repo}"

            cleaned = safe_remote(raw)
            self.assertEqual(cleaned, expected)
            self.assertIsNotNone(cleaned)
            assert cleaned is not None
            for leaked in (user, secret, qval, frag):
                self.assertNotIn(leaked, cleaned)
            self.assertEqual(safe_remote(cleaned), cleaned)

    def test_property_safe_relative_rejects_traversal_and_accepts_clean_posix_paths(self) -> None:
        rng = random.Random(20261209)
        for idx in range(100):
            segs = [f"s{idx}_{_rand_token(rng, 4)}" for _ in range(rng.randint(1, 4))]
            clean = "/".join(segs) + ".py"
            self.assertTrue(safe_relative(clean), f"clean path rejected: {clean}")

            hostile = (
                f"../{clean}",
                f"{segs[0]}/../{clean}",
                f"/{clean}",
                f"{segs[0]}\\{segs[-1]}.py",
                f"{segs[0]}/\x00{segs[-1]}.py",
                f"C:{clean}",
                f"{segs[0]}/bad:name.py",
                " " * (1 + (idx % 4)),
            )
            for candidate in hostile:
                self.assertFalse(safe_relative(candidate), f"hostile path accepted: {candidate!r}")

    def test_property_python_import_resolver_indexed_matches_linear_oracle(self) -> None:
        """P1-8: indexed suffix resolution matches linear oracle across randomized layouts."""
        rng = random.Random(2026120908)
        seg_pool = ("src", "pkg", "core", "utils", "api", "sub", "shared")
        for seed in range(50):
            files: set[str] = set()
            for _ in range(rng.randint(6, 20)):
                depth = rng.randint(1, 4)
                segs = [rng.choice(seg_pool) for _ in range(depth)]
                if rng.random() < 0.3:
                    files.add("/".join(segs) + "/__init__.py")
                else:
                    files.add("/".join(segs) + ".py")
            files.add("README.md")
            suffix_index = _python_suffix_index(files)
            py_files = sorted(f for f in files if f.endswith(".py"))
            for _ in range(25):
                source = rng.choice(py_files)
                level = rng.choice([0, 0, 0, 1, 2, 3])
                mod_len = rng.randint(0, 3)
                module = ".".join(rng.choice(seg_pool) for _ in range(mod_len))
                indexed = _resolve_python_import(source, module, level, files, suffix_index)
                linear = _resolve_python_import(source, module, level, files, None)
                self.assertEqual(
                    indexed,
                    linear,
                    f"seed={seed} source={source} module={module!r} level={level}",
                )

    def test_property_iter_python_imports_matches_ast_walk_across_nested_control_flow(
        self,
    ) -> None:
        """P1-8: _iter_python_imports matches ast.walk across arbitrarily nested statements."""
        rng = random.Random(2026120909)
        for seed in range(40):
            counter = [0]
            source = "\n".join(_build_nested_python_source(rng, 0, counter)) + "\n"
            tree = ast.parse(source)
            found = _iter_python_imports(tree)
            oracle = [
                node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
            ]
            found_sig = sorted((type(n).__name__, n.lineno, ast.dump(n)) for n in found)
            oracle_sig = sorted((type(n).__name__, n.lineno, ast.dump(n)) for n in oracle)
            self.assertEqual(found_sig, oracle_sig, f"seed={seed}")
            self.assertGreater(len(found), 0)

    def test_property_workflow_proof_adversarial_dirs_never_raise_or_mutate(self) -> None:
        """P1-8: adversarial handoff dirs never raise, never mutate disk, stay untrusted."""
        rng = random.Random(2026120910)
        head_sha = "a" * 40
        for seed in range(30):
            with tempfile.TemporaryDirectory() as td:
                base = Path(td).resolve()
                target = base / "repo"
                target.mkdir()
                outside = base / "outside.json"
                outside.write_text('{"secret": true}\n', encoding="utf-8")
                (target / "real.txt").write_text(f"payload-{seed}\n", encoding="utf-8")
                real_sha = hashlib.sha256((target / "real.txt").read_bytes()).hexdigest()

                wf_name = rng.choice([".workflow", ".team-workflow"])
                wf_root = target / wf_name
                scenario = seed % 6
                if scenario == 0 and os.name != "nt":
                    wf_root.symlink_to(base)
                elif scenario == 1 and os.name != "nt":
                    wf_root.mkdir()
                    (wf_root / "tasks").symlink_to(base)
                else:
                    tasks_dir = wf_root / "tasks"
                    tasks_dir.mkdir(parents=True)
                    task_count = 35 if scenario == 2 else rng.randint(1, 5)
                    for idx in range(task_count):
                        tdir = tasks_dir / f"local-t{idx:02d}"
                        if scenario == 3 and idx == 0 and os.name != "nt":
                            tdir.symlink_to(base)
                            continue
                        tdir.mkdir()
                        handoff = tdir / "handoff.json"
                        if scenario == 4 and idx == 0 and os.name != "nt":
                            handoff.symlink_to(outside)
                            continue
                        if idx % 4 == 0:
                            handoff.write_text("{corrupt", encoding="utf-8")
                        elif idx % 4 == 1:
                            handoff.write_text("[]", encoding="utf-8")
                        else:
                            doc = {
                                "record_type": "Handoff" if idx % 3 != 0 else "Other",
                                "task_ref": f"local:t{idx}",
                                "merge_authorized": rng.choice([True, False, None]),
                                "code": {"head": rng.choice([head_sha, "b" * 40, None])},
                                "proof_artifacts": [
                                    {"path": "real.txt", "sha256": real_sha},
                                    {"path": "real.txt", "sha256": "0" * 64},
                                    {"path": "../outside.json", "sha256": real_sha},
                                    {"path": "real.txt", "sha256": "not-hex"},
                                    "not-a-dict",
                                ],
                                "proof_summary": {
                                    "unit_only_warning": True,
                                    "non_hermetic_checks": ["live"],
                                },
                            }
                            handoff.write_text(json.dumps(doc), encoding="utf-8")

                before = _tree_snapshot(target)
                result = inspect_workflow_proof(
                    target,
                    current_revision=head_sha,
                    dirty=rng.choice([True, False, None]),
                )
                after = _tree_snapshot(target)
                self.assertEqual(before, after, f"seed={seed}: disk mutated!")
                self.assertFalse(result["authoritative"])
                self.assertFalse(result["waivesCoverage"])
                self.assertFalse(result["waivesPriority"])
                self.assertEqual(result["trust"], "UNTRUSTED_ADVISORY_CLAIMS")

    def test_property_github_actions_proof_rejects_empty_and_non_dict_payloads(self) -> None:
        revision = "a" * 40
        bad_payloads = (
            b"{}",
            b"[]",
            b"null",
            b'"ok"',
            b"123",
            b"true",
            b'{"workflowName": "CI"}',
            b"{invalid-json",
            b"\xff\xfe",
        )
        with tempfile.TemporaryDirectory() as td:
            target = Path(td)
            for raw in bad_payloads:
                command = {
                    "argv": ["gh", "run", "view", "123", "--json", "x"],
                    "cwd": ".",
                    "startedAt": "2026-08-01T00:00:00Z",
                    "durationMs": 5,
                    "exitCode": 0,
                    "timedOut": False,
                    "errorKind": None,
                    "stdoutSha256": hashlib.sha256(raw).hexdigest(),
                    "stderrSha256": hashlib.sha256(b"").hexdigest(),
                    "stdoutBytes": len(raw),
                    "stderrBytes": 0,
                }
                with (
                    self.subTest(payload=raw),
                    patch(
                        "review_craft.delivery._run_read_only_command",
                        return_value=(command, raw),
                    ),
                ):
                    summary, evidence = _github_actions_proof(
                        target, run_id=123, revision=revision
                    )
                self.assertEqual(summary["status"], "FAILED")
                self.assertFalse(evidence["matches"])
                self.assertTrue(summary["failureReasons"])
                self.assertTrue(evidence["failureReasons"])

    def test_property_schema_validation_blocks_dollar_trailing_newline_bypass(self) -> None:
        cases = (
            (r"^[0-9a-f]{64}$", "a" * 64),
            (r"^foo\\$", "foo\\"),
            (r"^foo\$bar$", "foo$bar"),
            (r"^[a$]+$", "a$a"),
            (r"^[]$]+$", "]$"),
            (r"^[^]$\n]+$", "abc"),
            (r"^(?:ok$|yes$)$", "ok"),
        )
        for pattern, valid in cases:
            schema = {"type": "string", "pattern": pattern}
            with self.subTest(pattern=pattern):
                self.assertEqual(validate_instance(valid, schema), [])
                self.assertNotEqual(validate_instance(valid + "\n", schema), [])
        negated_class = {"type": "string", "pattern": r"^[^]$\n]+$"}
        self.assertNotEqual(validate_instance("abc$", negated_class), [])
        self.assertNotEqual(validate_instance("abc]", negated_class), [])

    def test_property_json_pointer_rejects_unicode_digits_and_leading_zeros(self) -> None:
        doc = {"items": ["zero", "one", "two"]}
        self.assertEqual(json_pointer_value(doc, "/items/0"), (True, "zero"))
        self.assertEqual(json_pointer_value(doc, "/items/2"), (True, "two"))
        for bad_idx in ("²", "³", "٢", "①", "00", "01", "02", "-1", "0\n", ""):
            with self.subTest(index=bad_idx):
                self.assertEqual(json_pointer_value(doc, f"/items/{bad_idx}"), (False, None))

    def test_package_check_rejects_tarball_symlinks_hardlinks_devices_and_escapes(self) -> None:
        contract = {
            "allowedRoots": ["package.json", "README.md", "skills/review-craft"],
            "requiredPackageFiles": ["package/package.json"],
            "forbiddenSegments": ["__pycache__"],
        }

        def make_tar(tmp: Path, name: str, builder) -> Path:
            archive_path = tmp / f"{name}.tgz"
            with tarfile.open(archive_path, "w:gz") as tar:
                pkg = b'{"version": "0.7.8"}\n'
                info = tarfile.TarInfo("package/package.json")
                info.size = len(pkg)
                tar.addfile(info, io.BytesIO(pkg))
                builder(tar)
            return archive_path

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)

            def add_symlink(tar: tarfile.TarFile) -> None:
                sym = tarfile.TarInfo("package/README.md")
                sym.type = tarfile.SYMTYPE
                sym.linkname = "/etc/passwd"
                tar.addfile(sym)

            def add_hardlink(tar: tarfile.TarFile) -> None:
                lnk = tarfile.TarInfo("package/README.md")
                lnk.type = tarfile.LNKTYPE
                lnk.linkname = "package/package.json"
                tar.addfile(lnk)

            def add_fifo(tar: tarfile.TarFile) -> None:
                fifo = tarfile.TarInfo("package/README.md")
                fifo.type = tarfile.FIFOTYPE
                tar.addfile(fifo)

            def add_escape(tar: tarfile.TarFile) -> None:
                esc = tarfile.TarInfo("package/../outside.txt")
                esc.size = 2
                tar.addfile(esc, io.BytesIO(b"hi"))

            for label, builder, marker in (
                ("symlink", add_symlink, "symlink"),
                ("hardlink", add_hardlink, "hardlink"),
                ("fifo", add_fifo, "non-regular"),
                ("escape", add_escape, "unsafe packaged path"),
            ):
                with self.subTest(case=label):
                    tb = make_tar(tmp, label, builder)
                    members, _ = _archive_metadata(tb)
                    errors = _boundary_errors(members, contract)
                    self.assertTrue(any(marker in e for e in errors), errors)

            # Symlinked package.json must also be rejected by _archive_metadata.
            sym_pkg = tmp / "sym-pkg.tgz"
            with tarfile.open(sym_pkg, "w:gz") as tar:
                sym = tarfile.TarInfo("package/package.json")
                sym.type = tarfile.SYMTYPE
                sym.linkname = "/etc/passwd"
                tar.addfile(sym)
            with self.assertRaises(PackageCheckError):
                _archive_metadata(sym_pkg)

    @unittest.skipIf(os.name == "nt", "symlinks require elevated privileges on Windows")
    def test_run_file_resolves_run_dir_and_rejects_subdirectory_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            real_run = base / "real-run"
            (real_run / "evidence").mkdir(parents=True)
            artifact = real_run / "evidence" / "note.txt"
            artifact.write_text("ok\n", encoding="utf-8")

            # Unresolved symlink alias to run_dir works for legitimate nested files.
            alias_run = base / "alias-run"
            alias_run.symlink_to(real_run)
            self.assertEqual(run_file(alias_run, "evidence/note.txt"), artifact.resolve())

            # Symlinked subdirectory inside run_dir pointing outside OR inside must be rejected.
            outside = base / "outside"
            outside.mkdir()
            (outside / "secret.txt").write_text("secret\n", encoding="utf-8")
            (real_run / "linked-out").symlink_to(outside)
            with self.assertRaisesRegex(ContractError, "must not be a symlink"):
                run_file(real_run, "linked-out/secret.txt")

            (real_run / "linked-in").symlink_to(real_run / "evidence")
            with self.assertRaisesRegex(ContractError, "must not be a symlink"):
                run_file(real_run, "linked-in/note.txt")

    def test_fix_dir_confinement_strictly_inside_output_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            target = base / "target"
            target.mkdir()
            output_root = base / "fixes"
            output_root.mkdir()

            good = _resolve_fix_dir(output_root, "my-repo", "rcf-123", target)
            self.assertEqual(good.parent.parent, output_root)

            for bad_repo in ("../escape", "a/../b", "/tmp/escape", ".", "..", "a/b", "a\\b", ""):
                with self.subTest(repo=bad_repo), self.assertRaisesRegex(ValueError, "escapes"):
                    _resolve_fix_dir(output_root, bad_repo, "rcf-123", target)

            with self.assertRaisesRegex(ValueError, "inside the target"):
                _resolve_fix_dir(target / "nested-fixes", "my-repo", "rcf-123", target)

            if os.name != "nt":
                outside = base / "outside"
                outside.mkdir()
                (output_root / "linked-repo").symlink_to(outside)
                with self.assertRaisesRegex(ValueError, "escapes"):
                    _resolve_fix_dir(output_root, "linked-repo", "rcf-123", target)


if __name__ == "__main__":
    unittest.main()

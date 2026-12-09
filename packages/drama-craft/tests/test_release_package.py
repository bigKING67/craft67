"""Tests for drama-craft reproducible offline release packaging."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
SCRIPTS = PACKAGE / 'scripts'
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

spec = importlib.util.spec_from_file_location('drama_build_release', SCRIPTS / 'build_release.py')
build_release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_release)


class ReleasePackageTests(unittest.TestCase):
    def test_shipped_package_builds_reproducible_verified_zip(self) -> None:
        version = (PACKAGE / 'VERSION').read_text(encoding='utf-8').strip()
        with tempfile.TemporaryDirectory(prefix='drama-rel-test-') as temp_dir:
            out_dir = Path(temp_dir) / 'out'
            receipt = build_release.build_release(out_dir, package_root=PACKAGE)
            self.assertEqual(receipt['schema'], 'drama-craft.package-receipt.v1')
            self.assertEqual(receipt['status'], 'PASS')
            self.assertEqual(receipt['version'], version)
            self.assertEqual(receipt['file_count'], 6)

            archive = out_dir / f'drama-craft-{version}.zip'
            checksum_file = out_dir / f'drama-craft-{version}.zip.sha256'
            receipt_file = out_dir / 'package-receipt.json'
            self.assertTrue(archive.is_file())
            self.assertTrue(checksum_file.is_file())
            self.assertTrue(receipt_file.is_file())

            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            self.assertEqual(digest, receipt['artifact_sha256'])
            self.assertEqual(checksum_file.read_text(encoding='utf-8').strip(), f'{digest}  {archive.name}')
            self.assertEqual(json.loads(receipt_file.read_text(encoding='utf-8')), receipt)

            with zipfile.ZipFile(archive) as zf:
                self.assertEqual(
                    sorted(zf.namelist()),
                    [
                        'drama-craft/SKILL.md',
                        'drama-craft/references/iteration-loop.md',
                        'drama-craft/references/output-templates.md',
                        'drama-craft/references/production-craft.md',
                        'drama-craft/references/story-patterns.md',
                        'drama-craft/references/worked-example.md',
                    ],
                )

    def test_refuses_output_inside_package_or_nonempty_dir(self) -> None:
        with self.assertRaises(ValueError):
            build_release.build_release(PACKAGE / 'dist', package_root=PACKAGE)
        with tempfile.TemporaryDirectory(prefix='drama-rel-nonempty-') as temp_dir:
            out_dir = Path(temp_dir)
            (out_dir / 'existing.txt').write_text('keep', encoding='utf-8')
            with self.assertRaises(ValueError):
                build_release.build_release(out_dir, package_root=PACKAGE)

    def test_rejects_symlink_in_skill_tree(self) -> None:
        with tempfile.TemporaryDirectory(prefix='drama-rel-sym-') as temp_dir:
            root = Path(temp_dir)
            pkg = root / 'drama-craft'
            shutil.copytree(PACKAGE, pkg, ignore=shutil.ignore_patterns('__pycache__', '.venv'))
            (pkg / 'skills/drama-craft/references/link.md').symlink_to(pkg / 'README.md')
            with self.assertRaises(ValueError):
                build_release.collect_skill_files(pkg / 'skills/drama-craft')

    def test_rejects_broken_source_skill(self) -> None:
        with tempfile.TemporaryDirectory(prefix='drama-rel-broken-') as temp_dir:
            root = Path(temp_dir)
            pkg = root / 'drama-craft'
            shutil.copytree(PACKAGE, pkg, ignore=shutil.ignore_patterns('__pycache__', '.venv'))
            (pkg / 'skills/drama-craft/references/worked-example.md').unlink()
            with self.assertRaises(ValueError):
                build_release.build_release(root / 'out', package_root=pkg)


if __name__ == '__main__':
    unittest.main()

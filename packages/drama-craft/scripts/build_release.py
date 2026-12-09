#!/usr/bin/env python3
"""Build and verify a reproducible offline release ZIP for drama-craft."""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
import tempfile
import zipfile
from pathlib import Path

import check

SCHEMA = 'drama-craft.package-receipt.v1'
PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = PACKAGE_ROOT / 'skills' / check.NAME
ZIP_TIMESTAMP = (2026, 1, 1, 0, 0, 0)
IGNORED_NAMES = frozenset({'.DS_Store', '__pycache__'})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def collect_skill_files(skill_root: Path) -> list[Path]:
    """Return sorted regular files under skill_root; fail closed on symlinks."""
    if not skill_root.is_dir():
        raise ValueError(f'missing skill directory: {skill_root}')
    files: list[Path] = []
    for path in sorted(skill_root.rglob('*')):
        if any(part in IGNORED_NAMES for part in path.relative_to(skill_root).parts):
            continue
        if path.suffix == '.pyc':
            continue
        if path.is_symlink():
            raise ValueError(f'skill directory must not contain symlinks: {path}')
        if path.is_file():
            files.append(path)
    if not files:
        raise ValueError(f'skill directory has no files: {skill_root}')
    return files


def write_deterministic_zip(skill_root: Path, archive_path: Path) -> dict[str, str]:
    """Write a reproducible ZIP rooted at drama-craft/ and return member digests."""
    files = collect_skill_files(skill_root)
    member_hashes: dict[str, str] = {}
    with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            rel = f'{check.NAME}/{path.relative_to(skill_root).as_posix()}'
            payload = path.read_bytes()
            info = zipfile.ZipInfo(rel, date_time=ZIP_TIMESTAMP)
            info.create_system = 3
            info.flag_bits |= 0x800
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, payload)
            member_hashes[rel] = sha256_bytes(payload)
    return member_hashes


def _validate_archive_members(archive: zipfile.ZipFile, expected_members: dict[str, str]) -> None:
    names = archive.namelist()
    for info in archive.infolist():
        name = info.filename
        if name.startswith('/') or '\\' in name or '..' in Path(name).parts:
            raise ValueError(f'unsafe archive member path: {name}')
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ValueError(f'archive must not contain symlinks: {name}')
    if sorted(names) != sorted(expected_members):
        raise ValueError('archive member set differs from expected skill file set')


def verify_extracted_archive(
    archive_path: Path, skill_root: Path, expected_members: dict[str, str]
) -> None:
    """Extract archive into a clean directory and verify byte parity and check_skill."""
    with tempfile.TemporaryDirectory(prefix='drama-craft-verify-') as temp_dir:
        extracted_root = Path(temp_dir)
        with zipfile.ZipFile(archive_path, 'r') as archive:
            _validate_archive_members(archive, expected_members)
            archive.extractall(extracted_root)
        installed = extracted_root / check.NAME
        for rel, expected_digest in expected_members.items():
            subpath = rel.split('/', 1)[1]
            extracted_file = installed / subpath
            source_file = skill_root / subpath
            if not extracted_file.is_file() or sha256_file(extracted_file) != expected_digest:
                raise ValueError(f'extracted file digest mismatch: {rel}')
            if extracted_file.read_bytes() != source_file.read_bytes():
                raise ValueError(f'extracted file differs from source: {rel}')
        skill_errors = check.check_skill(installed)
        if skill_errors:
            raise ValueError(f'isolated skill check failed: {"; ".join(skill_errors)}')


def build_release(
    output_dir: Path,
    package_root: Path = PACKAGE_ROOT,
    skill_root: Path | None = None,
) -> dict[str, object]:
    """Validate source, build reproducible ZIP twice, verify extraction, write receipt."""
    package_root = package_root.resolve()
    skill_root = (skill_root or (package_root / 'skills' / check.NAME)).resolve()
    output_dir = output_dir.expanduser().resolve()

    if output_dir == package_root or package_root in output_dir.parents:
        raise ValueError('release output directory must be outside the package directory')
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError(f'release output directory must be empty: {output_dir}')

    source_errors = check.check_skill(skill_root) + check.check_docs(package_root)
    if source_errors:
        raise ValueError(f'source validation failed: {"; ".join(source_errors)}')

    version = (package_root / 'VERSION').read_text(encoding='utf-8').strip()
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_name = f'{check.NAME}-{version}.zip'
    archive_path = output_dir / archive_name

    member_hashes = write_deterministic_zip(skill_root, archive_path)
    first_digest = sha256_file(archive_path)
    with tempfile.TemporaryDirectory(prefix='drama-craft-repro-') as temp_dir:
        second_path = Path(temp_dir) / archive_name
        write_deterministic_zip(skill_root, second_path)
        second_digest = sha256_file(second_path)
    if first_digest != second_digest:
        raise ValueError('double-build reproducibility check failed')

    verify_extracted_archive(archive_path, skill_root, member_hashes)

    checksum_path = output_dir / f'{archive_name}.sha256'
    checksum_path.write_text(f'{first_digest}  {archive_name}\n', encoding='utf-8')

    receipt: dict[str, object] = {
        'schema': SCHEMA,
        'status': 'PASS',
        'package': check.NAME,
        'version': version,
        'artifact': archive_name,
        'artifact_bytes': archive_path.stat().st_size,
        'artifact_sha256': first_digest,
        'file_count': len(member_hashes),
        'files': member_hashes,
        'checks': [
            'source-skill-check',
            'source-docs-check',
            'reproducible-double-build',
            'safe-archive-extraction',
            'extracted-byte-parity',
            'isolated-skill-check',
        ],
        'limitations': [
            'Offline structure and reproducible archive parity only; live host discovery beyond recorded probes and model generation quality are not established by this build.',
        ],
    }
    receipt_path = output_dir / 'package-receipt.json'
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True, help='Empty directory outside packages/drama-craft.')
    parser.add_argument('--json', action='store_true', help='Print JSON receipt to stdout.')
    args = parser.parse_args(argv)
    try:
        receipt = build_release(args.output_dir)
    except (OSError, ValueError) as exc:
        print(f'drama-craft release build failed: {exc}', file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
    else:
        print(f"Built {receipt['artifact']} ({receipt['artifact_bytes']} B) sha256={receipt['artifact_sha256']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

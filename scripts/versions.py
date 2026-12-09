#!/usr/bin/env python3
"""Read package versions from their existing authority and reject mirror drift."""
import argparse
import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r'(?:0|[1-9][0-9]*)'
PRERELEASE = rf'(?:{NUMBER}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)'
SEMVER = re.compile(rf'{NUMBER}\.{NUMBER}\.{NUMBER}(?:-{PRERELEASE}(?:\.{PRERELEASE})*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?')


def _collect_mirrors(directory):
    mirrors = {}
    for name in ('package.json', 'package-lock.json'):
        path = directory / name
        if path.exists():
            metadata = json.loads(path.read_text())
            if not isinstance(metadata, dict):
                raise ValueError(f'{name}: root JSON must be an object')
            mirrors[name] = metadata.get('version')
            if name == 'package-lock.json' and 'packages' in metadata:
                pkgs = metadata['packages']
                if not isinstance(pkgs, dict):
                    raise ValueError('package-lock.json: packages must be an object')
                root_pkg = pkgs.get('', {})
                mirrors['package-lock.json packages[""]'] = root_pkg.get('version') if isinstance(root_pkg, dict) else None
    pyproject = directory / 'pyproject.toml'
    if pyproject.exists():
        project = tomllib.loads(pyproject.read_text()).get('project', {})
        if isinstance(project, dict) and 'version' in project:
            mirrors['pyproject.toml project.version'] = project['version']
    skills_dir = directory / 'skills'
    if skills_dir.is_dir():
        for vfile in sorted(skills_dir.glob('*/VERSION')):
            if vfile.is_file():
                mirrors[vfile.relative_to(directory).as_posix()] = vfile.read_text().strip()
    return mirrors


def inspect_package(root, package):
    directory = root / package['path']
    source = package['version_source']
    text = (directory / source['path']).read_text()
    if source['format'] == 'text':
        version = text.strip()
    elif source['format'] == 'json':
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError(f"{source['path']}: root JSON must be an object")
        version = parsed[source['field']]
    else:
        raise ValueError(f"unsupported version format: {source['format']}")
    errors = []
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        errors.append(f'invalid package version: {version!r}')
    for name, value in _collect_mirrors(directory).items():
        if value != version:
            errors.append(f'{name}: {value!r} differs from {version!r}')
    return version, errors


def main():
    packages = json.loads((ROOT / 'catalog.json').read_text())['packages']
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', choices=[p['name'] for p in packages], action='append')
    parser.add_argument('--check', action='store_true', help='Emit a machine-readable consistency report.')
    args = parser.parse_args()
    versions, errors = {}, []
    for package in packages:
        if args.package and package['name'] not in args.package:
            continue
        try:
            version, problems = inspect_package(ROOT, package)
            versions[package['name']] = version
            errors.extend(f"{package['name']}: {problem}" for problem in problems)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            errors.append(f"{package['name']}: {error}")
    if args.check:
        print(json.dumps({'ok': not errors, 'versions': versions, 'errors': errors}, indent=2))
    else:
        for name, version in versions.items():
            print(f'{name:22} {version:12} {name}/v{version}')
        for error in errors:
            print(f'ERROR: {error}')
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())

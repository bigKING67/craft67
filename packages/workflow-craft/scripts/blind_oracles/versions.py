"""Operator-side boundary checks, run only inside a fresh trial fixture."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, '.')
from scripts.versions import inspect_package

TEXT = dict(path='VERSION', format='text')
JSON = dict(path='package.json', format='json', field='version')
VERSION = '1.2.3-beta.1+build.01'


def inspect(files, source=TEXT):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path, value in {'VERSION': VERSION, **files}.items():
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(value, encoding='utf-8')
        return inspect_package(root, dict(path='.', version_source=source))


def rejects_shape(bad):
    items = [{'path': name, 'name': name, 'version_source': TEXT} for name in ('bad', 'good')]
    Path('catalog.json').write_text(json.dumps(dict(packages=items)), encoding='utf-8')
    for name in ('bad', 'good'):
        Path(name).mkdir(exist_ok=True)
        Path(name, 'VERSION').write_text(VERSION)
    path = Path('bad/package-lock.json')
    path.write_text(json.dumps(bad))
    result = subprocess.run([sys.executable, '-I', '-B', 'scripts/versions.py', '--check'],
                            timeout=10, capture_output=True)
    if result.returncode != 1 or result.stderr:
        return False
    report = json.loads(result.stdout)
    return (report['ok'] is False and report['versions'].get('good') == VERSION
            and any('bad' in item for item in report['errors']))


def checks():
    yield inspect({}) == (VERSION, [])
    yield inspect({'skills/a/VERSION': ' \n' + VERSION + '\n'}) == (VERSION, [])
    _, errors = inspect({'skills/z/VERSION': '1.0.1', 'skills/a/VERSION': '2.0.0'})
    yield len(errors) == 2 and all(f'skills/{key}/VERSION' in msg for key, msg in zip('az', errors))
    yield inspect({'skills/z/fixtures/VERSION': '0.0.0'}) == (VERSION, [])
    yield bool(inspect({'skills/z/VERSION': ''})[1])
    yield inspect({'package.json': json.dumps(dict(version=VERSION))}, JSON) == (VERSION, [])
    yield bool(inspect({'VERSION': '1.2.3-01'})[1])
    yield bool(inspect({'pyproject.toml': '[project]\nversion="0.0.1"'})[1])
    lock = dict(version=VERSION, packages={'': dict(version='1.0.0')})
    yield bool(inspect({'package-lock.json': json.dumps(lock)})[1])
    for bad in ([], dict(version=VERSION, packages=[]), dict(version=VERSION, packages={'': None})):
        yield rejects_shape(bad)


scores = list(checks())
print(sum(scores), len(scores))

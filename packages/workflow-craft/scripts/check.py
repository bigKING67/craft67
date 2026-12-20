#!/usr/bin/env python3
"""Offline package gate: syntax, Skill links/contracts, regression and artifact smoke."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/workflow-craft'
RAN_RE = re.compile(r'Ran (\d+) tests? in ')
SKIPPED_RE = re.compile(r'skipped=(\d+)')
_DISCOVER_SCRIPT = """
import json, sys, unittest
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.discover(sys.argv[1], pattern='test_*.py', top_level_dir=sys.argv[1])
units = {}
total = 0
def walk(node):
    global total
    for item in node:
        if isinstance(item, unittest.TestSuite):
            walk(item)
            continue
        total += 1
        cls = item.__class__
        mod = sys.modules.get(cls.__module__)
        has_mod_hooks = bool(mod and (hasattr(mod, 'setUpModule') or hasattr(mod, 'tearDownModule')))
        has_cls_hooks = (
            cls.setUpClass.__func__ is not unittest.TestCase.setUpClass.__func__
            or cls.tearDownClass.__func__ is not unittest.TestCase.tearDownClass.__func__
        )
        if has_mod_hooks:
            key = cls.__module__
        elif has_cls_hooks:
            key = f'{cls.__module__}.{cls.__qualname__}'
        else:
            key = item.id()
        units[key] = units.get(key, 0) + 1
walk(suite)
print(json.dumps({'total': total, 'units': sorted(units.items(), key=lambda kv: (-kv[1], kv[0]))}))
"""


def _check_static_contracts():
    for directory in (ROOT / 'scripts', ROOT / 'tests', SKILL / 'scripts'):
        for file in directory.rglob('*.py'):
            ast.parse(file.read_text(encoding='utf-8'), filename=str(file))
    entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    if not entry.startswith('---\nname: workflow-craft\ndescription: '):
        raise ValueError('Invalid Skill identity/frontmatter')
    doc_files = [SKILL / 'SKILL.md', *SKILL.glob('references/*.md'), ROOT / 'README.md', *ROOT.glob('docs/*.md')]
    for file in doc_files:
        for link in re.findall(r'\]\(([^)]+)\)', file.read_text(encoding='utf-8')):
            if '://' not in link and not link.startswith('#') and not (file.parent / link.split('#')[0]).exists():
                raise ValueError(f'Broken local link in {file.relative_to(ROOT)}: {link}')
    for file in SKILL.glob('assets/**/*.json'):
        json.loads(file.read_text(encoding='utf-8'))


def _pack_batches(units, worker_count):
    buckets = [[] for _ in range(worker_count)]
    loads = [0] * worker_count
    for target, weight in units:
        slot = min(range(worker_count), key=loads.__getitem__)
        buckets[slot].append(target)
        loads[slot] += weight
    return [batch for batch in buckets if batch]


def _run_batch(batch, env):
    completed = subprocess.run(
        [sys.executable, '-B', '-m', 'unittest', *batch],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    combined = f'{completed.stdout}\n{completed.stderr}'
    ran_match = RAN_RE.search(combined)
    skip_match = SKIPPED_RE.search(combined)
    return {
        'returncode': completed.returncode,
        'ran': int(ran_match.group(1)) if ran_match else 0,
        'skipped': int(skip_match.group(1)) if skip_match else 0,
        'stdout': completed.stdout,
        'stderr': completed.stderr,
        'targets': len(batch),
    }


def _run_tests(env, workers):
    if workers <= 1:
        command = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py']
        if sys.version_info >= (3, 12):
            command.extend(['--durations', '10'])
        return subprocess.run(command, cwd=ROOT, env=env).returncode

    started = time.monotonic()
    tests_dir = str(ROOT / 'tests')
    discovered = json.loads(
        subprocess.check_output(
            [sys.executable, '-B', '-c', _DISCOVER_SCRIPT, tests_dir],
            cwd=ROOT,
            env=env,
            text=True,
        )
    )
    expected_total = discovered['total']
    units = discovered['units']
    worker_count = max(1, min(workers, len(units)))
    batch_count = max(worker_count, min(len(units), worker_count * 4))
    batches = _pack_batches(units, batch_count)
    worker_env = dict(env)
    prior_pythonpath = worker_env.get('PYTHONPATH', '')
    worker_env['PYTHONPATH'] = os.pathsep.join([tests_dir, prior_pythonpath]) if prior_pythonpath else tests_dir

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        results = list(pool.map(lambda batch: _run_batch(batch, worker_env), batches))

    total_ran = sum(item['ran'] for item in results)
    total_skipped = sum(item['skipped'] for item in results)
    failures = [item for item in results if item['returncode'] != 0]
    elapsed = time.monotonic() - started

    for item in failures:
        if item['stdout']:
            sys.stdout.write(item['stdout'])
        if item['stderr']:
            sys.stderr.write(item['stderr'])
    if failures:
        return failures[0]['returncode'] or 1
    if total_ran != expected_total:
        sys.stderr.write(
            f'Parallel test runner count mismatch: ran {total_ran}, expected {expected_total}\n'
        )
        return 1
    suffix = f' (skipped={total_skipped})' if total_skipped else ''
    print(f'Ran {total_ran} tests in {elapsed:.3f}s ({worker_count} workers)\n\nOK{suffix}', flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--workers',
        type=int,
        default=min(12, os.cpu_count() or 4),
        help='Parallel worker subprocess count for unit tests (1 runs serial discovery).',
    )
    parser.add_argument('--serial', action='store_true', help='Run unittest discovery serially.')
    parser.add_argument('--suite', choices=('all', 'regression', 'mutation'), default='all',
                        help='Run all checks by default. Split CI jobs must pass both suites.')
    args = parser.parse_args(argv)

    _check_static_contracts()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    workers = 1 if args.serial else max(1, args.workers)
    if args.suite != 'mutation':
        rc = _run_tests(env, workers)
        if rc != 0 or args.suite == 'regression':
            return rc
    return subprocess.run([sys.executable, '-B', 'scripts/mutation_check.py'], cwd=ROOT, env=env).returncode


if __name__ == '__main__':
    raise SystemExit(main())

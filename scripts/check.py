#!/usr/bin/env python3
"""Run existing package gates from their package directories; never install or publish."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def _run_guardrails(selected_packages, env):
    contract = ROOT / 'contracts/guardrails.json'
    if not contract.is_file():
        print('ERROR: missing contracts/guardrails.json', file=sys.stderr)
        return 1
    known = {row['name'] for row in json.loads(contract.read_text(encoding='utf-8')).get('scopes', [])}
    cmd = [sys.executable, str(ROOT / 'scripts/guardrails.py')]
    if selected_packages:
        matched = [name for name in selected_packages if name in known]
        if not matched:
            return 0
        for scope in matched:
            cmd.extend(['--scope', scope])
    return subprocess.run(cmd, cwd=ROOT, env=env).returncode


def _run_package_checks(package, env, *, capture=False):
    logs = []
    for command in package['checks']:
        header = f"[{package['name']}] {' '.join(command)}"
        if not capture:
            print(header, flush=True)
            result = subprocess.run(command, cwd=ROOT / package['path'], env=env)
            if result.returncode:
                return result.returncode, logs
        else:
            result = subprocess.run(command, cwd=ROOT / package['path'], env=env, capture_output=True, text=True)
            logs.append((header, result.stdout, result.stderr))
            if result.returncode:
                return result.returncode, logs
    return 0, logs


def _execute_selected(selected, env, workers):
    if workers <= 1 or len(selected) <= 1:
        for package in selected:
            rc, _ = _run_package_checks(package, env, capture=False)
            if rc:
                return rc
        return 0
    with ThreadPoolExecutor(max_workers=min(workers, len(selected))) as pool:
        results = list(pool.map(lambda pkg: _run_package_checks(pkg, env, capture=True), selected))
    first_rc = 0
    for rc, logs in results:
        for header, out, err in logs:
            print(header, flush=True)
            if out:
                sys.stdout.write(out)
            if err:
                sys.stderr.write(err)
        if rc and not first_rc:
            first_rc = rc
    return first_rc


def _run_preflight(selected_names, env):
    command = [sys.executable, str(ROOT / 'scripts/versions.py'), '--check']
    for name in selected_names:
        command.extend(['--package', name])
    rc = subprocess.run(command, cwd=ROOT, env=env).returncode
    return rc or _run_guardrails(selected_names, env)


def main():
    packages = json.loads((ROOT / 'catalog.json').read_text())['packages']
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', choices=[p['name'] for p in packages], action='append')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--workers', type=int, default=min(6, os.cpu_count() or 4))
    parser.add_argument('--serial', action='store_true')
    args = parser.parse_args()
    selected = [p for p in packages if not args.package or p['name'] in args.package]
    if args.list:
        for package in selected:
            for command in package['checks']:
                print(f"[{package['name']}] {' '.join(command)}", flush=True)
        return 0
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    rc = _run_preflight(args.package or [], env)
    if rc:
        return rc
    workers = 1 if args.serial else max(1, args.workers)
    return _execute_selected(selected, env, workers)


if __name__ == '__main__':
    raise SystemExit(main())

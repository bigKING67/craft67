#!/usr/bin/env python3
"""Run existing package gates from their package directories; never install or publish."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def _run_guardrails(selected_packages, env):
    contract = ROOT / 'contracts/guardrails.json'
    if not contract.is_file():
        return 0
    known = {row['name'] for row in json.loads(contract.read_text(encoding='utf-8')).get('scopes', [])}
    cmd = [sys.executable, str(ROOT / 'scripts/guardrails.py')]
    if selected_packages:
        matched = [name for name in selected_packages if name in known]
        if not matched:
            return 0
        for scope in matched:
            cmd.extend(['--scope', scope])
    return subprocess.run(cmd, cwd=ROOT, env=env).returncode


def main():
    packages = json.loads((ROOT / 'catalog.json').read_text())['packages']
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', choices=[p['name'] for p in packages], action='append')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if not args.list:
        command = [sys.executable, str(ROOT / 'scripts/versions.py'), '--check']
        for name in args.package or []:
            command.extend(['--package', name])
        result = subprocess.run(command, cwd=ROOT, env=env)
        if result.returncode:
            return result.returncode
        guard_rc = _run_guardrails(args.package or [], env)
        if guard_rc:
            return guard_rc
    for package in packages:
        if args.package and package['name'] not in args.package:
            continue
        for command in package['checks']:
            print(f"[{package['name']}] {' '.join(command)}", flush=True)
            if not args.list:
                result = subprocess.run(command, cwd=ROOT / package['path'], env=env)
                if result.returncode:
                    return result.returncode
    return 0

if __name__ == '__main__':
    raise SystemExit(main())

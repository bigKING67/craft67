#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RAN_RE = re.compile(r"Ran (\d+) tests? in ")
SKIPPED_RE = re.compile(r"skipped=(\d+)")
_DISCOVER_SCRIPT = """
import json, sys, unittest
suite = unittest.defaultTestLoader.discover('tests', pattern='test_*.py', top_level_dir='.')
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
        has_mod_hooks = bool(
            mod and (hasattr(mod, 'setUpModule') or hasattr(mod, 'tearDownModule'))
        )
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

PRE_TEST_COMMANDS = (
    (
        "complexity budget",
        ["uv", "run", "--locked", "python", "scripts/complexity_budget.py"],
    ),
)

POST_TEST_COMMANDS = (
    (
        "mutation check",
        ["uv", "run", "--locked", "python", "scripts/mutation_check.py"],
    ),
    ("source validation", ["uv", "run", "--locked", "python", "scripts/validate.py"]),
    ("lint", ["uv", "run", "--locked", "ruff", "check", "."]),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Review Craft release contract")
    parser.add_argument("--package-output", help="Preserve the exact validated npm tarball")
    parser.add_argument("--package-receipt", help="Write the exact package validation receipt")
    parser.add_argument(
        "--workers",
        type=int,
        default=min(12, os.cpu_count() or 4),
        help="Parallel worker subprocess count for tests (1 runs serial discovery).",
    )
    parser.add_argument("--serial", action="store_true", help="Run unittest discovery serially.")
    return parser.parse_args()


def _pack_batches(units: list[tuple[str, int]], worker_count: int) -> list[list[str]]:
    buckets: list[list[str]] = [[] for _ in range(worker_count)]
    loads = [0] * worker_count
    for target, weight in units:
        slot = min(range(worker_count), key=loads.__getitem__)
        buckets[slot].append(target)
        loads[slot] += weight
    return [batch for batch in buckets if batch]


def _run_batch(venv_python: str, batch: list[str], env: dict[str, str]) -> dict[str, Any]:
    completed = subprocess.run(
        [venv_python, "-B", "-m", "unittest", *batch],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    combined = f"{completed.stdout}\n{completed.stderr}"
    ran_match = RAN_RE.search(combined)
    skip_match = SKIPPED_RE.search(combined)
    return {
        "returncode": completed.returncode,
        "ran": int(ran_match.group(1)) if ran_match else 0,
        "skipped": int(skip_match.group(1)) if skip_match else 0,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def _resolve_venv_python(environment: dict[str, str]) -> tuple[str, dict[str, str]]:
    venv_python = subprocess.check_output(
        ["uv", "run", "--locked", "python", "-c", "import sys; print(sys.executable)"],
        cwd=ROOT,
        env=environment,
        text=True,
    ).strip()
    worker_env = dict(environment)
    venv_bin = str(Path(venv_python).parent)
    prior_path = worker_env.get("PATH", "")
    worker_env["PATH"] = os.pathsep.join([venv_bin, prior_path]) if prior_path else venv_bin
    return venv_python, worker_env


def _run_tests(
    environment: dict[str, str],
    workers: int,
    *,
    venv_python: str | None = None,
    worker_env: dict[str, str] | None = None,
) -> int:
    if workers <= 1:
        return subprocess.run(
            [
                "uv",
                "run",
                "--locked",
                "python",
                "-B",
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-p",
                "test_*.py",
            ],
            cwd=ROOT,
            env=environment,
        ).returncode

    started = time.monotonic()
    if venv_python is None or worker_env is None:
        venv_python, worker_env = _resolve_venv_python(environment)
    discovered = json.loads(
        subprocess.check_output(
            [venv_python, "-B", "-c", _DISCOVER_SCRIPT],
            cwd=ROOT,
            env=worker_env,
            text=True,
        )
    )
    expected_total = int(discovered["total"])
    units = [(str(name), int(weight)) for name, weight in discovered["units"]]
    batch_count = max(1, min(len(units), workers * 3))
    batches = _pack_batches(units, batch_count)

    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(batches)))) as pool:
        results = list(pool.map(lambda batch: _run_batch(venv_python, batch, worker_env), batches))

    total_ran = sum(item["ran"] for item in results)
    total_skipped = sum(item["skipped"] for item in results)
    failures = [item for item in results if item["returncode"] != 0]
    elapsed = time.monotonic() - started

    for item in failures:
        if item["stdout"]:
            sys.stdout.write(item["stdout"])
        if item["stderr"]:
            sys.stderr.write(item["stderr"])
    if failures:
        return int(failures[0]["returncode"] or 1)
    if total_ran != expected_total:
        print(
            f"parallel test runner count mismatch: ran {total_ran}, expected {expected_total}",
            file=sys.stderr,
        )
        return 1
    suffix = f" (skipped={total_skipped})" if total_skipped else ""
    print(
        f"Ran {total_ran} tests in {elapsed:.3f}s ({min(workers, len(batches))} workers)\n\n"
        f"OK{suffix}",
        flush=True,
    )
    return 0


def _run_commands(commands: tuple[tuple[str, list[str]], ...], environment: dict[str, str]) -> int:
    for name, command in commands:
        print(f"==> {name}", flush=True)
        completed = subprocess.run(command, cwd=ROOT, env=environment)
        if completed.returncode != 0:
            print(f"release gate failed at {name}", file=sys.stderr)
            return completed.returncode
    return 0


def _run_commands_parallel(
    commands: tuple[tuple[str, list[str]], ...],
    environment: dict[str, str],
) -> int:
    def run_one(item: tuple[str, list[str]]) -> tuple[str, subprocess.CompletedProcess[str]]:
        name, command = item
        completed = subprocess.run(
            command,
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        return name, completed

    with ThreadPoolExecutor(max_workers=len(commands)) as pool:
        results = list(pool.map(run_one, commands))
    first_rc = 0
    for name, completed in results:
        print(f"==> {name}", flush=True)
        if completed.stdout:
            sys.stdout.write(completed.stdout)
        if completed.stderr:
            sys.stderr.write(completed.stderr)
        if completed.returncode != 0:
            print(f"release gate failed at {name}", file=sys.stderr)
            if first_rc == 0:
                first_rc = completed.returncode
    return first_rc


def main() -> int:
    args = parse_args()
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    workers = 1 if args.serial else max(1, args.workers)
    venv_python: str | None = None
    worker_env = environment
    if workers > 1:
        venv_python, worker_env = _resolve_venv_python(environment)
        pre_commands = (("complexity budget", [venv_python, "-B", "scripts/complexity_budget.py"]),)
    else:
        pre_commands = PRE_TEST_COMMANDS
    if (rc := _run_commands(pre_commands, worker_env)) != 0:
        return rc
    print("==> tests", flush=True)
    if (
        rc := _run_tests(environment, workers, venv_python=venv_python, worker_env=worker_env)
    ) != 0:
        print("release gate failed at tests", file=sys.stderr)
        return rc
    package_command = [sys.executable, "-B", "scripts/package_check.py"]
    if args.package_output:
        package_command.extend(["--output-tarball", args.package_output])
    if args.package_receipt:
        package_command.extend(["--receipt", args.package_receipt])
    if workers > 1 and venv_python is not None:
        ruff_bin = Path(venv_python).parent / ("ruff.exe" if os.name == "nt" else "ruff")
        lint_cmd = (
            [str(ruff_bin), "check", "--no-cache", "."]
            if ruff_bin.is_file()
            else ["uv", "run", "--locked", "ruff", "check", "--no-cache", "."]
        )
        tail = (
            (
                "mutation check",
                [venv_python, "-B", "scripts/mutation_check.py", "--jobs", str(workers)],
            ),
            ("source validation", [venv_python, "-B", "scripts/validate.py"]),
            ("lint", lint_cmd),
            ("exact installed package", package_command),
        )
        if (rc := _run_commands_parallel(tail, worker_env)) != 0:
            return rc
    else:
        tail = (*POST_TEST_COMMANDS, ("exact installed package", package_command))
        if (rc := _run_commands(tail, environment)) != 0:
            return rc
    print("review-craft release gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Run Creative Craft's portable source, artifact, and unit-test gates."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "creative-craft" / "scripts" / "creative_craft.py"
RAN_RE = re.compile(r"Ran (\d+) tests? in ")
SKIPPED_RE = re.compile(r"skipped=(\d+)")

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

_ARTIFACT_BATCH_SCRIPT = """
import contextlib, copy, io, json, sys, tempfile
from pathlib import Path
cli_dir, payload_json = sys.argv[1], sys.argv[2]
sys.path.insert(0, cli_dir)
import creative_craft
entries = json.loads(payload_json)
def apply_ops(base_doc, ops):
    doc = copy.deepcopy(base_doc)
    for op in ops:
        kind = op[0]
        parts = [p for p in str(op[1]).split('/') if p]
        parent = doc
        for part in parts[:-1]:
            parent = parent[int(part)] if isinstance(parent, list) else parent[part]
        key = int(parts[-1]) if isinstance(parent, list) else parts[-1]
        if kind == 'set':
            parent[key] = copy.deepcopy(op[2])
        elif kind == 'del':
            del parent[key]
        elif kind == 'append':
            parent[key].append(copy.deepcopy(op[2]))
        else:
            raise ValueError(f'unsupported op: {kind!r}')
    return doc
def run_one(path, rel, expect_reject):
    buf_out = io.StringIO()
    buf_err = io.StringIO()
    with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
        rc = creative_craft.main(['validate', '--file', str(path)])
    if expect_reject:
        if rc == 0:
            sys.stderr.write(f'expected validation to reject {rel}\\n')
            raise SystemExit(1)
    else:
        if rc != 0:
            sys.stdout.write(buf_out.getvalue())
            sys.stderr.write(buf_err.getvalue())
            raise SystemExit(rc or 1)
validated = 0
with tempfile.TemporaryDirectory() as tmp_dir:
    tmp_root = Path(tmp_dir)
    for item in entries:
        path = Path(item['path'])
        if item.get('patch_spec'):
            spec = json.loads(path.read_text(encoding='utf-8'))
            bases = {}
            for name, case in spec['cases'].items():
                base_rel = case['base']
                if base_rel not in bases:
                    bases[base_rel] = json.loads((path.parent / base_rel).read_text(encoding='utf-8'))
                doc = apply_ops(bases[base_rel], case['ops'])
                tmp_path = tmp_root / f'{name}.json'
                tmp_path.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
                run_one(tmp_path, f'{item["rel"]}#{name}', True)
                validated += 1
        else:
            run_one(path, item['rel'], item['invalid'])
            validated += 1
print(f'Validated {validated} artifact fixtures.')
"""


def _base_env() -> dict[str, str]:
    return dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def _run_cmd(args: list[str], env: dict[str, str]) -> None:
    subprocess.run([sys.executable, "-B", *args], cwd=ROOT, env=env, check=True)


def _collect_artifact_entries() -> list[dict[str, object]]:
    artifact_dirs = [
        ROOT / "skills" / "creative-craft" / "templates",
        ROOT / "examples",
        ROOT / "tests" / "fixtures",
    ]
    entries: list[dict[str, object]] = []
    for directory in artifact_dirs:
        for path in sorted(directory.rglob("*.json")):
            # Provider profiles and source locks are repository metadata, not job artifacts.
            if "providers" in path.parts or path.name == "sources.lock.json":
                continue
            is_patch_spec = path.name == "invalid-cases.json"
            entries.append(
                {
                    "path": str(path),
                    "rel": path.relative_to(ROOT).as_posix(),
                    "invalid": is_patch_spec or "invalid" in path.parts,
                    "patch_spec": is_patch_spec,
                }
            )
    return entries


def _validate_artifacts(env: dict[str, str]) -> None:
    entries = _collect_artifact_entries()
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            _ARTIFACT_BATCH_SCRIPT,
            str(CLI.parent),
            json.dumps(entries),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )


def _pack_batches(units: list[list[object]], worker_count: int) -> list[list[str]]:
    buckets: list[list[str]] = [[] for _ in range(worker_count)]
    loads = [0] * worker_count
    for target, weight in units:
        slot = min(range(worker_count), key=loads.__getitem__)
        buckets[slot].append(str(target))
        loads[slot] += int(weight)
    return [batch for batch in buckets if batch]


def _run_test_batch(batch: list[str], env: dict[str, str]) -> dict[str, object]:
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", *batch],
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


def _run_tests(env: dict[str, str], workers: int) -> int:
    if workers <= 1:
        command = [
            sys.executable,
            "-B",
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_*.py",
        ]
        return subprocess.run(command, cwd=ROOT, env=env, check=False).returncode

    started = time.monotonic()
    tests_dir = str(ROOT / "tests")
    discovered = json.loads(
        subprocess.check_output(
            [sys.executable, "-B", "-c", _DISCOVER_SCRIPT, tests_dir],
            cwd=ROOT,
            env=env,
            text=True,
        )
    )
    expected_total = int(discovered["total"])
    units = discovered["units"]
    worker_count = max(1, min(workers, len(units)))
    batches = _pack_batches(units, worker_count)

    worker_env = dict(env)
    prior_pythonpath = worker_env.get("PYTHONPATH", "")
    worker_env["PYTHONPATH"] = (
        os.pathsep.join([tests_dir, prior_pythonpath]) if prior_pythonpath else tests_dir
    )

    with ThreadPoolExecutor(max_workers=len(batches)) as pool:
        results = list(pool.map(lambda batch: _run_test_batch(batch, worker_env), batches))

    total_ran = sum(int(item["ran"]) for item in results)
    total_skipped = sum(int(item["skipped"]) for item in results)
    failures = [item for item in results if item["returncode"] != 0]
    elapsed = time.monotonic() - started

    for item in failures:
        if item["stdout"]:
            sys.stdout.write(str(item["stdout"]))
        if item["stderr"]:
            sys.stderr.write(str(item["stderr"]))
    if failures:
        return int(failures[0]["returncode"]) or 1
    if total_ran != expected_total:
        sys.stderr.write(
            f"Parallel test runner count mismatch: ran {total_ran}, expected {expected_total}\n"
        )
        return 1
    suffix = f" (skipped={total_skipped})" if total_skipped else ""
    print(
        f"Ran {total_ran} tests in {elapsed:.3f}s ({len(batches)} workers)\n\nOK{suffix}",
        flush=True,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workers",
        type=int,
        default=min(10, os.cpu_count() or 4),
        help="Parallel worker subprocess count for unit tests (1 runs serial discovery).",
    )
    parser.add_argument(
        "--serial",
        action="store_true",
        help="Run unittest discovery serially.",
    )
    args = parser.parse_args(argv)

    env = _base_env()
    workers = 1 if args.serial else max(1, args.workers)

    # Independent CLI & artifact smoke checks
    smoke_commands = [
        [str(CLI), "doctor"],
        [str(CLI), "validate-project", "--root", str(ROOT / "examples/premium-haircare-launch")],
        # Exits non-zero on digest drift between production.json and its bound artifacts.
        [str(CLI), "video-status", "--root", str(ROOT / "examples/talking-head-broll-cut")],
        ["scripts/benchmark_unique_items.py"],
    ]
    if workers > 1:
        with ThreadPoolExecutor(max_workers=len(smoke_commands) + 1) as pool:
            futures = [pool.submit(_run_cmd, cmd, env) for cmd in smoke_commands]
            futures.append(pool.submit(_validate_artifacts, env))
            for future in futures:
                future.result()
    else:
        for cmd in smoke_commands:
            _run_cmd(cmd, env)
        _validate_artifacts(env)

    rc = _run_tests(env, workers)
    if rc != 0:
        return rc
    _run_cmd(["scripts/mutation_check.py"], env)
    print("Creative Craft validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

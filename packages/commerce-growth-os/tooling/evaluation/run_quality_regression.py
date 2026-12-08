#!/usr/bin/env python3
"""Run bounded selection, explicit execution, and semantic-judge quality layers."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable


sys.dont_write_bytecode = True

import run_execution_eval as execution
import run_forward_routing_eval as routing
import run_structured_judge as judge
from evidence_metadata import build_evidence_metadata
from live_runtime import (
    create_private_run_directory,
    ensure_private_directory,
    load_manifest,
    sha256_text,
    validate_codex_config_overrides,
    verify_active_install,
    write_private_text,
)
from tooling.installation.tree_integrity import TreeIntegrityError, validate_real_directory


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_ROOT = ROOT / "eval/answers/quality-regression"
LAYERS = ("selection", "execution", "judge", "calibration")
DEFAULT_MAX_MODEL_CALLS = 50


class ModelCallPacer:
    """Apply an inter-call delay before every model call except the first."""

    def __init__(
        self,
        delay_seconds: float,
        max_total_seconds: float,
        started: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self.delay_seconds = delay_seconds
        self.max_total_seconds = max_total_seconds
        self.started = started
        self.clock = clock
        self.sleeper = sleeper
        self.calls_started = 0

    def before_call(self) -> None:
        required_delay = self.delay_seconds if self.calls_started else 0.0
        remaining = self.max_total_seconds - (self.clock() - self.started)
        if remaining <= required_delay:
            raise TimeoutError("max-total-seconds exhausted during inter-call pacing")
        if required_delay:
            self.sleeper(required_delay)
        self.calls_started += 1


def filter_known_cases(
    cases: list[dict[str, Any]], requested: list[str]
) -> list[dict[str, Any]]:
    if not requested:
        return cases
    requested_set = set(requested)
    return [case for case in cases if case["id"] in requested_set]


def planned_model_calls(
    selection_count: int,
    execution_count: int,
    judge_count: int,
    calibration_count: int = 0,
    *,
    repeat: int,
    boundary_repeat: int,
) -> int:
    return selection_count + execution_count + (judge_count + calibration_count) * (
        repeat + boundary_repeat
    )


def prepare_output_path(output_dir: Path, requested: str | None) -> Path:
    if requested:
        requested_output = Path(requested).expanduser()
        try:
            parent = validate_real_directory(requested_output.absolute().parent)
        except TreeIntegrityError as exc:
            raise ValueError(f"quality output parent must be a real directory: {exc}") from exc
        output = parent / requested_output.name
        if output.parent != output_dir:
            raise ValueError("--output must be a direct child of the private quality --output-dir")
    else:
        output = output_dir / "quality-regression.json"
    if output.name in {"checkpoint.json", ".quality-regression.lock", "answers"}:
        raise ValueError("--output conflicts with a reserved quality artifact path")
    if os.path.lexists(output):
        raise ValueError("quality output must not already exist")
    return output


def _self_test_output_preflight() -> None:
    from contextlib import redirect_stderr
    from io import StringIO
    from unittest.mock import patch

    with tempfile.TemporaryDirectory(prefix="quality-preflight-test-") as temp:
        root = Path(temp).resolve()
        for index, name in enumerate(("checkpoint.json", ".quality-regression.lock", "answers", "../outside.json", "commercial_budget_decision.txt")):
            run = root / f"run-{index}"
            argv = [
                "quality", "--layer", "execution", "--case-id", "commercial_budget_decision",
                "--output-dir", str(run), "--output", str(run / name),
            ]
            if name == "commercial_budget_decision.txt":
                argv.extend(["--answer-dir", str(run)])
            with patch.object(sys, "argv", argv), patch(__name__ + ".verify_active_install", return_value={}), \
                 patch.object(execution, "run_case") as model_call, redirect_stderr(StringIO()):
                status = main()
            if status != 2 or model_call.called:
                raise AssertionError(f"invalid output must fail before any model call: {name}")


def _self_test_orchestration_effort() -> None:
    from contextlib import redirect_stdout
    from io import StringIO
    from unittest.mock import patch
    import evidence_metadata
    from live_runtime import fake_codex_executor

    original_routing, original_execution, original_judge = routing.run_case, execution.run_case, judge.run_case
    original_command_value = evidence_metadata.command_value
    observed: list[tuple[str, Any]] = []

    def fake_command_value(command):
        if command == ["codex", "--version"]:
            return "codex fake-self-test"
        return original_command_value(command)

    def fake_routing(case, *args, **kwargs):
        observed.append(("selection", kwargs.get("reasoning_effort")))
        payload = json.dumps({"selected_skills": case["expected"], "reason": "fake"})
        return original_routing(case, *args, **kwargs, executor=fake_codex_executor(payload))

    def fake_execution(case, **kwargs):
        observed.append(("execution", kwargs.get("reasoning_effort")))
        return original_execution(case, **kwargs, executor=fake_codex_executor("fake generated answer"))

    def fake_judge(case, rubric, *args, **kwargs):
        observed.append(("calibration" if case.get("expected_pass") is False else "judge", kwargs.get("reasoning_effort")))
        score = 0 if case.get("expected_pass") is False else 4
        payload = json.dumps({"scores": {name: score for name in rubric["dimensions"]}, "hard_failures": [], "summary": "fake"})
        return original_judge(case, rubric, *args, **kwargs, executor=fake_codex_executor(payload))

    with tempfile.TemporaryDirectory(prefix="quality-effort-test-") as temp:
        argv = ["quality", "--reasoning-effort", "high", "--output-dir", str(Path(temp) / "run")]
        with patch.object(sys, "argv", argv), patch(__name__ + ".verify_active_install", return_value={}), \
             patch.object(evidence_metadata, "command_value", side_effect=fake_command_value), \
             patch.object(routing, "run_case", side_effect=fake_routing), \
             patch.object(execution, "run_case", side_effect=fake_execution), \
             patch.object(judge, "run_case", side_effect=fake_judge), redirect_stdout(StringIO()):
            status = main()
        report = json.loads((Path(temp) / "run/quality-regression.json").read_text())
        if status != 0 or len(observed) != 50 or any(effort != "high" for _, effort in observed):
            raise AssertionError(f"full orchestration effort propagation failed: {status}, {observed}")
        if {layer for layer, _ in observed} != set(LAYERS) or report["metadata"]["reasoning_effort"] != "high":
            raise AssertionError("all layer requests and metadata must preserve high effort")
        if report["metadata"]["codex_version"] != "codex fake-self-test":
            raise AssertionError("fake orchestration must not query a real Codex CLI version")


def _expect_error(exc_type: type[BaseException], fn: Callable[[], Any], message: str) -> None:
    try:
        fn()
    except exc_type:
        return
    raise AssertionError(message)


def _self_test_provider_and_budget() -> None:
    safe_provider_config = [
        'model_provider="local"',
        'model_providers.local.name="local"',
        'model_providers.local.base_url="http://127.0.0.1:8317/v1"',
        'model_providers.local.wire_api="responses"',
        "model_providers.local.requires_openai_auth=true",
    ]
    if validate_codex_config_overrides(safe_provider_config) != safe_provider_config:
        raise AssertionError("safe isolated provider overrides changed during validation")
    for unsafe_override in (
        'openai_api_key="secret"',
        'model_providers.local.base_url="http://user:pass@127.0.0.1/v1"',
        'model_provider="local"=extra',
    ):
        _expect_error(
            ValueError,
            lambda ov=unsafe_override: validate_codex_config_overrides([ov]),
            f"unsafe isolated provider override must fail: {unsafe_override}",
        )

    selection_count = len(routing.load_cases(routing.DEFAULT_CASES, []))
    execution_count = len(execution.load_cases(execution.DEFAULT_CASES, []))
    calibration_count = len(
        [
            case
            for case in judge.load_contract(judge.DEFAULT_CASES, judge.DEFAULT_RUBRIC)[0]
            if case.get("expected_pass") is False
        ]
    )
    calls = planned_model_calls(
        selection_count, execution_count, execution_count, calibration_count,
        repeat=1, boundary_repeat=0,
    )
    if (selection_count, execution_count, calibration_count, calls) != (22, 9, 10, 50):
        raise AssertionError(
            "fixture-derived full plan must remain 22 selection / 9 execution / "
            f"9 judge / 10 calibration / 50 calls, got "
            f"{selection_count}/{execution_count}/{execution_count}/{calibration_count}/{calls}"
        )
    if calls > DEFAULT_MAX_MODEL_CALLS:
        raise AssertionError(f"fixture-derived default plan exceeds budget {DEFAULT_MAX_MODEL_CALLS}")
    if filter_known_cases([{"id": "a"}, {"id": "b"}], ["b"]) != [{"id": "b"}]:
        raise AssertionError("case selection self-test failed")
    bounded = planned_model_calls(1, 1, 1, 1, repeat=1, boundary_repeat=1)
    if bounded != 6:
        raise AssertionError(f"boundary worst-case budget should be explicit, got {bounded}")

    fake_time = [0.0]
    sleeps: list[float] = []

    def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        fake_time[0] += seconds

    pacer = ModelCallPacer(2.0, 30.0, 0.0, clock=lambda: fake_time[0], sleeper=fake_sleep)
    for _ in range(3):
        pacer.before_call()
    if pacer.calls_started != 3 or sleeps != [2.0, 2.0]:
        raise AssertionError(f"pacing must apply exactly between model calls: {pacer.calls_started}, {sleeps}")
    tight = ModelCallPacer(2.0, 2.0, 0.0, clock=lambda: 0.0, sleeper=fake_sleep)
    tight.before_call()
    _expect_error(TimeoutError, tight.before_call, "pacing must fail before sleeping past the total-time budget")


def _self_test_private_artifacts() -> None:
    with tempfile.TemporaryDirectory(prefix="quality-artifact-self-test-") as temp:
        root = Path(temp).resolve()
        run_id, run = create_private_run_directory(root / "runs")
        if not run_id.startswith("run-"):
            raise AssertionError(f"unexpected generated run id: {run_id}")
        for bad in (root / "outside.json", run / "checkpoint.json", run / ".quality-regression.lock", run / "answers"):
            _expect_error(ValueError, lambda b=bad: prepare_output_path(run, str(b)), f"invalid output must fail preflight: {bad}")
        if prepare_output_path(run, None) != run / "quality-regression.json":
            raise AssertionError("default output path changed")
        artifact = run / "artifact.json"
        write_private_text(artifact, "{}\n", overwrite=False)
        _expect_error(ValueError, lambda: prepare_output_path(run, str(artifact)), "existing output must fail preflight")
        if os.name != "nt":
            if run.stat().st_mode & 0o777 != 0o700:
                raise AssertionError("quality run directory must be mode 0700")
            if artifact.stat().st_mode & 0o777 != 0o600:
                raise AssertionError("quality artifact must be mode 0600")
        _expect_error(
            ValueError,
            lambda: write_private_text(artifact, "overwritten\n", overwrite=False),
            "quality answer/artifact overwrite must fail closed",
        )
        nonempty = ensure_private_directory(root / "nonempty")
        write_private_text(nonempty / "existing.txt", "existing\n")
        _expect_error(
            ValueError,
            lambda: ensure_private_directory(nonempty, require_empty=True),
            "explicit non-empty quality run directory must fail",
        )
        if os.name != "nt":
            _self_test_posix_symlinks(root, run)


def _self_test_posix_symlinks(root: Path, run: Path) -> None:
    real_parent = ensure_private_directory(root / "real-parent")
    linked_parent = root / "linked-parent"
    linked_parent.symlink_to(real_parent, target_is_directory=True)
    _expect_error(
        ValueError,
        lambda: ensure_private_directory(linked_parent / "escaped-child"),
        "quality directory with a symlink ancestor must fail",
    )
    if (real_parent / "escaped-child").exists():
        raise AssertionError("symlink-ancestor rejection must happen before creating descendants")
    regular_target = run / "regular-target.txt"
    write_private_text(regular_target, "target\n")
    linked_target = run / "linked-target.txt"
    linked_target.symlink_to(regular_target)
    _expect_error(
        ValueError,
        lambda: write_private_text(linked_target, "replacement\n"),
        "private writer must reject an existing symlink target",
    )


def self_test() -> None:
    _self_test_output_preflight()
    _self_test_orchestration_effort()
    _self_test_provider_and_budget()
    _self_test_private_artifacts()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Exit codes: 0 passed, 1 quality mismatch, 2 setup or runtime failure.",
    )
    parser.add_argument("--layer", action="append", choices=LAYERS, default=[])
    parser.add_argument("--case-id", action="append", default=[])
    parser.add_argument("--selection-cases", default=str(routing.DEFAULT_CASES))
    parser.add_argument("--execution-cases", default=str(execution.DEFAULT_CASES))
    parser.add_argument("--judge-rubric", default=str(judge.DEFAULT_RUBRIC))
    parser.add_argument("--judge-schema", default=str(judge.DEFAULT_SCHEMA))
    parser.add_argument("--calibration-cases", default=str(judge.DEFAULT_CASES))
    parser.add_argument("--answer-dir")
    parser.add_argument(
        "--output-dir",
        help="New empty run directory; omitted creates a unique private directory under eval/answers",
    )
    parser.add_argument("--output")
    parser.add_argument("--install-root")
    parser.add_argument("--model")
    parser.add_argument("--reasoning-effort", choices=["low", "medium", "high", "xhigh"], default="medium")
    parser.add_argument("--selection-model")
    parser.add_argument("--execution-model")
    parser.add_argument("--execution-backend", choices=["exec", "app-server"], default="exec")
    parser.add_argument("--judge-model")
    parser.add_argument("--codex-config", action="append", default=[])
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--boundary-repeat", type=int, default=0)
    parser.add_argument("--boundary-margin", type=int, default=1)
    parser.add_argument("--max-model-calls", type=int, default=DEFAULT_MAX_MODEL_CALLS)
    parser.add_argument("--max-total-seconds", type=int, default=3600)
    parser.add_argument("--inter-call-delay", type=float, default=0.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    return parser


def _validate_run_options(args: argparse.Namespace) -> tuple[list[str], list[str], dict[str, str | None]]:
    layers = args.layer or (list(LAYERS[:3]) if args.case_id else list(LAYERS))
    if args.repeat < 1 or args.boundary_repeat < 0 or args.boundary_margin < 0:
        raise ValueError("repeat must be >= 1; boundary controls must be >= 0")
    if args.repeat > 1 and args.boundary_repeat:
        raise ValueError("use either explicit --repeat or --boundary-repeat, not both")
    if args.max_model_calls < 0 or args.max_total_seconds <= 0 or args.timeout <= 0:
        raise ValueError("budgets and timeout must be positive")
    if args.inter_call_delay < 0 or args.inter_call_delay > 60:
        raise ValueError("inter-call-delay must be between 0 and 60 seconds")
    codex_config = validate_codex_config_overrides(args.codex_config)
    models = {
        "selection": args.selection_model or args.model,
        "execution": args.execution_model or args.model,
        "judge": args.judge_model or args.model,
    }
    if "execution" in layers and args.execution_backend == "app-server" and not models["execution"]:
        raise ValueError("App Server execution requires an explicit model")
    return layers, codex_config, models


def _load_selected_cases(
    args: argparse.Namespace,
    layers: list[str],
    paths: dict[str, Path],
) -> dict[str, Any]:
    selection_all = routing.load_cases(paths["selection"], [])
    execution_all = execution.load_cases(paths["execution"], [])
    selection_cases = filter_known_cases(selection_all, args.case_id)
    execution_cases = filter_known_cases(execution_all, args.case_id)
    if args.case_id:
        active_ids: set[str] = set()
        if "selection" in layers:
            active_ids.update(case["id"] for case in selection_all)
        if "execution" in layers or "judge" in layers:
            active_ids.update(case["id"] for case in execution_all)
        missing = sorted(set(args.case_id) - active_ids)
        if missing:
            raise ValueError(f"unknown quality-regression cases for selected layers: {', '.join(missing)}")

    rubric: dict[str, Any] | None = None
    if "judge" in layers or "calibration" in layers:
        _, rubric = judge.load_contract(paths["execution"], paths["rubric"])
        json.loads(paths["schema"].read_text(encoding="utf-8"))
    judge_cases = execution_cases if "judge" in layers else []
    calibration_cases: list[dict[str, Any]] = []
    if "calibration" in layers:
        calibration_all, _ = judge.load_contract(paths["calibration"], paths["rubric"])
        calibration_cases = [case for case in calibration_all if case.get("expected_pass") is False]
        if not calibration_cases:
            raise ValueError("calibration suite must contain expected-fail cases")
    call_plan = planned_model_calls(
        len(selection_cases) if "selection" in layers else 0,
        len(execution_cases) if "execution" in layers else 0,
        len(judge_cases),
        len(calibration_cases),
        repeat=args.repeat,
        boundary_repeat=args.boundary_repeat,
    )
    if call_plan > args.max_model_calls:
        raise ValueError(f"worst-case model calls {call_plan} exceed budget {args.max_model_calls}")
    return {
        "selection": selection_cases,
        "execution": execution_cases,
        "judge": judge_cases,
        "calibration": calibration_cases,
        "rubric": rubric,
        "call_plan": call_plan,
    }


def _build_regression_plan(
    args: argparse.Namespace,
    layers: list[str],
    selected: dict[str, Any],
    models: dict[str, str | None],
    codex_config: list[str],
) -> dict[str, Any]:
    manifest = load_manifest()
    if "selection" in layers:
        skill_names = [skill["name"] for skill in manifest["skills"]]
    else:
        skill_names = sorted({case["skill"] for case in selected["execution"]})
    active_install = verify_active_install(
        install_root=Path(args.install_root) if args.install_root else None,
        skill_names=skill_names,
    )
    return {
        "layers": layers,
        "execution_backend": args.execution_backend,
        "selected_case_ids": {
            "selection": [case["id"] for case in selected["selection"]] if "selection" in layers else [],
            "execution": [case["id"] for case in selected["execution"]] if "execution" in layers else [],
            "judge": [case["id"] for case in selected["judge"]],
            "calibration": [case["id"] for case in selected["calibration"]],
        },
        "worst_case_model_calls": selected["call_plan"],
        "max_model_calls": args.max_model_calls,
        "max_total_seconds": args.max_total_seconds,
        "repeat": args.repeat,
        "boundary_repeat": args.boundary_repeat,
        "inter_call_delay_seconds": args.inter_call_delay,
        "reasoning_effort": args.reasoning_effort,
        "models": models,
        "codex_config_override_keys": [value.split("=", 1)[0] for value in codex_config],
        "codex_config_overrides_sha256": sha256_text(
            json.dumps(codex_config, ensure_ascii=True, separators=(",", ":"))
        ),
        "active_install": active_install,
    }


def _prepare_run_workspace(
    args: argparse.Namespace,
    layers: list[str],
    execution_cases: list[dict[str, Any]],
) -> tuple[str, Path, Path, Path, Path]:
    if args.output_dir:
        output_dir = ensure_private_directory(Path(args.output_dir).expanduser(), require_empty=True)
        run_id = f"explicit-{secrets.token_hex(8)}"
    else:
        run_id, output_dir = create_private_run_directory(DEFAULT_OUTPUT_ROOT)
    if args.answer_dir:
        answer_dir = ensure_private_directory(
            Path(args.answer_dir).expanduser(),
            require_empty="execution" in layers,
        )
    else:
        answer_dir = ensure_private_directory(output_dir / "answers")
    output = prepare_output_path(output_dir, args.output)
    if "execution" in layers and output in {answer_dir / f"{case['id']}.txt" for case in execution_cases}:
        raise ValueError("--output conflicts with a planned generated answer")
    lock_path = output_dir / ".quality-regression.lock"
    write_private_text(lock_path, run_id + "\n", overwrite=False)
    return run_id, output_dir, answer_dir, output, lock_path


def _run_selection_layer(
    cases: list[dict[str, Any]],
    *,
    model: str | None,
    codex_config: list[str],
    reasoning_effort: str,
    pacer: ModelCallPacer,
    remaining_timeout: Callable[[], int],
    results: list[dict[str, Any]],
    checkpoint: Callable[[str], None],
) -> int:
    calls = 0
    for case in cases:
        pacer.before_call()
        results.append(
            routing.run_case(
                case,
                routing.DEFAULT_SCHEMA,
                model,
                remaining_timeout(),
                config_overrides=codex_config,
                reasoning_effort=reasoning_effort,
            )
        )
        calls += 1
        checkpoint(f"selection:{case['id']}")
    return calls


def _run_execution_layer(
    cases: list[dict[str, Any]],
    answer_dir: Path,
    *,
    model: str | None,
    backend: str,
    codex_config: list[str],
    reasoning_effort: str,
    pacer: ModelCallPacer,
    remaining_timeout: Callable[[], int],
    results: list[dict[str, Any]],
    checkpoint: Callable[[str], None],
) -> int:
    calls = 0
    for case in cases:
        pacer.before_call()
        result = execution.run_case(
            case,
            model=model,
            timeout=remaining_timeout(),
            config_overrides=codex_config,
            reasoning_effort=reasoning_effort,
            backend=backend,
        )
        calls += 1
        if result["generated"]:
            answer_path = answer_dir / f"{case['id']}.txt"
            write_private_text(answer_path, result.pop("answer").rstrip() + "\n", overwrite=False)
            result["answer_path"] = str(answer_path)
            result["answer_sha256"] = sha256_text(answer_path.read_text(encoding="utf-8"))
        results.append(result)
        checkpoint(f"execution:{case['id']}")
    return calls


def _run_judge_layer(
    cases: list[dict[str, Any]],
    rubric: dict[str, Any],
    answer_dir: Path,
    schema_path: Path,
    *,
    layers: list[str],
    generated_ids: set[str],
    args: argparse.Namespace,
    model: str | None,
    codex_config: list[str],
    pacer: ModelCallPacer,
    remaining_timeout: Callable[[], int],
    results: list[dict[str, Any]],
    checkpoint: Callable[[str], None],
) -> int:
    calls = 0
    for case in cases:
        answer_path = answer_dir / f"{case['id']}.txt"
        generated_in_this_run = "execution" not in layers or case["id"] in generated_ids
        if not generated_in_this_run or not answer_path.is_file():
            results.append(
                {
                    "id": case["id"],
                    "domain": case["domain"],
                    "passed": False,
                    "error": f"missing generated answer: {answer_path}",
                    "attempts": [],
                }
            )
            checkpoint(f"judge:{case['id']}")
            continue
        answer_path = judge.resolve_answer({"id": case["id"]}, answer_dir)
        result = judge.run_case(
            case,
            rubric,
            case["prompt"],
            answer_path.read_text(encoding="utf-8"),
            schema_path,
            args.timeout,
            model,
            repeat=args.repeat,
            boundary_repeat=args.boundary_repeat,
            boundary_margin=args.boundary_margin,
            config_overrides=codex_config,
            reasoning_effort=args.reasoning_effort,
            timeout_provider=remaining_timeout,
            before_attempt=pacer.before_call,
        )
        calls += len(result["attempts"])
        results.append(result)
        checkpoint(f"judge:{case['id']}")
    return calls


def _run_calibration_layer(
    cases: list[dict[str, Any]],
    rubric: dict[str, Any],
    schema_path: Path,
    *,
    args: argparse.Namespace,
    model: str | None,
    codex_config: list[str],
    pacer: ModelCallPacer,
    remaining_timeout: Callable[[], int],
    results: list[dict[str, Any]],
    checkpoint: Callable[[str], None],
) -> int:
    calls = 0
    prompt_catalog = judge.load_prompt_catalogs()
    for case in cases:
        answer_path = judge.resolve_answer(case, None)
        result = judge.run_case(
            case,
            rubric,
            judge.resolve_prompt(case, prompt_catalog),
            answer_path.read_text(encoding="utf-8"),
            schema_path,
            args.timeout,
            model,
            repeat=args.repeat,
            boundary_repeat=args.boundary_repeat,
            boundary_margin=args.boundary_margin,
            config_overrides=codex_config,
            reasoning_effort=args.reasoning_effort,
            timeout_provider=remaining_timeout,
            before_attempt=pacer.before_call,
        )
        calls += len(result["attempts"])
        results.append(result)
        checkpoint(f"calibration:{case['id']}")
    return calls


def _write_regression_summary(
    *,
    run_id: str,
    plan: dict[str, Any],
    layers: list[str],
    selected: dict[str, Any],
    paths: dict[str, Path],
    answer_dir: Path,
    output: Path,
    lock_path: Path,
    started: float,
    calls_used: int,
    args: argparse.Namespace,
    layer_results: dict[str, list[dict[str, Any]]],
    checkpoint: Callable[[str, str], None],
) -> int:
    selection_results = layer_results["selection"]
    execution_results = layer_results["execution"]
    judge_results = layer_results["judge"]
    calibration_results = layer_results["calibration"]
    generated_ids = {result["id"] for result in execution_results if result.get("generated")}
    evidence_answer_ids = (
        {case["id"] for case in selected["judge"]} if "execution" not in layers else generated_ids
    )
    answer_inputs = {
        f"answer:{case['id']}": answer_dir / f"{case['id']}.txt"
        for case in selected["judge"]
        if case["id"] in evidence_answer_ids and (answer_dir / f"{case['id']}.txt").is_file()
    }
    calibration_answer_inputs = {
        f"calibration_answer:{case['id']}": judge.resolve_answer(case, None)
        for case in selected["calibration"]
    }
    runtime_errors = [
        result
        for result in [*selection_results, *execution_results, *judge_results, *calibration_results]
        if "error" in result
    ]
    quality_failures = [
        result["id"]
        for result in [*selection_results, *judge_results, *calibration_results]
        if not result.get("passed") and "error" not in result
    ]
    summary = {
        "schema_version": 1,
        "run_id": run_id,
        "metadata": build_evidence_metadata(
            "quality-regression",
            {
                "manifest": ROOT / "skill-pack.json",
                "selection_cases": paths["selection"],
                "execution_cases": paths["execution"],
                "judge_rubric": paths["rubric"],
                "judge_schema": paths["schema"],
                "judge_calibration_cases": paths["calibration"],
                "judge_prompt_commerce": ROOT / "eval/cases.json",
                "judge_prompt_marketing": ROOT / "eval/marketing/cases.json",
                **answer_inputs,
                **calibration_answer_inputs,
            },
            include_codex=True,
            requested_model=args.model,
            reasoning_effort=args.reasoning_effort,
            extra={"plan": plan, "actual_model_calls": calls_used, "run_id": run_id},
        ),
        "passed": not runtime_errors and not quality_failures,
        "model_calls": calls_used,
        "duration_seconds": round(time.monotonic() - started, 3),
        "runtime_errors": [result["id"] for result in runtime_errors],
        "quality_failures": quality_failures,
        "selection": selection_results,
        "execution": execution_results,
        "judge": judge_results,
        "calibration": calibration_results,
    }
    write_private_text(
        output,
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        overwrite=False,
    )
    checkpoint("completed", "passed" if summary["passed"] else "failed")
    lock_path.unlink()
    print(f"quality regression artifact: {output}")
    print(
        json.dumps(
            {key: summary[key] for key in ("passed", "model_calls", "runtime_errors", "quality_failures")},
            ensure_ascii=False,
        )
    )
    if runtime_errors:
        return 2
    return 0 if summary["passed"] else 1


def _execute_regression_run(args: argparse.Namespace) -> int:
    layers, codex_config, models = _validate_run_options(args)
    paths = {
        "selection": Path(args.selection_cases).expanduser().resolve(),
        "execution": Path(args.execution_cases).expanduser().resolve(),
        "rubric": Path(args.judge_rubric).expanduser().resolve(),
        "schema": Path(args.judge_schema).expanduser().resolve(),
        "calibration": Path(args.calibration_cases).expanduser().resolve(),
    }
    selected = _load_selected_cases(args, layers, paths)
    plan = _build_regression_plan(args, layers, selected, models, codex_config)
    if args.dry_run:
        print(json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    run_id, output_dir, answer_dir, output, lock_path = _prepare_run_workspace(
        args, layers, selected["execution"]
    )
    started = time.monotonic()
    pacer = ModelCallPacer(args.inter_call_delay, args.max_total_seconds, started)
    calls_used = 0
    layer_results: dict[str, list[dict[str, Any]]] = {
        "selection": [], "execution": [], "judge": [], "calibration": [],
    }
    checkpoint_path = output_dir / "checkpoint.json"

    def checkpoint(stage: str, status: str = "running") -> None:
        payload = {
            "schema_version": 1, "run_id": run_id, "status": status, "stage": stage,
            "plan": plan, "model_calls": calls_used,
            "duration_seconds": round(time.monotonic() - started, 3), **layer_results,
        }
        write_private_text(checkpoint_path, json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")

    def remaining_timeout() -> int:
        remaining = args.max_total_seconds - (time.monotonic() - started)
        if remaining <= 0:
            raise TimeoutError("max-total-seconds exhausted before next model call")
        return max(1, min(args.timeout, int(remaining)))

    checkpoint("initialized")
    if "selection" in layers:
        calls_used += _run_selection_layer(
            selected["selection"], model=models["selection"], codex_config=codex_config,
            reasoning_effort=args.reasoning_effort, pacer=pacer, remaining_timeout=remaining_timeout,
            results=layer_results["selection"], checkpoint=checkpoint,
        )
    if "execution" in layers:
        calls_used += _run_execution_layer(
            selected["execution"], answer_dir, model=models["execution"], backend=args.execution_backend,
            codex_config=codex_config, reasoning_effort=args.reasoning_effort, pacer=pacer,
            remaining_timeout=remaining_timeout, results=layer_results["execution"], checkpoint=checkpoint,
        )
    if "judge" in layers:
        assert selected["rubric"] is not None
        generated_ids = {r["id"] for r in layer_results["execution"] if r.get("generated")}
        calls_used += _run_judge_layer(
            selected["judge"], selected["rubric"], answer_dir, paths["schema"],
            layers=layers, generated_ids=generated_ids, args=args, model=models["judge"],
            codex_config=codex_config, pacer=pacer, remaining_timeout=remaining_timeout,
            results=layer_results["judge"], checkpoint=checkpoint,
        )
    if "calibration" in layers:
        assert selected["rubric"] is not None
        calls_used += _run_calibration_layer(
            selected["calibration"], selected["rubric"], paths["schema"],
            args=args, model=models["judge"], codex_config=codex_config, pacer=pacer,
            remaining_timeout=remaining_timeout, results=layer_results["calibration"], checkpoint=checkpoint,
        )
    if pacer.calls_started != calls_used:
        raise ValueError(f"model-call pacing count {pacer.calls_started} does not match executed calls {calls_used}")
    return _write_regression_summary(
        run_id=run_id, plan=plan, layers=layers, selected=selected, paths=paths,
        answer_dir=answer_dir, output=output, lock_path=lock_path, started=started,
        calls_used=calls_used, args=args, layer_results=layer_results, checkpoint=checkpoint,
    )


def main() -> int:
    args = _build_parser().parse_args()
    try:
        if args.self_test:
            self_test()
            print("quality regression orchestrator self-test passed")
            return 0
        return _execute_regression_run(args)
    except (
        OSError, ValueError, KeyError, TypeError, TimeoutError,
        json.JSONDecodeError, subprocess.TimeoutExpired,
    ) as exc:
        print(f"run_quality_regression error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import json
import random
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from test_support import ROOT  # noqa: F401

from reverse_craft.case_store import (
    add_evidence,
    add_finding,
    add_path,
    case_dir,
    init_case,
    render_report,
    seal_case,
    validate_case,
)
from reverse_craft.case_validation import event_material
from reverse_craft.common import ReverseCraftError, canonical_json, sha256_bytes


@dataclass
class CaseOracle:
    case_id: str
    directory: Path
    evidence_ids: list[str] = field(default_factory=list)
    copied_evidence_ids: list[str] = field(default_factory=list)
    findings: dict[str, str] = field(default_factory=dict)
    path_ids: list[str] = field(default_factory=list)
    event_count: int = 1
    sealed: bool = False
    report_index: int = 0


def _assert_case_matches_oracle(
    case: unittest.TestCase,
    oracle: CaseOracle,
    home: str,
    label: str,
) -> None:
    result = validate_case(oracle.case_id, home)
    case.assertTrue(result["valid"], f"{label}: unexpected errors {result['errors']}")
    case.assertEqual(result["counts"]["evidence"], len(oracle.evidence_ids), label)
    case.assertEqual(result["counts"]["findings"], len(oracle.findings), label)
    case.assertEqual(result["counts"]["paths"], len(oracle.path_ids), label)
    case_doc = json.loads((oracle.directory / "case.json").read_text(encoding="utf-8"))
    case.assertEqual(case_doc["event_count"], oracle.event_count, label)
    case.assertEqual(case_doc["state"], "sealed" if oracle.sealed else "open", label)
    events = (oracle.directory / "events.ndjson").read_text(encoding="utf-8").splitlines()
    case.assertEqual(len(events), oracle.event_count, label)
    last_event = json.loads(events[-1])
    case.assertEqual(case_doc["last_event_hash"], last_event["event_hash"], label)


def _step_add_evidence(
    rng: random.Random,
    oracle: CaseOracle,
    artifacts_dir: Path,
    home: str,
    step: int,
) -> None:
    sample = artifacts_dir / f"artifact-{oracle.case_id}-{step}.bin"
    payload = bytes(rng.getrandbits(8) for _ in range(rng.randint(8, 48)))
    sample.write_bytes(payload)
    external = rng.random() < 0.25
    receipt = add_evidence(
        oracle.case_id,
        str(sample),
        "binary",
        note=f"step-{step}",
        external=external,
        home=home,
    )
    ev_id = receipt["evidence"]["id"]
    oracle.evidence_ids.append(ev_id)
    if not external:
        oracle.copied_evidence_ids.append(ev_id)
    oracle.event_count += 1


def _step_add_finding(
    rng: random.Random,
    oracle: CaseOracle,
    home: str,
    step: int,
) -> None:
    status = rng.choice(["hypothesis", "supported", "confirmed", "refuted"])
    severity = rng.choice(["info", "low", "medium", "high", "critical"])
    confidence = "high" if status == "confirmed" else rng.choice(["low", "medium", "high"])
    if status in {"supported", "confirmed"} and not oracle.evidence_ids:
        status = "hypothesis"
    refs = (
        rng.sample(oracle.evidence_ids, k=rng.randint(1, min(2, len(oracle.evidence_ids))))
        if oracle.evidence_ids and (status in {"supported", "confirmed"} or rng.random() < 0.5)
        else []
    )
    receipt = add_finding(
        oracle.case_id,
        f"Finding {step}",
        severity,
        status,
        refs,
        reproduction="deterministic replay" if status == "confirmed" else None,
        confidence=confidence,
        home=home,
    )
    oracle.findings[receipt["finding"]["id"]] = status
    oracle.event_count += 1


def _step_add_path(
    rng: random.Random,
    oracle: CaseOracle,
    home: str,
    step: int,
) -> None:
    if not oracle.findings:
        return
    non_refuted = [fid for fid, st in oracle.findings.items() if st != "refuted"]
    status = rng.choice(["hypothesis", "supported", "confirmed", "refuted"])
    pool = list(oracle.findings) if status == "refuted" else non_refuted
    if not pool:
        return
    refs = rng.sample(pool, k=rng.randint(1, min(2, len(pool))))
    receipt = add_path(
        oracle.case_id,
        f"Path {step}",
        refs,
        status=status,
        validation="replay ok",
        home=home,
    )
    oracle.path_ids.append(receipt["path"]["id"])
    oracle.event_count += 1


def _step_invalid_operation(
    case: unittest.TestCase,
    rng: random.Random,
    oracle: CaseOracle,
    sample_file: Path,
    home: str,
) -> None:
    if oracle.sealed:
        with case.assertRaises(ReverseCraftError):
            add_evidence(oracle.case_id, str(sample_file), "binary", home=home)
        return
    kind = rng.randrange(4)
    if kind == 0:
        with case.assertRaises(ReverseCraftError):
            add_finding(oracle.case_id, "bad", "high", "confirmed", ["E-9999"], home=home)
    elif kind == 1:
        with case.assertRaises(ReverseCraftError):
            add_finding(oracle.case_id, "bad", "high", "supported", [], home=home)
    elif kind == 2:
        refuted = [fid for fid, st in oracle.findings.items() if st == "refuted"]
        if refuted:
            with case.assertRaises(ReverseCraftError):
                add_path(oracle.case_id, "bad", [refuted[0]], status="supported", home=home)
        else:
            with case.assertRaises(ReverseCraftError):
                add_path(oracle.case_id, "bad", ["F-9999"], status="supported", home=home)
    else:
        existing_reports = sorted((oracle.directory / "reports").glob("*.md"))
        if existing_reports and rng.random() < 0.5:
            with case.assertRaises(ReverseCraftError):
                render_report(
                    oracle.case_id,
                    output=str(rng.choice(existing_reports)),
                    home=home,
                )
        else:
            with case.assertRaises(ReverseCraftError):
                render_report(
                    oracle.case_id,
                    output=str(oracle.directory / "case.json"),
                    home=home,
                )


def _tamper_copied_artifact(directory: Path) -> str:
    artifact = next((directory / "artifacts").iterdir())
    raw = artifact.read_bytes()
    artifact.write_bytes(bytes([raw[0] ^ 0xFF]) + raw[1:])
    return "same_length_artifact_bitflip"


def _tamper_prev_hash_chain(directory: Path) -> str:
    events_path = directory / "events.ndjson"
    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
    target = events[-1]
    forged_prev = "0" * 64
    material = event_material(
        target["seq"], target["at"], target["type"], target["data"], forged_prev
    )
    target["prev_hash"] = forged_prev
    target["event_hash"] = sha256_bytes(canonical_json(material))
    events_path.write_text("\n".join(json.dumps(item) for item in events) + "\n", encoding="utf-8")
    case_path = directory / "case.json"
    case_doc = json.loads(case_path.read_text(encoding="utf-8"))
    case_doc["last_event_hash"] = target["event_hash"]
    case_path.write_text(json.dumps(case_doc), encoding="utf-8")
    return "event_prev_hash_splice"


def _tamper_truncate_events(directory: Path) -> str:
    events_path = directory / "events.ndjson"
    lines = events_path.read_text(encoding="utf-8").splitlines()
    events_path.write_text("\n".join(lines[:-1]) + ("\n" if len(lines) > 1 else ""), encoding="utf-8")
    return "event_tail_truncation"


def _tamper_evidence_path_escape(directory: Path) -> str:
    evidence_path = directory / "evidence.json"
    doc = json.loads(evidence_path.read_text(encoding="utf-8"))
    doc["items"][0]["stored_path"] = "../case.json"
    doc["items"][0]["external_path"] = None
    evidence_path.write_text(json.dumps(doc), encoding="utf-8")
    return "evidence_path_escape"


def _tamper_seal_or_stray(directory: Path, sealed: bool) -> str:
    seal_path = directory / "seal.json"
    if sealed:
        doc = json.loads(seal_path.read_text(encoding="utf-8"))
        doc["manifest_sha256"] = "0" * 64
        seal_path.write_text(json.dumps(doc), encoding="utf-8")
        return "sealed_manifest_tamper"
    seal_path.write_text("{}\n", encoding="utf-8")
    return "open_case_stray_seal"


def _apply_random_tamper(rng: random.Random, oracle: CaseOracle) -> str:
    candidates: list[Any] = [
        lambda: _tamper_truncate_events(oracle.directory),
        lambda: _tamper_seal_or_stray(oracle.directory, oracle.sealed),
    ]
    if oracle.event_count >= 2:
        candidates.append(lambda: _tamper_prev_hash_chain(oracle.directory))
    if oracle.copied_evidence_ids:
        candidates.append(lambda: _tamper_copied_artifact(oracle.directory))
    if oracle.evidence_ids:
        candidates.append(lambda: _tamper_evidence_path_escape(oracle.directory))
    return rng.choice(candidates)()


class ForensicCaseDSTTests(unittest.TestCase):
    def test_seeded_100_seed_case_lifecycle_and_tamper_detection_dst(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            home = str(root / "home")
            artifacts_dir = root / "inputs"
            artifacts_dir.mkdir()
            fallback_sample = artifacts_dir / "fallback.bin"
            fallback_sample.write_bytes(b"fallback-fixture-data")

            for seed in range(1, 101):
                rng = random.Random(seed * 65537)
                route_id = rng.choice(["R0", "R1", "R3", "R9", "R21", "R41", "R44"])
                case_id = init_case(f"DST Case {seed}", "seeded dst scope", route_id, home)["case"][
                    "id"
                ]
                oracle = CaseOracle(case_id=case_id, directory=case_dir(case_id, home))

                for step in range(10):
                    action = rng.randrange(6)
                    if oracle.sealed:
                        _step_invalid_operation(self, rng, oracle, fallback_sample, home)
                    elif action == 0:
                        _step_add_evidence(rng, oracle, artifacts_dir, home, step)
                    elif action == 1:
                        _step_add_finding(rng, oracle, home, step)
                    elif action == 2:
                        _step_add_path(rng, oracle, home, step)
                    elif action == 3:
                        if rng.random() < 0.5:
                            render_report(case_id, home=home)
                        else:
                            oracle.report_index += 1
                            report_path = (
                                oracle.directory / "reports" / f"r-{oracle.report_index}.md"
                            )
                            render_report(case_id, output=str(report_path), home=home)
                        oracle.event_count += 1
                    elif action == 4:
                        _step_invalid_operation(self, rng, oracle, fallback_sample, home)
                    elif oracle.evidence_ids:
                        seal_case(case_id, home)
                        oracle.sealed = True
                        oracle.event_count += 1
                    else:
                        with self.assertRaises(ReverseCraftError):
                            seal_case(case_id, home)

                    _assert_case_matches_oracle(self, oracle, home, f"seed={seed} step={step}")

                tamper_kind = _apply_random_tamper(rng, oracle)
                tampered = validate_case(case_id, home)
                self.assertFalse(
                    tampered["valid"],
                    f"seed={seed}: tamper {tamper_kind} must fail validation",
                )
                self.assertTrue(
                    len(tampered["errors"]) >= 1,
                    f"seed={seed}: tamper {tamper_kind} must report errors",
                )


if __name__ == "__main__":
    unittest.main()

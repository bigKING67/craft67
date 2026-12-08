from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
from reverse_craft.common import (
    ReverseCraftError,
    canonical_json,
    safe_component,
    sha256_bytes,
)
from reverse_craft.setup_ops import _plan_digest, apply_plan, create_plan


class SecurityInvariantTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.artifact = self.root / "sample.bin"
        self.artifact.write_bytes(b"reverse-craft-fixture\x00\x01")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _new_case_with_graph(self) -> tuple[str, Path]:
        case_id = init_case("Invariant case", "offline fixture", "R0", str(self.home))["case"]["id"]
        evidence = add_evidence(case_id, str(self.artifact), "binary", home=str(self.home))[
            "evidence"
        ]
        finding = add_finding(
            case_id,
            "Confirmed fixture branch",
            "high",
            "confirmed",
            [evidence["id"]],
            reproduction="Replay local fixture",
            confidence="high",
            home=str(self.home),
        )["finding"]
        add_path(
            case_id,
            "Input to fixture branch",
            [finding["id"]],
            status="confirmed",
            validation="Clean replay succeeds",
            home=str(self.home),
        )
        return case_id, case_dir(case_id, str(self.home))

    def test_setup_rejects_expired_plan(self) -> None:
        plan_path = self.root / "expired-plan.json"
        create_plan("ios", str(plan_path), str(self.home))
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan["expires_at"] = "2000-01-01T00:00:00Z"
        plan["plan_sha256"] = _plan_digest(plan)
        plan_path.write_text(json.dumps(plan), encoding="utf-8")

        with self.assertRaisesRegex(ReverseCraftError, "expired"):
            apply_plan(str(plan_path), plan["plan_sha256"], True, str(self.home))

    @mock.patch("reverse_craft.setup_ops.subprocess.run")
    @mock.patch("reverse_craft.setup_ops.shutil.which")
    def test_setup_rejects_tampered_argv_even_with_matching_sha256(
        self,
        which: mock.Mock,
        run_mock: mock.Mock,
    ) -> None:
        binaries = {
            "brew": "/opt/homebrew/bin/brew",
            "apt-get": None,
            "winget": None,
            "git": "/usr/bin/git",
            "file": "/usr/bin/file",
            "openssl": "/usr/bin/openssl",
            "jq": None,
        }
        which.side_effect = lambda name: binaries.get(name)
        plan_path = self.root / "tampered-argv-plan.json"
        receipt = create_plan("core", str(plan_path), str(self.home))
        self.assertEqual(1, receipt["actions"])

        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan["actions"][0]["argv"] = ["/bin/sh", "-c", "true"]
        plan["plan_sha256"] = _plan_digest(plan)
        plan_path.write_text(json.dumps(plan), encoding="utf-8")

        with self.assertRaisesRegex(ReverseCraftError, "safe template"):
            apply_plan(str(plan_path), plan["plan_sha256"], True, str(self.home))
        run_mock.assert_not_called()

    def test_safe_component_rejects_traversal_hidden_and_metacharacters(self) -> None:
        self.assertEqual("case-01_ok.1", safe_component("case-01_ok.1", field="case id"))
        for bad in ("../outside", "sub/dir", ".hidden", "case;id", ""):
            with self.subTest(bad=bad), self.assertRaises(ReverseCraftError):
                safe_component(bad, field="case id")

    def test_event_stream_rejects_broken_prev_hash_even_with_valid_event_hash(self) -> None:
        case_id = init_case("Chain case", "offline fixture", "R0", str(self.home))["case"]["id"]
        add_evidence(case_id, str(self.artifact), "binary", home=str(self.home))
        directory = case_dir(case_id, str(self.home))
        events_path = directory / "events.ndjson"
        events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
        second = events[1]
        forged_prev = "0" * 64
        material = event_material(
            second["seq"], second["at"], second["type"], second["data"], forged_prev
        )
        second["prev_hash"] = forged_prev
        second["event_hash"] = sha256_bytes(canonical_json(material))
        events_path.write_text(
            "\n".join(json.dumps(item) for item in events) + "\n",
            encoding="utf-8",
        )
        case_path = directory / "case.json"
        case_doc = json.loads(case_path.read_text(encoding="utf-8"))
        case_doc["last_event_hash"] = second["event_hash"]
        case_path.write_text(json.dumps(case_doc), encoding="utf-8")

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn("event previous hash mismatch at 2", result["errors"])

    def test_case_validation_rejects_evidence_stored_path_escape(self) -> None:
        case_id, directory = self._new_case_with_graph()
        evidence_path = directory / "evidence.json"
        evidence_doc = json.loads(evidence_path.read_text(encoding="utf-8"))
        evidence_doc["items"][0]["stored_path"] = "../case.json"
        evidence_path.write_text(json.dumps(evidence_doc), encoding="utf-8")

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn("evidence path escapes case: E-0001", result["errors"])

    def test_case_validation_rejects_same_length_artifact_tampering(self) -> None:
        case_id, directory = self._new_case_with_graph()
        stored = next((directory / "artifacts").iterdir())
        original = stored.read_bytes()
        tampered = bytes([original[0] ^ 0xFF]) + original[1:]
        self.assertEqual(len(original), len(tampered))
        stored.write_bytes(tampered)

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn("evidence hash mismatch: E-0001", result["errors"])

    def test_case_validation_rejects_tampered_confirmed_finding_without_evidence(self) -> None:
        case_id, directory = self._new_case_with_graph()
        findings_path = directory / "findings.json"
        findings_doc = json.loads(findings_path.read_text(encoding="utf-8"))
        findings_doc["items"][0]["evidence_ids"] = []
        findings_path.write_text(json.dumps(findings_doc), encoding="utf-8")

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn("finding F-0001 lacks required evidence", result["errors"])

    def test_case_validation_rejects_tampered_path_citing_refuted_finding(self) -> None:
        case_id, directory = self._new_case_with_graph()
        refuted = add_finding(
            case_id,
            "Refuted branch",
            "info",
            "refuted",
            [],
            home=str(self.home),
        )["finding"]
        paths_path = directory / "paths.json"
        paths_doc = json.loads(paths_path.read_text(encoding="utf-8"))
        paths_doc["items"][0]["finding_ids"].append(refuted["id"])
        paths_path.write_text(json.dumps(paths_doc), encoding="utf-8")

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn(f"path P-0001 includes refuted findings: {refuted['id']}", result["errors"])

    def test_case_validation_rejects_sealed_case_manifest_tampering(self) -> None:
        case_id, directory = self._new_case_with_graph()
        seal_case(case_id, str(self.home))
        seal_path = directory / "seal.json"
        seal_doc = json.loads(seal_path.read_text(encoding="utf-8"))
        seal_doc["manifest_sha256"] = "0" * 64
        seal_path.write_text(json.dumps(seal_doc), encoding="utf-8")

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn("seal manifest mismatch", result["errors"])

    def test_case_validation_rejects_open_case_with_stray_seal_file(self) -> None:
        case_id, directory = self._new_case_with_graph()
        (directory / "seal.json").write_text("{}\n", encoding="utf-8")

        result = validate_case(case_id, str(self.home))
        self.assertFalse(result["valid"])
        self.assertIn("open case unexpectedly has seal.json", result["errors"])

    def test_render_report_preserves_prior_reports_and_blocks_overwrite(self) -> None:
        case_id, directory = self._new_case_with_graph()
        rendered_paths: list[Path] = []
        rendered_hashes: list[str] = []
        for idx in range(5):
            extra = self.root / f"extra-{idx}.bin"
            extra.write_bytes(f"extra-evidence-{idx}".encode())
            add_evidence(case_id, str(extra), "binary", home=str(self.home))
            report = render_report(case_id, home=str(self.home))
            report_path = Path(report["path"])
            rendered_paths.append(report_path)
            rendered_hashes.append(report["sha256"])
            self.assertTrue(
                validate_case(case_id, str(self.home))["valid"],
                f"default render #{idx + 1} broke case validation",
            )

        self.assertEqual(len(set(rendered_paths)), 5)
        self.assertEqual(rendered_paths[0], (directory / "reports" / "report.md").resolve())
        self.assertEqual(rendered_paths[1], (directory / "reports" / "report-0002.md").resolve())
        for path in rendered_paths:
            with self.assertRaisesRegex(ReverseCraftError, "already exists"):
                render_report(case_id, output=str(path), home=str(self.home))

        sealed = seal_case(case_id, str(self.home))
        self.assertTrue(sealed["valid"])
        self.assertEqual(len(set(rendered_hashes)), 5)


if __name__ == "__main__":
    unittest.main()

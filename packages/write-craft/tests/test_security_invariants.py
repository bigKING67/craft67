from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import eval_contracts, package_check, validate  # noqa: E402


def _valid_pack_payload() -> list[dict[str, object]]:
    files = [{"path": path} for path in sorted(package_check.REQUIRED_PATHS)]
    return [
        {
            "files": files,
            "entryCount": len(files),
            "unpackedSize": 1024,
        }
    ]


class WriteCraftSecurityInvariantsTests(unittest.TestCase):
    def test_package_check_rejects_bool_negative_dot_backslash_and_boundary_leaks(self) -> None:
        self.assertEqual(package_check.validate_pack(_valid_pack_payload()), [])

        # bool True and negative size must fail unpackedSize check.
        for bad_size in (True, False, -1, package_check.MAX_UNPACKED_BYTES + 1):
            payload = _valid_pack_payload()
            payload[0]["unpackedSize"] = bad_size
            errors = package_check.validate_pack(payload)
            self.assertTrue(any("unpacked package" in err for err in errors), (bad_size, errors))

        # Dot, nested dot, backslash, and NUL paths must fail unsafe path check.
        for bad_path in (".", "./.", "skills/write-craft/./SKILL.md", "skills\\write-craft\\SKILL.md", "a\x00b"):
            payload = _valid_pack_payload()
            payload[0]["files"] = [*payload[0]["files"], {"path": bad_path}]
            payload[0]["entryCount"] = len(payload[0]["files"])
            errors = package_check.validate_pack(payload)
            self.assertTrue(any("unsafe package path" in err for err in errors), (bad_path, errors))

        # Entry count over MAX_ENTRIES must fail.
        too_many = _valid_pack_payload()
        too_many[0]["files"] = [
            *too_many[0]["files"],
            *[{"path": f"skills/write-craft/extra-{i}.md"} for i in range(10)],
        ]
        too_many[0]["entryCount"] = len(too_many[0]["files"])
        self.assertTrue(any("entry count" in err for err in package_check.validate_pack(too_many)))

        # Missing required path must fail.
        missing = _valid_pack_payload()
        missing[0]["files"] = [item for item in missing[0]["files"] if item["path"] != "VERSION"]
        missing[0]["entryCount"] = len(missing[0]["files"])
        self.assertTrue(any("missing required paths" in err for err in package_check.validate_pack(missing)))

        # __pycache__ / .pyc leak must fail.
        cached = _valid_pack_payload()
        cached[0]["files"] = [*cached[0]["files"], {"path": "skills/write-craft/__pycache__/x.pyc"}]
        cached[0]["entryCount"] = len(cached[0]["files"])
        self.assertTrue(any("cache leaked" in err for err in package_check.validate_pack(cached)))

        # Out-of-boundary path must fail.
        leaked = _valid_pack_payload()
        leaked[0]["files"] = [*leaked[0]["files"], {"path": "scripts/validate.py"}]
        leaked[0]["entryCount"] = len(leaked[0]["files"])
        self.assertTrue(any("outside the public package boundary" in err for err in package_check.validate_pack(leaked)))

    def test_validate_json_and_baseline_and_fixture_containment(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wc-sec-") as raw:
            base = Path(raw).resolve()
            dup = base / "dup.json"
            dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                validate.read_json(dup)

        # Fixture resolution rejects absolute paths (even inside fixtures) and traversal.
        fixtures = sorted((ROOT / "evals" / "fixtures").glob("*"))
        self.assertTrue(fixtures)
        with self.assertRaisesRegex(eval_contracts.ContractError, "relative path"):
            eval_contracts.resolve_fixture(ROOT, str(fixtures[0].resolve()))
        with self.assertRaisesRegex(eval_contracts.ContractError, "must stay under evals/fixtures"):
            eval_contracts.resolve_fixture(ROOT, "evals/fixtures/../../VERSION")

        # Empty semantic facts must fail semantic_contract_errors.
        bad_sem = {
            "facts": [],
            "allowed_inferences": [],
            "forbidden_inferences": ["no guessing"],
            "reader_truths": [],
            "reader_misreadings": [],
            "unknowns": [],
        }
        self.assertTrue(
            any("facts must not be empty" in err for err in eval_contracts.semantic_contract_errors(bad_sem, "case"))
        )

        # Baseline integrity rejects non-independent contexts and candidate hash tamper.
        baseline_files = sorted((ROOT / "evals" / "baselines").glob("pi-v*.json"))
        self.assertTrue(baseline_files)
        baseline_path = baseline_files[-1]
        baseline_data = validate.read_json(baseline_path)

        bad_ctx = json.loads(json.dumps(baseline_data))
        bad_ctx["provenance"]["independent_contexts"] = False
        self.assertTrue(
            any("independent contexts" in err for err in validate.validate_baseline_integrity(baseline_path, bad_ctx))
        )

        bad_hash = json.loads(json.dumps(baseline_data))
        bad_hash["results"][0]["candidate_sha256"] = "0" * 64
        self.assertTrue(
            any("candidate hash mismatch" in err for err in validate.validate_baseline_integrity(baseline_path, bad_hash))
        )


if __name__ == "__main__":
    unittest.main()

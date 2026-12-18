from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from review_craft.workflow_proof import inspect_workflow_proof

from tests.support import make_target, run_cli


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _sample_handoff(
    head_sha: str,
    proof_artifacts: list[dict[str, str]],
    *,
    envelope_key: str = "kind",
) -> dict[str, object]:
    header: dict[str, object] = (
        {"schema_version": 2, "kind": "Handoff"}
        if envelope_key == "kind"
        else {envelope_key: "Handoff"}
    )
    return {
        **header,
        "task_ref": {"type": "local", "slug": "proof-demo"},
        "task_revision": 2,
        "code": {"branch": "main", "head": head_sha, "base": head_sha, "dirty": False},
        "readiness": "advisory_ready",
        "blockers": [],
        "unknowns": [],
        "guardrails_added": ["Added L2 import boundary rule"],
        "proof_summary": {
            "layers": {
                "static": {"passed": 1, "total": 1, "checks": ["lint"]},
                "integration": {"passed": 1, "total": 1, "checks": ["e2e"]},
            },
            "total_duration_seconds": 3.5,
            "non_hermetic_checks": [],
            "unit_only_warning": False,
        },
        "proof_artifacts": proof_artifacts,
        "merge_authorized": False,
    }


class WorkflowProofTests(unittest.TestCase):
    def test_clean_handoff_verifies_head_and_artifact_sha256_as_untrusted_advisory(self) -> None:
        temporary, repo = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        init_sha = _git(repo, "rev-parse", "HEAD")
        proof = repo / "docs/proof.txt"
        proof.parent.mkdir(parents=True, exist_ok=True)
        proof_bytes = b"verified deterministic invariant log\n"
        proof.write_bytes(proof_bytes)
        digest = hashlib.sha256(proof_bytes).hexdigest()
        _git(repo, "add", "docs/proof.txt")
        _git(repo, "commit", "-m", "Add proof artifact")
        head_sha = _git(repo, "rev-parse", "HEAD")

        _write_json(
            repo / ".workflow/tasks/local-proof-demo/handoff.json",
            _sample_handoff(head_sha, [{"path": "docs/proof.txt", "sha256": digest}]),
        )
        _git(repo, "add", ".workflow/tasks/local-proof-demo/handoff.json")
        _git(repo, "commit", "-m", "Add handoff")
        handoff_commit_head = _git(repo, "rev-parse", "HEAD")

        result = inspect_workflow_proof(repo, current_revision=head_sha, dirty=False)
        self.assertTrue(result["detected"])
        self.assertEqual(result["trust"], "UNTRUSTED_ADVISORY_CLAIMS")
        self.assertFalse(result["authoritative"])
        self.assertFalse(result["waivesCoverage"])
        self.assertFalse(result["waivesPriority"])
        self.assertEqual(result["warnings"], [])
        entry = result["handoffs"][0]
        self.assertEqual(entry["freshness"], "HEAD_MATCH_CLEAN")
        self.assertEqual(entry["guardrailsAdded"], ["Added L2 import boundary rule"])
        self.assertEqual(entry["proofArtifacts"][0]["status"], "MATCHED")
        self.assertFalse(entry["proofSummary"]["unitOnlyWarning"])

        committed_handoff = inspect_workflow_proof(
            repo, current_revision=handoff_commit_head, dirty=False
        )
        self.assertEqual(committed_handoff["warnings"], [])
        self.assertEqual(committed_handoff["handoffs"][0]["freshness"], "HEAD_MATCH_CLEAN")

        rewound = inspect_workflow_proof(repo, current_revision=init_sha, dirty=False)
        self.assertEqual(rewound["handoffs"][0]["freshness"], "STALE_HEAD")

        (repo / "README.md").write_text("# Post-handoff code change\n", encoding="utf-8")
        _git(repo, "add", "README.md")
        _git(repo, "commit", "-m", "Modify non-task file after handoff")
        post_code_head = _git(repo, "rev-parse", "HEAD")

        stale = inspect_workflow_proof(repo, current_revision=post_code_head, dirty=False)
        self.assertEqual(stale["handoffs"][0]["freshness"], "STALE_HEAD")
        self.assertTrue(any("handoff_stale_head" in w for w in stale["warnings"]))

    def test_tampered_artifact_hostile_claims_and_dirty_worktree_emit_warnings(self) -> None:
        temporary, repo = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        proof = repo / "docs/proof.txt"
        proof.parent.mkdir(parents=True, exist_ok=True)
        proof.write_bytes(b"original\n")
        head_sha = _git(repo, "rev-parse", "HEAD")
        payload = _sample_handoff(
            head_sha,
            [
                {"path": "docs/proof.txt", "sha256": "0" * 64},
                {"path": "../escape.txt", "sha256": "a" * 64},
            ],
            envelope_key="record_type",
        )
        payload["merge_authorized"] = True
        payload["proof_summary"] = {
            "layers": {"unit": {"passed": 1, "total": 1, "checks": ["pytest"]}},
            "total_duration_seconds": 1.2,
            "non_hermetic_checks": ["live_api"],
            "unit_only_warning": True,
        }
        _write_json(repo / ".workflow/tasks/local-tamper/handoff.json", payload)

        result = inspect_workflow_proof(repo, current_revision=head_sha, dirty=True)
        entry = result["handoffs"][0]
        self.assertEqual(entry["freshness"], "HEAD_MATCH_DIRTY")
        statuses = {row["path"]: row["status"] for row in entry["proofArtifacts"]}
        self.assertEqual(statuses["docs/proof.txt"], "HASH_MISMATCH")
        self.assertEqual(statuses["../escape.txt"], "PATH_REJECTED")
        for expected in (
            "handoff_claimed_merge_authorized",
            "handoff_worktree_dirty",
            "proof_artifact_integrity_failed",
            "unit_only_proof_warning",
            "non_hermetic_checks_present",
        ):
            self.assertTrue(
                any(expected in w for w in result["warnings"]),
                f"missing warning {expected} in {result['warnings']}",
            )

    def test_symlinks_in_workflow_handoff_or_proof_artifact_are_rejected(self) -> None:
        temporary, repo = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as external_td:
            outside = Path(external_td) / "secret.txt"
            outside.write_text('{"record_type":"Handoff"}\n', encoding="utf-8")
            head_sha = _git(repo, "rev-parse", "HEAD")

            symlink_dir = repo / ".workflow/tasks/sym-handoff"
            symlink_dir.mkdir(parents=True, exist_ok=True)
            os.symlink(outside, symlink_dir / "handoff.json")

            real_dir = repo / ".workflow/tasks/sym-artifact"
            real_dir.mkdir(parents=True, exist_ok=True)
            os.symlink(outside, repo / "linked.txt")
            _write_json(
                real_dir / "handoff.json",
                _sample_handoff(
                    head_sha,
                    [
                        {
                            "path": "linked.txt",
                            "sha256": hashlib.sha256(outside.read_bytes()).hexdigest(),
                        }
                    ],
                ),
            )

            result = inspect_workflow_proof(repo, current_revision=head_sha, dirty=False)
            self.assertTrue(any("symlink_rejected" in w for w in result["warnings"]))
            self.assertEqual(len(result["handoffs"]), 1)
            self.assertEqual(
                result["handoffs"][0]["proofArtifacts"][0]["status"], "SYMLINK_REJECTED"
            )

    def test_cli_workflow_proof_and_preflight_surface_advisory_without_mutating_repo(self) -> None:
        temporary, repo = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as out_td:
            out_root = Path(out_td) / "runs"

            clean_pre = run_cli(
                "preflight", "--target", str(repo), "--output-root", str(out_root)
            )
            self.assertEqual(clean_pre.returncode, 0, clean_pre.stderr)
            self.assertNotIn("workflowProof", json.loads(clean_pre.stdout))

            head_sha = _git(repo, "rev-parse", "HEAD")
            _write_json(
                repo / ".workflow/tasks/local-cli/handoff.json",
                _sample_handoff(head_sha, []),
            )
            before_status = _git(repo, "status", "--porcelain")

            cli_out = run_cli("workflow-proof", "--target", str(repo))
            self.assertEqual(cli_out.returncode, 0, cli_out.stderr)
            parsed = json.loads(cli_out.stdout)
            self.assertTrue(parsed["detected"])
            self.assertFalse(parsed["authoritative"])
            self.assertEqual(parsed["handoffs"][0]["freshness"], "HEAD_MATCH_DIRTY")

            with_pre = run_cli(
                "preflight", "--target", str(repo), "--output-root", str(out_root)
            )
            self.assertEqual(with_pre.returncode, 0, with_pre.stderr)
            pre_payload = json.loads(with_pre.stdout)
            self.assertIn("workflowProof", pre_payload)
            self.assertTrue(pre_payload["workflowProof"]["detected"])
            self.assertEqual(_git(repo, "status", "--porcelain"), before_status)


if __name__ == "__main__":
    unittest.main()

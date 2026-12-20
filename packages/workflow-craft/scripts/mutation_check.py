#!/usr/bin/env python3
"""Zero-dependency targeted mutation check for workflow-craft security & state-machine invariants.

Never mutates the live working tree: every mutant runs in an isolated temporary copy
of skills/workflow-craft/ and tests/, asserting 100% mutant kill rate.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

import unittest_receipt

ROOT = Path(__file__).resolve().parents[1]

MUTANTS: tuple[dict[str, str], ...] = (
    {
        "id": "policy_allow_auto_permissions",
        "path": "skills/workflow-craft/scripts/twc_lib/policy.py",
        "target": "if any(permissions.get(key) is not False for key in ('auto_commit', 'auto_push', 'auto_publish_handoff', 'auto_merge')):",
        "replacement": "if False:",
        "test": "test_workflow.WorkflowTests.test_configuration_rejects_unknown_permissions_and_escape_cwd",
    },
    {
        "id": "policy_allow_secret_env",
        "path": "skills/workflow-craft/scripts/twc_lib/policy.py",
        "target": "if _SECRET_ENV_RE.search(env_key):",
        "replacement": "if False:",
        "test": "test_proof_feedback_loop.ProofFeedbackLoopTests.test_policy_rejects_secret_env_and_invalid_layer_tier_and_proof_guards",
    },
    {
        "id": "policy_allow_non_fresh_base",
        "path": "skills/workflow-craft/scripts/twc_lib/policy.py",
        "target": "if integration.get('mode') != 'human-serialized' or integration.get('require_fresh_base') is not True:",
        "replacement": "if False:",
        "test": "test_security_invariants.SecurityInvariantTests.test_policy_rejects_non_human_serialized_or_non_fresh_base",
    },
    {
        "id": "evidence_skip_policy_approval",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if approved_policy != policy_hash:",
        "replacement": "if False:",
        "test": "test_workflow.WorkflowTests.test_preview_and_wrong_approval_cannot_execute_project_code",
    },
    {
        "id": "evidence_ignore_empty_tier_filter",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if (tier or wanted_layers) and not names:",
        "replacement": "if False:",
        "test": "test_proof_feedback_loop.ProofFeedbackLoopTests.test_layered_tier_selection_controlled_env_and_proof_packet",
    },
    {
        "id": "evidence_ignore_code_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "record['drift'].append('code_changed_during_execution')",
        "replacement": "pass",
        "test": "test_workflow.WorkflowTests.test_code_mutation_during_test_invalidates_success",
    },
    {
        "id": "models_allow_path_traversal",
        "path": "skills/workflow-craft/scripts/twc_lib/models.py",
        "target": "if path.is_absolute() or '..' in path.parts or '\\\\' in str(value):",
        "replacement": "if False:",
        "test": "test_security_invariants.SecurityInvariantTests.test_relative_path_rejects_absolute_in_repo_dotdot_and_backslash",
    },
    {
        "id": "tasks_skip_supersedes_pruning",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "observations[name] = {sha: value for sha, value in candidates.items() if sha not in superseded}",
        "replacement": "observations[name] = dict(candidates)",
        "test": "test_dst_state_machine.CausalEvidenceDSTTests.test_seeded_causal_evidence_dst_100_seeds",
    },
    {
        "id": "tasks_allow_cascade_not_run_overwrite",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "and check.get('reason') == 'earlier_check_did_not_complete'):",
        "replacement": "and False):",
        "test": "test_dst_state_machine.CausalEvidenceDSTTests.test_seeded_causal_evidence_dst_100_seeds",
    },
    {
        "id": "tasks_ignore_evidence_conflict",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "if len({(option['status'], option.get('reason')) for option in options}) > 1:",
        "replacement": "if False:",
        "test": "test_dst_state_machine.CausalEvidenceDSTTests.test_seeded_causal_evidence_dst_100_seeds",
    },
    {
        "id": "tasks_disable_unit_only_warning",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "unit_only_warning=unit_only_warning,",
        "replacement": "unit_only_warning=False,",
        "test": "test_dst_state_machine.CausalEvidenceDSTTests.test_seeded_causal_evidence_dst_100_seeds",
    },
    {
        "id": "records_allow_nonzero_passed_exit",
        "path": "skills/workflow-craft/scripts/twc_lib/records.py",
        "target": "_require(status != 'passed' or code == 0, 'passed check.exit_code')",
        "replacement": "pass",
        "test": "test_security_invariants.SecurityInvariantTests.test_records_rejects_passed_status_with_nonzero_exit_code",
    },
    {
        "id": "records_allow_merge_authorized_handoff",
        "path": "skills/workflow-craft/scripts/twc_lib/records.py",
        "target": "_require(value.get('merge_authorized') is False and value.get('published') is False, 'handoff authority')",
        "replacement": "pass",
        "test": "test_task_boundaries.TaskBoundaryTests.test_bad_task_and_handoff_fields_are_controlled_errors",
    },
    {
        "id": "lifecycle_complete_without_passing_checks",
        "path": "skills/workflow-craft/scripts/twc_lib/lifecycle.py",
        "target": "problems.append('required_checks_not_currently_passed')",
        "replacement": "pass",
        "test": "test_security_invariants.SecurityInvariantTests.test_complete_requires_all_configured_checks_even_when_unmapped_to_acceptance",
    },
    {
        "id": "lifecycle_complete_with_uncompleted_child",
        "path": "skills/workflow-craft/scripts/twc_lib/lifecycle.py",
        "target": "problems.append('child_not_currently_completed:' + label)",
        "replacement": "pass",
        "test": "test_lifecycle.LifecycleTests.test_unfinished_child_alone_blocks_parent_without_writing",
    },
    {
        "id": "handoff_emit_merge_authorized_true",
        "path": "skills/workflow-craft/scripts/twc_lib/handoff.py",
        "target": "merge_authorized=False, published=False,",
        "replacement": "merge_authorized=True, published=False,",
        "test": "test_workflow.WorkflowTests.test_handoff_advisory_only_when_current_pr_matches",
    },
    {
        "id": "gates_ignore_locked_acceptance_tampering",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "blockers.append('locked_acceptance_modified')",
        "replacement": "pass",
        "test": "test_gates.GateAndLockTests.test_locked_paths_detect_edit_delete_and_injected_directory_file_while_ignoring_gitignored_cache",
    },
    {
        "id": "gates_ignore_protected_path_modification",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "problems.append('protected paths modified without --allow-protected: ' + ', '.join(protected_modified))",
        "replacement": "pass",
        "test": "test_gates.GateAndLockTests.test_protected_paths_block_unauthorized_branch_edits_including_renames",
    },
    {
        "id": "gates_ignore_branch_scope_escape",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "problems.append('branch changes outside task scope: ' + ', '.join(outside))",
        "replacement": "pass",
        "test": "test_gates.GateAndLockTests.test_check_gate_enforces_fresh_evidence_scope_handoff_and_passes_clean_delivery",
    },
    {
        "id": "evidence_skip_failure_tail_redaction",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "redacted = redact_failure_text(raw_text, self._secrets)",
        "replacement": "redacted = raw_text",
        "test": "test_gates.GateAndLockTests.test_failed_verify_emits_redacted_ephemeral_tail_never_persisted_and_triggers_circuit_breaker",
    },
    {
        "id": "gates_ignore_concurrent_scope_overlap",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "concurrent_in_progress=(state_a == 'in_progress' and state_b == 'in_progress'),",
        "replacement": "concurrent_in_progress=False,",
        "test": "test_gates.GateAndLockTests.test_parallel_scope_overlaps_distinguish_parent_lineage_from_sibling_collisions",
    },
    {
        "id": "gates_omit_cloud_clone_adopt_action",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "return f'task start --session {sid} --task {task_label(task[\"task_ref\"])}'",
        "replacement": "return None",
        "test": "test_gates.GateAndLockTests.test_fresh_cloud_clone_resume_guides_session_adoption_before_verify",
    },
    {
        "id": "gates_skip_baseline_gate_protection",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "protected_modified = protected_branch_changes(root, config, code, include_baseline_gates=True)",
        "replacement": "protected_modified = protected_branch_changes(root, config, code, include_baseline_gates=False)",
        "test": "test_gates.GateAndLockTests.test_check_gate_blocks_pr_self_tampering_of_config_toml_and_baseline_protected_paths",
    },
    {
        "id": "gates_ignore_baseline_config_protected_paths",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if isinstance(base_cfg, dict):",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_check_gate_blocks_pr_self_tampering_of_config_toml_and_baseline_protected_paths",
    },
    {
        "id": "handoff_allow_author_self_review",
        "path": "skills/workflow-craft/scripts/twc_lib/handoff.py",
        "target": "if active and reviewer == active:",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_task_dependencies_independent_review_and_doctor_guardrail_advisories",
    },
    {
        "id": "evidence_skip_truncated_pem_redaction",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "(re.compile(r'\\A[\\s\\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----'), '[REDACTED PRIVATE KEY]'),",
        "replacement": "(re.compile(r'(?!x)x'), '[REDACTED PRIVATE KEY]'),",
        "test": "test_gates.GateAndLockTests.test_redaction_covers_json_keys_jwt_upper_key_and_truncated_pem_tail_and_per_check_breaker",
    },
    {
        "id": "policy_allow_relative_head_base_ref",
        "path": "skills/workflow-craft/scripts/twc_lib/policy.py",
        "target": "if value.upper() in _UNSAFE_BASE_REFS or any(token in value for token in _UNSAFE_BASE_CHARS):",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_base_ref_rejects_relative_refs_and_check_gate_base_ref_defeats_commit_sha_hijack",
    },
    {
        "id": "gates_ignore_trusted_base_ref_override",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "effective_base_ref = policy_mod.validate_base_ref(base_ref) if base_ref is not None else config['integration']['base_ref']",
        "replacement": "effective_base_ref = config['integration']['base_ref']",
        "test": "test_gates.GateAndLockTests.test_base_ref_rejects_relative_refs_and_check_gate_base_ref_defeats_commit_sha_hijack",
    },
    {
        "id": "gates_ignore_baseline_task_locked_drop",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "issues.extend(_baseline_locked_issues(root, code.get('merge_base'), name, task))",
        "replacement": "pass",
        "test": "test_gates.GateAndLockTests.test_check_gate_blocks_dropping_or_weakening_baseline_task_locked_paths",
    },
    {
        "id": "gates_allow_glob_in_protected_paths",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if any(_has_glob(item) for item in paths):",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_policy_and_contract_reject_invalid_protected_or_locked_paths",
    },
    {
        "id": "gates_skip_other_baseline_locks",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "problems.extend(_other_task_lock_issues(root, code, tree, touched, gate_names, changed))",
        "replacement": "pass",
        "test": "test_gates.GateAndLockTests.test_branch_gate_checks_untouched_task_locks_and_directory_additions"
    },
    {
        "id": "gates_allow_directory_lock_narrowing",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if narrowed:",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_directory_lock_cannot_be_narrowed_to_current_files"
    },
    {
        "id": "gates_skip_review_proof_validation",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if stale_artifacts:",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_gate_rechecks_review_notes_in_excluded_metadata"
    },
    {
        "id": "evidence_continue_after_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if result['status'] != 'passed' or record['drift']:",
        "replacement": "if result['status'] != 'passed':",
        "test": "test_gates.GateAndLockTests.test_verification_stops_before_another_check_can_restore_code"
    },
    {
        "id": "evidence_allow_short_secrets",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if val and (_SECRET_ENV_RE.search(key) or key.upper().endswith('_KEY')):",
        "replacement": "if len(val) >= 6 and (_SECRET_ENV_RE.search(key) or key.upper().endswith('_KEY')):",
        "test": "test_gates.GateAndLockTests.test_short_secrets_and_quoted_multivalue_failures_are_redacted"
    },
    {
        "id": "gates_accept_stale_dependencies",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if lifecycle.completion_problems(root, config, policy_hash, runtime, tree, upstream, code, cache):",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_dependency_receipts_match_resume_after_upstream_goes_stale"
    },
    {
        "id": "records_trust_claimed_ci",
        "path": "skills/workflow-craft/scripts/twc_lib/records.py",
        "target": "value.get('provenance') == 'local_execution_unattested'",
        "replacement": "True",
        "test": "test_actions_gate.ActionsTests.test_record_cannot_claim_platform_provenance"
    },
    {
        "id": "actions_reuse_older_green",
        "path": "skills/workflow-craft/scripts/twc_lib/actions.py",
        "target": "latest = max(rows, key=",
        "replacement": "latest = min(rows, key=",
        "test": "test_actions_gate.ActionsTests.test_newer_failed_pending_or_ambiguous_run_never_reuses_green"
    },
    {
        "id": "actions_ignore_event",
        "path": "skills/workflow-craft/scripts/twc_lib/actions.py",
        "target": "row.get('event') == target.event and ",
        "replacement": "",
        "test": "test_actions_gate.ActionsTests.test_reject_wrong_event_sha_branch_repository_or_workflow_path"
    },
    {
        "id": "actions_ignore_job_attempt",
        "path": "skills/workflow-craft/scripts/twc_lib/actions.py",
        "target": "and _positive(job.get('run_attempt')) == run['run_attempt']",
        "replacement": "and True",
        "test": "test_actions_gate.ActionsTests.test_reject_skipped_empty_and_mixed_attempt_jobs"
    },
    {
        "id": "actions_ignore_job_failure",
        "path": "skills/workflow-craft/scripts/twc_lib/actions.py",
        "target": "and job.get('conclusion') == 'success'",
        "replacement": "and True",
        "test": "test_actions_gate.ActionsTests.test_reject_skipped_empty_and_mixed_attempt_jobs"
    },
    {
        "id": "actions_ignore_pr_retarget",
        "path": "skills/workflow-craft/scripts/twc_lib/actions.py",
        "target": "and revision.get('ref') == branch",
        "replacement": "and True",
        "test": "test_actions_gate.ActionsTests.test_pull_request_requires_same_repo_open_exact_base_head_and_association"
    },
    {
        "id": "actions_skip_target_recheck",
        "path": "skills/workflow-craft/scripts/twc_lib/actions.py",
        "target": "_live_target(api, target, gate) == branches",
        "replacement": "True",
        "test": "test_actions_gate.ActionsTests.test_provider_failure_attempt_change_and_branch_advance_fail_closed"
    },
    {
        "id": "ci_skip_external_pin",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "preview['approval_sha256'] == binding.approval",
        "replacement": "True",
        "test": "test_ci_checks.BoundCheckTests.test_unapproved_workflow_change_outside_steps_prevents_network"
    },
    {
        "id": "ci_ignore_script_replacement",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "definition.count(('\\n' + block).encode()) != 1",
        "replacement": "False",
        "test": "test_ci_checks.BoundCheckTests.test_command_replacement_under_original_step_name_is_rejected"
    },
    {
        "id": "ci_trust_green_job",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "and step.get('conclusion') == 'success'",
        "replacement": "and True",
        "test": "test_ci_checks.BoundCheckTests.test_ambiguous_missing_or_unsuccessful_step_blocks_green_job"
    },
    {
        "id": "ci_ignore_step_order",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "[row['number'] for row in observed] == list(range(first, first + len(observed)))",
        "replacement": "True",
        "test": "test_ci_checks.BoundCheckTests.test_ambiguous_missing_or_unsuccessful_step_blocks_green_job"
    },
    {
        "id": "ci_trust_arbitrary_job",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "if job.get('name') == contract['job']",
        "replacement": "if True",
        "test": "test_ci_checks.BoundCheckTests.test_ambiguous_or_wrong_job_and_unpaired_flags"
    },
    {
        "id": "ci_ignore_policy_change",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "policy_sha256=policy_hash)\n    return dict(report, status='ok'",
        "replacement": "policy_sha256=None)\n    return dict(report, status='ok'",
        "test": "test_ci_checks.BoundCheckTests.test_policy_and_job_are_bound_even_when_the_command_does_not_change"
    },
    {
        "id": "resume_ignore_dirty_handoff",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "saved['dirty'] != code['dirty']",
        "replacement": "False",
        "test": "test_resume_brief.ResumeBriefTests.test_cleanliness_and_repository_drift_do_not_invalidate_matching_code_evidence"
    },
    {
        "id": "resume_ignore_new_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "reasons.append('evidence_changed')",
        "replacement": "pass",
        "test": "test_resume_brief.ResumeBriefTests.test_previous_handoff_detects_replaced_evidence_and_changed_code"
    },
    {
        "id": "gates_allow_stale_handoff",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if drift:\n            issues.append('handoff is stale: '",
        "replacement": "if False:\n            issues.append('handoff is stale: '",
        "test": "test_resume_brief.ResumeBriefTests.test_previous_handoff_detects_replaced_evidence_and_changed_code"
    },
    {
        "id": "resume_hide_changed_proof",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "reasons.append('proof_changed')",
        "replacement": "pass",
        "test": "test_resume_brief.ResumeBriefTests.test_changed_proof_and_other_task_metadata_remain_actionable"
    },
    {
        "id": "workspace_ignore_renamed_source",
        "path": "skills/workflow-craft/scripts/twc_lib/workspace.py",
        "target": "item.get('from') if 'R' in item['status'] else None",
        "replacement": "None",
        "test": "test_resume_brief.ResumeBriefTests.test_rename_into_scope_reports_both_staged_and_worktree_source"
    },
    {
        "id": "resume_ignore_session_conflict",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "sid = '<new-session-id>'",
        "replacement": "sid = active_session",
        "test": "test_resume_brief.ResumeBriefTests.test_planning_hint_can_be_executed_and_cannot_steal_a_session"
    },
    {
        "id": "handoff_hide_committed_scope",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "unknowns.append('branch_scope_review_required')",
        "replacement": "pass",
        "test": "test_resume_brief.ResumeBriefTests.test_committed_scope_survives_clean_checkout_and_handoff"
    },
    {
        "id": "resume_discard_guardrails",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "result['guardrails_added'] = handoff['guardrails_added']",
        "replacement": "pass",
        "test": "test_resume_brief.ResumeBriefTests.test_committed_scope_survives_clean_checkout_and_handoff"
    },
    {
        "id": "proof_expand_existing_file_scope",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "allowed.extend(sorted(proofs - existing))",
        "replacement": "allowed.extend(sorted(proofs))",
        "test": "test_resume_brief.ResumeBriefTests.test_existing_file_cannot_be_reclassified_as_proof"
    },
    {
        "id": "handoff_drop_proof_exemption",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "allowed.extend(sorted(proofs - existing))",
        "replacement": "pass",
        "test": "test_resume_brief.ResumeBriefTests.test_bound_proof_and_locked_paths_are_not_unrelated_edits"
    },
    {
        "id": "joint_skip_protected_ownership",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "unowned = _unowned_protected(root, code, tree, gate_names, protected_modified)",
        "replacement": "unowned = []",
        "test": "test_resume_brief.ResumeBriefTests.test_joint_protected_scope_requires_covered_and_verified_owner"
    },
    {
        "id": "old_revision_passes",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "and records.same_revision(row, task)",
        "replacement": "and True",
        "test": "test_long_continuity.ContinuityTests.test_reverting_contract_text_cannot_restore_old_evidence_or_handoff"
    },
    {
        "id": "stale_binding_write",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "if binding_changed(bound, task):\n        raise WorkflowError",
        "replacement": "if False:\n        raise WorkflowError",
        "test": "test_long_continuity.ContinuityTests.test_stale_session_cannot_run_checks_or_overwrite_newer_work"
    },
    {
        "id": "git_hide_pending_merge",
        "path": "skills/workflow-craft/scripts/twc_lib/workspace.py",
        "target": "('MERGE_HEAD', 'merge')",
        "replacement": "('NO_MERGE', 'merge')",
        "test": "test_long_continuity.ContinuityTests.test_valid_task_in_unmerged_index_and_clean_pending_merge"
    },
    {
        "id": "overwrite_handoff",
        "path": "skills/workflow-craft/scripts/twc_lib/handoff.py",
        "target": "tasks.require_unchanged(root, ref, record)",
        "replacement": "pass",
        "test": "test_long_continuity.ContinuityTests.test_conflict_during_handoff_preserves_both_files"
    },
    {
        "id": "update_during_check",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "or current.get('revision') != record.get('task_revision')",
        "replacement": "or False",
        "test": "test_long_continuity.ContinuityTests.test_revision_drift_during_execution_and_failure_streak_isolation"
    },
    {
        "id": "hide_revision_handoff",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "reasons.append('contract_revision_changed')",
        "replacement": "pass",
        "test": "test_long_continuity.ContinuityTests.test_reverting_contract_text_cannot_restore_old_evidence_or_handoff"
    },
    {
        "id": "revision_ignore_ancestor",
        "path": "skills/workflow-craft/scripts/twc_lib/task_history.py",
        "target": "if current < highest:",
        "replacement": "if False:",
        "test": "test_long_continuity.ContinuityTests.test_discarded_merge_parent_and_unrelated_branch_are_distinct"
    },
    {
        "id": "revision_ignore_merged_side",
        "path": "skills/workflow-craft/scripts/twc_lib/task_history.py",
        "target": "'--full-history', '-m', '--format=',",
        "replacement": "'--first-parent', '--format=',",
        "test": "test_long_continuity.ContinuityTests.test_discarded_merge_parent_and_unrelated_branch_are_distinct"
    },
    {
        "id": "revision_accept_shallow",
        "path": "skills/workflow-craft/scripts/twc_lib/task_history.py",
        "target": "if workspace.git(root, 'rev-parse', '--is-shallow-repository').strip() != b'false':",
        "replacement": "if False:",
        "test": "test_long_continuity.ContinuityTests.test_shallow_task_branch_cannot_certify_complete_revision_history"
    },
    {
        "id": "gate_ignore_manual_review",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "if coverage['manual'] and (strict or config['workflow_owner'] != 'trellis'):",
        "replacement": "if False:",
        "test": "test_gates.GateAndLockTests.test_manual_gate_requires_current_local_review_even_for_unmanaged_task"
    },
    {
        "id": "gate_ignore_independent_gaps",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "for reason, ids in coverage['gaps'].items():",
        "replacement": "for reason, ids in ():",
        "test": "test_gates.GateAndLockTests.test_independent_requires_all_touched_tasks_and_per_criterion_mapping"
    },
    {
        "id": "acceptance_count_copied_script",
        "path": "skills/workflow-craft/scripts/twc_lib/acceptance.py",
        "target": "if any(locked[inputs[name]] in originals for name in evaluation):",
        "replacement": "if False:",
        "test": "test_acceptance.CoverageTests.test_same_path_or_renamed_copy_cannot_count_twice"
    },
    {
        "id": "acceptance_count_old_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/acceptance.py",
        "target": "elif row['status'] != 'verified':",
        "replacement": "elif False:",
        "test": "test_acceptance.CoverageTests.test_current_pair_and_current_evidence_are_both_needed"
    },
    {
        "id": "count_duplicate_verification",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "if key in seen:",
        "replacement": "if False:",
        "test": "test_attempts.AttemptTests.test_copy_is_one_attempt_and_never_trips_early"
    },
    {
        "id": "ignore_colliding_verification",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "if canonical(seen[key]) != canonical(row):",
        "replacement": "if False:",
        "test": "test_attempts.AttemptTests.test_conflicting_id_blocks_check_and_verification_before_execution"
    },
    {
        "id": "count_obsolete_toolchain_failures",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "or row.get('toolchain') != record.get('toolchain')",
        "replacement": "or False",
        "test": "test_attempts.AttemptTests.test_drift_and_toolchain_isolation"
    },
    {
        "id": "count_old_attempts_as_current",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "count['current'] += int(current)",
        "replacement": "count['current'] += 1",
        "test": "test_attempts.AttemptTests.test_changed_code_is_history_and_changed_contract_is_separate"
    },
    {
        "id": "merge_unrelated_failures",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "if _signature(row, check, command) != signature:",
        "replacement": "if False:",
        "test": "test_failure_signals.FailureSignalsTests.test_changed_failure_and_empty_output"
    },
    {
        "id": "reuse_superseded_directions",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "last.pop('next_steps', None)",
        "replacement": "pass",
        "test": "test_resume_brief.ResumeBriefTests.test_focus_retains_blockers_and_quarantines_obsolete_directions"
    },
    {
        "id": "allow_legacy_cli_in_new_pin",
        "path": "skills/workflow-craft/scripts/twc_lib/entry.py",
        "target": "version) and legacy.is_file():",
        "replacement": "version) or legacy.is_file():",
        "test": "test_global_entry.GlobalEntryTests.test_legacy_only_pin_must_be_intact_and_predate_the_rename"
    },
    {
        "id": "merge_parallel_failure_branches",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "while len(parents := check.get('supersedes', ())) == 1:",
        "replacement": "while len(parents := check.get('supersedes', ())) >= 1:",
        "test": "test_diagnostics.SignalTests.test_breaker_uses_only_observed_predecessors"
    },
    {
        "id": "count_other_command_failures",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if (records.check_command(check) != command",
        "replacement": "if (False",
        "test": "test_diagnostics.SignalTests.test_breaker_uses_only_observed_predecessors"
    },
    {
        "id": "omit_summary_approval_preview",
        "path": "skills/workflow-craft/scripts/wc.py",
        "target": "if args.summary and not args.execute:",
        "replacement": "if False:",
        "test": "test_diagnostics.DiagnosticTests.test_approval_and_status"
    },
    {
        "id": "expose_execution_in_summary",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "summary = {name: result[name] for name in keys if name in result}",
        "replacement": "summary = dict(result)",
        "test": "test_diagnostics.DiagnosticTests.test_only_bounded_hints_survive_and_become_stale"
    },
    {
        "id": "assume_concurrent_guidance",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "if len(hints) == 1 and None not in hints:",
        "replacement": "if hints:",
        "test": "test_diagnostics.SignalTests.test_ambiguous_or_mismatched_evidence"
    },
    {
        "id": "infer_failure_from_exit",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "if reason == 'assertion_error':",
        "replacement": "if check.get('exit_code'):",
        "test": "test_diagnostics.SignalTests.test_failure_classes"
    },
    {
        "id": "reuse_unspecified_checks",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if check.get('hermetic') is not True:",
        "replacement": "if False:",
        "test": "test_pending.ReuseRulesTests.test_uncertain_signals_force_execution"
    },
    {
        "id": "reuse_incomparable_heads",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if len(heads) != 1:",
        "replacement": "if not heads:",
        "test": "test_pending.PendingTests.test_parallel_evidence_and_changed_command"
    },
    {
        "id": "reuse_inconsistent_cwd",
        "path": "skills/workflow-craft/scripts/twc_lib/records.py",
        "target": "return check['command_sha256'], cwd",
        "replacement": "return check['command_sha256'], '.'",
        "test": "test_pending.PendingTests.test_parallel_evidence_and_changed_command"
    },
    {
        "id": "approve_incomplete_snapshot",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "sha = None if fallback == 'incomplete_fingerprint' else digest(canonical(identity))",
        "replacement": "sha = digest(canonical(identity))",
        "test": "test_pending.PendingTests.test_unbound_task_and_incomplete_tree"
    },
    {
        "id": "ignore_approved_sequence",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if approved != plan['plan_sha256']:",
        "replacement": "if False:",
        "test": "test_pending.PendingTests.test_preview_race_and_selection_change_are_rejected_before_execution"
    },
    {
        "id": "ignore_identity_lookup_race",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "_require_plan(latest.plan, approved_plan)",
        "replacement": "pass",
        "test": "test_pending.PendingTests.test_identity_lookup_race_blocks_first_command"
    },
    {
        "id": "retain_changed_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if _retained_changed(root, config, inputs, record):",
        "replacement": "if False:",
        "test": "test_pending.PendingTests.test_replacing_retained_record_during_execution_prevents_pass"
    },
    {
        "id": "hide_peer_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "if not any(p.startswith(prefix) and",
        "replacement": "if not any(True and",
        "test": "test_resume_brief.ResumeBriefTests.test_card_never_collapses_irregular_paths_or_negative_flags"
    },
    {
        "id": "drop_manual_review_criteria",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "for r in entries]",
        "replacement": "for r in entries if r['checks']]",
        "test": "test_resume_brief.ResumeBriefTests.test_card_preserves_active_risks_and_manual_criteria"
    },
    {
        "id": "preview_after_failed_fast_check",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if next_pending and record['status'] == 'passed':",
        "replacement": "if next_pending:",
        "test": "test_pending.PendingTests.test_inline_preview_failure_does_not_mask_execution"
    },
    {
        "id": "skip_online_plan_preapproval",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "_require_plan(inputs.plan, approved_plan)",
        "replacement": "pass",
        "test": "test_pending.PendingTests.test_stale_online_plan_is_rejected_before_identity_request"
    },
    {
        "id": "ignore_explicit_file_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/gates.py",
        "target": "return discovered | (explicit - ignored), drifted | ignored",
        "replacement": "return discovered | explicit, drifted",
        "test": "test_gates.GateAndLockTests.test_explicit_locks_batch_ignore_checks_and_preserve_names"
    },
    {
        "id": "hide_unverified_criteria",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "if group['status'] == 'verified':",
        "replacement": "if True:",
        "test": "test_resume_brief.ResumeBriefTests.test_delta_only_shortens_verified_items_in_known_context"
    },
    {
        "id": "reuse_reversed_contract_digest",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "task=ref, revision=task['revision'], contract=task['contract_sha256'],",
        "replacement": "task=ref, contract=task['contract_sha256'],",
        "test": "test_resume_brief.ResumeBriefTests.test_delta_restores_text_on_reversal_and_source_drift"
    },
    {
        "id": "ignore_affected_dependency",
        "path": "skills/workflow-craft/scripts/twc_lib/impact.py",
        "target": "if any(parent in reasons for parent in graph[name]):",
        "replacement": "if False:",
        "test": "test_affected.ImpactRules.test_propagation_and_undeclared_inputs"
    },
    {
        "id": "ignore_unmapped_changes",
        "path": "skills/workflow-craft/scripts/twc_lib/impact.py",
        "target": "return {}, 'unmapped_change'",
        "replacement": "continue",
        "test": "test_affected.ImpactRules.test_propagation_and_undeclared_inputs"
    },
    {
        "id": "ignore_ancestor_replacement",
        "path": "skills/workflow-craft/scripts/twc_lib/impact.py",
        "target": "if file in ancestors:",
        "replacement": "if False:",
        "test": "test_affected.ImpactRules.test_propagation_and_undeclared_inputs"
    },
    {
        "id": "approve_affected_incomplete_tree",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "sha = digest(canonical(identity)) if fallback != 'incomplete_fingerprint' else None",
        "replacement": "sha = digest(canonical(identity))",
        "test": "test_affected.AffectedTests.test_incomplete_base_and_contract_drift_fall_back"
    },
    {
        "id": "misattribute_stale_history",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "common.get(name, differences) & differences",
        "replacement": "common.get(name, differences) | differences",
        "test": "test_evidence_causes.EvidenceCausesTest.test_multiple_history_intersection_and_current_exclusion"
    },
    {
        "id": "claim_unconfirmed_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "if all(row.get('drift') for _, row, _ in candidates):",
        "replacement": "if any(row.get('drift') for _, row, _ in candidates):",
        "test": "test_evidence_causes.EvidenceCausesTest.test_current_consensus_and_failed"
    },
    {
        "id": "ignore_staged_object",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "snapshot=code, index=index, task=task,",
        "replacement": "snapshot=code, task=task,",
        "test": "test_card_snapshot.CardSnapshotTests.test_two_different_staged_versions_under_the_same_working_file"
    },
    {
        "id": "reuse_card_after_proof_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "'stale_locked', 'stale_proofs'",
        "replacement": "'stale_locked'",
        "test": "test_card_snapshot.CardSnapshotTests.test_stale_inputs_cannot_hide_manual_review_or_verified_text"
    },
    {
        "id": "ignore_conditional_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "observations=[digest(canonical(row)) for _, row in rows]",
        "replacement": "observations=[]",
        "test": "test_card_snapshot.CardSnapshotTests.test_snapshot_binds_evidence_and_refuses_incomplete_inputs"
    },
    {
        "id": "reuse_unknown_card",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "if if_changed and if_changed == view.get('card_sha256'):",
        "replacement": "if if_changed:",
        "test": "test_card_snapshot.CardSnapshotTests.test_unchanged_is_read_only_and_never_a_pass"
    },
    {
        "id": "ignore_recorded_risk",
        "path": "skills/workflow-craft/scripts/twc_lib/records.py",
        "target": "_require(contract[key] in choices, 'contract.' + key)",
        "replacement": "pass",
        "test": "test_card_snapshot.CardSnapshotTests.test_legacy_missing_levels_stay_unknown_invalid_values_are_rejected"
    },
    {
        "id": "ignore_changed_handoff_protocol",
        "path": "scripts/eval_blind.py",
        "target": "m.require(digest(encode(frozen)) == approved_protocol, 'unapproved_protocol')",
        "replacement": "pass",
        "test": "test_blind.BlindTrialTests.test_changed_note_with_matching_local_digest_cannot_replace_reviewed_input"
    },
    {
        "id": "reuse_adaptive_across_contexts",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "elif cursor and cursor.split('.')[1] == scope:",
        "replacement": "elif cursor:",
        "test": "test_adaptive.AdaptiveCardTests.test_invalid_cursor_and_different_context_cannot_drop_text"
    },
    {
        "id": "reuse_adaptive_at_unknown_risk",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "view['bounds'].get('risk') == 'normal' and context and snapshot",
        "replacement": "context and snapshot",
        "test": "test_adaptive.AdaptiveCardTests.test_elevated_unknown_and_incomplete_inputs_force_full_card"
    },
    {
        "id": "reuse_adaptive_after_new_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "if cursor and cursor == current:",
        "replacement": "if cursor:",
        "test": "test_adaptive.AdaptiveCardTests.test_feedback_changes_only_elide_verified_text_and_keep_manual_reviews"
    },
    {
        "id": "ignore_git_literal_pathspecs",
        "path": "skills/workflow-craft/scripts/twc_lib/workspace.py",
        "target": "'GIT_LITERAL_PATHSPECS', 'GIT_ICASE_PATHSPECS'",
        "replacement": "'GIT_ICASE_PATHSPECS'",
        "test": "test_verify_efficiency.WorkspaceInspectionTests.test_nondefault_pathspecs_match_git_index_and_both_status_queries"
    },
    {
        "id": "hide_task_prefix_siblings",
        "path": "skills/workflow-craft/scripts/twc_lib/workspace.py",
        "target": "path.startswith(folder + '/')",
        "replacement": "path.startswith(folder)",
        "test": "test_verify_efficiency.WorkspaceInspectionTests.test_one_status_scan_preserves_both_task_roots_and_similar_code_paths"
    },
    {
        "id": "ignore_dirty_file_mode",
        "path": "skills/workflow-craft/scripts/twc_lib/workspace.py",
        "target": "if file_mode is None:",
        "replacement": "if False:",
        "test": "test_verify_efficiency.TreeEfficiencyTests.test_dirty_files_probe_mode_once_and_preserve_indexed_mode"
    },
    {
        "id": "ignore_stale_handoff_in_card",
        "path": "skills/workflow-craft/scripts/twc_lib/card.py",
        "target": "handoff.get('freshness') == 'stale'",
        "replacement": "False",
        "test": "test_continuity.ContinuityTests.test_stale_handoff_cannot_be_hidden_by_conditional_resume"
    },
    {
        "id": "credit_skipped_unittest",
        "path": "skills/workflow-craft/scripts/twc_lib/unittest_report.py",
        "target": "passed=ran - skipped - expected",
        "replacement": "passed=ran",
        "test": "test_unittest_report.UnittestEvidenceTests.test_real_skip_only_exit_zero_and_silent_success_do_not_certify"
    },
    {
        "id": "accept_insufficient_unittest",
        "path": "skills/workflow-craft/scripts/twc_lib/unittest_report.py",
        "target": "if report['passed'] < minimum:",
        "replacement": "if False:",
        "test": "test_unittest_report.UnittestEvidenceTests.test_real_skip_only_exit_zero_and_silent_success_do_not_certify"
    },
    {
        "id": "trust_multiple_unittest_summaries",
        "path": "skills/workflow-craft/scripts/twc_lib/unittest_report.py",
        "target": "self.headers != 1 or not match",
        "replacement": "not match",
        "test": "test_unittest_report.SummaryTests.test_fragmented_report_and_invalid_or_multiple_summaries"
    },
    {
        "id": "retain_unmeasured_unittest",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if not unittest_report.satisfied(check, observed):",
        "replacement": "if False:",
        "test": "test_unittest_report.UnittestEvidenceTests.test_portable_evidence_and_pending_recheck_minimum"
    },
    {
        "id": "accept_unmeasured_unittest",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "and unittest_report.satisfied(expected, check)",
        "replacement": "and True",
        "test": "test_unittest_report.UnittestEvidenceTests.test_portable_evidence_and_pending_recheck_minimum"
    },
    {
        "id": "bind_unenforced_unittest_ci",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "if 'unittest_min_passed' in check:",
        "replacement": "if False:",
        "test": "test_unittest_report.SummaryTests.test_threshold_type_and_ci_binding"
    },
    {
        "id": "accept_task_contract_collision",
        "path": "skills/workflow-craft/scripts/twc_lib/task_history.py",
        "target": "if name in collision and not reopening:",
        "replacement": "if False:",
        "test": "test_task_merge_collision.TaskMergeCollisionTests.test_same_revision_divergence_requires_explicit_new_revision"
    },
    {
        "id": "reuse_same_contract_on_collision",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "== sha and not collision:",
        "replacement": "== sha:",
        "test": "test_task_merge_collision.TaskMergeCollisionTests.test_same_revision_divergence_requires_explicit_new_revision"
    },
    {
        "id": "ignore_merge_during_verification",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if ref and before['head'] != record['after']['head']:",
        "replacement": "if False:",
        "test": "test_task_merge_collision.TaskMergeCollisionTests.test_merge_during_check_stops_controls_and_invalidates_run"
    },
    {
        "id": "ignore_stale_collision_binding",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "update += ' --rebind'",
        "replacement": "pass",
        "test": "test_task_merge_collision.TaskMergeCollisionTests.test_adopting_other_branch_provides_actionable_rebind"
    },
    {
        "id": "retain_case_variant_credentials",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "return name.upper() if os.name == 'nt' else name",
        "replacement": "return name",
        "test": "test_negative_controls.ProtocolTests.test_windows_credentials_stripped_regardless_of_case"
    },
    {
        "id": "accept_arbitrary_control_exit",
        "path": "skills/workflow-craft/scripts/twc_lib/negative_controls.py",
        "target": "if row['exit_code'] == EXIT:",
        "replacement": "if True:",
        "test": "test_negative_controls.ProtocolTests.test_only_exact_case_exit_and_output_count"
    },
    {
        "id": "ignore_control_digest",
        "path": "skills/workflow-craft/scripts/twc_lib/negative_controls.py",
        "target": " and row['output_sha256'] == digest(expected)",
        "replacement": "",
        "test": "test_negative_controls.ProtocolTests.test_only_exact_case_exit_and_output_count"
    },
    {
        "id": "ignore_control_size",
        "path": "skills/workflow-craft/scripts/twc_lib/negative_controls.py",
        "target": "row['output_bytes'] == len(expected) and ",
        "replacement": "",
        "test": "test_negative_controls.ProtocolTests.test_only_exact_case_exit_and_output_count"
    },
    {
        "id": "trust_missing_control_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "and negative_controls.satisfied(expected, check)",
        "replacement": "and True",
        "test": "test_negative_controls.ControlExecutionTests.test_approved_checks_run_once_per_case_and_bind_portable_results"
    },
    {
        "id": "retain_missing_control_evidence",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if not negative_controls.satisfied(check, observed):",
        "replacement": "if False:",
        "test": "test_negative_controls.ControlExecutionTests.test_approved_checks_run_once_per_case_and_bind_portable_results"
    },
    {
        "id": "bind_unenforced_negative_controls",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "if 'negative_controls' in check:",
        "replacement": "if False:",
        "test": "test_negative_controls.ProtocolTests.test_controls_are_explicit_unique_and_cannot_be_claimed_by_ci"
    },
    {
        "id": "trust_unsettled_control",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": " or (control and result['status'] == 'failed')",
        "replacement": "",
        "test": "test_negative_controls.ProtocolTests.test_control_must_settle_even_after_expected_nonzero_exit"
    },
    {
        "id": "continue_controls_after_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if reason or record['drift']:",
        "replacement": "if reason:",
        "test": "test_negative_controls.ControlExecutionTests.test_workspace_checked_after_each_control"
    },
    {
        "id": "inherit_ambient_control",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "env.pop(negative_controls.ENV, None)",
        "replacement": "pass",
        "test": "test_negative_controls.ControlExecutionTests.test_approved_checks_run_once_per_case_and_bind_portable_results"
    },
    {
        "id": "mark_regression_in_environment",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if control is not None and 'regression' not in check:",
        "replacement": "if control is not None:",
        "test": "test_regression.RegressionTests.test_env_shortcut_cannot_prove_historical_rejection"
    },
    {
        "id": "bind_exit_only_regression_ci",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "if 'regression' in check:",
        "replacement": "if False:",
        "test": "test_regression.PolicyTests.test_require_literal_source_and_a_separate_direct_script"
    },
    {
        "id": "ignore_replay_commit_identity",
        "path": "skills/workflow-craft/scripts/twc_lib/negative_controls.py",
        "target": "and row.get('regression', {}).get('commit') == commit",
        "replacement": "",
        "test": "test_regression.PolicyTests.test_historical_receipt_cannot_be_replaced_by_named_control"
    },
    {
        "id": "trust_changed_historical_snapshot",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "same_inputs = regression.matches(expected, check, live_inputs.get(name))",
        "replacement": "same_inputs = True",
        "test": "test_regression.RegressionTests.test_identical_runner_observes_only_the_selected_inputs_and_survives_resume"
    },
    {
        "id": "retain_changed_historical_snapshot",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if not regression.matches(check, observed, identity):",
        "replacement": "if False:",
        "test": "test_regression.RegressionTests.test_identical_runner_observes_only_the_selected_inputs_and_survives_resume"
    },
    {
        "id": "omit_regression_from_approval",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "identity['regression_inputs'] = plan['regression_inputs']",
        "replacement": "pass",
        "test": "test_regression.RegressionTests.test_incremental_approval_binds_captured_bytes_even_when_git_hides_them"
    },
    {
        "id": "bypass_evaluation_lock",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "if script not in locks or any(",
        "replacement": "if any(",
        "test": "test_regression.RegressionTests.test_no_execution_with_unlocked_script"
    },
    {
        "id": "replace_locked_evaluation_helper",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "if locks.keys() & set(spec['paths']):",
        "replacement": "if False:",
        "test": "test_regression.RegressionTests.test_do_not_replace_a_locked_helper"
    },
    {
        "id": "accept_nonancestor_regression",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "or not workspace.succeeds(root, '--no-replace-objects', 'merge-base', '--is-ancestor', commit, 'HEAD')",
        "replacement": "",
        "test": "test_regression.RegressionTests.test_non_ancestor_and_untracked_inputs_are_rejected"
    },
    {
        "id": "ignore_canonical_regression_bytes",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "data = _canonical(root, name, raw, algorithm)",
        "replacement": "data = raw",
        "test": "test_regression.RegressionTests.test_crlf_uses_git_canonical_bytes_for_both_runs"
    },
    {
        "id": "discard_mutated_input_failure",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "result.update(status='incomplete', reason='regression_input_or_cleanup_failed')",
        "replacement": "pass",
        "test": "test_regression.RegressionTests.test_stale_script_and_mutating_script_are_rejected"
    },
    {
        "id": "skip_post_run_regression_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if expected and regression.identities(root,",
        "replacement": "if False and regression.identities(root,",
        "test": "test_regression.RegressionTests.test_external_change_during_historical_run_is_drift"
    },
    {
        "id": "ignore_historical_batch_limit",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "if remaining < 0:",
        "replacement": "if False:",
        "test": "test_regression.RegressionTests.test_batched_history_preserves_binary_names_order_and_duplicates"
    },
    {
        "id": "allow_extra_historical_data",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "if offset != len(raw):",
        "replacement": "if False:",
        "test": "test_regression.RegressionTests.test_invalid_batch_is_never_evidence"
    },
    {
        "id": "trust_substituted_historical_blob",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "or workspace._blob_id(algorithm, data).encode('ascii') != oid",
        "replacement": "",
        "test": "test_regression.RegressionTests.test_invalid_batch_is_never_evidence"
    },
    {
        "id": "accept_partial_historical_paths",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "or entries.keys() != set(paths)",
        "replacement": "",
        "test": "test_regression.RegressionTests.test_batched_history_preserves_binary_names_order_and_duplicates"
    },
    {
        "id": "accept_conflicting_public_examples",
        "path": "skills/workflow-craft/scripts/twc_lib/context.py",
        "target": "if key in seen and seen[key] != expected:",
        "replacement": "if False:",
        "test": "test_contract_init.ContractInitTests.test_examples_reject_invalid_before_write"
    },
    {
        "id": "omit_public_example_prompt",
        "path": "skills/workflow-craft/scripts/twc_lib/context.py",
        "target": "if item['id'] not in supplied",
        "replacement": "if True",
        "test": "test_contract_init.ContractInitTests.test_eval_clarification_is_advisory"
    },
    {
        "id": "trust_any_rejection_marker",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "if negative_controls.historical_marker(check):",
        "replacement": "if True:",
        "test": "test_repair_focus.Signals.test_rejection_requires_a_complete_marker_and_agreement"
    },
    {
        "id": "assume_stale_failure_current",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "current_tree and regression.matches(checks[name], check, live_inputs.get(name))",
        "replacement": "current_tree",
        "test": "test_repair_focus.RepairTests.test_invisible_edits_invalidate_failure_and_retry_chain"
    },
    {
        "id": "inherit_changed_control_streak",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "or regression.observed_input(check) != failed_input",
        "replacement": "or False",
        "test": "test_repair_focus.RepairTests.test_incomplete_controls_cannot_cross_hidden_edits"
    },
    {
        "id": "pick_first_disputed_reason",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "(option['status'], option.get('reason'))",
        "replacement": "option['status']",
        "test": "test_repair_focus.RepairTests.test_conflicting_reasons_are_not_selected_by_file_order"
    },
    {
        "id": "ignore_bad_candidate_receipt",
        "path": "skills/workflow-craft/scripts/twc_lib/records.py",
        "target": "and regression.valid(value['candidate_regression'])",
        "replacement": "and True",
        "test": "test_repair_focus.RepairTests.test_malformed_or_missing_receipt_cannot_direct_a_repair"
    },
    {
        "id": "accept_example_exit_alone",
        "path": "skills/workflow-craft/scripts/twc_lib/example_checks.py",
        "target": "if _matches(self.cases, result):",
        "replacement": "if True:",
        "test": "test_example_checks.ExampleChecks.test_exit_zero_is_insufficient"
    },
    {
        "id": "ignore_example_output_digest",
        "path": "skills/workflow-craft/scripts/twc_lib/example_checks.py",
        "target": "row.get('output_sha256') == digest(buf)",
        "replacement": "True",
        "test": "test_example_checks.ExampleChecks.test_matching_output_binds_current_task_and_pending"
    },
    {
        "id": "skip_example_receipt_on_resume",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "and example_checks.satisfied(expected, check, examples.get(name))",
        "replacement": "and True",
        "test": "test_example_checks.ExampleChecks.test_matching_output_binds_current_task_and_pending"
    },
    {
        "id": "retain_bad_example_receipt",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if not example_checks.satisfied(check, observed, cases):",
        "replacement": "if False:",
        "test": "test_example_checks.ExampleChecks.test_matching_output_binds_current_task_and_pending"
    },
    {
        "id": "allow_duplicate_examples",
        "path": "skills/workflow-craft/scripts/twc_lib/example_checks.py",
        "target": "if key in seen or",
        "replacement": "if False or",
        "test": "test_example_checks.ExampleChecks.test_missing_or_ambiguous_binding_never_executes"
    },
    {
        "id": "treat_example_step_as_ci_proof",
        "path": "skills/workflow-craft/scripts/twc_lib/ci_checks.py",
        "target": "if 'example_adapter' in check:",
        "replacement": "if False:",
        "test": "test_example_checks.ExampleChecks.test_policy_and_ci_cannot_bypass_adapter"
    },
    {
        "id": "miss_repeated_example_mismatch",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "and 'example_result' in check and check.get('exit_code') == 0",
        "replacement": "and False",
        "test": "test_example_checks.ExampleChecks.test_repeated_output_changes_the_advice_but_cannot_pass"
    },
    {
        "id": "disable_adapter_confirmation",
        "path": "skills/workflow-craft/scripts/twc_lib/context.py",
        "target": "if apply:\n        example_checks.validate_bindings(config, validated)",
        "replacement": "if False:\n        example_checks.validate_bindings(config, validated)",
        "test": "test_example_checks.ExampleChecks.test_missing_or_ambiguous_binding_never_executes"
    },
    {
        "id": "accept_missing_example_projection",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "raise WorkflowError(f'Task record {key(ref)} was edited outside prepare; invalid acceptance') from exc",
        "replacement": "derived = None",
        "test": "test_example_checks.ExampleChecks.test_invalid_raw_cases_cannot_hide_behind_missing_projection"
    },
    {
        "id": "run_stale_examples",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if tasks.stale_sources(root, task) or gates.stale_locked_paths(root, task):",
        "replacement": "if False:",
        "test": "test_example_checks.ExampleChecks.test_changed_sources_and_locks_reject_before_execution"
    },
    {
        "id": "trust_unbound_example_number",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "not example_checks.confirmed_mismatch(check, cases)",
        "replacement": "False",
        "test": "test_example_checks.ExampleChecks.test_contradictory_evidence_cannot_direct_or_skip_work"
    },
    {
        "id": "trust_changed_preserved_output",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "if differences:",
        "replacement": "if False:",
        "test": "test_preservation.ComparisonTests.test_zero_exit_on_both_sides_does_not_hide_a_changed_variant"
    },
    {
        "id": "trust_unpinned_shared_input",
        "path": "skills/workflow-craft/scripts/twc_lib/regression.py",
        "target": "if 'preserve' in check and current.keys() - paths - locks.keys():",
        "replacement": "if False:",
        "test": "test_preservation.ComparisonTests.test_shared_dependencies_must_be_locked"
    },
    {
        "id": "reuse_different_preservation_inputs",
        "path": "skills/workflow-craft/scripts/twc_lib/incremental.py",
        "target": "if not preservation.satisfied(check, observed):",
        "replacement": "if False:",
        "test": "test_preservation.ComparisonTests.test_equal_outputs_need_two_executions_and_current_evidence"
    },
    {
        "id": "trust_missing_preservation_binding",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "bound = preservation.satisfied(expected, check)",
        "replacement": "bound = True",
        "test": "test_preservation.ComparisonTests.test_equal_outputs_need_two_executions_and_current_evidence"
    },
    {
        "id": "ignore_preservation_baseline_digest",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "old['output_sha256'] == row['output_sha256']",
        "replacement": "True",
        "test": "test_preservation.ComparisonTests.test_equal_outputs_need_two_executions_and_current_evidence"
    },
    {
        "id": "compare_preservation_after_drift",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "if drift:",
        "replacement": "if False:",
        "test": "test_preservation.ComparisonTests.test_drift_stops_before_historical_execution"
    },
    {
        "id": "allow_mixed_preservation_endings",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "len({x.endswith('\\r') for x in rows}) == 1",
        "replacement": "True",
        "test": "test_preservation.ComparisonTests.test_protocol_must_frame_every_row_even_if_both_outputs_identical"
    },
    {
        "id": "lose_preservation_repair_focus",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "in ('example_output_mismatch', 'preservation_changed')",
        "replacement": "in ('example_output_mismatch',)",
        "test": "test_preservation.ComparisonTests.test_zero_exit_on_both_sides_does_not_hide_a_changed_variant"
    },
    {
        "id": "wrong_preservation_repeat_diagnosis",
        "path": "skills/workflow-craft/scripts/twc_lib/failure_signals.py",
        "target": "if signature[0] == 0 and signature[4] is not None:",
        "replacement": "if False:",
        "test": "test_preservation.ComparisonTests.test_repeat_requires_matching_historical_comparisons"
    },
    {
        "id": "omit_interior_windows",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "range(len(right), -1, -1)",
        "replacement": "[len(right), 0]",
        "test": "test_preservation.EdgePolicyTests.test_two_sided_windows_include_interiors_and_keep_seed_intact"
    },
    {
        "id": "accept_oversized_edge_scan",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "or used > example_checks.MAX_INPUT_BYTES",
        "replacement": "or False",
        "test": "test_preservation.EdgePolicyTests.test_invalid_mode_duplicates_and_over_budget_fail_closed"
    },
    {
        "id": "truncate_edge_scan",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if len(values) >= example_checks.MAX_CASES or",
        "replacement": "if False or",
        "test": "test_preservation.EdgePolicyTests.test_invalid_mode_duplicates_and_over_budget_fail_closed"
    },
    {
        "id": "select_longest_difference",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "key=lambda i: len(values[i - 1])",
        "replacement": "key=lambda i: -len(values[i - 1])",
        "test": "test_preservation.EdgePolicyTests.test_agreement_and_public_text_limits"
    },
    {
        "id": "show_unprintable_edge_input",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "and value.isprintable()",
        "replacement": "and True",
        "test": "test_preservation.EdgePolicyTests.test_agreement_and_public_text_limits"
    },
    {
        "id": "reverse_edge_output_relation",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "return 'historical'",
        "replacement": "return 'candidate'",
        "test": "test_preservation.EdgeTests.test_plan_and_card_show_shortest_executed_difference_only"
    },
    {
        "id": "omit_public_counterexample",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "preservation.show_examples(config, view['checks'], actionable)",
        "replacement": "pass",
        "test": "test_preservation.EdgeTests.test_plan_and_card_show_shortest_executed_difference_only"
    },
    {
        "id": "reuse_incomplete_edge_scan",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "and edge_scan.bound(check['preserve'], result, values)",
        "replacement": "and True",
        "test": "test_preservation.EdgeTests.test_unbound_equal_outputs_are_never_reused"
    },
    {
        "id": "ignore_edge_scan_digest",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "return scan['sha256'] == _checksum(row, receipt, scan)",
        "replacement": "return True",
        "test": "test_preservation.EdgeTests.test_inconsistent_indices_or_checksum_do_not_direct_repairs"
    },
    {
        "id": "show_disputed_edge_example",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "if not scans or any(scan != scans[0] for scan in scans):",
        "replacement": "if not scans:",
        "test": "test_preservation.EdgePolicyTests.test_ambiguous_histories_and_invalid_minimum_hide_examples"
    },
    {
        "id": "ignore_new_regressions",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "regressed = after - before",
        "replacement": "regressed = set()",
        "test": "test_round_history.RoundTests.test_mixed_repair_compares_positions_and_replays"
    },
    {
        "id": "count_every_old_mismatch_as_fixed",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "fixed = before - after",
        "replacement": "fixed = before",
        "test": "test_round_history.RoundTests.test_mixed_repair_compares_positions_and_replays"
    },
    {
        "id": "omit_comparison_at_approval",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "if plan.get('plan_sha256'):",
        "replacement": "if False:",
        "test": "test_round_history.RoundTests.test_changed_history_invalidates_approved_plan_across_trees"
    },
    {
        "id": "accept_misbound_comparison",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "and link['sha256'] == _checksum(row, indices, link['parents'])",
        "replacement": "and True",
        "test": "test_round_history.RoundTests.test_only_complete_bound_results_can_be_reused"
    },
    {
        "id": "hide_comparison_on_resume",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": "view['behavior_changes'] = changes",
        "replacement": "pass",
        "test": "test_round_history.RoundTests.test_mixed_repair_compares_positions_and_replays"
    },
    {
        "id": "skip_prior_retries",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "group = prior",
        "replacement": "return prior",
        "test": "test_round_history.RoundTests.test_flaky_output_and_baseline_drift_suppress_deltas"
    },
    {
        "id": "compare_inconsistent_history",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "or current['baseline'] != other['baseline']",
        "replacement": "or False",
        "test": "test_round_history.RoundTests.test_flaky_output_and_baseline_drift_suppress_deltas"
    },
    {
        "id": "order_parallel_comparisons",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "while len(parents := cursor['comparison']['parents']) == 1:",
        "replacement": "while len(parents := cursor['comparison']['parents']) >= 1:",
        "test": "test_round_history.RoundTests.test_missing_or_ambiguous_prior_never_guesses_order"
    },
    {
        "id": "ignore_competing_failed_check",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if set(active.get(name, ())) == keys",
        "replacement": "if True",
        "test": "test_round_history.RoundTests.test_concurrent_failed_execution_is_not_erased_by_successful_comparison"
    },
    {
        "id": "use_unlocked_preserve_history",
        "path": "skills/workflow-craft/scripts/twc_lib/evidence.py",
        "target": "if any(c.get('example_adapter') or 'preserve' in c for c in plan['checks'].values()):",
        "replacement": "if False:",
        "test": "test_round_history.RoundTests.test_stale_unrelated_task_lock_cannot_enter_history"
    },
    {
        "id": "reopen_first_regression",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "repaired.update(before - after)",
        "replacement": "repaired.update(before ^ after)",
        "test": "test_round_history.HistoryProjectionTests.test_persistent_differences_are_not_reopened"
    },
    {
        "id": "reopen_only_new_failures",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "('reopened', repaired & current)",
        "replacement": "('reopened', repaired & current & (rounds[-1] - rounds[-2]))",
        "test": "test_round_history.RoundTests.test_recurring_failures_and_repaired_cases_are_separate_on_handoff"
    },
    {
        "id": "forget_earlier_repairs",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "repaired.update(before - after)",
        "replacement": "repaired = before - after",
        "test": "test_round_history.HistoryProjectionTests.test_prioritize_flips_and_cap_examples_per_group"
    },
    {
        "id": "count_only_first_flip",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "flips.get(index, 0) + 1",
        "replacement": "1",
        "test": "test_round_history.HistoryProjectionTests.test_prioritize_flips_and_cap_examples_per_group"
    },
    {
        "id": "unbounded_repair_examples",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "[:_MAX_EXAMPLES]",
        "replacement": "[:]",
        "test": "test_round_history.HistoryProjectionTests.test_prioritize_flips_and_cap_examples_per_group"
    },
    {
        "id": "reuse_old_repair",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "_MAX_ROUNDS = 6",
        "replacement": "_MAX_ROUNDS = 7",
        "test": "test_round_history.HistoryProjectionTests.test_bounded_window_excludes_older_repairs_and_unstable_revisits"
    },
    {
        "id": "ignore_unstable_revisit",
        "path": "skills/workflow-craft/scripts/twc_lib/round_history.py",
        "target": "observed.setdefault(key, outcome) != outcome",
        "replacement": "False",
        "test": "test_round_history.HistoryProjectionTests.test_bounded_window_excludes_older_repairs_and_unstable_revisits"
    },
    {
        "id": "leak_unapproved_history_inputs",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "if 'shrink' not in checks[name]['preserve']:",
        "replacement": "if False:",
        "test": "test_round_history.RoundTests.test_plain_checks_and_changed_sources_cannot_show_history_examples"
    },
    {
        "id": "display_unprintable_repair",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "examples = [value for value in candidates if edge_scan._public(value)]",
        "replacement": "examples = list(candidates)",
        "test": "test_round_history.HistoryProjectionTests.test_only_printable_short_inputs_of_opted_in_scans_can_be_displayed"
    },
    {
        "id": "omit_repair_disclosure",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "previously repaired inputs (including nonadjacent ones)",
        "replacement": "other cases",
        "test": "test_round_history.HistoryProjectionTests.test_preview_discloses_nonadjacent_repaired_examples"
    },
    {
        "id": "pair_two_changed_inputs",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if j in changed or current[i - 1] != current[j - 1]:",
        "replacement": "if j == i or current[i - 1] != current[j - 1]:",
        "test": "test_contrast_pairs.ContrastTests.test_only_changed_and_passing_inputs_with_equal_current_outputs"
    },
    {
        "id": "pair_distinct_outputs",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if j in changed or current[i - 1] != current[j - 1]:",
        "replacement": "if j in changed:",
        "test": "test_contrast_pairs.ContrastTests.test_only_changed_and_passing_inputs_with_equal_current_outputs"
    },
    {
        "id": "unbounded_contrast_pairs",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if len(pairs) == _MAX_PAIRS:",
        "replacement": "if False:",
        "test": "test_contrast_pairs.ContrastTests.test_two_edges_and_multiple_failures_bounded_in_input_order"
    },
    {
        "id": "repeat_contrast_edge",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if side and side not in used:",
        "replacement": "if side:",
        "test": "test_contrast_pairs.ContrastTests.test_two_edges_and_multiple_failures_bounded_in_input_order"
    },
    {
        "id": "leak_nonpublic_contrast",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if not _public(first) or not _public(second):",
        "replacement": "if False:",
        "test": "test_contrast_pairs.ContrastTests.test_both_inputs_must_be_public_and_edge_related"
    },
    {
        "id": "allow_invalid_contrast_positions",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "and all(type(i) is int and 1 <= i <= count for i in pair)",
        "replacement": "and True",
        "test": "test_contrast_pairs.ContrastTests.test_pair_indices_and_binding_are_validated_even_with_updated_checksum"
    },
    {
        "id": "ignore_contrast_binding",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if not side or (i, side) in used:",
        "replacement": "if False:",
        "test": "test_contrast_pairs.ContrastTests.test_pair_indices_and_binding_are_validated_even_with_updated_checksum"
    },
    {
        "id": "ignore_pair_in_checksum",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "return link['sha256'] == _pair_checksum(scan, pairs)",
        "replacement": "return True",
        "test": "test_contrast_pairs.PairTests.test_corruption_or_competing_pairs_cannot_direct_repairs"
    },
    {
        "id": "invert_repair_and_keep",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "dict(repair=values[i - 1], keep=values[j - 1])",
        "replacement": "dict(repair=values[j - 1], keep=values[i - 1])",
        "test": "test_contrast_pairs.PairTests.test_nonadjacent_pair_survives_resume_without_exposing_adapter_outputs"
    },
    {
        "id": "omit_pair_disclosure",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "equal now but different historically",
        "replacement": "previously tested",
        "test": "test_contrast_pairs.PairTests.test_preview_explains_disclosure_without_increasing_execution_budget"
    },
    {
        "id": "misread_pair_as_one_endpoint",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "i not in after and j not in after",
        "replacement": "i not in after or j not in after",
        "test": "test_repair_progress.ProjectionTests.test_pair_endpoints_must_both_match_and_shared_inputs_count_once"
    },
    {
        "id": "drop_keep_regression",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "sum(j in after for _, j in links)",
        "replacement": "0",
        "test": "test_repair_progress.ProjectionTests.test_pair_endpoints_must_both_match_and_shared_inputs_count_once"
    },
    {
        "id": "group_distinct_environments",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "canonical(dict(check, preserve=spec))",
        "replacement": "canonical(spec)",
        "test": "test_repair_progress.ProjectionTests.test_distinct_execution_contexts_are_never_joined"
    },
    {
        "id": "ignore_repair_snapshots",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "transition != snapshots",
        "replacement": "False",
        "test": "test_repair_progress.ProjectionTests.test_each_snapshot_and_both_overlap_verdicts_must_agree"
    },
    {
        "id": "prefer_conflicting_overlap",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "outcomes.setdefault(value, state) != state",
        "replacement": "outcomes.setdefault(value, state) != state and False",
        "test": "test_repair_progress.ProjectionTests.test_each_snapshot_and_both_overlap_verdicts_must_agree"
    },
    {
        "id": "wrong_progress_tie",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "if regressed > fixed:",
        "replacement": "if regressed >= fixed:",
        "test": "test_repair_progress.ProjectionTests.test_offsets_and_net_improvement_still_identify_new_regressions"
    },
    {
        "id": "count_initial_failure_as_stalled",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "if not old or len(current['comparison']['indices']) < old:",
        "replacement": "if len(current['comparison']['indices']) < old:",
        "test": "test_repair_progress.ProjectionTests.test_two_edits_without_fewer_differences_ignore_retries_and_stop_on_progress"
    },
    {
        "id": "discard_equal_count_stalls",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "if steps >= 2:",
        "replacement": "if steps > 2:",
        "test": "test_repair_progress.ProjectionTests.test_two_edits_without_fewer_differences_ignore_retries_and_stop_on_progress"
    },
    {
        "id": "prefer_smaller_regressions",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "(-losses[k], k)",
        "replacement": "(losses[k], k)",
        "test": "test_repair_progress.ResumeProgressTests.test_split_runs_rejoin_only_when_complete_and_do_not_affect_readiness"
    },
    {
        "id": "combine_unstable_batch_outputs",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "if seen.setdefault(key, output) != output:",
        "replacement": "if False:",
        "test": "test_repair_progress.ProjectionTests.test_identical_batches_cannot_disagree_even_when_positions_match"
    },
    {
        "id": "enable_plain_pattern_disclosure",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "spec.get('shrink') != 'edges'",
        "replacement": "False",
        "test": "test_edge_patterns.EdgePatternTests.test_no_inference_from_unrelated_occurrences_or_singletons"
    },
    {
        "id": "repeat_shared_trim",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if indices in seen:",
        "replacement": "if False:",
        "test": "test_edge_patterns.EdgePatternTests.test_interior_two_sided_trims_are_deduplicated_and_count_unicode_codepoints"
    },
    {
        "id": "expose_long_edge_pattern",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "if not all(_public(values[i - 1]) for i in indices):",
        "replacement": "if False:",
        "test": "test_edge_patterns.EdgePatternTests.test_any_ineligible_input_suppresses_the_whole_pattern"
    },
    {
        "id": "lose_restored_edge_control",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "min(fixed or passing)",
        "replacement": "min(passing)",
        "test": "test_edge_patterns.EdgePatternTests.test_prefer_new_regression_and_just_repaired_control"
    },
    {
        "id": "hide_new_edge_regression",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "min(regressed or failed)",
        "replacement": "min(failed)",
        "test": "test_edge_patterns.EdgePatternTests.test_prefer_new_regression_and_just_repaired_control"
    },
    {
        "id": "hide_single_input_tradeoff",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "not (fixed and regressed)",
        "replacement": "True",
        "test": "test_edge_patterns.EdgePatternTests.test_prefer_new_regression_and_just_repaired_control"
    },
    {
        "id": "drop_template_trim_direction",
        "path": "skills/workflow-craft/scripts/twc_lib/edge_scan.py",
        "target": "prefix_chars=len(left)",
        "replacement": "prefix_chars=0",
        "test": "test_edge_patterns.EdgePatternTests.test_interior_two_sided_trims_are_deduplicated_and_count_unicode_codepoints"
    },
    {
        "id": "prefer_repeated_over_new_losses",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "-p['regressed'], -p['fixed'], -p['changed']",
        "replacement": "-p['changed'], -p['regressed'], -p['fixed']",
        "test": "test_edge_patterns.EdgePatternTests.test_rank_by_new_losses_then_fixes_then_total_differences_and_limit_to_three"
    },
    {
        "id": "miss_restored_edge_control",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "-p['regressed'], -p['fixed'], -p['changed']",
        "replacement": "-p['regressed'], -p['changed'], -p['fixed']",
        "test": "test_edge_patterns.EdgePatternTests.test_repaired_controls_win_ties_before_the_three_pattern_cutoff"
    },
    {
        "id": "unbounded_pattern_card",
        "path": "skills/workflow-craft/scripts/twc_lib/repair_progress.py",
        "target": "patterns[:3]",
        "replacement": "patterns[:]",
        "test": "test_edge_patterns.EdgePatternTests.test_rank_by_new_losses_then_fixes_then_total_differences_and_limit_to_three"
    },
    {
        "id": "omit_pattern_disclosure",
        "path": "skills/workflow-craft/scripts/twc_lib/preservation.py",
        "target": "a differing and a passing input from distinct seeds",
        "replacement": "examples",
        "test": "test_edge_patterns.EdgePatternTests.test_preview_and_budget"
    },
    {
        "id": "omit_source_from_cards",
        "path": "skills/workflow-craft/scripts/twc_lib/tasks.py",
        "target": ", 'compare_with_history'):",
        "replacement": "):",
        "test": "test_source_review.ResumeTests.test_first_failure_points_to_measured_source_once"
    },
    {
        "id": "disclose_outside_scope",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "and workspace.in_scope(path, scope)",
        "replacement": "and True",
        "test": "test_source_review.SourceTests.test_only_changed_declared_files_in_scope_without_source"
    },
    {
        "id": "include_identical_source",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "and snapshot.historical[path] != snapshot.current[path]",
        "replacement": "and True",
        "test": "test_source_review.SourceTests.test_only_changed_declared_files_in_scope_without_source"
    },
    {
        "id": "confuse_old_and_new_spans",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "_ranges(snapshot.historical[p], snapshot.current[p])",
        "replacement": "_ranges(snapshot.current[p], snapshot.historical[p])",
        "test": "test_source_review.SourceTests.test_inclusive_ranges_cover_separated_edits_and_empty_sides"
    },
    {
        "id": "truncate_edit_span",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "len(lines) - end + 2",
        "replacement": "len(lines) - end",
        "test": "test_source_review.SourceTests.test_inclusive_ranges_cover_separated_edits_and_empty_sides"
    },
    {
        "id": "expose_all_changed_paths",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "changed[:3]",
        "replacement": "changed",
        "test": "test_source_review.SourceTests.test_limit_files_and_omit_unsafe_names_and_nontext_ranges"
    },
    {
        "id": "include_unprintable_source",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "and path.isprintable()",
        "replacement": "and True",
        "test": "test_source_review.SourceTests.test_limit_files_and_omit_unsafe_names_and_nontext_ranges"
    },
    {
        "id": "show_ranges_for_binary",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "if b'\\0' in data:",
        "replacement": "if False:",
        "test": "test_source_review.SourceTests.test_limit_files_and_omit_unsafe_names_and_nontext_ranges"
    },
    {
        "id": "mix_history_revisions",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "or (shared and hint != shared)",
        "replacement": "or False",
        "test": "test_source_review.SourceTests.test_one_live_head_per_check_and_one_shared_source"
    },
    {
        "id": "allow_competing_heads",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "len(heads.get(name, {})) != 1",
        "replacement": "False",
        "test": "test_source_review.SourceTests.test_one_live_head_per_check_and_one_shared_source"
    },
    {
        "id": "collapse_distinct_overflow",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "_Location(tuple(changed), result)",
        "replacement": "_Location(tuple(changed[:3]), result)",
        "test": "test_source_review.SourceTests.test_disagreement_beyond_visible_paths_suppresses_the_entire_hint"
    },
    {
        "id": "ignore_unresolved_sibling",
        "path": "skills/workflow-craft/scripts/twc_lib/source_review.py",
        "target": "if state.get('reason') == 'evidence_order_unresolved':",
        "replacement": "if False:",
        "test": "test_source_review.SourceTests.test_unresolved_sibling_with_no_actionable_head_prevents_global_guidance"
    },
)


def _ignore_copy(_src: str, names: list[str]) -> set[str]:
    return {n for n in names if n in {"__pycache__", ".pytest_cache"} or n.endswith(".pyc")}


def apply_single_mutation(text: str, target: str, replacement: str) -> str:
    count = text.count(target)
    if count != 1:
        raise ValueError(f"Expected exactly 1 occurrence of mutation target, found {count}: {target!r}")
    return text.replace(target, replacement, 1)


def run_mutant(package_root: Path, mutant: dict[str, str], timeout_seconds: int = 60) -> dict[str, Any]:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"twc-mut-{mutant['id']}-") as td:
        sandbox = Path(td) / "pkg"
        sandbox.mkdir()
        shutil.copy2(package_root / "VERSION", sandbox / "VERSION")
        shutil.copy2(package_root / "LICENSE", sandbox / "LICENSE")
        shutil.copytree(package_root / "skills", sandbox / "skills", ignore=_ignore_copy)
        shutil.copytree(package_root / "scripts", sandbox / "scripts", ignore=_ignore_copy)
        shutil.copytree(package_root / "tests", sandbox / "tests", ignore=_ignore_copy)

        target_file = sandbox / mutant["path"]
        original = target_file.read_text(encoding="utf-8")
        try:
            mutated = apply_single_mutation(original, mutant["target"], mutant["replacement"])
        except ValueError as exc:
            return {
                "id": mutant["id"],
                "path": mutant["path"],
                "test": mutant["test"],
                "status": "invalid_target",
                "error": str(exc),
                "duration_seconds": round(time.monotonic() - started, 3),
            }
        target_file.write_text(mutated, encoding="utf-8")

        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        result = _run_target(sandbox, mutant["test"], env, timeout_seconds)
        status = {"passed": "survived", "assertion_failed": "killed"}.get(result["status"], result["status"])
        return dict(result, id=mutant["id"], path=mutant["path"], status=status,
                    duration_seconds=round(time.monotonic() - started, 3))


DEFAULT_WORKERS = min(8, os.cpu_count() or 4)
_SLOW_MUTANT_PRIORITY = {
    "lifecycle_complete_with_uncompleted_child": 0,
    "records_allow_merge_authorized_handoff": 1,
    "handoff_emit_merge_authorized_true": 2,
    "lifecycle_complete_without_passing_checks": 3,
}


def _run_target(package_root, test, env, timeout_seconds):
    try:
        proc, receipt = unittest_receipt.run(package_root, [test], env, cwd=package_root / "tests",
                                            timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        return dict(test=test, status="timeout", returncode=None, tests_run=0)
    status = unittest_receipt.outcome(proc, receipt, test)
    result = dict(test=test, status=status, returncode=proc.returncode, tests_run=(receipt or {}).get("ran", 0))
    if status == "invalid_test":
        result["stderr_tail"] = proc.stderr[-600:]
    return result


def _verify_one_baseline(package_root: Path, test: str, env: dict[str, str], timeout_seconds: int) -> dict[str, Any] | None:
    result = _run_target(package_root, test, env, timeout_seconds)
    if result["status"] != "passed":
        return dict(result, status="baseline_failed", cause=result["status"], expected_tests=1)
    return None


def _verify_baseline(
    package_root: Path,
    tests: list[str],
    timeout_seconds: int = 120,
    workers: int = DEFAULT_WORKERS,
) -> dict[str, Any] | None:
    """Verify every targeted test passes on unmutated code so broken tests never count as kills."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    worker_count = max(1, min(workers, len(tests)))
    if worker_count == 1:
        rows = [_verify_one_baseline(package_root, test, env, timeout_seconds) for test in tests]
    else:
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            rows = list(pool.map(lambda test: _verify_one_baseline(package_root, test, env, timeout_seconds), tests))
    for row in rows:
        if row is not None:
            return row
    return None


def evaluate_mutants(
    package_root: Path = ROOT,
    selected_ids: list[str] | None = None,
    workers: int = DEFAULT_WORKERS,
) -> dict[str, Any]:
    mutants = list(MUTANTS)
    if selected_ids:
        known = {m["id"] for m in mutants}
        unknown = sorted(set(selected_ids) - known)
        if unknown:
            raise ValueError(f"Unknown mutant id(s): {', '.join(unknown)}")
        wanted = set(selected_ids)
        mutants = [m for m in mutants if m["id"] in wanted]

    started = time.monotonic()
    unique_tests = list(dict.fromkeys(m["test"] for m in mutants))
    baseline_error = _verify_baseline(package_root, unique_tests, workers=workers)
    if baseline_error is not None:
        return {
            "schema": "workflow-craft.mutation-check.v1",
            "ok": False,
            "baseline_error": baseline_error,
            "total": len(mutants),
            "killed": 0,
            "survived": [],
            "invalid": ["baseline_failed"],
            "kill_rate": 0.0,
            "duration_seconds": round(time.monotonic() - started, 3),
            "results": [],
        }
    scheduled = sorted(
        enumerate(mutants),
        key=lambda item: (_SLOW_MUTANT_PRIORITY.get(item[1]["id"], 100), item[0]),
    )
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(mutants)))) as pool:
        scheduled_results = list(pool.map(lambda item: (item[0], run_mutant(package_root, item[1])), scheduled))
    results = [row for _, row in sorted(scheduled_results, key=lambda item: item[0])]

    killed = sum(1 for r in results if r["status"] == "killed")
    survived = [r["id"] for r in results if r["status"] == "survived"]
    invalid = [r["id"] for r in results if r["status"] not in {"killed", "survived"}]
    return {
        "schema": "workflow-craft.mutation-check.v1",
        "ok": killed == len(mutants) and killed > 0,
        "baseline_tests_passed": len(unique_tests),
        "total": len(results),
        "killed": killed,
        "survived": survived,
        "invalid": invalid,
        "kill_rate": round(killed / len(results), 4) if results else 0.0,
        "duration_seconds": round(time.monotonic() - started, 3),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutant", action="append", default=[], help="Run only specific mutant id(s)")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="Parallel worker count")
    parser.add_argument("--list", action="store_true", help="List configured mutants without running")
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps({"mutants": [m["id"] for m in MUTANTS]}, indent=2))
        return 0
    try:
        report = evaluate_mutants(ROOT, selected_ids=args.mutant or None, workers=args.workers)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

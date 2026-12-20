"""Conservative diagnosis of repeated identical current verification failures."""
import re

from . import negative_controls, records


# Hints only. A subprocess can print arbitrary text, including fake tracebacks.
# Never retain a matched line, dependency name, path, or command.
_OUTPUT_SIGNALS = (
    ('module_not_found', re.compile(r"^(?:ModuleNotFoundError: No module named |Error \[ERR_MODULE_NOT_FOUND\]:|Error: Cannot find module )")),
    ('syntax_error', re.compile(r'^(?:SyntaxError|IndentationError|TabError):')),
    ('assertion_error', re.compile(r'^AssertionError(?:$|:| \[ERR_ASSERTION\]:)')),
)


def output_signal(tail):
    for line in reversed(tail.splitlines()):
        for signal, pattern in _OUTPUT_SIGNALS:
            if pattern.match(line.strip()):
                return signal
    return None


_PRESERVATION = {
    'preservation_changed': 'review_preservation_difference',
    'preservation_output_invalid': 'inspect_adapter_output',
    'preservation_baseline_failed': 'inspect_historical_execution',
}


def guidance(check, expected, drift):
    """Project only a closed vocabulary. Never infer a specific cause from an exit number."""
    reason = check.get('reason')
    if reason == 'earlier_check_did_not_complete':
        return None
    if drift:
        return 'review_input_drift'
    if check['status'] == 'not_run' and reason == 'executable_or_cwd_missing':
        return 'check_executable_and_working_directory'
    if check['status'] == 'incomplete':
        if 'preserve' in expected and reason in _PRESERVATION:
            return _PRESERVATION[reason]
        if reason == 'example_output_mismatch' and expected.get('example_adapter'):
            return 'compare_public_example_outputs'
        if reason == 'regression_input_or_cleanup_failed':
            return 'inspect_regression_inputs_and_cleanup'
        if reason == 'negative_control_accepted':
            return 'review_assertions_and_test_target'
        if reason in ('negative_control_mismatch', 'negative_control_incomplete'):
            return 'inspect_negative_control_execution'
        if reason in ('unittest_summary_invalid', 'unittest_too_few_passed'):
            return 'inspect_unittest_discovery_and_skips'
        return {'timeout': 'inspect_timeout', 'cancelled': 'review_interruption'}.get(
            reason, 'inspect_execution_environment')
    if check['status'] != 'failed':
        return None
    if reason == 'module_not_found':
        return 'check_dependency_and_import_path'
    if reason == 'syntax_error':
        return 'inspect_source_syntax'
    if 'regression' in expected:
        # A marker describes the candidate's output. It never certifies that a control ran.
        if negative_controls.historical_marker(check):
            return 'review_historical_rejection_marker'
        return 'investigate_unexpected_regression_failure'
    if expected.get('layer') == 'eval':
        return 'compare_evaluation_with_acceptance'
    if reason == 'assertion_error':
        return 'compare_expected_and_actual'
    return None


def current_guidance(config, heads):
    """Concurrent evidence can suggest a next step only when every current head agrees."""
    result = {}
    for name, candidates in heads.items():
        if not candidates:
            continue
        expected = config['checks'][name]
        command = records.check_command(expected)
        hints = {guidance(check, expected, row['drift']) if records.check_command(check) == command else None
                 for _, row, check in candidates.values()}
        if len(hints) == 1 and None not in hints:
            result[name] = hints.pop()
    return result


def repair_focus(criteria, states, hints):
    # Only link checks that the author paired on this very criterion. Do not
    # attribute a shared check's failure to an individual input or example.
    result = {}
    for row in criteria:
        if row['status'] != 'failed':
            continue
        passed = [k for k in row['checks'] if states[k]['status'] == 'passed'
                  and states[k].get('layer') != 'eval']
        failed = [k for k in row['checks']
                  if (states[k]['status'] == 'failed'
                      or states[k].get('reason') in ('example_output_mismatch', 'preservation_changed'))
                  and states[k].get('layer') == 'eval' and k in hints]
        if passed and failed:
            result[row['id']] = dict(passed=passed, failed_eval=failed)
    return result


def _signature(row, check, command):
    mismatch = (check.get('status') == 'incomplete' and check.get('reason') == 'example_output_mismatch'
                and 'example_result' in check and check.get('exit_code') == 0)
    preserved = (check.get('status') == 'incomplete' and check.get('reason') == 'preservation_changed'
                 and 'preservation' in check and check.get('exit_code') == 0)
    mismatch = mismatch or preserved
    if row.get('drift') or (check.get('status') != 'failed' and not mismatch):
        return None
    code, output = check.get('exit_code'), check.get('output_sha256')
    if (type(code) is not int or (code == 0 and not mismatch) or type(check.get('output_bytes')) is not int
            or check['output_bytes'] <= 0 or not isinstance(output, str)
            or re.fullmatch(r'[0-9a-f]{64}', output) is None):
        return None
    if records.check_command(check) == command:
        return code, output, check.get('candidate_regression'), check.get('example_result'), check.get('preservation')
    return None


def _chain(nodes, heads, command):
    if len(heads) != 1:
        return None
    current = next(iter(heads))
    signature = _signature(*nodes[current][1:], command)
    if signature is None:
        return None
    seen = set()
    while current in nodes and current not in seen:
        _, row, check = nodes[current]
        if _signature(row, check, command) != signature:
            break
        seen.add(current)
        parents = check.get('supersedes', [])
        if len(parents) != 1 or parents[0] not in nodes:
            break
        current = parents[0]
        if current in seen:
            return None
    if len(seen) >= 3:
        reason = 'same_example_mismatch' if signature[0] == 0 else 'same_exit_and_output'
        if signature[0] == 0 and signature[4] is not None:
            reason = 'same_preservation_difference'
        return dict(count=len(seen), exit_code=signature[0], reason=reason)
    return None


def repeated_failures(config, graph, heads):
    """Use the exact same observations as check_states, never timestamps or filenames."""
    result = {}
    for name, entries in graph.items():
        if len(entries) < 3 or name not in heads:
            continue
        expected = config['checks'][name]
        command = records.check_command(expected)
        signal = _chain(entries, heads[name], command)
        if signal:
            result[name] = signal
    return result


def _stale_causes(row, ref, task, code, policy_hash, runtime):
    """Compare only fields that independently establish a difference."""
    causes = set()
    if row.get('kind') != 'VerificationRecord' or row.get('schema_version') != 2 or row.get('task_ref') != ref:
        causes.add('evidence_context_changed')
    if row.get('contract_sha256') != task['contract_sha256']:
        causes.add('task_contract_changed')
    if not records.same_revision(row, task):
        causes.add('task_revision_changed')
    if row.get('policy_sha256') != policy_hash:
        causes.add('policy_changed')
    if row.get('toolchain') != runtime:
        causes.add('toolchain_changed')
    old = row.get('code')
    if not isinstance(old, dict):
        causes.add('fingerprint_missing')
        return causes
    if not old.get('fingerprint_complete') or not code.get('fingerprint_complete') or not old.get('tree_sha256') or not code.get('tree_sha256'):
        causes.add('fingerprint_missing')
    elif old['tree_sha256'] != code['tree_sha256']:
        causes.add('code_content_changed')
    if old.get('base') != code.get('base'):
        causes.add('base_changed')
    return causes


def _common_stale(rows, names, ref, task, code, policy_hash, runtime):
    """Intersect reasons in a single traversal, without choosing a record by wall clock."""
    common = {}
    for _, row in rows:
        attempted = {check['check'] for check in row['checks']
                     if check['check'] in names and check['status'] != 'not_run'}
        if not attempted:
            continue
        differences = _stale_causes(row, ref, task, code, policy_hash, runtime)
        if not differences:
            continue
        for name in attempted:
            common[name] = common.get(name, differences) & differences
    return {name: sorted(reasons) or ['multiple_stale_histories'] for name, reasons in common.items()}


def evidence_causes(config, ref, task, rows, code, policy_hash, runtime, heads, states):
    """Expose only shared, observable differences. No paths, output, time guesses or gate decisions."""
    checks = config.get('checks', {})
    stale = {name for name, state in states.items() if name in checks and state['status'] == 'stale'}
    result = _common_stale(rows, stale, ref, task, code, policy_hash, runtime) if stale else {}
    for name, state in states.items():
        if name not in checks or state['status'] != 'incomplete':
            continue
        causes = set()
        if state.get('reason') in ('evidence_order_unresolved', 'regression_inputs_changed'):
            causes.add(state['reason'])
        candidates = heads.get(name, {}).values()
        if candidates:
            expected = records.check_command(checks[name])
            if all(records.check_command(check) != expected for _, _, check in candidates):
                causes.add('command_changed')
            if all(row.get('drift') for _, row, _ in candidates):
                causes.add('input_drift')
        if causes:
            result[name] = sorted(causes)
    return result

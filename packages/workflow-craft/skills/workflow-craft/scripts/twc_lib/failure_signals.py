"""Conservative diagnosis of repeated identical current verification failures."""
import re

from . import records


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
        return {'timeout': 'inspect_timeout', 'cancelled': 'review_interruption'}.get(
            reason, 'inspect_execution_environment')
    if check['status'] != 'failed':
        return None
    if reason == 'module_not_found':
        return 'check_dependency_and_import_path'
    if reason == 'syntax_error':
        return 'inspect_source_syntax'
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
        command = records.command_hash(expected['argv'], expected.get('cwd', '.'))
        hints = {guidance(check, expected, row['drift']) if records.check_command(check) == command else None
                 for _, row, check in candidates.values()}
        if len(hints) == 1 and None not in hints:
            result[name] = hints.pop()
    return result


def _signature(row, check, command):
    if row.get('drift') or check.get('status') != 'failed':
        return None
    code, output = check.get('exit_code'), check.get('output_sha256')
    if (type(code) is not int or code == 0 or type(check.get('output_bytes')) is not int
            or check['output_bytes'] <= 0 or not isinstance(output, str)
            or re.fullmatch(r'[0-9a-f]{64}', output) is None):
        return None
    return (code, output) if records.check_command(check) == command else None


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
        return dict(count=len(seen), exit_code=signature[0], reason='same_exit_and_output')
    return None


def repeated_failures(config, graph, heads):
    """Use the exact same observations as check_states, never timestamps or filenames."""
    result = {}
    for name, entries in graph.items():
        if len(entries) < 3:
            continue
        expected = config['checks'][name]
        command = records.command_hash(expected['argv'], expected.get('cwd', '.'))
        signal = _chain(entries, heads[name], command)
        if signal:
            result[name] = signal
    return result

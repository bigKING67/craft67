"""Conservative diagnosis of repeated identical current verification failures."""
import re

from . import records


def _signature(row, check, command):
    if row.get('drift') or check.get('status') != 'failed':
        return None
    code, output = check.get('exit_code'), check.get('output_sha256')
    if (type(code) is not int or code == 0 or type(check.get('output_bytes')) is not int
            or check['output_bytes'] <= 0 or not isinstance(output, str)
            or re.fullmatch(r'[0-9a-f]{64}', output) is None):
        return None
    actual = check.get('command_sha256')
    if actual is None and 'argv' in check:
        actual = records.command_hash(check['argv'], check['cwd'])
    return (code, output) if actual == command else None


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

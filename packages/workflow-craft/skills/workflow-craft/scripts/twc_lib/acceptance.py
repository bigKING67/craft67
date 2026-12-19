"""Per-criterion evidence from current checks and pinned scripts, never from a saved summary."""
from pathlib import PurePosixPath, PureWindowsPath
import re

from .models import digest

EMPTY_SCRIPT = digest(b'')


def _script(check):
    """Recognize only unambiguous direct script invocations. Never run or expand argv."""
    args = check['argv']
    name = PureWindowsPath(args[0]).name.lower().removesuffix('.exe')
    index = 1
    if re.fullmatch(r'python(?:3(?:\.\d+)?)?', name):
        extensions = ('.py',)
        while index < len(args) and args[index] in ('-I', '-B', '-s', '-E', '-S'):
            index += 1
    elif name in ('node', 'nodejs'):
        extensions = ('.js', '.mjs', '.cjs')
    else:
        return None
    if index < len(args) and args[index] == '--':
        index += 1
    if index == len(args):
        return None
    operand = args[index]
    if operand.startswith('-') or not operand.endswith(extensions):
        return None
    path = PurePosixPath(check.get('cwd', '.')) / operand
    if path.is_absolute() or '..' in path.parts or '\\' in operand or PureWindowsPath(operand).drive:
        return None
    return path.as_posix()


def _pair(primary, evaluation, scripts, locked):
    if not primary:
        return 'missing_primary'
    if not evaluation:
        return 'missing_eval'
    inputs = {name: scripts[name] for name in primary + evaluation}
    if any(path is None for path in inputs.values()):
        return 'unsupported_runner'
    if any(path not in locked for path in inputs.values()):
        return 'unlocked_script'
    if any(locked[path] == EMPTY_SCRIPT for path in inputs.values()):
        return 'empty_script'
    originals = {locked[inputs[name]] for name in primary}
    if any(locked[inputs[name]] in originals for name in evaluation):
        return 'same_script'
    return None


def coverage(config, task, criteria, stale_locked):
    """Report structural gaps. A distinct input cannot establish quality or reviewer identity."""
    checks = config.get('checks', {})
    declared = (task.get('contract') or {}).get('locked_paths')
    locked = {row['path']: row['sha256'] for row in task.get('locked', ())} if declared else {}
    scripts = {name: _script(check) for name, check in checks.items()}
    pairs, gaps, manual = {}, {}, []
    for row in criteria:
        key, names = row['id'], row['checks']
        if not names:
            manual.append(key)
            continue
        if any(name not in checks for name in names):
            gaps.setdefault('unknown_check', []).append(key)
            continue
        primary = [name for name in names if checks[name].get('layer') != 'eval']
        evaluation = [name for name in names if checks[name].get('layer') == 'eval']
        issue = _pair(primary, evaluation, scripts, locked)
        if issue:
            gaps.setdefault(issue, []).append(key)
        elif stale_locked:
            gaps.setdefault('stale_lock', []).append(key)
        elif row['status'] != 'verified':
            gaps.setdefault('evidence_not_current', []).append(key)
        else:
            pairs[key] = dict(primary=primary, evaluation=evaluation)
    return dict(pairs=pairs, gaps=gaps, manual=manual)

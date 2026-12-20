"""Small exchange contracts and safe local artifact boundaries."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import uuid


TASK_DEPENDENCY_RE = re.compile(r'^(?:local:[a-z0-9][a-z0-9_-]{0,63}|(?:issue|pr):[1-9][0-9]*)$')
COMPLEXITY_LEVELS = ('L0', 'L1', 'L2')
RISK_LEVELS = ('normal', 'elevated', 'critical')


def is_task_dependency_ref(value):
    return isinstance(value, str) and bool(TASK_DEPENDENCY_RE.fullmatch(value))


class WorkflowError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode()


def envelope(kind, **fields):
    return dict(schema_version=2, kind=kind, run_id=uuid.uuid4().hex, created_at=now(), **fields)


def read_json(path):
    try:
        path = Path(path)
        if path.stat().st_size > 4 * 1024 * 1024:
            raise WorkflowError('JSON artifact exceeds 4 MiB')
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, RecursionError) as exc:
        raise WorkflowError('Cannot read JSON artifact') from exc


def relative_path(root, value, *, must_exist=False):
    path = Path(value)
    if path.is_absolute() or '..' in path.parts or '\\' in str(value):
        raise WorkflowError('Expected a repository-relative path without traversal')
    from .layout import historical_path
    path = historical_path(root, path)
    target = root / path
    if not target.resolve().is_relative_to(root.resolve()):
        raise WorkflowError('Path escapes repository')
    if must_exist and not target.exists():
        raise WorkflowError('Referenced path does not exist')
    return target


def local_directory(root):
    from . import layout
    directory = layout.directory(root)
    path = directory / 'local'
    if layout.unsafe(path):
        raise WorkflowError('Workflow local directory cannot be a symlink or reparse point')
    from .workspace import git
    relative = path.relative_to(root).as_posix()
    if git(root, 'ls-files', '--', relative).strip():
        raise WorkflowError('Local workflow state is tracked; fix ignore/tracking before writing')
    if not git(root, 'check-ignore', '--no-index', relative + '/probe', allowed=(0, 1)).strip():
        raise WorkflowError('Ignore ' + relative + '/ before writing workflow artifacts')
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def save_local(root, category, value, suffix='json'):
    run_id = value['run_id']
    if not re.fullmatch(r'[a-f0-9]{32}', run_id):
        raise WorkflowError('Invalid run identifier')
    path = local_target(root, category, f'{run_id}.{suffix}')
    with path.open('x', encoding='utf-8') as stream:
        os.chmod(path, 0o600)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return path.relative_to(root).as_posix()


def local_target(root, category, filename):
    """Preflight the actual destination; an ignored probe alone proves nothing."""
    from .workspace import git
    if category not in ('', 'packets', 'evidence', 'handoffs', 'sessions') or not re.fullmatch(r'[A-Za-z0-9_.-]+', filename):
        raise WorkflowError('Invalid local artifact destination')
    base = local_directory(root) / category
    if base.is_symlink():
        raise WorkflowError('Artifact directory cannot be a symlink')
    path = base / filename
    if path.is_symlink():
        raise WorkflowError('Artifact destination cannot be a symlink')
    relative = path.relative_to(root).as_posix()
    if (git(root, 'ls-files', '--', relative).strip()
            or not git(root, 'check-ignore', '--no-index', relative, allowed=(0, 1)).strip()):
        raise WorkflowError('Actual workflow artifact must be untracked and Git ignored')
    base.mkdir(exist_ok=True, mode=0o700)
    return path


def task_ref(config, value):
    local = re.fullmatch(r'local:([a-z0-9][a-z0-9_-]{0,63})', value)
    if local:
        project_id = config.get('project_id')
        if not isinstance(project_id, str) or not re.fullmatch(r'[a-f0-9]{32}', project_id):
            raise WorkflowError('Local tasks require project identity; preview and apply mode configuration first')
        return dict(provider='local', project_id=project_id, type='local', slug=local[1])
    match = re.fullmatch(r'(issue|pr):([1-9][0-9]*)', value)
    if not match:
        raise WorkflowError('Task must be local:<slug>, issue:<positive number> or pr:<positive number>')
    source = config.get('coordination')
    if not source:
        raise WorkflowError('Platform tasks require an explicit platform connection; use local:<slug> for local work')
    return dict(provider=source['provider'], instance=source['base_url'].rstrip('/'),
                repository=source['repository'], type=match[1], number=int(match[2]))


def task_label(ref):
    """Validate task identity before using it in a path or resolving a stored binding."""
    if isinstance(ref, dict) and ref.get('type') == 'local':
        if (set(ref) == {'provider', 'project_id', 'type', 'slug'} and ref['provider'] == 'local'
                and isinstance(ref['project_id'], str) and re.fullmatch(r'[a-f0-9]{32}', ref['project_id'])
                and isinstance(ref['slug'], str) and re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', ref['slug'])):
            return 'local:' + ref['slug']
    elif (isinstance(ref, dict) and ref.get('type') in ('issue', 'pr')
          and type(ref.get('number')) is int and ref['number'] > 0):
        return f'{ref["type"]}:{ref["number"]}'
    raise WorkflowError('Invalid task binding/reference; prepare the current task with --rebind')


def _validate_contract_scope(scope, root, hint):
    for path in scope:
        if any(ch in path for ch in ('*', '?', '[', ']')):
            raise WorkflowError('Contract scope must use literal file/directory paths (e.g. "src"), not glob patterns' + hint)
        relative_path(root, path)


def validate_contract(value, root, *, personal=False):
    hint = ' (use `contract init` or see assets/templates/task-contract.json)'
    if not isinstance(value, dict):
        raise WorkflowError('Contract must be a JSON object' + hint)
    allowed = {'goal', 'non_goals', 'scope', 'dependencies', 'acceptance', 'integrator',
               'contracts', 'complexity', 'risk', 'locked_paths'}
    if set(value) - allowed:
        raise WorkflowError('Unknown contract fields; owner/status belong to the collaboration platform' + hint)
    if personal and 'integrator' not in value:
        value = dict(value, integrator='')
    for name in (('goal',) if personal else ('goal', 'integrator')):
        if not isinstance(value.get(name), str) or not value[name].strip():
            raise WorkflowError(f'Contract requires {name}' + hint)
    if not isinstance(value.get('integrator'), str):
        raise WorkflowError('Contract integrator must be a string' + hint)
    for name in ('non_goals', 'scope', 'dependencies', 'contracts'):
        items = value.get(name)
        if not isinstance(items, list) or any(not isinstance(x, str) or not x.strip() for x in items):
            raise WorkflowError(f'Contract requires a string array: {name}' + hint)
    if not isinstance(value.get('acceptance'), list):
        raise WorkflowError('Contract requires an acceptance array' + hint)
    acceptance_items(value)
    if not value['scope'] or not value['acceptance']:
        raise WorkflowError('Contract scope and acceptance cannot be empty' + hint)
    _validate_contract_scope(value['scope'], root, hint)
    if value.get('complexity') not in COMPLEXITY_LEVELS:
        raise WorkflowError('complexity must be L0/L1/L2')
    if value.get('risk') not in RISK_LEVELS:
        raise WorkflowError('risk must be normal/elevated/critical')
    if any(not (x.startswith(('https://', 'http://')) or is_task_dependency_ref(x)) for x in value['dependencies']):
        raise WorkflowError('Dependencies must be authoritative http(s) URLs or task refs (local:<slug>, issue:<N>, pr:<N>)')
    for path in value['contracts']:
        relative_path(root, path, must_exist=True)
    from . import gates
    gates.validate_contract_locked_paths(value, root)
    return value


def acceptance_items(contract):
    """Numbered acceptance criteria. A plain string has no mapped check and needs human review."""
    if contract is not None and not isinstance(contract, dict):
        raise WorkflowError('Contract must be a JSON object')
    raw = (contract or {}).get('acceptance', [])
    if not isinstance(raw, list):
        raise WorkflowError('Contract requires an acceptance array')
    explicit = {item['id'] for item in raw if isinstance(item, dict) and isinstance(item.get('id'), str)}
    from . import example_checks
    adapters = set()
    items, seen, counter = [], set(), 0
    for item in raw:
        if isinstance(item, str):
            item = dict(text=item)
        if not isinstance(item, dict) or set(item) - {'id', 'text', 'checks', 'examples'}:
            raise WorkflowError('Acceptance items are strings or objects with id/text/checks')
        identifier = item.get('id')
        while identifier is None:
            counter += 1
            identifier = f'AC-{counter}' if f'AC-{counter}' not in explicit else None
        text, checks = item.get('text'), item.get('checks', [])
        if (not isinstance(identifier, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', identifier)
                or identifier in seen):
            raise WorkflowError('Acceptance ids must be unique short identifiers')
        if not isinstance(text, str) or not text.strip():
            raise WorkflowError('Acceptance items require text')
        if not isinstance(checks, list) or any(not isinstance(x, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', x)
                                               for x in checks):
            raise WorkflowError('Acceptance checks must name configured checks')
        seen.add(identifier)
        text = text.strip()
        if 'examples' in item:
            text += example_checks.render(item['examples'], checks, adapters)
        items.append(dict(id=identifier, text=text, checks=list(dict.fromkeys(checks))))
    return items

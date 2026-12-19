"""Select early feedback from declared inputs. Never decide evidence freshness."""
from graphlib import CycleError, TopologicalSorter
from pathlib import PurePosixPath, PureWindowsPath

from . import gates, layout
from .models import WorkflowError
from .workspace import branch_changes, in_scope


def _entries(check, key):
    if key not in check:
        return ()
    values = check[key]
    if (not isinstance(values, list) or not values or any(not isinstance(v, str) or not v for v in values)
            or len(set(values)) != len(values)):
        raise WorkflowError(f'Check {key} must be a nonempty list of unique strings')
    return values


def validate(checks):
    graph = {}
    for name, cfg in checks.items():
        for path in _entries(cfg, 'input_paths'):
            posix = PurePosixPath(path)
            if (path != path.strip() or path != posix.as_posix() or not posix.parts or posix.is_absolute()
                    or PureWindowsPath(path).drive or '..' in posix.parts
                    or any(c in path for c in '\0\r\n\\*?[]') or in_scope(path, layout.TASK_PATHS)):
                raise WorkflowError('Check input_paths require literal repository-relative files or directories')
        graph[name] = _entries(cfg, 'affected_by')
        if set(graph[name]) - checks.keys():
            raise WorkflowError('Unknown check in affected_by')
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        raise WorkflowError('Cycle in affected_by checks') from exc


def _match(checks, paths):
    # Build the prefix index once. Unmapped changes cannot justify narrowing.
    owners, reasons, ancestors = {}, {}, set()
    for name, cfg in checks.items():
        for path in cfg.get('input_paths', ()):
            owners.setdefault(path, set()).add(name)
            ancestors.update(PurePosixPath(path).parents)
        if cfg.get('hermetic') is not True:
            reasons[name] = 'not_declared_hermetic'
        elif not cfg.get('input_paths'):
            reasons[name] = 'undeclared_inputs'
    for path in paths:
        file = PurePosixPath(path)
        if file in ancestors:
            return {}, 'input_ancestor_changed'
        matched = set()
        for prefix in (file, *file.parents):
            matched.update(owners.get(prefix.as_posix(), ()))
        if not matched:
            return {}, 'unmapped_change'
        for name in matched:
            reasons.setdefault(name, 'input_changed')
    # Edges only propagate impact. They do not schedule processes or declare prerequisites.
    graph = {name: cfg.get('affected_by', ()) for name, cfg in checks.items()}
    for name in TopologicalSorter(graph).static_order():
        if any(parent in reasons for parent in graph[name]):
            reasons.setdefault(name, 'upstream_affected')
    return reasons, None


def _aliased(root, paths):
    seen = set()
    for path in paths:
        current = root
        for part in PurePosixPath(path).parts:
            current = current / part
            if current not in seen and layout.unsafe(current):
                return True
            seen.add(current)
    return False


def choose(root, config, code, fallback):
    checks = config['checks']
    paths, reasons = None, {}
    if not fallback:
        paths = branch_changes(root, code['merge_base'], code['changes'], head=code['head'])
        protected = (*layout.NAMES, *gates.DEFAULT_GATE_PATHS, *config['integration'].get('protected_paths', ()))
        protected_parents = {p for path in protected for p in PurePosixPath(path).parents}
        inputs = {path for cfg in checks.values() for path in cfg.get('input_paths', ())}
        if not paths:
            fallback = 'no_code_changes'
        elif any(in_scope(p, protected) or PurePosixPath(p) in protected_parents
                 or PurePosixPath(p).name in ('.gitignore', '.gitattributes', '.gitmodules')
                 for p in paths):
            fallback = 'protected_change'
        elif _aliased(root, inputs | set(protected)):
            fallback = 'aliased_input'
        else:
            reasons, fallback = _match(checks, paths)
    if fallback:
        reasons = dict.fromkeys(checks, fallback)
    return dict(changed_paths=paths,
                fallback=fallback, reasons={name: reasons[name] for name in checks if name in reasons},
                deferred=[name for name in checks if name not in reasons])

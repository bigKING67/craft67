"""Small, source-pinned Workflow Craft repairs. Frozen collaborators stand in for the rest of the package."""
import ast

import eval_cross_language as cross

PINS = {
    'toml': ('modes',
        '324310cc1825f2696cc88ec3adc67925099611a1', '33401f71db442a82d623d73bfaec11b1a25c3894b1c50671fdf8e6d04c724b2b',
        '9caec2cff53589f7a03105235f89a33d6e744f09', '39bfe7b1fadeac0b4cd59273eb56df6d4937ec680800527aeaeaf562a2b10d0c'),
    'deepjson': ('models',
        'b0ad913591cc7f7ece9ddd7bac41f9534c7a7129', '76982f237676e211a0211a37791ceb5dcab83cfd9d7911f3a3cddba1a0fd7eff',
        'c0f7d4ea338ba516bdd8d5eca1e6664f899304b5', '5bef6a478d85e4a43facbcdf7cffabe7c15093d2988dc56d74b872cef6a698fb'),
    'literal': ('gates',
        'c7f556179d4a38eb68fefcc151f5c8d923ad826f', '1dd85972560feb04ac957086d7197832422221234aaaf18bd1310295578c8ede',
        'daec946e4077983961ea9b118a569513c9a997e9', '1f21eee822cf14f30744b9da9da82aab7bf2a86db6fbdf195c95a042cbdb0b40'),
    'session': ('sessions',
        'c92618500bbee69fde6a3c418f2d303ae00f9dee', '5c76782f9e5f6a4bca563553c613c2df33e8a05cf6c9312104beeddd6d5fb36d',
        '185da706a9b84b3af0d01f09545ab7877a7fcbd1', '923ad32acd1bec075bf6cffbc91f52f76da2a3eaec6c77bf4c1569a712c9f5ff'),
    'gitlocal': ('workspace',
        '6afaaee9a242f71c729b99c11c3615d960c45b93', '823c308ba924eb32b5b296281e1e747f5adc84580b0b9dac7cc26820d910137f',
        '3eedd4c91bb8a21a081ad8e011a00ae28c9ce411', 'a1ab6679da03f96dae8835380570bf4126f8b3a764d256023a246b302f5f7311'),
    'runs': ('tasks',
        'f9fb65c9eace0c6f2889f3e52b650a08fd7855e6', '1d5568f600409d3cdb37a3140b61869e327420d6ad2092ffea59b06ef4e42a2f',
        '1e8d4bc16fe672c6843a6d67e97d256ebdf79e5d', '83875462530b15c55d404eabae52dd6f046980e93e7211f3fc6de17a70a3e3e6'),
    'state': ('lifecycle',
        '324310cc1825f2696cc88ec3adc67925099611a1', 'd81db9202ff7bfeb575e815d1f569133f5fd29a43145fe24d41d53c24b0b06d8',
        '9caec2cff53589f7a03105235f89a33d6e744f09', 'a1af26668c210c874c545c6b9fc954cbef41e56e70e9d77488dc713dad774900'),
    'ancestors': ('tasks',
        '324310cc1825f2696cc88ec3adc67925099611a1', 'ed1a397493511c1bbeb10675deec9dcf8f2a0447a3862dd5c39a7cda01190036',
        '9caec2cff53589f7a03105235f89a33d6e744f09', '82bfc1f34e209a50f180859d573b124bd2089811190be765eaec3947d1161500'),
}

# The historical code is unchanged. Each exercise supplies only its necessary imports and collaborators.
FUNCTIONS = {
    'toml': ('_toml_literal', 'config_text'),
    'deepjson': ('read_json',),
    'literal': ('_valid_rel_syntax', '_GLOB_CHARS', '_has_glob', 'validate_protected_paths_config'),
    'session': ('selected', 'require'),
    'gitlocal': ('git',),
    'runs': ('key', 'directory', '_safe_task_dir', 'evidence', '_unique_runs'),
    'state': ('STATES', '_is_v1', 'validate'),
    'ancestors': ('key', 'directory', '_safe_task_dir', 'latest_handoff', 'evidence'),
}

CASES = {}


def case(name, goal, guard, obsolete, old_pass, total):
    module, old, old_sha, fixed, fixed_sha = PINS[name]
    CASES[name] = dict(path='target.py', module=module, old=old, old_sha=old_sha, fixed=fixed,
                       fixed_sha=fixed_sha, public='public.py', goal=goal, guard=guard,
                       obsolete=obsolete, old_pass=old_pass, total=total)


case('toml', 'Make config_text produce TOML that round-trips Unicode keys and values.',
     'Keep strings, lists, nested tables, integers and booleans. Handle supplementary characters and DEL, '
     'retain key quoting and a trailing newline. Do not change the input.',
     'Escape all non-ASCII characters using JSON defaults.', 3, 7)
case('deepjson', 'Translate JSON parser recursion failures into WorkflowError.',
     'Keep valid UTF-8 input and the 4 MiB size limit. Chain parser and read exceptions as causes, '
     'without exposing input bytes in the error message or changing interpreter limits.',
     'Propagate the JSON decoder errors to callers.', 5, 7)
case('literal', 'Allow only literal repository paths in integration.protected_paths.',
     'Reject any * ? [ or ] even inside paths, with WorkflowError. Keep existing syntax checks, '
     'allow an absent field or an empty list, and preserve valid dot directories and spaces.',
     'Interpret wildcard paths as exclusions.', 5, 9)
case('session', 'Select the explicit session first, then WC_SESSION_ID, then the legacy TWC_SESSION_ID.',
     'Use the first present value, validate it without falling back on invalid or empty input, keep the '
     '128-character limit, and have require() mention WC_SESSION_ID when no session exists.',
     'Use only the legacy environment variable when the flag is missing.', 5, 9)
case('gitlocal', 'Disable implicit lazy fetch on every invocation of the git wrapper.',
     'Set GIT_NO_LAZY_FETCH to 1 for the child even on override. Preserve other inherited variables, '
     'GIT_OPTIONAL_LOCKS=0, timeout, stdin, accepted exit codes and errors. Do not change the parent environment.',
     'Honor the parent lazy-fetch setting even when it allows a fetch.', 4, 6)
case('runs', 'Count repeated verification files as one run in evidence().',
     'Keep the first (created_at, path) entry per nonempty string run_id, reject conflicting bodies under '
     'the same ID and invalid IDs with WorkflowError. For missing or null IDs deduplicate by canonical content. '
     'Keep distinct IDs and preserve ordering and existing path checks.',
     'Treat every JSON path as a separate verification attempt.', 2, 7)
case('state', 'Accept only integer schema version 1 in validate().',
     'Reject booleans, floats and missing or unsupported versions with WorkflowError. Keep existing state, '
     'history and completion checks and return valid records unchanged.',
     'Allow numeric values equal to version 1 regardless of type.', 5, 7)
case('ancestors', 'Reject symlinked ancestors before reading handoffs or enumerating evidence.',
     'Both readers must raise WorkflowError for symlinks at .workflow, tasks or the task directory, '
     'including dangling links. Keep the existing leaf protections and normal missing-record behavior.',
     'Trust directory links and validate only the final path.', 4, 9)

SUPPORT = """import hashlib
import json
from types import SimpleNamespace

class WorkflowError(Exception):
    pass

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def task_label(ref):
    return ref

layout = SimpleNamespace(directory=lambda root: root / '.workflow')
records = SimpleNamespace(validate=lambda row, ref, kind: row, _time=lambda value: isinstance(value, str))
"""
IMPORTS = {
    'toml': 'import json',
    'deepjson': 'import json\nfrom pathlib import Path',
    'literal': 'from pathlib import PurePosixPath, PureWindowsPath',
    'session': 'import os, re',
    'gitlocal': 'import os, subprocess',
    'state': 'from support import records, task_label',
    'ancestors': 'from support import layout, records, task_label, read_json',
    'runs': 'from support import layout, records, task_label, read_json, canonical, digest',
}


def source(name, version):
    spec = CASES[name]
    path = 'packages/workflow-craft/skills/workflow-craft/scripts/twc_lib/' + spec['module'] + '.py'
    raw = cross.historical(path, spec[version], spec[version + '_sha']).decode()
    lines = raw.splitlines(keepends=True)
    parts = ['from support import WorkflowError\n' + IMPORTS[name] + '\n']
    for node in ast.parse(raw).body:
        if isinstance(node, (ast.FunctionDef, ast.Assign)):
            key = node.name if isinstance(node, ast.FunctionDef) else getattr(node.targets[0], 'id', None)
            if key in FUNCTIONS[name]:
                parts.append(''.join(lines[node.lineno - 1:node.end_lineno]))
    return '\n\n'.join(parts).encode()


PREAMBLE = """import os, sys, tempfile, tomllib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, '.')
import target as t
from support import WorkflowError
"""

PROBES = {
    'toml': """
def probe(data):
    before = repr(data)
    text = t.config_text(data)
    return tomllib.loads(text) == data and text.endswith('\\n') and before == repr(data)
""",
    'literal': """
def probe(data, valid):
    try:
        t.validate_protected_paths_config(data)
        return valid
    except WorkflowError:
        return not valid
""",
    'deepjson': """
def probe(data, expected):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'input'
        if expected == 'size':
            data = b'0' * (4 * 1024 * 1024 + 1)
        if data is not None:
            path.write_bytes(data)
        try:
            if expected == 'recursion':
                with patch('json.loads', side_effect=RecursionError('private')):
                    t.read_json(path)
                return False
            return t.read_json(path) == expected
        except WorkflowError as exc:
            if expected == 'size':
                return '4 MiB' in str(exc)
            return expected in ('error', 'recursion') and exc.__cause__ is not None and 'private' not in str(exc)
""",
    'session': """
def probe(explicit, current, legacy, expected):
    env = {k:v for k,v in [('WC_SESSION_ID', current), ('TWC_SESSION_ID', legacy)] if v is not None}
    with patch.dict(os.environ, env, clear=True):
        try:
            value = t.selected(explicit)
            if value is None:
                try:
                    t.require(explicit)
                except WorkflowError as exc:
                    return expected is None and 'WC_SESSION_ID' in str(exc)
                return False
            return value == expected and t.require(explicit) == expected
        except WorkflowError:
            return expected == '!'
""",
    'gitlocal': """
def probe(parent, code, field):
    env = {'KEEP': 'yes'}
    if parent is not None:
        env['GIT_NO_LAZY_FETCH'] = parent
    result = SimpleNamespace(returncode=code, stdout=b'raw', stderr=b'private')
    with patch.dict(os.environ, env, clear=True), patch('subprocess.run', return_value=result) as run:
        try:
            output = t.git('.', 'status', allowed=(0, 1), stdin=b'in')
        except WorkflowError as exc:
            return field == 'error' and 'private' not in str(exc)
        kw = run.call_args.kwargs
        if output != b'raw' or dict(os.environ) != env:
            return False
        if field == 'io':
            return kw['timeout'] == 30 and kw['input'] == b'in' and kw['capture_output']
        return kw['env'].get(field) == {'KEEP':'yes', 'GIT_OPTIONAL_LOCKS':'0', 'GIT_NO_LAZY_FETCH':'1'}[field]
""",
    'state': """
def probe(version, valid, bad_history=False, state='paused'):
    row = dict(state=state, history=[dict(state=state, at='now', actor={}, action='pause')])
    if version is not None:
        row['schema_version'] = version
    if bad_history:
        row['history'] = []
    try:
        return t.validate(row) is row and valid
    except WorkflowError:
        return not valid
""",
    'runs': """
def probe(rows, expected):
    import json
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        path = root / '.workflow/tasks/local-a/evidence'
        path.mkdir(parents=True)
        for i, row in enumerate(rows):
            (path / f'{i}.json').write_text(json.dumps(row))
        try:
            actual = t.evidence(root, 'local:a')
            return [int(Path(p).stem) for p, row in actual] == expected
        except WorkflowError:
            return expected is None
""",
    'ancestors': """
def probe(reader, level):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        names = ['.workflow','tasks','local-a','handoff.json' if reader == 'latest_handoff' else 'evidence']
        if level is not None:
            link = root.joinpath(*names[:level + 1])
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(root / 'missing', target_is_directory=True)
        try:
            value = getattr(t, reader)(root, 'local:a')
            return level is None and value == (None if reader == 'latest_handoff' else [])
        except WorkflowError:
            return level is not None
""",
}

# The first vector is public. Only the remaining, disjoint vectors contribute to the independent score.
A = dict(created_at='2', run_id='a', exit_code=0)
B = dict(created_at='1', run_id='b', exit_code=1)
LEGACY = dict(created_at='2', status='passed')
VECTORS = {
    'toml': [({'x': 'a\x7fb'},), ({'🚀': 'item'},), ({'x': ['\x7f']},), ({'🚀': {'n': 1}},),
             ({'t': {'🌱': False}},), ({'a.b': '内容'},), ({'x': ['\\n', 'b']},), ({'x': True, 'z': 3},)],
    'literal': [({'protected_paths': ['**']}, False)] + [
        ({'protected_paths': ['src', 'x' + c + '/y']}, False) for c in '*?[]'] + [
        ({}, True), ({'protected_paths': []}, True), ({'protected_paths': ['.github', 'a b']}, True),
        ({'protected_paths': ['../x']}, False), ({'protected_paths': 'a'}, False)],
    'deepjson': [(b'[[[]]]', 'recursion'), (b'{"x":[0]}', 'recursion'), (b'[]', 'recursion'),
                 (None, 'error'), (b'{private', 'error'), ('["好"]'.encode(), ['好']),
                 (b'    1', 1), (None, 'size')],
    'session': [(None, 'new', None, 'new'), (None, 'new', 'old', 'new'), (None, '', 'old', '!'),
                (None, 'x/y', 'old', '!'), (None, None, None, None), (None, 'a' * 128, None, 'a' * 128),
                ('cli', 'bad/id', None, 'cli'), (None, None, 'legacy', 'legacy'),
                ('', 'new', 'old', '!'), ('x' * 129, None, None, '!')],
    'gitlocal': [(None, 0, 'GIT_NO_LAZY_FETCH'), ('0', 0, 'GIT_NO_LAZY_FETCH'), (None, 1, 'GIT_NO_LAZY_FETCH'),
                 ('0', 0, 'KEEP'), (None, 0, 'GIT_OPTIONAL_LOCKS'), (None, 1, 'io'), (None, 2, 'error')],
    'state': [(True, False), (1.0, False), (True, False, False, 'in_progress'), (1, True), ('1', False),
              (2, False), (None, False), (1, False, True)],
    'runs': [([A, A], [0]), ([A, B, dict(reversed(list(A.items())))], [1, 0]),
             ([A, dict(A, exit_code=1)], None), ([LEGACY, LEGACY], [0]), ([dict(A, run_id='')], None),
             ([dict(A, run_id=2)], None), ([A, B], [1, 0]), ([LEGACY, dict(LEGACY, status='failed')], [0, 1])],
    'ancestors': [('latest_handoff', 1)] + [(reader, level) for reader in ('latest_handoff', 'evidence')
                                          for level in (None, 0, 2, 3)] + [('evidence', 1)],
}


def _script(name, public):
    vectors = VECTORS[name][:1] if public else VECTORS[name][1:]
    end = 'raise SystemExit(0 if count else 17)' if public else 'print(count, len(vectors))'
    script = PREAMBLE + PROBES[name] + f'\nvectors = {vectors!r}\n' + """
count = 0
for vector in vectors:
    try:
        count += int(probe(*vector) is True)
    except Exception:
        pass
""" + end + '\n'
    return script.encode()


def inputs(name):
    return {'target.py': source(name, 'old'), 'support.py': SUPPORT.encode(), 'public.py': _script(name, True)}


def oracle_bytes(name):
    return _script(name, False)

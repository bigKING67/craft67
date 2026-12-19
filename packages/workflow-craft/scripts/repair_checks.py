"""Supplemental regression cases. Only run in the hash-checked clone built by eval_repairs."""
from pathlib import Path
import sys


def path_checks():
    from twc_lib.workspace import in_scope
    cases = [
        ('src//a/./b.py', ['./src/a'], True), ('src/abc', ['src/a/'], False),
        ('src/a', ['src//./a/'], True), ('lib/文 件.py', ['lib/', 'examples'], True),
        ('docs/README.md', ['README.md', './docs/'], True), ('src/python', ['src.py', './src/p'], False),
        ('src', ['src/lib/'], False), ('aa', [], False),
        ('./docs//team', ['src', 'docs/./team'], True), ('api/V1', ['api/v1'], False),
    ]
    for path, scope, expected in cases:
        original = scope[:]
        yield in_scope(path, scope) is expected and original == scope


def contract_checks():
    from twc_lib.models import validate_contract, WorkflowError
    cases = [
        (['ok', 'a?c'], False), (['folder[1]/'], False), (['a]'], False), (['../outside'], False),
        (['src/*.py'], False), (['../ok/..'], False), (['a[b'], False), (['docs/../lib'], False),
        (['./src/./demo', '源 文件'], True), (['a+b', 'read.me', 'foo/'], True),
    ]
    for paths, expected in cases:
        obj = dict(goal='?', scope=paths, non_goals=['**'], dependencies=[], complexity='L2', risk='normal',
                   contracts=[], acceptance=[dict(text='[literal]?', checks=['unit'])])
        try:
            valid = validate_contract(obj, Path.cwd(), personal=True)
        except WorkflowError:
            yield not expected
        else:
            yield expected and valid['scope'] == paths and valid['integrator'] == ''


if __name__ == '__main__':
    sys.path.insert(0, str(Path.cwd()))
    checks = {'workspace': path_checks, 'models': contract_checks}
    scores = list(checks[sys.argv[1]]())
    print(sum(scores), len(scores))

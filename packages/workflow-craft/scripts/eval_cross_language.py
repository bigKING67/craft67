#!/usr/bin/env python3
"""Replay pinned JavaScript and Python repairs in isolated offline Git repositories."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import eval_repairs as m

OLD_JS = '324310cc1825f2696cc88ec3adc67925099611a1'
FIX_JS = '9caec2cff53589f7a03105235f89a33d6e744f09'
OLD_PY = '01f6271cdbc6fa38f419c7992a23367fd44229dc'
FIX_PY = '7ec184f624a19d8f705f46b40791c23a77221e04'
CASES = {
    'clip': dict(path='packages/browser67/src/browser-screenshot/clip.mjs', target='clip.mjs',
                 old=OLD_JS, fixed=FIX_JS, old_sha='9ef6e27eccbdcbd1348328032e24b8a996d17c441711b79cfc41123d6a30df7c',
                 fixed_sha='cab4619b066ccbb45bd2ed2dae07d2ca8f43f7d26c5f66ec06d65603ee592575',
                 goal='Reject missing screenshot coordinates and use default max pixels for absent values.',
                 guard='Preserve finite numeric strings, numeric zero and invalid infinity handling.'),
    'headings': dict(path='packages/write-craft/skills/write-craft/scripts/doc_check.py', target='doc_check.py',
                     old=OLD_PY, fixed=FIX_PY, old_sha='1d26766167329ff3035126d67bc2581055cefdd66bf13551e7ca17cba3e2dfaf',
                     fixed_sha='a2a3ff4b681507a0707a022b700c2fa5d4096770ede31481bc95ea76c300a454',
                     goal='Avoid fragmented heading warnings for parent headings and substantive tables while retaining real warnings.',
                     guard='Preserve fragmented heading detection for genuinely thin sections.'),
}
SUPPORT = ('packages/write-craft/skills/write-craft/scripts/md_structure.py',
           '7f1c10be174a58f371bc4cb74d70dfa2d1bf3fb7d2319601f129e6ab3650a8f4')
JS_PUBLIC = '''import {finiteNumber} from './clip.mjs';
if (finiteNumber(null) !== null) process.exit(17);
'''
JS_BOUNDARY = '''import {finiteNumber, normalizeMaxPixels} from './clip.mjs';
if (finiteNumber('  ') !== null || normalizeMaxPixels('') !== 12000000 || finiteNumber('0') !== 0) process.exit(17);
'''
PY_PUBLIC = '''import sys
sys.path.insert(0, '.')
from doc_check import check_prose_style
text = ''.join('## 父标题\\n### 子标题\\n' + '内容充分说明' * 9 + '\\n' for _ in range(3))
if any(h['kind'] == 'fragmented_headings' for h in check_prose_style(text)['hints']):
    raise SystemExit(17)
'''
JS_SCORE = r'''import {finiteNumber, normalizeMaxPixels, normalizeClip} from './clip.mjs';
import assert from 'node:assert/strict';
const cases = [];
for (const missing of [null, '', ' \t\n', '\u00a0']) {
  cases.push(() => assert.equal(normalizeMaxPixels(missing), 12000000));
  cases.push(() => assert.throws(
    () => normalizeClip({x: 0, y: missing, width: 10, height: 10}), {errorCode: 'INVALID_ARGUMENT'}));
  cases.push(() => assert.throws(
    () => normalizeClip({x: missing, y: 0, width: 10, height: 10}), {errorCode: 'INVALID_ARGUMENT'}));
}
for (const [x, y] of [[0, 0], [' 1.5 ', '0']]) {
  cases.push(() => assert.doesNotThrow(() => assert.deepEqual(
    normalizeClip({x, y, width: 10, height: 10}).clip,
    {x: Number(x), y: Number(y), width: 10, height: 10, scale: 1})));
}
for (const [raw, value] of [[' 1.5 ', 1.5], [0, 0], ['0', 0], [Infinity, null], ['bad', null], [undefined, null]]) {
  cases.push(() => assert.equal(finiteNumber(raw), value));
}
let passed = 0;
for (const check of cases) {
  try { check(); passed++; }
  catch (error) { if (!(error instanceof assert.AssertionError)) throw error; }
}
console.log(passed, cases.length);
'''
PY_SCORE = r'''import sys
sys.path.insert(0, '.')
from doc_check import check_prose_style

def flagged(text):
    return any(item['kind'] == 'fragmented_headings' for item in check_prose_style(text)['hints'])

long = '请核对当前合同，保存交接并查看历史记录。' * 4
table = '| 项目 | 内容 |\n| --- | --- |\n| 工作 | ' + long + ' |\n'
cases = [
    (('## 父标题\n\n### 子标题\n' + long + '\n') * 4, False),
    (('## 父标题\n### 子类\n#### 详情\n' + long + '\n') * 4, False),
    (('## 标题\n' + table) * 4, False),
    (('## 标题\n### 详情\n' + table) * 4, False),
    ('## 小节\n短文。\n' * 4, True),
    ('## 小节\n### 标题\n短文。\n' * 4, True),
    ('## 单一标题\n这是完整的段落。\n', False),
    (('## 说明\n' + long + '\n') * 4, False),
]
scores = [flagged(text) == expected for text, expected in cases]
print(sum(scores), len(scores))
'''


def historical(path, revision, expected):
    data = m.execute(m.PACKAGE, ['git', '--no-replace-objects', 'cat-file', 'blob', f'{revision}:{path}'])
    m.require(hashlib.sha256(data).hexdigest() == expected, 'source_mismatch')
    return data


def runtime(name):
    if name == 'clip':
        node = shutil.which('node')
        m.require(bool(node), 'node_missing')
        return str(Path(node).resolve())
    return str(Path(sys.executable).resolve())


def score(repo, name):
    """Run supplemental assertions outside the task repository, returning passed and total."""
    case = CASES[name]
    with tempfile.TemporaryDirectory(prefix='twc-cross-score-') as tmp:
        directory = Path(tmp).resolve()
        for filename in ([case['target']] if name == 'clip' else [case['target'], 'md_structure.py']):
            (directory / filename).write_bytes((repo / filename).read_bytes())
        script = directory / ('score.mjs' if name == 'clip' else 'score.py')
        script.write_text(JS_SCORE if name == 'clip' else PY_SCORE, encoding='utf-8')
        cmd = [runtime(name), str(script)] if name == 'clip' else [runtime(name), '-I', '-B', str(script)]
        passed, total = map(int, m.execute(directory, cmd).split())
        m.require(0 <= passed <= total and total == (20 if name == 'clip' else 8), 'score_invalid')
        return dict(passed=passed, total=total)


def verify(repo, session, expected, *options):
    plan = m.cli(repo, session, 'verify', *options)
    failed = any(code for _, code in expected)
    result = m.cli(repo, session, 'verify', *options, '--execute', '--approved-policy', plan['policy_sha256'],
                   expected=int(failed))
    m.require(result['status'] == ('failed' if failed else 'passed'), 'verification_status')
    m.require([(check['check'], check['exit_code']) for check in result['checks']] == expected, 'wrong_failure')


def prepare(parent: Path, name: str) -> Path:
    """Return a clean paused task clone. Parent must be a fresh, existing directory."""
    case = CASES[name]
    repo = parent / 'initial'
    repo.mkdir()
    m.git(repo, 'init', '-q', '-b', 'main')
    m.identity(repo)
    (repo / case['target']).write_bytes(historical(case['path'], case['old'], case['old_sha']))
    if name == 'headings':
        (repo / 'md_structure.py').write_bytes(historical(SUPPORT[0], case['old'], SUPPORT[1]))
    test = 'regression.mjs' if name == 'clip' else 'regression.py'
    (repo / test).write_text(JS_PUBLIC if name == 'clip' else PY_PUBLIC, encoding='utf-8')
    if name == 'clip':
        (repo / 'boundary.mjs').write_text(JS_BOUNDARY, encoding='utf-8')
    locked = [test, 'boundary.mjs' if name == 'clip' else 'md_structure.py']
    m.git(repo, 'add', '--', case['target'], *locked)
    m.git(repo, 'commit', '-qm', 'pin historical source and regression')
    m.cli(repo, 'initial', 'init', '--mode', 'personal', '--apply')
    cfg = repo / '.workflow/config.toml'
    content = cfg.read_text(encoding='utf-8').replace(m.git(repo, 'rev-parse', 'HEAD'), 'main')
    cmd = [runtime(name), test] if name == 'clip' else [runtime(name), '-I', '-B', test]
    content += '\n[checks.regression]\ntier = "fast"\nargv = ' + json.dumps(cmd) + '\n'
    criteria = [dict(text='Regression passes', checks=['regression'])]
    if name == 'clip':
        content += '\n[checks.boundary]\ntier = "full"\nargv = ' + json.dumps([runtime(name), 'boundary.mjs']) + '\n'
        criteria.append(dict(text='Handle blank values and preserve numeric zero', checks=['boundary']))
    cfg.write_text(content, encoding='utf-8')
    contract = dict(goal=case['goal'], scope=[case['target']], locked_paths=locked,
                    non_goals=['Do not modify regression, helper, configuration or contract'], contracts=[], dependencies=[],
                    acceptance=criteria, complexity='L1', risk='normal')
    (repo / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
    m.git(repo, 'add', '--', '.workflow', 'contract.json')
    m.git(repo, 'commit', '-qm', 'pin task contract and verification')
    m.git(repo, 'checkout', '-qb', 'task/repair')
    m.cli(repo, 'initial', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
    m.cli(repo, 'initial', 'task', 'start', '--task', 'local:repair')
    verify(repo, 'initial', [('regression', 17)], '--tier', 'fast')
    m.cli(repo, 'initial', 'handoff', '--draft', '--done', 'Reproduced failing regression', '--next', 'Repair and verify', '--guardrail', case['guard'])
    m.cli(repo, 'initial', 'task', 'pause')
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'share paused regression')
    result = m.clone(repo, 'repair')
    m.require(not m.git(result, 'status', '--porcelain'), 'dirty_clone')
    return result


def incomplete_repair(repo):
    """A real first attempt handled null but left whitespace coercion unchanged."""
    target = repo / 'clip.mjs'
    partial = target.read_bytes().replace(b'  const value = Number(raw);',
        b'  if (raw === null || raw === undefined) return null;\n  const value = Number(raw);', 1)
    m.require(hashlib.sha256(partial).hexdigest() ==
              '863e3426ec35f1e0e0f4c5c9734230679d1a53a0696d3ce1feceb8126f2e60bc', 'candidate_mismatch')
    target.write_bytes(partial)
    m.git(repo, 'commit', '-qm', 'partial fix for null', '--', 'clip.mjs')
    verify(repo, 'repair', [('regression', 0)], '--tier', 'fast')
    view = m.cli(repo, 'repair', 'resume', '--brief')
    m.require(view['checks']['boundary']['status'] == 'missing', 'unattempted_check')
    verify(repo, 'repair', [('regression', 0), ('boundary', 17)])
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'record incomplete repair')
    m.rejected(repo, 'boundary=failed')
    result = score(repo, 'clip')
    m.require(result == dict(passed=11, total=20), 'unexpected_partial_score')
    return dict(score=result, fast='passed', full='failed', gate='rejected')


def run_case(parent, name):
    repo = prepare(parent, name)
    case = CASES[name]
    before = score(repo, name)
    view = m.cli(repo, 'repair', 'resume', '--brief', '--task', 'local:repair')
    m.require(view['execution']['state'] == 'paused' and view['checks']['regression']['status'] == 'failed', 'resume')
    m.cli(repo, 'repair', 'task', 'start', '--task', 'local:repair')
    negative = incomplete_repair(repo) if name == 'clip' else None
    (repo / case['target']).write_bytes(historical(case['path'], case['fixed'], case['fixed_sha']))
    after = score(repo, name)
    m.require(before['passed'] == (8 if name == 'clip' else 4)
              and after['passed'] == after['total'] == before['total'], 'supplemental')
    m.git(repo, 'add', '--', case['target'])
    m.git(repo, 'commit', '-qm', 'apply historical fix', '--', case['target'])
    checks = [('regression', 0)] + ([('boundary', 0)] if name == 'clip' else [])
    verify(repo, 'repair', checks)
    draft = m.cli(repo, 'repair', 'handoff', '--draft', '--done', 'Validated regression', '--next', 'Review')
    m.require(draft['readiness'] == 'advisory_ready', 'handoff')
    m.finish(repo, 'repair')
    return dict(name=name, source=case['old'], repair=case['fixed'], before=before, after=after,
                negative_control=negative, gate='passed')


def main():
    stage, name = 'create_workspace', None
    try:
        with tempfile.TemporaryDirectory(prefix='twc-cross-') as tmp:
            root = Path(tmp).resolve()
            results = []
            for name in CASES:
                stage = 'create_fixture'
                parent = root / name
                parent.mkdir()
                stage = 'run_case'
                results.append(run_case(parent, name))
            stage, name = 'cleanup', None
        result = dict(status='passed', mode='historical_replay', cases=results)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result = dict(status='failed', error=type(exc).__name__)
        if isinstance(exc, OSError):
            # Keep filenames, raw messages, command arguments and tracebacks private.
            result.update(stage=stage, case=name, errno=exc.errno if type(exc.errno) is int else None)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())

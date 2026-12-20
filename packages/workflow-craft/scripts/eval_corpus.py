#!/usr/bin/env python3
"""Paired, local replay of reviewed repair corpora. Executes code, not a sandbox."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

LIMIT = 32 * 1024 * 1024
GROUPS = {'original', 'partial', 'fixed', 'public', 'hidden'}
REJECTIONS = (b'wc-reject historical\n', b'wc-reject historical\r\n')
PROBE = 'wc-unrelated.txt'
CHECK_TIMEOUT = 120
TASK = 'local:repair'
CLI = Path(__file__).resolve().parents[1] / 'skills/workflow-craft/scripts/wc.py'


class TrialError(ValueError):
    """Only static diagnostic labels, never child output or case paths."""


def require(ok, reason):
    if not ok:
        raise TrialError(reason)


def digest(data):
    return sha256(data).hexdigest()


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def unsafe(path):
    return path.is_symlink() or bool(getattr(path.lstat(), 'st_file_attributes', 0) & 0x400)


def children(path):
    require(not unsafe(path) and path.is_dir(), 'unsafe directory')
    items = sorted(path.iterdir())
    for p in items:
        require(not unsafe(p)
                and p.name.casefold() not in {'.git', '.workflow', '.team-workflow'}
                and p.name == p.name.strip() and not p.name.endswith('.')
                and not re.search(r'[\x00-\x1f\\:*?\[\]]', p.name), 'unsafe entry')
    return items


def read_tree(path, *, runtime=False):
    files = {}
    remaining = LIMIT

    def visit(directory):
        nonlocal remaining
        for p in children(directory):
            if runtime and (p.name == '__pycache__' or p.suffix == '.pyc'):
                continue
            if p.is_dir():
                visit(p)
                continue
            require(p.is_file() and p.stat().st_size <= remaining, 'invalid file or group over 32 MiB')
            with p.open('rb') as stream:
                data = stream.read(remaining + 1)
            remaining -= len(data)
            require(remaining >= 0, 'group over 32 MiB')
            files[p.relative_to(path).as_posix()] = data
    visit(path)
    require(files, 'empty group')
    return files


def command(files, stem):
    py, js = stem + '.py', stem + '.mjs'
    require((py in files) != (js in files), 'expected one direct check script')
    return [sys.executable, '-I', '-B', py] if py in files else ['node', js]


def read_case(path):
    groups = {p.name: read_tree(p) for p in children(path)}
    require(groups.keys() in (GROUPS, GROUPS | {'submission'}), 'wrong case layout')
    old, partial, fixed = (groups[k] for k in ('original', 'partial', 'fixed'))
    require(fixed.keys() == partial.keys() <= old.keys() and partial != fixed
            and all(old[k] != v for k, v in fixed.items()) and old | partial != old, 'invalid controls')
    if 'submission' in groups:
        require(groups['submission'].keys() == fixed.keys() and old | groups['submission'] != old,
                'invalid submission scope')
    names = [*old, *groups['public'], *groups['hidden'], PROBE, 'contract.json']
    folded = {n.casefold() for n in names}
    require(len(folded) == len(names) and not any(
        parent.as_posix() in folded for n in folded for parent in Path(n).parents), 'input collision')
    command(groups['public'], 'public')
    command(groups['hidden'], 'boundary')
    return groups


def snapshot(root, runtimes, workers):
    cases = {p.name: read_case(p) for p in children(root)}
    require(cases and all(re.fullmatch('[a-z0-9_-]{1,48}', n) for n in cases), 'invalid case ids')
    trees = []
    for runtime in runtimes:
        require(runtime.parts[-2:] == ('scripts', 'wc.py'), 'expected scripts/wc.py')
        root_dir = runtime.absolute().parents[1]
        tree = read_tree(root_dir, runtime=True)
        if 'VERSION' not in tree and root_dir.parent.name == 'skills':
            version = root_dir.parent.parent / 'VERSION'
            require(not unsafe(version) and version.is_file() and version.stat().st_size <= 1024,
                    'invalid source version')
            tree['VERSION'] = version.read_bytes()
        require('scripts/wc.py' in tree and 'VERSION' in tree, 'incomplete runtime')
        trees.append(tree)

    def identity(files):
        return fingerprint({k: digest(v) for k, v in files.items()})

    corpus = fingerprint({n: {g: identity(f) for g, f in c.items()} for n, c in cases.items()})
    plan = dict(corpus_sha256=corpus, cases=len(cases), workers=workers,
                runtime_sha256=list(map(identity, trees)), runner_sha256=digest(Path(__file__).read_bytes()))
    return cases, trees, dict(plan, approval=fingerprint(plan))


def save(root, files):
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def environment(home):
    keys = ('PATH', 'SYSTEMROOT', 'WINDIR', 'LANG', 'GOROOT', 'GOCACHE', 'GOMODCACHE')
    env = {k: os.environ[k] for k in keys if k in os.environ}
    return dict(env, HOME=str(home), USERPROFILE=str(home), TMPDIR=str(home), TEMP=str(home), TMP=str(home),
                GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL='file',
                GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1', PYTHONDONTWRITEBYTECODE='1',
                GOENV='off', GOWORK='off', GOPROXY='off', GOSUMDB='off', GOTOOLCHAIN='local',
                GOTELEMETRY='off', GOFLAGS='-mod=readonly')


class Trial:
    def __init__(self, root, runtime, case):
        self.root = root
        self.stage = 'initialize'
        self.env = environment(root)
        self.case = case
        self.cost = dict(git_calls=0, wc_outer_calls=0, verify_direct=0, verify_historical=0, resume_bytes=0)
        self.variant_cost = {}
        self.repo = root / 'project'
        self.cli = root / 'workflow-craft/scripts/wc.py'
        save(self.cli.parents[1], runtime)

    def run(self, args, cwd=None, *, timeout=150):
        return subprocess.run(args, cwd=cwd or self.repo, env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=timeout)

    def git(self, *args):
        self.cost['git_calls'] += 1
        proc = self.run(['git', '--literal-pathspecs', *args])
        require(proc.returncode == 0, 'git ' + args[0])
        return proc.stdout.decode('utf-8').strip()

    def wc(self, session, *args, allowed=(0,)):
        # Public, current boundary and historical boundary may each use their full budget.
        timeout = 3 * CHECK_TIMEOUT + 60 if args[:2] == ('verify', '--execute') else 150
        self.cost['wc_outer_calls'] += 1
        proc = self.run([sys.executable, '-B', self.cli, '--project', '.', '--session', session, *args],
                        timeout=timeout)
        require(proc.returncode in allowed, 'wc ' + args[0] + ' exit ' + str(proc.returncode))
        if args[0] == 'resume' and '--card' in args and '--adaptive' in args:
            self.cost['resume_bytes'] += len(proc.stdout)
        data = json.loads(proc.stdout)
        if args[0] == 'verify' and '--execute' in args and isinstance(data.get('checks'), list):
            self.cost['verify_direct'] += sum(c.get('started_at') is not None for c in data['checks'])
            self.cost['verify_historical'] += sum(len(c.get('negative_controls', [])) for c in data['checks'])
        if proc.returncode == 2:
            require(data.get('message') == 'regression requires a change from the historical inputs',
                    'unexpected preview failure')
        elif args[0] == 'verify' and '--execute' in args:
            require((proc.returncode, data['status']) in ((0, 'passed'), (1, 'failed')), 'verify status')
        return data

    def initialize(self):
        case = self.case
        old = self.root / 'original'
        save(old, case['original'] | case['public'])
        require(self.run(command(case['public'], 'public'), cwd=old).returncode == 0, 'original public check')
        save(self.repo, case['original'])
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'Corpus replay')
        self.git('config', 'user.email', 'replay@example.invalid')
        self.git('add', '--', *case['original'])
        self.git('commit', '-qm', 'source')
        self.commit = self.git('rev-parse', 'HEAD')
        checks = case['public'] | case['hidden']
        save(self.repo, checks | {PROBE: b''})
        self.wc('first', 'init', '--mode', 'personal', '--apply')
        cfg = self.repo / '.workflow/config.toml'
        policy = cfg.read_text(encoding='utf8').replace(self.commit, 'main')
        for name, group, layer, inputs in (
                ('public', 'public', 'unit', [*case['original'], *case['public'], PROBE]),
                ('boundary', 'hidden', 'eval', [*case['original'], *case['hidden']])):
            argv = command(case[group], name)
            policy += (f'\n[checks.{name}]\nlayer = "{layer}"\nhermetic = true\ntimeout_seconds = {CHECK_TIMEOUT}\n'
                       f'argv = {json.dumps(argv)}\ninput_paths = {json.dumps(inputs)}\n')
        changed = list(case['fixed'])
        policy += f'regression = {{ commit = "{self.commit}", paths = {json.dumps(changed)} }}\n'
        cfg.write_text(policy, encoding='utf8')
        contract = dict(goal='Repair regression', scope=[*changed, PROBE], locked_paths=list(checks),
                        non_goals=['No external services'], contracts=[], dependencies=[], complexity='L1',
                        risk='normal', acceptance=[dict(text='Repair', checks=['public', 'boundary'])])
        save(self.repo, {'contract.json': json.dumps(contract).encode()})
        self.git('add', '--', '.workflow', PROBE, 'contract.json', *checks)
        self.git('commit', '-qm', 'pin checks')
        self.git('checkout', '-qb', 'task/repair')
        self.wc('first', 'task', 'create', '--task', TASK, '--contract', 'contract.json')
        self.wc('first', 'task', 'start', '--task', TASK)

    def unrelated(self):
        save(self.repo, {PROBE: b'unrelated'})
        plan = self.wc('first', 'verify', '--affected', allowed=(0, 2))
        if plan.get('message') == 'regression requires a change from the historical inputs':
            save(self.repo, {PROBE: b''})
            return 'blocked'
        require(list(plan['checks']) == ['public'] and plan['impact']['deferred'] == ['boundary']
                and 'regression_inputs' not in plan, 'incorrect selection')
        result = self.wc('first', 'verify', '--affected', '--execute', '--approved-policy',
                         plan['policy_sha256'], '--approved-plan', plan['plan_sha256'])
        require(result['deferred'] == ['boundary'] and
                [c['check'] for c in result['checks']] == ['public'] and
                result['checks'][0]['status'] == 'passed', 'incorrect affected execution')
        records = list((self.repo / '.workflow/tasks/local-repair/evidence').glob('*.json'))
        require(len(records) == 1, 'unexpected affected evidence count')
        saved = json.loads(records[0].read_bytes())
        require(saved['run_id'] == result['run_id'] and saved['status'] == 'passed'
                and [r['check'] for r in saved['checks']] == ['public']
                and saved['checks'][0]['status'] == 'passed', 'incorrect affected evidence')
        save(self.repo, {PROBE: b''})
        return 'deferred'

    def clone(self, name):
        dest = self.root / name
        self.git('clone', '-q', '--no-local', '-b', 'task/repair', str(self.repo), str(dest))
        self.repo = dest
        self.git('config', 'user.name', 'Corpus replay')
        self.git('config', 'user.email', 'replay@example.invalid')
        self.git('branch', 'main', 'origin/main')

    def gate(self, reason=None):
        report = self.wc('audit', 'check', '--gate', '--require-independent', allowed=(int(bool(reason)),))
        require(report['gate']['passed'] == (reason is None)
                and report['gate']['evaluated_tasks'] == [TASK], 'wrong gate result')
        if reason:
            require(any(reason in p for p in report['tasks'][0]['problems']), 'wrong rejection')

    def record(self, session, variant):
        save(self.repo, self.case[variant])
        plan = self.wc(session, 'verify')
        result = self.wc(session, 'verify', '--execute', '--approved-policy', plan['policy_sha256'], allowed=(0, 1))
        public, boundary = result['checks']
        require(public['check'] == 'public' and public['status'] == 'passed' and boundary['check'] == 'boundary',
                'public check or order')
        passed = boundary['status'] == 'passed'
        require(result['status'] == ('passed' if passed else 'failed'), 'incomplete execution')
        if passed:
            rejection, = boundary['negative_controls']
            require(rejection['regression']['commit'] == self.commit, 'historical commit')
        else:
            rejection = boundary
        require(rejection['status'] == 'failed' and rejection['exit_code'] == 17 and any(
            rejection['output_bytes'] == len(b) and rejection['output_sha256'] == digest(b)
            for b in REJECTIONS), 'unexpected rejection')
        expected = self.case['original'] | self.case[variant] | self.case['public'] | self.case['hidden']
        require(all((self.repo / k).read_bytes() == v for k, v in expected.items()), 'input drift')
        # A blind answer can reproduce the partial patch byte for byte.
        if self.git('diff', '--name-only', 'HEAD', '--', *self.case[variant]):
            self.git('commit', '-qm', variant, '--', *self.case[variant])
        self.wc(session, 'handoff', '--draft', '--done', variant, '--next', 'Review results')
        self.metadata()
        self.gate(None if passed else 'boundary=failed')
        return passed

    def metadata(self):
        self.git('add', '--', '.workflow/tasks')
        self.git('commit', '-qm', 'evidence')

    def replay(self):
        self.initialize()
        self.stage = 'unrelated'
        selection = self.unrelated()
        self.stage = 'partial'
        require(not self.record('first', 'partial'), 'partial accepted')
        self.wc('first', 'task', 'pause')
        self.metadata()
        first = self.repo
        submission = None
        for variant in ('submission', 'fixed'):
            if variant not in self.case:
                continue
            self.stage = variant
            before = self.cost.copy()
            self.repo = first
            self.clone(variant)
            state = self.wc(variant, 'resume', '--task', TASK, '--card', '--adaptive')
            require(state['checks']['boundary']['status'] == 'failed', 'lost failed observation')
            self.wc(variant, 'task', 'start', '--task', TASK)
            passed = self.record(variant, variant)
            self.variant_cost[variant] = {k: self.cost[k] - before[k] for k in before}
            if variant == 'submission':
                submission = passed
            else:
                require(passed, 'reference rejected')
        self.stage = 'audit'
        self.clone('auditor')
        self.gate()
        state = self.wc('audit', 'resume', '--task', TASK, '--card', '--adaptive')
        require(state['checks']['boundary']['status'] == 'passed', 'lost passed observation')
        records = self.repo / '.workflow/tasks/local-repair/evidence'
        for path in records.glob('*.json'):
            data = json.loads(path.read_bytes())
            if data['status'] == 'passed' and len(data['checks']) > 1:
                del data['checks'][1]['negative_controls'][0]['regression']
                path.write_bytes(json.dumps(data).encode())
                break
        else:
            raise ValueError('missing evidence')
        self.metadata()
        self.gate('boundary=incomplete')
        return dict(unrelated=selection, submission_passed=submission, partial_rejected=True,
                    reference_passed=True, resumed=True, stripped_rejected=True,
                    cost=self.cost, variant_cost=self.variant_cost)


def compare(case, runtimes):
    rows = []
    for runtime in runtimes:
        with tempfile.TemporaryDirectory(prefix='wc-trial-') as tmp:
            start = time.perf_counter()
            trial = Trial(Path(tmp).resolve(), runtime, case)
            try:
                result = trial.replay()
            except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired) as exc:
                # Preserve successful siblings without mistaking an exception for a rejected answer.
                result = dict(incomplete=trial.stage, reason=str(exc) if isinstance(exc, TrialError)
                              else type(exc).__name__)
            rows.append(dict(result, elapsed_ms=round(1000 * (time.perf_counter() - start))))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', required=True, type=Path)
    parser.add_argument('--runtime', type=Path, default=CLI)
    parser.add_argument('--compare', type=Path)
    parser.add_argument('--workers', type=int, choices=range(1, 9), default=1)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--approved')
    args = parser.parse_args()
    paths = ([args.compare] if args.compare else []) + [args.runtime]
    cases, trees, plan = snapshot(args.corpus, paths, args.workers)
    if not args.execute:
        print(json.dumps(dict(plan, mode='preview', warning='Runs reviewed code without a sandbox')))
        return 0
    require(args.approved == plan['approval'], 'missing or stale approval')
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda case: compare(case, trees), cases.values()))
    report, code = summarize(results)
    print(json.dumps(dict(plan, mode='executed', **report)))
    return code


def summarize(results):
    summary = [dict(deferred=sum(row.get('unrelated') == 'deferred' for row in arm),
                    submissions=sum(row.get('submission_passed') is not None for row in arm),
                    accepted=sum(row.get('submission_passed') is True for row in arm),
                    incomplete=sum('incomplete' in row for row in arm)) for arm in zip(*results)]
    incomplete = any(arm['incomplete'] for arm in summary)
    ok = not incomplete and summary[-1]['deferred'] == len(results)
    totals = []
    for arm in zip(*results):
        complete = [row for row in arm if 'incomplete' not in row and 'cost' in row]
        keys = ('git_calls', 'wc_outer_calls', 'verify_direct', 'verify_historical', 'resume_bytes')
        totals.append(dict(complete_cases=len(complete), **{k: sum(row['cost'][k] for row in complete) for k in keys}))
    return dict(passed=ok, summary=summary, cost_totals=totals, results=results), 2 if incomplete else int(not ok)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps(dict(error=type(exc).__name__, passed=False)))
        sys.exit(2)

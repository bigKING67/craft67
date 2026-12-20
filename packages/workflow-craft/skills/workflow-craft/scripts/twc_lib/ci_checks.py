"""Bind approved Linux workflow steps to configured checks, without executing project code."""
from dataclasses import dataclass
import re
import shlex

from . import layout, records, tasks, workspace
from .models import WorkflowError, canonical, digest, relative_path, task_ref
from .providers import ProviderError


@dataclass(frozen=True)
class Binding:
    path: str
    job: str
    approval: str


def selector(value):
    filename, _, job = value.partition(':')
    if (not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9._-]*\.ya?ml', filename)
            or not job or len(job) > 100 or not job.isprintable() or job.strip() != job):
        raise WorkflowError('Expected WORKFLOW.yml:JOB with a unique static GitHub job display name')
    return '.github/workflows/' + filename, job


def requested(args):
    if args.require_ci_checks is None and args.approved_ci is None:
        return None
    path, job = selector(args.require_ci_checks or '')
    if not re.fullmatch('[a-f0-9]{64}', args.approved_ci or ''):
        raise WorkflowError('--require-ci-checks requires --approved-ci with a reviewed ci-plan fingerprint')
    return Binding(path, job, args.approved_ci)


def _step(root, name, check, *, legacy=False):
    argv, cwd = check['argv'], check.get('cwd', '.')
    if 'preserve' in check:
        raise WorkflowError('CI steps cannot enforce preserve comparisons from exit status alone')
    if 'example_adapter' in check:
        raise WorkflowError('CI steps cannot enforce task examples from exit status alone')
    if 'regression' in check:
        raise WorkflowError('CI steps cannot enforce historical regression from exit status alone')
    if 'negative_controls' in check:
        raise WorkflowError('CI steps cannot enforce negative_controls from exit status alone')
    if 'unittest_min_passed' in check:
        raise WorkflowError('CI steps cannot enforce unittest_min_passed from exit status alone')
    if check.get('env') or len(name) > 80:
        raise WorkflowError('CI steps require checks without inline env and names up to 80 characters')
    for token in [*argv, cwd]:
        if not token.isprintable() or '${{' in token:
            raise WorkflowError('CI steps reject control characters and GitHub expressions')
    command = records.command_hash(argv, cwd)
    prefix = 'twc' if legacy else 'wc'
    title = f'{prefix}-{name}-{command}'
    head_var = prefix.upper() + '_HEAD'
    lines = [
        f'      - name: {title}',
        '        shell: bash',
        '        env:',
        '          ' + head_var + ': ${{ github.event.pull_request.head.sha || github.sha }}',
        '        run: |',
        '          set -euo pipefail',
        f'          test "$(git rev-parse HEAD)" = "${head_var}"',
        '          changes="$(git status --porcelain --untracked-files=all --ignore-submodules=none)"',
        '          test -z "$changes"',
    ]
    directory = relative_path(root, cwd, must_exist=True).relative_to(root).as_posix()
    if directory != '.':
        lines.append('          cd -- ' + shlex.quote('./' + directory))
    timeout = check.get('timeout_seconds', 300)
    lines.append(f'          timeout --kill-after=5s -- {timeout}s ' + shlex.join(argv))
    return dict(check=name, command_sha256=command, step=title), '\n'.join(lines) + '\n'


def _blob(root, head, path):
    # Only ordinary blobs in the inspected commit count. Ignore local replacement objects.
    entry = workspace.git(root, '--no-replace-objects', 'ls-tree', '-z', head, '--', path)
    if not entry.startswith((b'100644 blob ', b'100755 blob ')):
        return None
    return workspace.git(root, '--no-replace-objects', 'cat-file', 'blob', f'{head}:{path}')


def _committed_steps(root, checks, definition):
    # A previously approved workflow must match the whole old block byte for
    # byte. Never rewrite arbitrary argv or combine steps across generations.
    def render(legacy):
        steps, snippets = zip(*(_step(root, name, check, legacy=legacy) for name, check in sorted(checks.items())))
        return steps, ''.join(snippets)

    current = render(False)
    if definition and b'\n      - name: twc-' in definition:
        previous = render(True)
        if ('\n' + previous[1]).encode() in definition:
            if ('\n' + current[1]).encode() in definition:
                raise WorkflowError('Ambiguous CI blocks: retain only the reviewed set of checks')
            return previous
    return current


def plan(root, config, policy_hash, path, job, head):
    checks = config.get('checks', {})
    if not checks:
        raise WorkflowError('CI binding requires at least one configured check')
    definition = _blob(root, head, path)
    steps, block = _committed_steps(root, checks, definition)
    policy_bytes = _blob(root, head, layout.relative(root, 'config.toml'))
    report = dict(head=head, workflow=path, job=job, policy_sha256=policy_hash,
                  steps=steps, steps_yaml=block, approval_sha256=None)
    if policy_bytes is None or digest(policy_bytes) != policy_hash:
        return dict(report, status='attention_required', reason='ci_policy_not_committed')
    if definition is None or definition.count(('\n' + block).encode()) != 1:
        return dict(report, status='attention_required', reason='ci_steps_not_committed')
    if not workspace.succeeds(root, 'diff', '--no-ext-diff', '--quiet', head, '--', path):
        return dict(report, status='attention_required', reason='ci_workflow_uncommitted')
    # The entire workflow (including checkout, conditions, shell, and permissions)
    # is trusted only through the out-of-band approval. This is not a YAML parser.
    contract = dict(version=1, repository=config['coordination']['repository'], workflow=path,
                    job=job, workflow_sha256=digest(definition), policy_sha256=policy_hash)
    return dict(report, status='ok', workflow_sha256=contract['workflow_sha256'],
                approval_sha256=digest(canonical(contract)))


def _require(condition, code):
    if not condition:
        raise ProviderError(code, 'CI check binding could not be confirmed')


def approved(root, config, policy_hash, binding, gate):
    if not binding:
        return None
    preview = plan(root, config, policy_hash, binding.path, binding.job, gate['head'])
    _require(preview['status'] == 'ok', preview.get('reason'))
    _require(preview['approval_sha256'] == binding.approval, 'ci_approval_mismatch')
    criteria = []
    for label in gate['evaluated_tasks']:
        task = tasks.load(root, task_ref(config, label))
        _require(task, 'ci_task_missing')
        for criterion in task['acceptance']:
            if criterion['checks']:
                criteria.append(dict(task=label, id=criterion['id'], checks=criterion['checks']))
    preview.pop('steps_yaml')
    return dict(preview, automated_criteria=criteria)


def observe(contract, jobs):
    matches = [job for job in jobs if job.get('name') == contract['job']]
    _require(len(matches) == 1, 'ci_job_missing_or_ambiguous')
    job = matches[0]
    steps = job.get('steps')
    _require(isinstance(steps, list) and steps, 'ci_steps_missing')
    numbers = set()
    for step in steps:
        _require(isinstance(step, dict) and isinstance(step.get('name'), str), 'ci_step_invalid')
        number = step.get('number')
        _require(type(number) is int and number > 0 and number not in numbers, 'ci_step_invalid')
        numbers.add(number)
    observed = []
    for expected in contract['steps']:
        matched = [step for step in steps if step['name'] == expected['step']]
        _require(len(matched) == 1, 'ci_step_missing_or_ambiguous')
        step = matched[0]
        _require(step.get('status') == 'completed' and step.get('conclusion') == 'success', 'ci_step_not_successful')
        observed.append(dict(expected, number=step['number'], status='passed'))
    first = observed[0]['number']
    _require([row['number'] for row in observed] == list(range(first, first + len(observed))), 'ci_step_order')
    return dict(contract, job_id=job['id'], steps=observed, status='passed')

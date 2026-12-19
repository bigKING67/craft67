"""Opt-in post-CI observation. Never promote a repository record into platform evidence."""
from dataclasses import dataclass
import re

from . import ci_checks, providers, workspace
from .models import WorkflowError, now
from .providers import ProviderError


@dataclass(frozen=True)
class Target:
    repository: str
    branch: str | None
    pr: int | None
    paths: tuple[str, ...]
    anonymous: bool
    binding: ci_checks.Binding | None = None

    @property
    def event(self):
        return 'pull_request' if self.pr else 'push'


class WorkflowFailure(ProviderError):
    """Report only a caller-supplied workflow path and a bounded failure code."""

    def __init__(self, path, cause):
        super().__init__(cause.code, 'Required GitHub workflow could not be confirmed')
        self.path = path


def _branch(value):
    if not value or '..' in value or len(value) > 255:
        raise WorkflowError('Expected a safe GitHub branch name')
    for part in value.split('/'):
        if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9._-]*', part) or part.endswith(('.', '.lock')):
            raise WorkflowError('Expected a safe GitHub branch name')
    return value


def requested(config, args):
    binding = ci_checks.requested(args)
    if not (args.online or args.public or args.require_workflow or binding or
            args.github_push is not None or args.github_pr is not None):
        return None
    if not args.gate or not args.online or not (args.require_workflow or binding):
        raise WorkflowError('Actions requires --gate --online, a GitHub target and a required workflow or CI binding')
    if args.github_push is not None:
        repo, _, branch = args.github_push.partition('@')
        branch, pr = _branch(branch), None
    elif args.github_pr is not None:
        repo, _, number = args.github_pr.partition('#')
        if not re.fullmatch('[1-9][0-9]{0,12}', number) or not re.fullmatch('[0-9a-f]{40}', args.base_ref or ''):
            raise WorkflowError('Expected --github-pr OWNER/REPO#NUMBER and --base-ref <full base SHA>')
        branch, pr = None, int(number)
        if args.task and args.task.startswith('pr:') and args.task != f'pr:{pr}':
            raise WorkflowError('Explicit PR task does not match --github-pr')
    else:
        raise WorkflowError('Specify --github-push or --github-pr')
    source = config.get('coordination', {})
    if source.get('provider') != 'github' or source['repository'].lower() != repo.lower():
        raise WorkflowError('Expected GitHub repository does not match configured coordination')
    names = list(args.require_workflow or ())
    if binding and binding.path.split('/')[-1] not in names:
        names.append(binding.path.split('/')[-1])
    if len(names) > 10 or len(set(names)) != len(names):
        raise WorkflowError('Specify up to ten distinct workflows')
    for name in names:
        if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9._-]*\.ya?ml', name):
            raise WorkflowError('Expected a workflow filename such as check.yml')
    return Target(repo, branch, pr, tuple('.github/workflows/' + name for name in names), args.public, binding)


def _require(condition, code='invalid_response'):
    if not condition:
        raise ProviderError(code, 'GitHub Actions evidence could not be confirmed')


def _object(value):
    _require(isinstance(value, dict))
    return value


def _positive(value):
    _require(type(value) is int and value > 0)
    return value


def _repository(obj, target):
    name = _object(obj).get('full_name')
    _require(isinstance(name, str) and name.lower() == target.repository.lower(), 'repository_mismatch')


def _local(root, config, target, gate):
    snapshot = workspace.inspect(root, gate['base_ref'])
    _require(workspace.repository_identity(config, snapshot) == 'matched', 'repository_mismatch')
    _require(not snapshot['dirty'] and not snapshot['task_metadata_changes'] and snapshot['fingerprint_complete']
             and all(snapshot[key] == gate[key] for key in ('head', 'base', 'tree_sha256')), 'workspace_changed')
    if target.pr:
        changed = workspace.git(root, 'diff', '--no-renames', '--name-only', '-z',
                                gate['base'], gate['head'], '--', '.github/workflows')
        _require(not changed, 'workflow_definition_changed')


def _live_target(api, target, gate):
    if target.branch:
        current = api.get_branch_head(target.branch, anonymous=target.anonymous)
        _require(current == gate['head'], 'branch_head_mismatch')
        return target.branch, None
    change = api.get_change(target.pr, anonymous=target.anonymous)
    _require(change.get('state') == 'open', 'pr_not_open')
    for side in ('head', 'base'):
        ref = _object(change.get(side))
        _repository(ref.get('repo'), target)
        _require(ref.get('sha') == gate[side], 'pr_revision_mismatch')
        _require(isinstance(ref.get('ref'), str) and ref['ref'])
    return change['head']['ref'], change['base']['ref']


def _associated(run, target):
    if not target.pr:
        return True
    refs = run.get('pull_requests')
    _require(isinstance(refs, list))
    # An unassociated newer run must not expose a previous successful result.
    if not refs:
        return True
    matches = [ref for ref in refs if _positive(_object(ref).get('number')) == target.pr]
    if not matches:
        return False
    _require(len(matches) == 1, 'ambiguous_pr')
    return True


def _latest(rows, path, target, gate, branches):
    _require(rows, 'workflow_missing')
    numbers = {_positive(row.get('run_number')) for row in rows}
    ids = {_positive(row.get('workflow_id')) for row in rows}
    _require(len(ids) == 1 and len(numbers) == len(rows), 'ambiguous_workflow')
    latest = max(rows, key=lambda row: row['run_number'])
    if target.pr:
        refs = [ref for ref in latest['pull_requests'] if ref['number'] == target.pr]
        _require(len(refs) == 1, 'pr_association_missing')
        for side, branch in zip(('head', 'base'), branches):
            revision = _object(refs[0].get(side))
            _require(revision.get('sha') == gate[side] and revision.get('ref') == branch, 'pr_revision_mismatch')
    _require(latest.get('status') == 'completed' and latest.get('conclusion') == 'success', 'workflow_not_successful')
    return dict(path=path, workflow_id=latest['workflow_id'], run_id=_positive(latest.get('id')),
                run_number=latest['run_number'], run_attempt=_positive(latest.get('run_attempt')))


def _workflows(api, target, gate, branches):
    rows = api.get_workflow_runs(gate['head'], target.event, anonymous=target.anonymous)
    groups = {path: [] for path in target.paths}
    for row in rows:
        _repository(row.get('repository'), target)
        _require(row.get('event') == target.event and row.get('head_sha') == gate['head'], 'run_revision_mismatch')
        path = row.get('path')
        _require(isinstance(path, str) and path and isinstance(row.get('head_branch'), str))
        if path not in groups or row['head_branch'] != branches[0]:
            continue
        _repository(row.get('head_repository'), target)
        if _associated(row, target):
            groups[path].append(row)
    selected = []
    for path, group in groups.items():
        try:
            selected.append(_latest(group, path, target, gate, branches))
        except ProviderError as exc:
            raise WorkflowFailure(path, exc) from None
    return selected


def _jobs(api, target, gate, run, contract=None):
    jobs = api.get_workflow_jobs(run['run_id'], anonymous=target.anonymous)
    _require(jobs, 'jobs_missing')
    for job in jobs:
        _require(_positive(job.get('run_id')) == run['run_id'] and job.get('head_sha') == gate['head']
                 and _positive(job.get('run_attempt')) == run['run_attempt'], 'job_revision_mismatch')
        _require(job.get('status') == 'completed' and job.get('conclusion') == 'success', 'job_not_successful')
    summary = dict(successful_jobs=len(jobs))
    if contract and run['path'] == contract['workflow']:
        summary['ci_checks'] = ci_checks.observe(contract, jobs)
    return summary


def _observe(root, config, target, gate, policy_hash):
    _local(root, config, target, gate)
    contract = ci_checks.approved(root, config, policy_hash, target.binding, gate)
    api = providers.from_config(config)
    branches = _live_target(api, target, gate)
    selected = _workflows(api, target, gate, branches)
    jobs = []
    for run in selected:
        try:
            jobs.append(_jobs(api, target, gate, run, contract))
        except ProviderError as exc:
            raise WorkflowFailure(run['path'], exc) from None
    # A rerun may replace a green attempt while its jobs are being read.
    _require(_workflows(api, target, gate, branches) == selected, 'runs_changed')
    _require(_live_target(api, target, gate) == branches, 'target_changed')
    _local(root, config, target, gate)
    return [dict(run, **summary) for run, summary in zip(selected, jobs)]


def enforce(root, config, target, result, policy_hash):
    gate = result.setdefault('gate', dict(enabled=True, passed=False))
    report = gate['github_actions'] = dict(status='not_run', merge_authorized=False,
                                           repository=target.repository, event=target.event,
                                           branch=target.branch, pr=target.pr, required=list(target.paths))
    if not gate['passed']:
        report['reason'] = 'local_gate_failed'
        return result
    try:
        report['workflows'] = _observe(root, config, target, gate, policy_hash)
        report.update(status='passed', observed_at=now())
    except (ProviderError, WorkflowError) as exc:
        reason = exc.code if isinstance(exc, ProviderError) else 'workspace_unavailable'
        if isinstance(exc, WorkflowFailure):
            report['failed_workflow'] = exc.path
        report.update(status='unverified', reason=reason)
        result['problems'].append('GitHub Actions gate: ' + reason)
        result['status'] = 'attention_required'
        gate['passed'] = False
    return result

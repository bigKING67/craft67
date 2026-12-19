"""Selection only. Never create evidence for a command that did not run."""
from . import gates, records, tasks
from .models import canonical, digest
from .workspace import code_identity


def _fallback(root, task, code):
    if not code['fingerprint_complete'] or not code['tree_sha256']:
        return 'incomplete_fingerprint'
    if not task:
        return 'no_task_evidence'
    if not code['base_is_ancestor']:
        return 'base_not_integrated'
    if (task.get('contract') or {}).get('dependencies'):
        return 'external_task_dependencies'
    if tasks.stale_sources(root, task) or gates.stale_locked_paths(root, task):
        return 'changed_contract_inputs'
    return None


def _reason(check, heads):
    # A declaration is an operator assertion, not an inferred property of a process.
    if check.get('hermetic') is not True:
        return 'not_declared_hermetic'
    if len(heads) != 1:
        return 'concurrent_results' if heads else 'no_current_result'
    _, row, observed = next(iter(heads.values()))
    if row['drift'] or observed['status'] != 'passed' or observed['exit_code'] != 0:
        return 'not_passed'
    if observed.get('hermetic') is not True or not row.get('run_id'):
        return 'missing_provenance'
    if records.check_command(observed) != records.check_command(check):
        return 'command_changed'
    return None


def select(root, plan, code, ref, task, runtime, heads, session, online):
    """Bind the displayed command sequence and skipped observations to the reviewed snapshot."""
    fallback = _fallback(root, task, code)
    checks, pending, retained = {}, {}, {}
    for name, cfg in plan['checks'].items():
        candidates = heads.get(name, {})
        reason = fallback or _reason(cfg, candidates)
        if reason:
            checks[name] = cfg
            pending[name] = reason
        else:
            retained[name] = next(iter(candidates))
    identity = dict(policy=plan['policy_sha256'], code=code_identity(code), head=code['head'],
                    branch=code['branch'], runtime=runtime, task_ref=ref, task=task, session=session, online=online,
                    selection=list(plan['checks']), run=list(checks), reasons=pending, retained=retained,
                    observations={name: sorted(heads.get(name, {})) for name in checks})
    sha = None if fallback == 'incomplete_fingerprint' else digest(canonical(identity))
    return dict(plan, checks=checks, pending_reasons=pending, retained=retained, online=online,
                plan_sha256=sha, task_ref=ref,
                approval='--pending --execute --approved-policy <policy_sha256> --approved-plan <plan_sha256>'
                if checks and sha else None)

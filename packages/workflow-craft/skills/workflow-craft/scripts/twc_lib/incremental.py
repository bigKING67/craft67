"""Selection only. Never create evidence for a command that did not run."""
from . import example_checks, gates, impact, negative_controls, preservation, records, regression, tasks, unittest_report
from .models import canonical, digest
from .workspace import code_identity


def _fallback(root, task, code, *, allow_unbound=False):
    if not code['fingerprint_complete'] or not code['tree_sha256']:
        return 'incomplete_fingerprint'
    if not task and not allow_unbound:
        return 'no_task_evidence'
    if not code['base_is_ancestor']:
        return 'base_not_integrated'
    if not task:
        return None
    if (task.get('contract') or {}).get('dependencies'):
        return 'external_task_dependencies'
    if tasks.stale_sources(root, task) or gates.stale_locked_paths(root, task):
        return 'changed_contract_inputs'
    return None


def _reason(check, heads, identity=None, cases=None):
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
    if not preservation.satisfied(check, observed):
        return 'preservation_result_missing_or_inconsistent'
    if not example_checks.satisfied(check, observed, cases):
        return 'example_result_missing_or_inconsistent'
    if not unittest_report.satisfied(check, observed):
        return 'unittest_result_missing_or_insufficient'
    if not negative_controls.satisfied(check, observed):
        return 'negative_controls_missing_or_inconsistent'
    if not regression.matches(check, observed, identity):
        return 'regression_inputs_changed'
    return None


def _identity(plan, code, ref, task, runtime, session, online):
    identity = dict(policy=plan['policy_sha256'], code=code_identity(code), head=code['head'],
                    branch=code['branch'], runtime=runtime, task_ref=ref, task=task, session=session,
                    online=online, selection=list(plan['checks']))
    if 'regression_inputs' in plan:
        identity['regression_inputs'] = plan['regression_inputs']
    return identity


def bind_regressions(root, plan, task):
    receipts = regression.identities(root, plan['checks'], task, strict=True)
    return dict(plan, regression_inputs=receipts) if receipts else plan


def affected(root, config, plan, code, ref, task, runtime, heads, session, online):
    """A reviewed subset of commands, independent of past passes. Deferred checks stay outstanding."""
    fallback = _fallback(root, task, code, allow_unbound=ref is None)
    choice = impact.choose(root, config, code, fallback)
    checks = {name: plan['checks'][name] for name in choice['reasons']}
    plan = bind_regressions(root, dict(plan, checks=checks), task)
    identity = _identity(plan, code, ref, task, runtime, session, online)
    identity.update(mode='affected', impact=choice, run=list(checks),
                    observations={name: sorted(heads.get(name, {})) for name in checks})
    sha = digest(canonical(identity)) if fallback != 'incomplete_fingerprint' else None
    return dict(plan, impact=choice, task_ref=ref, online=online, plan_sha256=sha,
                approval='--affected --execute --approved-policy <policy_sha256> --approved-plan <plan_sha256>'
                if checks and sha else None)


def select(root, plan, code, ref, task, runtime, heads, session, online):
    """Bind the displayed command sequence and skipped observations to the reviewed snapshot."""
    fallback = _fallback(root, task, code)
    examples = example_checks.bindings(task)
    checks, pending, retained = {}, {}, {}
    for name, cfg in plan['checks'].items():
        candidates = heads.get(name, {})
        reason = fallback or _reason(cfg, candidates, plan.get('regression_inputs', {}).get(name), examples.get(name))
        if reason:
            checks[name] = cfg
            pending[name] = reason
        else:
            retained[name] = next(iter(candidates))
    identity = _identity(plan, code, ref, task, runtime, session, online)
    identity.update(run=list(checks), reasons=pending, retained=retained,
                    observations={name: sorted(heads.get(name, {})) for name in checks})
    sha = None if fallback == 'incomplete_fingerprint' else digest(canonical(identity))
    return dict(plan, checks=checks, pending_reasons=pending, retained=retained, online=online,
                plan_sha256=sha, task_ref=ref,
                approval='--pending --execute --approved-policy <policy_sha256> --approved-plan <plan_sha256>'
                if checks and sha else None)

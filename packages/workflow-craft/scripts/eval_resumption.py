#!/usr/bin/env python3
"""Replay a pinned repair across three pauses, a reversed requirement and four working clones."""
import json
from pathlib import Path
import subprocess
import tempfile

import eval_acceptance as acceptance
import eval_repairs as r


def pause(repo, session, successor, done, action):
    r.cli(repo, session, 'handoff', '--draft', '--done', done, '--next', action)
    state = r.cli(repo, session, 'task', 'pause')
    r.require(state['execution_state'] == 'paused', 'pause_failed')
    r.git(repo, 'add', '--', '.workflow/tasks', 'contract.json')
    r.git(repo, 'commit', '-qm', 'pause ' + session)
    clone = r.clone(repo, successor)
    # Local clones do not inherit other remotes' tracking refs.
    r.git(clone, 'fetch', '-q', str(repo), 'refs/remotes/origin/main:refs/remotes/origin/main')
    view = r.cli(clone, successor, 'resume', '--card', '--task', 'local:repair')
    r.require(view['execution']['state'] == 'paused' and view['last_handoff']['next_steps'] == [action],
              'missing_handoff')
    r.cli(clone, successor, 'task', 'start', '--task', 'local:repair')
    return clone


def reverse_requirement(repo):
    spec = repo / 'contract.json'
    source = spec.read_bytes()
    original = json.loads(source)
    old = r.cli(repo, 'second', 'verify', '--pending')
    r.require(list(old['retained']) == ['public'] and list(old['checks']) == ['independent'], 'missing_fast_pass')
    flags = ('resume', '--card', '--delta')
    before = r.cli(repo, 'second', *flags)
    changed = dict(original, goal='Match only ASCII paths, excluding all Unicode paths.')
    for revision, data in enumerate((json.dumps(changed).encode(), source), 2):
        spec.write_bytes(data)
        r.cli(repo, 'second', 'prepare', '--task', 'local:repair', '--contract', 'contract.json', '--update-contract')
        current = r.cli(repo, 'second', *flags, before['context_sha256'])
        r.require(current['revision'] == revision and current['context_sha256'] != before['context_sha256']
                  and current['last_handoff']['instructions_omitted'] and 'next_steps' not in current['last_handoff'],
                  'stale_context_reused')
        pending = r.cli(repo, 'second', 'verify', '--pending')
        r.require(not pending['retained'] and list(pending['checks']) == ['public', 'independent'], 'old_pass_reused')
    r.require(current['goal'] == before['goal'], 'goal_not_restored')
    rejected = r.cli(repo, 'second', 'verify', '--pending', '--execute', '--approved-policy', old['policy_sha256'],
                     '--approved-plan', old['plan_sha256'], expected=2)
    r.require('preview --pending' in rejected['message'], 'wrong_plan_rejection')


def run(parent):
    files, target, candidates, goal = acceptance.fixture('workspace')
    repo = acceptance.prepare(parent, 'workspace', files, target, goal, True)
    (repo / target).write_bytes(candidates['ascii_only'])
    r.git(repo, 'commit', '-qm', 'incomplete historical candidate', '--', target)
    plan = r.cli(repo, 'repair', 'verify', '--tier', 'fast')
    fast = r.cli(repo, 'repair', 'verify', '--tier', 'fast', '--execute', '--approved-policy', plan['policy_sha256'],
                 '--next-pending')
    acceptance.validate_checks(fast['checks'], False, 0, 0)
    r.require(list(fast['next_pending']['checks']) == ['independent'], 'fast_selection')
    repo = pause(repo, 'repair', 'second', 'Public test passed', 'Run independent check')
    reverse_requirement(repo)
    repo = pause(repo, 'second', 'third', 'Requirements restored', 'Repeat both checks')
    rejected = r.cli(repo, 'second', 'task', 'complete', expected=2)
    r.require('current session' in rejected['message'], 'wrong_session_rejection')
    # The partial candidate passes the public check but must fail for the expected reason.
    cursor = r.cli(repo, 'third', 'resume', '--card', '--adaptive')['resume_cursor']
    r.require(cursor, 'missing_current_cursor')
    plan = r.cli(repo, 'third', 'verify', '--pending')
    result = r.cli(repo, 'third', 'verify', '--pending', '--execute', '--approved-policy', plan['policy_sha256'],
                   '--approved-plan', plan['plan_sha256'], expected=1)
    scores = acceptance.SCORES['workspace']
    acceptance.validate_checks(result['checks'], True, scores['ascii_only'], scores['fixed'])
    r.require(result['status'] == 'failed', 'false_acceptance')
    view = r.cli(repo, 'third', 'resume', '--card', '--delta')
    r.require(view['acceptance'][0]['status'] == 'failed', 'missing_failure')
    stale = r.cli(repo, 'third', 'resume', '--card', '--adaptive', cursor)
    r.require(stale['resume_cursor'] is None and stale['last_handoff']['instructions_omitted']
              and 'next_steps' not in stale['last_handoff'] and stale['acceptance'][0]['items'],
              'stale_instructions_reused')
    repo = pause(repo, 'third', 'fourth', 'Boundary check rejected the partial repair', 'Fix Unicode handling')
    inherited = r.cli(repo, 'fourth', 'resume', '--card', '--adaptive', cursor)
    r.require(inherited['resume_cursor'] and inherited['resume_cursor'] != cursor
              and inherited['acceptance'][0]['status'] == 'failed', 'lost_failure_across_clone')
    (repo / target).write_bytes(candidates['fixed'])
    r.git(repo, 'commit', '-qm', 'full historical repair', '--', target)
    plan = r.cli(repo, 'fourth', 'verify', '--pending')
    r.require(not plan['retained'], 'old_partial_reused')
    result = r.cli(repo, 'fourth', 'verify', '--pending', '--execute', '--approved-policy', plan['policy_sha256'],
                   '--approved-plan', plan['plan_sha256'])
    acceptance.validate_checks(result['checks'], True, scores['fixed'], scores['fixed'])
    flags = ('resume', '--card', '--delta')
    before = r.cli(repo, 'fourth', *flags)
    full = r.cli(repo, 'fourth', *flags, before['context_sha256'])
    r.require(full['acceptance'][0]['items'] and full['last_handoff']['freshness'] == 'stale'
              and full['last_handoff']['instructions_omitted'], 'missing_stale_warning')
    r.cli(repo, 'fourth', 'handoff', '--draft', '--done', 'Checks passed', '--next', 'Review delivery')
    short = r.cli(repo, 'fourth', *flags, before['context_sha256'])
    r.require(short['acceptance'][0]['known_ids'] == ['AC-1'] and not short['merge_authorized']
              and short['last_handoff']['freshness'] == 'current', 'delta_status')
    r.git(repo, 'add', '--', '.workflow/tasks')
    r.git(repo, 'commit', '-qm', 'record final checks')
    r.finish(repo, 'fourth')
    gate = r.cli(repo.parent / 'audit', 'auditor', 'check', '--gate', '--require-independent')
    r.require(gate['gate']['passed'] and gate['gate']['evaluated_tasks'] == ['local:repair'], 'independent_gate')
    return dict(status='passed', interruptions=3, requirement_reversals=1, failure_recovered=True,
                stale_handoff_isolated=True, checks=[c['check'] for c in result['checks']],
                stale_plan_rejected=True, stale_session_rejected=True, false_acceptances=0, final_gate='passed')


def main():
    try:
        with tempfile.TemporaryDirectory(prefix='wc-resumption-') as tmp:
            result = run(Path(tmp).resolve())
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result = dict(status='error', error=type(exc).__name__, stage=str(exc) if isinstance(exc, RuntimeError) else '')
    print(json.dumps(result, sort_keys=True))
    return int(result['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())

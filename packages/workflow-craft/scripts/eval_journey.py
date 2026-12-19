#!/usr/bin/env python3
"""Offline two-developer conflict, repair, and cross-clone delivery replay."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from eval_repairs import cli, clone, execute, finish, git, identity, require

INITIAL = '''from discount import discount\nfrom shipping import shipping\n\ndef total(amount):\n    return amount\n'''
LEFT = INITIAL.replace('return amount', 'return amount - discount(amount)')
RIGHT = INITIAL.replace('return amount', 'return amount + shipping(amount)')
RESOLVED = INITIAL.replace('return amount', 'return amount - discount(amount) + shipping(amount)')
FIRST = dict(discount_at=100, discount=10, free_shipping_at=100, shipping=8)
UPDATED = dict(discount_at=110, discount=15, free_shipping_at=125, shipping=12)
TEST = """import json
from pathlib import Path
from service import total
from shipping import shipping
from discount import discount
rules = json.loads(Path('rules.json').read_bytes())
for amount in (0, 50, 99, 100, 109, 110, 111, 120, 124, 125, 126):
    off = rules['discount'] if amount >= rules['discount_at'] else 0
    fee = rules['shipping'] if amount < rules['free_shipping_at'] else 0
    if (discount(amount), shipping(amount), total(amount)) != (off, fee, amount - off + fee):
        raise SystemExit(17)
"""
POLICIES = (UPDATED, dict(discount_at=60, discount=7, free_shipping_at=155, shipping=6),
            dict(discount_at=200, discount=30, free_shipping_at=80, shipping=5))
PROBE = """import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
policy = json.loads(Path('rules.json').read_bytes())
reads = []
def audit(event, args):
    if event == 'open' and str(args[0]).endswith('rules.json'):
        reads.append(1)
sys.addaudithook(audit)
from service import total
from discount import discount
from shipping import shipping
passed = 0
for price in range(260):
    reduction = 0 if price < policy['discount_at'] else policy['discount']
    delivery = 0 if price >= policy['free_shipping_at'] else policy['shipping']
    passed += (discount(price), shipping(price), total(price)) == (reduction, delivery, price-reduction+delivery)
print(json.dumps([passed, len(reads)]))
"""


def write(path, text):
    path.write_text(text, encoding='utf-8')


def score(repo):
    """Exercise each policy in a fresh interpreter without modifying the task or its locked tests."""
    results = []
    for policy in POLICIES:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for module in ('service.py', 'discount.py', 'shipping.py'):
                (root / module).write_bytes((repo / module).read_bytes())
            write(root / 'rules.json', json.dumps(policy))
            results.append(json.loads(execute(root, [sys.executable, '-I', '-B', '-c', PROBE])))
    return dict(passed=sum(row[0] for row in results), total=len(results) * 260,
                reads_per_process=[row[1] for row in results])


def check_conflict_view(view):
    actions = view['next_actions']
    return (view.get('conflicts') == {'code': ['service.py'], 'task_metadata': []}
            and 'resolve_git_conflicts_before_verification' in actions
            and not any(action.startswith(('verify', 'commit')) for action in actions))


def setup(parent):
    repo = parent / 'project'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    identity(repo)
    write(repo / 'service.py', INITIAL)
    write(repo / 'discount.py', 'def discount(amount):\n    return 0\n')
    write(repo / 'shipping.py', 'def shipping(amount):\n    return 0\n')
    write(repo / 'test_business.py', TEST)
    write(repo / 'rules.json', json.dumps(FIRST))
    git(repo, 'add', '--', 'service.py', 'discount.py', 'shipping.py', 'test_business.py', 'rules.json')
    git(repo, 'commit', '-qm', 'business baseline')
    cli(repo, 'author', 'init', '--mode', 'personal', '--apply')
    config = repo / '.workflow/config.toml'
    content = config.read_text(encoding='utf-8').replace(git(repo, 'rev-parse', 'HEAD'), 'main')
    content += '\n[checks.business]\nargv = ' + json.dumps([sys.executable, '-B', 'test_business.py']) + '\n'
    write(config, content)
    contract = dict(goal='Calculate discount and shipping independently on the original amount using rules.json. '
                         'Read the rules once per process. Keep total, discount and shipping callable with one amount.',
                    scope=['service.py', 'discount.py', 'shipping.py'],
                    locked_paths=['test_business.py'], non_goals=['Do not edit rules or tests during repair'],
                    dependencies=[], contracts=['rules.json'],
                    acceptance=[dict(text='Business totals pass', checks=['business'])],
                    complexity='L1', risk='normal')
    write(repo / 'contract.json', json.dumps(contract))
    git(repo, 'add', '--', '.workflow', 'contract.json')
    git(repo, 'commit', '-qm', 'set workflow contract')
    git(repo, 'checkout', '-qb', 'task/shipping')
    write(repo / 'service.py', RIGHT)
    write(repo / 'shipping.py', 'def shipping(amount):\n    return 0 if amount >= 100 else 8\n')
    git(repo, 'add', '--', 'service.py', 'shipping.py')
    git(repo, 'commit', '-qm', 'shipping rule')
    git(repo, 'checkout', '-qb', 'task/repair', 'main')
    cli(repo, 'author', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
    cli(repo, 'author', 'task', 'start', '--task', 'local:repair')
    write(repo / 'service.py', LEFT)
    write(repo / 'discount.py', 'def discount(amount):\n    return 10 if amount >= 100 else 0\n')
    git(repo, 'add', '--', 'service.py', 'discount.py', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'discount rule and task')
    return repo


def verify(repo, session, *, failure=False):
    preview = cli(repo, session, 'verify')
    result = cli(repo, session, 'verify', '--execute', '--approved-policy', preview['policy_sha256'],
                 expected=int(failure))
    require(result['status'] == ('failed' if failure else 'passed'), 'verification_status')
    require([(row['check'], row['exit_code']) for row in result['checks']] ==
            [('business', 17 if failure else 0)], 'business_assertion')
    return result


def revise(repo, rules, revision):
    write(repo / 'rules.json', json.dumps(rules))
    update = cli(repo, 'editor', 'prepare', '--task', 'local:repair', '--contract', 'contract.json',
                 '--update-contract')
    require(update['revision'] == revision, 'revision_number')


def amend_requirements(repo):
    cli(repo, 'editor', 'task', 'start', '--task', 'local:repair')
    revise(repo, UPDATED, 2)
    revise(repo, FIRST, 3)
    git(repo, 'add', '--', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'restore earlier requirements as a new revision')
    view = cli(repo, 'author', 'resume', '--brief')
    require(view['checks']['business']['status'] == 'stale' and view['last_handoff']['freshness'] == 'stale'
            and view['binding_drift'] == dict(previous_revision=1, current_revision=3), 'revived_old_evidence')
    result = cli(repo, 'author', 'task', 'complete', expected=2)
    require('contract revision changed' in result['message'], 'stale_session')
    gate = cli(repo, 'editor', 'check', '--gate', '--require-task', expected=1)
    require(not gate['gate']['passed'] and any('business=stale' in issue
            for task in gate['tasks'] for issue in task['problems']), 'revision_gate')
    revise(repo, UPDATED, 4)
    git(repo, 'commit', '-qm', 'adopt revised thresholds', '--', 'rules.json')
    verify(repo, 'editor', failure=True)
    cli(repo, 'editor', 'handoff', '--draft', '--done', 'Confirmed changed price rules fail',
        '--next', 'Use the new rules in both calculators', '--guardrail', 'Compute both charges before applying discounts')
    cli(repo, 'editor', 'task', 'pause')
    git(repo, 'add', '--', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'pause after a reproducible failure')
    return clone(repo, 'continuation')


def recover(repo):
    view = cli(repo, 'successor', 'resume', '--task', 'local:repair', '--brief')
    require(view['execution']['state'] == 'paused' and view['revision'] == 4
            and view['checks']['business']['status'] == 'failed'
            and 'rules.json' in view['bounds']['sources'], 'paused_context')
    cli(repo, 'successor', 'task', 'start', '--task', 'local:repair')
    write(repo / 'discount.py', """import json
from pathlib import Path
RULES = json.loads(Path(__file__).with_name('rules.json').read_bytes())

def discount(amount):
    return RULES['discount'] if amount >= RULES['discount_at'] else 0
""")
    write(repo / 'shipping.py', """from discount import RULES

def shipping(amount):
    return RULES['shipping'] if amount < RULES['free_shipping_at'] else 0
""")
    git(repo, 'commit', '-qm', 'use the current rules in both modules', '--', 'shipping.py', 'discount.py')
    verify(repo, 'successor')
    draft = cli(repo, 'successor', 'handoff', '--draft', '--done', 'Revalidated prices', '--next', 'Audit changes')
    require(draft['task_revision'] == 4 and draft['readiness'] == 'advisory_ready', 'revised_handoff')
    finish(repo, 'successor')


def merge_branches(parent):
    repo = setup(parent)
    execute(repo, ['git', 'merge', '--no-edit', 'task/shipping'], expected=1)
    require(git(repo, 'diff', '--name-only', '--diff-filter=U') == 'service.py', 'actual_conflict')
    view = cli(repo, 'author', 'resume', '--brief')
    require(check_conflict_view(view), 'conflict_resume')
    gate = cli(repo, 'author', 'check', '--gate', '--require-task', expected=1)
    require(gate['gate']['passed'] is False, 'conflict_gate')
    write(repo / 'service.py', LEFT)  # Intentionally lose the shipping rule.
    git(repo, 'add', '--', 'service.py')
    staged = cli(repo, 'author', 'resume', '--brief')
    require(staged['git_operation'] == 'merge' and not any(staged['conflicts'].values()), 'pending_merge')
    git(repo, 'commit', '-qm', 'resolve conflict preserving discount')
    verify(repo, 'author', failure=True)
    write(repo / 'service.py', RESOLVED)
    git(repo, 'add', '--', 'service.py')
    git(repo, 'commit', '-qm', 'preserve both business rules')
    verify(repo, 'author')
    draft = cli(repo, 'author', 'handoff', '--draft', '--done', 'Both rules verified',
                '--next', 'Review the combined change')
    require(not draft['blockers'] and draft['merge_authorized'] is False, 'handoff')
    git(repo, 'add', '--', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'share verified handoff')
    gate = cli(repo, 'author', 'check', '--gate', '--require-task')
    require(gate['gate']['passed'] is True and gate['gate']['evaluated_tasks'] == ['local:repair'], 'final_gate')
    return repo


def replay(parent):
    repo = merge_branches(parent)
    continuation = amend_requirements(repo)
    before = score(continuation)
    require(before == dict(passed=0, total=780, reads_per_process=[0, 0, 0]), 'unexpected_baseline')
    recover(continuation)
    after = score(continuation)
    require(after == dict(passed=780, total=780, reads_per_process=[1, 1, 1]), 'business_regressions')
    return dict(status='passed', mode='scripted_replay', conflicts=1, revisions=4, business_failures=2,
                before=before, after=after,
                stale_session_rejected=True, stale_gate_rejected=True, recovered=True, final_gate=True)


def main():
    try:
        with tempfile.TemporaryDirectory(prefix='twc-journey-') as tmp:
            result = replay(Path(tmp).resolve())
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result = dict(status='failed', error=type(exc).__name__)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())

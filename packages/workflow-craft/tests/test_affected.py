"""An impact selection can defer work, never certify it."""
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import actors, evidence, impact, policy
from twc_lib.models import WorkflowError


class ImpactRules(unittest.TestCase):
    def test_invalid_paths_unknown_edges_and_cycles(self):
        for path in ('../parent', '/absolute', 'C:disk', 'src/*.py', 'a\\b', '.', 'x/./y',
                     'src/', '', ' name', '.workflow/tasks/pr-2', '.team-workflow/tasks', 'a\nb'):
            with self.subTest(path=path), self.assertRaises(WorkflowError):
                impact.validate({'a': dict(input_paths=[path])})
        for edge in ([], ['a'], ['missing'], ['b', 'b'], 'b', [False]):
            with self.subTest(edge=edge), self.assertRaises(WorkflowError):
                impact.validate({'a': dict(affected_by=edge), 'b': {}})
        with self.assertRaisesRegex(WorkflowError, 'Cycle'):
            impact.validate({'a': dict(affected_by=['b']), 'b': dict(affected_by=['a'])})

    def test_propagation_and_undeclared_inputs(self):
        def mapped(path, *parents):
            return dict(hermetic=True, input_paths=[path], affected_by=parents)
        checks = dict(end=mapped('e', 'middle'), middle=mapped('m', 'unit'), unit=mapped('src/lib'),
                      overlap=mapped('src/lib/file.py'), other=mapped('src/library'), bare=dict(hermetic=True),
                      external=dict(input_paths=['service']), downstream=mapped('d', 'external'))
        selected, fallback = impact._match(checks, ['src/lib/file.py'])
        self.assertIsNone(fallback)
        self.assertEqual(selected, dict(unit='input_changed', overlap='input_changed',
                                        middle='upstream_affected', end='upstream_affected',
                                        bare='undeclared_inputs', external='not_declared_hermetic',
                                        downstream='upstream_affected'))
        self.assertEqual(impact._match(checks, ['src/lib/file.py', 'src/lib2/file.py'])[1], 'unmapped_change')
        self.assertEqual(impact._match(checks, ['src/lib'])[1], 'input_ancestor_changed')


class AffectedTests(TaskFixture):
    def setup_project(self):
        self.checks([(k, 'pass', 20) for k in ('unit', 'other', 'integration')])
        path = self.root / '.workflow/config.toml'
        text = path.read_text().replace(self.base, 'main')
        for key, inputs in [('unit', ['a.txt', 'src']), ('other', ['other']), ('integration', ['integration'])]:
            header = f'[checks.{key}]'
            extra = '\naffected_by = ["unit"]' if key == 'integration' else ''
            text = text.replace(header, header + '\nhermetic = true\ninput_paths = ' + json.dumps(inputs) + extra)
        path.write_text(text)
        self.contract_file('contract.json', scope=['a.txt', 'src', 'other'],
                           acceptance=[dict(text='All modules pass', checks=['unit', 'other', 'integration'])])
        self.git('commit', '-qam', 'register paths')
        self.git('checkout', '-qb', 'feature')
        self.prepare()

    def cli(self, *args, expected=0):
        proc = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root),
                               'verify', *args], capture_output=True, timeout=90)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def plan(self, **kwargs):
        return evidence.verify(self.root, *self.configuration(), affected=True, **kwargs)

    def test_deferred_checks_never_become_evidence(self):
        self.setup_project()
        self.verify()
        (self.root / 'a.txt').write_text('changed')
        plan = self.cli('--affected')
        self.assertEqual(list(plan['checks']), ['unit', 'integration'])
        self.assertEqual(plan['impact'], dict(changed_paths=['a.txt'], fallback=None, deferred=['other'],
                         reasons=dict(unit='input_changed', integration='upstream_affected')))
        self.assertIn('argv', plan['checks']['unit'])
        self.assertIn('--approved-plan', plan['approval'])
        args = ('--execute', '--approved-policy', plan['policy_sha256'])
        self.cli('--affected', *args, expected=2)
        self.cli('--affected', '--pending', expected=2)
        self.cli('--affected', '--tier', 'fast', expected=2)
        done = self.cli('--affected', *args, '--approved-plan', plan['plan_sha256'], '--next-pending')
        self.assertEqual(done['deferred'], ['other'])
        self.assertNotIn('retained', done)
        summary = evidence.execution_summary(done)
        self.assertEqual(summary['deferred'], ['other'])
        self.assertNotIn('argv', json.dumps(summary))
        for key in ('evidence', 'task_evidence'):
            saved = json.loads((self.root / done[key]).read_bytes())
            self.assertEqual([c['check'] for c in saved['checks']], ['unit', 'integration'])
            self.assertNotIn('impact', saved)
        view = self.resume()
        self.assertEqual(view['checks']['other']['status'], 'stale')
        self.assertEqual(view['evidence_causes'], {'other': ['code_content_changed']})
        self.assertEqual(view['acceptance'][0]['status'], 'pending')
        card = self.resume_cli('--card')
        self.assertEqual(card['evidence_causes'], view['evidence_causes'])
        self.assertFalse(card['merge_authorized'])
        full = done['next_pending']
        self.assertEqual(full, self.cli('--pending'))
        self.assertEqual(list(full['checks']), ['other'])
        self.assertEqual(set(full['retained']), {'unit', 'integration'})
        self.cli('--pending', *args, '--approved-plan', full['plan_sha256'])
        self.assertEqual(self.resume()['acceptance'][0]['status'], 'verified')

    def resume_cli(self, *flags):
        return json.loads(subprocess.check_output([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project',
                                                   str(self.root), 'resume', *flags], timeout=90))

    def test_gate_rejects_unexamined_module_and_plan_sees_parallel_attempt(self):
        self.setup_project()
        (self.root / 'a.txt').write_text('feature work')
        self.git('commit', '-qm', 'feature work', '--', 'a.txt')
        plan = self.plan()
        first = self.verify(affected=True, approved_plan=plan['plan_sha256'])
        self.assertEqual(first['deferred'], ['other'])
        with patch.object(evidence, 'execute') as run, self.assertRaisesRegex(WorkflowError, 'preview --affected'):
            self.verify(affected=True, approved_plan=plan['plan_sha256'])
        run.assert_not_called()
        self.draft()
        self.commit_task()
        cmd = [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root),
               'check', '--gate', '--require-task']
        gate = subprocess.run(cmd, capture_output=True, timeout=90)
        self.assertEqual(gate.returncode, 1, gate.stdout + gate.stderr)
        report = json.loads(gate.stdout)
        self.assertFalse(report['gate']['passed'])
        self.assertIn('checks not passed for current code: other=missing', report['tasks'][0]['problems'])
        full = self.cli('--pending')
        self.verify(pending=True, approved_plan=full['plan_sha256'])
        self.draft()
        self.commit_task()
        self.assertTrue(json.loads(subprocess.check_output(cmd, timeout=90))['gate']['passed'])

    def test_committed_staged_rename_untracked_and_unknown(self):
        self.setup_project()
        self.assertEqual(self.plan()['impact']['fallback'], 'no_code_changes')
        (self.root / 'a.txt').write_text('committed change')
        self.git('commit', '-qm', 'edit feature', '--', 'a.txt')
        self.assertEqual(self.plan()['impact']['deferred'], ['other'])
        (self.root / 'other').mkdir()
        self.git('mv', 'a.txt', 'other/moved')
        self.assertEqual(self.plan()['impact']['changed_paths'], ['a.txt', 'other/moved'])
        self.assertEqual(self.plan()['impact']['deferred'], [])
        (self.root / 'src').mkdir()
        (self.root / 'src/new.txt').write_text('untracked')
        self.assertIn('src/new.txt', self.plan()['impact']['changed_paths'])
        (self.root / 'unmapped').write_text('shared input')
        unknown = self.plan()
        self.assertEqual(unknown['impact']['fallback'], 'unmapped_change')
        self.assertEqual(set(unknown['checks']), {'unit', 'integration', 'other'})
        (self.root / '.gitignore').write_text('*.tmp\n')
        self.assertEqual(self.plan()['impact']['fallback'], 'protected_change')

    def test_stale_plan_and_mode_switch_rejected_before_command(self):
        self.setup_project()
        (self.root / 'a.txt').write_text('reviewed')
        plan = self.plan()
        with patch.object(evidence, 'execute') as run, patch.object(actors, 'snapshot', wraps=actors.snapshot) as lookup:
            with self.assertRaisesRegex(WorkflowError, 'preview --affected'):
                self.verify(affected=True, online=True, approved_plan=plan['plan_sha256'])
            lookup.assert_not_called()
            with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
                self.verify(pending=True, approved_plan=plan['plan_sha256'])
            (self.root / 'a.txt').write_text('same selection, changed bytes')
            with self.assertRaisesRegex(WorkflowError, 'preview --affected'):
                self.verify(affected=True, approved_plan=plan['plan_sha256'])
            run.assert_not_called()

    def test_declaration_through_link_and_protected_parent_require_all_checks(self):
        self.setup_project()
        (self.root / 'a.txt').write_text('mapped edit')
        cfg = self.configuration()[0]
        code = evidence.inspect(self.root, 'main')
        cfg['integration']['protected_paths'] = ['a.txt/nested']
        self.assertEqual(impact.choose(self.root, cfg, code, None)['fallback'], 'protected_change')
        cfg['integration']['protected_paths'] = []
        target = self.root / 'other'
        target.mkdir()
        try:
            (self.root / 'src').symlink_to(target, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f'directory links unavailable: {exc}')
        cfg['checks']['unit']['input_paths'] = ['src/current/input.txt']
        result = impact.choose(self.root, cfg, code, None)
        self.assertEqual(result['fallback'], 'aliased_input')
        self.assertEqual(result['deferred'], [])

    def test_incomplete_base_and_contract_drift_fall_back(self):
        self.setup_project()
        (self.root / 'a.txt').write_text('local')
        real = evidence.inspect
        for extra, reason in ((dict(fingerprint_complete=False), 'incomplete_fingerprint'),
                              (dict(base_is_ancestor=False), 'base_not_integrated')):
            with patch.object(evidence, 'inspect', side_effect=lambda *args: dict(real(*args), **extra)):
                plan = self.plan()
                self.assertEqual(plan['impact']['fallback'], reason)
                self.assertEqual(plan['impact']['deferred'], [])
                if not extra.get('fingerprint_complete', True):
                    self.assertIsNone(plan['approval'])
                    self.assertIsNone(plan['plan_sha256'])
        (self.root / 'contract.json').write_text('unreviewed edits')
        self.assertEqual(self.plan()['impact']['fallback'], 'changed_contract_inputs')
        config = self.configuration()[0]
        config['checks']['unit']['affected_by'] = ['integration']
        with self.assertRaisesRegex(WorkflowError, 'Cycle'):
            policy.validate_config(config)

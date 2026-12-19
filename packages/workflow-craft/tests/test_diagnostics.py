"""Hints are advisory. The approved execution, evidence, and exit status remain authoritative."""
import json
import subprocess
import sys
import unittest

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import evidence, failure_signals as signals, records


class DiagnosticTests(TaskFixture):
    def cli(self, *args, expected=0):
        run = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root), *args],
                             capture_output=True, timeout=60)
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        if '--summary' in args:
            self.assertEqual(len(run.stdout.splitlines()), 1)
        return json.loads(run.stdout)

    def test_approval_and_status(self):
        self.prepare()
        preview = self.cli('verify')
        self.assertIn('argv', preview['checks']['unit'])
        self.assertIn('side_effects', preview)
        self.assertIn('--summary requires', self.cli('verify', '--summary', expected=2)['message'])
        self.cli('verify', '--execute', '--summary', expected=2)
        self.cli('verify', '--execute', '--summary', '--approved-policy', '0' * 64, expected=2)
        self.assertEqual(self.resume()['verification_attempts'], {})
        result = self.cli('verify', '--execute', '--approved-policy', preview['policy_sha256'], '--summary')
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['checks'], [dict(check='unit', status='passed', exit_code=0)])
        self.assertNotIn('failure_guidance', result)
        self.assertEqual(self.resume()['verification_attempts']['unit']['attempts'], 1)

    def test_only_bounded_hints_survive_and_become_stale(self):
        (self.root / 'runner.py').write_text("import missing_dependency_for_fixture_21\n")
        self.checks([('unit', 'import runpy; runpy.run_path("runner.py")', 20), ('later', 'pass', 20)])
        self.git('add', 'runner.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'configure dependency failure')
        self.prepare()
        run = self.cli('verify', '--execute', '--approved-policy', self.configuration()[1], '--summary', expected=1)
        self.assertEqual(run['status'], 'failed')
        self.assertEqual(run['checks'][0]['reason'], 'module_not_found')
        self.assertEqual(run['checks'][1]['reason'], 'earlier_check_did_not_complete')
        self.assertTrue(run['failure_tails_omitted'])
        self.assertTrue({'argv', 'before', 'after', 'actor', 'ephemeral_failure_tails'}.isdisjoint(run))
        self.assertNotIn('argv', run['checks'][0])
        for key in ('evidence', 'task_evidence'):
            raw = (self.root / run[key]).read_text(encoding='utf-8')
            self.assertNotIn('missing_dependency_for_fixture_21', raw)
            self.assertNotIn('failure_guidance', raw)
            self.assertEqual(json.loads(raw)['run_id'], run['run_id'])
        for result in (run, self.resume(), self.cli('resume', '--brief'), self.cli('resume', '--focus')):
            self.assertEqual(result['failure_guidance'], {'unit': 'check_dependency_and_import_path'})
            self.assertNotIn('missing_dependency_for_fixture_21', json.dumps(result))
        self.verify()
        third = self.verify()
        self.assertEqual(evidence.execution_summary(third)['circuit_breaker']['consecutive_failures'], 3)
        (self.root / 'runner.py').write_text('pass\n')
        self.assertNotIn('failure_guidance', self.cli('resume', '--focus'))


class SignalTests(unittest.TestCase):
    def test_ambiguous_or_mismatched_evidence(self):
        cfg = {'checks': {'unit': {'argv': ['test']}}}
        command = records.command_hash(['test'], '.')
        check = dict(status='failed', reason='syntax_error', command_sha256=command)
        heads = {'unit': {'a': (None, dict(drift=[]), check)}}
        self.assertEqual(signals.current_guidance(cfg, heads), {'unit': 'inspect_source_syntax'})
        for other in (dict(check, status='passed'), dict(check, reason='module_not_found'),
                      dict(check, command_sha256='f'*64)):
            heads['unit']['b'] = (None, dict(drift=[]), other)
            self.assertEqual(signals.current_guidance(cfg, heads), {})

    def test_failure_classes(self):
        for line, expected in [
            ('SyntaxError: bad expression', 'syntax_error'), ('AssertionError', 'assertion_error'),
            ('Error [ERR_MODULE_NOT_FOUND]: package', 'module_not_found'),
            ("Error: Cannot find module 'x'", 'module_not_found'),
            ('warning about SyntaxError: example', None), ('exit 1', None),
            ('AssertionError: old\nSyntaxError: current', 'syntax_error'),
        ]:
            self.assertEqual(signals.output_signal(line), expected)
        for status, reason, layer, expected in [
            ('failed', 'assertion_error', 'unit', 'compare_expected_and_actual'),
            ('failed', 'assertion_error', 'eval', 'compare_evaluation_with_acceptance'),
            ('failed', 'module_not_found', 'eval', 'check_dependency_and_import_path'),
            ('incomplete', 'timeout', 'unit', 'inspect_timeout'),
            ('incomplete', 'cancelled', 'unit', 'review_interruption'),
            ('not_run', 'executable_or_cwd_missing', 'unit', 'check_executable_and_working_directory'),
            ('not_run', 'earlier_check_did_not_complete', 'unit', None),
            ('failed', 'unrecognized text', 'unit', None),
        ]:
            check = dict(status=status, reason=reason, exit_code=1)
            self.assertEqual(signals.guidance(check, dict(layer=layer), []), expected)
        self.assertEqual(signals.guidance(check, {}, ['drift']), 'review_input_drift')

    def test_breaker_uses_only_observed_predecessors(self):
        history = {}
        def attempt(name, parents, status='failed', cmd='test'):
            check = dict(status=status, check='unit', supersedes=parents, command_sha256=records.command_hash([cmd]))
            row = dict(checks=[check], status=status, created_at=name)
            history[name] = (name, row, check)
            return row

        attempt('future', [])
        attempt('later', ['future'])
        attempt('earlier', ['later'], 'passed')
        def count(*parents):
            record = attempt('now', list(parents))
            return evidence._consecutive_failure_streak({'unit': history}, record)
        self.assertEqual(count('later'), (3, ['unit']))
        self.assertEqual(count('earlier'), (1, []))
        self.assertEqual(count('later', 'earlier'), (1, []))
        self.assertEqual(count('missing'), (1, []))
        self.assertEqual(count(), (1, []))
        attempt('old', [], cmd='obsolete')
        attempt('old_again', ['old'], cmd='obsolete')
        attempt('changed', ['old_again'])
        self.assertEqual(count('old_again'), (1, []))
        self.assertEqual(count('changed'), (2, []))

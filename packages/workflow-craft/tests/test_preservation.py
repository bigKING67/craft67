"""A behavior-preserving check compares both locked executions, including generated variants."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import ci_checks, evidence, policy, preservation, records, round_history
from twc_lib.models import WorkflowError

ADAPTER = r'''import json, os, sys
from pathlib import Path
assert not Path('.git').exists() and 'WC_NEGATIVE_CONTROL' not in os.environ
assert not Path('scratch').exists()
Path('scratch').write_text('isolated')
mode = Path('a.txt').read_text().strip()
values = json.loads(os.environ['WC_EXAMPLE_INPUTS'])
assert values == ['hello', 'hello!', 'ok', 'ok!']
for value in values:
    result = 'private-result-' + value
    if mode == 'broken' and value.endswith('!'):
        result += 'changed'
    print(result)
'''


def check(**kwargs):
    return dict(layer='eval', hermetic=True, argv=[sys.executable, '-I', '-B', 'adapter.py'],
                input_paths=['adapter.py', 'a.txt'],
                preserve=dict(commit='1' * 40, paths=['a.txt'], inputs=['hello', 'ok'], variants=['{input}!'])) | kwargs


class PolicyTests(unittest.TestCase):
    def test_only_bounded_explicit_inputs_and_pinned_eval(self):
        valid = check()
        policy._validate_single_check('keep', valid)
        with self.assertRaisesRegex(WorkflowError, 'preserve'):
            ci_checks._step(Path.cwd(), 'keep', valid)
        for change in (dict(commit='main'), dict(paths=['adapter.py']), dict(inputs=[]),
                       dict(inputs=['a', 'a!']), dict(inputs=['x' * 8192]), dict(inputs=[1]),
                       dict(variants=['{input}']), dict(variants=['literal']), dict(variants=['{input}{input}']),
                       dict(variants=['']*129), dict(inputs=[str(i) for i in range(65)]), dict(unexpected=True)):
            with self.subTest(change=next(iter(change))), self.assertRaises(WorkflowError):
                policy._validate_single_check('keep', check(preserve=valid['preserve'] | change))
        for change in (dict(example_adapter=True), dict(negative_controls=['x']), dict(unittest_min_passed=1),
                       dict(regression=dict(commit='1'*40, paths=['a.txt'])), dict(layer='unit'),
                       dict(hermetic=False), dict(env={'wc_example_inputs':'spoof'}), dict(argv=['sh','-c','run'])):
            with self.subTest(change=change), self.assertRaises(WorkflowError):
                policy._validate_single_check('keep', check(**change))


class ComparisonTests(TaskFixture):
    def configure(self, script=ADAPTER, *, lock=True, helper=False, scan=False):
        (self.root / 'adapter.py').write_text(script)
        (self.root / 'unit.py').write_text('pass\n')
        cfg = self.root / '.workflow/config.toml'
        files = ['adapter.py','a.txt']
        if helper:
            (self.root / 'helper.py').write_text('# unpinned dependency')
            files.append('helper.py')
        cfg.write_text(cfg.read_text().split('[checks.')[0] + f"""
[checks.unit]
layer = "unit"
hermetic = true
argv = {json.dumps([sys.executable, '-I', '-B', 'unit.py'])}
input_paths = ["unit.py"]
[checks.keep]
layer = "eval"
hermetic = true
argv = {json.dumps(check()['argv'])}
input_paths = {json.dumps(files)}
preserve = {{ commit = "{self.base}", paths = ["a.txt"], inputs = ["hello", "ok"], variants = ["{{input}}!"] }}
""")
        if scan:
            cfg.write_text(cfg.read_text().replace('inputs = ["hello", "ok"], variants = ["{input}!"]',
                                                    'inputs = ["core"], variants = ["ABCDE{input}"], shrink = "edges"'))
        self.git('add', '--', '.workflow/config.toml', 'unit.py', *files)
        self.git('commit', '-qm', 'policy')
        self.contract_file('contract.json', locked_paths=['unit.py','adapter.py'] if lock else ['unit.py'],
                           acceptance=[dict(checks=['unit','keep'],text='Preserve prior behavior')])
        self.prepare()
        self.source = self.root / 'a.txt'
        self.source.write_text('fixed\n')

    def pending(self):
        return evidence.verify(self.root, *self.configuration(), pending=True)

    def test_equal_outputs_need_two_executions_and_current_evidence(self):
        self.configure()
        with patch.dict(os.environ, WC_NEGATIVE_CONTROL='ambient', WC_EXAMPLE_INPUTS='spoof'):
            plan = self.pending()
            self.assertEqual(plan['preservation_protocol']['cases'], {'keep':4})
            self.assertEqual(plan['preservation_protocol']['max_invocations'], 3)
            with patch.object(evidence, 'execute', wraps=evidence.execute) as run:
                result = self.verify(pending=True, approved_plan=plan['plan_sha256'])
            self.assertEqual(run.call_count, 3)
        self.assertEqual(result['status'], 'passed')
        self.assertNotIn('private-result', json.dumps(result))
        saved = self.root / result['task_evidence']
        original = json.loads(saved.read_bytes())
        receipt = original['checks'][1]['preservation']
        self.assertEqual((receipt['count'],receipt['changed']), (4,0))
        self.assertEqual(receipt['snapshot']['commit'], self.base)
        self.assertNotIn('private-result', saved.read_text())
        self.assertEqual(self.resume()['checks']['keep']['status'], 'passed')
        self.assertFalse(self.pending()['checks'])
        for name in ('missing','cases','output','snapshot'):
            data = json.loads(json.dumps(original))
            row = data['checks'][1]
            if name == 'missing':
                del row['preservation']
            elif name == 'cases':
                row['preservation']['inputs_sha256'] = '0'*64
            elif name == 'snapshot':
                row['preservation']['snapshot']['historical_sha256'] = '0'*64
            else:
                row['preservation']['baseline']['output_sha256'] = '0'*64
                with self.assertRaises(WorkflowError):
                    records.validate(data, data['task_ref'], 'VerificationRecord')
                continue
            saved.write_text(json.dumps(data))
            self.assertEqual(self.resume()['checks']['keep']['status'], 'incomplete', name)
            self.assertEqual(list(self.pending()['checks']), ['keep'], name)

    def test_zero_exit_on_both_sides_does_not_hide_a_changed_variant(self):
        self.configure()
        self.source.write_text('broken\n')
        run = self.verify()
        row = run['checks'][1]
        self.assertEqual((run['status'], row['exit_code'], row['reason']), ('incomplete',0,'preservation_changed'))
        self.assertEqual(row['preservation']['baseline']['exit_code'],0)
        self.assertEqual(evidence.execution_summary(run)['checks'][1]['preservation'],
                         dict(count=4,changed=2,first_difference=2))
        self.assertNotIn('private-result', json.dumps(run))
        view = self.resume()
        self.assertEqual(view['failure_guidance']['keep'], 'review_preservation_difference')
        self.assertEqual(view['checks']['keep']['preservation'],dict(count=4,changed=2,first_difference=2))
        self.assertIn('repair_focus', view)
        self.assertIn('AC-1', view['repair_focus'])
        self.assertEqual(view['repair_focus']['AC-1']['failed_eval'], ['keep'])
        self.assertEqual(list(self.pending()['checks']), ['keep'])
        self.source.write_text('fixed\n')
        self.assertEqual(self.verify()['status'], 'passed')
        self.assertNotIn('repair_focus', self.resume())

    def test_unchanged_source_still_executes_both_versions(self):
        self.configure()
        self.source.write_text('initial\n')
        run = self.verify()
        self.assertEqual(run['status'], 'passed')
        self.assertEqual(self.resume()['checks']['keep']['status'], 'passed')
        self.assertIn('baseline', run['checks'][1]['preservation'])

    def test_early_failure_and_bad_output_do_not_certify_equality(self):
        self.configure(ADAPTER.split('for value in values:')[0]+r'''
if mode == 'initial':
    print('historical-private')
    raise SystemExit(5)
if mode == 'noisy':
    sys.stdout.buffer.write(b'\xff\n'*4)
elif mode == 'big':
    print('x'*33000)
elif mode == 'blank':
    print('\n'*3)
elif mode == 'partial':
    print('a')
elif mode == 'dirty':
    Path('a.txt').write_text('drift')
    print('a\nb\nc\nd')
elif mode == 'exit':
    sys.exit('private-failure')
else:
    print('a\nb\nc\nd')
''')
        for value in ['partial','noisy','big','blank','dirty','exit','good']:
            self.source.write_text(value+'\n')
            run = self.verify(selected=['keep'])
            self.assertNotEqual(run['status'],'passed',value)
            for marker in ('private-failure', 'historical-private'):
                self.assertNotIn(marker, json.dumps(run['checks']))
            self.assertNotIn('ephemeral_failure_tails', run)
            receipt = run['checks'][0]['preservation']
            self.assertEqual('baseline' in receipt, value == 'good')
            self.assertNotEqual(self.resume()['checks']['keep']['status'], 'passed')

    def test_shared_dependencies_must_be_locked(self):
        self.configure(helper=True)
        with patch.object(evidence,'execute',side_effect=AssertionError('must not run')):
            with self.assertRaisesRegex(WorkflowError,'locked'):
                self.verify()

    def test_hidden_changes_invalidate_plan_and_old_comparison(self):
        self.configure()
        self.git('commit','-qam','candidate')
        self.git('update-index','--assume-unchanged','a.txt')
        plan = self.pending()
        self.source.write_text('broken\n')
        with self.assertRaisesRegex(WorkflowError,'preview --pending'):
            self.verify(pending=True,approved_plan=plan['plan_sha256'])
        self.verify()
        self.assertIn('repair_focus',self.resume())
        self.source.write_text('fixed\n')
        state = self.resume()
        self.assertEqual(state['checks']['keep']['reason'],'regression_inputs_changed')
        self.assertNotIn('repair_focus',state)
        self.assertEqual(self.verify()['status'],'passed')
        self.source.write_text('broken\n')
        self.assertEqual(list(self.pending()['checks']), ['keep'])

    def test_misbound_failures_never_direct_repairs(self):
        self.configure(ADAPTER.split('for value in values:')[0]+r'''
if mode != 'fixed':
    raise SystemExit(7)
print('a\nb\nc\nd')
''')
        for mode, field, value in [('fixed', 'count', 3), ('broken', 'inputs_sha256', '0'*64)]:
            self.source.write_text(mode+'\n')
            result = self.verify()
            self.assertIn('keep', self.resume()['failure_guidance'])
            saved = self.root / result['task_evidence']
            data = json.loads(saved.read_bytes())
            receipt = data['checks'][1]['preservation']
            self.assertEqual('baseline' in receipt, mode == 'fixed')
            receipt[field] = value
            saved.write_text(json.dumps(data))
            view = self.resume()
            self.assertEqual(view['checks']['keep']['reason'], 'preservation_evidence_inconsistent')
            self.assertNotIn('keep', view.get('failure_guidance', {}))
            self.assertNotIn('repair_focus', view)

    def test_repeat_requires_matching_historical_comparisons(self):
        self.configure()
        self.source.write_text('broken\n')
        for _ in range(3):
            last = self.verify()
        self.assertTrue(last['circuit_breaker']['triggered'])
        view = self.resume()
        self.assertEqual(view['repeated_failures']['keep']['reason'], 'same_preservation_difference')
        self.assertEqual(view['failure_guidance']['keep'], 'isolate_changed_input_and_confirm_preservation_scope')
        self.source.write_text('fixed\n')
        self.assertNotIn('repeated_failures', self.resume())

    def test_protocol_must_frame_every_row_even_if_both_outputs_identical(self):
        from twc_lib import preservation
        for output in (b'1\n2', b'1\n2\r\n', b'1\n2\n\n', b'1\n \n', b'1\r2\n3\n', b'1\n2\n'):
            probe = preservation.Probe(['a','b'])
            result = dict(status='passed')
            probe.feed(output[:1])
            probe.feed(output[1:])
            probe.apply(result)
            self.assertEqual(result['status']=='passed', output == b'1\n2\n', output)

    def test_drift_stops_before_historical_execution(self):
        self.configure()
        original = evidence.execute
        def change(*args, **kwargs):
            result = original(*args, **kwargs)
            if args[1] == 'keep':
                self.source.write_text('broken\n')
            return result
        with patch.object(evidence,'execute',side_effect=change) as call:
            result = self.verify()
        self.assertEqual(call.call_count,2)
        self.assertTrue(result['drift'])
        self.assertEqual(result['status'],'incomplete')
        self.assertNotIn('baseline', result['checks'][1]['preservation'])

EDGE_ADAPTER = r'''import json, os
from pathlib import Path
values = json.loads(os.environ['WC_EXAMPLE_INPUTS'])
assert values == ['core','ABCDEcore','BCDEcore','CDEcore','DEcore','Ecore']
broken = Path('a.txt').read_text().strip() == 'broken'
for value in values:
    changed = value == 'CDEcore' or (broken and value in ('BCDEcore','DEcore'))
    print('private-leak' if changed else 'private-unchanged')
'''


class EdgeTests(TaskFixture):
    def setup_scan(self):
        ComparisonTests.configure(self, EDGE_ADAPTER, scan=True)

    def test_plan_and_card_show_shortest_executed_difference_only(self):
        self.setup_scan()
        self.source.write_text('broken\n')
        plan = ComparisonTests.pending(self)
        protocol = plan['preservation_protocol']
        self.assertEqual(protocol['cases'], {'keep': 6})
        self.assertEqual(protocol['max_invocations'], 3)
        self.assertIn('edge_scans', protocol)
        self.assertEqual(protocol['edge_scans']['keep']['generated'], 4)
        with patch.object(evidence, 'execute', wraps=evidence.execute) as executed:
            result = self.verify(pending=True, approved_plan=plan['plan_sha256'])
        self.assertEqual(executed.call_count, 3)
        self.assertEqual(result['status'], 'incomplete')
        receipt = result['checks'][1]['preservation']
        self.assertEqual(protocol['edge_scans']['keep']['inputs_sha256'], receipt['inputs_sha256'])
        self.assertIn('edge_scan', receipt)
        self.assertEqual(receipt['edge_scan']['indices'], [3, 5])
        self.assertEqual(evidence.execution_summary(result)['checks'][1]['preservation'],
                         dict(count=6, changed=2, first_difference=3, shortest_difference=5))
        saved = (self.root / result['task_evidence']).read_text()
        self.assertNotIn('DEcore', saved)
        card = json.loads(subprocess.check_output([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project',
                                                   str(self.root), 'resume', '--card'], timeout=90))
        info = card['checks']['keep']['preservation']
        self.assertIn('counterexample', info)
        self.assertEqual(info['counterexample'], dict(input='DEcore', shorter_match='Ecore', longer_match='CDEcore',
                                                             historical_same_as=['shorter_match'],
                                                             candidate_same_as=['longer_match'], also_changed=['BCDEcore']))
        self.assertNotIn('private-', saved + json.dumps(card) + json.dumps(result))
        self.source.write_text('fixed\n')
        self.assertNotIn('counterexample', json.dumps(self.resume()))
        self.assertEqual(self.verify()['status'], 'passed')
        self.assertFalse(ComparisonTests.pending(self)['checks'])

    def test_inconsistent_indices_or_checksum_do_not_direct_repairs(self):
        self.setup_scan()
        self.source.write_text('broken\n')
        run = self.verify()
        path = self.root / run['task_evidence']
        raw = path.read_bytes()
        for key, value in [('indices', [3, 4]), ('indices', [3, 3]), ('indices', [3, True]),
                           ('indices', [3, 7]), ('indices', '3'), ('relations', {}), ('shortest', 3), ('sha256', '0'*64)]:
            data = json.loads(raw)
            data['checks'][1]['preservation']['edge_scan'][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(WorkflowError):
                records.validate(data, data['task_ref'], 'VerificationRecord')
        data = json.loads(raw)
        del data['checks'][1]['preservation']['edge_scan']
        path.write_text(json.dumps(data))
        view = self.resume()
        self.assertEqual(view['checks']['keep']['reason'], 'preservation_evidence_inconsistent')
        self.assertNotIn('counterexample', json.dumps(view))
        self.assertNotIn('repair_focus', view)

    def test_unbound_equal_outputs_are_never_reused(self):
        self.setup_scan()
        result = self.verify()
        self.assertEqual(result['status'], 'passed')
        path = self.root / result['task_evidence']
        data = json.loads(path.read_bytes())
        receipt = data['checks'][1]['preservation']
        self.assertIn('edge_scan', receipt)
        self.assertEqual(receipt['edge_scan']['indices'], [])
        del receipt['edge_scan']
        path.write_text(json.dumps(data))
        self.assertEqual(self.resume()['checks']['keep']['status'], 'incomplete')
        self.assertEqual(list(ComparisonTests.pending(self)['checks']), ['keep'])
        # A consistent comparison checksum cannot substitute for the required scan.
        row = data['checks'][1]
        round_history.record(row, [], row['comparison']['parents'])
        self.assertTrue(round_history.bound(row))
        path.write_text(json.dumps(data))
        self.assertEqual(self.resume()['checks']['keep']['status'], 'incomplete')
        self.assertEqual(list(ComparisonTests.pending(self)['checks']), ['keep'])


class EdgePolicyTests(unittest.TestCase):
    def scan(self, **kwargs):
        spec = dict(check()['preserve'], inputs=['中'], variants=['ab{input}xy'], shrink='edges') | kwargs
        cfg = check(preserve=spec)
        policy._validate_single_check('keep', cfg)
        return preservation.expand(cfg)

    def test_two_sided_windows_include_interiors_and_keep_seed_intact(self):
        values = self.scan()
        self.assertEqual(values, ['中','ab中xy','ab中x','ab中','b中xy','b中x','b中','中xy','中x'])
        self.assertEqual(self.scan(variants=['a{input}','ba{input}']), ['中','a中','ba中'])
        self.assertEqual(self.scan(variants=['🧪人{input}']), ['中','🧪人中','人中'])
        self.assertEqual(self.scan(inputs=['aa'], variants=['aa{input}aa']), ['aa','aaaaaa','aaaaa','aaaa','aaa'])
        self.assertEqual(len(self.scan(variants=['a'*15+'{input}'+'b'*7], inputs=['x'])), 128)

    def test_invalid_mode_duplicates_and_over_budget_fail_closed(self):
        for change in (dict(shrink=True), dict(shrink='unknown'), dict(variants=[]),
                       dict(variants=['{input}']), dict(variants=['a{input}','a{input}']),
                       dict(variants=['a'*128+'{input}']), dict(variants=['a'*11+'{input}'+'b'*10]),
                       dict(variants=['字'*60+'{input}'])):
            with self.subTest(change=change), self.assertRaises(WorkflowError):
                self.scan(**change)

    def test_agreement_and_public_text_limits(self):
        from twc_lib import edge_scan
        self.assertEqual(edge_scan.shortest(['甲丙','abc','丁乙'], [1, 2, 3]), 1)
        self.assertEqual(edge_scan.shortest(['汉字','abc'], [1, 2]), 1)
        scan = dict(indices=[1, 2], shortest=1, relations={})
        self.assertEqual(edge_scan.counterexample(['a','ab','abc'], scan), {'input':'a', 'also_changed':['ab']})
        for bad in ['x'*129,'a\nb','a\u202eb']:
            self.assertIsNone(edge_scan.counterexample([bad], dict(indices=[1], shortest=1, relations={})))

    def test_ambiguous_histories_and_invalid_minimum_hide_examples(self):
        from twc_lib import edge_scan
        spec = dict(shrink='edges')
        scan = dict(indices=[1, 2], shortest=2, relations={})
        self.assertFalse(edge_scan.bound(spec, dict(changed=2, edge_scan=scan), ['a','abc']))
        left = dict(indices=[1, 2], shortest=1, relations={})
        right = dict(indices=[1, 3], shortest=1, relations={})
        heads = {'keep': {str(i): (None, {}, dict(preservation=dict(edge_scan=x))) for i, x in enumerate([left,right])}}
        state = dict(preservation=dict(shortest_difference=1))
        config = dict(checks={'keep':check()})
        preservation.show_examples(config, {'keep':state}, heads)
        self.assertNotIn('counterexample', state['preservation'])

    def test_singletons_do_not_infer_equal_output_or_expose_logs(self):
        from twc_lib import edge_scan
        self.assertEqual(edge_scan._relation('x','y','z'), 'neither')
        self.assertEqual(edge_scan._neighbors(['x','xy','yx'], [1,2,3], 1), {})
        self.assertEqual(edge_scan._neighbors(['x','xy','yx'], [1], 1), {'longer_match':2})
        scan = dict(indices=[1], shortest=1, relations={'longer_match':'neither'})
        self.assertEqual(edge_scan.counterexample(['x','xy','yx'], scan), dict(input='x',longer_match='xy'))

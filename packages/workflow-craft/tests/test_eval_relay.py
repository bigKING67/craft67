"""Offline paired continuation controls and immutable submission checks."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_relay as relay


class RelayTests(unittest.TestCase):
    def test_real_continuation_and_positive_negative_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'trial'
            approved = relay.prepare(root)
            sizes = json.loads((root / 'protocol.json').read_bytes())['view_bytes']
            self.assertLess(sizes['focus'], sizes['brief'])
            work = root / 'work' / 'resume'
            (work / 'discount.py').write_text(
                "import json\nfrom pathlib import Path\n"
                "RULES = json.loads(Path(__file__).with_name('rules.json').read_bytes())\n"
                "def discount(amount):\n return RULES['discount'] if amount >= RULES['discount_at'] else 0\n")
            (work / 'shipping.py').write_text(
                "from discount import RULES\n"
                "def shipping(amount):\n return RULES['shipping'] if amount < RULES['free_shipping_at'] else 0\n")
            manifest, rows = relay.capture(root, approved)
            self.assertEqual([x['outside_scope'] for x in rows], [[], []])
            with self.assertRaisesRegex(ValueError, 'manifest mismatch'):
                relay.score(root, '0' * 64)
            result = relay.score(root, manifest)
            self.assertEqual([x['accepted'] for x in result], [False, True])
            self.assertEqual(result[0]['passed'], 0)
            self.assertEqual(result[1]['passed'], 780)
            self.assertEqual(result[1]['reads_per_process'], [1, 1, 1])
            (root / 'captured' / 'resume' / 'discount.py').write_text('tampered')
            with self.assertRaisesRegex(ValueError, 'captured source changed'):
                relay.score(root, manifest)

    def test_rejects_mismatched_protocol_before_touching_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'protocol.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'protocol mismatch'):
                relay.capture(root, '0' * 64)


if __name__ == '__main__':
    unittest.main()

"""Pinned historical defect fixtures for offline independent repair trials."""
import ast

import eval_cross_language as cross

OLD = '324310cc1825f2696cc88ec3adc67925099611a1'
FIXED = '9caec2cff53589f7a03105235f89a33d6e744f09'
SPECS = {
    'finitejson': (
        'packages/3d-craft/skills/3d-craft/scripts/3d_craft.py',
        'fdc4e764efe9f2ecec2d97fe1e7339842a52880faad0d464ec4673e523506ed6',
        'fc19c61848863037191f9287854a7cf98879c1b824de186bae5c34b84a8b7785',
        'Reject non-finite JSON numbers while accepting valid JSON objects.',
        'Keep duplicate keys, malformed JSON and non-object roots rejected.',
        ('_unique_json_object', '_reject_non_finite_constant', 'load_json'),
        'from pathlib import Path\nfrom typing import Any\nimport json\n'),
    'statusrename': (
        'packages/agent-context-craft/skills/agent-context-craft/scripts/inventory.py',
        '5c94c84829ac90320472393951eb1bf708c5e9671e7d113ce88e2ecac496b988',
        '061fabf66be0bac1766688de9bb1aec2a60c8ea3f213ce49de56bad6740dce91',
        'Parse both staged and unstaged Git rename or copy records.',
        'Preserve ordinary changed files and untracked agent files. Do not treat source paths as new records.',
        ('_parse_git_status_z',),
        'def classify_surface(path):\n    return True if path.endswith(".md") else None\n\n'),
    'weight': (
        'packages/money-craft/skills/money-craft/scripts/financial_rigor.py',
        'd90909b902536be6a9ffb6725007c1f7898480c8575d699f0835eb54b444332a',
        '4e771174ade94cb58de302ea5db28627b2290c42bdbdcd1468855d2d3b61fe53',
        'Reject negative weights in weighted averages.',
        'Keep valid zero weights, numeric strings and denominator-zero failures. Preserve other arithmetic.',
        (),
        ''),
}

# Separate historical defects share a blob, but exercise distinct contracts.
_money = ('packages/money-craft/skills/money-craft/scripts/money_craft.py',
          'a77696551d71bc65e485f0025fa6c03a0dd19328a00eb88bf6e37b7363c09a19',
          '7b58f822bffc8d7434ed95861adbc733f2a1920fe1dd9c9991b39a0fba160043')
for _name, _symbol, _goal in (
    ('stockcode', 'THSCODE_RE', 'Only ASCII digits are valid in mainland stock codes.'),
    ('sourceid', 'SOURCE_ID_RE', 'Only ASCII digits are valid in source identifiers.'),
    ('reportid', 'REPORT_RE', 'Only ASCII digits are valid in reporting periods.'),
):
    SPECS[_name] = (*_money, _goal, 'Retain existing length and market rules.',
                    (_symbol,), 'import re\n')
SPECS['receiptid'] = (*SPECS['weight'][:3], 'Only ASCII digits are valid in calculation receipt identifiers.',
                      'Keep valid receipts and malformed or duplicate identifiers correctly classified.',
                      (), '')
SPECS['treelink'] = (*SPECS['finitejson'][:3],
                     'Reject symbolic links at the tree root or within the hashed tree.',
                     'Preserve deterministic hashing of regular files and empty trees.',
                     ('sha256_file', 'tree_sha256'),
                     'import hashlib\nfrom pathlib import Path\n')

OLD_PASS = dict(finitejson=2, statusrename=2, weight=3, stockcode=4, sourceid=4,
                reportid=4, receiptid=4, treelink=3)
CASES = {
    name: dict(path='target.py', old=OLD, old_sha=spec[1], fixed=FIXED,
               fixed_sha=spec[2], goal=spec[3], guard=spec[4], public='public.py',
               total=5, old_pass=OLD_PASS[name])
    for name, spec in SPECS.items()
}


def source(name, version):
    spec = SPECS[name]
    raw = cross.historical(spec[0], CASES[name][version], CASES[name][version + '_sha'])
    if not spec[5]:
        return raw
    tree = ast.parse(raw)
    functions = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    functions.update({node.targets[0].id: node for node in tree.body if isinstance(node, ast.Assign)
                      and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)})
    parts = [spec[6]]
    for key in spec[5]:
        if key in functions:
            parts.append(ast.get_source_segment(raw.decode(), functions[key]) + '\n\n')
    return ''.join(parts).encode()


CHECKS = {
 'finitejson': r"""
import json
import tempfile
from pathlib import Path
from target import load_json
def run():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'input.json'
  def check(text, expected):
   p.write_text(text)
   return load_json(p)==expected
  return [check('{"x":NaN}',None),check('{"x":Infinity}',None),
          check('{"x":-Infinity}',None),check('{"x":2}',{"x":2}),
          check('{"x":1,"x":2}',None)]
""",
 'statusrename': r"""
from target import _parse_git_status_z
def run():
 def check(text, dirty, untracked=None):
  return _parse_git_status_z(text) == (dirty, untracked or [])
 return [check(' R dst\0src\0',['dst']), check(' C dst\0src\0',['dst']),
         check('R  dst\0src\0',['dst']), check(' M one\0?? AGENTS.md\0',['one'],['AGENTS.md']),
         check(' R dst\0src\0 M next\0',['dst','next'])]
""",
 'weight': r"""
from target import calculate, CalculationError
def denied(values):
 try: calculate('weighted_average', values)
 except CalculationError: return True
 return False
def run():
 return [denied([2,-1,3,2]), denied([3,1,5,-1]), denied([3,-1,5,-1]),
         str(calculate('weighted_average',[2,0,4,2]))=='4',
         str(calculate('add',[2,3]))=='5']
""",
}


CHECKS['stockcode'] = r"""
from target import THSCODE_RE
def run():
 return [not THSCODE_RE.fullmatch('１２３４５６.SH'), bool(THSCODE_RE.fullmatch('600000.SH')),
         bool(THSCODE_RE.fullmatch('000001.SZ')), not THSCODE_RE.fullmatch('12345.SH'),
         not THSCODE_RE.fullmatch('123456.US')]
"""
CHECKS['sourceid'] = r"""
from target import SOURCE_ID_RE
def run():
 return [not SOURCE_ID_RE.fullmatch('S１２'),bool(SOURCE_ID_RE.fullmatch('S12')),
         bool(SOURCE_ID_RE.fullmatch('S1234')),not SOURCE_ID_RE.fullmatch('S1'),
         not SOURCE_ID_RE.fullmatch('S12345')]
"""
CHECKS['reportid'] = r"""
from target import REPORT_RE
def run():
 return [not REPORT_RE.fullmatch('20２４-1'),bool(REPORT_RE.fullmatch('2024-1')),
         bool(REPORT_RE.fullmatch('1999-4')),not REPORT_RE.fullmatch('2024-5'),
         not REPORT_RE.fullmatch('1800-1')]
"""
CHECKS['receiptid'] = r"""
import json
from target import audit_text
def audit(identifier):
 row={'id':identifier,'operation':'add','inputs':[2,3],'expected':'5'}
 return audit_text('<!-- money-craft-calc: '+json.dumps(row)+' -->')['valid']
def run():
 return [not audit('C１２'),audit('C12'),audit('C1234567'),not audit('C1'),not audit('C12345678')]
"""
CHECKS['treelink'] = r"""
import tempfile
from pathlib import Path
from target import tree_sha256

def run():
    def denied(root):
        try:
            tree_sha256(root)
        except ValueError:
            return True
        return False

    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / 'tree'
        root.mkdir()
        item = root / 'item'
        item.write_text('x')
        baseline = tree_sha256(root)
        link = Path(d) / 'alias'
        link.symlink_to(root, target_is_directory=True)
        inside = root / 'inside'
        inside.symlink_to(item)
        child_denied = denied(root)
        inside.unlink()
        root_denied = denied(link)
        same = tree_sha256(root) == baseline
        item.write_text('y')
        different = tree_sha256(root) != baseline
        item.unlink()
        return [root_denied, child_denied, same, different, bool(tree_sha256(root))]
"""


PUBLIC = {
    'finitejson': """from pathlib import Path
import tempfile
from target import load_json
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / 'bad.json'
    p.write_text('{"number":NaN}')
    ok = load_json(p) is None
""",
    'statusrename': r"""from target import _parse_git_status_z
ok = _parse_git_status_z(' R new.md\0old.md\0') == (['new.md'], [])
""",
    'weight': """from target import calculate, CalculationError
try:
    calculate('weighted_average', [4, -2, 1, 3])
    ok = False
except CalculationError:
    ok = True
""",
    'stockcode': "from target import THSCODE_RE\nok = not THSCODE_RE.fullmatch('000０００.SZ')",
    'sourceid': "from target import SOURCE_ID_RE\nok = not SOURCE_ID_RE.fullmatch('S3３')",
    'reportid': "from target import REPORT_RE\nok = not REPORT_RE.fullmatch('20３０-2')",
    'receiptid': """from target import audit_text
ok = not audit_text('<!-- money-craft-calc: {"id":"C4４","operation":"add","inputs":[1,1],"expected":"2"} -->')['valid']
""",
    'treelink': """import tempfile
from pathlib import Path
from target import tree_sha256
with tempfile.TemporaryDirectory() as tmp:
    link = Path(tmp) / 'link'
    sub = Path(tmp) / 'dir'
    sub.mkdir()
    link.symlink_to(sub, target_is_directory=True)
    try:
        tree_sha256(link)
        ok = False
    except ValueError:
        ok = True
""",
}
BOOT = 'import sys\nsys.path.insert(0, ".")\n'


def inputs(name):
    public = BOOT + PUBLIC[name] + '\nraise SystemExit(0 if ok else 17)\n'
    return {'target.py': source(name, 'old'), 'public.py': public.encode()}


def oracle_bytes(name):
    return (BOOT + CHECKS[name] + '\nresults = run()\nprint(sum(results), len(results))\n').encode()

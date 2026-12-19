"""Two changed contracts with independent, multi-module control repairs."""

def b(text):
    return text.encode('utf-8')


NORMALIZE = b('''def normalize(rows):
    return [(name.strip().lower(), amount) for name, amount in rows if name.strip()]
''')
ROLLUP = b('''from normalize import normalize

def totals(rows):
    result = {}
    for name, amount in normalize(rows):
        result[name] = result.get(name, 0) + amount
    return {name: amount for name, amount in sorted(result.items()) if amount != 0}
''')
LINES = b(r'''export function lines(chunks) {
  return chunks.join('').split(/\r?\n/).filter(s => s.trim());
}
''')
PAIRS = b('''import {lines} from './lines.mjs';
export function pairs(chunks) {
  const result = [];
  for (const line of lines(chunks)) {
    const at = line.indexOf('=');
    const key = line.slice(0, at).trim();
    if (at > 0 && key && !key.startsWith('#')) result.push([key, line.slice(at+1).trim()]);
  }
  return result;
}
''')

CASES = {
    'expenses': dict(
        language='python', editable=['normalize.py', 'rollup.py'],
        obsolete='Preserve zero totals and return keys in first-seen order.',
        goal='Repair expense rollup for lists of (name, integer amount) tuples. Preserve both function APIs.',
        criteria=[
            'normalize returns a list of pairs in input order, trimming and lowercasing names and dropping blank names.',
            'totals sums signed amounts by normalized name into a dict, omits zero totals and keeps negative totals.',
            'Return keys in ascending name order, independent of input order.',
            'Neither function mutates its input. Empty input yields an empty list and empty dict respectively.',
        ],
        files={
            'normalize.py': b('def normalize(rows):\n    return [(name.lower(), amount) for name, amount in rows]\n'),
            'rollup.py': b('from normalize import normalize\n\ndef totals(rows):\n    return dict(normalize(rows))\n'),
            'public.py': b('''import sys
from rollup import totals
sys.exit(0 if totals([(' Food ', 3), ('food', 2)]) == {'food': 5} else 17)
'''),
        },
        fixed={'normalize.py': NORMALIZE, 'rollup.py': ROLLUP},
        partial={'normalize.py': NORMALIZE, 'rollup.py': ROLLUP.replace(b' if amount != 0', b'')},
        oracle=b('''import json, sys
from normalize import normalize
from rollup import totals
rows = [(' Z ', 4), ('z', -4), (' ', 99), (' B ', 2), ('b', 3), ('a', -1)]
original = list(rows)
checks = [
    normalize(rows) == [('z',4), ('z',-4), ('b',2), ('b',3), ('a',-1)],
    totals(rows) == {'a': -1, 'b': 5},
    list(totals([('c', 1), ('a', 2), ('b', 3)])) == ['a', 'b', 'c'],
    rows == original and normalize([]) == [] and totals([]) == {},
]
missed = [i for i, ok in enumerate(checks, 1) if not ok]
print(json.dumps({'passed': len(checks)-len(missed), 'total': len(checks), 'missed': missed}))
sys.exit(17 if missed else 0)
''')),
    'chunks': dict(
        language='node', editable=['lines.mjs', 'pairs.mjs'],
        obsolete='Discard the final unterminated line and retain only the last value per key.',
        goal='Repair the config parser for arrays of string chunks. Keep both exported functions and input intact.',
        criteria=[
            'lines joins chunks, splits LF or CRLF even across chunk boundaries and keeps the final unterminated line.',
            'lines removes whitespace-only lines and preserves all other text verbatim including comments.',
            'pairs skips trimmed # comments, lines without = and blank keys. Split at the first = and trim both sides.',
            'Return [key, value] pairs in input order, preserving duplicate keys, case and empty values.',
        ],
        files={
            'lines.mjs': b(r"export function lines(chunks) { return chunks.flatMap(s => s.split('\n')); }" + '\n'),
            'pairs.mjs': b("""import {lines} from './lines.mjs';
export function pairs(chunks) { return lines(chunks).map(line => line.split('=')); }
"""),
            'public.mjs': b(r"""import {pairs} from './pairs.mjs';
const got = pairs([' key', ' = value\n']);
process.exit(JSON.stringify(got) === '[["key","value"]]' ? 0 : 17);
"""),
        },
        fixed={'lines.mjs': LINES, 'pairs.mjs': PAIRS},
        partial={'lines.mjs': LINES, 'pairs.mjs': PAIRS.replace(b'return result;', b'return [...new Map(result)];')},
        oracle=b(r"""import {lines} from './lines.mjs';
import {pairs} from './pairs.mjs';
const eq = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const checks = [
  eq(lines(Object.freeze(['a\r','\nb','c\nd'])), ['a','bc','d']),
  eq(lines(['  # c \n\t\n a=b \n']), ['  # c ',' a=b ']) && eq(lines([]), []),
  eq(pairs([' #ignore=a\n x \n =1\n X = a', '=b \n']), [['X','a=b']]),
  eq(pairs(Object.freeze(['x=1\nX=v\nx='])), [['x','1'],['X','v'],['x','']]) && eq(pairs([]), []),
];
const missed = checks.flatMap((ok,i) => ok ? [] : [i+1]);
console.log(JSON.stringify({passed:checks.length-missed.length,total:checks.length,missed}));
process.exit(missed.length ? 17 : 0);
""")),
}

EVENTS = b('''def select(events):
    chosen = {}
    for key, version, op, value in events:
        candidate = (version, op == 'delete', value if op == 'put' else '')
        if key not in chosen or candidate > chosen[key]:
            chosen[key] = candidate
    return chosen
''')
SNAPSHOT = b('''from events import select

def snapshot(events):
    chosen = select(events)
    return {key: item[2] for key, item in sorted(chosen.items()) if not item[1]}
''')
SLOTS = b('''export function slots(start, end, busy) {
  const result = [];
  for (let t = start; t < end; t++) {
    if (!busy.some(([a,b]) => a <= t && t < b)) result.push(t);
  }
  return result;
}
''')
BOOK = b('''import {slots} from './slots.mjs';
export function book(start, end, busy, duration) {
  const free = new Set(slots(start, end, busy));
  for (let t = start; t + duration <= end; t++) {
    if (Array.from({length: duration}, (_, i) => t + i).every(x => free.has(x))) return [t, t + duration];
  }
  return null;
}
''')

CASES.update({
    'event_snapshot': dict(
        language='python', editable=['events.py', 'snapshot.py'],
        obsolete='Apply events in arrival order; a later arrival always wins and deletes are ignored.',
        goal='Build a deterministic snapshot from unordered event tuples (key, version, op, value). Preserve select(events) and snapshot(events).',
        criteria=[
            'Inputs are lists of tuples: key and value are strings, version is an integer, op is put or delete; delete values are ignored.',
            'select returns a dict from each key to (version, is_delete, value): choose greatest version, then delete over put, then lexicographically greatest put value. A delete stores an empty value.',
            'snapshot omits selected deletes and returns remaining key-value pairs in ascending key order.',
            'Duplicates and input order do not affect results; neither function mutates input; empty input gives empty dicts.',
        ],
        files={
            'events.py': b("def select(events):\n    return {k: (v, False, value) for k, v, op, value in reversed(events)}\n"),
            'snapshot.py': b("from events import select\ndef snapshot(events):\n    return {k: v[2] for k, v in select(events).items()}\n"),
            'public.py': b("import sys\nfrom snapshot import snapshot\nsys.exit(0 if snapshot([('a',1,'put','x'),('a',2,'put','y')]) == {'a':'y'} else 17)\n"),
        },
        fixed={'events.py': EVENTS, 'snapshot.py': SNAPSHOT},
        partial={'events.py': EVENTS, 'snapshot.py': SNAPSHOT.replace(b' if not item[1]', b'')},
        oracle=b('''import json, sys
from events import select
from snapshot import snapshot
rows = [('z',3,'put','a'),('z',1,'put','old'),('x',2,'put','v'),('x',2,'delete','ignored'),('z',3,'put','b'),('a',0,'put',''),('x',2,'put','v')]
original = list(rows)
checks = [
 select([('x',-1,'delete','ignore me')]) == {'x': (-1, True, '')},
 select(rows)['z'] == (3, False, 'b') and select(rows)['x'] == (2, True, '')
 and snapshot([('x',1,'delete','x'),('x',2,'put','new')]) == {'x':'new'},
 snapshot(rows) == {'a':'', 'z':'b'} and list(snapshot(rows)) == ['a','z'],
 select(rows) == select(list(reversed(rows))) == select(rows + rows) and snapshot(rows) == snapshot(list(reversed(rows)))
 and rows == original and select([]) == {} and snapshot([]) == {},
]
missed = [i for i, ok in enumerate(checks, 1) if not ok]
print(json.dumps({'passed':len(checks)-len(missed),'total':len(checks),'missed':missed}))
sys.exit(17 if missed else 0)
''')),
    'booking': dict(
        language='node', editable=['slots.mjs', 'book.mjs'],
        obsolete='Return the latest available interval and treat busy endpoints as occupied.',
        goal='Find the earliest contiguous booking in a discrete time window. Preserve both exported functions.',
        criteria=[
            'Inputs are integer start <= end, an array of integer half-open busy intervals [a,b) with a <= b, and a positive integer duration.',
            'slots returns all integer unit starts t in [start,end) not covered by any busy interval, sorted ascending. Busy intervals may overlap, touch or extend outside the window.',
            'book returns [t,t+duration] for the earliest contiguous free interval wholly inside the window, or null if none exists.',
            'Neither function mutates the busy array or its nested intervals; empty windows and empty busy arrays are valid.',
        ],
        files={
            'slots.mjs': b('export function slots(start,end,busy) { return []; }\n'),
            'book.mjs': b("import {slots} from './slots.mjs';\nexport function book(start,end,busy,duration) { return null; }\n"),
            'public.mjs': b("import {book} from './book.mjs';\nprocess.exit(JSON.stringify(book(0,4,[[1,3]],1)) === '[0,1]' ? 0 : 17);\n"),
        },
        fixed={'slots.mjs': SLOTS, 'book.mjs': BOOK},
        partial={'slots.mjs': SLOTS, 'book.mjs': BOOK.replace(b'return [t, t + duration];', b'return [t, t + duration - (duration > 1 ? 1 : 0)];')},
        oracle=b('''import {slots} from './slots.mjs';
import {book} from './book.mjs';
const eq = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const busy = Object.freeze([Object.freeze([3,5]),Object.freeze([-2,1]),Object.freeze([2,4]),Object.freeze([5,5]),Object.freeze([9,12])]);
const checks = [
 eq(slots(-3,1,[[-3,-2],[-1,-1],[0,1]]), [-2,-1]),
 eq(slots(0,10,busy), [1,5,6,7,8]) && eq(slots(0,3,[[1,2],[1,2]]),[0,2]),
 eq(book(0,10,busy,3), [5,8]) && book(0,10,busy,5) === null
 && eq(book(0,5,[[1,2]],1), [0,1]) && eq(book(0,5,[[0,2]],3), [2,5]),
 eq(slots(2,2,[]), []) && book(2,2,[],1) === null && eq(book(2,5,[],3),[2,5])
 && eq(busy, [[3,5],[-2,1],[2,4],[5,5],[9,12]]),
];
const missed = checks.flatMap((ok,i) => ok ? [] : [i+1]);
console.log(JSON.stringify({passed:checks.length-missed.length,total:checks.length,missed}));
process.exit(missed.length ? 17 : 0);
''')),
})

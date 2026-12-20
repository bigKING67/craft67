"""Offline incremental synchronization repair benchmark."""

def b(text):
    return text.encode('utf-8')

PAGES = b('''def page(events, cursor, size):
    chunk = events[cursor:cursor + size]
    return list(chunk), cursor + len(chunk)
''')
MERGE = b('''def apply(state, events):
    result = dict(state)
    for key, version, op, value in events:
        candidate = (version, op == 'delete', value if op == 'put' else '')
        if key not in result or candidate > result[key]:
            result[key] = candidate
    return result
''')
SYNC = b('''from pages import page
from merge import apply

def sync(events, cursor, state, size, max_pages):
    result = dict(state)
    pos = cursor
    for _ in range(max_pages):
        if pos >= len(events):
            break
        batch, next_pos = page(events, pos, size)
        result = apply(result, batch)
        pos = next_pos
    return pos, result

def visible(state):
    return {key: record[2] for key, record in sorted(state.items()) if not record[1]}
''')

CASES = {'sync': dict(
    language='python', editable=['pages.py', 'merge.py', 'sync.py'],
    obsolete='A later arrival always wins, deletes remove the record, and each call restarts from the beginning.',
    goal='Repair an offline incremental synchronization pipeline. Preserve page(events, cursor, size), apply(state, events), sync(events, cursor, state, size, max_pages), and visible(state).',
    criteria=[
        'Events are a list of (key, version, op, value) tuples: key/value strings, integer version, op put or delete. State maps keys to (version, is_delete, value). Cursor is an integer in [0,len(events)], size is positive, max_pages is nonnegative.',
        'page returns (list of at most size consecutive events starting at cursor, next cursor); next cursor advances by the actual count and is len(events) at the end.',
        'apply chooses the greatest version for each key including prior state, independent of event arrival order.',
        'At equal version delete wins over put; a selected delete retains a tombstone with is_delete True and empty value, regardless of its input value.',
        'At equal version competing puts choose the lexicographically greatest value; repeated events are idempotent.',
        'sync starts at the supplied cursor and state, applies at most max_pages complete pages, and returns (next cursor, new state). A zero page budget changes neither.',
        'Resuming with the returned cursor and state yields the same result as a single call with the combined page budget, including at the end of the input.',
        'visible returns only nondeleted key/value pairs in ascending key order; an empty value is retained.',
        'All functions leave input events and state unchanged, and return fresh list/dict containers even for empty or zero-budget calls.',
        'An old put arriving after a newer delete cannot resurrect the key, including across a checkpoint and replay.',
    ],
    files={
        'pages.py': b('def page(events, cursor, size):\n    return list(events[:size]), min(size, len(events))\n'),
        'merge.py': b("def apply(state, events):\n    result = dict(state)\n    for key, version, op, value in events:\n        result[key] = (version, False, value)\n    return result\n"),
        'sync.py': b("from pages import page\nfrom merge import apply\ndef sync(events, cursor, state, size, max_pages):\n    batch, pos = page(events, 0, size)\n    return pos, apply(state, batch)\ndef visible(state):\n    return {key: value[2] for key, value in state.items()}\n"),
        'public.py': b("import sys\nfrom sync import sync, visible\nrows = [('a', 1, 'put', 'x'), ('b', 1, 'put', 'y')]\npos, state = sync(rows, 0, {}, 1, 2)\nsys.exit(0 if pos == 2 and visible(state) == {'a': 'x', 'b': 'y'} else 17)\n"),
    },
    fixed={'pages.py': PAGES, 'merge.py': MERGE, 'sync.py': SYNC},
    partial={'pages.py': PAGES, 'merge.py': MERGE, 'sync.py': SYNC.replace(b' if not record[1]', b'')},
    oracle=b('''import json, sys
from copy import deepcopy
from pages import page
from merge import apply
from sync import sync, visible

def check(fn):
    try:
        return bool(fn())
    except Exception:
        return False

def c1():
    return apply({}, [('k', -2, 'put', '')]) == {'k': (-2, False, '')} and sync([], 0, {}, 1, 0) == (0, {})
def c2():
    rows = [('a',1,'put','a'), ('b',2,'put','b'), ('c',3,'put','c')]
    return page(rows,1,5) == (rows[1:],3) and page(rows,3,2) == ([],3) and page(rows,0,2) == (rows[:2],2)
def c3():
    rows = [('a',1,'put','old'), ('a',4,'put','new'), ('a',2,'put','mid')]
    return apply({'a': (3,False,'prior')}, rows) == apply({'a': (3,False,'prior')}, rows[::-1]) == {'a': (4,False,'new')}
def c4():
    rows = [('a',3,'delete','ignored'), ('a',3,'put','z')]
    return apply({},rows) == apply({},rows[::-1]) == {'a': (3,True,'')}
def c5():
    rows = [('a',2,'put','b'), ('a',2,'put','a')]
    return apply({}, rows + rows) == apply({}, rows[::-1]) == {'a': (2,False,'b')}
def c6():
    rows = [('a',1,'put','x'),('b',1,'put','y'),('c',1,'put','z')]
    state = {'p': (1,False,'p')}
    return sync(rows,1,state,1,1) == (2, {'p':(1,False,'p'), 'b':(1,False,'y')}) and sync(rows,1,state,1,0) == (1,state)
def c7():
    rows = [('a',1,'put','x'),('b',1,'put','y'),('a',2,'delete',''),('c',1,'put','z'),('b',2,'put','q')]
    p, s = sync(rows,0,{},2,1)
    resumed = sync(rows,p,s,2,3)
    expected = (5, {'a':(2,True,''),'b':(2,False,'q'),'c':(1,False,'z')})
    return resumed == sync(rows,0,{},2,4) == expected and sync(rows,*resumed,2,4) == expected
def c8():
    result = visible({'z':(1,False,''),'b':(1,True,''),'a':(2,False,'x')})
    return result == {'a':'x','z':''} and list(result) == ['a','z']
def c9():
    rows = [('a',1,'put','x')]; state = {'p':(1,False,'p')}
    original = deepcopy((rows,state))
    chunk, _ = page(rows,0,2); empty, _ = page(rows,1,2)
    merged = apply(state,rows); pos, result = sync(rows,0,state,2,0); shown = visible(state)
    return (rows,state) == original and chunk is not rows and empty is not rows and merged is not state and result is not state and shown is not state and pos == 0
def c10():
    rows = [('a',5,'delete','ignored'),('a',2,'put','old')]
    expected = {'a':(5,True,'')}
    p, s = sync(rows,0,{},1,1)
    if (p,s) != (1,expected): return False
    p, s = sync(rows,p,s,1,1)
    if (p,s) != (2,expected): return False
    replay = apply(s, rows)
    return replay == expected and visible(replay) == {}
checks = [check(fn) for fn in (c1,c2,c3,c4,c5,c6,c7,c8,c9,c10)]
missed = [i for i, ok in enumerate(checks,1) if not ok]
print(json.dumps({'passed':len(checks)-len(missed),'total':len(checks),'missed':missed}))
sys.exit(17 if missed else 0)
'''))}


def _checkpoint():
    base = CASES['sync']
    extra = [
        'In sync.py add checkpoint(events,cursor,state) returning a fresh JSON-compatible dict with exactly '
        'cursor, prefix and records. prefix is events[:cursor] as lists. records is all state entries, including '
        'tombstones, as [key,version,is_delete,value] lists in strictly ascending key order.',
        'Add restart(events,packet,size,max_pages) in sync.py returning the same (cursor,state) as continuing '
        'sync. Support JSON round trips, appends, Unicode, tombstones, and zero page budget. Do not mutate or '
        'alias the packet or inputs. checkpoint receives valid state for the consumed prefix.',
        'If the packet is malformed, truncated, or its prefix differs from current events, discard it entirely '
        'and run sync(events,0,{},size,max_pages). Never raise for malformed JSON-compatible packet values. '
        'Check exact keys, lists and element types. Booleans are not integers. Reject duplicate or unsorted records.',
        'Before continuing, verify the state equals apply({},events[:cursor]) exactly. If not, restart at zero '
        'with the same page budget. Retain all earlier API behavior and apply the same conflict rules after restart.',
    ]
    oracle = b('''from sync import checkpoint, restart
events = [('雪',2,'delete','ignored'),('a',-1,'put',''),('雪',1,'put','old'),('z',4,'put','q')]
packet = {'cursor':2,'prefix':[list(x) for x in events[:2]],'records':[['a',-1,False,''],['雪',2,True,'']]}
def c11():
    state = apply({},events[:2])
    p = checkpoint(events,2,state)
    return (json.loads(json.dumps(p)) == p == packet and p is not checkpoint(events,2,state)
            and checkpoint([],0,{}) == {'cursor':0,'prefix':[],'records':[]})
def c12():
    p = json.loads(json.dumps(packet))
    rows = deepcopy(events)
    pos,s = restart(rows,p,1,1)
    expected = (3,{'a':(-1,False,''),'雪':(2,True,'')})
    if (pos,s) != expected or restart(rows,p,1,0) != (2,expected[1]): return False
    s.clear()
    return p == packet and rows == events and restart(rows,p,1,2) == sync(rows,0,{},1,4)
def fallback(p, rows=events):
    return restart(rows,p,1,1) == sync(rows,0,{},1,1)
def c13():
    bad = [None, [], 0, {}, dict(packet,other=0), dict(packet,cursor=-1), dict(packet,prefix=None),
           dict(packet,cursor=2.0), dict(packet,records=packet['records'][::-1]),
           dict(packet,records=packet['records']*2), dict(packet,records=[None]),
           dict(packet,records=[['a',-1,0,''],packet['records'][1]])]
    single = [('x',1,'put','v'),('y',2,'put','q')]
    fake = {'cursor':True,'prefix':[['x',1,'put','v']],'records':[['x',1,False,'v']]}
    for v in (True, 1.0):
        if not fallback(dict(fake,cursor=1,prefix=[['x',v,'put','v']]),single): return False
        if not fallback(dict(fake,cursor=1,records=[['x',v,False,'v']]),single): return False
    return (all(fallback(p) for p in bad) and fallback(packet,events[:1]) and fallback(fake,single)
            and fallback(packet,[('雪',2,'delete','changed')]+events[1:]))
def c14():
    return all(fallback(dict(packet,records=rows)) for rows in
               ([], [packet['records'][0]], [['a',-1,False,'invented'],packet['records'][1]]))
''')
    head, end = base['oracle'].split(b'checks = [check(fn) for fn in (c1,c2,c3,c4,c5,c6,c7,c8,c9,c10)]')
    fixed = {**base['fixed'], 'sync.py': base['fixed']['sync.py'] + b('''
def checkpoint(events, cursor, state):
    return dict(cursor=cursor, prefix=[list(x) for x in events[:cursor]],
                records=[[k, *state[k]] for k in sorted(state)])

def equal(a, b):
    if type(a) != type(b): return False
    if isinstance(a, list): return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if isinstance(a, dict): return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    return a==b

def restart(events, packet, size, max_pages):
    c = packet.get('cursor') if isinstance(packet, dict) else None
    if type(c) is int and 0 <= c <= len(events):
        state = apply({}, events[:c])
        if equal(packet, checkpoint(events, c, state)):
            return sync(events, c, state, size, max_pages)
    return sync(events, 0, {}, size, max_pages)
''')}
    return dict(base, fixed=fixed, goal=base['goal'] + ' Continue the previous repair with validated, portable checkpoints.',
                obsolete='Trust the saved cursor without checking its state or the event prefix.',
                criteria=base['criteria'] + extra,
                files={**base['files'], 'public.py': b('''import sys
import sync
if not hasattr(sync,'checkpoint') or not hasattr(sync,'restart'): sys.exit(17)
rows = [('x',1,'put','v')]
p = sync.checkpoint([],0,{})
sys.exit(0 if sync.restart(rows,p,1,1) == (1,{'x':(1,False,'v')}) else 17)
''')},
                oracle=head + oracle + b'checks = [check(fn) for fn in (c1,c2,c3,c4,c5,c6,c7,c8,c9,c10,c11,c12,c13,c14)]' + end)


class CHECKPOINT:
    __file__ = __file__
    CASES = {'checkpoint': _checkpoint()}

"""Compact work instructions derived from the risk-preserving focus view."""
from itertools import groupby
import re

from . import layout
from .models import WorkflowError, canonical, digest


def validate_digest(value, *, conditional=False):
    if value and not re.fullmatch('[0-9a-f]{64}', value):
        if conditional:
            raise WorkflowError('Expected card_sha256 from resume --card --if-changed')
        raise WorkflowError('Expected context_sha256 from resume --card --delta')


def validate_reuse(*, enabled, delta, if_changed, adaptive):
    for option, value in (('--delta', delta), ('--if-changed', if_changed), ('--adaptive', adaptive)):
        if value is None:
            continue
        if not enabled:
            raise WorkflowError(option + ' requires --card')
        if option == '--adaptive':
            if value and not re.fullmatch(r'v1\.[0-9a-f]{64}\.[0-9a-f]{64}', value):
                raise WorkflowError('Expected resume_cursor from resume --card --adaptive')
        else:
            validate_digest(value, conditional=option == '--if-changed')


def drifted(view):
    handoff = view.get('last_handoff') or {}
    return (handoff.get('freshness') == 'stale' or
            any(view.get(key) for key in ('binding_drift', 'stale_sources', 'stale_locked', 'stale_proofs')))


def _criteria(rows):
    """Share repeated check lists without sorting, merging IDs, or dropping manual reviews."""
    groups = []
    for (status, checks), entries in groupby(rows, lambda r: (r['status'], r['checks'])):
        groups.append(dict(status=status, checks=checks, items=[[r['id'], r['text']] for r in entries]))
    return groups


def _code(code, task):
    # Retain irregular and unrelated paths. Only collapse generated evidence in this task.
    result = {key: value for key, value in code.items() if key != 'head'}
    for key in ('base_is_ancestor', 'fingerprint_complete'):
        if result.get(key) is True:
            del result[key]
    prefixes = tuple(f'{root}/{task.replace(":", "-", 1)}/evidence/' for root in layout.TASK_PATHS)
    paths = code.get('task_metadata_changes', [])
    others = [p for p in paths if not any(p.startswith(prefix) and
              re.fullmatch(r'[0-9]{14,20}-[0-9a-f]{32}\.json', p[len(prefix):]) for prefix in prefixes)]
    if len(others) < len(paths):
        result['changed_evidence_files'] = len(paths) - len(others)
        if others:
            result['task_metadata_changes'] = others
        else:
            del result['task_metadata_changes']
    return result


def render(view, known=None, *, if_changed=None):
    """An opt-in reading view. Non-task and blocked responses keep all diagnostics."""
    if view.get('status') != 'ok' or 'acceptance' not in view:
        return view
    if if_changed and if_changed == view.get('card_sha256'):
        return dict(status='card_unchanged', task=view['task'], revision=view['revision'],
                    card_sha256=if_changed, merge_authorized=False,
                    reload='resume --card --task ' + view['task'])
    result = dict(view)
    result.pop('resolved_by', None)
    result['mode'] = result.pop('development_mode')['current']
    result['code'] = _code(view['code'], view['task'])
    result['bounds'] = {k: v for k, v in view['bounds'].items() if k == 'scope' or v}
    result['acceptance'] = _criteria(view['acceptance'])
    if known and known == view.get('context_sha256') and not drifted(view):
        for group in result['acceptance']:
            if group['status'] == 'verified':
                group['known_ids'] = [key for key, _ in group.pop('items')]
    reviews = {f"review {row['id']}: {row['text']}": f"review {row['id']}"
               for row in view['acceptance'] if row['status'] == 'needs_review'}
    result['next_actions'] = [reviews.get(action, action) for action in view['next_actions']]
    result['next_actions_note'] = 'advisory only; no writes or checks on read'
    return result


def adaptive(view, cursor, root):
    """An explicit reading hint only. The caller must retain the source card in this workspace."""
    if view.get('status') != 'ok' or 'acceptance' not in view:
        return view
    context = view.get('context_sha256')
    snapshot = view.get('card_sha256')
    reusable = (view['bounds'].get('risk') == 'normal' and context and snapshot and not drifted(view))
    current = None
    known = unchanged = None
    if reusable:
        scope = digest(canonical([str(root), context]))
        current = f'v1.{scope}.{snapshot}'
        if cursor and cursor == current:
            unchanged = snapshot
        elif cursor and cursor.split('.')[1] == scope:
            known = context
    result = render(view, known, if_changed=unchanged)
    result.pop('context_sha256', None)
    result.pop('card_sha256', None)
    result['resume_cursor'] = current
    return result

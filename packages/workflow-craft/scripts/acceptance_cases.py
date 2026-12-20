"""Deliberately incomplete repairs for testing acceptance suites."""


def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('Expected exactly one historical source anchor')
    return source.replace(before, after, 1)


def candidates(name: str, repaired: bytes) -> dict[str, bytes]:
    """Build named negative controls from a pinned historical repair."""
    if name == 'clip':
        anchor = b'  if (raw === null || raw === undefined || (typeof raw === "string" && raw.trim() === "")) {'
        return {
            'null_only': _replace_once(repaired, anchor, b'  if (raw === null || raw === undefined) {'),
            'ascii_blank_only': _replace_once(repaired, anchor, b'  if (raw == null || (typeof raw === "string" && /^[ \\t\\r\\n]*$/.test(raw))) {'),
        }
    if name == 'headings':
        return {
            'ignore_tables': _replace_once(repaired, b'row.kind in {KIND_TEXT, KIND_LIST_ITEM, KIND_VERBATIM}', b'row.kind in {KIND_TEXT, KIND_LIST_ITEM}'),
            'hide_thin_sections': _replace_once(repaired, b'thin_sections >= 3', b'thin_sections >= 100'),
        }
    if name == 'models':
        anchor = b"if any(ch in path for ch in ('*', '?', '[', ']')):"
        return {
            'star_only': _replace_once(repaired, anchor, b"if '*' in path:"),
            'omit_question': _replace_once(repaired, anchor, b"if any(ch in path for ch in ('*', '[', ']')):"),
        }
    if name == 'workspace':
        anchor = b'    path = PurePosixPath(path).as_posix()'
        return {
            'ascii_only': _replace_once(repaired, anchor, b'    if not path.isascii(): return False\n' + anchor),
            'case_insensitive': _replace_once(repaired, b'if path == prefix or',
                                              b'if path.casefold() == prefix.casefold() or'),
        }
    raise ValueError('Unknown historical case')


def checkpoint_candidates():
    """Combine regressions in different files without modifying either test."""
    from long_cases import CHECKPOINT
    case = CHECKPOINT.CASES['checkpoint']
    fixed = case['fixed']
    pages = _replace_once(fixed['pages.py'], b'cursor + len(chunk)', b'cursor + size')
    merge = _replace_once(fixed['merge.py'], b'candidate > result[key]', b'version > result[key][0]')
    weak_types = _replace_once(fixed['sync.py'], b'if equal(packet, checkpoint(events, c, state)):',
                              b'if packet == checkpoint(events, c, state):')
    deleted = _replace_once(fixed['sync.py'], b' if not record[1]', b'')
    variants = {
        'cursor_and_types': {**fixed, 'pages.py': pages, 'sync.py': weak_types},
        'ties_and_deletion': {**fixed, 'merge.py': merge, 'sync.py': deleted},
        'cursor_and_ties': {**fixed, 'pages.py': pages, 'merge.py': merge},
        'fixed': fixed,
    }
    return case, variants
